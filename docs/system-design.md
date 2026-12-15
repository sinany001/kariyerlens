# KariyerLens — System Design Document

**Project:** KariyerLens, an AI-powered career development platform for university students
**Course:** Startup Projects in Engineering, Üsküdar University Software Engineering, 2026–2027 Fall
**Team:** Sinan Yılmaz (220209041), Ahmet Said Gültepe (220209005)
**Version:** 1.0 (MVP)

---

## 1. Purpose and scope

University students preparing for internships and first jobs often cannot tell how well their CV matches a specific posting, which skills are missing, or what to improve first. KariyerLens takes a student's CV and a job posting and returns:
- an explainable compatibility score;
- the skill gaps;
- personalised recommendations;
- a development roadmap.

It works in Turkish and English.

**In scope for the MVP:**
- accounts;
- CV upload (PDF, DOCX, TXT) and parsing;
- job-posting parsing;
- matching and scoring;
- skill-gap analysis;
- rule-based recommendations, with optional LLM personalisation;
- analysis history;
- a bilingual web interface.

**Out of scope:**
- scraping job boards;
- CV editing or generation;
- recruiter-facing features;
- predicting hiring outcomes. The score measures alignment with stated requirements, not the probability of being hired.

## 2. Requirements

### 2.1 Functional requirements

| ID | Requirement | Where it is implemented |
|---|---|---|
| FR-1 | A student can register, log in and log out; sessions use tokens. | `routers/auth.py`, `auth.py` |
| FR-2 | A student can upload a CV as PDF, DOCX or TXT (≤ 5 MB). The system extracts its text and rejects unreadable files with a clear message. | `routers/cvs.py`, `services/document.py` |
| FR-3 | The system extracts the CV's sections, contact links, education (degree, field, GPA), experience in months, and skills with an evidence level. | `services/cv_parser.py` |
| FR-4 | A student can save a job posting (title, company, text). The system extracts required skills, preferred skills, minimum years and education fields. | `routers/jobs.py`, `services/job_parser.py` |
| FR-5 | The system computes a 0–100 compatibility score with a per-component breakdown and an explanation for each component. | `services/matcher.py` |
| FR-6 | The system lists matched, weakly evidenced and missing skills, each marked required or preferred. | `services/matcher.py` |
| FR-7 | The system generates prioritised recommendations and a phased development roadmap. | `services/recommender.py` |
| FR-8 | CVs, postings and results work in Turkish and English, in any combination. The student chooses the language of the results. | `text_utils.py`, `skills.py`, `i18n.jsx` |
| FR-9 | A student can see past analyses, re-open them, and delete CVs and postings. | `routers/analyses.py`, `Dashboard.jsx`, `Library.jsx` |
| FR-10 | When an LLM is configured, recommendations are personalised by the LLM. The score itself is never changed by it. | `services/recommender.py` |

### 2.2 Non-functional requirements

| ID | Requirement | How it is met |
|---|---|---|
| NFR-1 Explainability | Every point of the score can be traced to a component and a sentence. | Breakdown with weight, sub-score, points and explanation |
| NFR-2 Determinism | The same input gives the same score. | Scoring is rule- and statistics-based; the LLM only writes advice |
| NFR-3 Privacy | A user only ever sees their own data. | Ownership check on every query (returns 404 otherwise); tested in `test_api.py` |
| NFR-4 Security | Passwords are never stored in plain text; tokens expire. | PBKDF2-SHA256 with 310,000 iterations and a per-user salt; JWT (HS256) valid for 24 h |
| NFR-5 Availability of advice | Recommendations still appear if the LLM is down. | Rule-based fallback on any API error, refusal or invalid output |
| NFR-6 Performance | An analysis without the LLM finishes in under 1 s. | Pure-Python pipeline; the LLM call runs in a worker thread |
| NFR-7 Usability | Works on phones and desktops, in light and dark mode. | Responsive CSS (tested at 375 px), `prefers-color-scheme` |
| NFR-8 Portability | Runs with one command. | Docker Compose: PostgreSQL + API + nginx/React |

