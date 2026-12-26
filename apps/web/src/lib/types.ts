// Bentuk data dari API (/api/v1). Sumbernya services/api/.../schemas.py dan services/evaluator/.../report.py.
export type InterviewType = "screening" | "behavioral" | "technical" | "final";
export type Persona = "friendly" | "firm";
export type Level = "junior" | "mid" | "senior";
export type Phase = "intro" | "warmup" | "core" | "candidate" | "closing";
export type Status = "created" | "live" | "evaluating" | "completed" | "failed";

export interface SessionInput {
  type: InterviewType;
  role: string;
  jd: string;
  level: Level;
  persona: Persona;
  camera: boolean;
}

export interface Competency {
  id: string;
  name: string;
  /** Kutipan persis dari lowongan yang ditempel user. */
  job_quote: string;
}

export interface VoiceServices {
  listen: boolean;
  speak: boolean;
}

/** Suara satu giliran AI. words: detik mulai dan selesai tiap kata. */
export interface SpeechClip {
  audio: string;
  words: [number, number][];
}

export interface Session extends SessionInput {
  id: string;
  status: Status;
  /** Layanan suara yang disediakan server. */
  voice: VoiceServices;
  plan: {
    questions: number;
    minutes: number;
    source: "job_description" | "standard";
    reason: "no_job_description" | "job_description_too_short" | "planner_off" | "planner_failed" | null;
    competencies: Competency[];
  };
  ended_early: boolean;
  created_at: number;
  started_at: number | null;
}

export interface Turn {
  seq: number;
  speaker: "ai" | "user";
  text: string;
  phase: Phase;
}

export interface Exchange {
  session: Session;
  ai: Turn[];
  done: boolean;
}

export interface AnswerInput {
  text: string;
  input_mode: "voice" | "text";
  duration_ms?: number;
  /** Id yang sama berarti kiriman ulang, jadi jawaban tidak pernah tercatat dua kali. */
  turn_id: string;
}

export type DimId =
  | "A1" | "A2" | "A3" | "A4" | "A5" | "A6" | "A7" | "A8" | "A9" | "A10"
  | "D1" | "D2" | "D3" | "D4" | "D5"
  | "N1" | "N2" | "N3";

export type NaReason = "not_observed" | "no_valid_evidence" | "not_assessed" | "typed_answer" | "no_job_description" | "not_measured";

export interface Measurement {
  metric: "fillers" | "speaking_pace" | "answer_duration";
  value: number;
  unit: string;
}

export interface Dimension {
  id: DimId;
  weight: number;
  score: number | null;
  na_reason: NaReason | null;
  evidence: { question_index: number; text: string; start: number; end: number }[];
  measurement: Measurement | null;
  rationale: string | null;
  next_step: string | null;
}

export type StarPart = "situation" | "task" | "action" | "result";

export interface AnswerDetail {
  question_index: number;
  phase: Phase;
  question: string;
  competency: string | null;
  /** Semua jawaban untuk pertanyaan ini, termasuk jawaban atas pertanyaan lanjutan. */
  text: string;
  star: { label: StarPart; start: number; end: number }[];
  improvement: string | null;
  rewrite: string | null;
}

export interface Report {
  score: number | null;
  readiness: "low" | "growing" | "ready" | "strong" | null;
  signal: "strongNo" | "no" | "yes" | "strongYes" | null;
  dimensions: Dimension[];
  strengths: DimId[];
  improve: DimId[];
  answers: number;
  answer_details: AnswerDetail[];
  avg_words: number;
  fillers: number | null;
  wpm: number | null;
  evaluator: string;
  evaluator_fallback: boolean;
}

export type ReportState = { status: "completed"; report: Report } | { status: "evaluating" } | { status: "failed" };
