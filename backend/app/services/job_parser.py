"""Extracts requirements from an internship / entry-level job description."""
import re

from .cv_parser import detect_degree, detect_fields
from .skills import find_skills
from .text_utils import detect_language, fold, split_lines

REQUIRED_HEADINGS = [
    "requirements", "qualifications", "required qualifications", "required skills", "must have", "what we are looking for",
    "what you bring", "who you are", "minimum qualifications", "job requirements",
    "aranan nitelikler", "gereksinimler", "nitelikler", "beklentilerimiz", "beklentiler", "aradigimiz ozellikler",
    "is gereksinimleri", "sartlar", "genel nitelikler",
]
PREFERRED_HEADINGS = [
    "nice to have", "preferred", "preferred qualifications", "bonus", "bonus points", "pluses", "good to have",
    "tercih sebebi", "tercih sebepleri", "tercih nedenleri", "arti", "avantajlar", "olursa iyi olur",
]
OTHER_HEADINGS = [
    "about us", "about the company", "benefits", "what we offer", "perks", "responsibilities", "job description",
    "hakkimizda", "yan haklar", "sunduklarimiz", "sorumluluklar", "is tanimi", "gorev tanimi",
]
PREFERRED_LINE_CUES = [
    "nice to have", "is a plus", "a plus", "preferred", "preferably", "bonus", "advantage", "advantageous", "desirable",
    # Turkish cues take suffixes ("tercih sebebidir", "artıdır"), marked with '*'.
    "tercih*", "avantaj*", "arti", "artidir", "arti olarak",
]

_PREFERRED_CUE_RE = re.compile(
    r"(?<![a-z])(?:"
    + "|".join(re.escape(c.rstrip("*")) + (r"[a-z]*" if c.endswith("*") else "") for c in PREFERRED_LINE_CUES)
    + r")(?![a-z])"
)

YEARS_RE = re.compile(
    r"(\d+)\s*\+?\s*(?:-\s*\d+\s*)?(?:years?|yrs?|yil|senelik|sene)"
    r"|(?:en az|minimum|at least|min\.?)\s*(\d+)\s*(?:years?|yil|sene)"
)


def _heading_kind(line: str) -> str | None:
    f = fold(line).strip(" :.-|#*").strip()
    if len(f) > 45:
        return None
    if f in REQUIRED_HEADINGS:
        return "required"
    if f in PREFERRED_HEADINGS:
        return "preferred"
    if f in OTHER_HEADINGS:
        return "other"
    return None


def parse_job(text: str) -> dict:
    required: dict[str, int] = {}
    preferred: dict[str, int] = {}
    section = "other"
    saw_required_heading = False

    for line in split_lines(text):
        kind = _heading_kind(line)
        if kind:
            section = kind
            saw_required_heading |= kind == "required"
            continue
        skills = find_skills(line)
        if not skills:
            continue
        folded = fold(line)
        is_preferred = section == "preferred" or bool(_PREFERRED_CUE_RE.search(folded))
        target = preferred if is_preferred else required
        for sid, n in skills.items():
            target[sid] = target.get(sid, 0) + n

    # A skill that is both required somewhere and "a plus" elsewhere is treated as required.
    for sid in list(preferred):
        if sid in required:
            del preferred[sid]

    folded_all = fold(text)
    years = None
    for m in YEARS_RE.finditer(folded_all):
        value = int(m.group(1) or m.group(2))
        if value <= 15:
            years = value if years is None else min(years, value)

    is_internship = any(k in folded_all for k in ["intern", "stajyer", "staj ", "staj\n", "co-op", "working student", "yeni mezun", "new grad", "entry level", "junior"])

    return {
        "language": detect_language(text),
        "required_skills": required,
        "preferred_skills": preferred,
        "has_structured_requirements": saw_required_heading,
        "min_years": years,
        "is_entry_level": is_internship,
        "education": {
            "degree": detect_degree(text),
            "fields": detect_fields(text),
        },
        "word_count": len(re.findall(r"\w+", text)),
    }
