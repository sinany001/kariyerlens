import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useI18n } from "../i18n.jsx";
import { ScorePill } from "../components/ScoreRing.jsx";

export function formatDate(iso, lang) {
  return new Date(iso).toLocaleDateString(lang === "tr" ? "tr-TR" : "en-GB", { day: "numeric", month: "short", year: "numeric" });
}

export default function Dashboard() {
  const { t, lang } = useI18n();
  const { user } = useAuth();
  const [data, setData] = useState(null);

  useEffect(() => {
    Promise.all([api.listAnalyses(), api.listCvs()]).then(([analyses, cvs]) => setData({ analyses, cvs }));
  }, []);

  if (!data) return <div className="center-spinner"><span className="spinner" /></div>;
  const { analyses, cvs } = data;
  const avg = analyses.length ? Math.round(analyses.reduce((s, a) => s + a.score, 0) / analyses.length) : "–";
  const best = analyses.length ? analyses.reduce((b, a) => (a.score > b.score ? a : b)) : null;

  return (
    <div className="stack">
      <div className="page-head">
        <h1>{t("welcome", { name: user.full_name.split(" ")[0] })}</h1>
        <Link to="/analyze" className="btn primary">+ {t("newAnalysis")}</Link>
      </div>

      <div className="stats">
        <div className="stat card"><span>{t("statAnalyses")}</span><b>{analyses.length}</b></div>
        <div className="stat card"><span>{t("statAvg")}</span><b>{avg}</b></div>
        <div className="stat card">
          <span>{t("statBest")}</span>
          <b>{best ? Math.round(best.score) : "–"}</b>
          {best && <small className="muted ellipsis">{best.job_title}</small>}
        </div>
        <div className="stat card"><span>{t("statCvs")}</span><b>{cvs.length}</b></div>
      </div>

      <section className="card">
        <h2>{t("recentAnalyses")}</h2>
        {analyses.length === 0 ? (
          <div className="empty">
            <p>{t("noAnalyses")}</p>
            <Link to="/analyze" className="btn primary">{t("startFirst")}</Link>
          </div>
        ) : (
          <ul className="list">
            {analyses.map((a) => (
              <li key={a.id}>
                <Link to={`/analyses/${a.id}`} className="list-row">
                  <ScorePill score={a.score} />
                  <div className="grow">
                    <b>{a.job_title}</b>
                    {a.company && <span className="muted"> · {a.company}</span>}
                    <div className="muted small-text">{a.cv_filename} · {formatDate(a.created_at, lang)}</div>
                  </div>
                  <span className="chevron">›</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
