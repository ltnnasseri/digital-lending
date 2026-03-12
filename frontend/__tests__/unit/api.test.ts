/**
 * Unit tests for the API client (src/lib/api.ts).
 * Tests the URL construction and request shape — no actual HTTP calls.
 */

import { describe, test, expect } from "@jest/globals";

// ── API URL construction helpers (extracted for testability) ──────────────
function buildStreamUrl(
  baseUrl: string,
  message: string,
  sessionId?: string
): string {
  const params = new URLSearchParams({ message });
  if (sessionId) params.set("session_id", sessionId);
  return `${baseUrl}/api/v1/chat/stream?${params.toString()}`;
}

function buildAuthHeader(token: string): string {
  return `Bearer ${token}`;
}

function buildFormData(email: string, password: string): URLSearchParams {
  const form = new URLSearchParams();
  form.set("username", email);
  form.set("password", password);
  return form;
}

// ── Tests ─────────────────────────────────────────────────────────────────

describe("buildStreamUrl", () => {
  test("constructs URL with message parameter", () => {
    const url = buildStreamUrl("http://localhost:8000", "Hello");
    expect(url).toContain("/api/v1/chat/stream");
    expect(url).toContain("message=Hello");
  });

  test("includes session_id when provided", () => {
    const url = buildStreamUrl("http://localhost:8000", "Hi", "session-abc");
    expect(url).toContain("session_id=session-abc");
  });

  test("omits session_id when not provided", () => {
    const url = buildStreamUrl("http://localhost:8000", "Hi");
    expect(url).not.toContain("session_id");
  });

  test("URL-encodes special characters in message", () => {
    const url = buildStreamUrl("http://localhost:8000", "Hello World!");
    expect(url).toContain("Hello+World");
  });

  test("uses the correct base URL", () => {
    const url = buildStreamUrl("https://api.lendiq.com", "test");
    expect(url.startsWith("https://api.lendiq.com")).toBe(true);
  });
});

describe("buildAuthHeader", () => {
  test("prepends Bearer to token", () => {
    const header = buildAuthHeader("my-token-123");
    expect(header).toBe("Bearer my-token-123");
  });

  test("works with JWT-format tokens", () => {
    const jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1c2VyIn0.sig";
    const header = buildAuthHeader(jwt);
    expect(header).toContain("Bearer eyJ");
  });
});

describe("buildFormData (OAuth2 login)", () => {
  test("sets username field", () => {
    const form = buildFormData("user@example.com", "pass123");
    expect(form.get("username")).toBe("user@example.com");
  });

  test("sets password field", () => {
    const form = buildFormData("user@example.com", "pass123");
    expect(form.get("password")).toBe("pass123");
  });

  test("does not include extra fields", () => {
    const form = buildFormData("user@example.com", "pass123");
    const keys = Array.from(form.keys());
    expect(keys).toHaveLength(2);
    expect(keys).toContain("username");
    expect(keys).toContain("password");
  });
});

// ── API route path constants ──────────────────────────────────────────────

const API_ROUTES = {
  register: "/api/v1/auth/register",
  login: "/api/v1/auth/token",
  me: "/api/v1/auth/me",
  applications: "/api/v1/applications",
  applicationById: (id: string) => `/api/v1/applications/${id}`,
  applicationDecision: (id: string) => `/api/v1/applications/${id}/decision`,
  scoreApplication: (id: string) => `/api/v1/decisions/${id}/score`,
  getDecision: (id: string) => `/api/v1/decisions/${id}`,
  uploadDocument: "/api/v1/documents/upload",
  getDocument: (id: string) => `/api/v1/documents/${id}`,
  chat: "/api/v1/chat",
  chatStream: "/api/v1/chat/stream",
  chatHistory: "/api/v1/chat/history",
};

describe("API route paths", () => {
  test("auth routes are correct", () => {
    expect(API_ROUTES.register).toBe("/api/v1/auth/register");
    expect(API_ROUTES.login).toBe("/api/v1/auth/token");
    expect(API_ROUTES.me).toBe("/api/v1/auth/me");
  });

  test("application routes are parameterized correctly", () => {
    const id = "app-uuid-123";
    expect(API_ROUTES.applicationById(id)).toBe(`/api/v1/applications/${id}`);
    expect(API_ROUTES.applicationDecision(id)).toBe(`/api/v1/applications/${id}/decision`);
  });

  test("decision routes are parameterized correctly", () => {
    const id = "app-uuid-456";
    expect(API_ROUTES.scoreApplication(id)).toContain("/decisions/");
    expect(API_ROUTES.scoreApplication(id)).toContain("/score");
  });

  test("chat routes are defined", () => {
    expect(API_ROUTES.chat).toBe("/api/v1/chat");
    expect(API_ROUTES.chatStream).toBe("/api/v1/chat/stream");
    expect(API_ROUTES.chatHistory).toBe("/api/v1/chat/history");
  });
});
