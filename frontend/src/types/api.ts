// Mirrors the backend Pydantic schemas (backend/app/schemas/*.py).
// If a backend schema changes, change it here too.

export type Language = "en" | "hi";

export interface HealthOut {
  status: string;
  service: string;
  environment: string;
}

// ---------- documents ----------
export type DocumentStatus = "uploading" | "processing" | "ready" | "failed";
export type FileType = "pdf" | "text" | "url";

export interface DocumentOut {
  id: string;
  title: string;
  file_name: string | null;
  file_type: FileType;
  source_url: string | null;
  status: DocumentStatus;
  error_message: string | null;
  page_count: number | null;
  chunk_count: number;
  created_at: string;
}

export interface DocumentListOut {
  documents: DocumentOut[];
}

export interface TextDocumentIn {
  title: string;
  text: string;
}

// ---------- topics and ask ----------
export interface TopicOut {
  id: string;
  name: string;
  description: string | null;
  pages: number[];
}

export interface TopicListOut {
  topics: TopicOut[];
}

export type CoverageStatus = "covered" | "partial" | "not_covered" | "insufficient_evidence";

export interface CitationOut {
  chunk_id: string;
  page_number: number | null;
  quote: string;
  document_title: string;
}

export interface AskIn {
  document_id: string;
  question: string;
  language: Language;
}

export interface AskOut {
  status: CoverageStatus;
  message: string | null;
  answer: string | null;
  language: Language;
  citations: CitationOut[];
  top_score: number | null;
}

// ---------- questions and evaluation ----------
export type Difficulty = "easy" | "medium" | "hard";
export type QuestionType =
  | "conceptual"
  | "explain"
  | "application"
  | "compare"
  | "cause_effect"
  | "scenario"
  | "reasoning";
export type Verdict = "correct" | "partial" | "incorrect" | "irrelevant" | "insufficient_evidence";
export type Confidence = "high" | "medium" | "low";

export interface GenerateQuestionsIn {
  document_id: string;
  topic_id?: string | null;
  difficulty: Difficulty;
  count: number; // 1-5
  language: Language;
}

export interface QuestionOut {
  id: string;
  topic_id: string | null;
  topic_name: string | null;
  question_text: string;
  question_type: QuestionType;
  difficulty: Difficulty;
  language: Language;
  pages: number[];
}

export interface QuestionListOut {
  questions: QuestionOut[];
}

export interface EvaluateIn {
  question_id: string;
  answer: string;
  language: Language;
}

export interface PointOut {
  text: string;
  correction: string | null;
  citation: CitationOut;
}

export interface EvaluationOut {
  attempt_id: string | null;
  question_id: string | null;
  verdict: Verdict;
  score: number | null; // null = could not be graded from the material (never show it as 0)
  summary: string;
  correct_points: PointOut[];
  missing_points: PointOut[];
  misconceptions: PointOut[];
  improvement: string | null;
  confidence: Confidence;
  language: Language;
  message: string | null;
}

// ---------- progress and practice ----------
export type ProgressStatus = "not_started" | "provisional" | "weak" | "developing" | "strong";
export type Trend = "improving" | "steady" | "declining";

export interface GapOut {
  kind: "missing" | "misconception";
  text: string;
  correction: string | null;
  page_number: number | null;
}

export interface TopicProgressOut {
  topic_id: string;
  topic_name: string;
  status: ProgressStatus;
  attempts: number; // scored attempts only
  average_score: number | null;
  weighted_score: number | null;
  recent_score: number | null;
  best_score: number | null;
  trend: Trend | null;
  correct_count: number;
  partial_count: number;
  incorrect_count: number;
  last_attempt_at: string | null;
  score_history: number[];
  gaps: GapOut[];
  suggested_action: string;
}

export interface OverallProgressOut {
  attempts: number;
  unscored_attempts: number;
  average_score: number | null;
  topics_total: number;
  topics_started: number;
  weak_count: number;
  developing_count: number;
  strong_count: number;
  provisional_count: number;
}

export interface RecentAttemptOut {
  attempt_id: string;
  question_text: string;
  topic_id: string | null;
  topic_name: string | null;
  score: number | null;
  verdict: string | null;
  created_at: string;
}

export interface ProgressOut {
  overall: OverallProgressOut;
  topics: TopicProgressOut[];
  recent_attempts: RecentAttemptOut[];
}

export interface WeakTopicsOut {
  weak_topics: TopicProgressOut[];
  provisional_topics: TopicProgressOut[];
}

export interface PracticeIn {
  document_id: string;
  topic_id: string;
  count: number; // 1-5
  difficulty?: Difficulty | null;
  language: Language;
}

export interface PracticeOut {
  topic: TopicProgressOut;
  difficulty: Difficulty;
  focus: string[];
  questions: QuestionOut[];
}

// ---------- errors ----------
export interface ApiErrorDetail {
  field: string;
  message: string;
}