"""Explainable CV ↔ job matching.

The compatibility score is a weighted sum of five components, each reported with its own
sub-score and a short explanation, so students can see exactly why they got the score.
It measures alignment with the stated requirements; it is NOT a probability of being hired.
"""
import json
from functools import lru_cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .cv_parser import RELATED_FIELDS
from .skills import SKILL_BY_ID, find_skills, skill_dict
from .text_utils import tokenize

WEIGHTS = {
    "required_skills": 45,
    "preferred_skills": 15,
    "content_similarity": 20,
    "experience": 10,
    "education": 10,
}

# How much a skill counts depending on where the CV shows it.
EVIDENCE_CREDIT = {"demonstrated": 1.0, "supported": 0.8, "mentioned": 0.75, "listed": 0.6}

# Even a strong CV/posting pair rarely exceeds ~0.5 hybrid similarity, so the raw value is
# rescaled against this ceiling (chosen on the sample set, see evaluation/README.md).
SIMILARITY_CEILING = 0.50

T = {
    "required_skills": {
        "en": "{matched} of {total} required skills found ({strong} shown in projects/experience).",
        "tr": "{total} zorunlu becerinin {matched} tanesi bulundu ({strong} tanesi proje/deneyimde gösterilmiş).",
    },
    "required_none": {
        "en": "The posting lists no recognisable required skills; this component is neutral.",
        "tr": "İlanda tanınabilir zorunlu beceri yok; bu bileşen nötr kabul edildi.",
    },
    "preferred_skills": {
        "en": "{matched} of {total} 'nice to have' skills found.",
        "tr": "{total} tercih sebebi becerinin {matched} tanesi bulundu.",
    },
    "preferred_none": {
        "en": "No 'nice to have' skills were listed; weight moved to required skills.",
        "tr": "İlanda tercih sebebi beceri belirtilmemiş; ağırlık zorunlu becerilere aktarıldı.",
    },
    "content_similarity": {
        "en": "TF-IDF cosine similarity between your CV and the posting is {sim:.2f} (≈{pct}% of a strong match).",
        "tr": "CV'niz ile ilan arasındaki TF-IDF kosinüs benzerliği {sim:.2f} (güçlü bir eşleşmenin ≈%{pct}'i).",
    },
    "experience_years": {
        "en": "The posting asks for {req} year(s); about {have} month(s) of experience were detected.",
        "tr": "İlan {req} yıl deneyim istiyor; CV'de yaklaşık {have} ay deneyim tespit edildi.",
    },
    "experience_entry": {
        "en": "Entry-level role: {have} month(s) of experience and {projects} project entr(y/ies) detected.",
        "tr": "Giriş seviyesi pozisyon: {have} ay deneyim ve {projects} proje kaydı tespit edildi.",
    },
    "education_ok": {
        "en": "Relevant education detected ({detail}).",
        "tr": "İlgili eğitim bilgisi bulundu ({detail}).",
    },
    "education_partial": {
        "en": "Education section found, but the field does not clearly match the role.",
        "tr": "Eğitim bilgisi var ancak bölüm pozisyonla açıkça örtüşmüyor.",
    },
    "education_missing": {
        "en": "No education information could be detected.",
        "tr": "Eğitim bilgisi tespit edilemedi.",
    },
}

FIELD_LABELS = {
    "computing": {"en": "computing / software", "tr": "bilgisayar / yazılım"},
    "electrical": {"en": "electrical & electronics", "tr": "elektrik & elektronik"},
    "math_stats": {"en": "mathematics / statistics", "tr": "matematik / istatistik"},
    "industrial": {"en": "industrial engineering", "tr": "endüstri mühendisliği"},
    "design": {"en": "design", "tr": "tasarım"},
    "business": {"en": "business / economics", "tr": "işletme / ekonomi"},
}

LABELS = {
    "required_skills": {"en": "Required skills", "tr": "Zorunlu beceriler"},
    "preferred_skills": {"en": "Preferred skills", "tr": "Tercih sebebi beceriler"},
    "content_similarity": {"en": "Content similarity", "tr": "İçerik benzerliği"},
    "experience": {"en": "Experience", "tr": "Deneyim"},
    "education": {"en": "Education", "tr": "Eğitim"},
}


