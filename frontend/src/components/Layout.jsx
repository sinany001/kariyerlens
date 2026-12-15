import { NavLink, Link } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { useI18n } from "../i18n.jsx";

export function Logo() {
  return (
    <Link to="/" className="logo">
      <svg viewBox="0 0 32 32" width="28" height="28" aria-hidden="true">
        <circle cx="14" cy="14" r="9" fill="none" stroke="currentColor" strokeWidth="3.5" />
        <path d="M21 21l7 7" stroke="currentColor" strokeWidth="3.5" strokeLinecap="round" />
        <path d="M10 15l3 3 5-6" fill="none" stroke="var(--accent)" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span>Kariyer<b>Lens</b></span>
    </Link>
  );
}

export function LangSwitch() {
  const { lang, setLang } = useI18n();
  const { user, setUser } = useAuth();
  const change = (l) => {
    setLang(l);
    if (user && user.preferred_language !== l) {
      api.updateMe({ preferred_language: l }).then(setUser).catch(() => {});
    }
  };
  return (
    <div className="lang-switch" role="group" aria-label="Language">
      {["tr", "en"].map((l) => (
        <button key={l} className={lang === l ? "active" : ""} onClick={() => change(l)}>
          {l.toUpperCase()}
        </button>
      ))}
    </div>
  );
}

export default function Layout({ children }) {
  const { user, signOut } = useAuth();
  const { t } = useI18n();
  return (
    <div className="app">
      <header className="topbar no-print">
        <div className="container topbar-inner">
          <Logo />
          {user && (
            <nav className="nav">
              <NavLink to="/dashboard">{t("dashboard")}</NavLink>
              <NavLink to="/analyze">{t("newAnalysis")}</NavLink>
              <NavLink to="/library">{t("library")}</NavLink>
            </nav>
          )}
          <div className="topbar-right">
            <LangSwitch />
            {user && (
              <button className="btn ghost small" onClick={signOut}>
                {t("logout")}
              </button>
            )}
          </div>
        </div>
      </header>
      <main className="container main">{children}</main>
      <footer className="footer no-print">
        <div className="container">{t("footer")}</div>
      </footer>
    </div>
  );
}
