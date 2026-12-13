import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FilePlus2 } from "lucide-react";
import { getProgress } from "../api/client";
import DocumentCard from "../components/DocumentCard";
import { ProgressBadge, formatScore } from "../components/ProgressBits";
import { EmptyState, ErrorBanner, Loader } from "../components/ui";
import { isInProgress, useDocuments } from "../hooks/useDocuments";
import { useLanguage } from "../i18n/LanguageContext";
import type { ProgressOut } from "../types/api";

const addLinkClass =
  "inline-flex items-center justify-center gap-2 rounded-lg bg-saffron px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-saffron-dark";

interface DocumentProgress {
  documentId: string;
  progress: ProgressOut;
}

export default function DashboardPage() {
  const { t, lang } = useLanguage();
  const { documents, loading, error, refresh, remove, reprocess } = useDocuments();
  const [progressList, setProgressList] = useState<DocumentProgress[]>([]);

  const readyCount = documents.filter((doc) => doc.status === "ready").length;
  const processingCount = documents.filter(isInProgress).length;
  const readyKey = documents
    .filter((doc) => doc.status === "ready")
    .map((doc) => doc.id)
    .join(",");

  useEffect(() => {
    const ids = readyKey ? readyKey.split(",") : [];
    if (ids.length === 0) {
      setProgressList([]);
      return;
    }
    let cancelled = false;
    Promise.allSettled(ids.map((id) => getProgress(id).then((progress) => ({ documentId: id, progress })))).then(
      (results) => {
        if (cancelled) return;
        setProgressList(results.flatMap((result) => (result.status === "fulfilled" ? [result.value] : [])));
      },
    );
    return () => {
      cancelled = true;
    };
  }, [readyKey]);

  const titleOf = (id: string) => documents.find((doc) => doc.id === id)?.title ?? "";

  const weakItems = progressList
    .flatMap(({ documentId, progress }) =>
      progress.topics.filter((topic) => topic.status === "weak").map((topic) => ({ documentId, topic })),
    )
    .sort((a, b) => (a.topic.weighted_score ?? 0) - (b.topic.weighted_score ?? 0))
    .slice(0, 5);

  const recentItems = progressList
    .flatMap(({ documentId, progress }) => progress.recent_attempts.map((attempt) => ({ documentId, attempt })))
    .sort((a, b) => b.attempt.created_at.localeCompare(a.attempt.created_at))
    .slice(0, 5);

  const stats = [
    { label: t("dashboard.statTotal"), value: documents.length },
    { label: t("dashboard.statReady"), value: readyCount },
    { label: t("dashboard.statProcessing"), value: processingCount },
  ];

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 sm:text-3xl">{t("dashboard.title")}</h1>
          <p className="mt-1 text-muted">{t("dashboard.subtitle")}</p>
        </div>
        <Link to="/upload" className={addLinkClass}>
          <FilePlus2 size={18} aria-hidden="true" />
          {t("dashboard.add")}
        </Link>
      </div>

      {loading && <Loader />}
      {error && <ErrorBanner message={error} onRetry={() => void refresh()} />}

      {!loading && !error && (
        <>
          <div className="grid grid-cols-3 gap-3">
            {stats.map(({ label, value }) => (
              <div key={label} className="rounded-lg bg-surface p-4">
                <p className="text-2xl font-bold text-navy-900">{value}</p>
                <p className="text-sm text-muted">{label}</p>
              </div>
            ))}
          </div>

          {documents.length > 0 && (
            <div className="grid gap-6 lg:grid-cols-2">
              <section className="space-y-2">
                <h2 className="text-lg font-semibold text-navy-900">{t("dashboard.needsPractice")}</h2>
                {weakItems.length === 0 ? (
                  <p className="rounded-lg bg-surface p-4 text-sm text-muted">{t("dashboard.needsPracticeEmpty")}</p>
                ) : (
                  <ul className="divide-y divide-navy-900/10 rounded-lg border border-navy-900/10 bg-white/60">
                    {weakItems.map(({ documentId, topic }) => (
                      <li key={`${documentId}-${topic.topic_id}`} className="flex flex-wrap items-center justify-between gap-2 p-3">
                        <div className="min-w-0">
                          <p className="truncate font-semibold text-navy-900">{topic.topic_name}</p>
                          <p className="truncate text-xs text-muted">{titleOf(documentId)}</p>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-bold text-navy-900">{formatScore(topic.weighted_score)}</span>
                          <ProgressBadge status={topic.status} />
                          <Link
                            to={`/documents/${documentId}/practice/${topic.topic_id}`}
                            className="rounded-md bg-saffron px-3 py-1 text-xs font-semibold text-white hover:bg-saffron-dark"
                          >
                            {t("progress.practice")}
                          </Link>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              <section className="space-y-2">
                <h2 className="text-lg font-semibold text-navy-900">{t("dashboard.recent")}</h2>
                {recentItems.length === 0 ? (
                  <p className="rounded-lg bg-surface p-4 text-sm text-muted">{t("dashboard.recentEmpty")}</p>
                ) : (
                  <ul className="divide-y divide-navy-900/10 rounded-lg border border-navy-900/10 bg-white/60">
                    {recentItems.map(({ documentId, attempt }) => (
                      <li key={attempt.attempt_id} className="flex flex-wrap items-center justify-between gap-2 p-3">
                        <div className="min-w-0">
                          <p className="truncate text-sm font-semibold text-navy-900">{attempt.question_text}</p>
                          <p className="truncate text-xs text-muted">
                            {titleOf(documentId)} ·{" "}
                            {new Date(attempt.created_at).toLocaleDateString(lang === "hi" ? "hi-IN" : "en-IN", {
                              day: "numeric",
                              month: "short",
                            })}
                          </p>
                        </div>
                        <span className="text-sm font-bold text-navy-900">
                          {attempt.score !== null ? `${attempt.score}/100` : t("progress.ungraded")}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </div>
          )}

          <section>
            <h2 className="mb-3 text-lg font-semibold text-navy-900">{t("dashboard.listTitle")}</h2>
            {documents.length === 0 ? (
              <EmptyState
                title={t("dashboard.emptyTitle")}
                text={t("dashboard.emptyText")}
                action={
                  <Link to="/upload" className={addLinkClass}>
                    {t("dashboard.add")}
                  </Link>
                }
              />
            ) : (
              <div className="space-y-3">
                {documents.map((doc) => (
                  <DocumentCard key={doc.id} doc={doc} onDelete={remove} onReprocess={reprocess} />
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}