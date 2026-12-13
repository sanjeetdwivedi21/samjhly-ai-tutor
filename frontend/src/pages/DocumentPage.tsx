import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { generateQuestions, generateTopics, getDocument, getErrorMessage } from "../api/client";
import AskBox from "../components/AskBox";
import QuestionSession from "../components/QuestionSession";
import { Button, EmptyState, ErrorBanner, Loader, StatusBadge } from "../components/ui";
import { usePolledDocument } from "../hooks/useDocuments";
import { useLanguage, type TranslationKey } from "../i18n/LanguageContext";
import type { Difficulty, Language, QuestionOut, TopicOut } from "../types/api";

const difficulties: { value: Difficulty; key: TranslationKey }[] = [
  { value: "easy", key: "difficulty.easy" },
  { value: "medium", key: "difficulty.medium" },
  { value: "hard", key: "difficulty.hard" },
];

interface SegmentedProps<T extends string> {
  label: string;
  value: T;
  options: { value: T; label: string }[];
  onChange: (value: T) => void;
}

function Segmented<T extends string>({ label, value, options, onChange }: SegmentedProps<T>) {
  return (
    <div>
      <p className="mb-1 text-sm font-semibold text-navy-900">{label}</p>
      <div role="group" aria-label={label} className="inline-flex overflow-hidden rounded-md border border-navy-900/20">
        {options.map((option) => (
          <button
            key={option.value}
            type="button"
            aria-pressed={value === option.value}
            onClick={() => onChange(option.value)}
            className={`px-4 py-1.5 text-sm font-semibold transition ${
              value === option.value ? "bg-navy-900 text-ivory" : "bg-ivory text-navy-900 hover:bg-surface"
            }`}
          >
            {option.label}
          </button>
        ))}
      </div>
    </div>
  );
}

