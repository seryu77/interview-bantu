// Interviewer lokal untuk demo UI. Nanti diganti Gemini lewat WebSocket (K-33, K-36).
// Pola follow-up mengikuti docs/05 bagian 2.
import type { InterviewType, Persona, Phase, SessionConfig } from "./types";

export interface Question {
  phase: Phase;
  text: string;
  /** Pertanyaan inti boleh digali sekali lagi jika jawabannya kurang. */
  probe?: boolean;
}

function opener(c: SessionConfig, name: string): string {
  const role = c.role.trim() || "this role";
  return c.persona === "friendly"
    ? `Hi, I'm ${name}. Thanks for joining today. We'll talk for a few minutes about your background and the ${role} position. Take your time with each answer. To start, could you tell me a little about yourself?`
    : `Good morning. I'm ${name}, and I'll be running this interview for the ${role} position. Let's begin. Please give me a short introduction about yourself.`;
}

const CORE: Record<InterviewType, (c: SessionConfig) => Question[]> = {
  screening: (c) => [
    { phase: "warmup", text: `What made you apply for the ${c.role || "this"} role?` },
    {
      phase: "core",
      text: "Which part of your experience fits this position best? Walk me through one example.",
      probe: true,
    },
    {
      phase: "core",
      text: "Imagine it's one year from now. What would you like to have achieved in this role?",
      probe: true,
    },
  ],
  behavioral: () => [
    { phase: "warmup", text: "What kind of project or work have you enjoyed the most so far?" },
    {
      phase: "core",
      text: "Tell me about a time you disagreed with a teammate or a manager. What happened?",
      probe: true,
    },
    {
      phase: "core",
      text: "Tell me about a project that did not go as planned. What did you do about it?",
      probe: true,
    },
    {
      phase: "core",
      text: "Describe a time you took the initiative on something outside your assigned tasks.",
      probe: true,
    },
  ],
  technical: () => [],
  final: () => [],
};

export function buildPlan(c: SessionConfig, interviewerName: string): Question[] {
  return [
    { phase: "intro", text: opener(c, interviewerName) },
    ...CORE[c.type](c),
    {
      phase: "candidate",
      text:
        c.persona === "friendly"
          ? "That's all from my side. Do you have any questions for me?"
          : "Those are my questions. What would you like to ask me?",
    },
  ];
}

export const CLOSING: Record<Persona, string> = {
  friendly:
    "Thank you for your time today, I enjoyed our conversation. I'm putting your report together now, and you'll see it in a moment.",
  firm: "Thank you. That concludes the interview. Your report is being prepared now.",
};

const FILLERS = /\b(um+|uh+|erm|like|you know|basically|actually)\b/gi;

export function countWords(text: string): number {
  return text.trim() ? text.trim().split(/\s+/).length : 0;
}

export function countFillers(text: string): number {
  return (text.match(FILLERS) ?? []).length;
}

/** Follow-up satu kali bila jawaban inti terlalu pendek atau tanpa hasil. Mengembalikan null bila cukup. */
export function followUp(q: Question, answer: string, type: InterviewType, persona: Persona): string | null {
  if (!q.probe) return null;
  const words = countWords(answer);
  const hasNumber = /\d|percent|%/i.test(answer);
  const saysI = /\b(I|I'm|I've|my)\b/.test(answer);
  if (words < 25) {
    return persona === "friendly"
      ? "Thanks. Could you give me a specific example, with a bit more detail about the situation?"
      : "That's quite short. Give me a specific example, please.";
  }
  if (type === "behavioral" && !saysI) {
    return "You mentioned the team a lot. What did you personally do?";
  }
  if (type === "behavioral" && !hasNumber) {
    return persona === "friendly"
      ? "And how did it turn out? If you have any numbers, I'd love to hear them."
      : "What was the result? Give me a number if you have one.";
  }
  return null;
}

const ACKS: Record<Persona, string[]> = {
  friendly: ["Thanks for sharing that.", "That's helpful, thank you.", "I see, thank you."],
  firm: ["Noted.", "Okay.", "Understood."],
};

export function acknowledge(persona: Persona, i: number): string {
  const list = ACKS[persona];
  return list[i % list.length];
}

export function answerCandidateQuestion(persona: Persona): string {
  return persona === "friendly"
    ? "Good question. The team will share the specific details in the next stage. In general, people in this role work closely with their manager and get regular feedback in the first few months."
    : "The hiring team will cover the specifics in the next stage. In short, you would get clear goals for the first three months and a regular check-in with your manager.";
}
