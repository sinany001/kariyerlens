"""Turns raw CV text into a structured profile (sections, contact info, education, experience, skills)."""
import re
from datetime import date

from .skills import SKILL_BY_ID, find_skills
from .text_utils import detect_language, fold, split_lines

# Section headings in both languages (folded form). Order matters only for readability.
SECTION_HEADINGS: dict[str, list[str]] = {
    "summary": ["summary", "profile", "about me", "objective", "professional summary", "ozet", "hakkimda", "profil", "kariyer hedefi"],
    "education": ["education", "academic background", "egitim", "egitim bilgileri", "ogrenim"],
    "experience": ["experience", "work experience", "professional experience", "employment", "internship", "internships",
                   "deneyim", "is deneyimi", "deneyimler", "staj", "stajlar", "staj deneyimi", "is tecrubesi", "tecrube"],
    "projects": ["projects", "personal projects", "academic projects", "projeler", "projelerim", "kisisel projeler", "akademik projeler"],
    "skills": ["skills", "technical skills", "core skills", "competencies", "technologies", "beceriler", "yetenekler",
               "teknik beceriler", "yetkinlikler", "teknik yetkinlikler", "bilgisayar becerileri"],
    "certificates": ["certificates", "certifications", "courses", "sertifikalar", "kurslar", "sertifika ve kurslar"],
    "languages": ["languages", "language skills", "diller", "yabanci diller", "yabanci dil"],
    "activities": ["activities", "volunteering", "extracurricular", "awards", "achievements", "aktiviteler", "gonullu",
                   "gonulluluk", "oduller", "basarilar", "kulupler", "sosyal aktiviteler"],
    "references": ["references", "referanslar"],
}

_HEADING_LOOKUP = {h: sec for sec, heads in SECTION_HEADINGS.items() for h in heads}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{8,}\d)")
LINK_RE = re.compile(r"(?:https?://)?(?:www\.)?(github\.com/[\w-]+|linkedin\.com/in/[\w-]+)", re.I)
GPA_RE = re.compile(r"(?:gpa|cgpa|gano|not ortalamasi|ortalama)\s*[:\-]?\s*(\d[.,]\d{1,2})\s*(?:/\s*(\d(?:[.,]\d{1,2})?))?")

_MONTHS = {
    # English
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    # Turkish (folded)
    "ocak": 1, "subat": 2, "mart": 3, "nisan": 4, "mayis": 5, "haziran": 6, "temmuz": 7, "agustos": 8,
    "eylul": 9, "ekim": 10, "kasim": 11, "aralik": 12,
}
_PRESENT = r"(?:present|current|now|today|ongoing|halen|devam ediyor|gunumuz|simdi|hala)"
_DATE = r"(?:(?P<{p}m>\d{{1,2}})[./](?P<{p}y>\d{{4}})|(?P<{p}mn>[a-z]{{3,8}})\.?\s+(?P<{p}y2>\d{{4}})|(?P<{p}y3>\d{{4}}))"
DATE_RANGE_RE = re.compile(
    _DATE.format(p="s") + r"\s*(?:-|to|until|–)\s*(?:" + _DATE.format(p="e") + r"|(?P<present>" + _PRESENT + r"))"
)

DEGREE_PATTERNS = {
    "phd": ["phd", "ph.d", "doctorate", "doktora"],
    "master": ["master", "msc", "m.sc", "yuksek lisans", "mba"],
    "bachelor": ["bachelor", "bsc", "b.sc", "b.s.", "lisans", "undergraduate", "muhendisligi", "engineering"],
    "associate": ["associate", "on lisans", "onlisans", "meslek yuksekokulu"],
}