def _skill_credit(cv_skills: dict, skill_id: str) -> float:
    """Credit for a job skill; a related skill (e.g. PostgreSQL for SQL) earns partial credit."""
    if skill_id in cv_skills:
        return EVIDENCE_CREDIT[cv_skills[skill_id]["evidence"]]
    # The CV has a more specific skill that implies this one (e.g. React implies JavaScript).
    for sid in cv_skills:
        if skill_id in SKILL_BY_ID[sid].related:
            return 0.5 * EVIDENCE_CREDIT[cv_skills[sid]["evidence"]]
    return 0.0


def _skill_tokens(text: str) -> list[str]:
    """One canonical, language-independent token per skill mention (capped at 5)."""
    tokens = []
    for sid, n in find_skills(text).items():
        tokens.extend([f"skill_{sid}"] * min(n, 5))
    return tokens


def _canonical_text(text: str) -> str:
    """Folded words plus canonical skill tokens."""
    return " ".join(tokenize(text) + _skill_tokens(text))


@lru_cache(maxsize=1)
def _reference_corpus() -> tuple[tuple[str, ...], tuple[str, ...]]:
    path = Path(__file__).resolve().parent.parent / "data" / "reference_corpus.json"
    texts = json.loads(path.read_text(encoding="utf-8"))
    return tuple(_canonical_text(t) for t in texts), tuple(" ".join(_skill_tokens(t)) for t in texts)


def _tfidf_cosine(docs: list[str], corpus: tuple[str, ...]) -> float:
    if not all(docs):
        return 0.0
    # IDF is learned from a reference corpus of TR/EN postings plus the two documents.
    # Fitting on the pair alone would give shared terms the *lowest* weight.
    vectorizer = TfidfVectorizer(token_pattern=r"[^ ]+", sublinear_tf=True)
    vectorizer.fit(list(corpus) + docs)
    matrix = vectorizer.transform(docs)
    return float(cosine_similarity(matrix[0], matrix[1])[0, 0])


def content_similarity(cv_text: str, job_text: str) -> float:
    """Average of two TF-IDF cosine similarities:
    - full text (words + skill tokens): captures domain vocabulary, but favours same-language pairs;
    - skill tokens only: language-independent, so a Turkish CV and an English posting compare fairly.
    """
    text_corpus, skill_corpus = _reference_corpus()
    full = _tfidf_cosine([_canonical_text(cv_text), _canonical_text(job_text)], text_corpus)
    skills = _tfidf_cosine([" ".join(_skill_tokens(cv_text)), " ".join(_skill_tokens(job_text))], skill_corpus)
    return (full + skills) / 2


def _education_component(cv: dict, job: dict, lang: str) -> tuple[float, str]:
    edu = cv["education"]
    job_fields = set(job["education"]["fields"])
    if not edu["degree"] and not edu["fields"]:
        return 0.2, T["education_missing"][lang]
    cv_fields = set(edu["fields"])
    related = set().union(*(RELATED_FIELDS.get(f, set()) for f in cv_fields)) if cv_fields else set()
    if job_fields:
        field_match = bool(cv_fields & job_fields) or bool(related & job_fields)
    else:
        # No field stated in the posting: any technical/quantitative field is considered relevant.
        field_match = bool(cv_fields & {"computing", "electrical", "math_stats", "industrial"})
    if field_match:
        detail = ", ".join(FIELD_LABELS[f][lang] for f in edu["fields"][:2]) or edu["degree"]
        if edu["gpa"]:
            detail += f" · GPA {edu['gpa']['value']}/{edu['gpa']['scale']:g}"
        return 1.0, T["education_ok"][lang].format(detail=detail)
    return 0.6, T["education_partial"][lang]


