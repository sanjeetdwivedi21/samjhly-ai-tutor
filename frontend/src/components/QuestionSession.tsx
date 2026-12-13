import { useState } from "react";
import { evaluateAnswer, getErrorMessage } from "../api/client";
import { useLanguage, type TranslationKey } from "../i18n/LanguageContext";
import type { Difficulty, EvaluationOut, QuestionOut, QuestionType } from "../types/api";
import EvaluationResult from "./EvaluationResult";
import { Button, ErrorBanner } from "./ui";

const difficultyKey = {
  easy: "difficulty.easy",
  medium: "difficulty.medium",
  hard: "difficulty.hard",
} as const satisfies Record<Difficulty, TranslationKey>;

const typeKey = {
  conceptual: "qtype.conceptual",
  explain: "qtype.explain",
  application: "qtype.application",
  compare: "qtype.compare",
  cause_effect: "qtype.cause_effect",
  scenario: "qtype.scenario",
  reasoning: "qtype.reasoning",
} as const satisfies Record<QuestionType, TranslationKey>;

interface QuestionSessionProps {
  questions: QuestionOut[];
  onReset: () => void;
  onFinished?: () => void;
}

export default function QuestionSession({ questions, onReset }: QuestionSessionProps) {
  const { lang, t } = useLanguage();
  const [index, setIndex] = useState(0);
  const [answer, setAnswer] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [evaluation, setEvaluation] = useState<EvaluationOut | null>(null);
  const [scores, setScores] = useState<(number | null)[]>([]);
  const [finished, setFinished] = useState(false);

  const question = questions[index];
  const isLast = index === questions.length - 1;

  async function handleSubmit() {
    setSubmitting(true);
    setError(null);
    try {
      const result = await evaluateAnswer({ question_id: question.id, answer: answer.trim(), language: lang });
      setEvaluation(result);
      setScores((previous) => [...previous, result.score]);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  function handleNext() {
    if (isLast) {
      setFinished(true);
      return;
    }
    setIndex((value) => value + 1);
    setAnswer("");
    setEvaluation(null);
    setError(null);
  }

  if (finished) {
    const graded = scores.filter((value): value is number => value !== null);
    const average = graded.length > 0 ? Math.round(graded.reduce((sum, value) => sum + value, 0) / graded.length) : null;
    const ungraded = scores.length - graded.length;
    return (
      <div className="space-y-4 rounded-lg bg-surface p-6">
        <h2 className="text-xl font-bold text-navy-900">{t("qa.summaryTitle")}</h2>
        <dl className="grid grid-cols-3 gap-3 text-center">
          <div className="rounded-lg bg-ivory p-3">
            <dd className="text-2xl font-bold text-navy-900">{scores.length}</dd>
            <dt className="text-xs text-muted">{t("qa.answered")}</dt>
          </div>
          <div className="rounded-lg bg-ivory p-3">
            <dd className="text-2xl font-bold text-navy-900">{average !== null ? `${average}/100` : "–"}</dd>
            <dt className="text-xs text-muted">{t("qa.avgScore")}</dt>
          </div>
          <div className="rounded-lg bg-ivory p-3">
            <dd className="text-2xl font-bold text-navy-900">{ungraded}</dd>
            <dt className="text-xs text-muted">{t("qa.unscored")}</dt>
          </div>
        </dl>
        <Button variant="accent" onClick={onReset}>
          {t("qa.newSet")}
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-navy-900/10 bg-white/60 p-5">
        <p className="mb-2 text-sm font-semibold text-saffron-dark">
          {t("qa.question")} {index + 1} / {questions.length}
        </p>
        <p className="mb-3 flex flex-wrap gap-2 text-xs">
          {question.topic_name && (
            <span className="rounded-full bg-surface px-2.5 py-0.5 text-navy-900">{question.topic_name}</span>
          )}
          <span className="rounded-full bg-surface px-2.5 py-0.5 text-navy-900">
            {t(difficultyKey[question.difficulty])}
          </span>
          <span className="rounded-full bg-surface px-2.5 py-0.5 text-navy-900">{t(typeKey[question.question_type])}</span>
        </p>
        <p className="text-lg font-semibold text-navy-900">{question.question_text}</p>
        {question.pages.length > 0 && (
          <p className="mt-2 text-xs text-muted">
            {t("qa.sourcePages")}: {question.pages.join(", ")}
          </p>
        )}
      </div>

      <div>
        <label htmlFor="answer-box" className="mb-1 block text-sm font-semibold text-navy-900">
          {t("qa.yourAnswer")}
        </label>
        <textarea
          id="answer-box"
          rows={7}
          maxLength={5000}
          value={answer}
          readOnly={submitting || evaluation !== null}
          placeholder={t("qa.placeholder")}
          onChange={(event) => setAnswer(event.target.value)}
          className="w-full rounded-lg border border-navy-900/20 bg-white px-3 py-2 text-navy-900 focus:border-saffron focus:outline-none focus:ring-2 focus:ring-saffron/40 read-only:bg-surface/60"
        />
      </div>

      {error && <ErrorBanner message={error} />}
      {submitting && <p className="text-sm text-muted">{t("qa.checking")}</p>}

      {evaluation ? (
        <>
          <EvaluationResult evaluation={evaluation} />
          <Button variant="primary" onClick={handleNext}>
            {isLast ? t("qa.finish") : t("qa.next")}
          </Button>
        </>
      ) : (
        <Button variant="accent" loading={submitting} disabled={!answer.trim()} onClick={handleSubmit}>
          {t("qa.submit")}
        </Button>
      )}
    </div>
  );
}