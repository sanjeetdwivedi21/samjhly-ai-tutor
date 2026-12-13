import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type { Language } from "../types/api";

const STORAGE_KEY = "samjhly_language";

const en = {
  "nav.home": "Home",
  "nav.dashboard": "Dashboard",
  "nav.upload": "Upload",
  "common.loading": "Loading…",
  "common.retry": "Try again",
  "common.delete": "Delete",
  "common.cancel": "Cancel",
  "common.back": "Back",
  "common.language": "Language",
  "error.title": "Something went wrong",
  "status.uploading": "Uploading",
  "status.processing": "Processing",
  "status.ready": "Ready",
  "status.failed": "Failed",
  "footer.text": "SAMJHLY · Don't just read. Understand.",
} as const;

export type TranslationKey = keyof typeof en;

const hi: Record<TranslationKey, string> = {
  "nav.home": "होम",
  "nav.dashboard": "डैशबोर्ड",
  "nav.upload": "अपलोड",
  "common.loading": "लोड हो रहा है…",
  "common.retry": "दोबारा कोशिश करें",
  "common.delete": "हटाएँ",
  "common.cancel": "रद्द करें",
  "common.back": "वापस",
  "common.language": "भाषा",
  "error.title": "कुछ गड़बड़ हो गई",
  "status.uploading": "अपलोड हो रहा है",
  "status.processing": "प्रोसेस हो रहा है",
  "status.ready": "तैयार",
  "status.failed": "विफल",
  "footer.text": "SAMJHLY · सिर्फ़ पढ़ो मत। समझो।",
};

const dictionaries: Record<Language, Record<TranslationKey, string>> = { en, hi };

interface LanguageContextValue {
  lang: Language;
  setLang: (lang: Language) => void;
  t: (key: TranslationKey) => string;
}

const LanguageContext = createContext<LanguageContextValue | null>(null);

function readSavedLanguage(): Language {
  try {
    return localStorage.getItem(STORAGE_KEY) === "hi" ? "hi" : "en";
  } catch {
    return "en";
  }
}

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Language>(readSavedLanguage);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const setLang = useCallback((next: Language) => {
    setLangState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // storage blocked: the choice still works for this visit
    }
  }, []);

  const value = useMemo<LanguageContextValue>(
    () => ({ lang, setLang, t: (key) => dictionaries[lang][key] }),
    [lang, setLang],
  );

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useLanguage(): LanguageContextValue {
  const context = useContext(LanguageContext);
  if (!context) throw new Error("useLanguage must be used inside <LanguageProvider>.");
  return context;
}