## 3. Architecture

```mermaid
flowchart LR
    U[Student<br/>browser] -->|HTTPS| FE[React SPA<br/>Vite build, served by nginx]
    FE -->|/api REST + JWT| API[FastAPI backend]
    API --> AUTH[Auth<br/>PBKDF2 + JWT]
    API --> PIPE[Analysis pipeline]
    subgraph PIPE[Analysis pipeline]
      DOC[document.py<br/>PDF/DOCX/TXT → text] --> CVP[cv_parser.py]
      JP[job_parser.py]
      CVP --> M[matcher.py<br/>explainable score]
      JP --> M
      M --> R[recommender.py<br/>rules + optional LLM]
      SK[(skills.py<br/>77 skills, TR/EN aliases)] -.-> CVP
      SK -.-> JP
      CORP[(reference corpus<br/>18 TR/EN postings)] -.-> M
    end
    API --> DB[(PostgreSQL<br/>users, cvs, job_descriptions, analyses)]
    R -.optional.-> LLM[LLM API<br/>structured JSON output]
```

The system has three tiers:
- **Presentation:** a React single-page app.
- **Application:** a stateless FastAPI service.
- **Data:** PostgreSQL, with SQLite as a zero-setup option for development.

The analysis pipeline is plain Python modules with no web dependencies. It is tested directly and also run by the offline evaluation script (`evaluation/evaluate.py`).

### 3.1 Technology choices

| Layer | Choice | Reason |
|---|---|---|
| Frontend | React 18 + Vite, React Router | Component model suits a dashboard plus wizard; Vite gives fast builds. No UI library, to keep the bundle small (64 kB gzip). |
| Backend | Python 3.11, FastAPI, Pydantic | Python gives direct access to NLP and ML libraries; FastAPI provides validation and OpenAPI docs (`/docs`) automatically. |
| ORM / DB | SQLAlchemy 2, PostgreSQL 16 | JSON columns hold the parsed profiles and results; the same code runs on SQLite for development. |
| Documents | pypdf, python-docx | Pure-Python libraries; no system dependencies. |
| NLP / matching | scikit-learn (TF-IDF), custom taxonomy | Transparent, explainable, and works offline. |
| LLM | Any chat-completions compatible API, called with httpx | No vendor lock-in; structured JSON output; rule-based fallback on any failure. |
| Deployment | Docker Compose, nginx | One-command start; nginx serves the SPA and proxies `/api`. |

## 4. Data model

```mermaid
erDiagram
    USERS ||--o{ CVS : uploads
    USERS ||--o{ JOB_DESCRIPTIONS : saves
    USERS ||--o{ ANALYSES : runs
    CVS ||--o{ ANALYSES : "analysed in"
    JOB_DESCRIPTIONS ||--o{ ANALYSES : "analysed in"

    USERS {
        int id PK
        string email UK
        string full_name
        string password_hash
        string preferred_language "tr | en"
        datetime created_at
    }
    CVS {
        int id PK
        int user_id FK
        string filename
        string language "detected"
        text raw_text
        json parsed "sections, skills+evidence, education, experience, quality"
        datetime created_at
    }
    JOB_DESCRIPTIONS {
        int id PK
        int user_id FK
        string title
        string company
        string language
        text raw_text
        json parsed "required/preferred skills, min_years, fields"
        datetime created_at
    }
    ANALYSES {
        int id PK
        int user_id FK
        int cv_id FK
        int job_id FK
        string output_language
        float score
        json result "breakdown, skills, recommendations, roadmap"
        string recommendation_source "rules | llm"
        datetime created_at
    }
```

Deleting a user, CV or posting cascades to its analyses.

**Re-parsing at analysis time.** Every analysis re-parses the stored text of the CV and the posting, and saves the result. CVs uploaded before a parser improvement therefore benefit from it automatically.

