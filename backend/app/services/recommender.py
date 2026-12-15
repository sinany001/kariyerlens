"""Personalised recommendations and a development roadmap.

The rule-based engine always runs and is deterministic. When an LLM endpoint is
configured, the LLM rewrites the advice into more specific, CV-aware suggestions; the
compatibility score itself is never changed by the LLM.
"""
import json
import logging

import httpx

from ..config import settings
from .skills import SKILL_BY_ID

log = logging.getLogger(__name__)

SOFT_CATEGORIES = {"soft", "lang"}

M = {
    "show_soft": {
        "en": "The posting asks for {skill}, but your CV doesn't show it. Add concrete evidence (e.g. {resource}).",
        "tr": "İlan {skill} istiyor ancak CV'niz bunu göstermiyor. Somut bir kanıt ekleyin (ör. {resource}).",
    },
    "learn_missing": {
        "en": "Learn {skill}: it is a required skill for this role. Suggested start: {resource}.",
        "tr": "{skill} öğrenin: bu pozisyon için zorunlu bir beceri. Önerilen başlangıç: {resource}.",
    },
    "learn_preferred": {
        "en": "Consider picking up {skill} — it is listed as a plus. {resource}.",
        "tr": "{skill} becerisini edinmeyi düşünün — ilanda artı olarak belirtilmiş. {resource}.",
    },
    "prove_weak": {
        "en": "Show {skill} in action: you list it, but no project or experience demonstrates it. Add a bullet describing what you built with it.",
        "tr": "{skill} becerisini somut gösterin: listelemişsiniz ama hiçbir proje/deneyimde kullanımı görünmüyor. Onunla ne geliştirdiğinizi anlatan bir madde ekleyin.",
    },
    "prove_related": {
        "en": "Make {skill} explicit: your CV implies it through related tools, but recruiters and ATS filters look for the exact term.",
        "tr": "{skill} becerisini açıkça yazın: CV'niz ilgili araçlarla bunu ima ediyor, ancak işe alımcılar ve ATS sistemleri tam terimi arar.",
    },
    "quantify": {
        "en": "Quantify your impact: only {n} of {total} bullets contain numbers. Add metrics (e.g. 'reduced load time by 30%', 'served 500 users').",
        "tr": "Etkinizi sayılarla gösterin: {total} maddeden yalnızca {n} tanesi sayı içeriyor. Ölçüm ekleyin (ör. 'yükleme süresini %30 azalttım', '500 kullanıcıya hizmet verdi').",
    },
    "action_verbs": {
        "en": "Start bullets with strong action verbs (developed, designed, automated, led) instead of describing duties.",
        "tr": "Maddelere görev tanımı yerine güçlü eylem fiilleriyle başlayın (geliştirdim, tasarladım, otomatikleştirdim, yönettim).",
    },
    "add_section_projects": {
        "en": "Add a 'Projects' section: for students, projects are the main evidence of technical skills.",
        "tr": "Bir 'Projeler' bölümü ekleyin: öğrenciler için projeler teknik becerilerin en önemli kanıtıdır.",
    },
    "add_section_summary": {
        "en": "Add a 2–3 line summary at the top tailored to the target role.",
        "tr": "En üste hedef pozisyona özel 2–3 satırlık bir özet ekleyin.",
    },
    "add_github": {
        "en": "Add your GitHub profile link so reviewers can see your code.",
        "tr": "Kodlarınızın görülebilmesi için GitHub profil bağlantınızı ekleyin.",
    },
    "add_linkedin": {
        "en": "Add your LinkedIn profile link.",
        "tr": "LinkedIn profil bağlantınızı ekleyin.",
    },
    "too_long": {
        "en": "Your CV is about {n} words; for an internship, aim for one page (≈400–700 words).",
        "tr": "CV'niz yaklaşık {n} kelime; staj başvurusu için tek sayfa (≈400–700 kelime) hedefleyin.",
    },
    "too_short": {
        "en": "Your CV is quite short ({n} words). Describe projects, courses and responsibilities in more detail.",
        "tr": "CV'niz oldukça kısa ({n} kelime). Projeleri, dersleri ve sorumlulukları daha ayrıntılı anlatın.",
    },
    "language_mismatch": {
        "en": "The posting is in {job_lang} but your CV is in {cv_lang}. Consider submitting a CV in the posting's language.",
        "tr": "İlan {job_lang}, CV'niz ise {cv_lang}. İlanın dilinde bir CV göndermeyi düşünün.",
    },
    "tailor_keywords": {
        "en": "Mirror the posting's wording for skills you already have, so ATS keyword filters recognise them.",
        "tr": "Sahip olduğunuz beceriler için ilandaki ifadeleri kullanın; böylece ATS anahtar kelime filtreleri onları tanır.",
    },
}

