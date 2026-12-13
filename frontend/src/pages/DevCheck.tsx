import { useEffect, useState } from "react";
import { Button, EmptyState, ErrorBanner, Loader, StatusBadge } from "../components/ui";
import { ApiError, getDocument, getHealth, getSessionId, listDocuments, getErrorMessage } from "../api/client";
import { useLanguage } from "../i18n/LanguageContext";

type CheckState = { status: "running" | "ok" | "error"; text: string };

const runningState: CheckState = { status: "running", text: "" };

function CheckRow({ label, state }: { label: string; state: CheckState }) {
  const color =
    state.status === "ok" ? "text-green-700" : state.status === "error" ? "text-red-700" : "text-muted";
  return (
    <li className="flex flex-wrap items-baseline gap-2 border-b border-navy-900/10 py-2 text-sm">
      <span className="w-40 font-semibold text-navy-900">{label}</span>
      <span className={color}>
        {state.status === "running" ? "checking…" : state.status === "ok" ? `OK: ${state.text}` : `FAILED: ${state.text}`}
      </span>
    </li>
  );
}

export default function DevCheck() {
  const { lang, t } = useLanguage();
  const [health, setHealth] = useState<CheckState>(runningState);
  const [documents, setDocuments] = useState<CheckState>(runningState);
  const [errorTest, setErrorTest] = useState<{ message: string; code: string } | null>(null);
  const [testing, setTesting] = useState(false);

  useEffect(() => {
    getHealth()
      .then((data) => setHealth({ status: "ok", text: `${data.service} (${data.environment})` }))
      .catch((error: unknown) => setHealth({ status: "error", text: getErrorMessage(error) }));

    listDocuments()
      .then((items) => setDocuments({ status: "ok", text: `${items.length} document(s) in this session` }))
      .catch((error: unknown) => setDocuments({ status: "error", text: getErrorMessage(error) }));
  }, []);

  async function triggerError() {
    setTesting(true);
    setErrorTest(null);
    try {
      await getDocument(crypto.randomUUID()); // random id, so the backend should answer 404
      setErrorTest({ message: "Unexpected: the backend returned a document.", code: "unexpected" });
    } catch (error) {
      if (error instanceof ApiError) setErrorTest({ message: error.message, code: error.code });
      else setErrorTest({ message: getErrorMessage(error), code: "unknown" });
    } finally {
      setTesting(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">Dev check (temporary page)</h1>
        <p className="mt-1 text-sm text-muted">This page is only for verifying Batch 6A. It will be removed later.</p>
      </div>

      <section>
        <h2 className="mb-2 font-semibold text-navy-900">Connection</h2>
        <ul>
          <CheckRow label="Session ID" state={{ status: "ok", text: getSessionId() }} />
          <CheckRow label="GET /health" state={health} />
          <CheckRow label="GET /api/documents" state={documents} />
        </ul>
      </section>

      <section>
        <h2 className="mb-2 font-semibold text-navy-900">Language</h2>
        <p className="text-sm">
          Current language: <strong>{lang}</strong> · {t("common.loading")} · {t("common.retry")}
        </p>
        <div className="mt-2 flex gap-2">
          <StatusBadge status="uploading" />
          <StatusBadge status="processing" />
          <StatusBadge status="ready" />
          <StatusBadge status="failed" />
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="font-semibold text-navy-900">Components</h2>
        <div className="flex flex-wrap gap-2">
          <Button>Primary</Button>
          <Button variant="accent">Accent</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="danger">Danger</Button>
          <Button loading>Loading</Button>
        </div>
        <Loader />
        <EmptyState title="No documents yet" text="This is how an empty state will look." />
      </section>

      <section className="space-y-3">
        <h2 className="font-semibold text-navy-900">Error handling</h2>
        <Button variant="secondary" loading={testing} onClick={triggerError}>
          Request a document that does not exist
        </Button>
        {errorTest && <ErrorBanner message={errorTest.message} code={errorTest.code} />}
      </section>
    </div>
  );
}