- **Why JSON columns:** parsed profiles and results are documents that are read and written as a whole and never queried field by field, so JSON keeps the schema small and lets the analysis format evolve without migrations.
- **Why the uploaded file is not kept:** only the extracted text is stored. This reduces storage and privacy exposure.

## 5. Analysis pipeline

### 5.1 Sequence

```mermaid
sequenceDiagram
    actor S as Student
    participant FE as React app
    participant API as FastAPI
    participant P as Pipeline
    participant DB as PostgreSQL
    participant L as LLM API (optional)

    S->>FE: Upload CV (PDF/DOCX/TXT)
    FE->>API: POST /api/cvs (multipart)
    API->>P: extract_text → parse_cv
    API->>DB: INSERT cvs (raw_text, parsed)
    S->>FE: Paste job posting
    FE->>API: POST /api/jobs
    API->>P: parse_job
    API->>DB: INSERT job_descriptions
    S->>FE: Run analysis (language, AI on/off)
    FE->>API: POST /api/analyses
    API->>P: match(cv, job) → score + breakdown + skills
    P->>P: rule_based recommendations + roadmap
    opt LLM configured and enabled
        P->>L: CV + posting + analysis (JSON schema output)
        L-->>P: summary, recommendations, roadmap
    end
    API->>DB: INSERT analyses
    API-->>FE: result
    FE-->>S: Score ring, breakdown, skill chips, advice, roadmap
```

### 5.2 Text normalisation and language detection

Turkish and English spellings are made comparable by **folding** the text:
- Turkish letters are mapped to ASCII (ç→c, ğ→g, ı/İ→i, ö→o, ş→s, ü→u) *before* lower-casing, which avoids the dotted/dotless i problem.
- Dashes and bullet characters are normalised.

The language is detected from Turkish-specific letters plus frequent function words in each language.

### 5.3 Skill taxonomy and extraction

`skills.py` defines 77 skills in 11 categories, from programming languages to soft skills and spoken languages. Each skill has:
- display names in both languages;
- aliases in both languages;
- a learning resource in both languages;
- *related* skills; for example, React implies JavaScript.

**Matching rules:**
- **Word boundaries keep similar names apart.** `+` and `#` count as word characters, so *Java* ≠ *JavaScript* and *C* ≠ *C++*. An apostrophe ends a word, so *Python'da* still matches Python.
- **Turkish suffixes are allowed** on aliases marked with `*`: *veritabanı\** also matches *veritabanları*.
- **English plurals are allowed:** *REST APIs*.
- **Ambiguous aliases count only in list context.** *go*, *R*, *rest* and *cloud* match only between list separators, as in "Python, Go, R".
- **Links and e-mail addresses are removed first,** so *github.com/user* is not read as the Git skill.

**Evidence levels.** Each skill in a CV gets an evidence level that says how convincingly the CV shows it:

| Level | Condition | Credit |
|---|---|---|
| demonstrated | Appears in Experience or Projects | 1.0 |
| supported | In Certificates or Activities; a language in Languages; or a more specific related tool is demonstrated | 0.8 |
| mentioned | The CV has no recognisable sections | 0.75 |
| listed | Only in the Skills list or the summary | 0.6 |
| related | The skill itself is absent, but a skill that implies it is present | 0.5 × that skill's credit |

**Postings.** Required and preferred skills are separated by headings ("Requirements" / "Aranan Nitelikler" vs. "Nice to have" / "Tercih Sebepleri"). Cues within a line ("is a plus", "tercih sebebidir") also mark a skill as preferred. If a skill appears as both, it counts as required.

### 5.4 Compatibility score

The score is a weighted sum of five components, each with a sub-score between 0 and 1:

| Component | Weight | Sub-score |
|---|---|---|
| Required skills | 45 | Mean credit over the required skills |
| Preferred skills | 15 | Mean credit over the preferred skills. If none are listed, the weight moves to required skills. |
| Content similarity | 20 | min(1, sim / 0.50), where sim is the hybrid TF-IDF cosine (below) |
| Experience | 10 | Months ÷ (minimum years × 12); projects compensate up to 0.5. Entry-level roles: 6 months of experience plus projects. |
| Education | 10 | 1.0 if the field matches (TR/EN department names are grouped), 0.6 if the field is not relevant, 0.2 if no education is found |

**Hybrid similarity.** sim is the mean of two cosine similarities, each computed with TF-IDF whose IDF is learned from a bilingual reference corpus of 18 postings:
1. **Full text:** folded words plus skill tokens. This captures domain vocabulary.
2. **Skill tokens only:** language-independent, so a Turkish CV and an English posting compare fairly.

Without the second term, the same CV scored up to 16 points apart in Turkish and English. With it, the difference is at most 4 (see `evaluation/README.md`).

**Score bands:**

| Score | Band |
|---|---|
| ≥ 75 | strong |
| ≥ 55 | good |
| ≥ 35 | partial |
| < 35 | low |

### 5.5 Recommendations and roadmap

**Rule-based engine (always runs).** It produces recommendations sorted by priority:

| Priority | Recommendations |
|---|---|
| High | Learn each missing required technical skill, with a concrete resource. Add a Projects section if the CV has none. |
| Medium | Prove each weakly evidenced skill in a project bullet. Add evidence for missing soft skills. Quantify achievements. Add a GitHub link. Submit the CV in the posting's language. |
| Low | Nice-to-have skills, a summary section, a LinkedIn link, action verbs, CV length. |

The roadmap has three phases over about nine weeks:
1. Close the gaps, or strengthen the evidence (weeks 1–3).
2. Build a portfolio project that combines the gap skills (weeks 4–7).
3. Explore the preferred skills and apply (weeks 8–9).

**LLM personalisation (optional).** The CV, the posting and the analysis are sent to the LLM with a system prompt and a JSON schema. The prompt tells it to:
- refer to the student's real projects;
- never invent experience;
- never change the score;
- write in the selected language.

The output is validated against the schema. Any failure falls back to the rule-based result, and `recommendation_source` records which engine produced the advice.

## 6. REST API

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/auth/register` | – | Create an account. Returns a JWT and the user. |
| POST | `/api/auth/login` | – | Log in. Returns a JWT and the user. |
| GET / PATCH | `/api/auth/me` | JWT | Read the profile; change the name or preferred language. |
| POST | `/api/cvs` | JWT | Upload a CV (multipart). Returns the parsed profile. |
| GET | `/api/cvs`, `/api/cvs/{id}` | JWT | List CVs, or get one with its text. |
| DELETE | `/api/cvs/{id}` | JWT | Delete a CV and its analyses. |
| POST / GET | `/api/jobs` | JWT | Save a posting / list postings. |
| DELETE | `/api/jobs/{id}` | JWT | Delete a posting and its analyses. |
| POST | `/api/analyses` | JWT | `{cv_id, job_id, output_language?, use_llm?}`. Returns the analysis. |
| GET | `/api/analyses`, `/api/analyses/{id}` | JWT | History / one report. |
| DELETE | `/api/analyses/{id}` | JWT | Delete an analysis. |
| GET | `/api/health` | – | Liveness, and whether the LLM is configured. |

**Error responses.** Errors use HTTP status codes with a short machine-readable `detail` (e.g. `email_taken`, `invalid_credentials`, `file_too_large`), which the frontend translates. The interactive OpenAPI documentation is served at `/docs`.

## 7. User interface

| Screen | Purpose |
|---|---|
| Landing | Product pitch, four feature cards, register and login tabs |
| Dashboard | Statistics (number of analyses, average score, best match, CV count) and recent analyses |
| New analysis | Three-step wizard: (1) choose or drag-drop a CV, (2) choose or paste a posting, (3) choose the result language and AI option, then run |
| Result | Score ring with band and disclaimer, breakdown bars with explanations, CV profile, skill chips (matched / weak / missing, required / preferred, evidence), recommendations by priority, roadmap timeline, print-to-PDF |
| Library | Manage CVs and postings |

**Interface details:**
- **Language toggle:** TR/EN in the header. The choice is saved in the browser and in the user profile.
- **Theme and layout:** light and dark themes follow the operating system. The layout is responsive down to 375 px.

## 8. Security and privacy

- **Passwords:** PBKDF2-HMAC-SHA256, 310k iterations, 16-byte random salt, constant-time comparison.
- **Sessions:** JWT (HS256), 24 h expiry, secret from the environment. The frontend clears the token on any 401.
- **Access control:** every CV, posting and analysis query checks ownership. Another user's ID returns 404, which also hides whether the resource exists.
- **Uploads:** size limit, extension whitelist, text-only extraction (no file is stored, nothing is executed).
- **CORS:** limited to the configured frontend origin.
- **LLM:** the CV is sent to the LLM only when the server has a key and the student leaves the option on.

## 9. Deployment

```mermaid
flowchart LR
    B[Browser] -->|:8180| N[nginx<br/>frontend container]
    N -->|/api → :8000| A[uvicorn FastAPI<br/>backend container]
    A --> P[(postgres:16<br/>db container, volume pgdata)]
