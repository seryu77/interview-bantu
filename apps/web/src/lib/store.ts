import type { SessionConfig, SessionRecord, Turn } from "./types";

// Hanya teks yang disimpan, di perangkat user. Audio dan video tidak pernah disimpan (CLAUDE.md, K-14).
const KEY = "ib.sessions.v1";

function readAll(): Record<string, SessionRecord> {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? "{}");
  } catch {
    return {};
  }
}

function writeAll(all: Record<string, SessionRecord>) {
  localStorage.setItem(KEY, JSON.stringify(all));
}

export function newId(): string {
  const rand = Math.random().toString(36).slice(2, 8);
  return `s-${Date.now().toString(36)}-${rand}`;
}

export function createSession(config: SessionConfig): SessionRecord {
  const all = readAll();
  const record: SessionRecord = { config, turns: [] };
  all[config.id] = record;
  writeAll(all);
  return record;
}

export function getSession(id: string): SessionRecord | undefined {
  return readAll()[id];
}

export function appendTurn(id: string, turn: Turn) {
  const all = readAll();
  const rec = all[id];
  if (!rec) return;
  rec.turns.push(turn);
  writeAll(all);
}

export function endSession(id: string, early: boolean) {
  const all = readAll();
  const rec = all[id];
  if (!rec) return;
  rec.endedAt = Date.now();
  rec.endedEarly = early;
  writeAll(all);
}

export function deleteSession(id: string) {
  const all = readAll();
  delete all[id];
  writeAll(all);
}
