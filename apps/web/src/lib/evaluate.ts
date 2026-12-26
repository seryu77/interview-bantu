// Evaluator DEMO berbasis aturan sederhana, hanya agar laporan bisa ditampilkan tanpa backend.
// Evaluator sungguhan (Gemini, lalu model fine-tune) akan memakai rubrik di packages/rubric.
// Rumus skor sesi sama dengan docs/04 bagian 5.
import { countFillers, countWords } from "./script";
import type { InterviewType, SessionRecord, Turn } from "./types";

export type DimId = "A1" | "A2" | "A3" | "A6" | "A7" | "A8" | "A9" | "D1" | "D2" | "D4";

// Bobot diambil dari packages/rubric/rubric.v1.yaml (subset yang bisa diperkirakan dari teks).
const WEIGHTS: Record<"screening" | "behavioral", Partial<Record<DimId, number>>> = {
  screening: { A1: 10, A2: 5, A3: 8, A6: 15, A7: 15, A8: 7, A9: 5, D1: 7, D2: 7, D4: 6 },
  behavioral: { A1: 8, A2: 18, A3: 18, A6: 8, A7: 3, A8: 10, A9: 12, D1: 5, D2: 4, D4: 4 },
};

export interface DimResult {
  id: DimId;
  score: number; // 1-4, kelipatan 0,5
  weight: number;
  evidence?: string;
}

export interface Report {
  score: number; // 0-100
  readiness: "low" | "growing" | "ready" | "strong";
  signal: "strongNo" | "no" | "yes" | "strongYes";
  dims: DimResult[];
  answers: number;
  totalWords: number;
  fillers: number;
  avgWords: number;
  wpm: number | null;
  strengths: DimId[];
  improve: DimId[];
}

const clamp = (n: number) => Math.max(1, Math.min(4, n));
const half = (n: number) => Math.round(n * 2) / 2;

function sentences(text: string): string[] {
  return text
    .split(/(?<=[.!?])\s+/)
    .map((s) => s.trim())
    .filter((s) => countWords(s) >= 5);
}

// Satu kalimat hanya dipakai sebagai bukti untuk satu dimensi.
function picker(answers: string[]) {
  const used = new Set<string>();
  return (re: RegExp): string | undefined => {
    for (const a of answers) {
      const hit = sentences(a).find((s) => re.test(s) && !used.has(s));
      if (hit) {
        used.add(hit);
        return hit;
      }
    }
    return undefined;
  };
}

export function evaluate(rec: SessionRecord): Report {
  const type: InterviewType = rec.config.type;
  const weights = WEIGHTS[type === "behavioral" ? "behavioral" : "screening"];
  const userTurns = rec.turns.filter((t: Turn) => t.speaker === "user");
  const answers = userTurns.map((t) => t.text);
  const all = answers.join(" ");
  const totalWords = countWords(all);
  const fillers = countFillers(all);
  const avgWords = answers.length ? totalWords / answers.length : 0;

  const voiced = userTurns.filter((t) => t.inputMode === "voice" && t.durationMs && t.durationMs > 3000);
  const voicedWords = voiced.reduce((s, t) => s + countWords(t.text), 0);
  const voicedMs = voiced.reduce((s, t) => s + (t.durationMs ?? 0), 0);
  const wpm = voicedMs > 0 ? Math.round(voicedWords / (voicedMs / 60000)) : null;

  const numbers = (all.match(/\b\d+(\.\d+)?\b|percent|%/gi) ?? []).length;
  const iCount = (all.match(/\bI\b|\bI'm\b|\bI've\b|\bmy\b/g) ?? []).length;
  const weCount = (all.match(/\bwe\b|\bour\b|\bteam\b/gi) ?? []).length;
  const starHits = [
    /\b(when|during|at the time|last (year|semester|month))\b/i,
    /\b(my (task|job|role|goal)|I needed to|I was responsible)\b/i,
    /\b(I (decided|organized|built|wrote|talked|created|led|proposed|set up|asked))\b/i,
    /\b(result|so we|in the end|increased|reduced|improved|saved|grew)\b/i,
  ].filter((re) => re.test(all)).length;
  const reflect = /\b(learned|next time|I would|differently|lesson|realized)\b/i.test(all);
  const motive = /\b(because|interested|excited|passion|enjoy|want to|motivat)\w*/i.test(all);
  const fillerRate = totalWords ? (fillers / totalWords) * 100 : 0;

  const raw: Record<DimId, number> = {
    A1: avgWords >= 40 ? 3.5 : avgWords >= 20 ? 2.5 : 1.5,
    A2: 1 + starHits * 0.75,
    A3: numbers >= 3 ? 4 : numbers >= 1 ? 3 : avgWords > 40 ? 2 : 1.5,
    A6: rec.config.role && all.toLowerCase().includes((rec.config.role.split(/\s+/)[0] ?? "x").toLowerCase()) ? 3 : 2.5,
    A7: motive ? 3 : 2,
    A8: reflect ? 3.5 : 2,
    A9: weCount > 0 && iCount > 0 ? 3 : weCount > 0 ? 2.5 : 2,
    D1: avgWords >= 30 && avgWords <= 180 ? 3 : 2,
    D2: fillerRate < 2 ? 4 : fillerRate < 4 ? 3 : fillerRate < 8 ? 2 : 1,
    D4: avgWords >= 40 && avgWords <= 250 ? 3.5 : avgWords >= 20 ? 2.5 : 1.5,
  };

  const pick = picker(answers);
  const evidence: Partial<Record<DimId, string | undefined>> = {
    A2: pick(/\b(I (decided|organized|built|wrote|talked|created|led|proposed|set up|asked))\b/i),
    A3: pick(/\d|percent|%/i),
    A7: pick(/\b(because|interested|excited|enjoy|want to)\b/i),
    A8: pick(/\b(learned|next time|I would|differently|lesson|realized)\b/i),
    A9: pick(/\b(we|team|together)\b/i),
    A1: pick(/\w/),
  };

  const dims: DimResult[] = (Object.keys(weights) as DimId[]).map((id) => ({
    id,
    weight: weights[id] ?? 0,
    score: answers.length ? half(clamp(raw[id])) : 1,
    evidence: evidence[id],
  }));

  const sumW = dims.reduce((s, d) => s + d.weight, 0);
  const score = answers.length
    ? Math.round((dims.reduce((s, d) => s + (d.weight * (d.score - 1)) / 3, 0) / sumW) * 100)
    : 0;
  const readiness = score >= 80 ? "strong" : score >= 60 ? "ready" : score >= 40 ? "growing" : "low";
  const mainLow = dims.some((d) => d.weight >= 10 && d.score <= 1);
  const signal = mainLow
    ? score >= 40
      ? "no"
      : "strongNo"
    : score >= 80
      ? "strongYes"
      : score >= 60
        ? "yes"
        : score >= 40
          ? "no"
          : "strongNo";

  const sorted = [...dims].sort((a, b) => b.score - a.score || b.weight - a.weight);
  return {
    score,
    readiness,
    signal,
    dims,
    answers: answers.length,
    totalWords,
    fillers,
    avgWords: Math.round(avgWords),
    wpm,
    strengths: sorted.filter((d) => d.score >= 3).slice(0, 2).map((d) => d.id),
    improve: [...sorted].reverse().filter((d) => d.score < 3).slice(0, 2).map((d) => d.id),
  };
}
