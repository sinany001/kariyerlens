import { useEffect, useState } from "react";
import { api } from "../api.js";
import { useI18n } from "../i18n.jsx";
import { formatDate } from "./Dashboard.jsx";

export default function Library() {
  const { t, lang } = useI18n();
  const [cvs, setCvs] = useState(null);
  const [jobs, setJobs] = useState(null);

  useEffect(() => {
    api.listCvs().then(setCvs);
    api.listJobs().then(setJobs);
  }, []);

  const remove = async (kind, id) => {
    if (!window.confirm(t("confirmDelete"))) return;
    if (kind === "cv") {
      await api.deleteCv(id);
      setCvs(cvs.filter((c) => c.id !== id));
    } else {
      await api.deleteJob(id);
      setJobs(jobs.filter((j) => j.id !== id));
    }
  };

  if (!cvs || !jobs) return <div className="center-spinner"><span className="spinner" /></div>;

  return (
    <div className="stack">
      <h1>{t("library")}</h1>
      <div className="grid-2 align-start">
        <section className="card">
          <h2>{t("myCvs")}</h2>
          {cvs.length === 0 ? <p className="muted">{t("noCvs")}</p> : (
            <ul className="list">
              {cvs.map((cv) => (
                <li key={cv.id} className="list-row static">
                  <div className="grow">
                    <b className="ellipsis">{cv.filename}</b>
                    <div className="muted small-text">
                      {cv.language.toUpperCase()} · {t("skillsFound", { n: Object.keys(cv.parsed.skills).length })} · {formatDate(cv.created_at, lang)}
                    </div>
                  </div>
                  <button className="btn ghost small danger" onClick={() => remove("cv", cv.id)}>{t("delete")}</button>
                </li>
              ))}
            </ul>
          )}
        </section>
        <section className="card">
          <h2>{t("myJobs")}</h2>
          {jobs.length === 0 ? <p className="muted">{t("noJobs")}</p> : (
            <ul className="list">
              {jobs.map((job) => (
                <li key={job.id} className="list-row static">
                  <div className="grow">
                    <b className="ellipsis">{job.title}{job.company ? ` · ${job.company}` : ""}</b>
                    <div className="muted small-text">
                      {job.language.toUpperCase()} · {Object.keys(job.parsed.required_skills).length} {t("required")} / {Object.keys(job.parsed.preferred_skills).length} {t("preferred")} · {formatDate(job.created_at, lang)}
                    </div>
                  </div>
                  <button className="btn ghost small danger" onClick={() => remove("job", job.id)}>{t("delete")}</button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
