// Lip sync ringan berbasis viseme dari teks. Setiap kata dipecah ke bentuk mulut per huruf,
// lalu Avatar menginterpolasi bentuk itu setiap frame. Saat audio TTS asli sudah lewat WebSocket,
// amplitudo audio bisa ditambahkan lewat setLevel() untuk membuka mulut sesuai volume.

export interface MouthShape {
  open: number; // 0 tertutup, 1 terbuka lebar
  wide: number; // 0 bulat/mengerucut, 1 melebar
}

export const SHAPES = {
  rest: { open: 0, wide: 0.55 },
  closed: { open: 0.02, wide: 0.5 },
  A: { open: 1, wide: 0.62 },
  O: { open: 0.72, wide: 0.22 },
  U: { open: 0.38, wide: 0.12 },
  E: { open: 0.5, wide: 0.9 },
  I: { open: 0.32, wide: 0.95 },
  F: { open: 0.14, wide: 0.62 },
  mid: { open: 0.45, wide: 0.58 },
} satisfies Record<string, MouthShape>;

function shapeFor(ch: string): MouthShape | null {
  const c = ch.toLowerCase();
  if ("a".includes(c)) return SHAPES.A;
  if ("o".includes(c)) return SHAPES.O;
  if ("uwq".includes(c)) return SHAPES.U;
  if ("e".includes(c)) return SHAPES.E;
  if ("iy".includes(c)) return SHAPES.I;
  if ("mbp".includes(c)) return SHAPES.closed;
  if ("fv".includes(c)) return SHAPES.F;
  if (/[a-z0-9]/.test(c)) return SHAPES.mid;
  return null;
}

interface Key {
  at: number;
  shape: MouthShape;
}

export class LipSync {
  private keys: Key[] = [];
  private level = 0;

  /** Jadwalkan bentuk mulut untuk satu kata, mulai sekarang, selama durationMs. */
  speakWord(word: string, durationMs: number, now = performance.now()) {
    const letters = [...word].map(shapeFor).filter((s): s is MouthShape => !!s);
    const merged = letters.filter((s, i) => i === 0 || s !== letters[i - 1]);
    if (!merged.length) return;
    const step = (durationMs * 0.85) / merged.length;
    this.keys = merged.map((shape, i) => ({ at: now + i * step, shape }));
    this.keys.push({ at: now + durationMs * 0.88, shape: SHAPES.rest });
  }

  setLevel(level: number) {
    this.level = level;
  }

  stop() {
    this.keys = [];
    this.level = 0;
  }

  target(now = performance.now()): MouthShape {
    let current: MouthShape = SHAPES.rest;
    for (const k of this.keys) {
      if (k.at <= now) current = k.shape;
      else break;
    }
    if (this.level > 0.02) {
      return { open: Math.max(current.open, Math.min(1, this.level * 1.6)), wide: current.wide };
    }
    return current;
  }
}
