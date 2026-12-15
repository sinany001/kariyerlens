import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import { useI18n } from "../i18n.jsx";
import ScoreRing from "../components/ScoreRing.jsx";
import { formatDate } from "./Dashboard.jsx";

function SkillChip({ skill }) {
  const { t } = useI18n();
  return (
    <span className={`chip ${skill.importance === "preferred" ? "pref" : ""}`} title={skill.category_name}>
      {skill.name}
      {skill.importance && <em>{t(skill.importance)}</em>}
      {skill.evidence && <small>{t("ev_" + skill.evidence)}</small>}
    </span>
  );
}

function SkillGroup({ kind, skills }) {
  const { t } = useI18n();
  if (!skills.length) return null;
  return (
    <div className={`skill-group ${kind}`}>
      <h3><span className="dot" />{t(kind)} <span className="count">{skills.length}</span></h3>
      <div className="chips">{skills.map((s) => <SkillChip key={s.id} skill={s} />)}</div>
    </div>
  );
}

export default function Result() {
  const { id } = useParams();
  const { t, lang } = useI18n();
  const [a, setA] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getAnalysis(id).then(setA).catch((e) => setError(e.detail || t("error")));
  }, [id]);

  if (error) return <div className="alert error">{error}</div>;
  if (!a) return <div className="center-spinner"><span className="spinner" /></div>;

  // Section labels follow the UI language; the analysis text follows the language chosen when it was run.
  const r = a.result;
  const profile = r.cv_profile;
  const edu = profile.education;

  return (
    <div className="stack result">
      <div className="page-head">
        <div>
          <h1>{a.job_title}</h1>
          <p className="muted">
            {a.company && <>{a.company} · </>}{a.cv_filename} · {formatDate(a.created_at, lang)}
          </p>
        </div>
        <div className="row-end no-print">
          <button className="btn ghost" onClick={() => window.print()}>{t("print")}</button>
          <Link to="/analyze" className="btn primary">{t("reanalyze")}</Link>
        </div>
      </div>

      <section className="card score-card">
        <ScoreRing score={a.score} level={r.level} />
        <div className="score-info">
          <span className={`level-badge ${r.level}`}>{t("level_" + r.level)}</span>
          <h2>{t("score")}: {Math.round(a.score)}/100</h2>
          {r.summary && <p>{r.summary}</p>}
          <p className="disclaimer">{t("scoreDisclaimer")}</p>
        </div>
      </section>

      <div className="grid-main">
        <section className="card">
          <h2>{t("breakdown")}</h2>
          <div className="breakdown">
            {r.breakdown.map((b) => (
              <div key={b.key} className="bd-row">
                <div className="bd-head">
                  <b>{b.label}</b>
                  <span className="muted">{b.points} / {b.weight} {t("points")}</span>
                </div>
                <div className="bar"><span style={{ width: `${b.score}%` }} /></div>
                <p className="muted small-text">{b.explanation}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="card">
          <h2>{t("cvProfile")}</h2>
          <dl className="profile">
            <dt>{t("detected")}</dt><dd>{profile.language === "tr" ? t("langTr") : t("langEn")}</dd>
            <dt>{t("experience")}</dt><dd>{t("months", { n: profile.experience_months })}</dd>
            <dt>{t("education")}</dt>
            <dd>
              {edu.degree ? t("deg_" + edu.degree) : "–"}
              {edu.gpa && <> · GPA {edu.gpa.value}/{edu.gpa.scale}</>}
            </dd>
            <dt>{t("sections")}</dt>
            <dd className="tags">{profile.sections.map((s) => <span key={s} className="tag">{t("sec_" + s)}</span>)}</dd>
          </dl>
        </section>
      </div>

      <section className="card">
        <h2>{t("skillsTitle")}</h2>
        <div className="skill-groups">
          <SkillGroup kind="matched" skills={r.skills.matched} />
          <SkillGroup kind="weak" skills={r.skills.weak} />
          <SkillGroup kind="missing" skills={r.skills.missing} />
        </div>
        {r.skills.extra.length > 0 && (
          <div className="extra">
            <span className="muted small-text">{t("extra")}:</span>{" "}
            {r.skills.extra.map((s) => <span key={s.id} className="tag">{s.name}</span>)}
          </div>
        )}
      </section>

      <div className="grid-main">
        <section className="card">
          <div className="row-between">
            <h2>{t("recommendations")}</h2>
            <span className={`source ${a.recommendation_source}`}>{t("source_" + a.recommendation_source)}</span>
          </div>
          <ul className="recs">
            {r.recommendations.map((rec, i) => (
              <li key={i} className={`rec ${rec.priority}`}>
                <div className="rec-meta">
                  <span className={`prio ${rec.priority}`}>{t("prio_" + rec.priority)}</span>
                  <span className="muted small-text">{t("type_" + rec.type)}</span>
                </div>
                <p>{rec.text}</p>
              </li>
            ))}
          </ul>
        </section>

        <section className="card">
          <h2>{t("roadmap")}</h2>
          <ol className="timeline">
            {r.roadmap.map((phase, i) => (
              <li key={i}>
                <span className="tl-dot">{i + 1}</span>
                <div>
                  <b>{phase.title}</b>
                  <span className="muted small-text"> · {phase.timeframe}</span>
                  <ul>{phase.items.map((item, j) => <li key={j}>{item}</li>)}</ul>
                </div>
              </li>
            ))}
          </ol>
        </section>
      </div>
    </div>
  );
}
