import { Link } from "react-router-dom";
import { FilePlus2 } from "lucide-react";
import DocumentCard from "../components/DocumentCard";
import { EmptyState, ErrorBanner, Loader } from "../components/ui";
import { isInProgress, useDocuments } from "../hooks/useDocuments";
import { useLanguage } from "../i18n/LanguageContext";

const addLinkClass =
  "inline-flex items-center justify-center gap-2 rounded-lg bg-saffron px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-saffron-dark";

export default function DashboardPage() {
  const { t } = useLanguage();
  const { documents, loading, error, refresh, remove, reprocess } = useDocuments();

  const readyCount = documents.filter((doc) => doc.status === "ready").length;
  const processingCount = documents.filter(isInProgress).length;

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