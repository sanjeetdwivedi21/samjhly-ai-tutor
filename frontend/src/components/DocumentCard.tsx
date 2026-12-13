import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, FileText, Globe, NotebookPen, RotateCw, Trash2, type LucideIcon } from "lucide-react";
import { getErrorMessage } from "../api/client";
import { isInProgress } from "../hooks/useDocuments";
import { useLanguage, type TranslationKey } from "../i18n/LanguageContext";
import type { DocumentOut, FileType } from "../types/api";
import { Button, StatusBadge } from "./ui";

const typeIcon: Record<FileType, LucideIcon> = { pdf: FileText, text: NotebookPen, url: Globe };

const typeLabelKey = {
  pdf: "doc.type.pdf",
  text: "doc.type.text",
  url: "doc.type.url",
} as const satisfies Record<FileType, TranslationKey>;

interface DocumentCardProps {
  doc: DocumentOut;
  onDelete: (id: string) => Promise<void>;
  onReprocess: (id: string) => Promise<void>;
}

export default function DocumentCard({ doc, onDelete, onReprocess }: DocumentCardProps) {
  const { lang, t } = useLanguage();
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const Icon = typeIcon[doc.file_type];
  const date = new Date(doc.created_at).toLocaleDateString(lang === "hi" ? "hi-IN" : "en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });

  const meta = [
    t(typeLabelKey[doc.file_type]),
    doc.page_count != null ? `${doc.page_count} ${t("common.pages")}` : null,
    doc.chunk_count > 0 ? `${doc.chunk_count} ${t("common.sections")}` : null,
    date,
  ].filter(Boolean);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setActionError(null);
    try {
      await action();
    } catch (error) {
      setActionError(getErrorMessage(error));
      setConfirming(false);
    } finally {
      setBusy(false);
    }
  }

  return (
    <article className="rounded-lg border border-navy-900/10 bg-white/60 p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-3">
          <Icon size={22} className="mt-0.5 shrink-0 text-saffron-dark" aria-hidden="true" />
          <div className="min-w-0">
            <h3 className="truncate font-semibold text-navy-900">{doc.title}</h3>
            <p className="mt-0.5 text-sm text-muted">{meta.join(" · ")}</p>
          </div>
        </div>
        <StatusBadge status={doc.status} />
      </div>

      {isInProgress(doc) && <p className="mt-3 text-sm text-muted">{t("doc.processingHint")}</p>}
      {doc.status === "failed" && doc.error_message && (
        <p className="mt-3 text-sm text-red-800">{doc.error_message}</p>
      )}
      {actionError && (
        <p role="alert" className="mt-3 text-sm text-red-800">
          {actionError}
        </p>
      )}

      <div className="mt-4 flex flex-wrap items-center gap-2">
        {doc.status === "ready" && (
          <Link
            to={`/documents/${doc.id}`}
            className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-ivory transition hover:bg-navy-700"
          >
            {t("doc.study")}
            <ArrowRight size={16} aria-hidden="true" />
          </Link>
        )}

        {doc.status === "failed" && (
          <Button variant="secondary" loading={busy} onClick={() => run(() => onReprocess(doc.id))}>
            <RotateCw size={16} aria-hidden="true" />
            {t("doc.retryProcessing")}
          </Button>
        )}

        {confirming ? (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm text-navy-900">{t("doc.deleteConfirm")}</span>
            <Button variant="danger" loading={busy} onClick={() => run(() => onDelete(doc.id))}>
              {t("doc.deleteYes")}
            </Button>
            <Button variant="ghost" disabled={busy} onClick={() => setConfirming(false)}>
              {t("common.cancel")}
            </Button>
          </div>
        ) : (
          <Button variant="ghost" disabled={busy} onClick={() => setConfirming(true)}>
            <Trash2 size={16} aria-hidden="true" />
            {t("common.delete")}
          </Button>
        )}
      </div>
    </article>
  );
}