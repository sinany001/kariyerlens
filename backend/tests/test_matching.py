from app.services.cv_parser import parse_cv
from app.services.job_parser import parse_job
from app.services.matcher import match
from app.services.recommender import rule_based

from .conftest import SAMPLES


def _run(cv_file, job_file, lang="en"):
    cvt, jt = (SAMPLES / cv_file).read_text(), (SAMPLES / job_file).read_text()
    cv, job = parse_cv(cvt), parse_job(jt)
    return cv, job, match(cv, cvt, job, jt, lang)


def test_breakdown_sums_to_score_and_weights_to_100():
    _, _, r = _run("cv_tr_ayse.txt", "job_tr_data_intern.txt")
    assert sum(b["weight"] for b in r["breakdown"]) == 100
    assert abs(sum(b["points"] for b in r["breakdown"]) - r["score"]) <= 1
    assert 0 <= r["score"] <= 100


def test_relevant_job_scores_higher_than_irrelevant():
    _, _, data = _run("cv_tr_ayse.txt", "job_tr_data_intern.txt")
    _, _, backend = _run("cv_tr_ayse.txt", "job_en_backend_junior.txt")
    assert data["score"] > backend["score"] + 20


def test_cross_language_matching_works():
    # Turkish CV vs English posting still finds the shared skills.
    _, _, r = _run("cv_tr_ayse.txt", "job_en_frontend_intern.txt")
    matched = {s["id"] for s in r["skills"]["matched"] + r["skills"]["weak"]}
    assert {"react", "javascript", "git"} <= matched


def test_gap_lists_are_disjoint_and_complete():
    _, job, r = _run("cv_en_mehmet.txt", "job_en_backend_junior.txt")
    groups = [{s["id"] for s in r["skills"][k]} for k in ("matched", "weak", "missing")]
    assert not (groups[0] & groups[1] or groups[0] & groups[2] or groups[1] & groups[2])
    assert set().union(*groups) == set(job["required_skills"]) | set(job["preferred_skills"])
    assert "spring" in groups[2]


def test_output_language_switches_text():
    _, _, tr = _run("cv_en_mehmet.txt", "job_en_frontend_intern.txt", lang="tr")
    assert tr["breakdown"][0]["label"] == "Zorunlu beceriler"


def test_rule_based_recommendations_and_roadmap():
    cv, job, r = _run("cv_en_mehmet.txt", "job_en_backend_junior.txt")
    out = rule_based(cv, job, r, "en")
    texts = " ".join(x["text"] for x in out["recommendations"])
    assert "Spring Boot" in texts
    assert out["recommendations"][0]["priority"] == "high"
    assert 2 <= len(out["roadmap"]) <= 3
    assert all(p["items"] for p in out["roadmap"])
