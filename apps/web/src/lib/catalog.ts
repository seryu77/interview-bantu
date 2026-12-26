import type { InterviewType } from "./types";

export type InterviewerId = "bella" | "brian";

export interface InterviewTypeInfo {
  id: InterviewType;
  minutes: number;
  available: boolean;
  interviewer: InterviewerId;
}

// Suara per tipe mengikuti K-34. Tipe yang tersedia mengikuti lingkup hackathon (K-36).
export const INTERVIEW_TYPES: InterviewTypeInfo[] = [
  { id: "screening", minutes: 15, available: true, interviewer: "bella" },
  { id: "behavioral", minutes: 25, available: true, interviewer: "bella" },
  { id: "technical", minutes: 30, available: false, interviewer: "bella" },
  { id: "final", minutes: 30, available: false, interviewer: "brian" },
];

/** Untuk nilai dari luar, misalnya ?tipe= di alamat. */
export function availableType(id: string | null): InterviewType | null {
  return INTERVIEW_TYPES.find((t) => t.id === id && t.available)?.id ?? null;
}

export function typeInfo(id: InterviewType): InterviewTypeInfo {
  return INTERVIEW_TYPES.find((t) => t.id === id) ?? INTERVIEW_TYPES[0];
}

// Tampilan interviewer adalah Gembul (K-38). Id "bella"/"brian" tetap dipakai untuk memilih suara TTS (K-34).
export const INTERVIEWERS: Record<InterviewerId, { name: string; titleKey: "titleHr" | "titleManager" }> = {
  bella: { name: "Gembul", titleKey: "titleHr" },
  brian: { name: "Gembul", titleKey: "titleManager" },
};
