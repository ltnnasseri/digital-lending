import { clsx, type ClassValue } from "clsx";

/** Merge Tailwind classes safely (shadcn/ui pattern). */
export function cn(...inputs: ClassValue[]): string {
  return clsx(inputs);
}

/** Format a USD dollar amount. */
export function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(amount);
}

/** Format an ISO date string to a human-readable date. */
export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

/** Format bytes into a human-readable file size. */
export function formatFileSize(bytes: number): string {
  if (bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
}

/** Compute debt-to-income ratio. */
export function calculateDTI(
  monthlyDebt: number,
  monthlyHousing: number,
  annualIncome: number
): number {
  if (annualIncome <= 0) return 1;
  const monthlyIncome = annualIncome / 12;
  return (monthlyDebt + monthlyHousing) / monthlyIncome;
}

/** Estimate a monthly loan payment using the standard amortization formula. */
export function estimateMonthlyPayment(
  principal: number,
  annualRate: number,
  termMonths: number
): number {
  if (termMonths <= 0) return 0;
  if (annualRate === 0) return principal / termMonths;
  const r = annualRate / 12;
  return (principal * r * Math.pow(1 + r, termMonths)) / (Math.pow(1 + r, termMonths) - 1);
}

/** Return a colour class for a risk level badge. */
export function riskLevelColor(level: "low" | "medium" | "high"): string {
  const map: Record<string, string> = {
    low: "bg-green-100 text-green-800",
    medium: "bg-yellow-100 text-yellow-800",
    high: "bg-red-100 text-red-800",
  };
  return map[level] ?? "bg-gray-100 text-gray-800";
}

/** Return a colour class for an application status badge. */
export function statusColor(status: string): string {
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

/** Truncate a string with an ellipsis. */
export function truncate(str: string, maxLength: number): string {
  if (str.length <= maxLength) return str;
  return `${str.slice(0, maxLength)}…`;
}

/** Validate a simple email format. */
export function isValidEmail(email: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

/** Validate password strength (matches backend rules). */
export function validatePassword(password: string): string | null {
  if (password.length < 8) return "Password must be at least 8 characters.";
  if (!/[A-Z]/.test(password)) return "Password must contain an uppercase letter.";
  if (!/[0-9]/.test(password)) return "Password must contain a number.";
  if (!/[@$!%*?&#_\-]/.test(password)) return "Password must contain a special character.";
  return null;
}

/** Generate a short random ID (for UI keys, not security). */
export function shortId(): string {
  return Math.random().toString(36).slice(2, 9);
}