LANG_NAMES = {"en": {"en": "English", "tr": "Turkish"}, "tr": {"en": "İngilizce", "tr": "Türkçe"}}

ROADMAP = {
    "phase1": {"en": "Close the critical gaps", "tr": "Kritik eksikleri kapatın"},
    "phase1_evidence": {"en": "Strengthen your evidence", "tr": "Kanıtlarınızı güçlendirin"},
    "phase2": {"en": "Prove it with a portfolio project", "tr": "Bir portföy projesiyle kanıtlayın"},
    "phase3": {"en": "Strengthen and apply", "tr": "Güçlendirin ve başvurun"},
    "weeks": {"en": "Weeks {a}–{b}", "tr": "{a}–{b}. haftalar"},
    "study": {"en": "Study {skill} ({resource})", "tr": "{skill} çalışın ({resource})"},
    "project": {
        "en": "Build a small end-to-end project that uses {skills}; publish it on GitHub with a README and screenshots",
        "tr": "{skills} kullanan küçük, uçtan uca bir proje geliştirin; README ve ekran görüntüleriyle GitHub'da yayınlayın",
    },
    "project_generic": {
        "en": "Build a project that mirrors this role's day-to-day work and publish it on GitHub",
        "tr": "Bu pozisyonun günlük işine benzeyen bir proje geliştirip GitHub'da yayınlayın",
    },
    "update_cv": {
        "en": "Update your CV with the new project and skills, then re-run this analysis",
        "tr": "CV'nizi yeni proje ve becerilerle güncelleyip bu analizi tekrar çalıştırın",
    },
    "preferred": {"en": "Explore the nice-to-have skills: {skills}", "tr": "Tercih sebebi becerileri keşfedin: {skills}"},
    "apply": {
        "en": "Apply to this and similar positions; prepare to explain your project in interviews",
        "tr": "Bu ve benzeri pozisyonlara başvurun; mülakatlarda projenizi anlatmaya hazırlanın",
    },
}


def _name(sid: str, lang: str) -> str:
    return SKILL_BY_ID[sid].name(lang)


