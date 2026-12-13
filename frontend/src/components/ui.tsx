import type { ButtonHTMLAttributes, ReactNode } from "react";
import { CircleAlert, Inbox, LoaderCircle, type LucideIcon } from "lucide-react";
import { useLanguage, type TranslationKey } from "../i18n/LanguageContext";
import type { DocumentStatus } from "../types/api";

// ---------- brand ----------
export function BrandMark({ className = "text-xl" }: { className?: string }) {
  return (
    <span className={`font-bold tracking-wide text-navy-900 ${className}`}>
      SAMJH<span className="text-saffron">LY</span>
    </span>
  );
}

// ---------- spinner and loader ----------
export function Spinner({ size = 18 }: { size?: number }) {
  return <LoaderCircle size={size} className="animate-spin" aria-hidden="true" />;
}

export function Loader({ label }: { label?: string }) {
  const { t } = useLanguage();
  return (
    <div role="status" className="flex items-center justify-center gap-3 py-12 text-muted">
      <Spinner size={22} />
      <span>{label ?? t("common.loading")}</span>
    </div>
  );
}

// ---------- button ----------
const variantClasses = {
  primary: "bg-navy-900 text-ivory hover:bg-navy-700",
  accent: "bg-saffron text-white hover:bg-saffron-dark",
  secondary: "border border-navy-900/20 bg-ivory text-navy-900 hover:bg-surface",
  ghost: "text-navy-900 hover:bg-surface",
  danger: "bg-red-700 text-white hover:bg-red-800",
} as const;

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: keyof typeof variantClasses;
  loading?: boolean;
};

export function Button({
  variant = "primary",
  loading = false,
  disabled,
  className = "",
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      type="button"
      {...rest}
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 rounded-lg px-5 py-2.5 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-60 ${variantClasses[variant]} ${className}`}
    >
      {loading && <Spinner size={16} />}
      {children}
    </button>
  );
}

// ---------- empty state ----------
interface EmptyStateProps {
  title: string;
  text?: string;
  icon?: LucideIcon;
  action?: ReactNode;
}

export function EmptyState({ title, text, icon: Icon = Inbox, action }: EmptyStateProps) {
  return (
    <div className="rounded-lg border border-dashed border-navy-900/20 bg-surface/60 px-6 py-10 text-center">
      <Icon className="mx-auto mb-3 text-muted" size={28} aria-hidden="true" />
      <h3 className="font-semibold text-navy-900">{title}</h3>
      {text && <p className="mx-auto mt-1 max-w-md text-sm text-muted">{text}</p>}
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  );
}

// ---------- error banner ----------
interface ErrorBannerProps {
  message: string;
  code?: string;
  onRetry?: () => void;
}

export function ErrorBanner({ message, code, onRetry }: ErrorBannerProps) {
  const { t } = useLanguage();
  return (
    <div role="alert" className="flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4 text-red-900">
      <CircleAlert size={20} className="mt-0.5 shrink-0" aria-hidden="true" />
      <div className="flex-1">
        <p className="font-semibold">{t("error.title")}</p>
        <p className="mt-0.5 text-sm">{message}</p>
        {code && <p className="mt-1 text-xs text-red-700">code: {code}</p>}
        {onRetry && (
          <Button variant="secondary" className="mt-3 !py-1.5" onClick={onRetry}>
            {t("common.retry")}
          </Button>
        )}
      </div>
    </div>
  );
}

// ---------- document status badge ----------
const statusLabelKey = {
  uploading: "status.uploading",
  processing: "status.processing",
  ready: "status.ready",
  failed: "status.failed",
} as const satisfies Record<DocumentStatus, TranslationKey>;

const statusClasses: Record<DocumentStatus, string> = {
  uploading: "bg-amber-100 text-amber-900",
  processing: "bg-amber-100 text-amber-900",
  ready: "bg-green-100 text-green-900",
  failed: "bg-red-100 text-red-900",
};

export function StatusBadge({ status }: { status: DocumentStatus }) {
  const { t } = useLanguage();
  const inProgress = status === "uploading" || status === "processing";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${statusClasses[status]}`}
    >
      {inProgress && <Spinner size={12} />}
      {t(statusLabelKey[status])}
    </span>
  );
}