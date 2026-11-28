import axios from "axios";

export const TOKEN_KEY = "support_access_token";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      sessionStorage.removeItem(TOKEN_KEY);
    }
    return Promise.reject(error);
  },
);

export function getApiError(error: unknown, fallback: string): string {
  if (!axios.isAxiosError(error)) return fallback;
  if (error.code === "ERR_NETWORK") return "Unable to reach the server.";
  if (error.response?.status === 403) return "You do not have permission to perform this action.";
  const detail = error.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (error.response?.status === 422) return "Please check the submitted information.";
  if (error.response?.status && error.response.status >= 500) return "The server encountered an error.";
  return fallback;
}
