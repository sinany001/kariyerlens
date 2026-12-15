"""Draws evaluation/results/evaluation.png from the CSV files written by evaluate.py.

    backend/.venv/bin/python evaluation/plot_results.py
"""
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results"
LABEL_NAMES = {0: "Not\nrelevant", 1: "Weak", 2: "Good", 3: "Strong"}
FOCAL = "#4F46E5"   # KariyerLens indigo, used for every score mark
GREY = "#6B6B6B"

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlelocation": "left", "legend.frameon": False, "savefig.dpi": 400, "savefig.bbox": "tight",
    "xtick.direction": "out", "ytick.direction": "out",
})


def read(name):
    with open(RESULTS / name) as f:
        return list(csv.DictReader(f))


def main():
    scores = read("scores.csv")
    cross = read("cross_language.csv")
    metrics = json.loads((RESULTS / "metrics.json").read_text())
    rng = np.random.default_rng(7)

    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw={"width_ratios": [1.25, 1]})

    # a: score distribution per expected-fit label
    for lab in range(4):
        ys = np.array([int(r["score"]) for r in scores if int(r["label"]) == lab])
        xs = lab + rng.uniform(-0.13, 0.13, len(ys))
        ax_a.scatter(xs, ys, s=14, color=FOCAL, alpha=0.55, linewidths=0, zorder=2)
        ax_a.hlines(np.median(ys), lab - 0.25, lab + 0.25, color="black", lw=2, zorder=3)
    ax_a.axhline(55, color=GREY, lw=0.8, ls="--", zorder=1)
    ax_a.text(3.45, 56.5, "'good fit' level", ha="right", va="bottom", fontsize=8, color=GREY)
    counts = {lab: sum(1 for r in scores if int(r["label"]) == lab) for lab in range(4)}
    ax_a.set_xticks(range(4), [f"{LABEL_NAMES[l]}\nn = {counts[l]}" for l in range(4)])
    ax_a.set_xlim(-0.5, 3.5)
    ax_a.set_ylim(0, 100)
    ax_a.set_xlabel("Expected fit (team label)")
    ax_a.set_ylabel("Compatibility score")
    rho = metrics["ranking"]["spearman_rho"]
    ax_a.set_title(f"Scores rise with expected fit (Spearman ρ = {rho:.2f})")
    ax_a.text(-0.2, 1.06, "a", transform=ax_a.transAxes, fontsize=10, fontweight="bold")

    # b: Turkish vs English version of the same document
    for kind, marker, label in (("cv", "o", "CV translated"), ("job", "^", "Posting translated")):
        rows = [r for r in cross if r["kind"] == kind]
        # score_a is the first name in the pair: TR CV / EN posting; put the Turkish version on x.
        tr = [int(r["score_a"]) if kind == "cv" else int(r["score_b"]) for r in rows]
        en = [int(r["score_b"]) if kind == "cv" else int(r["score_a"]) for r in rows]
        ax_b.scatter(tr, en, s=22, marker=marker, facecolor=FOCAL if kind == "cv" else "white",
                     edgecolor=FOCAL, linewidths=1, label=label, zorder=2)
    ax_b.plot([0, 100], [0, 100], color=GREY, lw=0.8, ls="--", zorder=1)
    ax_b.text(20, 92, "dashed line: same score", ha="left", va="top", fontsize=8, color=GREY)
    ax_b.set_xlim(10, 100)
    ax_b.set_ylim(10, 100)
    ax_b.set_aspect("equal")
    ax_b.set_xlabel("Score, Turkish version")
    ax_b.set_ylabel("Score, English version")
    diff = metrics["cross_language"]["mean_abs_diff"]
    ax_b.set_title(f"Translations score alike (mean |Δ| = {diff:.1f})")
    ax_b.legend(loc="lower right", handletextpad=0.3)
    ax_b.text(-0.28, 1.06, "b", transform=ax_b.transAxes, fontsize=10, fontweight="bold")

    fig.tight_layout(w_pad=2.5)
    fig.savefig(RESULTS / "evaluation.png")
    print(RESULTS / "evaluation.png")


if __name__ == "__main__":
    main()
