/**
 * My Applications — applicant's personal dashboard.
 * Shows all their submitted applications with status, AI score, and quick actions.
 */
import React, { useEffect, useState } from "react";
import { applicationsApi, decisionsApi } from "@/lib/api";
import type { LoanApplication, CreditDecision } from "@/types";
import { cn, formatCurrency, formatDate, statusColor } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import {
  Brain,
  PlusCircle,
  RefreshCw,
  FileText,
  CheckCircle,
  XCircle,
  Clock,
  AlertCircle,
  ChevronRight,
  TrendingUp,
} from "lucide-react";

// ── Status icon map ─────────────────────────────────────────────────────────
function StatusIcon({ status }: { status: string }) {
  if (status === "approved")   return <CheckCircle className="w-4 h-4 text-green-500" />;
  if (status === "declined")   return <XCircle className="w-4 h-4 text-red-500" />;
  if (status === "under_review") return <Clock className="w-4 h-4 text-yellow-500" />;
  if (status === "submitted")  return <Clock className="w-4 h-4 text-blue-500" />;
  return <AlertCircle className="w-4 h-4 text-muted-foreground" />;
}

// ── AI Score pill ────────────────────────────────────────────────────────────
function ScorePill({ decision }: { decision: CreditDecision | null }) {
  if (!decision?.ai_score) {
    return <span className="text-xs text-muted-foreground">No AI score yet</span>;
  }
  const color =
    decision.risk_level === "low"
      ? "bg-green-100 text-green-800"
      : decision.risk_level === "high"
      ? "bg-red-100 text-red-800"
      : "bg-yellow-100 text-yellow-800";

  return (
    <span className={cn("inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold", color)}>
      <Brain className="w-3 h-3" />
      {decision.ai_score}/100 · {decision.recommendation}
    </span>
  );
}

// ── Empty state ──────────────────────────────────────────────────────────────
function EmptyState() {
  return (
    <div className="text-center py-16">
      <FileText className="w-12 h-12 text-muted-foreground/40 mx-auto mb-4" />
      <h3 className="text-lg font-semibold mb-1">No applications yet</h3>
      <p className="text-sm text-muted-foreground mb-6">
        Apply for a loan to get started. Our AI will assess your application instantly.
      </p>
      <Button onClick={() => (window.location.hash = "#/apply")}>
        <PlusCircle className="w-4 h-4 mr-2" /> Apply for a Loan
      </Button>
    </div>
  );
}

