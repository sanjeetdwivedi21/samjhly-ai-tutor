import { Minus, TrendingDown, TrendingUp } from "lucide-react";
import { useLanguage, type TranslationKey } from "../i18n/LanguageContext";
import type { ProgressStatus, Trend } from "../types/api";

const statusKey = {
  not_started: "progress.notStarted",
  provisional: "progress.provisional",
  weak: "progress.weak",
  developing: "progress.developing",
  strong: "progress.strong",
} as const satisfies Record<ProgressStatus, TranslationKey>;

const statusClasses: Record<ProgressStatus, string> = {
  not_started: "bg-slate-200 text-slate-800",
  provisional: "bg-slate-200 text-slate-800",
  weak: "bg-red-100 text-red-900",
  developing: "bg-amber-100 text-amber-900",
  strong: "bg-green-100 text-green-900",
};

const trendKey = {
  improving: "trend.improving",
  steady: "trend.steady",
  declining: "trend.declining",
} as const satisfies Record<Trend, TranslationKey>;

export function formatScore(value: number | null): string {
  return value === null ? "–" : String(Math.round(value));
}

export function ProgressBadge({ status }: { status: ProgressStatus }) {
  const { t } = useLanguage();
  return (
    <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${statusClasses[status]}`}>
      {t(statusKey[status])}
    </span>
  );
}

export function TrendLabel({ trend }: { trend: Trend | null }) {
  const { t } = useLanguage();
  if (!trend) return null;
  const Icon = trend === "improving" ? TrendingUp : trend === "declining" ? TrendingDown : Minus;
  const color = trend === "improving" ? "text-green-700" : trend === "declining" ? "text-red-700" : "text-muted";
  return (
    <span className={`inline-flex items-center gap-1 text-xs font-semibold ${color}`}>
      <Icon size={14} aria-hidden="true" />
      {t(trendKey[trend])}
    </span>
  );
}

/** Bars of the real scores of the last attempts (assumed oldest to newest). */
export function ScoreHistory({ scores }: { scores: number[] }) {
  const { t } = useLanguage();
  if (scores.length === 0) return null;
  const recent = scores.slice(-12);
  return (
    <div>
      <p className="mb-1 text-xs text-muted">{t("progress.history")}</p>
      <div className="flex h-12 items-end gap-1" role="img" aria-label={recent.join(", ")}>
        {recent.map((score, index) => (
          <div
            key={index}
            title={String(score)}
            className="w-4 rounded-t bg-saffron"
            style={{ height: `${Math.max(score, 4)}%` }}
          />
        ))}
      </div>
    </div>
  );
}