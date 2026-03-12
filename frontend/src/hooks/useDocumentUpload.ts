import { useState, useCallback } from "react";
import { documentsApi } from "@/lib/api";
import type { Document, DocumentType } from "@/types";

export interface UploadState {
  file: File | null;
  documentType: DocumentType;
  isUploading: boolean;
  progress: number;
  result: Document | null;
  error: string | null;
}

const INITIAL_STATE: UploadState = {
  file: null,
  documentType: "pay_stub",
  isUploading: false,
  progress: 0,
  result: null,
  error: null,
};

export function useDocumentUpload(applicationId: string) {
  const [state, setState] = useState<UploadState>(INITIAL_STATE);
  const [pollInterval, setPollInterval] = useState<ReturnType<typeof setInterval> | null>(null);

  const setFile = useCallback((file: File | null) => {
    setState((prev) => ({ ...prev, file, error: null }));
  }, []);

  const setDocumentType = useCallback((documentType: DocumentType) => {
    setState((prev) => ({ ...prev, documentType }));
  }, []);

  const upload = useCallback(async () => {
    if (!state.file) return;

    setState((prev) => ({
      ...prev,
      isUploading: true,
      progress: 10,
      error: null,
      result: null,
    }));

    try {
      setState((prev) => ({ ...prev, progress: 30 }));
      const doc = await documentsApi.upload(applicationId, state.documentType, state.file);
      setState((prev) => ({ ...prev, progress: 60, result: doc }));

      // Poll for extraction completion
      const intervalId = setInterval(async () => {
        try {
          const updated = await documentsApi.get(doc.id);
          setState((prev) => ({ ...prev, result: updated }));

          if (updated.status === "extracted" || updated.status === "failed") {
            clearInterval(intervalId);
            setState((prev) => ({
              ...prev,
              isUploading: false,
              progress: 100,
            }));
          }
        } catch {
          clearInterval(intervalId);
          setState((prev) => ({
            ...prev,
            isUploading: false,
            error: "Failed to check extraction status.",
          }));
        }
      }, 2000);

      setPollInterval(intervalId);
    } catch (err: unknown) {
      const message =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Upload failed.";
      setState((prev) => ({
        ...prev,
        isUploading: false,
        progress: 0,
        error: typeof message === "string" ? message : "Upload failed.",
      }));
    }
  }, [applicationId, state.file, state.documentType]);

  const reset = useCallback(() => {
    if (pollInterval) clearInterval(pollInterval);
    setState(INITIAL_STATE);
  }, [pollInterval]);

  return { ...state, setFile, setDocumentType, upload, reset };
}
