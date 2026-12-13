import { useState } from "react";
import { askQuestion, getErrorMessage } from "../api/client";
import { useLanguage } from "../i18n/LanguageContext";
import type { AskOut } from "../types/api";
import { CitationBlock } from "./EvaluationResult";
import { Button, ErrorBanner } from "./ui";

export default function AskBox({ documentId }: { documentId: string }) {
  const { lang, t } = useLanguage();
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AskOut | null>(null);

  async function handleAsk() {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      setResult(await askQuestion({ document_id: documentId, question: question.trim(), language: lang }));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  const answered = result && (result.status === "covered" || result.status === "partial");

  return (
    <section className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold text-navy-900">{t("ask.title")}</h2>
        <p className="text-sm text-muted">{t("ask.subtitle")}</p>
      </div>

      <textarea
        rows={2}
        maxLength={1000}
        value={question}
        placeholder={t("ask.placeholder")}
        aria-label={t("ask.title")}
        onChange={(event) => setQuestion(event.target.value)}
        className="w-full rounded-lg border border-navy-900/20 bg-white px-3 py-2 text-navy-900 focus:border-saffron focus:outline-none focus:ring-2 focus:ring-saffron/40"
      />
      <Button variant="primary" loading={loading} disabled={!question.trim()} onClick={handleAsk}>
        {t("ask.submit")}
      </Button>

      {loading && <p className="text-sm text-muted">{t("ask.asking")}</p>}
      {error && <ErrorBanner message={error} />}

      {result && answered && (
        <div
          className={`space-y-3 rounded-lg border p-4 ${
            result.status === "covered" ? "border-green-300 bg-green-50" : "border-amber-300 bg-amber-50"
          }`}
        >
          <p className="text-sm font-semibold text-navy-900">
            {result.status === "covered" ? t("ask.covered") : t("ask.partial")}
          </p>
          {result.answer && <p className="text-navy-900">{result.answer}</p>}
          {result.message && <p className="text-sm text-navy-700">{result.message}</p>}
          {result.citations.length > 0 && (
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-muted">{t("ask.sources")}</p>
              {result.citations.map((citation) => (
                <CitationBlock key={citation.chunk_id} citation={citation} />
              ))}
            </div>
          )}
        </div>
      )}

      {result && !answered && (
        <div className="space-y-1 rounded-lg border border-slate-300 bg-slate-100 p-4">
          <p className="font-semibold text-navy-900">
            {result.status === "not_covered" ? t("ask.notCovered") : t("ask.insufficient")}
          </p>
          {result.message && <p className="text-sm text-navy-700">{result.message}</p>}
        </div>
      )}
    </section>
  );
}