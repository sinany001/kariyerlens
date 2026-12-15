# KariyerLens — Evaluation Report

This report evaluates the KariyerLens MVP on a set of sample CVs and job postings in Turkish and English. It covers skill extraction, the compatibility score, cross-language consistency and the quality of the generated advice. Everything here can be reproduced:

```bash
backend/.venv/bin/pip install -r evaluation/requirements.txt   # matplotlib, for the figure only
backend/.venv/bin/python evaluation/evaluate.py                 # writes results/*.csv and metrics.json
backend/.venv/bin/python evaluation/plot_results.py             # writes results/evaluation.png
```

## 1. Data set

| | Turkish | English | Total |
|---|---|---|---|
| CVs (`samples/cv_*.txt`) | 4 | 4 | 8 |
| Job postings (`samples/job_*.txt`) | 4 | 4 | 8 |
| CV–posting pairs | | | 64 |

The CVs are synthetic student profiles from six domains: web development (Ayşe), Java beginner (Mehmet), data science / ML (Zeynep), backend / DevOps (Can), mobile (Elif), cybersecurity (Deniz) and embedded systems (Burak). The postings are internship or entry-level roles in the same domains.

Two documents have an exact translation in the other language, so cross-language behaviour can be measured directly:
- **CV:** `cv_tr_ayse` ↔ `cv_en_ayse`
- **Posting:** `job_en_frontend_intern` ↔ `job_tr_frontend_intern`

**Ground truth.** Before running the system, the team wrote down:
- **An expected fit for every pair** (`labels.csv`), on four levels: 0 = not relevant, 1 = weak, 2 = good, 3 = strong.
- **The skills a human reader finds in each CV** (`gold_skills.json`), using the platform's skill IDs.

The labels are the team's judgement, not ratings from recruiters or a career centre (see §7).

## 2. Skill extraction

The extractor's output was compared with the hand-annotated skills of each CV (97 skills in total).

| Metric (micro-averaged) | Value |
|---|---|
| Precision | **1.00** |
| Recall | **0.99** |
| F1 | **0.995** |

The only miss: "Designed PostgreSQL schemas" in Can's CV is not recognised as *database design*. Per-CV results are in `results/skill_extraction.csv`.

**Bugs found and fixed during evaluation.** The first run scored precision 0.989 and recall 0.969. It exposed three bugs, each fixed and covered by a regression test in `backend/tests/test_parsing.py`:
- **English plurals were not matched:** "Integrated REST APIs" did not match the REST API skill.
- **The single-letter language R was not detected** in a list such as "Python, R, SQL".
- **A GitHub profile link was read as the Git skill.** Links and e-mail addresses are now removed before skills are extracted.

## 3. Compatibility score

![Evaluation results](results/evaluation.png)

*Figure. (a) Compatibility score of all 64 CV–posting pairs, grouped by the team's expected-fit label. Each dot is one pair; the black bar is the median; n is the number of pairs per label. The dashed line is the score of 55, from which the interface reports "good fit". (b) The scores of 16 pairs, each computed once with the Turkish and once with the English version of the same document. Filled circles: the CV is translated (8 postings). Open triangles: the posting is translated (8 CVs).*

| Metric | Value |
|---|---|
| Spearman ρ (score vs. expected label, 64 pairs) | **0.66** (p = 2.6 × 10⁻⁹) |
| Kendall τ | 0.56 (p = 1.9 × 10⁻⁸) |
| Pairwise ordering accuracy within each CV ¹ | **84.7 %** (124 pairs) |
| Top-1 accuracy: best-scored posting is a best-labelled one | **7 / 8 CVs** |
| "Good fit" (score ≥ 55) vs. label ≥ 2: precision / recall | **1.00 / 1.00** (12 pairs) |

¹ For two postings with different labels, the posting with the higher label also gets the higher score.

Mean score per label:

| Expected fit | n | Mean | Range |
|---|---|---|---|
| 0 — not relevant | 37 | 30.9 | 13–54 |
| 1 — weak | 15 | 39.1 | 21–54 |
| 2 — good | 2 | 65.0 | 64–66 |
| 3 — strong | 10 | 81.1 | 68–95 |

**What works.** Every pair the team expected to be a good or strong fit scores above 55, and no other pair does. Each specialist CV (Zeynep, Can, Elif, Deniz, Burak) gets its highest score on its own domain, with scores of 81–95.

**Where it falls short.**
- **Not relevant vs. weak.** Scores for labels 0 and 1 overlap (both up to 54), which is why ρ is 0.66 and not higher. The weak and not-relevant pairs mostly share only generic skills (Git, English, Linux) with the posting, and the score does not separate these finely. In the interface, both fall into the "partial" or "low" bands, which is the intended message.
- **Top-1 miss.** Mehmet, the beginner Java student, scores highest (40) on the embedded-engineer posting (label 0). His C++, Linux and Python overlap that posting's requirements, and none of his postings has a label above 1. The ranking of a CV with no good match is not very meaningful. The team label for this pair is debatable.

