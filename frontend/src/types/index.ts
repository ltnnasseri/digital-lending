// ── Auth ─────────────────────────────────────────────────────────────────────

export type UserRole = "applicant" | "officer" | "admin";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

// ── Loan Application ─────────────────────────────────────────────────────────

export type LoanType = "personal" | "auto" | "mortgage" | "business";
export type ApplicationStatus =
  | "draft"
  | "submitted"
  | "under_review"
  | "approved"
  | "declined"
  | "withdrawn";

export interface ApplicantFinancialInfo {
  annual_income: number;
  employment_status: string;
  employer_name?: string;
  years_employed?: number;
  credit_score?: number;
  monthly_debt_payments: number;
  housing_status?: string;
  monthly_housing_payment: number;
}

export interface LoanApplicationCreate {
  loan_type: LoanType;
  requested_amount: number;
  loan_purpose: string;
  term_months: number;
  applicant: ApplicantFinancialInfo;
}

export interface LoanApplication {
  id: string;
  applicant_id: string;
  loan_type: LoanType;
  requested_amount: number;
  loan_purpose: string;
  term_months: number;
  status: ApplicationStatus;
  annual_income: number;
  employment_status: string;
  employer_name?: string;
  years_employed?: number;
  credit_score?: number;
  monthly_debt_payments: number;
  housing_status?: string;
  monthly_housing_payment: number;
  reviewed_by?: string;
  officer_notes?: string;
  created_at: string;
  updated_at: string;
}

export interface LoanApplicationList {
  items: LoanApplication[];
  total: number;
  page: number;
  page_size: number;
}

// ── Credit Decision ──────────────────────────────────────────────────────────

export type RiskLevel = "low" | "medium" | "high";
export type Recommendation = "approve" | "review" | "decline";

export interface CreditDecision {
  application_id: string;
  ai_score: number | null;
  recommendation: Recommendation | null;
  risk_level: RiskLevel | null;
  decision_explanation: string | null;
  key_risk_factors: string[];
  key_strengths: string[];
  model_used: string | null;
  processing_time_ms: number | null;
  created_at: string;
}

// ── Document ─────────────────────────────────────────────────────────────────

export type DocumentType =
  | "pay_stub"
  | "tax_return"
  | "bank_statement"
  | "id_document"
  | "other";
export type DocumentStatus = "uploaded" | "processing" | "extracted" | "failed";

export interface Document {
  id: string;
  application_id: string;
  document_type: DocumentType;
  filename: string;
  status: DocumentStatus;
  extracted_fields: Record<string, unknown> | null;
  confidence_score: number | null;
  discrepancies: Array<Record<string, unknown>> | null;
  created_at: string;
}

// ── Chat ─────────────────────────────────────────────────────────────────────

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
}

export interface ChatResponse {
  session_id: string;
  response: string;
  message_id: string;
}

export interface ChatHistoryEntry {
  role: "user" | "assistant";
  content: string;
}

// ── API Error ────────────────────────────────────────────────────────────────

export interface ApiError {
  detail: string | Record<string, unknown>;
  status?: number;
}
