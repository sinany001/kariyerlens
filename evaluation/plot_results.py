"""Draws evaluation/results/evaluation.png from the CSV files written by evaluate.py.

    backend/.venv/bin/python evaluation/plot_results.py           # report figure, 7.2 in wide
    backend/.venv/bin/python evaluation/plot_results.py --slide   # 16:9 slide version, larger type
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results"
LABEL_NAMES = {0: "Not\nrelevant", 1: "Weak", 2: "Good", 3: "Strong"}
FOCAL = "#4F46E5"   # KariyerLens indigo, used for every score mark
GREY = "#6B6B6B"

SLIDE = "--slide" in sys.argv
# (base, annotation, tick) sizes in pt: >= 7 pt in print at 7.2 in, >= 18 pt on a 13.33 in slide.
BASE, NOTE, TICK = (24, 20, 18) if SLIDE else (9, 8, 7)

plt.rcParams.update({
    "font.size": BASE, "axes.titlesize": BASE, "axes.labelsize": BASE, "legend.fontsize": NOTE,
    "xtick.labelsize": TICK, "ytick.labelsize": TICK, "axes.spines.top": False, "axes.spines.right": False,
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

    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(11.4, 4.9) if SLIDE else (7.2, 3.0),
                                     gridspec_kw={"width_ratios": [1.25, 1]})

    # a: score distribution per expected-fit label
    for lab in range(4):
        ys = np.array([int(r["score"]) for r in scores if int(r["label"]) == lab])
        xs = lab + rng.uniform(-0.13, 0.13, len(ys))
        ax_a.scatter(xs, ys, s=60 if SLIDE else 14, color=FOCAL, alpha=0.55, linewidths=0, zorder=2)
        ax_a.hlines(np.median(ys), lab - 0.25, lab + 0.25, color="black", lw=4 if SLIDE else 2, zorder=3)
    ax_a.axhline(55, color=GREY, lw=0.8, ls="--", zorder=1)
    ax_a.text(-0.45, 56.5, "'good fit' level", ha="left", va="bottom", fontsize=NOTE, color=GREY)
    counts = {lab: sum(1 for r in scores if int(r["label"]) == lab) for lab in range(4)}
    names = {0: "None", 1: "Weak", 2: "Good", 3: "Strong"} if SLIDE else LABEL_NAMES
    ax_a.set_xticks(range(4), [f"{names[l]}\nn = {counts[l]}" for l in range(4)])
    ax_a.set_xlim(-0.5, 3.5)
    ax_a.set_ylim(0, 100)
    ax_a.set_xlabel("Expected fit (team label)")
    ax_a.set_ylabel("Compatibility score")
    rho = metrics["ranking"]["spearman_rho"]
    if not SLIDE:  # on the slide the panel titles are slide text
        ax_a.set_title(f"Scores rise with expected fit (Spearman ρ = {rho:.2f})")
        ax_a.text(-0.2, 1.06, "a", transform=ax_a.transAxes, fontsize=BASE + 1, fontweight="bold")

    # b: Turkish vs English version of the same document
    for kind, marker, label in (("cv", "o", "CV translated"), ("job", "^", "Posting translated")):
        rows = [r for r in cross if r["kind"] == kind]
        # score_a is the first name in the pair: TR CV / EN posting; put the Turkish version on x.
        tr = [int(r["score_a"]) if kind == "cv" else int(r["score_b"]) for r in rows]
        en = [int(r["score_b"]) if kind == "cv" else int(r["score_a"]) for r in rows]
        ax_b.scatter(tr, en, s=110 if SLIDE else 22, marker=marker, facecolor=FOCAL if kind == "cv" else "white",
                     edgecolor=FOCAL, linewidths=1, label=label, zorder=2)
    ax_b.plot([0, 100], [0, 100], color=GREY, lw=0.8, ls="--", zorder=1, label="Same score" if SLIDE else None)
    if not SLIDE:
        ax_b.text(20, 92, "dashed line: same score", ha="left", va="top", fontsize=NOTE, color=GREY)
    ax_b.set_xlim(10, 100)
    ax_b.set_ylim(10, 100)
    if not SLIDE:
        ax_b.set_aspect("equal")
    ax_b.set_xlabel("Turkish version" if SLIDE else "Score, Turkish version")
    ax_b.set_ylabel("English version" if SLIDE else "Score, English version")
    diff = metrics["cross_language"]["mean_abs_diff"]
    if not SLIDE:  # the slide carries its key as text beside the chart
        ax_b.legend(loc="lower right", handletextpad=0.3)
    if not SLIDE:
        ax_b.set_title(f"Translations score alike (mean |Δ| = {diff:.1f})")
        ax_b.text(-0.28, 1.06, "b", transform=ax_b.transAxes, fontsize=BASE + 1, fontweight="bold")

    fig.tight_layout(w_pad=2.5)
    out = RESULTS / ("evaluation_slide.png" if SLIDE else "evaluation.png")
    fig.savefig(out, dpi=200 if SLIDE else 400)
    print(out)


if __name__ == "__main__":
    main()