## 4. Cross-language consistency

The same content in two languages should get the same score. This is the core bilingual goal of the project.

| | Before fix | After fix |
|---|---|---|
| Mean absolute score difference (16 pairs) | 6.9 | **1.5** |
| Largest difference | 16 | **4** |

The first version computed content similarity only on the full text (TF-IDF + cosine). Words like *uygulama* vs. *application* never match across languages, so same-language pairs got an advantage of up to 16 points.

Content similarity is now the average of two TF-IDF cosine similarities:
1. **Full text:** words plus canonical skill tokens. This captures domain vocabulary.
2. **Skill tokens only:** one language-independent token per skill mention (e.g. `skill_machine_learning` for both *makine öğrenmesi* and *machine learning*).

`backend/tests/test_matching.py::test_translated_cv_scores_consistently` keeps the difference at 6 points or less.

**IDF from a reference corpus.** Fitting TF-IDF on only the two compared documents gives terms that appear in both the *lowest* weight, because they occur in every document. IDF is therefore learned from a reference corpus of 18 Turkish and English postings (`backend/app/data/reference_corpus.json`) plus the two documents.

## 5. Calibration

The raw similarity is divided by a ceiling and capped at 1, so a strong pair can earn the full 20 points. The ceiling was chosen on this sample set:

| Ceiling | Spearman ρ | Pairwise acc. | "Good fit" precision |
|---|---|---|---|
| 0.40 | 0.673 | 0.847 | 0.80 |
| 0.45 | 0.665 | 0.847 | 0.86 |
| **0.50 (used)** | 0.662 | 0.847 | 1.00 |
| 0.55 | 0.655 | 0.847 | 1.00 |

The ranking is insensitive to this choice (ρ varies by 0.02). The ceiling only shifts where scores sit relative to the "good fit" level of 55. The value was **tuned on the same data that is evaluated here**, so the threshold precision is optimistic and must be re-checked on new data. All other parameters were set before the evaluation:
- the component weights: 45 / 15 / 20 / 10 / 10;
- the evidence credits: 1.0 / 0.8 / 0.75 / 0.6;
- the related-skill credit: 0.5.

These fixed parameters are documented in `backend/app/services/matcher.py`.

## 6. Quality of recommendations

The full outputs of three example analyses are in `results/examples/`:

| Example | Score | Language | What the analysis shows |
|---|---|---|---|
| Zeynep (TR CV) → ML intern (EN) | 88 | Turkish | Strong fit. The only gap is LLMs (nice to have). Advice is to show TensorFlow and Git in a project and to submit an English CV. |
| Ayşe (TR CV) → Frontend intern (EN) | 68 | English | Good fit. HTML/CSS is listed but not demonstrated, the posting asks for communication, and testing and UI/UX are nice-to-haves. |
| Mehmet (EN CV) → Junior backend (EN) | 21 | English | Low fit. Ten skills are missing; the roadmap begins with Spring Boot, PostgreSQL and database design, then a portfolio project. |

**Bugs found and fixed while reviewing these outputs.** Each is covered by a test in `test_matching.py`:
- **A specific tool now counts as evidence for the broader skill.** Zeynep's CV mentions *makine öğrenmesi* only in her summary, but she built a scikit-learn model during her internship. That evidence now counts for machine learning, so ML is no longer flagged as weakly evidenced.
- **Missing soft skills get CV advice, not study items.** Missing communication was a "high priority: learn Communication" item. Soft skills and languages are now advice to add evidence to the CV, and are left out of the study roadmap.
- **The first roadmap phase is titled by its content.** It is "Close the critical gaps" only when technical skills are missing, and "Strengthen your evidence" otherwise.

**LLM-personalised recommendations.** When an LLM endpoint is configured, the LLM rewrites the advice using the CV and the posting. The score itself is never changed. This path is covered by tests with a simulated endpoint (`backend/tests/test_llm.py`), which check:
- the request format;
- that the full CV is sent;
- the fallback to rule-based advice on refusal, invalid output or network errors.

It was **not run against the live API** in this evaluation because no key was available. Its advice quality has therefore not been measured.

## 7. Limitations and next steps

1. **Small, self-labelled data.** 8 CVs, 8 postings and labels written by the project team. The next step is 30 or more real (anonymised) student CVs, rated independently by career-centre staff, with inter-rater agreement reported.
2. **Ceiling tuned on the test data** (§5). Use a separate validation split once more data exists.
3. **Taxonomy coverage.** Skills outside the 77-skill taxonomy are not detected. Multilingual sentence embeddings could complement TF-IDF for similarity and synonyms.
4. **Synthetic text.** Real CVs have more varied layouts, and PDFs exported from design tools may extract poorly. Scanned PDFs are rejected; adding OCR is a possible extension.
5. **The score is not a hiring probability**, and it has not been validated against hiring outcomes. The interface states this on every result.