export default function DocumentPage() {
  const { t, lang, setLang } = useLanguage();
  const { documentId } = useParams();
  const [doc, setDoc] = usePolledDocument(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [topics, setTopics] = useState<TopicOut[] | null>(null);
  const [topicsError, setTopicsError] = useState<string | null>(null);
  const [topicId, setTopicId] = useState<string | null>(null);

  const [difficulty, setDifficulty] = useState<Difficulty>("medium");
  const [count, setCount] = useState(3);
  const [generating, setGenerating] = useState(false);
  const [generateError, setGenerateError] = useState<string | null>(null);
  const [questions, setQuestions] = useState<QuestionOut[] | null>(null);
  const [sessionKey, setSessionKey] = useState(0);

  useEffect(() => {
    if (!documentId) return;
    getDocument(documentId)
      .then(setDoc)
      .catch((err: unknown) => setLoadError(getErrorMessage(err)));
  }, [documentId, setDoc]);

  const isReady = doc?.status === "ready";

  const loadTopics = useCallback(async (id: string) => {
    setTopics(null);
    setTopicsError(null);
    try {
      setTopics(await generateTopics(id));
    } catch (err) {
      setTopicsError(getErrorMessage(err));
    }
  }, []);

  useEffect(() => {
    if (isReady && documentId) void loadTopics(documentId);
  }, [isReady, documentId, loadTopics]);

  async function handleGenerate() {
    if (!documentId) return;
    setGenerating(true);
    setGenerateError(null);
    try {
      const created = await generateQuestions({
        document_id: documentId,
        topic_id: topicId,
        difficulty,
        count,
        language: lang,
      });
      if (created.length === 0) {
        setGenerateError(t("study.noQuestions"));
        return;
      }
      setQuestions(created);
      setSessionKey((value) => value + 1);
    } catch (err) {
      setGenerateError(getErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  }

  if (loadError) return <ErrorBanner message={loadError} />;
  if (!doc) return <Loader />;

  const languageOptions: { value: Language; label: string }[] = [
    { value: "en", label: "English" },
    { value: "hi", label: "हिन्दी" },
  ];

  return (
    <div className="space-y-8">
      <div className="space-y-2">
        <Link to="/dashboard" className="text-sm text-muted hover:text-navy-900">
          ← {t("nav.dashboard")}
        </Link>
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-bold text-navy-900 sm:text-3xl">{doc.title}</h1>
          <StatusBadge status={doc.status} />
        </div>
        <p className="text-sm text-muted">
          {doc.page_count != null ? `${doc.page_count} ${t("common.pages")} · ` : ""}
          {doc.chunk_count} {t("common.sections")}
        </p>
        {isReady && (
          <Link
            to={`/documents/${doc.id}/progress`}
            className="inline-block text-sm font-semibold text-saffron-dark hover:underline"
          >
            {t("progress.link")} →
          </Link>
        )}
      </div>

      {(doc.status === "processing" || doc.status === "uploading") && (
        <p className="rounded-lg bg-surface p-4 text-sm text-muted">{t("doc.processingHint")}</p>
      )}

      {doc.status === "failed" && (
        <ErrorBanner message={doc.error_message ?? t("study.failed")} />
      )}

      {isReady && (
        <>
          <section className="space-y-3">
            <h2 className="text-lg font-semibold text-navy-900">{t("study.topicsTitle")}</h2>
            {topicsError && <ErrorBanner message={topicsError} onRetry={() => documentId && void loadTopics(documentId)} />}
            {!topicsError && topics === null && <Loader label={t("study.topicsLoading")} />}
            {topics !== null && topics.length === 0 && <EmptyState title={t("study.topicsEmpty")} />}
            {topics !== null && topics.length > 0 && (
              <div className="grid gap-3 sm:grid-cols-2">
                {topics.map((topic) => (
                  <div key={topic.id} className="rounded-lg border border-navy-900/10 bg-white/60 p-3">
                    <h3 className="font-semibold text-navy-900">{topic.name}</h3>
                    {topic.description && <p className="mt-1 text-sm text-muted">{topic.description}</p>}
                    {topic.pages.length > 0 && (
                      <p className="mt-1 text-xs text-muted">
                        {t("cite.page")}: {topic.pages.join(", ")}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="space-y-4">
            <h2 className="text-lg font-semibold text-navy-900">{t("study.practiceTitle")}</h2>

            {questions ? (
              <QuestionSession key={sessionKey} questions={questions} onReset={() => setQuestions(null)} />
            ) : (
              <div className="space-y-5 rounded-lg bg-surface/60 p-5">
                {topics !== null && topics.length > 0 && (
                  <div>
                    <p className="mb-1 text-sm font-semibold text-navy-900">{t("study.topicsTitle")}</p>
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        aria-pressed={topicId === null}
                        onClick={() => setTopicId(null)}
                        className={`rounded-full px-3 py-1 text-sm font-semibold transition ${
                          topicId === null ? "bg-saffron text-white" : "bg-ivory text-navy-900 hover:bg-white"
                        }`}
                      >
                        {t("study.allTopics")}
                      </button>
                      {topics.map((topic) => (
                        <button
                          key={topic.id}
                          type="button"
                          aria-pressed={topicId === topic.id}
                          onClick={() => setTopicId(topic.id)}
                          className={`rounded-full px-3 py-1 text-sm font-semibold transition ${
                            topicId === topic.id ? "bg-saffron text-white" : "bg-ivory text-navy-900 hover:bg-white"
                          }`}
                        >
                          {topic.name}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex flex-wrap gap-x-8 gap-y-4">
                  <Segmented
                    label={t("study.difficulty")}
                    value={difficulty}
                    options={difficulties.map((item) => ({ value: item.value, label: t(item.key) }))}
                    onChange={setDifficulty}
                  />
                  <div>
                    <label htmlFor="question-count" className="mb-1 block text-sm font-semibold text-navy-900">
                      {t("study.count")}
                    </label>
                    <select
                      id="question-count"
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
                  <Segmented
                    label={t("study.language")}
                    value={lang}
                    options={languageOptions}
                    onChange={setLang}
                  />
                </div>

                {generateError && <ErrorBanner message={generateError} />}
                {generating && <p className="text-sm text-muted">{t("study.generating")}</p>}

                <Button variant="accent" loading={generating} onClick={handleGenerate}>
                  {t("study.generate")}
                </Button>
              </div>
            )}
          </section>

          {documentId && <AskBox documentId={documentId} />}
        </>
      )}
    </div>
  );
}
