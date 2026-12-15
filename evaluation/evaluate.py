"""Offline evaluation of KariyerLens on the sample CVs and job postings.

Run from the repository root:
    backend/.venv/bin/python evaluation/evaluate.py

Writes evaluation/results/{scores.csv, skill_extraction.csv, metrics.json}.
"""
import csv
import itertools
import json
import sys
from pathlib import Path
from statistics import mean

from scipy.stats import kendalltau, spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.cv_parser import parse_cv  # noqa: E402
from app.services.job_parser import parse_job  # noqa: E402
from app.services.matcher import match  # noqa: E402

SAMPLES = ROOT / "samples"
OUT = Path(__file__).resolve().parent / "results"

# Same content in two languages: their scores should agree.
TRANSLATION_PAIRS = {
    "cv": [("cv_tr_ayse", "cv_en_ayse")],
    "job": [("job_en_frontend_intern", "job_tr_frontend_intern")],
}


def load_labels() -> dict[tuple[str, str], int]:
    path = Path(__file__).resolve().parent / "labels.csv"
    rows = [ln for ln in path.read_text().splitlines() if ln and not ln.startswith("#")]
    return {(r["cv"], r["job"]): int(r["label"]) for r in csv.DictReader(rows)}


def main() -> None:
    OUT.mkdir(exist_ok=True)
    labels = load_labels()
    gold = {k: set(v) for k, v in json.loads((Path(__file__).resolve().parent / "gold_skills.json").read_text()).items()
            if not k.startswith("_")}

    cv_names = sorted({c for c, _ in labels})
    job_names = sorted({j for _, j in labels})
    cv_text = {n: (SAMPLES / f"{n}.txt").read_text() for n in cv_names}
    job_text = {n: (SAMPLES / f"{n}.txt").read_text() for n in job_names}
    cvs = {n: parse_cv(t) for n, t in cv_text.items()}
    jobs = {n: parse_job(t) for n, t in job_text.items()}

    # ---- 1. Skill extraction against hand-annotated CVs
    extraction = []
    tp_all = fp_all = fn_all = 0
    for name in cv_names:
        found = set(cvs[name]["skills"])
        tp, fp, fn = len(found & gold[name]), sorted(found - gold[name]), sorted(gold[name] - found)
        tp_all, fp_all, fn_all = tp_all + tp, fp_all + len(fp), fn_all + len(fn)
        extraction.append({
            "cv": name, "language": cvs[name]["language"], "gold": len(gold[name]), "found": len(found),
            "precision": round(tp / len(found), 3) if found else 0, "recall": round(tp / len(gold[name]), 3),
            "false_positives": " ".join(fp), "missed": " ".join(fn),
        })
    micro_p = tp_all / (tp_all + fp_all)
    micro_r = tp_all / (tp_all + fn_all)

    # ---- 2. Scores for every CV x job pair
    rows = []
    for c, j in itertools.product(cv_names, job_names):
        r = match(cvs[c], cv_text[c], jobs[j], job_text[j], "en")
        comp = {b["key"]: b["score"] for b in r["breakdown"]}
        rows.append({
            "cv": c, "job": j, "label": labels[(c, j)], "score": r["score"], "level": r["level"],
            "similarity": r["similarity"], **{f"c_{k}": v for k, v in comp.items()},
            "matched": len(r["skills"]["matched"]), "weak": len(r["skills"]["weak"]), "missing": len(r["skills"]["missing"]),
        })

    scores = [r["score"] for r in rows]
    gold_labels = [r["label"] for r in rows]
    rho, rho_p = spearmanr(scores, gold_labels)
    tau, tau_p = kendalltau(scores, gold_labels)

    # Per CV: does the highest-scored posting have the highest expected label?
    top1_hits, pairwise_ok, pairwise_n = 0, 0, 0
    per_cv = {}
    for c in cv_names:
        mine = [r for r in rows if r["cv"] == c]
        best_label = max(r["label"] for r in mine)
        top = max(mine, key=lambda r: r["score"])
        top1_hits += top["label"] == best_label
        per_cv[c] = {"top_job": top["job"], "top_score": top["score"], "top_label": top["label"]}
        for a, b in itertools.combinations(mine, 2):
            if a["label"] != b["label"]:
                pairwise_n += 1
                pairwise_ok += (a["score"] - b["score"]) * (a["label"] - b["label"]) > 0

    by_label = {lab: [r["score"] for r in rows if r["label"] == lab] for lab in sorted(set(gold_labels))}

    # Score thresholds: how well does "level >= good" (score >= 55) separate labels >= 2?
    tp = sum(1 for r in rows if r["score"] >= 55 and r["label"] >= 2)
    fp = sum(1 for r in rows if r["score"] >= 55 and r["label"] < 2)
    fn = sum(1 for r in rows if r["score"] < 55 and r["label"] >= 2)

    # ---- 3. Cross-language consistency
    consistency = []
    for a, b in TRANSLATION_PAIRS["cv"]:
        for j in job_names:
            sa = next(r["score"] for r in rows if r["cv"] == a and r["job"] == j)
            sb = next(r["score"] for r in rows if r["cv"] == b and r["job"] == j)
            consistency.append({"kind": "cv", "pair": f"{a} / {b}", "other": j, "score_a": sa, "score_b": sb, "diff": abs(sa - sb)})
    for a, b in TRANSLATION_PAIRS["job"]:
        for c in cv_names:
            sa = next(r["score"] for r in rows if r["cv"] == c and r["job"] == a)
            sb = next(r["score"] for r in rows if r["cv"] == c and r["job"] == b)
            consistency.append({"kind": "job", "pair": f"{a} / {b}", "other": c, "score_a": sa, "score_b": sb, "diff": abs(sa - sb)})

    metrics = {
        "pairs": len(rows),
        "cvs": len(cv_names),
        "jobs": len(job_names),
        "skill_extraction": {"micro_precision": round(micro_p, 3), "micro_recall": round(micro_r, 3),
                             "micro_f1": round(2 * micro_p * micro_r / (micro_p + micro_r), 3)},
        "ranking": {
            "spearman_rho": round(float(rho), 3), "spearman_p": float(f"{rho_p:.2e}"),
            "kendall_tau": round(float(tau), 3), "kendall_p": float(f"{tau_p:.2e}"),
            "top1_accuracy": f"{top1_hits}/{len(cv_names)}",
            "pairwise_accuracy": round(pairwise_ok / pairwise_n, 3), "pairwise_n": pairwise_n,
        },
        "good_fit_threshold_55": {"precision": round(tp / (tp + fp), 3) if tp + fp else None,
                                  "recall": round(tp / (tp + fn), 3) if tp + fn else None,
                                  "tp": tp, "fp": fp, "fn": fn},
        "score_by_label": {str(k): {"n": len(v), "mean": round(mean(v), 1), "min": min(v), "max": max(v)} for k, v in by_label.items()},
        "cross_language": {
            "mean_abs_diff": round(mean(c["diff"] for c in consistency), 2),
            "max_abs_diff": max(c["diff"] for c in consistency),
            "n": len(consistency),
        },
        "per_cv_top_match": per_cv,
    }

    def write_csv(name, data):
        with open(OUT / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)

    write_csv("scores.csv", rows)
    write_csv("skill_extraction.csv", extraction)
    write_csv("cross_language.csv", consistency)
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(json.dumps({k: v for k, v in metrics.items() if k != "per_cv_top_match"}, indent=2))


if __name__ == "__main__":
    main()
