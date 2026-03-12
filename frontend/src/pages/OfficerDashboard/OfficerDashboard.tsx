/**
 * Officer Dashboard — shows all applications in a queue with
 * AI score badges, risk level indicators, and approve/decline actions.
 */
import React, { useEffect, useState } from "react";
import { applicationsApi, decisionsApi } from "@/lib/api";
import type { LoanApplication, CreditDecision, ApplicationStatus } from "@/types";
import { cn, formatCurrency, formatDate, statusColor, riskLevelColor } from "@/lib/utils";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import {
  CheckCircle,
  XCircle,
  Clock,
  Brain,
  TrendingUp,
  TrendingDown,
  RefreshCw,
  AlertTriangle,
} from "lucide-react";

// ── Status filter tabs ────────────────────────────────────────────────────
const STATUS_FILTERS: { label: string; value: string | undefined }[] = [
  { label: "All", value: undefined },
  { label: "Submitted", value: "submitted" },
  { label: "Under Review", value: "under_review" },
  { label: "Approved", value: "approved" },
  { label: "Declined", value: "declined" },
];

// ── Risk score badge component ────────────────────────────────────────────
function AIScoreBadge({ score, riskLevel }: { score: number | null; riskLevel: string | null }) {
  if (score === null) {
    return (
      <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
        <Brain className="w-3 h-3" />
        No score
      </span>
    );
  }
  const colors =
    (riskLevel === "low"
      ? "bg-green-100 text-green-800"
      : riskLevel === "high"
      ? "bg-red-100 text-red-800"
      : "bg-yellow-100 text-yellow-800");

  return (
    <span className={cn("inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold", colors)}>
      <Brain className="w-3 h-3" />
      {score}/100
    </span>
  );
}

// ── Application row ───────────────────────────────────────────────────────
function ApplicationRow({
  app,
  decision,
  onView,
  onDecide,
  onScore,
}: {
  app: LoanApplication;
  decision: CreditDecision | null;
  onView: () => void;
  onDecide: (decision: "approved" | "declined" | "under_review", notes?: string) => void;
  onScore: () => void;
}) {
  const canDecide = app.status === "submitted" || app.status === "under_review";

  return (
    <tr className="border-b hover:bg-muted/50 transition-colors">
      <td className="py-3 px-4">
        <div>
          <p className="text-sm font-medium">{app.applicant_id.slice(0, 8)}…</p>
          <p className="text-xs text-muted-foreground capitalize">
            {app.loan_type} • {formatCurrency(app.requested_amount)}
          </p>
        </div>
      </td>
      <td className="py-3 px-4 text-sm">{app.loan_purpose}</td>
      <td className="py-3 px-4">
        <span className={cn("px-2 py-0.5 rounded-full text-xs font-medium", statusColor(app.status))}>
          {app.status.replace("_", " ")}
        </span>
      </td>
      <td className="py-3 px-4">
        <AIScoreBadge score={decision?.ai_score ?? null} riskLevel={decision?.risk_level ?? null} />
      </td>
      <td className="py-3 px-4 text-xs text-muted-foreground">{formatDate(app.created_at)}</td>
      <td className="py-3 px-4">
        <div className="flex gap-1">
          <Button size="sm" variant="outline" onClick={onView}>
            View
          </Button>
          {!decision && (
            <Button size="sm" variant="ghost" onClick={onScore} title="Run AI scoring">
              <Brain className="w-3 h-3" />
            </Button>
          )}
          {canDecide && (
            <>
              <Button
                size="sm"
                variant="outline"
                className="text-green-700 border-green-200 hover:bg-green-50"
                onClick={() => onDecide("approved")}
              >
                <CheckCircle className="w-3 h-3 mr-1" /> Approve
              </Button>
              <Button
                size="sm"
                variant="outline"
                className="text-red-700 border-red-200 hover:bg-red-50"
                onClick={() => onDecide("declined")}
              >
                <XCircle className="w-3 h-3 mr-1" /> Decline
              </Button>
            </>
          )}
        </div>
      </td>
    </tr>
  );
}

