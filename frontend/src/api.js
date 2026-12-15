const TOKEN_KEY = "kl_token";

export function getToken() {
  try { return localStorage.getItem(TOKEN_KEY); } catch { return null; }
}

export function setToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {}
}

export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === "string" ? detail : "error");
    this.status = status;
    this.detail = detail;
  }
}

async function request(path, { method = "GET", body, form } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const res = await fetch(`/api${path}`, {
    method,
    headers,
    body: form ?? (body !== undefined ? JSON.stringify(body) : undefined),
  });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && token) {
      setToken(null);
      window.dispatchEvent(new Event("kl-logout"));
    }
    let detail = data?.detail ?? res.statusText;
    // FastAPI validation errors come back as a list.
    if (Array.isArray(detail)) detail = detail.map((d) => d.msg).join(", ");
    throw new ApiError(res.status, detail);
  }
  return data;
}

export const api = {
  register: (body) => request("/auth/register", { method: "POST", body }),
  login: (body) => request("/auth/login", { method: "POST", body }),
  me: () => request("/auth/me"),
  updateMe: (body) => request("/auth/me", { method: "PATCH", body }),

  listCvs: () => request("/cvs"),
  uploadCv: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/cvs", { method: "POST", form });
  },
  deleteCv: (id) => request(`/cvs/${id}`, { method: "DELETE" }),

  listJobs: () => request("/jobs"),
  createJob: (body) => request("/jobs", { method: "POST", body }),
  deleteJob: (id) => request(`/jobs/${id}`, { method: "DELETE" }),

  listAnalyses: () => request("/analyses"),
  getAnalysis: (id) => request(`/analyses/${id}`),
  createAnalysis: (body) => request("/analyses", { method: "POST", body }),
  deleteAnalysis: (id) => request(`/analyses/${id}`, { method: "DELETE" }),

  health: () => request("/health"),
};
