export type InterviewType = "screening" | "behavioral" | "technical" | "final";
export type Persona = "friendly" | "firm";
export type Level = "junior" | "mid" | "senior";
export type InterviewLang = "en" | "id";

export type Phase = "intro" | "warmup" | "core" | "candidate" | "closing";

export interface SessionConfig {
  id: string;
  type: InterviewType;
  role: string;
  jd: string;
  level: Level;
  persona: Persona;
  lang: InterviewLang;
  camera: boolean;
  createdAt: number;
}

export interface Turn {
  speaker: "ai" | "user";
  text: string;
  phase: Phase;
  /** Pertanyaan yang dijawab (indeks giliran AI), hanya untuk user. */
  questionIndex?: number;
  /** Giliran AI ini adalah pertanyaan lanjutan (follow-up) untuk questionIndex. */
  probe?: boolean;
  /** Lama bicara dalam milidetik. Hanya diisi saat jawaban lewat suara. */
  durationMs?: number;
  inputMode?: "voice" | "text";
  at: number;
}

export interface SessionRecord {
  config: SessionConfig;
  turns: Turn[];
  endedAt?: number;
  endedEarly?: boolean;
}
