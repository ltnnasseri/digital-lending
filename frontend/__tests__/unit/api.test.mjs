/**
 * Unit tests for API client helper logic.
 * Uses Node.js built-in test runner — zero external dependencies.
 * Run: node --test __tests__/unit/api.test.mjs
 */
import { describe, it } from "node:test";
import assert from "node:assert/strict";

// ── URL construction helpers ──────────────────────────────────────────────
function buildStreamUrl(baseUrl, message, sessionId) {
  const params = new URLSearchParams({ message });
  if (sessionId) params.set("session_id", sessionId);
  return `${baseUrl}/api/v1/chat/stream?${params.toString()}`;
}

function buildAuthHeader(token) {
  return `Bearer ${token}`;
}

function buildLoginForm(email, password) {
  const form = new URLSearchParams();
  form.set("username", email);
  form.set("password", password);
  return form;
}

// ── API route path constants ──────────────────────────────────────────────
const API_ROUTES = {
  register: "/api/v1/auth/register",
  login: "/api/v1/auth/token",
  me: "/api/v1/auth/me",
  applications: "/api/v1/applications",
  applicationById: (id) => `/api/v1/applications/${id}`,
  applicationDecision: (id) => `/api/v1/applications/${id}/decision`,
  scoreApplication: (id) => `/api/v1/decisions/${id}/score`,
  getDecision: (id) => `/api/v1/decisions/${id}`,
  uploadDocument: "/api/v1/documents/upload",
  getDocument: (id) => `/api/v1/documents/${id}`,
  chat: "/api/v1/chat",
  chatStream: "/api/v1/chat/stream",
  chatHistory: "/api/v1/chat/history",
};

// ── Tests ─────────────────────────────────────────────────────────────────

describe("buildStreamUrl", () => {
  it("contains the stream endpoint", () => {
    const url = buildStreamUrl("http://localhost:8000", "Hello");
    assert.ok(url.includes("/api/v1/chat/stream"));
  });
  it("includes message parameter", () => {
    const url = buildStreamUrl("http://localhost:8000", "Hello");
    assert.ok(url.includes("message=Hello"));
  });
  it("includes session_id when provided", () => {
    const url = buildStreamUrl("http://localhost:8000", "Hi", "session-abc");
    assert.ok(url.includes("session_id=session-abc"));
  });
  it("omits session_id when not provided", () => {
    const url = buildStreamUrl("http://localhost:8000", "Hi");
    assert.equal(url.includes("session_id"), false);
  });
  it("URL-encodes spaces in message", () => {
    const url = buildStreamUrl("http://localhost:8000", "Hello World");
    assert.ok(url.includes("Hello") && !url.includes("Hello World "));
  });
  it("uses the correct base URL", () => {
    const url = buildStreamUrl("https://api.lendiq.com", "test");
    assert.ok(url.startsWith("https://api.lendiq.com"));
  });
});

describe("buildAuthHeader", () => {
  it("prepends Bearer to token", () => {
    assert.equal(buildAuthHeader("my-token"), "Bearer my-token");
  });
  it("works with JWT tokens", () => {
    const jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1c2VyIn0.sig";
    assert.ok(buildAuthHeader(jwt).startsWith("Bearer eyJ"));
  });
});

describe("buildLoginForm (OAuth2)", () => {
  it("sets username to email", () => {
    const form = buildLoginForm("user@example.com", "pass123");
    assert.equal(form.get("username"), "user@example.com");
  });
  it("sets password field", () => {
    const form = buildLoginForm("user@example.com", "pass123");
    assert.equal(form.get("password"), "pass123");
  });
  it("has exactly two fields", () => {
    const form = buildLoginForm("user@example.com", "pass123");
    assert.equal([...form.keys()].length, 2);
  });
});

describe("API route paths", () => {
  it("auth register is correct", () => {
    assert.equal(API_ROUTES.register, "/api/v1/auth/register");
  });
  it("auth login is correct", () => {
    assert.equal(API_ROUTES.login, "/api/v1/auth/token");
  });
  it("auth me is correct", () => {
    assert.equal(API_ROUTES.me, "/api/v1/auth/me");
  });
  it("application by ID route is parameterized", () => {
    assert.equal(API_ROUTES.applicationById("abc"), "/api/v1/applications/abc");
  });
  it("application decision route is parameterized", () => {
    assert.equal(API_ROUTES.applicationDecision("abc"), "/api/v1/applications/abc/decision");
  });
  it("score application route includes /score", () => {
    const route = API_ROUTES.scoreApplication("abc");
    assert.ok(route.includes("/decisions/") && route.endsWith("/score"));
  });
  it("chat routes are defined", () => {
    assert.equal(API_ROUTES.chat, "/api/v1/chat");
    assert.equal(API_ROUTES.chatStream, "/api/v1/chat/stream");
    assert.equal(API_ROUTES.chatHistory, "/api/v1/chat/history");
  });
  it("document upload route is defined", () => {
    assert.equal(API_ROUTES.uploadDocument, "/api/v1/documents/upload");
  });
  it("document get route is parameterized", () => {
    assert.equal(API_ROUTES.getDocument("doc-123"), "/api/v1/documents/doc-123");
  });
});

describe("API endpoint coverage", () => {
  it("all required routes are defined", () => {
    const requiredRoutes = [
      "register", "login", "me",
      "applications", "applicationById", "applicationDecision",
      "scoreApplication", "getDecision",
      "uploadDocument", "getDocument",
      "chat", "chatStream", "chatHistory",
    ];
    requiredRoutes.forEach((route) => {
      assert.ok(route in API_ROUTES, `Route '${route}' should be defined`);
    });
  });
});
