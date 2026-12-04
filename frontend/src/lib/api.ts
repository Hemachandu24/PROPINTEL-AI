import axios, { AxiosError } from "axios";

const TOKEN_KEY = "propintel.token";

/**
 * Base URL resolution:
 *  - VITE_API_BASE_URL set  -> use it (production, e.g. Render backend)
 *  - otherwise              -> "/api" (Vite dev-server proxy to localhost:8000)
 */
const baseURL = import.meta.env.VITE_API_BASE_URL
  ? `${String(import.meta.env.VITE_API_BASE_URL).replace(/\/$/, "")}/api`
  : "/api";

export const api = axios.create({
  baseURL,
  headers: { "Content-Type": "application/json" },
  timeout: 30000,
});

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    // A 401 means the token is missing/expired: clear it so the UI can react.
    if (error.response?.status === 401) {
      setToken(null);
    }
    return Promise.reject(error);
  },
);

/** Turn an axios error into a human-readable message for toasts/forms. */
export function extractErrorMessage(error: unknown): string {
  const axiosError = error as AxiosError<{ detail?: unknown; message?: string }>;
  const detail = axiosError.response?.data?.detail;

  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object") {
    const obj = detail as { message?: string; errors?: string[] };
    if (obj.errors?.length) return `${obj.message ?? "Error"}: ${obj.errors.join("; ")}`;
    if (obj.message) return obj.message;
  }
  if (axiosError.response?.data?.message) return axiosError.response.data.message;
  if (axiosError.code === "ECONNABORTED") return "The request timed out. Please retry.";
  if (axiosError.message === "Network Error") {
    return "Cannot reach the PROPINTEL AI backend. Is the API server running?";
  }
  return axiosError.message || "Something went wrong. Please try again.";
}