// ── Decision Modal ─────────────────────────────────────────────────────────
function DecisionModal({
  app,
  decision: pendingDecision,
  onConfirm,
  onCancel,
  isLoading,
}: {
  app: LoanApplication;
  decision: "approved" | "declined";
  onConfirm: (notes: string) => void;
  onCancel: () => void;
  isLoading: boolean;
}) {
  const [notes, setNotes] = useState("");

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            {pendingDecision === "approved" ? (
              <CheckCircle className="w-5 h-5 text-green-500" />
            ) : (
              <XCircle className="w-5 h-5 text-red-500" />
            )}
            {pendingDecision === "approved" ? "Approve" : "Decline"} Application
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-muted-foreground">
            {formatCurrency(app.requested_amount)} {app.loan_type} loan •{" "}
            {app.loan_purpose}
          </p>
          <div>
            <label className="text-sm font-medium block mb-1">Officer Notes</label>
            <textarea
              className="w-full rounded-md border border-input bg-transparent p-2 text-sm resize-none h-20"
              placeholder="Optional notes for this decision..."
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
          </div>
          <div className="flex gap-2 justify-end">
            <Button variant="outline" onClick={onCancel} disabled={isLoading}>
              Cancel
            </Button>
            <Button
              onClick={() => onConfirm(notes)}
              isLoading={isLoading}
              className={
                pendingDecision === "approved"
                  ? "bg-green-600 hover:bg-green-700 text-white"
                  : "bg-red-600 hover:bg-red-700 text-white"
              }
            >
              Confirm {pendingDecision === "approved" ? "Approval" : "Decline"}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

// ── Main Dashboard ─────────────────────────────────────────────────────────
export function OfficerDashboard() {
  const [applications, setApplications] = useState<LoanApplication[]>([]);
  const [decisions, setDecisions] = useState<Record<string, CreditDecision>>({});
  const [activeFilter, setActiveFilter] = useState<string | undefined>(undefined);
  const [isLoading, setIsLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [pendingDecision, setPendingDecision] = useState<{
    app: LoanApplication;
    type: "approved" | "declined";
  } | null>(null);
  const [stats, setStats] = useState({ total: 0, pending: 0, approved: 0, declined: 0 });

  async function loadApplications() {
    setIsLoading(true);
    try {
      const result = await applicationsApi.list({ status: activeFilter, page_size: 50 });
      setApplications(result.items);

      // Update stats
      const pending = result.items.filter(
        (a) => a.status === "submitted" || a.status === "under_review"
      ).length;
      const approved = result.items.filter((a) => a.status === "approved").length;
      const declined = result.items.filter((a) => a.status === "declined").length;
      setStats({ total: result.total, pending, approved, declined });

      // Load decisions for each app
      await Promise.allSettled(
        result.items.map((app) =>
          decisionsApi.get(app.id).then((d) => {
            setDecisions((prev) => ({ ...prev, [app.id]: d }));
          })
        )
      );
    } catch {
      // silently fail in demo
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    loadApplications();
  }, [activeFilter]);

  async function handleDecision(
    app: LoanApplication,
    decision: "approved" | "declined",
    notes: string
  ) {
    setActionLoading(true);
    try {
      await applicationsApi.decide(app.id, decision, notes);
      setApplications((prev) =>
        prev.map((a) => (a.id === app.id ? { ...a, status: decision as ApplicationStatus } : a))
      );
      setPendingDecision(null);
    } catch {
      alert("Failed to apply decision.");
    } finally {
      setActionLoading(false);
    }
  }

  async function handleScore(appId: string) {
    try {
      const result = await decisionsApi.score(appId);
      setDecisions((prev) => ({ ...prev, [appId]: result }));
    } catch {
      alert("AI scoring failed.");
    }
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Stats row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
        {[
          { label: "Total Applications", value: stats.total, icon: <RefreshCw className="w-4 h-4" />, color: "text-blue-600" },
          { label: "Pending Review", value: stats.pending, icon: <Clock className="w-4 h-4" />, color: "text-yellow-600" },
          { label: "Approved", value: stats.approved, icon: <TrendingUp className="w-4 h-4" />, color: "text-green-600" },
          { label: "Declined", value: stats.declined, icon: <TrendingDown className="w-4 h-4" />, color: "text-red-600" },
        ].map((stat) => (
          <Card key={stat.label}>
            <CardContent className="pt-4 pb-3">
              <div className={cn("flex items-center gap-2 mb-1", stat.color)}>
                {stat.icon}
                <span className="text-xs font-medium">{stat.label}</span>
              </div>
              <p className="text-2xl font-bold">{stat.value}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Filter tabs */}
      <div className="flex gap-1 mb-4 border-b">
        {STATUS_FILTERS.map((f) => (
          <button
            key={f.label}
            onClick={() => setActiveFilter(f.value)}
            className={cn(
              "px-3 py-2 text-sm font-medium transition-colors border-b-2 -mb-px",
              activeFilter === f.value
                ? "border-primary text-primary"
                : "border-transparent text-muted-foreground hover:text-foreground"
            )}
          >
            {f.label}
          </button>
        ))}
        <Button
          size="sm"
          variant="ghost"
          className="ml-auto"
          onClick={loadApplications}
        >
          <RefreshCw className="w-3 h-3 mr-1" /> Refresh
        </Button>
      </div>

      {/* Table */}
      {isLoading ? (
        <div className="flex justify-center py-16 text-muted-foreground">
          <RefreshCw className="w-6 h-6 animate-spin mr-2" /> Loading applications…
        </div>
      ) : applications.length === 0 ? (
        <div className="text-center py-16 text-muted-foreground">
          <AlertTriangle className="w-10 h-10 mx-auto mb-2 opacity-50" />
          <p>No applications found.</p>
        </div>
      ) : (
        <div className="rounded-lg border overflow-x-auto">
          <table className="w-full">
            <thead className="bg-muted/50">
              <tr>
                {["Applicant", "Purpose", "Status", "AI Score", "Submitted", "Actions"].map((h) => (
                  <th key={h} className="text-left py-2 px-4 text-xs font-semibold text-muted-foreground uppercase">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {applications.map((app) => (
                <ApplicationRow
                  key={app.id}
                  app={app}
                  decision={decisions[app.id] ?? null}
                  onView={() => (window.location.href = `/applications/${app.id}`)}
                  onDecide={(type) => setPendingDecision({ app, type })}
                  onScore={() => handleScore(app.id)}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Decision modal */}
      {pendingDecision && (
        <DecisionModal
          app={pendingDecision.app}
          decision={pendingDecision.type}
          isLoading={actionLoading}
          onConfirm={(notes) =>
            handleDecision(pendingDecision.app, pendingDecision.type, notes)
          }
          onCancel={() => setPendingDecision(null)}
        />
      )}
    </div>
  );
}
