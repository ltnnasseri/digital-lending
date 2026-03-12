/**
 * Typed Axios API client.
 *
 * All requests automatically attach the JWT from localStorage.
 * 401 responses trigger a sign-out and redirect to /login.
 */
import axios, { AxiosError, type AxiosInstance } from "axios";
import type {
  TokenResponse,
  User,
  LoanApplication,
  LoanApplicationCreate,
  LoanApplicationList,
  CreditDecision,
  Document,
  ChatResponse,
  ChatHistoryEntry,
} from "@/types";

// Empty string = use Vite proxy (same origin). Falls back to localhost for running outside Docker.
const BASE_URL: string =
  (import.meta.env?.VITE_API_BASE_URL as string | undefined) || "";

export const apiClient: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
  timeout: 30_000,
});

// ── Request interceptor: attach JWT ───────────────────────────────────────
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Response interceptor: handle 401 ────────────────────────────────────
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("access_token");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

// ── Auth API ──────────────────────────────────────────────────────────────

export const authApi = {
  register: (data: {
    email: string;
    password: string;
    full_name: string;
    role?: string;
  }) => apiClient.post<User>("/api/v1/auth/register", data).then((r) => r.data),

  login: (email: string, password: string) => {
    const form = new URLSearchParams();
    form.set("username", email);
    form.set("password", password);
    return apiClient
      .post<TokenResponse>("/api/v1/auth/token", form, {
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
      })
      .then((r) => r.data);
  },

  me: () => apiClient.get<User>("/api/v1/auth/me").then((r) => r.data),
};

// ── Applications API ──────────────────────────────────────────────────────

export const applicationsApi = {
  create: (data: LoanApplicationCreate) =>
    apiClient.post<LoanApplication>("/api/v1/applications", data).then((r) => r.data),

  list: (params?: { status?: string; page?: number; page_size?: number }) =>
    apiClient.get<LoanApplicationList>("/api/v1/applications", { params }).then((r) => r.data),

  get: (id: string) =>
    apiClient.get<LoanApplication>(`/api/v1/applications/${id}`).then((r) => r.data),

  decide: (id: string, decision: string, officer_notes?: string) =>
    apiClient
      .patch<LoanApplication>(`/api/v1/applications/${id}/decision`, {
        decision,
        officer_notes,
      })
      .then((r) => r.data),
};

// ── Decisions API ─────────────────────────────────────────────────────────

export const decisionsApi = {
  score: (applicationId: string) =>
    apiClient
      .post<CreditDecision>(`/api/v1/decisions/${applicationId}/score`)
      .then((r) => r.data),

  get: (applicationId: string) =>
    apiClient
      .get<CreditDecision>(`/api/v1/decisions/${applicationId}`)
      .then((r) => r.data),
};

// ── Documents API ─────────────────────────────────────────────────────────

export const documentsApi = {
  upload: (applicationId: string, documentType: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    form.append("application_id", applicationId);
    form.append("document_type", documentType);
    return apiClient
      .post<Document>("/api/v1/documents/upload", form, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },

  get: (documentId: string) =>
    apiClient.get<Document>(`/api/v1/documents/${documentId}`).then((r) => r.data),
};

// ── Chat API ──────────────────────────────────────────────────────────────

export const chatApi = {
  send: (message: string, sessionId?: string, applicationId?: string) =>
    apiClient
      .post<ChatResponse>("/api/v1/chat", {
        message,
        session_id: sessionId,
        application_id: applicationId,
      })
      .then((r) => r.data),

  history: (sessionId: string) =>
    apiClient
      .get<{ session_id: string; history: ChatHistoryEntry[] }>("/api/v1/chat/history", {
        params: { session_id: sessionId },
      })
      .then((r) => r.data),

  streamUrl: (message: string, sessionId?: string) => {
    const token = localStorage.getItem("access_token");
    const params = new URLSearchParams({ message });
    if (sessionId) params.set("session_id", sessionId);
    return `${BASE_URL}/api/v1/chat/stream?${params.toString()}`;
  },
};
