"use client";

import Link from "next/link";
import { useRef, useState, type DragEvent } from "react";

import { ProcessingStatus } from "@/components/candidates/processing-status";
import { useDocumentStatus } from "@/hooks/use-document-status";
import { errorMessage } from "@/lib/api-client";
import { MAX_UPLOAD_MB } from "@/lib/constants";
import { cn } from "@/lib/utils";
import { uploadResume } from "@/services/candidates";
import type { DocumentUploadResponse } from "@/services/types";

type Item = {
  key: string;
  name: string;
  state: "uploading" | "accepted" | "rejected";
  error?: string;
  result?: DocumentUploadResponse;
};

/** Quick checks in the browser for fast feedback. The server re-checks everything. */
function clientCheck(file: File): string | null {
  if (!file.name.toLowerCase().endsWith(".pdf")) return "Only PDF files are accepted.";
  if (file.size === 0) return "The file is empty.";
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) return `Maximum size is ${MAX_UPLOAD_MB} MB.`;
  return null;
}

export function UploadDropzone({ jobId, onUploaded }: { jobId?: string; onUploaded?: () => void }) {
  const [items, setItems] = useState<Item[]>([]);
  const [dragging, setDragging] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  const update = (key: string, patch: Partial<Item>) =>
    setItems((prev) => prev.map((it) => (it.key === key ? { ...it, ...patch } : it)));

  async function handleFiles(files: FileList | null) {
    if (!files) return;
    // One at a time: matches the backend's beta processing model and keeps errors clear.
    for (const file of Array.from(files)) {
      const key = `${file.name}-${file.size}-${crypto.randomUUID()}`;
      const problem = clientCheck(file);
      setItems((prev) => [{ key, name: file.name, state: problem ? "rejected" : "uploading", error: problem ?? undefined }, ...prev]);
      if (problem) continue;
      try {
        const result = await uploadResume(file, jobId);
        update(key, { state: "accepted", result });
        onUploaded?.();
      } catch (e) {
        update(key, { state: "rejected", error: errorMessage(e) });
      }
    }
  }

  function onDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    void handleFiles(e.dataTransfer.files);
  }

  return (
    <div className="flex flex-col gap-4">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={cn(
          "flex flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed px-6 py-12 text-center transition-colors",
          dragging ? "border-primary bg-primary/5" : "border-border",
        )}
      >
        <p className="font-medium">Drag resumes here</p>
        <p className="text-sm text-muted-foreground">PDF only, up to {MAX_UPLOAD_MB} MB each. Text-based PDFs (not scans).</p>
        <button
          type="button"
          onClick={() => input.current?.click()}
          className="mt-2 rounded-lg border px-3 py-1.5 text-sm hover:bg-muted"
        >
          Choose files
        </button>
        <input
          ref={input}
          type="file"
          accept="application/pdf,.pdf"
          multiple
          className="sr-only"
          aria-label="Choose resume PDFs"
          onChange={(e) => {
            void handleFiles(e.target.files);
            e.target.value = "";
          }}
        />
      </div>

      {items.length > 0 && (
        <ul className="divide-y rounded-lg border" aria-live="polite">
          {items.map((item) => (
            <UploadRow key={item.key} item={item} />
          ))}
        </ul>
      )}
    </div>
  );
}

function UploadRow({ item }: { item: Item }) {
  const status = useDocumentStatus(item.result?.document_id ?? null);
  return (
    <li className="flex items-center justify-between gap-4 px-4 py-3 text-sm">
      <div className="min-w-0">
        <p className="truncate font-medium">{item.name}</p>
        {item.result?.duplicate && (
          <p className="text-xs text-muted-foreground">Already uploaded before. Reused the existing file.</p>
        )}
        {item.result && (
          <Link href={`/candidates/${item.result.candidate_id}`} className="text-xs underline-offset-4 hover:underline">
            View candidate
          </Link>
        )}
      </div>
      {item.state === "uploading" && <span className="text-xs text-muted-foreground">Uploading…</span>}
      {item.state === "rejected" && <span className="max-w-64 text-right text-xs text-destructive">{item.error}</span>}
      {item.state === "accepted" && status.data && (
        <ProcessingStatus status={status.data.status} errorCode={status.data.error_code} />
      )}
    </li>
  );
}
