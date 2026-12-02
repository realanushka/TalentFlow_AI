"use client";

import { useQuery } from "@tanstack/react-query";

import { getDocumentStatus } from "@/services/candidates";

/** Polls every 2s while a document is queued/processing; stops once parsed or failed. */
export function useDocumentStatus(documentId: string | null) {
  return useQuery({
    queryKey: ["document-status", documentId],
    queryFn: () => getDocumentStatus(documentId as string),
    enabled: !!documentId,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "parsed" || status === "failed" ? false : 2000;
    },
  });
}