def rule_based(cv: dict, job: dict, match: dict, lang: str) -> dict:
    recs: list[dict] = []
    skills = match["skills"]

    for row in skills["missing"]:
        s = SKILL_BY_ID[row["id"]]
        if s.category in SOFT_CATEGORIES:
            # Soft skills and languages are shown, not studied: point to evidence the CV can add.
            recs.append({"type": "cv", "priority": "medium" if row["importance"] == "required" else "low",
                         "text": M["show_soft"][lang].format(skill=s.name(lang), resource=s.resource(lang))})
            continue
        key = "learn_missing" if row["importance"] == "required" else "learn_preferred"
        recs.append({"type": "skill", "priority": "high" if row["importance"] == "required" else "low",
                     "text": M[key][lang].format(skill=s.name(lang), resource=s.resource(lang))})

    for row in skills["weak"]:
        key = "prove_related" if row["evidence"] == "related" else "prove_weak"
        recs.append({"type": "cv", "priority": "medium", "text": M[key][lang].format(skill=row["name"])})

    q = cv["quality"]
    sections = set(cv["sections_found"])
    if "projects" not in sections:
        recs.append({"type": "cv", "priority": "high", "text": M["add_section_projects"][lang]})
    if "summary" not in sections:
        recs.append({"type": "cv", "priority": "low", "text": M["add_section_summary"][lang]})
    if q["bullet_count"] >= 3 and q["quantified_bullets"] < max(1, q["bullet_count"] // 4):
        recs.append({"type": "cv", "priority": "medium",
                     "text": M["quantify"][lang].format(n=q["quantified_bullets"], total=q["bullet_count"])})
    if q["bullet_count"] >= 3 and q["action_verb_bullets"] < q["bullet_count"] // 3:
        recs.append({"type": "cv", "priority": "low", "text": M["action_verbs"][lang]})
    links = " ".join(cv["contact"]["links"])
    if "github.com" not in links:
        recs.append({"type": "cv", "priority": "medium", "text": M["add_github"][lang]})
    if "linkedin.com" not in links:
        recs.append({"type": "cv", "priority": "low", "text": M["add_linkedin"][lang]})
    if q["word_count"] > 900:
        recs.append({"type": "cv", "priority": "low", "text": M["too_long"][lang].format(n=q["word_count"])})
    elif q["word_count"] < 150:
        recs.append({"type": "cv", "priority": "medium", "text": M["too_short"][lang].format(n=q["word_count"])})
    if cv["language"] != job["language"]:
        recs.append({"type": "cv", "priority": "medium", "text": M["language_mismatch"][lang].format(
            job_lang=LANG_NAMES[lang][job["language"]], cv_lang=LANG_NAMES[lang][cv["language"]])})
    if skills["weak"] or match["similarity"] < 0.15:
        recs.append({"type": "cv", "priority": "low", "text": M["tailor_keywords"][lang]})

    order = {"high": 0, "medium": 1, "low": 2}
    recs.sort(key=lambda r: order[r["priority"]])

    return {
        "summary": None,
        "recommendations": recs,
        "roadmap": _roadmap(skills, lang),
    }


def _roadmap(skills: dict, lang: str) -> list[dict]:
    technical = [r for r in skills["missing"] if SKILL_BY_ID[r["id"]].category not in SOFT_CATEGORIES]
    missing_req = [r["id"] for r in technical if r["importance"] == "required"]
    missing_pref = [r["id"] for r in technical if r["importance"] == "preferred"]
    weak = [r["id"] for r in skills["weak"]]
    weak_evidence = {r["id"]: r["evidence"] for r in skills["weak"]}

    focus = missing_req[:3]
    phase1 = [ROADMAP["study"][lang].format(skill=_name(s, lang), resource=SKILL_BY_ID[s].resource(lang)) for s in focus]
    if not phase1 and weak:
        phase1 = [M["prove_related" if weak_evidence[s] == "related" else "prove_weak"][lang].format(skill=_name(s, lang))
                  for s in weak[:3]]

    project_skills = (focus + weak)[:4]
    phase2 = [ROADMAP["project"][lang].format(skills=", ".join(_name(s, lang) for s in project_skills))
              if project_skills else ROADMAP["project_generic"][lang]]
    phase2.append(ROADMAP["update_cv"][lang])

    phase3 = []
    if missing_pref:
        phase3.append(ROADMAP["preferred"][lang].format(skills=", ".join(_name(s, lang) for s in missing_pref[:3])))
    phase3.append(ROADMAP["apply"][lang])

    phases = []
    week = 1
    phase1_key = "phase1" if focus else "phase1_evidence"
    for key, items, length in ((phase1_key, phase1, 3), ("phase2", phase2, 4), ("phase3", phase3, 2)):
        if not items:
            continue
        phases.append({
            "title": ROADMAP[key][lang],
            "timeframe": ROADMAP["weeks"][lang].format(a=week, b=week + length - 1),
            "items": items,
        })
        week += length
    return phases


# ---------------------------------------------------------------- LLM enhancement

LLM_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "recommendations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": ["skill", "cv"]},
                    "priority": {"type": "string", "enum": ["high", "medium", "low"]},
                    "text": {"type": "string"},
                },
                "required": ["type", "priority", "text"],
                "additionalProperties": False,
            },
        },
        "roadmap": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "timeframe": {"type": "string"},
                    "items": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["title", "timeframe", "items"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["summary", "recommendations", "roadmap"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """You are KariyerLens, a career advisor for university students applying to internships and entry-level jobs.
You receive a student's CV, a job posting, and an explainable skill-gap analysis computed by our matching engine.
Write practical, specific advice grounded in the student's actual CV content and the posting. Refer to the student's real projects and experience by name when suggesting improvements.
Do not invent experience the student does not have, do not change or second-guess the computed score, and never describe the score as a probability of being hired.
Recommendations: 5-9 items, highest-impact first; type "skill" for learning a skill, "cv" for changing the CV document.
Roadmap: 3 phases covering roughly 8-10 weeks, each with 2-4 concrete actions.
Summary: 2-3 sentences describing overall fit, main strengths and the most important gap.
Write everything in {language}."""


def llm_enhanced(cv_text: str, job_text: str, cv: dict, job: dict, match: dict, baseline: dict, lang: str) -> dict | None:
    """Return LLM-written recommendations, or None when the LLM is unavailable or fails.

    Talks to any provider that offers the common chat-completions API
    (POST {LLM_BASE_URL}/chat/completions) with JSON-schema structured output.
    """
    if not settings.llm_configured:
        return None
    analysis = {
        "score": match["score"],
        "breakdown": [{k: b[k] for k in ("label", "score", "weight", "explanation")} for b in match["breakdown"]],
        "matched_skills": [s["name"] for s in match["skills"]["matched"]],
        "weakly_evidenced_skills": [s["name"] for s in match["skills"]["weak"]],
        "missing_skills": [{"name": s["name"], "importance": s["importance"]} for s in match["skills"]["missing"]],
        "cv_quality": cv["quality"],
        "cv_sections": cv["sections_found"],
        "baseline_recommendations": [r["text"] for r in baseline["recommendations"]],
    }
    user = (
        f"<cv>\n{cv_text}\n</cv>\n\n<job_posting>\n{job_text}\n</job_posting>\n\n"
        f"<analysis>\n{json.dumps(analysis, ensure_ascii=False, indent=2)}\n</analysis>"
    )
    payload = {
        "model": settings.llm_model,
        "max_tokens": 16000,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.format(language="Turkish" if lang == "tr" else "English")},
            {"role": "user", "content": user},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "career_advice", "strict": True, "schema": LLM_SCHEMA},
        },
    }
    try:
        response = httpx.post(
            settings.llm_base_url.rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            json=payload,
            timeout=90.0,
        )
        response.raise_for_status()
        choice = response.json()["choices"][0]
        if choice.get("finish_reason") != "stop" or choice["message"].get("refusal"):
            log.warning("LLM recommendations skipped: finish_reason=%s", choice.get("finish_reason"))
            return None
        data = json.loads(choice["message"]["content"])
        order = {"high": 0, "medium": 1, "low": 2}
        data["recommendations"].sort(key=lambda r: order[r["priority"]])
        return data
    except httpx.HTTPStatusError as e:
        log.warning("LLM API error %s", e.response.status_code)
    except httpx.HTTPError:
        log.warning("LLM unreachable; using rule-based recommendations")
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as e:
        log.warning("LLM returned unusable output: %s", e)
    return None


def recommend(cv_text: str, job_text: str, cv: dict, job: dict, match: dict, lang: str, use_llm: bool) -> tuple[dict, str]:
    baseline = rule_based(cv, job, match, lang)
    if use_llm:
        enhanced = llm_enhanced(cv_text, job_text, cv, job, match, baseline, lang)
        if enhanced:
            return enhanced, "llm"
    return baseline, "rules"