```

- **Start:** `docker compose up --build` builds and starts all three containers. The backend waits for the database health check, and the tables are created on start.
- **Configuration** comes from environment variables: `DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`.
- **Development:** `uvicorn --reload` and `npm run dev`; Vite proxies `/api` to the backend.

## 10. Testing and quality

| Level | What | Where |
|---|---|---|
| Unit | Folding, language detection, skill-alias edge cases, sections, date-range merging, evidence levels, CV quality metrics, required vs. preferred detection, PDF/DOCX extraction | `tests/test_parsing.py` |
| Algorithm | Score equals the sum of its components, ranking sanity, cross-language consistency, disjoint gap lists, output language, recommendations and roadmap rules | `tests/test_matching.py` |
| LLM integration | Request shape, full CV sent, fallback on refusal, truncated or invalid output, HTTP and network errors, incomplete configuration (simulated endpoint) | `tests/test_llm.py` |
| API | Full flow, authentication, ownership isolation, login, file rejection, re-parsing of stored CVs | `tests/test_api.py` |
| Evaluation | 64 labelled pairs: skill-extraction precision and recall, Spearman ρ, top-1 accuracy, cross-language score difference | `evaluation/` |

All 38 tests pass on SQLite and PostgreSQL. The end-to-end flow was also checked manually in the browser, at desktop and mobile widths.

## 11. Development process

The project followed the incremental plan from the proposal:

| Stage (proposal) | Delivered |
|---|---|
| 1. Requirements and system design | This document |
| 2. Database and backend structure | SQLAlchemy models, FastAPI routers, authentication |
| 3. CV upload and text extraction | `document.py`, upload endpoint, drag-and-drop UI |
| 4. CV analysis and job matching | `cv_parser.py`, `job_parser.py`, `matcher.py` |
| 5. Skill-gap analysis and AI recommendations | `recommender.py` (rules and LLM) |
| 6. Dashboard, TR/EN support, testing the MVP | React app, i18n, 38 tests, evaluation report |

Source control is Git. Each stage was verified by tests, and the matching was improved in response to the evaluation results; the before and after figures are in `evaluation/README.md`.

## 12. Known limitations and future work

- **Taxonomy-bound extraction.** Unknown skills are not detected. Possible next steps: multilingual sentence embeddings for synonyms and similarity, and a learned skill extractor.
- **Small evaluation set** labelled by the team. Next step: real anonymised CVs rated by career-centre staff.
- **Similarity ceiling** calibrated on the sample set; it needs re-validation on new data.
- **Scanned PDFs** are rejected; OCR is a possible extension.
- **Product features:** CV rewriting suggestions per bullet, job-board integration, progress tracking across re-analyses, and career-centre (B2B) dashboards.
