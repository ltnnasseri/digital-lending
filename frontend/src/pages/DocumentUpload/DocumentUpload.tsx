/**
 * Document Upload page.
 * Drag-and-drop file upload with progress indicator and AI extraction preview.
 */
import React, { useCallback, useRef, useState } from "react";
import { useDocumentUpload } from "@/hooks/useDocumentUpload";
import type { DocumentType } from "@/types";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/Card";
import { cn, formatFileSize } from "@/lib/utils";
import {
  Upload,
  FileText,
  CheckCircle,
  AlertCircle,
  X,
  Eye,
  Loader,
} from "lucide-react";

const DOCUMENT_TYPES: { value: DocumentType; label: string; description: string }[] = [
  { value: "pay_stub", label: "Pay Stub", description: "Recent pay stub (last 60 days)" },
  { value: "tax_return", label: "Tax Return", description: "Most recent year's return" },
  { value: "bank_statement", label: "Bank Statement", description: "Last 3 months" },
  { value: "id_document", label: "Government ID", description: "Driver's license or passport" },
  { value: "other", label: "Other", description: "Any other supporting document" },
];

function DropZone({
  onFileSelected,
  file,
}: {
  onFileSelected: (f: File) => void;
  file: File | null;
}) {
  const [isDragging, setIsDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      const dropped = e.dataTransfer.files[0];
      if (dropped) onFileSelected(dropped);
    },
    [onFileSelected]
  );

  return (
    <div
      onDragEnter={() => setIsDragging(true)}
      onDragLeave={() => setIsDragging(false)}
      onDragOver={(e) => e.preventDefault()}
      onDrop={handleDrop}
      onClick={() => inputRef.current?.click()}
      className={cn(
        "border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors",
        isDragging ? "border-primary bg-primary/5" : "border-muted-foreground/25 hover:border-primary/50 hover:bg-accent/50"
      )}
    >
      <input
        ref={inputRef}
        type="file"
        className="hidden"
        accept=".pdf,.jpg,.jpeg,.png,.webp"
        onChange={(e) => e.target.files?.[0] && onFileSelected(e.target.files[0])}
      />
      {file ? (
        <div className="flex items-center justify-center gap-3">
          <FileText className="w-8 h-8 text-primary" />
          <div className="text-left">
            <p className="font-medium text-sm">{file.name}</p>
            <p className="text-xs text-muted-foreground">{formatFileSize(file.size)}</p>
          </div>
        </div>
      ) : (
        <>
          <Upload className="w-10 h-10 text-muted-foreground/50 mx-auto mb-3" />
          <p className="font-medium text-sm">Drop your document here</p>
          <p className="text-xs text-muted-foreground mt-1">or click to browse • PDF, JPEG, PNG, WebP up to 10MB</p>
        </>
      )}
    </div>
  );
}

function ProgressBar({ progress }: { progress: number }) {
  return (
    <div className="w-full bg-muted rounded-full h-2 overflow-hidden">
      <div
        className="h-full bg-primary rounded-full transition-all duration-500"
        style={{ width: `${progress}%` }}
      />
    </div>
  );
}

function ExtractionPreview({
  fields,
  confidence,
  discrepancies,
}: {
  fields: Record<string, unknown> | null;
  confidence: number | null;
  discrepancies: Array<Record<string, unknown>> | null;
}) {
  if (!fields) return null;

  const entries = Object.entries(fields).filter(([, v]) => v !== null);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h4 className="text-sm font-semibold flex items-center gap-2">
          <Eye className="w-4 h-4" />
          Extracted Fields
        </h4>
        {confidence !== null && (
          <span
            className={cn(
              "text-xs px-2 py-0.5 rounded-full font-medium",
              confidence >= 0.8
                ? "bg-green-100 text-green-700"
                : confidence >= 0.5
                ? "bg-yellow-100 text-yellow-700"
                : "bg-red-100 text-red-700"
            )}
          >
            {Math.round(confidence * 100)}% confidence
          </span>
        )}
      </div>

      <div className="grid grid-cols-2 gap-2">
        {entries.map(([key, value]) => (
          <div key={key} className="bg-muted/50 rounded-lg p-2">
            <p className="text-xs text-muted-foreground capitalize">{key.replace(/_/g, " ")}</p>
            <p className="text-sm font-medium truncate">
              {typeof value === "number"
                ? value.toLocaleString("en-US", { style: value > 1000 ? "currency" : "decimal", currency: "USD" })
                : String(value)}
            </p>
          </div>
        ))}
      </div>

      {discrepancies && discrepancies.length > 0 && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3">
          <p className="text-xs font-semibold text-yellow-800 mb-2 flex items-center gap-1">
            <AlertCircle className="w-3 h-3" /> Discrepancies Detected
          </p>
          {discrepancies.map((d, i) => (
            <p key={i} className="text-xs text-yellow-700">
              <span className="font-medium capitalize">{String(d.field).replace(/_/g, " ")}</span>:{" "}
              stated {String(d.stated_value)}, extracted {String(d.extracted_value)}
            </p>
          ))}
        </div>
      )}
    </div>
  );
}

