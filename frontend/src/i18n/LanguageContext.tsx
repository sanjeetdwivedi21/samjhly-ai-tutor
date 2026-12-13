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
  "common.pages": "pages",
  "common.sections": "sections",
  "error.title": "Something went wrong",
  "status.uploading": "Uploading",
  "status.processing": "Processing",
  "status.ready": "Ready",
  "status.failed": "Failed",
  "footer.text": "SAMJHLY · Don't just read. Understand.",

  "dashboard.title": "Your study space",
  "dashboard.subtitle": "Upload material, then check how well you understand it.",
  "dashboard.add": "Add study material",
  "dashboard.statTotal": "Documents",
  "dashboard.statReady": "Ready to study",
  "dashboard.statProcessing": "Processing",
  "dashboard.listTitle": "Your documents",
  "dashboard.emptyTitle": "No study material yet",
  "dashboard.emptyText": "Upload a PDF or paste your notes to get started.",
  "dashboard.needsPractice": "Needs practice",
  "dashboard.needsPracticeEmpty": "No weak topics yet. Answer questions in a document to see where to practise.",
  "dashboard.recent": "Recent attempts",
  "dashboard.recentEmpty": "No attempts yet.",

  "doc.study": "Study",
  "doc.progress": "Progress",
  "doc.type.pdf": "PDF",
  "doc.type.text": "Notes",
  "doc.type.url": "Web page",
  "doc.processingHint": "Reading your material. This can take a minute.",
  "doc.retryProcessing": "Retry processing",
  "doc.deleteConfirm": "Delete this document and its study data permanently?",
  "doc.deleteYes": "Yes, delete",

  "upload.title": "Add study material",
  "upload.subtitle": "SAMJHLY will only use what you add here.",
  "upload.tabPdf": "PDF",
  "upload.tabText": "Paste notes",
  "upload.tabUrl": "Web page",
  "upload.soon": "Coming soon",
  "upload.drop": "Drop your PDF here or click to choose",
  "upload.pdfHint": "PDF files only. Scanned PDFs without selectable text may fail.",
  "upload.pdfOnly": "Please choose a PDF file.",
  "upload.submitPdf": "Upload PDF",
  "upload.uploading": "Uploading…",
  "upload.titleLabel": "Title",
  "upload.titlePlaceholder": "e.g. Photosynthesis notes",
  "upload.textLabel": "Your notes",
  "upload.textPlaceholder": "Paste your notes here…",
  "upload.submitText": "Save notes",
  "upload.another": "Add another",
  "upload.chars": "characters",

  "study.failed": "Processing failed. You can retry it from the dashboard.",
  "study.topicsTitle": "Topics in your material",
  "study.topicsLoading": "Finding the topics your material covers…",
  "study.topicsEmpty": "No topics could be identified. You can still practise on the whole document.",
  "study.allTopics": "All topics",
  "study.practiceTitle": "Practise understanding",
  "study.difficulty": "Difficulty",
  "study.count": "Number of questions",
  "study.language": "Language of questions and feedback",
  "study.generate": "Generate questions",
  "study.generating": "Writing questions from your material…",
  "study.noQuestions": "No questions could be created. Try another topic or difficulty.",

  "difficulty.easy": "Easy",
  "difficulty.medium": "Medium",
  "difficulty.hard": "Hard",

  "qtype.conceptual": "Conceptual",
  "qtype.explain": "Explain",
  "qtype.application": "Application",
  "qtype.compare": "Compare",
  "qtype.cause_effect": "Cause and effect",
  "qtype.scenario": "Scenario",
  "qtype.reasoning": "Reasoning",

  "qa.question": "Question",
  "qa.yourAnswer": "Your answer",
  "qa.placeholder": "Write your answer in your own words…",
  "qa.submit": "Check my answer",
  "qa.checking": "Checking your answer against the material…",
  "qa.next": "Next question",
  "qa.finish": "Finish",
  "qa.sourcePages": "Source pages",
  "qa.summaryTitle": "Session complete",
  "qa.answered": "Answered",
  "qa.avgScore": "Average score",
  "qa.unscored": "Could not be graded",
  "qa.newSet": "New questions",

  "eval.score": "Score",
  "eval.notGraded": "This answer could not be graded from your material.",
  "eval.correct": "What you got right",
  "eval.missing": "What is missing",
  "eval.misconceptions": "Misconceptions",
  "eval.improvement": "How to improve",
  "eval.confidence": "Confidence",
  "eval.correction": "Correction",

  "verdict.correct": "Correct",
  "verdict.partial": "Partly correct",
  "verdict.incorrect": "Incorrect",
  "verdict.irrelevant": "Irrelevant",
  "verdict.insufficient_evidence": "Not enough evidence",

  "confidence.high": "High",
  "confidence.medium": "Medium",
  "confidence.low": "Low",

  "cite.page": "Page",

  "ask.title": "Ask your material",
  "ask.subtitle": "Ask anything. SAMJHLY answers only from what you uploaded.",
  "ask.placeholder": "e.g. What is the role of chlorophyll?",
  "ask.submit": "Ask",
  "ask.asking": "Searching your material…",
  "ask.covered": "Covered in your material",
  "ask.partial": "Partly covered in your material",
  "ask.notCovered": "This topic is not covered in your uploaded material.",
  "ask.insufficient": "Your material does not have enough evidence to answer this.",
  "ask.sources": "Supporting quotes",

  "progress.title": "Progress and weak topics",
  "progress.backToDoc": "Back to document",
  "progress.link": "Progress and weak topics",
  "progress.overall": "Overall",
  "progress.attempts": "Scored attempts",
  "progress.unscored": "Not graded",
  "progress.avg": "Average score",
  "progress.topicsStarted": "Topics started",
  "progress.weak": "Needs practice",
  "progress.developing": "Developing",
  "progress.strong": "Strong",
  "progress.provisional": "Too early to tell",
  "progress.provisionalHint":
    "Only one scored attempt so far. Answer more questions before this topic can be called weak or strong.",
  "progress.noAttempts": "No scored attempts yet. Answer some questions first.",
  "progress.notStarted": "Not started",
  "progress.noWeak": "No weak topics right now.",
  "progress.weighted": "Recent-weighted score",
  "progress.best": "Best",
  "progress.latest": "Latest",
  "progress.attemptsWord": "attempts",
  "progress.history": "Score history",
  "progress.gaps": "What to revisit",
  "progress.practice": "Practise this topic",
  "progress.recent": "Recent attempts",
  "progress.ungraded": "Not graded",
  "trend.improving": "Improving",
  "trend.steady": "Steady",
  "trend.declining": "Declining",
  "gap.missing": "Missing",
  "gap.misconception": "Misconception",

  "practice.title": "Targeted practice",
  "practice.intro": "These questions focus on the gaps found in your earlier answers.",
  "practice.focus": "Focus areas",
  "practice.noFocus": "No specific gaps recorded yet. Questions will cover the whole topic.",
  "practice.start": "Start practice",
  "practice.starting": "Preparing practice questions…",
  "practice.before": "Before",
  "practice.after": "After",
  "practice.resultTitle": "Your progress on this topic",
  "practice.again": "Practise again",
  "practice.toProgress": "See all progress",
  "practice.topicMissing": "This topic was not found in the document.",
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
  "common.pages": "पृष्ठ",
  "common.sections": "खंड",
  "error.title": "कुछ गड़बड़ हो गई",
  "status.uploading": "अपलोड हो रहा है",
  "status.processing": "प्रोसेस हो रहा है",
  "status.ready": "तैयार",
  "status.failed": "विफल",
  "footer.text": "SAMJHLY · सिर्फ़ पढ़ो मत। समझो।",

  "dashboard.title": "आपका स्टडी स्पेस",
  "dashboard.subtitle": "सामग्री अपलोड करें, फिर जाँचें कि आप उसे कितना समझते हैं।",
  "dashboard.add": "स्टडी सामग्री जोड़ें",
  "dashboard.statTotal": "दस्तावेज़",
  "dashboard.statReady": "पढ़ने के लिए तैयार",
  "dashboard.statProcessing": "प्रोसेस हो रहे हैं",
  "dashboard.listTitle": "आपके दस्तावेज़",
  "dashboard.emptyTitle": "अभी कोई स्टडी सामग्री नहीं",
  "dashboard.emptyText": "शुरू करने के लिए PDF अपलोड करें या अपने नोट्स पेस्ट करें।",
  "dashboard.needsPractice": "अभ्यास ज़रूरी",
  "dashboard.needsPracticeEmpty": "अभी कोई कमज़ोर विषय नहीं। कमज़ोरियाँ देखने के लिए किसी दस्तावेज़ में प्रश्न हल करें।",
  "dashboard.recent": "हाल के प्रयास",
  "dashboard.recentEmpty": "अभी कोई प्रयास नहीं।",

  "doc.study": "पढ़ाई शुरू करें",
  "doc.progress": "प्रगति",
  "doc.type.pdf": "PDF",
  "doc.type.text": "नोट्स",
  "doc.type.url": "वेब पेज",
  "doc.processingHint": "आपकी सामग्री पढ़ी जा रही है। इसमें एक मिनट लग सकता है।",
  "doc.retryProcessing": "दोबारा प्रोसेस करें",
  "doc.deleteConfirm": "क्या इस दस्तावेज़ और इसके स्टडी डेटा को हमेशा के लिए हटाएँ?",
  "doc.deleteYes": "हाँ, हटाएँ",

  "upload.title": "स्टडी सामग्री जोड़ें",
  "upload.subtitle": "SAMJHLY सिर्फ़ वही इस्तेमाल करेगा जो आप यहाँ जोड़ेंगे।",
  "upload.tabPdf": "PDF",
  "upload.tabText": "नोट्स पेस्ट करें",
  "upload.tabUrl": "वेब पेज",
  "upload.soon": "जल्द आ रहा है",
  "upload.drop": "अपनी PDF यहाँ छोड़ें या चुनने के लिए क्लिक करें",
  "upload.pdfHint": "सिर्फ़ PDF फ़ाइलें। जिन स्कैन की हुई PDF में टेक्स्ट चुना नहीं जा सकता, वे विफल हो सकती हैं।",
  "upload.pdfOnly": "कृपया PDF फ़ाइल चुनें।",
  "upload.submitPdf": "PDF अपलोड करें",
  "upload.uploading": "अपलोड हो रहा है…",
  "upload.titleLabel": "शीर्षक",
  "upload.titlePlaceholder": "जैसे: प्रकाश संश्लेषण नोट्स",
  "upload.textLabel": "आपके नोट्स",
  "upload.textPlaceholder": "अपने नोट्स यहाँ पेस्ट करें…",
  "upload.submitText": "नोट्स सेव करें",
  "upload.another": "एक और जोड़ें",
  "upload.chars": "अक्षर",

  "study.failed": "प्रोसेसिंग विफल हो गई। आप डैशबोर्ड से दोबारा कोशिश कर सकते हैं।",
  "study.topicsTitle": "आपकी सामग्री के विषय",
  "study.topicsLoading": "आपकी सामग्री के विषय खोजे जा रहे हैं…",
  "study.topicsEmpty": "कोई विषय नहीं मिला। आप पूरे दस्तावेज़ पर अभ्यास कर सकते हैं।",
  "study.allTopics": "सभी विषय",
  "study.practiceTitle": "समझ का अभ्यास करें",
  "study.difficulty": "कठिनाई",
  "study.count": "प्रश्नों की संख्या",
  "study.language": "प्रश्नों और फ़ीडबैक की भाषा",
  "study.generate": "प्रश्न बनाएँ",
  "study.generating": "आपकी सामग्री से प्रश्न बनाए जा रहे हैं…",
  "study.noQuestions": "कोई प्रश्न नहीं बन सका। कोई दूसरा विषय या कठिनाई चुनें।",

  "difficulty.easy": "आसान",
  "difficulty.medium": "मध्यम",
  "difficulty.hard": "कठिन",

  "qtype.conceptual": "अवधारणा",
  "qtype.explain": "समझाइए",
  "qtype.application": "उपयोग",
  "qtype.compare": "तुलना",
  "qtype.cause_effect": "कारण और प्रभाव",
  "qtype.scenario": "परिस्थिति",
  "qtype.reasoning": "तर्क",

  "qa.question": "प्रश्न",
  "qa.yourAnswer": "आपका उत्तर",
  "qa.placeholder": "अपने शब्दों में उत्तर लिखें…",
  "qa.submit": "मेरा उत्तर जाँचें",
  "qa.checking": "सामग्री से आपके उत्तर की जाँच हो रही है…",
  "qa.next": "अगला प्रश्न",
  "qa.finish": "समाप्त करें",
  "qa.sourcePages": "स्रोत पृष्ठ",
  "qa.summaryTitle": "सत्र पूरा हुआ",
  "qa.answered": "उत्तर दिए",
  "qa.avgScore": "औसत स्कोर",
  "qa.unscored": "जाँचे नहीं जा सके",
  "qa.newSet": "नए प्रश्न",

  "eval.score": "स्कोर",
  "eval.notGraded": "सामग्री के आधार पर इस उत्तर की जाँच नहीं हो सकी।",
  "eval.correct": "जो आपने सही लिखा",
  "eval.missing": "जो छूट गया",
  "eval.misconceptions": "गलत धारणाएँ",
  "eval.improvement": "सुधार कैसे करें",
  "eval.confidence": "भरोसा",
  "eval.correction": "सही बात",

  "verdict.correct": "सही",
  "verdict.partial": "आंशिक रूप से सही",
  "verdict.incorrect": "गलत",
  "verdict.irrelevant": "अप्रासंगिक",
  "verdict.insufficient_evidence": "पर्याप्त प्रमाण नहीं",

  "confidence.high": "उच्च",
  "confidence.medium": "मध्यम",
  "confidence.low": "कम",

  "cite.page": "पृष्ठ",

  "ask.title": "अपनी सामग्री से पूछें",
  "ask.subtitle": "कुछ भी पूछें। SAMJHLY सिर्फ़ आपकी अपलोड की गई सामग्री से जवाब देता है।",
  "ask.placeholder": "जैसे: क्लोरोफ़िल की क्या भूमिका है?",
  "ask.submit": "पूछें",
  "ask.asking": "आपकी सामग्री में खोजा जा रहा है…",
  "ask.covered": "आपकी सामग्री में शामिल है",
  "ask.partial": "आपकी सामग्री में आंशिक रूप से शामिल है",
  "ask.notCovered": "यह विषय आपकी अपलोड की गई सामग्री में शामिल नहीं है।",
  "ask.insufficient": "इसका उत्तर देने के लिए आपकी सामग्री में पर्याप्त प्रमाण नहीं है।",
  "ask.sources": "समर्थन करने वाले उद्धरण",

  "progress.title": "प्रगति और कमज़ोर विषय",
  "progress.backToDoc": "दस्तावेज़ पर वापस",
  "progress.link": "प्रगति और कमज़ोर विषय",
  "progress.overall": "कुल मिलाकर",
  "progress.attempts": "जाँचे गए प्रयास",
  "progress.unscored": "जाँचे नहीं गए",
  "progress.avg": "औसत स्कोर",
  "progress.topicsStarted": "शुरू किए गए विषय",
  "progress.weak": "अभ्यास ज़रूरी",
  "progress.developing": "सुधार जारी",
  "progress.strong": "मज़बूत",
  "progress.provisional": "अभी कहना जल्दबाज़ी",
  "progress.provisionalHint":
    "अब तक सिर्फ़ एक जाँचा हुआ प्रयास है। इस विषय को कमज़ोर या मज़बूत कहने से पहले और प्रश्न हल करें।",
  "progress.noAttempts": "अभी कोई जाँचा हुआ प्रयास नहीं है। पहले कुछ प्रश्न हल करें।",
  "progress.notStarted": "शुरू नहीं हुआ",
  "progress.noWeak": "अभी कोई कमज़ोर विषय नहीं है।",
  "progress.weighted": "हाल के प्रयासों पर आधारित स्कोर",
  "progress.best": "सर्वश्रेष्ठ",
  "progress.latest": "सबसे हाल का",
  "progress.attemptsWord": "प्रयास",
  "progress.history": "स्कोर का इतिहास",
  "progress.gaps": "जिन्हें दोबारा देखें",
  "progress.practice": "इस विषय का अभ्यास करें",
  "progress.recent": "हाल के प्रयास",
  "progress.ungraded": "जाँचा नहीं गया",
  "trend.improving": "सुधर रहा है",
  "trend.steady": "स्थिर",
  "trend.declining": "गिर रहा है",
  "gap.missing": "छूटा हुआ",
  "gap.misconception": "गलत धारणा",

  "practice.title": "लक्षित अभ्यास",
  "practice.intro": "नीचे के प्रश्न आपके पिछले उत्तरों में मिली कमियों पर केंद्रित हैं।",
  "practice.focus": "फ़ोकस के क्षेत्र",
  "practice.noFocus": "अभी कोई खास कमी दर्ज नहीं है। प्रश्न पूरे विषय को कवर करेंगे।",
  "practice.start": "अभ्यास शुरू करें",
  "practice.starting": "अभ्यास के प्रश्न तैयार हो रहे हैं…",
  "practice.before": "पहले",
  "practice.after": "बाद में",
  "practice.resultTitle": "इस विषय में आपकी प्रगति",
  "practice.again": "फिर से अभ्यास करें",
  "practice.toProgress": "पूरी प्रगति देखें",
  "practice.topicMissing": "यह विषय दस्तावेज़ में नहीं मिला।",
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