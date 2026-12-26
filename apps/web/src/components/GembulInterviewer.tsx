// Gembul 3D sebagai interviewer (K-38, K-40). Semua pose adalah render dari kamera yang sama (design/hero-3d/avatar.py),
// jadi pose cukup ditumpuk dan yang aktif ditampilkan. Lip sync memilih mulut tertutup, setengah, atau terbuka di tiap frame.
import { useEffect, useRef } from "react";
import { useI18n } from "../i18n";
import type { LipSync } from "../lib/lipsync";
import type { Persona } from "../lib/types";

export type AvatarState = "idle" | "speaking" | "listening" | "thinking";

const POSES = ["rest", "listen", "think", "blink", "talk1", "talk2"] as const;
type Pose = (typeof POSES)[number];
/** Pose diam berganti dengan halus; kedipan dan mulut berganti seketika. */
const SOFT: Pose[] = ["listen", "think"];
const BLINK_MS = 130;

interface Props {
  persona: Persona;
  state: AvatarState;
  lipsync?: LipSync;
  className?: string;
}

export default function GembulInterviewer({ persona, state, lipsync, className = "" }: Props) {
  const { t } = useI18n();
  const root = useRef<HTMLDivElement>(null);
  const stateRef = useRef(state);
  stateRef.current = state;

  useEffect(() => {
    const layers = new Map<Pose, HTMLElement>();
    root.current?.querySelectorAll<HTMLElement>("[data-pose]").forEach((el) => layers.set(el.dataset.pose as Pose, el));
    let raf = 0;
    let last = "";
    let nextBlink = performance.now() + 2500;
    const loop = (now: number) => {
      const s = stateRef.current;
      let hard: Pose | null = null;
      if (s === "speaking" && lipsync) {
        const { open } = lipsync.target();
        hard = open > 0.65 ? "talk2" : open > 0.25 ? "talk1" : null;
      }
      if (now > nextBlink) {
        // Pose blink menghadap lurus, jadi hanya dipakai saat kepala juga lurus.
        if (!hard && (s === "idle" || s === "speaking")) hard = "blink";
        if (now > nextBlink + BLINK_MS) nextBlink = now + 2200 + Math.random() * 3200;
      }
      const soft: Pose | null = s === "listening" ? "listen" : s === "thinking" ? "think" : null;
      const key = `${soft}|${hard}`;
      if (key !== last) {
        last = key;
        for (const [pose, el] of layers) if (pose !== "rest") el.style.opacity = pose === soft || pose === hard ? "1" : "0";
      }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [lipsync, persona]);

  return (
    <div ref={root} className={`relative overflow-hidden ${className}`} data-testid="avatar-gembul" data-state={state} role="img" aria-label={t.gembul.alt}>
      {POSES.map((pose) => (
        <img
          key={pose}
          data-pose={pose}
          src={`/hero/avatar/${persona}-${pose}.webp`}
          alt=""
          draggable={false}
          className="absolute inset-0 h-full w-full select-none object-cover"
          style={{ opacity: pose === "rest" ? 1 : 0, transition: SOFT.includes(pose) ? "opacity 260ms ease-out" : undefined }}
        />
      ))}
    </div>
  );
}

/** Potret kecil untuk wizard, dipotong dari render yang sama. */
export function GembulPortrait({ className = "", ...props }: Props) {
  return (
    <div className={`overflow-hidden ${className}`}>
      <GembulInterviewer {...props} className="h-full w-full origin-[50%_46%] scale-[2.1]" />
    </div>
  );
}
