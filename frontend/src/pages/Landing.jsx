import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useI18n } from "../i18n.jsx";

const FEATURES = [
  ["feat1", "M4 4h10l6 6v10H4z M14 4v6h6 M8 14h8 M8 17h5"],
  ["feat2", "M4 20V10 M10 20V4 M16 20v-7 M22 20H2"],
  ["feat3", "M12 3a9 9 0 1 0 9 9 M12 7a5 5 0 1 0 5 5 M12 12l8-8"],
  ["feat4", "M4 18l5-5 4 4 7-8 M15 9h5v5"],
];

export default function Landing() {
  const { t, lang } = useI18n();
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState("register");
  const [form, setForm] = useState({ full_name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const res = mode === "register"
        ? await api.register({ ...form, preferred_language: lang })
        : await api.login({ email: form.email, password: form.password });
      signIn(res);
      navigate("/dashboard");
    } catch (err) {
      setError(t(err.detail) !== err.detail ? t(err.detail) : err.detail || t("error"));
    } finally {
      setBusy(false);
    }
  };

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <div className="landing">
      <section className="hero">
        <p className="eyebrow">{t("tagline")}</p>
        <h1>{t("heroTitle")}</h1>
        <p className="lead">{t("heroText")}</p>
        <div className="features">
          {FEATURES.map(([key, d]) => (
            <div className="feature" key={key}>
              <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
                <path d={d} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              <div>
                <b>{t(key)}</b>
                <span>{t(key + "d")}</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="card auth-card">
        <div className="tabs">
          <button className={mode === "register" ? "active" : ""} onClick={() => setMode("register")}>{t("register")}</button>
          <button className={mode === "login" ? "active" : ""} onClick={() => setMode("login")}>{t("login")}</button>
        </div>
        <form onSubmit={submit} className="form">
          {mode === "register" && (
            <label>
              {t("fullName")}
              <input value={form.full_name} onChange={set("full_name")} required minLength={2} autoComplete="name" />
            </label>
          )}
          <label>
            {t("email")}
            <input type="email" value={form.email} onChange={set("email")} required autoComplete="email" />
          </label>
          <label>
            {t("password")}
            <input type="password" value={form.password} onChange={set("password")} required minLength={8}
                   autoComplete={mode === "register" ? "new-password" : "current-password"} />
            {mode === "register" && <small className="muted">{t("passwordHint")}</small>}
          </label>
          {error && <div className="alert error">{error}</div>}
          <button className="btn primary full" disabled={busy}>
            {busy ? <span className="spinner small" /> : mode === "register" ? t("register") : t("login")}
          </button>
          <p className="muted center small-text">
            {mode === "register" ? t("haveAccount") : t("noAccount")}{" "}
            <button type="button" className="link" onClick={() => setMode(mode === "register" ? "login" : "register")}>
              {mode === "register" ? t("login") : t("register")}
            </button>
          </p>
        </form>
      </section>
    </div>
  );
}