// ── Summary stats ───────────────────────────────────────────────────────────
function SummaryStats({ apps }: { apps: LoanApplication[] }) {
  const submitted   = apps.filter((a) => a.status === "submitted" || a.status === "under_review").length;
  const approved    = apps.filter((a) => a.status === "approved").length;
  const declined    = apps.filter((a) => a.status === "declined").length;
  const totalAmount = apps
    .filter((a) => a.status === "approved")
    .reduce((s, a) => s + a.requested_amount, 0);

  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
      {[
        { label: "Total Applications", value: apps.length, icon: <FileText className="w-4 h-4" />, color: "text-blue-600" },
        { label: "Under Review",       value: submitted,   icon: <Clock className="w-4 h-4" />,     color: "text-yellow-600" },
        { label: "Approved",           value: approved,    icon: <CheckCircle className="w-4 h-4" />, color: "text-green-600" },
        { label: "Approved Amount",    value: totalAmount > 0 ? formatCurrency(totalAmount) : "$0", icon: <TrendingUp className="w-4 h-4" />, color: "text-primary" },
      ].map((s) => (
        <Card key={s.label}>
          <CardContent className="pt-4 pb-3">
            <div className={cn("flex items-center gap-1.5 mb-1", s.color)}>
              {s.icon}
              <span className="text-xs font-medium">{s.label}</span>
            </div>
            <p className="text-xl font-bold">{s.value}</p>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

// ── Application card ─────────────────────────────────────────────────────────
function ApplicationCard({
  app,
  decision,
  onRequestScore,
  scoringId,
}: {
  app: LoanApplication;
  decision: CreditDecision | null;
  onRequestScore: (id: string) => void;
  scoringId: string | null;
}) {
  const isScoring = scoringId === app.id;

  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardContent className="pt-5">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1 min-w-0">
            {/* Title row */}
            <div className="flex items-center gap-2 mb-1">
              <StatusIcon status={app.status} />
              <span className="font-semibold text-sm capitalize">
                {app.loan_type} Loan — {formatCurrency(app.requested_amount)}
              </span>
            </div>

            {/* Meta row */}
            <p className="text-xs text-muted-foreground mb-2">
              {app.loan_purpose.replace(/_/g, " ")} · {app.term_months} months · Applied {formatDate(app.created_at)}
            </p>

            {/* Status + AI score */}
            <div className="flex flex-wrap items-center gap-2">
              <span className={cn("px-2 py-0.5 rounded-full text-xs font-medium", statusColor(app.status))}>
                {app.status.replace(/_/g, " ")}
              </span>
              <ScorePill decision={decision} />
            </div>

            {/* Officer notes */}
            {app.officer_notes && (
              <p className="mt-2 text-xs text-muted-foreground italic border-l-2 border-muted pl-2">
                Officer note: {app.officer_notes}
              </p>
            )}
          </div>

          {/* Actions */}
          <div className="flex flex-col gap-1.5 shrink-0">
            {!decision && !isScoring && (
              <Button
                size="sm"
                variant="outline"
                onClick={() => onRequestScore(app.id)}
                title="Request AI credit score"
              >
                <Brain className="w-3 h-3 mr-1" /> Get AI Score
              </Button>
            )}
            {isScoring && (
              <Button size="sm" variant="outline" disabled>
                <RefreshCw className="w-3 h-3 mr-1 animate-spin" /> Scoring…
              </Button>
            )}
            <Button
              size="sm"
              variant="ghost"
              onClick={() => (window.location.hash = `#/documents?app=${app.id}`)}
            >
              <FileText className="w-3 h-3 mr-1" /> Documents
            </Button>
          </div>
        </div>

        {/* Decision explanation if scored */}
        {decision?.decision_explanation && (
          <div className="mt-3 pt-3 border-t">
            <p className="text-xs text-muted-foreground leading-relaxed">
              <span className="font-medium text-foreground">AI Assessment: </span>
              {decision.decision_explanation}
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

// ── Main component ───────────────────────────────────────────────────────────
export function MyApplications() {
  const [apps, setApps] = useState<LoanApplication[]>([]);
  const [decisions, setDecisions] = useState<Record<string, CreditDecision>>({});
  const [isLoading, setIsLoading] = useState(true);
  const [scoringId, setScoringId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function loadApplications() {
    setIsLoading(true);
    setError(null);
    try {
      const result = await applicationsApi.list({ page_size: 50 });
      setApps(result.items);

      // Load AI decisions in parallel (silently ignore missing ones)
      await Promise.allSettled(
        result.items.map((app) =>
          decisionsApi.get(app.id).then((d) =>
            setDecisions((prev) => ({ ...prev, [app.id]: d }))
          )
        )
      );
    } catch {
      setError("Could not load your applications. Please try again.");
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    loadApplications();
  }, []);

  async function handleRequestScore(appId: string) {
    setScoringId(appId);
    try {
      const result = await decisionsApi.score(appId);
      setDecisions((prev) => ({ ...prev, [appId]: result }));
    } catch {
      alert("AI scoring failed — please try again.");
    } finally {
      setScoringId(null);
    }
  }

  return (
    <div className="max-w-3xl mx-auto p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">My Applications</h1>
          <p className="text-sm text-muted-foreground mt-0.5">
            Track your loan applications and AI credit scores
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={loadApplications} disabled={isLoading}>
            <RefreshCw className={cn("w-3 h-3 mr-1", isLoading && "animate-spin")} />
            Refresh
          </Button>
          <Button size="sm" onClick={() => (window.location.hash = "#/apply")}>
            <PlusCircle className="w-3 h-3 mr-1" /> New Application
          </Button>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="flex gap-2 p-3 rounded-lg bg-red-50 border border-red-200 text-red-800 text-sm mb-4">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" /> {error}
        </div>
      )}

      {/* Loading */}
      {isLoading ? (
        <div className="flex justify-center py-16 text-muted-foreground">
          <RefreshCw className="w-5 h-5 animate-spin mr-2" /> Loading applications…
        </div>
      ) : apps.length === 0 ? (
        <EmptyState />
      ) : (
        <>
          <SummaryStats apps={apps} />
          <div className="space-y-3">
            {apps.map((app) => (
              <ApplicationCard
                key={app.id}
                app={app}
                decision={decisions[app.id] ?? null}
                onRequestScore={handleRequestScore}
                scoringId={scoringId}
              />
            ))}
          </div>
        </>
      )}
    </div>
  );
}
