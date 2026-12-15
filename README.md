# KariyerLens

**An AI-powered career development platform for university students.**
Üsküdar University · Software Engineering · Startup Projects in Engineering (2026–2027 Fall)
Sinan Yılmaz (220209041) · Ahmet Said Gültepe (220209005)

KariyerLens analyses a student's CV, compares it with an internship or entry-level job posting, and returns:

- an **explainable compatibility score** (0–100) broken into five weighted components,
- **skill gaps**: matched, weakly evidenced and missing skills (required vs. nice-to-have),
- **personalised recommendations** for the CV and for skill development,
- a **week-by-week development roadmap**.

Everything works in **Turkish and English**: CVs, postings, the interface and the results (a Turkish CV can be matched against an English posting).

> The score shows how well a CV aligns with the stated requirements. It is **not** a probability of being hired.

## Deliverables

| Deliverable | Where |
|---|---|
| Working MVP (web app + API) | `frontend/`, `backend/` |
| System design document | [`docs/system-design.md`](docs/system-design.md) |
| Evaluation report (64 labelled CV–posting pairs, TR/EN) | [`evaluation/README.md`](evaluation/README.md) |
| Example analysis results | [`evaluation/results/examples/`](evaluation/results/examples/) |
| Automated tests (32) | `backend/tests/` |
| Final presentation (14 slides) | Slides deck, with sources in [`docs/presentation/`](docs/presentation/) |

**Headline results:**

| Metric | Result |
|---|---|
| Skill-extraction F1 | 0.995 |
| Spearman ρ, score vs. expected fit | 0.66 |
| Best-scored posting is a best-labelled one | 7 / 8 CVs |
| Score gap between the Turkish and English version of the same document | ≤ 4 points |

---

## Architecture

```
frontend/  React 18 + Vite        bilingual SPA: auth, dashboard, analysis wizard, result report
backend/   Python + FastAPI       REST API, JWT auth, SQLAlchemy ORM
  app/services/
    document.py     PDF (pypdf) / DOCX (python-docx) / TXT text extraction
    text_utils.py   Turkish-aware normalisation, language detection, tokenisation
    skills.py       bilingual taxonomy of ~80 skills with TR/EN aliases and learning resources
    cv_parser.py    sections, contact, education, GPA, experience months, skill evidence, CV quality metrics
    job_parser.py   required vs. preferred skills, minimum years, education fields
    matcher.py      explainable scoring (skill coverage + TF-IDF/cosine similarity + experience + education)
    recommender.py  rule-based recommendations & roadmap; optional LLM personalisation
PostgreSQL         users, CVs, job descriptions, analysis results (SQLite fallback for quick dev)
evaluation/        labelled sample set, evaluate.py, plot_results.py, report
docs/              system design document, presentation sources
samples/           8 CVs and 8 job postings (TR/EN), used by tests, demos and evaluation
```

### How the score is computed

| Component | Weight | How |
|---|---|---|
| Required skills | 45 | Share of required skills found. A skill used in a project/experience earns full credit, one only listed under "Skills" earns 60%, one implied by a related tool (e.g. React → JavaScript) earns 50%. |
| Preferred skills | 15 | Same, for "nice to have" skills. If the posting lists none, the weight moves to required skills. |
| Content similarity | 20 | Mean of two TF-IDF cosine similarities: full text, and language-independent skill tokens only (so TR and EN texts compare fairly). IDF is learned from a bilingual reference corpus. |
| Experience | 10 | Months detected from date ranges vs. the posting's minimum years; projects partially compensate for entry-level roles. |
| Education | 10 | Field-of-study match (TR and EN department names are grouped, e.g. *Bilgisayar Mühendisliği* = *Computer Engineering*). |

Every component is returned with its sub-score and a one-sentence explanation in the chosen language.

### AI recommendations (optional)

KariyerLens can pass the rule-based analysis, together with the CV and posting, to any LLM that offers the common chat-completions API. The LLM writes more specific, CV-aware recommendations, a summary and a roadmap (structured JSON output). It is enabled by three settings: `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL`. The **score is never changed by the LLM**. If any of the three is missing, or the call fails, the deterministic rule-based engine is used, and the result page shows which source produced the advice.

---

## Running locally

### Option A: Docker (PostgreSQL + backend + frontend)

```bash
docker compose up --build
```

Open http://localhost:8180 (the API is also exposed on :8100). To enable AI recommendations, set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` in your environment before running the command.

### Option B: Development servers

Backend (Python 3.11+):

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env        # edit DATABASE_URL, or delete the line to use SQLite
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Frontend (Node 18+):

```bash
cd frontend
npm install
npm run dev                 # http://localhost:5173, /api is proxied to :8000
```

API docs (Swagger): http://localhost:8000/docs

### Tests

```bash
cd backend
.venv/bin/python -m pytest -q
```

32 tests cover:
- TR/EN parsing;
- skill-extraction edge cases: Java vs JavaScript, C vs C++, "go" as a verb, plurals, links;
- date-range merging and required/preferred detection;
- score properties and cross-language consistency;
- evidence rules and recommendation rules;
- PDF/DOCX extraction;
- the LLM path, with a simulated client;
- the full API flow, including authentication and ownership isolation.

They pass on both SQLite and PostgreSQL (`DATABASE_URL=postgresql+psycopg2://... pytest`).

### Evaluation

```bash
backend/.venv/bin/pip install -r evaluation/requirements.txt
backend/.venv/bin/python evaluation/evaluate.py
backend/.venv/bin/python evaluation/plot_results.py
```

See [`evaluation/README.md`](evaluation/README.md) for the method, results and limitations.

---

## REST API

| Method | Path | Description |
|---|---|---|
| POST | `/api/auth/register` | Create account → JWT |
| POST | `/api/auth/login` | Log in → JWT |
| GET/PATCH | `/api/auth/me` | Profile, preferred language |
| POST | `/api/cvs` | Upload CV (multipart: PDF/DOCX/TXT, ≤5 MB) → parsed profile |
| GET/DELETE | `/api/cvs[/{id}]` | List / get / delete CVs |
| POST | `/api/jobs` | Save a job posting → parsed requirements |
| GET/DELETE | `/api/jobs[/{id}]` | List / delete postings |
| POST | `/api/analyses` | `{cv_id, job_id, output_language, use_llm}` → full analysis |
| GET/DELETE | `/api/analyses[/{id}]` | History / report / delete |

## Limitations & next steps

- **Small evaluation set,** labelled by the team. The next step is anonymised real CVs rated by career-centre staff.
- **Taxonomy-based skill extraction.** Skills outside the 77-skill taxonomy are not detected. Multilingual sentence embeddings are a natural complement to TF-IDF.
- **Similarity ceiling** calibrated on the sample set; it needs re-validation on new data.
- **Scanned (image-only) PDFs** are rejected; OCR could be added.
- **LLM recommendations** are tested with a simulated API client. Their quality has not yet been measured against the live API.
