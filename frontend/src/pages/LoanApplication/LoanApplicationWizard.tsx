/**
 * Multi-step loan application wizard.
 *
 * Steps:
 *   1. Loan Details   — type, amount, purpose, term
 *   2. Financial Info — income, employment, existing debt
 *   3. Review         — confirm all fields
 *   4. Submitted      — success state with next steps
 */
import React, { useState } from "react";
import { cn, formatCurrency, estimateMonthlyPayment, calculateDTI } from "@/lib/utils";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Card, CardContent, CardHeader, CardTitle, CardDescription, CardFooter } from "@/components/ui/Card";
import { useCreateApplication } from "@/hooks/useLoanApplication";
import type { LoanApplicationCreate, LoanType } from "@/types";
import { CheckCircle, ChevronRight, ChevronLeft, AlertCircle } from "lucide-react";

// ── Step indicator ─────────────────────────────────────────────────────────
const STEPS = ["Loan Details", "Financial Info", "Review", "Done"];

function StepIndicator({ current }: { current: number }) {
  return (
    <div className="flex items-center justify-center gap-2 mb-8">
      {STEPS.map((label, i) => (
        <React.Fragment key={label}>
          <div className="flex flex-col items-center gap-1">
            <div
              className={cn(
                "w-8 h-8 rounded-full flex items-center justify-center text-sm font-semibold",
                i < current
                  ? "bg-primary text-primary-foreground"
                  : i === current
                  ? "border-2 border-primary text-primary"
                  : "bg-muted text-muted-foreground"
              )}
            >
              {i < current ? <CheckCircle className="w-4 h-4" /> : i + 1}
            </div>
            <span className={cn("text-xs hidden sm:block", i === current ? "text-primary font-medium" : "text-muted-foreground")}>
              {label}
            </span>
          </div>
          {i < STEPS.length - 1 && (
            <div className={cn("h-0.5 w-8 sm:w-16", i < current ? "bg-primary" : "bg-muted")} />
          )}
        </React.Fragment>
      ))}
    </div>
  );
}

// ── Step 1: Loan Details ──────────────────────────────────────────────────
interface LoanDetailsForm {
  loan_type: LoanType;
  requested_amount: string;
  loan_purpose: string;
  term_months: string;
}

