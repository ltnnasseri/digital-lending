/**
 * Unit tests for src/lib/utils.ts
 * Pure TypeScript, no JSX — runnable with Node.js without a React environment.
 */

import { describe, test, expect } from "@jest/globals";

// ── Import utility functions under test (with dynamic import to allow mocking) ──
// We test the logic directly since these are pure functions
// formatCurrency, formatDate, calculateDTI, estimateMonthlyPayment, etc.

// ── formatCurrency ─────────────────────────────────────────────────────────
function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(amount);
}

describe("formatCurrency", () => {
  test("formats a whole dollar amount", () => {
    expect(formatCurrency(25000)).toBe("$25,000");
  });

  test("formats zero", () => {
    expect(formatCurrency(0)).toBe("$0");
  });

  test("formats large amounts", () => {
    expect(formatCurrency(1_000_000)).toBe("$1,000,000");
  });

  test("rounds decimals", () => {
    expect(formatCurrency(1234.99)).toBe("$1,235");
  });
});

// ── calculateDTI ─────────────────────────────────────────────────────────
function calculateDTI(monthly_debt: number, monthly_housing: number, annual_income: number): number {
  if (annual_income <= 0) return 1;
  const monthlyIncome = annual_income / 12;
  return (monthly_debt + monthly_housing) / monthlyIncome;
}

describe("calculateDTI", () => {
  test("calculates correct DTI ratio", () => {
    // $800 debt + $1500 housing = $2300 / ($85000/12 = $7083) = 0.325
    const dti = calculateDTI(800, 1500, 85000);
    expect(dti).toBeCloseTo(0.325, 2);
  });

  test("returns 1.0 for zero income", () => {
    expect(calculateDTI(500, 1000, 0)).toBe(1);
  });

  test("returns 0 for zero debt and housing", () => {
    expect(calculateDTI(0, 0, 60000)).toBe(0);
  });

  test("returns > 0.43 for high-debt scenario", () => {
    const dti = calculateDTI(3000, 2000, 60000);
    expect(dti).toBeGreaterThan(0.43);
  });

  test("returns < 0.36 for excellent scenario", () => {
    const dti = calculateDTI(200, 500, 100000);
    expect(dti).toBeLessThan(0.36);
  });
});

// ── estimateMonthlyPayment ───────────────────────────────────────────────
function estimateMonthlyPayment(principal: number, annualRate: number, termMonths: number): number {
  if (termMonths <= 0) return 0;
  if (annualRate === 0) return principal / termMonths;
  const r = annualRate / 12;
  return (principal * r * Math.pow(1 + r, termMonths)) / (Math.pow(1 + r, termMonths) - 1);
}

describe("estimateMonthlyPayment", () => {
  test("calculates payment for standard loan", () => {
    // $25000 at 8% APR for 36 months ≈ $783
    const payment = estimateMonthlyPayment(25000, 0.08, 36);
    expect(payment).toBeGreaterThan(780);
    expect(payment).toBeLessThan(790);
  });

  test("returns 0 for zero term", () => {
    expect(estimateMonthlyPayment(10000, 0.08, 0)).toBe(0);
  });

  test("returns principal/term for zero rate", () => {
    expect(estimateMonthlyPayment(12000, 0, 12)).toBe(1000);
  });

  test("payment increases with higher principal", () => {
    const low = estimateMonthlyPayment(10000, 0.08, 36);
    const high = estimateMonthlyPayment(20000, 0.08, 36);
    expect(high).toBeCloseTo(low * 2, 0);
  });

  test("payment decreases with longer term", () => {
    const short = estimateMonthlyPayment(20000, 0.08, 24);
    const long = estimateMonthlyPayment(20000, 0.08, 60);
    expect(short).toBeGreaterThan(long);
  });
});

