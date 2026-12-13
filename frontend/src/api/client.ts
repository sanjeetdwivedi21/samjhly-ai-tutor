import axios from "axios";
import type {
  ApiErrorDetail,
  AskIn,
  AskOut,
  DocumentListOut,
  DocumentOut,
  EvaluateIn,
  EvaluationOut,
  GenerateQuestionsIn,
  HealthOut,
  PracticeIn,
  PracticeOut,
  ProgressOut,
  QuestionListOut,
  QuestionOut,
  TextDocumentIn,
  TopicListOut,
  TopicOut,
  WeakTopicsOut,
} from "../types/api";

const API_BASE_URL = String(import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000").replace(/\/+$/, "");

const DEFAULT_TIMEOUT_MS = 30_000;
const SLOW_TIMEOUT_MS = 120_000; // upload, topics, questions, evaluation (AI calls can retry)

// ---------- anonymous session ----------
const SESSION_KEY = "samjhly_session_id";
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
let memorySessionId: string | null = null; // used only if localStorage is blocked

function generateUuid(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (char) => {
    const random = Math.floor(Math.random() * 16);
    const value = char === "x" ? random : (random & 0x3) | 0x8;
    return value.toString(16);
  });
}

/** The anonymous session that owns this browser's documents. This is NOT user login. */
export function getSessionId(): string {
  try {
    const saved = localStorage.getItem(SESSION_KEY);
    if (saved && UUID_PATTERN.test(saved)) return saved;
    const created = generateUuid();
    localStorage.setItem(SESSION_KEY, created);
    return created;
  } catch {
    if (!memorySessionId) memorySessionId = generateUuid();
    return memorySessionId;
  }
}

// ---------- errors ----------
export class ApiError extends Error {
  code: string;
  status: number | null;
  details: ApiErrorDetail[];

  constructor(code: string, message: string, status: number | null, details: ApiErrorDetail[] = []) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

interface ErrorBody {
  error?: { code?: string; message?: string; details?: ApiErrorDetail[] };
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;

  if (axios.isAxiosError(error)) {
    if (error.response) {
      const body = error.response.data as ErrorBody | undefined;
      return new ApiError(
        body?.error?.code ?? "http_error",
        body?.error?.message ?? `The request failed (HTTP ${error.response.status}).`,
        error.response.status,
        body?.error?.details ?? [],
      );
    }
    if (error.code === "ECONNABORTED" || error.code === "ETIMEDOUT") {
      return new ApiError("timeout", "The server took too long to respond. Please try again.", null);
    }
    return new ApiError(
      "network_error",
      "Cannot reach the server. Check your connection or try again in a moment.",
      null,
    );
  }

  return new ApiError("unknown_error", error instanceof Error ? error.message : "Something went wrong.", null);
}

export function getErrorMessage(error: unknown): string {
  return toApiError(error).message;
}

// ---------- axios instance ----------
const api = axios.create({ baseURL: API_BASE_URL, timeout: DEFAULT_TIMEOUT_MS });

api.interceptors.request.use((config) => {
  config.headers.set("X-Session-Id", getSessionId());
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error: unknown) => Promise.reject(toApiError(error)),
);

// ---------- health ----------
export async function getHealth(): Promise<HealthOut> {
  const { data } = await api.get<HealthOut>("/health");
  return data;
}

// ---------- documents ----------
export async function listDocuments(): Promise<DocumentOut[]> {
  const { data } = await api.get<DocumentListOut>("/api/documents");
  return data.documents;
}

export async function getDocument(documentId: string): Promise<DocumentOut> {
  const { data } = await api.get<DocumentOut>(`/api/documents/${documentId}`);
  return data;
}

export async function uploadPdf(file: File, onProgress?: (percent: number) => void): Promise<DocumentOut> {
  const form = new FormData();
  form.append("file", file);
  const { data } = await api.post<DocumentOut>("/api/documents/upload", form, {
    timeout: SLOW_TIMEOUT_MS,
    onUploadProgress: (event) => {
      if (onProgress && event.total) onProgress(Math.round((event.loaded / event.total) * 100));
    },
  });
  return data;
}

export async function createTextDocument(payload: TextDocumentIn): Promise<DocumentOut> {
  const { data } = await api.post<DocumentOut>("/api/documents/text", payload);
  return data;
}

export async function reprocessDocument(documentId: string): Promise<DocumentOut> {
  const { data } = await api.post<DocumentOut>(`/api/documents/${documentId}/reprocess`);
  return data;
}

export async function deleteDocument(documentId: string): Promise<void> {
  await api.delete(`/api/documents/${documentId}`);
}

// ---------- topics and ask ----------
/** Saved topics only (empty until generateTopics has run). */
export async function getTopics(documentId: string): Promise<TopicOut[]> {
  const { data } = await api.get<TopicListOut>(`/api/documents/${documentId}/topics`);
  return data.topics;
}

/** Identifies topics of a READY document; returns the saved ones if they already exist. */
export async function generateTopics(documentId: string): Promise<TopicOut[]> {
  const { data } = await api.post<TopicListOut>(`/api/documents/${documentId}/topics`, null, {
    timeout: SLOW_TIMEOUT_MS,
  });
  return data.topics;
}

export async function askQuestion(payload: AskIn): Promise<AskOut> {
  const { data } = await api.post<AskOut>("/api/ask", payload, { timeout: SLOW_TIMEOUT_MS });
  return data;
}

// ---------- questions and evaluation ----------
export async function generateQuestions(payload: GenerateQuestionsIn): Promise<QuestionOut[]> {
  const { data } = await api.post<QuestionListOut>("/api/questions/generate", payload, {
    timeout: SLOW_TIMEOUT_MS,
  });
  return data.questions;
}

export async function evaluateAnswer(payload: EvaluateIn): Promise<EvaluationOut> {
  const { data } = await api.post<EvaluationOut>("/api/answers/evaluate", payload, {
    timeout: SLOW_TIMEOUT_MS,
  });
  return data;
}

// ---------- progress and practice ----------
export async function getProgress(documentId: string): Promise<ProgressOut> {
  const { data } = await api.get<ProgressOut>(`/api/documents/${documentId}/progress`);
  return data;
}

export async function getWeakTopics(documentId: string): Promise<WeakTopicsOut> {
  const { data } = await api.get<WeakTopicsOut>(`/api/documents/${documentId}/weak-topics`);
  return data;
}

export async function practiceWeakTopic(payload: PracticeIn): Promise<PracticeOut> {
  const { data } = await api.post<PracticeOut>("/api/practice/weak-topic", payload, {
    timeout: SLOW_TIMEOUT_MS,
  });
  return data;
}