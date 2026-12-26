// Satu-satunya pintu ke backend (K-41). Alur interview dan penilaian ada di server, web hanya menampilkannya.
import type { AnswerInput, Exchange, Report, ReportState, Session, SessionInput, SpeechClip, Turn, VoiceServices } from "./types";

/** offline: server tidak terjangkau atau terlalu lama. Aman dicoba lagi. */
export type ApiErrorKind = "offline" | "notFound" | "conflict" | "invalid" | "server";

export class ApiError extends Error {
  constructor(readonly kind: ApiErrorKind, detail = "") {
    super(detail || kind);
    this.name = "ApiError";
  }
}

export const errorKind = (e: unknown): ApiErrorKind => (e instanceof ApiError ? e.kind : "server");

const ROOT = "/api/v1";
const BASE = `${ROOT}/sessions`;
const DEFAULT_TIMEOUT = 12_000;

/** Potongan emoji (misalnya terpotong batas panjang kolom) bukan teks yang sah dan ditolak server. */
const clean = (s: string) => s.replace(/\p{Surrogate}/gu, "").trim();

async function call(method: string, path: string, body?: unknown, timeout = DEFAULT_TIMEOUT, base = BASE): Promise<Response> {
  let res: Response;
  try {
    res = await fetch(base + path, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(timeout),
    });
  } catch {
    throw new ApiError("offline");
  }
  if (res.ok) return res;
  const json = res.headers.get("content-type")?.includes("json") ?? false;
  // Proxy menjawab 5xx tanpa JSON saat server API mati.
  if (res.status >= 502 || (res.status === 500 && !json)) throw new ApiError("offline");
  if (res.status === 404) throw new ApiError("notFound");
  if (res.status === 409) throw new ApiError("conflict");
  if (res.status === 422) throw new ApiError("invalid");
  throw new ApiError("server", String(res.status));
}

const path = (id: string, rest = "") => `/${encodeURIComponent(id)}${rest}`;

export const api = {
  /** Dengan lowongan bisa butuh sekitar 15 detik, karena pertanyaannya disusun dari lowongan itu. */
  async create(input: SessionInput): Promise<Session> {
    const body = { ...input, role: clean(input.role), jd: clean(input.jd) };
    return (await call("POST", "", body, 40_000)).json();
  },
  async get(id: string): Promise<Session> {
    return (await call("GET", path(id))).json();
  },
  async transcript(id: string): Promise<Turn[]> {
    return ((await (await call("GET", path(id, "/transcript"))).json()) as { turns: Turn[] }).turns;
  },
  async start(id: string): Promise<Exchange> {
    return (await call("POST", path(id, "/start"), undefined, 20_000)).json();
  },
  async answer(id: string, input: AnswerInput): Promise<Exchange> {
    return (await call("POST", path(id, "/answer"), { ...input, text: clean(input.text) }, 25_000)).json();
  },
  /** Token sekali jalan untuk Deepgram. */
  async listen(id: string): Promise<{ url: string; token: string }> {
    return (await call("POST", path(id, "/listen"), undefined, 5000)).json();
  },
  async speech(id: string, seq: number): Promise<SpeechClip> {
    return (await call("GET", path(id, `/turns/${seq}/speech`), undefined, 7000)).json();
  },
  async voice(): Promise<VoiceServices> {
    return (await call("GET", "/voice", undefined, 5000, ROOT)).json();
  },
  async end(id: string): Promise<void> {
    await call("POST", path(id, "/end"));
  },
  async remove(id: string): Promise<void> {
    await call("DELETE", path(id));
  },
  async report(id: string): Promise<ReportState> {
    const data = await (await call("GET", path(id, "/report"))).json();
    if (data.status === "completed") return { status: "completed", report: data as Report };
    return { status: data.status };
  },
  async evaluate(id: string): Promise<void> {
    await call("POST", path(id, "/evaluate"));
  },
};

/** Jawaban yang sedang dikirim, disimpan sampai server mengonfirmasi, supaya refresh tidak menghilangkannya. */
const pendingKey = (id: string) => `ib.pending.${id}`;
export const pending = {
  read(id: string): AnswerInput | null {
    try {
      return JSON.parse(sessionStorage.getItem(pendingKey(id)) ?? "null");
    } catch {
      return null;
    }
  },
  save(id: string, a: AnswerInput) {
    try {
      sessionStorage.setItem(pendingKey(id), JSON.stringify(a));
    } catch {
      /* mode privat: hanya perlindungan refresh yang hilang */
    }
  },
  clear(id: string) {
    try {
      sessionStorage.removeItem(pendingKey(id));
    } catch {
      /* sama seperti di atas */
    }
  },
};
