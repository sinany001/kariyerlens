import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useI18n } from "../i18n.jsx";
import { formatDate } from "./Dashboard.jsx";

function errorText(err, t) {
  return t(err.detail) !== err.detail ? t(err.detail) : err.detail || t("error");
}

function Steps({ step }) {
  const { t } = useI18n();
  return (
    <ol className="steps">
      {["step1", "step2", "step3"].map((k, i) => (
        <li key={k} className={i === step ? "active" : i < step ? "done" : ""}>
          <span>{i < step ? "✓" : i + 1}</span>
          {t(k)}
        </li>
      ))}
    </ol>
  );
}

function CvStep({ cvs, setCvs, cvId, setCvId }) {
  const { t, lang } = useI18n();
  const input = useRef();
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const upload = async (file) => {
    if (!file) return;
    setError("");
    setBusy(true);
    try {
      const cv = await api.uploadCv(file);
      setCvs([cv, ...cvs]);
      setCvId(cv.id);
    } catch (err) {
      setError(errorText(err, t));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="stack">
      <p className="muted">{t("chooseCv")}</p>
      <div
        className={`dropzone ${drag ? "drag" : ""}`}
        onClick={() => input.current.click()}
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); upload(e.dataTransfer.files[0]); }}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => e.key === "Enter" && input.current.click()}
      >
        <input ref={input} type="file" accept=".pdf,.docx,.txt" hidden onChange={(e) => upload(e.target.files[0])} />
        {busy ? (
          <><span className="spinner" /><span>{t("uploading")}</span></>
        ) : (
          <>
            <svg viewBox="0 0 24 24" width="32" height="32" aria-hidden="true">
              <path d="M12 16V4m0 0l-5 5m5-5l5 5M4 16v3a1 1 0 001 1h14a1 1 0 001-1v-3" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <b>{t("uploadCv")}</b>
            <span className="muted small-text">{t("dropHere")} · {t("maxSize")}</span>
          </>
        )}
      </div>
      {error && <div className="alert error">{error}</div>}
      {cvs.length > 0 && (
        <div className="choices">
          {cvs.map((cv) => (
            <button key={cv.id} className={`choice ${cvId === cv.id ? "selected" : ""}`} onClick={() => setCvId(cv.id)}>
              <b className="ellipsis">{cv.filename}</b>
              <span className="muted small-text">
                {cv.language.toUpperCase()} · {t("skillsFound", { n: Object.keys(cv.parsed.skills).length })} · {formatDate(cv.created_at, lang)}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function JobStep({ jobs, setJobs, jobId, setJobId }) {
  const { t, lang } = useI18n();
  const [showForm, setShowForm] = useState(jobs.length === 0);
  const [form, setForm] = useState({ title: "", company: "", text: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { if (jobs.length === 0) setShowForm(true); }, [jobs.length]);

  const save = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const job = await api.createJob(form);
      setJobs([job, ...jobs]);
      setJobId(job.id);
      setShowForm(false);
      setForm({ title: "", company: "", text: "" });
    } catch (err) {
      setError(errorText(err, t));
    } finally {
      setBusy(false);
    }
  };

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <div className="stack">
      <div className="row-between">
        <p className="muted">{t("chooseJob")}</p>
        {!showForm && <button className="btn ghost small" onClick={() => setShowForm(true)}>+ {t("newJob")}</button>}
      </div>
      {showForm && (
        <form className="form card inset" onSubmit={save}>
          <div className="grid-2">
            <label>{t("jobTitle")}<input value={form.title} onChange={set("title")} required minLength={2} /></label>
            <label>{t("company")}<input value={form.company} onChange={set("company")} /></label>
          </div>
          <label>
            {t("jobText")}
            <textarea rows={10} value={form.text} onChange={set("text")} placeholder={t("jobTextPh")} required minLength={50} />
          </label>
          {error && <div className="alert error">{error}</div>}
          <div className="row-end">
            {jobs.length > 0 && <button type="button" className="btn ghost" onClick={() => setShowForm(false)}>{t("back")}</button>}
            <button className="btn primary" disabled={busy}>{busy ? t("saving") : t("saveJob")}</button>
          </div>
        </form>
      )}
      {jobs.length > 0 && (
        <div className="choices">
          {jobs.map((job) => {
            const req = Object.keys(job.parsed.required_skills).length;
            const pref = Object.keys(job.parsed.preferred_skills).length;
            return (
              <button key={job.id} className={`choice ${jobId === job.id ? "selected" : ""}`} onClick={() => setJobId(job.id)}>
                <b className="ellipsis">{job.title}{job.company ? ` · ${job.company}` : ""}</b>
                <span className="muted small-text">
                  {job.language.toUpperCase()} · {req} {t("required")} / {pref} {t("preferred")} · {formatDate(job.created_at, lang)}
                </span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function NewAnalysis() {
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [cvs, setCvs] = useState(null);
  const [jobs, setJobs] = useState(null);
  const [cvId, setCvId] = useState(null);
  const [jobId, setJobId] = useState(null);
  const [outLang, setOutLang] = useState(lang);
  const [useLlm, setUseLlm] = useState(true);
  const [llmAvailable, setLlmAvailable] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.listCvs(), api.listJobs(), api.health()]).then(([c, j, h]) => {
      setCvs(c);
      setJobs(j);
      setLlmAvailable(h.llm);
      if (c[0]) setCvId(c[0].id);
      if (j[0]) setJobId(j[0].id);
    });
  }, []);

  useEffect(() => setOutLang(lang), [lang]);

  if (!cvs || !jobs) return <div className="center-spinner"><span className="spinner" /></div>;

  const run = async () => {
    setError("");
    setBusy(true);
    try {
      const a = await api.createAnalysis({ cv_id: cvId, job_id: jobId, output_language: outLang, use_llm: useLlm && llmAvailable });
      navigate(`/analyses/${a.id}`);
    } catch (err) {
      setError(errorText(err, t));
      setBusy(false);
    }
  };

  const cv = cvs.find((c) => c.id === cvId);
  const job = jobs.find((j) => j.id === jobId);
  const canNext = step === 0 ? !!cv : step === 1 ? !!job : true;

  return (
    <div className="stack narrow">
      <h1>{t("newAnalysis")}</h1>
      <Steps step={step} />
      <section className="card">
        {step === 0 && <CvStep cvs={cvs} setCvs={setCvs} cvId={cvId} setCvId={setCvId} />}
        {step === 1 && <JobStep jobs={jobs} setJobs={setJobs} jobId={jobId} setJobId={setJobId} />}
        {step === 2 && (
          <div className="stack">
            <div className="summary-grid">
              <div><span className="muted small-text">{t("step1")}</span><b className="ellipsis">{cv.filename}</b></div>
              <div><span className="muted small-text">{t("step2")}</span><b className="ellipsis">{job.title}</b></div>
            </div>
            <label className="inline">
              {t("outputLanguage")}
              <select value={outLang} onChange={(e) => setOutLang(e.target.value)}>
                <option value="tr">{t("langTr")}</option>
                <option value="en">{t("langEn")}</option>
              </select>
            </label>
            {llmAvailable && (
              <label className="checkbox">
                <input type="checkbox" checked={useLlm} onChange={(e) => setUseLlm(e.target.checked)} />
                {t("useLlm")}
              </label>
            )}
            {error && <div className="alert error">{error}</div>}
          </div>
        )}
      </section>
      <div className="row-between">
        <button className="btn ghost" onClick={() => setStep(step - 1)} disabled={step === 0 || busy}>{t("back")}</button>
        {step < 2 ? (
          <button className="btn primary" onClick={() => setStep(step + 1)} disabled={!canNext}>{t("next")}</button>
        ) : (
          <button className="btn primary" onClick={run} disabled={busy}>
            {busy ? <><span className="spinner small" /> {t("analyzing")}</> : t("runAnalysis")}
          </button>
        )}
      </div>
    </div>
  );
}
