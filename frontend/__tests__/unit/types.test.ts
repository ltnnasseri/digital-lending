/**
 * Type-level tests and basic API shape tests for the types module.
 * These tests verify the business logic around types, not rendering.
 */

import { describe, test, expect } from "@jest/globals";
import type {
  LoanApplication,
  CreditDecision,
  UserRole,
  ApplicationStatus,
  RiskLevel,
  Recommendation,
} from "../../src/types/index.js";

// ── Type guard helpers (test runtime shapes) ─────────────────────────────
function isValidRole(role: unknown): role is UserRole {
  return ["applicant", "officer", "admin"].includes(role as string);
}

function isValidStatus(status: unknown): status is ApplicationStatus {
  return ["draft", "submitted", "under_review", "approved", "declined", "withdrawn"].includes(
    status as string
  );
}

function isValidRiskLevel(level: unknown): level is RiskLevel {
  return ["low", "medium", "high"].includes(level as string);
}

function isValidRecommendation(rec: unknown): rec is Recommendation {
  return ["approve", "review", "decline"].includes(rec as string);
}

describe("UserRole validation", () => {
  test("accepts valid roles", () => {
    expect(isValidRole("applicant")).toBe(true);
    expect(isValidRole("officer")).toBe(true);
    expect(isValidRole("admin")).toBe(true);
  });

  test("rejects invalid roles", () => {
    expect(isValidRole("superuser")).toBe(false);
    expect(isValidRole("")).toBe(false);
    expect(isValidRole(null)).toBe(false);
  });
});

describe("ApplicationStatus validation", () => {
  const VALID_STATUSES = [
    "draft",
    "submitted",
    "under_review",
    "approved",
    "declined",
    "withdrawn",
  ];

  test("all defined statuses are valid", () => {
    VALID_STATUSES.forEach((s) => {
      expect(isValidStatus(s)).toBe(true);
    });
  });

  test("rejects unknown status", () => {
    expect(isValidStatus("pending")).toBe(false);
  });
});

describe("RiskLevel validation", () => {
  test("accepts low, medium, high", () => {
    expect(isValidRiskLevel("low")).toBe(true);
    expect(isValidRiskLevel("medium")).toBe(true);
    expect(isValidRiskLevel("high")).toBe(true);
  });

  test("rejects invalid level", () => {
    expect(isValidRiskLevel("critical")).toBe(false);
  });
});

describe("Recommendation validation", () => {
  test("accepts approve, review, decline", () => {
    expect(isValidRecommendation("approve")).toBe(true);
    expect(isValidRecommendation("review")).toBe(true);
    expect(isValidRecommendation("decline")).toBe(true);
  });

  test("rejects invalid recommendation", () => {
    expect(isValidRecommendation("maybe")).toBe(false);
  });
});

// ── Sample data shape tests ─────────────────────────────────────────────
describe("LoanApplication shape", () => {
  const sampleApp: LoanApplication = {
    id: "abc-123",
    applicant_id: "user-456",
    loan_type: "personal",
    requested_amount: 25000,
    loan_purpose: "debt_consolidation",
    term_months: 36,
    status: "submitted",
    annual_income: 85000,
    employment_status: "employed",
    monthly_debt_payments: 800,
    monthly_housing_payment: 1500,
    created_at: "2024-01-15T10:00:00Z",
    updated_at: "2024-01-15T10:00:00Z",
  };

  test("has required fields", () => {
    expect(sampleApp.id).toBeTruthy();
    expect(sampleApp.loan_type).toBe("personal");
    expect(sampleApp.requested_amount).toBe(25000);
    expect(isValidStatus(sampleApp.status)).toBe(true);
  });

  test("optional fields default to undefined", () => {
    expect(sampleApp.employer_name).toBeUndefined();
    expect(sampleApp.credit_score).toBeUndefined();
    expect(sampleApp.officer_notes).toBeUndefined();
  });
});

describe("CreditDecision shape", () => {
  const sampleDecision: CreditDecision = {
    application_id: "app-123",
    ai_score: 74,
    recommendation: "approve",
    risk_level: "medium",
    decision_explanation: "Strong profile with good credit.",
    key_risk_factors: ["Moderate housing costs"],
    key_strengths: ["Good credit score", "Stable employment"],
    model_used: "gpt-4o",
    processing_time_ms: 1200,
    created_at: "2024-01-15T10:05:00Z",
  };

  test("has all required fields", () => {
    expect(sampleDecision.application_id).toBeTruthy();
    expect(sampleDecision.ai_score).toBe(74);
    expect(isValidRecommendation(sampleDecision.recommendation)).toBe(true);
    expect(isValidRiskLevel(sampleDecision.risk_level)).toBe(true);
  });

  test("key_risk_factors is an array", () => {
    expect(Array.isArray(sampleDecision.key_risk_factors)).toBe(true);
  });

  test("key_strengths is an array", () => {
    expect(Array.isArray(sampleDecision.key_strengths)).toBe(true);
  });

  test("ai_score is within 0–100", () => {
    const score = sampleDecision.ai_score!;
    expect(score).toBeGreaterThanOrEqual(0);
    expect(score).toBeLessThanOrEqual(100);
  });
});