# Fields of study grouped so a Turkish and an English name for the same department compare equal.
FIELD_GROUPS: dict[str, list[str]] = {
    "computing": ["computer engineering", "software engineering", "computer science", "information systems",
                  "information technology", "management information systems", "computer programming",
                  "bilgisayar muhendisligi", "yazilim muhendisligi", "bilgisayar bilimleri", "bilisim sistemleri",
                  "yonetim bilisim sistemleri", "bilgisayar programciligi", "bilgisayar ve ogretim teknolojileri"],
    "electrical": ["electrical", "electronics", "elektrik", "elektronik", "mekatronik", "mechatronics"],
    "math_stats": ["data science", "mathematics", "statistics", "veri bilimi", "matematik", "istatistik", "aktuerya", "actuarial"],
    "industrial": ["industrial engineering", "endustri muhendisligi"],
    "design": ["graphic design", "industrial design", "grafik tasarim", "endustriyel tasarim", "iletisim tasarimi"],
    "business": ["business administration", "economics", "isletme", "iktisat", "ekonomi"],
}
# Fields that also count as relevant to each other (e.g. a data role accepts computing graduates).
RELATED_FIELDS = {
    "computing": {"electrical", "math_stats"},
    "math_stats": {"computing", "industrial"},
    "industrial": {"math_stats", "computing"},
    "electrical": {"computing"},
}

ACTION_VERBS = [
    "developed", "built", "designed", "implemented", "created", "led", "improved", "reduced", "increased", "optimized",
    "automated", "deployed", "managed", "analyzed", "launched", "integrated", "migrated", "tested", "maintained",
    "gelistirdim", "gelistirildi", "tasarladim", "olusturdum", "yonettim", "iyilestirdim", "azalttim", "artirdim",
    "optimize ettim", "otomatiklestirdim", "uyguladim", "analiz ettim", "entegre ettim", "test ettim", "gelistirme",
]


def _match_heading(line: str) -> str | None:
    folded = fold(line).strip(" :.-|#*").strip()
    if not folded or len(folded) > 40:
        return None
    return _HEADING_LOOKUP.get(folded)


def split_sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for line in split_lines(text):
        heading = _match_heading(line)
        if heading:
            current = heading
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return {k: "\n".join(v) for k, v in sections.items() if v}


def _parse_date(match: re.Match, prefix: str) -> date | None:
    g = match.groupdict()
    if g.get(f"{prefix}y"):
        month, year = int(g[f"{prefix}m"]), int(g[f"{prefix}y"])
    elif g.get(f"{prefix}y2"):
        month = _MONTHS.get(g[f"{prefix}mn"][:3]) or _MONTHS.get(g[f"{prefix}mn"])
        year = int(g[f"{prefix}y2"])
        if month is None:
            return None
    elif g.get(f"{prefix}y3"):
        month, year = (1 if prefix == "s" else 12), int(g[f"{prefix}y3"])
    else:
        return None
    if not 1 <= month <= 12 or not 1950 <= year <= 2100:
        return None
    return date(year, month, 1)


def estimate_experience_months(experience_text: str, today: date | None = None) -> int:
    """Sum the durations of date ranges in the experience section, merging overlaps."""
    today = today or date.today()
    ranges: list[tuple[date, date]] = []
    for m in DATE_RANGE_RE.finditer(fold(experience_text)):
        start = _parse_date(m, "s")
        end = today if m.group("present") else _parse_date(m, "e")
        if start and end and end >= start:
            ranges.append((start, end))
    ranges.sort()
    months = 0
    cur_start, cur_end = None, None
    for start, end in ranges:
        if cur_end is None or start > cur_end:
            if cur_end is not None:
                months += (cur_end.year - cur_start.year) * 12 + cur_end.month - cur_start.month + 1
            cur_start, cur_end = start, end
        else:
            cur_end = max(cur_end, end)
    if cur_end is not None:
        months += (cur_end.year - cur_start.year) * 12 + cur_end.month - cur_start.month + 1
    return months


def detect_degree(text: str) -> str | None:
    folded = fold(text)
    for level in ("phd", "master", "bachelor", "associate"):
        if any(re.search(rf"(?<![a-z]){re.escape(p)}", folded) for p in DEGREE_PATTERNS[level]):
            return level
    return None


def detect_fields(text: str) -> list[str]:
    """Return the field-of-study groups mentioned in ``text`` (e.g. ['computing'])."""
    folded = fold(text)
    return [group for group, names in FIELD_GROUPS.items() if any(n in folded for n in names)]


