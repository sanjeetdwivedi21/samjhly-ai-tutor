import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getErrorMessage, getProgress, practiceWeakTopic } from "../api/client";
import { ProgressBadge, TrendLabel, formatScore } from "../components/ProgressBits";
import QuestionSession from "../components/QuestionSession";
import { Button, ErrorBanner, Loader } from "../components/ui";
import { useLanguage, type TranslationKey } from "../i18n/LanguageContext";
import type { Difficulty, PracticeOut, TopicProgressOut } from "../types/api";

const difficultyKey = {
  easy: "difficulty.easy",
  medium: "difficulty.medium",
  hard: "difficulty.hard",
} as const satisfies Record<Difficulty, TranslationKey>;

function Snapshot({ label, topic }: { label: string; topic: TopicProgressOut }) {
  const { t } = useLanguage();
  return (
    <div className="flex-1 rounded-lg bg-ivory p-4">
      <p className="text-xs font-semibold uppercase tracking-wide text-muted">{label}</p>
      <p className="mt-1 text-3xl font-bold text-navy-900">{formatScore(topic.weighted_score)}</p>
      <p className="text-xs text-muted">
        {t("progress.weighted")} · {topic.attempts} {t("progress.attemptsWord")}
      </p>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <ProgressBadge status={topic.status} />
        <TrendLabel trend={topic.trend} />
      </div>
    </div>
  );
}

export default function PracticePage() {
  const { t, lang } = useLanguage();
  const { documentId, topicId } = useParams();

  const [current, setCurrent] = useState<TopicProgressOut | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [missing, setMissing] = useState(false);

  const [count, setCount] = useState(3);
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState<string | null>(null);
  const [practice, setPractice] = useState<PracticeOut | null>(null);
  const [after, setAfter] = useState<TopicProgressOut | null>(null);
  const [sessionKey, setSessionKey] = useState(0);

  const fetchTopic = useCallback(async (): Promise<TopicProgressOut | null> => {
    if (!documentId || !topicId) return null;
    const data = await getProgress(documentId);
    return data.topics.find((item) => item.topic_id === topicId) ?? null;
  }, [documentId, topicId]);

  useEffect(() => {
    fetchTopic()
      .then((found) => (found ? setCurrent(found) : setMissing(true)))
      .catch((err: unknown) => setLoadError(getErrorMessage(err)));
  }, [fetchTopic]);

  async function handleStart() {
    if (!documentId || !topicId) return;
    setStarting(true);
    setStartError(null);
    try {
      const result = await practiceWeakTopic({ document_id: documentId, topic_id: topicId, count, language: lang });
      if (result.questions.length === 0) {
        setStartError(t("study.noQuestions"));
        return;
      }
      setPractice(result);
      setAfter(null);
      setSessionKey((value) => value + 1);
    } catch (err) {
      setStartError(getErrorMessage(err));
    } finally {
      setStarting(false);
    }
  }

  function handleFinished() {
    fetchTopic()
      .then((found) => {
        if (found) setAfter(found);
      })
      .catch(() => {
        // the session summary is still shown; only the before/after panel is skipped
      });
  }

  function handleReset() {
    if (after) setCurrent(after);
    setPractice(null);
    setAfter(null);
  }

  if (!documentId || !topicId) return null;
  if (loadError) return <ErrorBanner message={loadError} />;
  if (missing) return <ErrorBanner message={t("practice.topicMissing")} />;
  if (!current) return <Loader />;

  const focusGaps = current.gaps.slice(0, 3);

  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <Link to={`/documents/${documentId}/progress`} className="text-sm text-muted hover:text-navy-900">
          ← {t("progress.title")}
        </Link>
        <p className="text-sm font-semibold text-saffron-dark">{t("practice.title")}</p>
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-bold text-navy-900 sm:text-3xl">{current.topic_name}</h1>
          <ProgressBadge status={current.status} />
        </div>
      </div>

      {practice ? (
        <>
          <div className="space-y-2 rounded-lg bg-surface/60 p-4 text-sm">
            <p className="text-navy-900">
              <strong>{t("study.difficulty")}:</strong> {t(difficultyKey[practice.difficulty])}
            </p>
            {practice.focus.length > 0 && (
              <div>
                <p className="font-semibold text-navy-900">{t("practice.focus")}</p>
                <ul className="list-disc pl-5 text-navy-900">
                  {practice.focus.map((item, index) => (
                    <li key={index}>{item}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <QuestionSession
            key={sessionKey}
            questions={practice.questions}
            onFinished={handleFinished}
            onReset={handleReset}
          />

          {after && (
            <section className="space-y-3 rounded-lg border border-navy-900/10 bg-surface p-5">
              <h2 className="font-semibold text-navy-900">{t("practice.resultTitle")}</h2>
              <div className="flex flex-col gap-3 sm:flex-row">
                <Snapshot label={t("practice.before")} topic={practice.topic} />
                <Snapshot label={t("practice.after")} topic={after} />
              </div>
              <Link to={`/documents/${documentId}/progress`} className="text-sm font-semibold text-saffron-dark hover:underline">
                {t("practice.toProgress")} →
              </Link>
            </section>
          )}
        </>
      ) : (
        <div className="space-y-5 rounded-lg bg-surface/60 p-5">
          <p className="text-navy-900">{t("practice.intro")}</p>

          <div>
            <p className="mb-1 text-sm font-semibold text-navy-900">{t("practice.focus")}</p>
            {focusGaps.length > 0 ? (
              <ul className="list-disc pl-5 text-sm text-navy-900">
                {focusGaps.map((gap, index) => (
                  <li key={index}>{gap.text}</li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted">{t("practice.noFocus")}</p>
            )}
          </div>

          <div className="flex flex-wrap items-end gap-6">
            <div>
              <label htmlFor="practice-count" className="mb-1 block text-sm font-semibold text-navy-900">
                {t("study.count")}
              </label>
              <select
                id="practice-count"
                value={count}
                onChange={(event) => setCount(Number(event.target.value))}
                className="rounded-md border border-navy-900/20 bg-ivory px-3 py-1.5 text-sm"
              >
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </div>
            <Button variant="accent" loading={starting} onClick={handleStart}>
              {t("practice.start")}
            </Button>
          </div>

          {starting && <p className="text-sm text-muted">{t("practice.starting")}</p>}
          {startError && <ErrorBanner message={startError} />}
        </div>
      )}
    </div>
  );
}