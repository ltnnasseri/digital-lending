import { useState, useCallback } from "react";
import { applicationsApi, decisionsApi } from "@/lib/api";
import type {
  LoanApplication,
  LoanApplicationCreate,
  LoanApplicationList,
  CreditDecision,
} from "@/types";

// ── Submit a new application ─────────────────────────────────────────────────
export function useCreateApplication() {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = useCallback(async (data: LoanApplicationCreate) => {
    setIsLoading(true);
    setError(null);
    try {
      const app = await applicationsApi.create(data);
      return app;
    } catch (err: unknown) {
      const message =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Failed to submit application.";
      setError(typeof message === "string" ? message : "Failed to submit application.");
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  return { submit, isLoading, error };
}

// ── List applications ────────────────────────────────────────────────────────
export function useApplications(params?: {
  status?: string;
  page?: number;
  page_size?: number;
}) {
  const [data, setData] = useState<LoanApplicationList | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetch = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const result = await applicationsApi.list(params);
      setData(result);
    } catch {
      setError("Failed to load applications.");
    } finally {
      setIsLoading(false);
    }
  }, [params?.status, params?.page, params?.page_size]);

  return { data, isLoading, error, refetch: fetch };
}

// ── Get single application ───────────────────────────────────────────────────
export function useApplication(id: string | null) {
  const [data, setData] = useState<LoanApplication | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetch = useCallback(async () => {
    if (!id) return;
    setIsLoading(true);
    setError(null);
    try {
      const app = await applicationsApi.get(id);
      setData(app);
    } catch {
      setError("Application not found.");
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  return { data, isLoading, error, refetch: fetch };
}

// ── AI credit scoring ─────────────────────────────────────────────────────────
export function useAIScoring() {
  const [decision, setDecision] = useState<CreditDecision | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const score = useCallback(async (applicationId: string) => {
    setIsLoading(true);
    setError(null);
    try {
      const result = await decisionsApi.score(applicationId);
      setDecision(result);
      return result;
    } catch {
      setError("AI scoring failed. Please try again.");
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const getDecision = useCallback(async (applicationId: string) => {
    setIsLoading(true);
    setError(null);
    try {
      const result = await decisionsApi.get(applicationId);
      setDecision(result);
      return result;
    } catch {
      setDecision(null);
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  return { decision, isLoading, error, score, getDecision };
}