def _experience_component(cv: dict, job: dict, lang: str) -> tuple[float, str]:
    months = cv["experience_months"]
    projects = cv["project_count"]
    req_years = job["min_years"]
    if req_years:
        score = min(1.0, months / (req_years * 12))
        # Projects partially compensate for missing professional experience.
        score = max(score, min(0.5, 0.15 * projects))
        return score, T["experience_years"][lang].format(req=req_years, have=months)
    # Internship/entry-level: any internship or a couple of solid projects is enough.
    score = min(1.0, months / 6 * 0.6 + projects * 0.2)
    return score, T["experience_entry"][lang].format(have=months, projects=projects)


def match(cv: dict, cv_text: str, job: dict, job_text: str, lang: str) -> dict:
    cv_skills = cv["skills"]
    required = list(job["required_skills"])
    preferred = list(job["preferred_skills"])
    weights = dict(WEIGHTS)
    if not preferred:
        weights["required_skills"] += weights.pop("preferred_skills")

    components = []

    # 1. Required skills
    req_credits = {sid: _skill_credit(cv_skills, sid) for sid in required}
    if required:
        req_score = sum(req_credits.values()) / len(required)
        matched = sum(1 for c in req_credits.values() if c > 0)
        strong = sum(1 for sid in required if cv_skills.get(sid, {}).get("evidence") in ("demonstrated", "supported"))
        expl = T["required_skills"][lang].format(matched=matched, total=len(required), strong=strong)
    else:
        req_score, expl = 0.5, T["required_none"][lang]
    components.append(("required_skills", req_score, expl))

    # 2. Preferred skills
    pref_credits = {sid: _skill_credit(cv_skills, sid) for sid in preferred}
    if preferred:
        pref_score = sum(pref_credits.values()) / len(preferred)
        matched = sum(1 for c in pref_credits.values() if c > 0)
        components.append(("preferred_skills", pref_score, T["preferred_skills"][lang].format(matched=matched, total=len(preferred))))

    # 3. Content similarity (TF-IDF + cosine)
    sim = content_similarity(cv_text, job_text)
    sim_score = min(1.0, sim / SIMILARITY_CEILING)
    components.append(("content_similarity", sim_score, T["content_similarity"][lang].format(sim=sim, pct=round(sim_score * 100))))

    # 4. Experience
    exp_score, exp_expl = _experience_component(cv, job, lang)
    components.append(("experience", exp_score, exp_expl))

    # 5. Education
    edu_score, edu_expl = _education_component(cv, job, lang)
    components.append(("education", edu_score, edu_expl))

    breakdown = []
    total = 0.0
    for key, score, explanation in components:
        w = weights[key]
        points = score * w
        total += points
        breakdown.append({
            "key": key,
            "label": LABELS[key][lang],
            "weight": w,
            "score": round(score * 100),
            "points": round(points, 1),
            "explanation": explanation,
        })

    def skill_row(sid: str, credit: float, importance: str) -> dict:
        row = skill_dict(sid, lang) | {"importance": importance}
        if sid in cv_skills:
            row["evidence"] = cv_skills[sid]["evidence"]
        elif credit > 0:
            row["evidence"] = "related"
        return row

    matched_skills, weak_skills, missing_skills = [], [], []
    for importance, credits in (("required", req_credits), ("preferred", pref_credits)):
        for sid, credit in credits.items():
            row = skill_row(sid, credit, importance)
            if credit == 0:
                missing_skills.append(row)
            elif row["evidence"] in ("listed", "related", "mentioned"):
                weak_skills.append(row)
            else:
                matched_skills.append(row)

    job_ids = set(required) | set(preferred)
    extra_skills = [skill_dict(sid, lang) for sid in cv_skills if sid not in job_ids]

    score = round(total)
    return {
        "score": score,
        "level": _level(score),
        "breakdown": breakdown,
        "skills": {
            "matched": matched_skills,
            "weak": weak_skills,
            "missing": missing_skills,
            "extra": extra_skills,
        },
        "similarity": round(sim, 3),
    }


def _level(score: int) -> str:
    if score >= 75:
        return "strong"
    if score >= 55:
        return "good"
    if score >= 35:
        return "partial"
    return "low"

