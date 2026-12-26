// Pembuka landing dari sudut pandang kandidat: pintu tersorot lampu, masuk, duduk, lalu kursi HR berputar.
// Gambarnya dirender dari design/hero-3d. Pintu adalah layar muat: film baru diputar setelah semua aset siap.
import { RotateCcw, SkipForward } from "lucide-react";
import { motion, useReducedMotion } from "motion/react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useI18n } from "../i18n";

type Stage = "door" | "film" | "seated";

const SEEN = "ib.intro";
/** Lampu sorot sempat menyala dan terlihat, walau aset sudah ada di cache. */
const MIN_DOOR_MS = 1500;
/** Koneksi lambat tidak boleh menahan orang di depan pintu. */
const MAX_DOOR_MS = 20000;
/** Judul mulai muncul saat Gembul sudah menghadap kamera. */
const TEXT_AT = 7.7;

function seen(): boolean {
  try {
    return sessionStorage.getItem(SEEN) === "1";
  } catch {
    return false;
  }
}
function markSeen() {
  try {
    sessionStorage.setItem(SEEN, "1");
  } catch {
    /* mode privat: film diputar lagi di kunjungan berikutnya */
  }
}

const portraitNow = () => window.matchMedia("(max-aspect-ratio: 4/5)").matches;
const saveData = () => (navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData === true;

async function download(url: string, signal: AbortSignal, onProgress: (p: number) => void): Promise<string> {
  const res = await fetch(url, { signal });
  if (!res.ok || !res.body) throw new Error(`film ${res.status}`);
  const total = Number(res.headers.get("content-length")) || 0;
  const reader = res.body.getReader();
  const chunks: BlobPart[] = [];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    got += value.length;
    if (total) onProgress(Math.min(got / total, 1));
  }
  return URL.createObjectURL(new Blob(chunks, { type: "video/mp4" }));
}

export default function HeroFilm({ children }: { children: ReactNode }) {
  const { t } = useI18n();
  const reduce = useReducedMotion();
  const [stage, setStage] = useState<Stage>(() => (seen() || reduce || saveData() ? "seated" : "door"));
  const [shape] = useState(() => (portraitNow() ? "portrait" : "wide"));
  const [src, setSrc] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [textIn, setTextIn] = useState(stage === "seated");
  const video = useRef<HTMLVideoElement>(null);

  const sit = () => {
    markSeen();
    setTextIn(true);
    setStage("seated");
  };

  useEffect(() => {
    if (stage !== "door") return;
    const ctl = new AbortController();
    const began = performance.now();
    const giveUp = window.setTimeout(() => {
      ctl.abort();
      sit();
    }, MAX_DOOR_MS);
    const still = new Image();
    still.src = `/hero/seat-${shape}.webp`;
    Promise.all([src ?? download(`/hero/film-${shape}.mp4`, ctl.signal, setProgress), still.decode().catch(() => undefined), document.fonts.ready])
      .then(async ([url]) => {
        const rest = MIN_DOOR_MS - (performance.now() - began);
        if (rest > 0) await new Promise((r) => setTimeout(r, rest));
        if (ctl.signal.aborted) return;
        clearTimeout(giveUp);
        setSrc(url);
        setStage("film");
      })
      .catch(() => {
        if (!ctl.signal.aborted) sit();
      });
    return () => {
      ctl.abort();
      clearTimeout(giveUp);
    };
    // Hanya saat tahap berubah; src dan shape sudah tetap ketika tahap "door" dimulai.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stage]);

  useEffect(() => {
    if (stage !== "film") return;
    const v = video.current;
    if (!v) return;
    v.currentTime = 0;
    v.play().catch(sit);
  }, [stage]);

  const replay = () => {
    setTextIn(false);
    setStage(src ? "film" : "door");
  };

  const cover = "absolute inset-0 h-full w-full object-cover object-[68%_50%]";
  return (
    <section className="dark-room relative h-svh min-h-[620px] overflow-hidden bg-[#050706] text-room-text" data-testid="hero" data-stage={stage}>
      <img src={`/hero/seat-${shape}.webp`} alt={t.hero.sceneAlt} className={`${cover} ${stage === "seated" ? "" : "invisible"}`} draggable={false} />
      {/* Tetap terpasang di balik film sampai film selesai, supaya tidak ada kedipan hitam saat berganti. */}
      {stage !== "seated" && (
        <motion.img
          src={`/hero/door-${shape}.webp`}
          alt=""
          className={cover}
          // Lampu sorot menyala: berkedip sekali, lalu stabil.
          initial={{ opacity: 0 }}
          animate={{ opacity: [0, 0.55, 0.12, 0.8, 1] }}
          transition={{ duration: 1.1, times: [0, 0.12, 0.22, 0.45, 1] }}
          draggable={false}
        />
      )}
      {src && (
        <video
          ref={video}
          src={src}
          muted
          playsInline
          preload="auto"
          aria-hidden="true"
          className={`${cover} ${stage === "film" ? "opacity-100" : "pointer-events-none opacity-0"}`}
          style={{ transition: stage === "seated" ? "opacity 500ms" : "none" }}
          onTimeUpdate={(e) => {
            if (stage === "film" && e.currentTarget.currentTime >= TEXT_AT) setTextIn(true);
          }}
          onEnded={sit}
          onError={sit}
        />
      )}

      <div className="hero-shade pointer-events-none absolute inset-0" style={{ opacity: textIn ? 1 : 0, transition: "opacity 900ms" }} aria-hidden="true" />

      <motion.div
        className="container-page absolute inset-0 flex flex-col pb-7 pt-24 landscape:justify-start sm:pt-28 lg:pt-[17vh]"
        inert={!textIn}
        initial={false}
        animate={{ opacity: textIn ? 1 : 0, y: textIn ? 0 : 14 }}
        transition={{ duration: textIn ? 0.8 : 0, ease: [0.22, 1, 0.36, 1] }}
      >
        {children}
      </motion.div>

      {stage !== "seated" && (
        <div className="absolute inset-x-0 bottom-0 flex items-end justify-between gap-6 p-5 sm:p-8">
          <div className="w-48" role="status">
            {stage === "door" && (
              <>
                <p className="text-room-muted">{t.hero.loading}</p>
                <div className="mt-2 h-0.5 bg-white/15">
                  <div className="h-full origin-left bg-lime" style={{ transform: `scaleX(${progress})`, transition: "transform 200ms" }} />
                </div>
              </>
            )}
          </div>
          <button type="button" onClick={sit} className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-black/45 px-4 font-medium hover:bg-black/70" data-testid="intro-skip">
            {t.hero.skip} <SkipForward className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      )}
      {stage === "seated" && !reduce && (
        <button
          type="button"
          onClick={replay}
          aria-label={t.hero.replay}
          title={t.hero.replay}
          className="absolute bottom-6 right-6 hidden h-11 w-11 items-center justify-center rounded-lg bg-black/40 hover:bg-black/70 sm:inline-flex"
          data-testid="intro-replay"
        >
          <RotateCcw className="h-4 w-4" aria-hidden="true" />
        </button>
      )}
    </section>
  );
}
