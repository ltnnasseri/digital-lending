/**
 * Unit tests for frontend utility functions.
 * Uses Node.js built-in test runner (node:test) — zero external dependencies.
 * Run: node --test __tests__/unit/utils.test.mjs
 */
import { describe, it } from "node:test";
import assert from "node:assert/strict";

// ── Pure utility implementations under test ─────────────────────────────
// (copied from src/lib/utils.ts for standalone testing without TypeScript)

function formatCurrency(amount) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(amount);
}

function calculateDTI(monthlyDebt, monthlyHousing, annualIncome) {
  if (annualIncome <= 0) return 1;
  const monthlyIncome = annualIncome / 12;
  return (monthlyDebt + monthlyHousing) / monthlyIncome;
}

function estimateMonthlyPayment(principal, annualRate, termMonths) {
  if (termMonths <= 0) return 0;
  if (annualRate === 0) return principal / termMonths;
  const r = annualRate / 12;
  return (principal * r * Math.pow(1 + r, termMonths)) / (Math.pow(1 + r, termMonths) - 1);
}

function validatePassword(password) {
  if (password.length < 8) return "Password must be at least 8 characters.";
  if (!/[A-Z]/.test(password)) return "Password must contain an uppercase letter.";
  if (!/[0-9]/.test(password)) return "Password must contain a number.";
  if (!/[@$!%*?&#_\-]/.test(password)) return "Password must contain a special character.";
  return null;
}

function isValidEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

function truncate(str, maxLength) {
  if (str.length <= maxLength) return str;
  return `${str.slice(0, maxLength)}\u2026`;
}

function statusColor(status) {
  const map = {
    submitted: "bg-blue-100 text-blue-800",
    under_review: "bg-yellow-100 text-yellow-800",
    approved: "bg-green-100 text-green-800",
    declined: "bg-red-100 text-red-800",
    draft: "bg-gray-100 text-gray-800",
    withdrawn: "bg-gray-100 text-gray-800",
  };
  return map[status] ?? "bg-gray-100 text-gray-800";
}

function riskLevelColor(level) {
  const map = {
    low: "bg-green-100 text-green-800",
    medium: "bg-yellow-100 text-yellow-800",
    high: "bg-red-100 text-red-800",
  };
  return map[level] ?? "bg-gray-100 text-gray-800";
}

function formatFileSize(bytes) {
  if (bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
}

// ── Test suites ──────────────────────────────────────────────────────────

describe("formatCurrency", () => {
  it("formats a whole dollar amount", () => {
    assert.equal(formatCurrency(25000), "$25,000");
  });
  it("formats zero", () => {
    assert.equal(formatCurrency(0), "$0");
  });
  it("formats large amounts with commas", () => {
    assert.equal(formatCurrency(1_000_000), "$1,000,000");
  });
  it("rounds decimals up", () => {
    assert.equal(formatCurrency(1234.99), "$1,235");
  });
});

describe("calculateDTI", () => {
  it("calculates correct DTI ratio", () => {
    const dti = calculateDTI(800, 1500, 85000);
    assert.ok(Math.abs(dti - 0.325) < 0.01, `Expected ~0.325, got ${dti}`);
  });
  it("returns 1.0 for zero income", () => {
    assert.equal(calculateDTI(500, 1000, 0), 1);
  });
  it("returns 0 for zero debt and housing", () => {
    assert.equal(calculateDTI(0, 0, 60000), 0);
  });
  it("returns > 0.43 for high-debt scenario", () => {
    assert.ok(calculateDTI(3000, 2000, 60000) > 0.43);
  });
  it("returns < 0.36 for excellent scenario", () => {
    assert.ok(calculateDTI(200, 500, 100000) < 0.36);
  });
});

describe("estimateMonthlyPayment", () => {
  it("calculates payment for standard loan (25k @ 8% 36mo ≈ $783)", () => {
    const payment = estimateMonthlyPayment(25000, 0.08, 36);
    assert.ok(payment > 780 && payment < 790, `Expected ~$783, got ${payment.toFixed(2)}`);
  });
  it("returns 0 for zero term", () => {
    assert.equal(estimateMonthlyPayment(10000, 0.08, 0), 0);
  });
  it("returns principal/term for zero rate", () => {
    assert.equal(estimateMonthlyPayment(12000, 0, 12), 1000);
  });
  it("payment increases proportionally with principal", () => {
    const low = estimateMonthlyPayment(10000, 0.08, 36);
    const high = estimateMonthlyPayment(20000, 0.08, 36);
    assert.ok(Math.abs(high / low - 2) < 0.01, "Payment should double with double principal");
  });
  it("payment decreases with longer term", () => {
    const short = estimateMonthlyPayment(20000, 0.08, 24);
    const long = estimateMonthlyPayment(20000, 0.08, 60);
    assert.ok(short > long, "Shorter term should have higher payments");
  });
});

describe("validatePassword", () => {
  it("accepts a strong password", () => {
    assert.equal(validatePassword("Valid@1234"), null);
  });
  it("rejects passwords shorter than 8 chars", () => {
    assert.notEqual(validatePassword("A1@b"), null);
  });
  it("rejects passwords without uppercase", () => {
    assert.notEqual(validatePassword("valid@1234"), null);
  });
  it("rejects passwords without numbers", () => {
    assert.notEqual(validatePassword("Valid@Abc"), null);
  });
  it("rejects passwords without special chars", () => {
    assert.notEqual(validatePassword("Valid1234"), null);
  });
});

describe("isValidEmail", () => {
  it("accepts valid emails", () => {
    assert.ok(isValidEmail("user@example.com"));
    assert.ok(isValidEmail("user+tag@sub.example.org"));
  });
  it("rejects emails without @", () => {
    assert.equal(isValidEmail("notanemail.com"), false);
  });
  it("rejects emails without domain", () => {
    assert.equal(isValidEmail("user@"), false);
  });
  it("rejects empty string", () => {
    assert.equal(isValidEmail(""), false);
  });
});

describe("truncate", () => {
  it("returns string unchanged when under limit", () => {
    assert.equal(truncate("Hello", 10), "Hello");
  });
  it("truncates and adds ellipsis when over limit", () => {
    const result = truncate("Hello World", 5);
    assert.ok(result.startsWith("Hello"), "Should start with Hello");
    assert.ok(result.includes("\u2026"), "Should include ellipsis");
  });
  it("handles exact length without truncation", () => {
    assert.equal(truncate("Hello", 5), "Hello");
  });
});

describe("statusColor", () => {
  it("returns green for approved", () => {
    assert.ok(statusColor("approved").includes("green"));
  });
  it("returns red for declined", () => {
    assert.ok(statusColor("declined").includes("red"));
  });
  it("returns blue for submitted", () => {
    assert.ok(statusColor("submitted").includes("blue"));
  });
  it("returns yellow for under_review", () => {
    assert.ok(statusColor("under_review").includes("yellow"));
  });
  it("returns gray for unknown status", () => {
    assert.ok(statusColor("unknown_xyz").includes("gray"));
  });
});

describe("riskLevelColor", () => {
  it("low risk is green", () => {
    assert.ok(riskLevelColor("low").includes("green"));
  });
  it("medium risk is yellow", () => {
    assert.ok(riskLevelColor("medium").includes("yellow"));
  });
  it("high risk is red", () => {
    assert.ok(riskLevelColor("high").includes("red"));
  });
});

describe("formatFileSize", () => {
  it("formats zero bytes", () => {
    assert.equal(formatFileSize(0), "0 B");
  });
  it("formats kilobytes", () => {
    assert.equal(formatFileSize(1024), "1 KB");
  });
  it("formats megabytes", () => {
    assert.equal(formatFileSize(1024 * 1024), "1 MB");
  });
  it("formats fractional values", () => {
    assert.equal(formatFileSize(1536), "1.5 KB");
  });
});