def parse_cv(text: str) -> dict:
    sections = split_sections(text)
    folded_all = fold(text)

    # Where each skill appears: listing it under "Skills" is weaker evidence than using it in a project or job.
    skill_sections: dict[str, list[str]] = {}
    for name, body in sections.items():
        for skill_id in find_skills(body):
            skill_sections.setdefault(skill_id, []).append(name)
    all_skills = find_skills(text)

    has_structure = any(s in sections for s in ("experience", "projects", "skills"))
    evidence: dict[str, str] = {}
    for skill_id in all_skills:
        where = set(skill_sections.get(skill_id, []))
        if where & {"experience", "projects"}:
            evidence[skill_id] = "demonstrated"
        elif SKILL_BY_ID[skill_id].category == "lang" and "languages" in where:
            evidence[skill_id] = "supported"
        elif not has_structure:
            evidence[skill_id] = "mentioned"
        elif where & {"certificates", "activities", "education"}:
            evidence[skill_id] = "supported"
        else:
            evidence[skill_id] = "listed"

    # Using a specific tool in a project is evidence for the broader skill it belongs to:
    # a scikit-learn model demonstrates machine learning even if "ML" only appears in the summary.
    for skill_id, ev in list(evidence.items()):
        if ev in ("listed", "mentioned") and any(
            evidence[other] == "demonstrated" and skill_id in SKILL_BY_ID[other].related for other in evidence
        ):
            evidence[skill_id] = "supported"

    gpa = None
    if m := GPA_RE.search(folded_all):
        value = float(m.group(1).replace(",", "."))
        scale = float(m.group(2).replace(",", ".")) if m.group(2) else (100.0 if value > 4.5 else 4.0)
        gpa = {"value": value, "scale": scale}

    experience_text = "\n".join(sections.get(k, "") for k in ("experience",))
    bullets = _bullets(text, sections)
    quantified = [b for b in bullets if _is_quantified(b)]
    action_lines = [b for b in bullets if any(v in fold(b) for v in ACTION_VERBS)]

    links = sorted({m.group(1).lower() for m in LINK_RE.finditer(text)})
    words = len(re.findall(r"\w+", text))

    return {
        "language": detect_language(text),
        "sections_found": sorted(k for k in sections if k != "header"),
        "contact": {
            "email": (EMAIL_RE.search(text) or [None])[0],
            "phone": bool(PHONE_RE.search(text)),
            "links": links,
        },
        "education": {
            "degree": detect_degree(sections.get("education", text)),
            "fields": detect_fields(sections.get("education", text)),
            "gpa": gpa,
        },
        "experience_months": estimate_experience_months(experience_text),
        "project_count": _count_entries(sections.get("projects", "")),
        "skills": {sid: {"count": all_skills[sid], "evidence": evidence[sid], "sections": sorted(set(skill_sections.get(sid, [])))}
                   for sid in all_skills},
        "quality": {
            "word_count": words,
            "bullet_count": len(bullets),
            "quantified_bullets": len(quantified),
            "action_verb_bullets": len(action_lines),
        },
    }


_BULLET_CHARS = "-*•·▪●◦–"
_DATE_LIKE_RE = re.compile(r"\b\d{1,2}[./]\d{4}\b|\b(19|20)\d{2}\b")


def _bullets(text: str, sections: dict[str, str]) -> list[str]:
    """Achievement lines: bullet-marked lines anywhere, or long lines in experience/projects as a fallback."""
    marked = [ln.strip().lstrip(_BULLET_CHARS).strip() for ln in text.splitlines() if ln.strip()[:1] in _BULLET_CHARS]
    if marked:
        return [b for b in marked if b]
    body = sections.get("experience", "") + "\n" + sections.get("projects", "")
    return [ln for ln in split_lines(body) if len(ln.split()) >= 8]


def _is_quantified(line: str) -> bool:
    """True if the line contains a metric (a number that is not just a date), e.g. '%25', '300+ users', '4 screens'."""
    return bool(re.search(r"\d", _DATE_LIKE_RE.sub("", line)))


def _count_entries(section_text: str) -> int:
    """Rough number of entries in a section: lines that look like titles (short, no trailing period)."""
    lines = split_lines(section_text)
    if not lines:
        return 0
    titles = [ln for ln in lines if len(ln) < 70 and not ln.endswith(".")]
    return max(1, min(len(titles), len(lines)))