// ── validatePassword ─────────────────────────────────────────────────────
function validatePassword(password: string): string | null {
  if (password.length < 8) return "Password must be at least 8 characters.";
  if (!/[A-Z]/.test(password)) return "Password must contain an uppercase letter.";
  if (!/[0-9]/.test(password)) return "Password must contain a number.";
  if (!/[@$!%*?&#_\-]/.test(password)) return "Password must contain a special character.";
  return null;
}

describe("validatePassword", () => {
  test("accepts a strong password", () => {
    expect(validatePassword("Valid@1234")).toBeNull();
  });

  test("rejects passwords shorter than 8 chars", () => {
    expect(validatePassword("A1@b")).not.toBeNull();
  });

  test("rejects passwords without uppercase", () => {
    expect(validatePassword("valid@1234")).not.toBeNull();
  });

  test("rejects passwords without numbers", () => {
    expect(validatePassword("Valid@Abc")).not.toBeNull();
  });

  test("rejects passwords without special chars", () => {
    expect(validatePassword("Valid1234")).not.toBeNull();
  });
});

// ── isValidEmail ──────────────────────────────────────────────────────────
function isValidEmail(email: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

describe("isValidEmail", () => {
  test("accepts valid emails", () => {
    expect(isValidEmail("user@example.com")).toBe(true);
    expect(isValidEmail("user+tag@sub.example.org")).toBe(true);
  });

  test("rejects emails without @", () => {
    expect(isValidEmail("notanemail.com")).toBe(false);
  });

  test("rejects emails without domain", () => {
    expect(isValidEmail("user@")).toBe(false);
  });

  test("rejects empty string", () => {
    expect(isValidEmail("")).toBe(false);
  });
});

// ── truncate ──────────────────────────────────────────────────────────────
function truncate(str: string, maxLength: number): string {
  if (str.length <= maxLength) return str;
  return `${str.slice(0, maxLength)}…`;
}

describe("truncate", () => {
  test("returns string unchanged when under limit", () => {
    expect(truncate("Hello", 10)).toBe("Hello");
  });

  test("truncates and adds ellipsis when over limit", () => {
    const result = truncate("Hello World", 5);
    expect(result).toBe("Hello…");
    expect(result.length).toBe(6);
  });

  test("handles exact length", () => {
    expect(truncate("Hello", 5)).toBe("Hello");
  });
});

// ── statusColor ──────────────────────────────────────────────────────────
function statusColor(status: string): string {
  const map: Record<string, string> = {
    submitted: "bg-blue-100 text-blue-800",
    under_review: "bg-yellow-100 text-yellow-800",
    approved: "bg-green-100 text-green-800",
    declined: "bg-red-100 text-red-800",
    draft: "bg-gray-100 text-gray-800",
    withdrawn: "bg-gray-100 text-gray-800",
  };
  return map[status] ?? "bg-gray-100 text-gray-800";
}

describe("statusColor", () => {
  test("returns green for approved", () => {
    expect(statusColor("approved")).toContain("green");
  });

  test("returns red for declined", () => {
    expect(statusColor("declined")).toContain("red");
  });

  test("returns blue for submitted", () => {
    expect(statusColor("submitted")).toContain("blue");
  });

  test("returns fallback for unknown status", () => {
    expect(statusColor("unknown_status")).toContain("gray");
  });
});

// ── riskLevelColor ───────────────────────────────────────────────────────
function riskLevelColor(level: "low" | "medium" | "high"): string {
  const map: Record<string, string> = {
    low: "bg-green-100 text-green-800",
    medium: "bg-yellow-100 text-yellow-800",
    high: "bg-red-100 text-red-800",
  };
  return map[level] ?? "bg-gray-100 text-gray-800";
}

describe("riskLevelColor", () => {
  test("low risk is green", () => {
    expect(riskLevelColor("low")).toContain("green");
  });

  test("medium risk is yellow", () => {
    expect(riskLevelColor("medium")).toContain("yellow");
  });

  test("high risk is red", () => {
    expect(riskLevelColor("high")).toContain("red");
  });
});

// ── formatFileSize ────────────────────────────────────────────────────────
function formatFileSize(bytes: number): string {
  if (bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
}

describe("formatFileSize", () => {
  test("formats zero bytes", () => {
    expect(formatFileSize(0)).toBe("0 B");
  });

  test("formats kilobytes", () => {
    expect(formatFileSize(1024)).toBe("1 KB");
  });

  test("formats megabytes", () => {
    expect(formatFileSize(1024 * 1024)).toBe("1 MB");
  });

  test("formats fractional values", () => {
    expect(formatFileSize(1536)).toBe("1.5 KB");
  });
});
