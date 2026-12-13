import { CircleAlert, CircleCheck, CircleX, Lightbulb, type LucideIcon } from "lucide-react";
import { useLanguage, type TranslationKey } from "../i18n/LanguageContext";
import type { CitationOut, Confidence, EvaluationOut, PointOut, Verdict } from "../types/api";

const verdictKey = {
  correct: "verdict.correct",
  partial: "verdict.partial",
  incorrect: "verdict.incorrect",
  irrelevant: "verdict.irrelevant",
  insufficient_evidence: "verdict.insufficient_evidence",
} as const satisfies Record<Verdict, TranslationKey>;

const verdictClasses: Record<Verdict, string> = {
  correct: "bg-green-100 text-green-900",
  partial: "bg-amber-100 text-amber-900",
  incorrect: "bg-red-100 text-red-900",
  irrelevant: "bg-slate-200 text-slate-800",
  insufficient_evidence: "bg-slate-200 text-slate-800",
};

const confidenceKey = {
  high: "confidence.high",
  medium: "confidence.medium",
  low: "confidence.low",
} as const satisfies Record<Confidence, TranslationKey>;

function scoreColor(score: number): string {
  if (score >= 75) return "text-green-700";
  if (score >= 50) return "text-amber-700";
  return "text-red-700";
}

/** One exact quotation from the student's own material, with its page. */
export function CitationBlock({ citation }: { citation: CitationOut }) {
  const { t } = useLanguage();
  return (
    <figure className="mt-2 border-l-4 border-saffron bg-surface/70 px-3 py-2">
      <blockquote className="text-sm italic text-navy-900">“{citation.quote}”</blockquote>
      <figcaption className="mt-1 text-xs text-muted">
        {citation.document_title}
        {citation.page_number != null && ` · ${t("cite.page")} ${citation.page_number}`}
      </figcaption>
    </figure>
  );
}

interface PointSectionProps {
  title: string;
  points: PointOut[];
  icon: LucideIcon;
  tone: string;
}

function PointSection({ title, points, icon: Icon, tone }: PointSectionProps) {
  const { t } = useLanguage();
  if (points.length === 0) return null;
  return (
    <section>
      <h4 className={`mb-2 flex items-center gap-2 font-semibold ${tone}`}>
        <Icon size={18} aria-hidden="true" />
        {title}
      </h4>
      <ul className="space-y-3">
        {points.map((point, index) => (
          <li key={`${point.citation.chunk_id}-${index}`} className="rounded-lg bg-white/60 p-3">
            <p className="text-navy-900">{point.text}</p>
            {point.correction && (
              <p className="mt-1 text-sm text-navy-700">
                <strong>{t("eval.correction")}:</strong> {point.correction}
              </p>
            )}
            <CitationBlock citation={point.citation} />
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function EvaluationResult({ evaluation }: { evaluation: EvaluationOut }) {
  const { t } = useLanguage();
  const { score } = evaluation;

  return (
    <div className="space-y-5 rounded-lg border border-navy-900/10 bg-surface/50 p-5" aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span
          className={`rounded-full px-3 py-1 text-sm font-semibold ${verdictClasses[evaluation.verdict]}`}
        >
          {t(verdictKey[evaluation.verdict])}
        </span>
        {score !== null ? (
          <p className="text-right">
            <span className="mr-2 text-sm text-muted">{t("eval.score")}</span>
            <span className={`text-3xl font-bold ${scoreColor(score)}`}>{score}</span>
            <span className="text-muted"> / 100</span>
          </p>
        ) : (
          <p className="max-w-sm text-right text-sm font-semibold text-slate-700">{t("eval.notGraded")}</p>
        )}
      </div>

      {evaluation.message && <p className="text-sm text-navy-700">{evaluation.message}</p>}
      {evaluation.summary && <p className="text-navy-900">{evaluation.summary}</p>}

      <PointSection
        title={t("eval.correct")}
        points={evaluation.correct_points}
        icon={CircleCheck}
        tone="text-green-800"
      />
      <PointSection
        title={t("eval.missing")}
        points={evaluation.missing_points}
        icon={CircleAlert}
        tone="text-amber-800"
      />
      <PointSection
        title={t("eval.misconceptions")}
        points={evaluation.misconceptions}
        icon={CircleX}
        tone="text-red-800"
      />

      {evaluation.improvement && (
        <section>
          <h4 className="mb-1 flex items-center gap-2 font-semibold text-navy-900">
            <Lightbulb size={18} aria-hidden="true" />
            {t("eval.improvement")}
          </h4>
          <p className="text-navy-900">{evaluation.improvement}</p>
        </section>
      )}

      <p className="text-xs text-muted">
        {t("eval.confidence")}: {t(confidenceKey[evaluation.confidence])}
      </p>
    </div>
  );
}