export function DocumentUpload({ applicationId }: { applicationId: string }) {
  const {
    file,
    documentType,
    isUploading,
    progress,
    result,
    error,
    setFile,
    setDocumentType,
    upload,
    reset,
  } = useDocumentUpload(applicationId);

  return (
    <div className="max-w-2xl mx-auto p-6 space-y-6">
      <div>
        <h2 className="text-xl font-bold">Upload Documents</h2>
        <p className="text-sm text-muted-foreground mt-1">
          Our AI will automatically extract and verify information from your documents.
        </p>
      </div>

      {/* Document type selector */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-sm">Document Type</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            {DOCUMENT_TYPES.map((dt) => (
              <button
                key={dt.value}
                onClick={() => setDocumentType(dt.value)}
                className={cn(
                  "p-2 rounded-lg border text-left transition-colors text-sm",
                  documentType === dt.value
                    ? "border-primary bg-primary/10"
                    : "border-input hover:bg-accent"
                )}
              >
                <p className="font-medium">{dt.label}</p>
                <p className="text-xs text-muted-foreground">{dt.description}</p>
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Drop zone */}
      <DropZone onFileSelected={setFile} file={file} />

      {file && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-muted-foreground">
            {file.name} • {formatFileSize(file.size)}
          </p>
          <button onClick={reset} className="text-muted-foreground hover:text-foreground">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Upload button */}
      {file && !result && (
        <Button
          className="w-full"
          onClick={upload}
          isLoading={isUploading && progress < 60}
          disabled={isUploading}
        >
          <Upload className="w-4 h-4 mr-2" />
          Upload & Extract
        </Button>
      )}

      {/* Progress */}
      {isUploading && (
        <div className="space-y-2">
          <ProgressBar progress={progress} />
          <p className="text-xs text-center text-muted-foreground">
            {progress < 30
              ? "Uploading…"
              : progress < 60
              ? "Processing…"
              : progress < 100
              ? "Extracting fields with AI…"
              : "Complete!"}
          </p>
        </div>
      )}

      {/* Results */}
      {result && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-sm flex items-center gap-2">
              {result.status === "extracted" ? (
                <CheckCircle className="w-4 h-4 text-green-500" />
              ) : result.status === "processing" ? (
                <Loader className="w-4 h-4 animate-spin text-primary" />
              ) : (
                <AlertCircle className="w-4 h-4 text-red-500" />
              )}
              {result.status === "extracted"
                ? "Extraction Complete"
                : result.status === "processing"
                ? "Processing…"
                : "Extraction Failed"}
            </CardTitle>
            <CardDescription>Document ID: {result.id.slice(0, 8)}…</CardDescription>
          </CardHeader>
          <CardContent>
            {result.status === "extracted" ? (
              <ExtractionPreview
                fields={result.extracted_fields}
                confidence={result.confidence_score}
                discrepancies={result.discrepancies}
              />
            ) : result.status === "processing" ? (
              <p className="text-sm text-muted-foreground">
                AI is extracting data from your document. This may take a moment.
              </p>
            ) : (
              <p className="text-sm text-red-600">
                Extraction failed. Please try re-uploading or use a clearer image.
              </p>
            )}
          </CardContent>
        </Card>
      )}

      {error && (
        <div className="flex gap-2 p-3 rounded-lg bg-red-50 border border-red-200 text-red-800 text-sm">
          <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
          {error}
        </div>
      )}
    </div>
  );
}
