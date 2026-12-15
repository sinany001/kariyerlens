import { createContext, useContext, useEffect, useState } from "react";
import { api, getToken, setToken } from "./api.js";
import { useI18n } from "./i18n.jsx";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const { setLang } = useI18n();
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(!!getToken());

  useEffect(() => {
    if (getToken()) {
      api.me().then(setUser).catch(() => setToken(null)).finally(() => setLoading(false));
    }
    const onLogout = () => setUser(null);
    window.addEventListener("kl-logout", onLogout);
    return () => window.removeEventListener("kl-logout", onLogout);
  }, []);

  const signIn = ({ access_token, user }) => {
    setToken(access_token);
    setUser(user);
    setLang(user.preferred_language);
  };

  const signOut = () => {
    setToken(null);
    setUser(null);
  };

  return <AuthContext.Provider value={{ user, setUser, loading, signIn, signOut }}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
