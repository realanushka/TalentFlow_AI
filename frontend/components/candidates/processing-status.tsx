"use client";

import { DOCUMENT_ERROR_MESSAGES, DOCUMENT_STATUS_LABELS } from "@/lib/constants";
import { cn } from "@/lib/utils";
import type { DocumentStatus } from "@/services/types";

const STYLES: Record<DocumentStatus, string> = {
  uploaded: "bg-muted text-muted-foreground",
  processing: "bg-sky-500/15 text-sky-700 dark:text-sky-400",
  parsed: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-400",
  failed: "bg-destructive/10 text-destructive",
};

export function ProcessingStatus({ status, errorCode }: { status: DocumentStatus; errorCode?: string | null }) {
  return (
    <span className="flex flex-col items-end gap-0.5">
      <span className={cn("rounded-full px-2 py-0.5 text-xs font-medium", STYLES[status])}>
        {DOCUMENT_STATUS_LABELS[status]}
      </span>
      {status === "failed" && errorCode && (
        <span className="max-w-64 text-right text-xs text-destructive">
          {DOCUMENT_ERROR_MESSAGES[errorCode] ?? `Processing failed (${errorCode}).`}
        </span>
      )}
    </span>
  );
}
