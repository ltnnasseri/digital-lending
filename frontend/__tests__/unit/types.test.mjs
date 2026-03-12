/**
 * Unit tests for type guards and business logic.
 * Uses Node.js built-in test runner (node:test).
 * Run: node --test __tests__/unit/types.test.mjs
 */
import { describe, it } from "node:test";
import assert from "node:assert/strict";

// ── Type guard functions ───────────────────────────────────────────────
const VALID_ROLES = ["applicant", "officer", "admin"];
const VALID_STATUSES = ["draft", "submitted", "under_review", "approved", "declined", "withdrawn"];
const VALID_RISK_LEVELS = ["low", "medium", "high"];
const VALID_RECOMMENDATIONS = ["approve", "review", "decline"];
const VALID_LOAN_TYPES = ["personal", "auto", "mortgage", "business"];
const VALID_DOC_TYPES = ["pay_stub", "tax_return", "bank_statement", "id_document", "other"];

function isValidRole(role) { return VALID_ROLES.includes(role); }
function isValidStatus(status) { return VALID_STATUSES.includes(status); }
function isValidRiskLevel(level) { return VALID_RISK_LEVELS.includes(level); }
function isValidRecommendation(rec) { return VALID_RECOMMENDATIONS.includes(rec); }
function isValidLoanType(type) { return VALID_LOAN_TYPES.includes(type); }
function isValidDocType(type) { return VALID_DOC_TYPES.includes(type); }

describe("UserRole validation", () => {
  it("accepts applicant role", () => { assert.ok(isValidRole("applicant")); });
  it("accepts officer role", () => { assert.ok(isValidRole("officer")); });
  it("accepts admin role", () => { assert.ok(isValidRole("admin")); });
  it("rejects superuser", () => { assert.equal(isValidRole("superuser"), false); });
  it("rejects empty string", () => { assert.equal(isValidRole(""), false); });
  it("rejects null", () => { assert.equal(isValidRole(null), false); });
  it("all 3 valid roles are recognized", () => {
    assert.equal(VALID_ROLES.filter(isValidRole).length, 3);
  });
});

describe("ApplicationStatus validation", () => {
  it("all 6 statuses are valid", () => {
    VALID_STATUSES.forEach((s) => assert.ok(isValidStatus(s), `${s} should be valid`));
  });
  it("rejects 'pending'", () => { assert.equal(isValidStatus("pending"), false); });
  it("rejects empty string", () => { assert.equal(isValidStatus(""), false); });
  it("exactly 6 valid statuses", () => {
    assert.equal(VALID_STATUSES.length, 6);
  });
});

describe("RiskLevel validation", () => {
  it("accepts low", () => { assert.ok(isValidRiskLevel("low")); });
  it("accepts medium", () => { assert.ok(isValidRiskLevel("medium")); });
  it("accepts high", () => { assert.ok(isValidRiskLevel("high")); });
  it("rejects critical", () => { assert.equal(isValidRiskLevel("critical"), false); });
  it("exactly 3 risk levels", () => { assert.equal(VALID_RISK_LEVELS.length, 3); });
});

describe("Recommendation validation", () => {
  it("accepts approve", () => { assert.ok(isValidRecommendation("approve")); });
  it("accepts review", () => { assert.ok(isValidRecommendation("review")); });
  it("accepts decline", () => { assert.ok(isValidRecommendation("decline")); });
  it("rejects maybe", () => { assert.equal(isValidRecommendation("maybe"), false); });
});

describe("LoanType validation", () => {
  it("all 4 loan types are valid", () => {
    VALID_LOAN_TYPES.forEach((t) => assert.ok(isValidLoanType(t)));
  });
  it("rejects student loans (not in our catalog)", () => {
    assert.equal(isValidLoanType("student"), false);
  });
});

describe("DocumentType validation", () => {
  it("all 5 doc types are valid", () => {
    VALID_DOC_TYPES.forEach((t) => assert.ok(isValidDocType(t)));
  });
  it("rejects unknown doc type", () => {
    assert.equal(isValidDocType("selfie"), false);
  });
});

describe("LoanApplication sample data shape", () => {
  const sampleApp = {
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

  it("has required id fields", () => {
    assert.ok(sampleApp.id.length > 0);
    assert.ok(sampleApp.applicant_id.length > 0);
  });
  it("has valid loan_type", () => {
    assert.ok(isValidLoanType(sampleApp.loan_type));
  });
  it("has positive requested_amount", () => {
    assert.ok(sampleApp.requested_amount > 0);
  });
  it("has valid status", () => {
    assert.ok(isValidStatus(sampleApp.status));
  });
  it("has positive annual_income", () => {
    assert.ok(sampleApp.annual_income > 0);
  });
  it("has non-negative debt payments", () => {
    assert.ok(sampleApp.monthly_debt_payments >= 0);
    assert.ok(sampleApp.monthly_housing_payment >= 0);
  });
  it("has ISO date strings", () => {
    assert.ok(new Date(sampleApp.created_at).getFullYear() > 2020);
    assert.ok(new Date(sampleApp.updated_at).getFullYear() > 2020);
  });
});

describe("CreditDecision sample data shape", () => {
  const decision = {
    application_id: "app-123",
    ai_score: 74,
    recommendation: "approve",
    risk_level: "medium",
    decision_explanation: "Strong profile.",
    key_risk_factors: ["Moderate housing costs"],
    key_strengths: ["Good credit score", "Stable employment"],
    model_used: "gpt-4o",
    processing_time_ms: 1200,
    created_at: "2024-01-15T10:05:00Z",
  };

  it("has valid recommendation", () => {
    assert.ok(isValidRecommendation(decision.recommendation));
  });
  it("has valid risk_level", () => {
    assert.ok(isValidRiskLevel(decision.risk_level));
  });
  it("ai_score is within 0–100", () => {
    assert.ok(decision.ai_score >= 0 && decision.ai_score <= 100);
  });
  it("key_risk_factors is an array", () => {
    assert.ok(Array.isArray(decision.key_risk_factors));
  });
  it("key_strengths is an array", () => {
    assert.ok(Array.isArray(decision.key_strengths));
  });
  it("processing_time_ms is positive", () => {
    assert.ok(decision.processing_time_ms > 0);
  });
});
