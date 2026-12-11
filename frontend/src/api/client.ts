import axios from "axios";

const SESSION_KEY = "samjhly_session_id";

export function getSessionId(): string {
  try {
    let id = localStorage.getItem(SESSION_KEY);
    if (!id) {
      id = crypto.randomUUID();
      localStorage.setItem(SESSION_KEY, id);
    }
    return id;
  } catch {
    // Storage blocked: fall back to a per-tab id
    return crypto.randomUUID();
  }
}

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000",
  timeout: 60000,
});

api.interceptors.request.use((config) => {
  config.headers.set("X-Session-Id", getSessionId());
  return config;
});

export interface HealthResponse {
  status: string;
  service: string;
  environment: string;
}

export async function getHealth(): Promise<HealthResponse> {
  const response = await api.get<HealthResponse>("/health");
  return response.data;
}