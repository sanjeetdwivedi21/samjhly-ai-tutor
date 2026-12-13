import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getErrorMessage, getProgress } from "../api/client";
import { ProgressBadge, ScoreHistory, TrendLabel, formatScore } from "../components/ProgressBits";
import { EmptyState, ErrorBanner, Loader } from "../components/ui";
import { useLanguage } from "../i18n/LanguageContext";
import type { ProgressOut, TopicProgressOut } from "../types/api";

function byWeighted(a: TopicProgressOut, b: TopicProgressOut): number {
  return (a.weighted_score ?? 0) - (b.weighted_score ?? 0);
}

function TopicCard({ topic, documentId }: { topic: TopicProgressOut; documentId: string }) {
  const { t } = useLanguage();
  return (
    <article className="space-y-3 rounded-lg border border-navy-900/10 bg-white/60 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold text-navy-900">{topic.topic_name}</h3>
        <div className="flex items-center gap-2">
          <TrendLabel trend={topic.trend} />
          <ProgressBadge status={topic.status} />
        </div>
      </div>

      <dl className="grid grid-cols-2 gap-2 text-center sm:grid-cols-4">
        {[
          { label: t("progress.weighted"), value: formatScore(topic.weighted_score) },
          { label: t("progress.latest"), value: formatScore(topic.recent_score) },
          { label: t("progress.best"), value: formatScore(topic.best_score) },
          { label: t("progress.attemptsWord"), value: String(topic.attempts) },
        ].map((item) => (
          <div key={item.label} className="rounded-lg bg-surface p-2">
            <dd className="text-lg font-bold text-navy-900">{item.value}</dd>
            <dt className="text-xs text-muted">{item.label}</dt>
          </div>
        ))}
      </dl>

      <ScoreHistory scores={topic.score_history} />

      {topic.gaps.length > 0 && (
        <div>
          <p className="mb-1 text-sm font-semibold text-navy-900">{t("progress.gaps")}</p>
          <ul className="space-y-1 text-sm">
            {topic.gaps.map((gap, index) => (
              <li key={index} className="text-navy-900">
                <span className={gap.kind === "misconception" ? "font-semibold text-red-800" : "font-semibold text-amber-800"}>
                  {gap.kind === "misconception" ? t("gap.misconception") : t("gap.missing")}:
                </span>{" "}
                {gap.text}
                {gap.correction && <span className="text-navy-700"> → {gap.correction}</span>}
                {gap.page_number != null && (
                  <span className="text-muted">
                    {" "}
                    ({t("cite.page")} {gap.page_number})
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}

      <p className="text-sm text-muted">{topic.suggested_action}</p>

      <Link
        to={`/documents/${documentId}/practice/${topic.topic_id}`}
        className="inline-flex items-center rounded-lg bg-saffron px-4 py-2 text-sm font-semibold text-white transition hover:bg-saffron-dark"
      >
        {t("progress.practice")}
      </Link>
    </article>
  );
}

function TopicGroup({ title, topics, documentId, hint }: { title: string; topics: TopicProgressOut[]; documentId: string; hint?: string }) {
  if (topics.length === 0) return null;
  return (
    <section className="space-y-3">
      <h2 className="text-lg font-semibold text-navy-900">{title}</h2>
      {hint && <p className="text-sm text-muted">{hint}</p>}
      <div className="space-y-3">
        {topics.map((topic) => (
          <TopicCard key={topic.topic_id} topic={topic} documentId={documentId} />
        ))}
      </div>
    </section>
  );
}

export default function ProgressPage() {
  const { t, lang } = useLanguage();
  const { documentId } = useParams();
  const [data, setData] = useState<ProgressOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (id: string) => {
    setError(null);
    try {
      setData(await getProgress(id));
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, []);

  useEffect(() => {
    if (documentId) void load(documentId);
  }, [documentId, load]);

  if (!documentId) return null;
  if (error) return <ErrorBanner message={error} onRetry={() => void load(documentId)} />;
  if (!data) return <Loader />;

  const { overall, topics, recent_attempts: recent } = data;
  const weak = topics.filter((topic) => topic.status === "weak").sort(byWeighted);
  const provisional = topics.filter((topic) => topic.status === "provisional");
  const developing = topics.filter((topic) => topic.status === "developing").sort(byWeighted);
  const strong = topics.filter((topic) => topic.status === "strong");
  const hasData = overall.attempts > 0 || overall.unscored_attempts > 0;

  const tiles = [
    { label: t("progress.attempts"), value: String(overall.attempts) },
    { label: t("progress.avg"), value: overall.average_score !== null ? `${formatScore(overall.average_score)}/100` : "–" },
    { label: t("progress.topicsStarted"), value: `${overall.topics_started}/${overall.topics_total}` },
    { label: t("progress.unscored"), value: String(overall.unscored_attempts) },
  ];

  return (
    <div className="space-y-8">
      <div className="space-y-2">
        <Link to={`/documents/${documentId}`} className="text-sm text-muted hover:text-navy-900">
          ← {t("progress.backToDoc")}
        </Link>
        <h1 className="text-2xl font-bold text-navy-900 sm:text-3xl">{t("progress.title")}</h1>
      </div>

      {!hasData ? (
        <EmptyState title={t("progress.noAttempts")} />
      ) : (
        <>
          <section className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {tiles.map((tile) => (
              <div key={tile.label} className="rounded-lg bg-surface p-4">
                <p className="text-2xl font-bold text-navy-900">{tile.value}</p>
                <p className="text-sm text-muted">{tile.label}</p>
              </div>
            ))}
          </section>

          {weak.length === 0 ? (
            <p className="rounded-lg bg-surface p-4 text-sm text-muted">{t("progress.noWeak")}</p>
          ) : (
            <TopicGroup title={t("progress.weak")} topics={weak} documentId={documentId} />
          )}
          <TopicGroup
            title={t("progress.provisional")}
            topics={provisional}
            documentId={documentId}
            hint={t("progress.provisionalHint")}
          />
          <TopicGroup title={t("progress.developing")} topics={developing} documentId={documentId} />
          <TopicGroup title={t("progress.strong")} topics={strong} documentId={documentId} />

          {recent.length > 0 && (
            <section className="space-y-2">
              <h2 className="text-lg font-semibold text-navy-900">{t("progress.recent")}</h2>
              <ul className="divide-y divide-navy-900/10 rounded-lg border border-navy-900/10 bg-white/60">
                {recent.map((attempt) => (
                  <li key={attempt.attempt_id} className="flex flex-wrap items-center justify-between gap-2 p-3">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold text-navy-900">{attempt.question_text}</p>
                      <p className="text-xs text-muted">
                        {attempt.topic_name ? `${attempt.topic_name} · ` : ""}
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
            </section>
          )}
        </>
      )}
    </div>
  );
}