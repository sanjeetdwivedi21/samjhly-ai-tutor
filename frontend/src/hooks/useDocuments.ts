import { useCallback, useEffect, useState } from "react";
import { deleteDocument, getDocument, getErrorMessage, listDocuments, reprocessDocument } from "../api/client";
import type { DocumentOut } from "../types/api";

const LIST_POLL_MS = 3000;
const SINGLE_POLL_MS = 2000;

export function isInProgress(doc: DocumentOut): boolean {
  return doc.status === "uploading" || doc.status === "processing";
}

/** All documents of this session. Refreshes itself while any document is still being processed. */
export function useDocuments() {
  const [documents, setDocuments] = useState<DocumentOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      setDocuments(await listDocuments());
      setError(null);
    } catch (err) {
      if (!silent) setError(getErrorMessage(err));
    } finally {
      if (!silent) setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const hasInProgress = documents.some(isInProgress);
  useEffect(() => {
    if (!hasInProgress) return;
    const timer = setInterval(() => void refresh(true), LIST_POLL_MS);
    return () => clearInterval(timer);
  }, [hasInProgress, refresh]);

  const remove = useCallback(async (id: string) => {
    await deleteDocument(id);
    setDocuments((previous) => previous.filter((doc) => doc.id !== id));
  }, []);

  const reprocess = useCallback(async (id: string) => {
    const updated = await reprocessDocument(id);
    setDocuments((previous) => previous.map((doc) => (doc.id === id ? updated : doc)));
  }, []);

  return { documents, loading, error, refresh, remove, reprocess };
}

/** One document that is polled every 2 seconds while it is uploading or processing. */
export function usePolledDocument(initial: DocumentOut | null) {
  const [current, setCurrent] = useState<DocumentOut | null>(initial);
  const id = current?.id;
  const active = current ? isInProgress(current) : false;

  useEffect(() => {
    if (!id || !active) return;
    const timer = setInterval(() => {
      getDocument(id)
        .then(setCurrent)
        .catch(() => {
          // a failed poll is ignored; the next tick tries again
        });
    }, SINGLE_POLL_MS);
    return () => clearInterval(timer);
  }, [id, active]);

  return [current, setCurrent] as const;
}