function LoanDetailsStep({
  form,
  onChange,
  errors,
}: {
  form: LoanDetailsForm;
  onChange: (f: Partial<LoanDetailsForm>) => void;
  errors: Partial<Record<keyof LoanDetailsForm, string>>;
}) {
  const LOAN_TYPES: { value: LoanType; label: string }[] = [
    { value: "personal", label: "Personal Loan" },
    { value: "auto", label: "Auto Loan" },
    { value: "mortgage", label: "Mortgage" },
    { value: "business", label: "Business Loan" },
  ];

  return (
    <div className="space-y-4">
      <div>
        <label className="text-sm font-medium mb-1 block">Loan Type</label>
        <div className="grid grid-cols-2 gap-2">
          {LOAN_TYPES.map((t) => (
            <button
              key={t.value}
              type="button"
              onClick={() => onChange({ loan_type: t.value })}
              className={cn(
                "p-3 rounded-lg border text-sm font-medium text-left transition-colors",
                form.loan_type === t.value
                  ? "border-primary bg-primary/10 text-primary"
                  : "border-input hover:bg-accent"
              )}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      <Input
        label="Requested Amount ($)"
        type="number"
        min="1000"
        max="10000000"
        value={form.requested_amount}
        onChange={(e) => onChange({ requested_amount: e.target.value })}
        error={errors.requested_amount}
        placeholder="e.g. 25000"
      />

      <Input
        label="Loan Purpose"
        value={form.loan_purpose}
        onChange={(e) => onChange({ loan_purpose: e.target.value })}
        error={errors.loan_purpose}
        placeholder="e.g. debt consolidation, home improvement"
      />

      <div>
        <label className="text-sm font-medium mb-1 block">Loan Term</label>
        <div className="grid grid-cols-4 gap-2">
          {[12, 24, 36, 60].map((months) => (
            <button
              key={months}
              type="button"
              onClick={() => onChange({ term_months: String(months) })}
              className={cn(
                "p-2 rounded-lg border text-sm font-medium transition-colors",
                form.term_months === String(months)
                  ? "border-primary bg-primary/10 text-primary"
                  : "border-input hover:bg-accent"
              )}
            >
              {months}mo
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

// ── Step 2: Financial Info ─────────────────────────────────────────────────
interface FinancialForm {
  annual_income: string;
  employment_status: string;
  employer_name: string;
  years_employed: string;
  credit_score: string;
  monthly_debt_payments: string;
  housing_status: string;
  monthly_housing_payment: string;
}

function FinancialInfoStep({
  form,
  onChange,
  errors,
}: {
  form: FinancialForm;
  onChange: (f: Partial<FinancialForm>) => void;
  errors: Partial<Record<keyof FinancialForm, string>>;
}) {
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input
          label="Annual Income ($)"
          type="number"
          min="0"
          value={form.annual_income}
          onChange={(e) => onChange({ annual_income: e.target.value })}
          error={errors.annual_income}
          placeholder="e.g. 85000"
        />
        <div>
          <label className="text-sm font-medium mb-1 block">Employment Status</label>
          <select
            className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm"
            value={form.employment_status}
            onChange={(e) => onChange({ employment_status: e.target.value })}
          >
            <option value="employed">Employed (Full-time)</option>
            <option value="part_time">Employed (Part-time)</option>
            <option value="self_employed">Self-employed</option>
            <option value="retired">Retired</option>
            <option value="unemployed">Unemployed</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input
          label="Employer Name"
          value={form.employer_name}
          onChange={(e) => onChange({ employer_name: e.target.value })}
          placeholder="e.g. Acme Corp"
        />
        <Input
          label="Years at Current Job"
          type="number"
          min="0"
          step="0.5"
          value={form.years_employed}
          onChange={(e) => onChange({ years_employed: e.target.value })}
          placeholder="e.g. 3.5"
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input
          label="Credit Score (Optional)"
          type="number"
          min="300"
          max="850"
          value={form.credit_score}
          onChange={(e) => onChange({ credit_score: e.target.value })}
          error={errors.credit_score}
          helperText="300–850. Leave blank if unknown."
        />
        <Input
          label="Monthly Debt Payments ($)"
          type="number"
          min="0"
          value={form.monthly_debt_payments}
          onChange={(e) => onChange({ monthly_debt_payments: e.target.value })}
          placeholder="e.g. 500"
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="text-sm font-medium mb-1 block">Housing Status</label>
          <select
            className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm"
            value={form.housing_status}
            onChange={(e) => onChange({ housing_status: e.target.value })}
          >
            <option value="renting">Renting</option>
            <option value="own_with_mortgage">Own with Mortgage</option>
            <option value="own_outright">Own Outright</option>
            <option value="living_with_family">Living with Family</option>
          </select>
        </div>
        <Input
          label="Monthly Housing Payment ($)"
          type="number"
          min="0"
          value={form.monthly_housing_payment}
          onChange={(e) => onChange({ monthly_housing_payment: e.target.value })}
          placeholder="e.g. 1500"
        />
      </div>
    </div>
  );
}

// ── Step 3: Review ─────────────────────────────────────────────────────────
function ReviewStep({
  loanDetails,
  financial,
}: {
  loanDetails: LoanDetailsForm;
  financial: FinancialForm;
}) {
  const amount = parseFloat(loanDetails.requested_amount) || 0;
  const term = parseInt(loanDetails.term_months) || 36;
  const income = parseFloat(financial.annual_income) || 0;
  const debt = parseFloat(financial.monthly_debt_payments) || 0;
  const housing = parseFloat(financial.monthly_housing_payment) || 0;
  const payment = estimateMonthlyPayment(amount, 0.08, term);
  const dti = calculateDTI(debt + payment, housing, income);

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Loan Details</CardTitle>
          </CardHeader>
          <CardContent className="text-sm space-y-1">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Type</span>
              <span className="capitalize">{loanDetails.loan_type}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Amount</span>
              <span>{formatCurrency(amount)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Term</span>
              <span>{term} months</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Est. Payment</span>
              <span className="font-medium">{formatCurrency(payment)}/mo</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Financial Summary</CardTitle>
          </CardHeader>
          <CardContent className="text-sm space-y-1">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Annual Income</span>
              <span>{formatCurrency(income)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Employment</span>
              <span className="capitalize">{financial.employment_status.replace("_", " ")}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">DTI Ratio</span>
              <span className={dti > 0.43 ? "text-red-600 font-medium" : "text-green-600 font-medium"}>
                {(dti * 100).toFixed(1)}%
              </span>
            </div>
          </CardContent>
        </Card>
      </div>

      {dti > 0.43 && (
        <div className="flex gap-2 p-3 rounded-lg bg-yellow-50 border border-yellow-200 text-yellow-800 text-sm">
          <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
          <p>Your estimated DTI ratio is {(dti * 100).toFixed(1)}%, which is above the typical 43% threshold. This may affect approval odds.</p>
        </div>
      )}

      <p className="text-xs text-muted-foreground">
        By submitting, you authorize LendIQ to review your application and perform a credit check. This will not affect your credit score.
      </p>
    </div>
  );
}

// ── Main Wizard Component ─────────────────────────────────────────────────
export function LoanApplicationWizard() {
  const [step, setStep] = useState(0);
  const [submittedAppId, setSubmittedAppId] = useState<string | null>(null);
  const { submit, isLoading, error: submitError } = useCreateApplication();

  const [loanDetails, setLoanDetails] = useState<LoanDetailsForm>({
    loan_type: "personal",
    requested_amount: "",
    loan_purpose: "",
    term_months: "36",
  });

  const [financial, setFinancial] = useState<FinancialForm>({
    annual_income: "",
    employment_status: "employed",
    employer_name: "",
    years_employed: "",
    credit_score: "",
    monthly_debt_payments: "0",
    housing_status: "renting",
    monthly_housing_payment: "0",
  });

  const [errors, setErrors] = useState<Record<string, string>>({});

  function validateStep(s: number): boolean {
    const newErrors: Record<string, string> = {};

    if (s === 0) {
      if (!loanDetails.requested_amount || parseFloat(loanDetails.requested_amount) < 1000)
        newErrors.requested_amount = "Minimum loan amount is $1,000.";
      if (!loanDetails.loan_purpose.trim())
        newErrors.loan_purpose = "Please describe the loan purpose.";
    }

    if (s === 1) {
      if (!financial.annual_income || parseFloat(financial.annual_income) <= 0)
        newErrors.annual_income = "Please enter your annual income.";
      if (financial.credit_score && (parseInt(financial.credit_score) < 300 || parseInt(financial.credit_score) > 850))
        newErrors.credit_score = "Credit score must be between 300 and 850.";
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  }

  async function handleNext() {
    if (!validateStep(step)) return;
    if (step < 2) {
      setStep((s) => s + 1);
      return;
    }
    // Submit
    const payload: LoanApplicationCreate = {
      loan_type: loanDetails.loan_type,
      requested_amount: parseFloat(loanDetails.requested_amount),
      loan_purpose: loanDetails.loan_purpose,
      term_months: parseInt(loanDetails.term_months),
      applicant: {
        annual_income: parseFloat(financial.annual_income),
        employment_status: financial.employment_status,
        employer_name: financial.employer_name || undefined,
        years_employed: financial.years_employed ? parseFloat(financial.years_employed) : undefined,
        credit_score: financial.credit_score ? parseInt(financial.credit_score) : undefined,
        monthly_debt_payments: parseFloat(financial.monthly_debt_payments) || 0,
        housing_status: financial.housing_status,
        monthly_housing_payment: parseFloat(financial.monthly_housing_payment) || 0,
      },
    };

    const result = await submit(payload);
    if (result) {
      setSubmittedAppId(result.id);
      setStep(3);
    }
  }

  if (step === 3 && submittedAppId) {
    return (
      <Card className="max-w-lg mx-auto mt-8">
        <CardContent className="pt-8 text-center">
          <CheckCircle className="w-16 h-16 text-green-500 mx-auto mb-4" />
          <h2 className="text-xl font-bold mb-2">Application Submitted!</h2>
          <p className="text-muted-foreground mb-4">
            Your loan application has been received. Application ID:
          </p>
          <code className="px-3 py-1 rounded bg-muted text-sm font-mono">{submittedAppId}</code>
          <div className="mt-6 space-y-2 text-sm text-left bg-muted/50 rounded-lg p-4">
            <p className="font-medium">Next steps:</p>
            <ol className="list-decimal list-inside space-y-1 text-muted-foreground">
              <li>AI credit scoring will run automatically</li>
              <li>Upload supporting documents for faster processing</li>
              <li>A loan officer will review within 2–3 business days</li>
              <li>You'll receive an email when a decision is made</li>
            </ol>
          </div>
          <div className="flex gap-3 mt-6 justify-center">
            <Button variant="outline" onClick={() => window.location.href = "/dashboard"}>
              View Dashboard
            </Button>
            <Button onClick={() => window.location.href = `/documents?app=${submittedAppId}`}>
              Upload Documents
            </Button>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="max-w-2xl mx-auto py-8 px-4">
      <h1 className="text-2xl font-bold text-center mb-2">Apply for a Loan</h1>
      <p className="text-center text-muted-foreground mb-6 text-sm">
        Complete the form below. Our AI will assess your application instantly.
      </p>
      <StepIndicator current={step} />

      <Card>
        <CardHeader>
          <CardTitle>{STEPS[step]}</CardTitle>
          {step === 0 && <CardDescription>Tell us about the loan you need.</CardDescription>}
          {step === 1 && <CardDescription>Help us understand your financial situation.</CardDescription>}
          {step === 2 && <CardDescription>Review your application before submitting.</CardDescription>}
        </CardHeader>
        <CardContent>
          {step === 0 && (
            <LoanDetailsStep
              form={loanDetails}
              onChange={(f) => setLoanDetails((prev) => ({ ...prev, ...f }))}
              errors={errors as Partial<Record<keyof LoanDetailsForm, string>>}
            />
          )}
          {step === 1 && (
            <FinancialInfoStep
              form={financial}
              onChange={(f) => setFinancial((prev) => ({ ...prev, ...f }))}
              errors={errors as Partial<Record<keyof FinancialForm, string>>}
            />
          )}
          {step === 2 && <ReviewStep loanDetails={loanDetails} financial={financial} />}
        </CardContent>
        <CardFooter className="flex justify-between">
          {step > 0 ? (
            <Button variant="outline" onClick={() => setStep((s) => s - 1)}>
              <ChevronLeft className="w-4 h-4 mr-1" /> Back
            </Button>
          ) : (
            <div />
          )}
          <Button onClick={handleNext} isLoading={isLoading}>
            {step === 2 ? "Submit Application" : "Next"} <ChevronRight className="w-4 h-4 ml-1" />
          </Button>
        </CardFooter>
      </Card>

      {submitError && (
        <div className="mt-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-800 text-sm flex gap-2">
          <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
          {submitError}
        </div>
      )}
    </div>
  );
}
