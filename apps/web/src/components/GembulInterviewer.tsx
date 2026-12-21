// Gembul berjas sebagai interviewer di ruang interview (K-38).
// Lip sync: gambar mulut terbuka ditumpuk di atas pose dasar, opacity diatur setiap frame dari LipSync,
// jadi hanya mulut yang terlihat bergerak. Saat berpikir, Gembul berpindah ke pose membaca tablet.
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useEffect, useRef } from "react";
import ramahMulut from "../assets/gembul/pro-ramah-mulut.svg";
import ramahTablet from "../assets/gembul/pro-ramah-tablet.svg";
import ramah from "../assets/gembul/pro-ramah.svg";
import tegasMulut from "../assets/gembul/pro-tegas-mulut.svg";
import tegasTablet from "../assets/gembul/pro-tablet.svg";
import tegas from "../assets/gembul/pro-tegas.svg";
import { useI18n } from "../i18n";
import type { LipSync } from "../lib/lipsync";
import type { Persona } from "../lib/types";
import type { AvatarState } from "./Avatar";

const ART: Record<Persona, { base: string; mouth: string; tablet: string }> = {
  friendly: { base: ramah, mouth: ramahMulut, tablet: ramahTablet },
  firm: { base: tegas, mouth: tegasMulut, tablet: tegasTablet },
};

interface Props {
  persona: Persona;
  state: AvatarState;
  lipsync?: LipSync;
  className?: string;
}

export default function GembulInterviewer({ persona, state, lipsync, className = "" }: Props) {
  const { t } = useI18n();
  const reduce = useReducedMotion();
  const mouth = useRef<HTMLImageElement>(null);
  const stateRef = useRef(state);
  stateRef.current = state;
  const art = ART[persona];

  useEffect(() => {
    let raf = 0;
    const loop = () => {
      const open = stateRef.current === "speaking" && lipsync ? lipsync.target().open : 0;
      if (mouth.current) mouth.current.style.opacity = open > 0.3 ? "1" : "0";
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [lipsync]);

  const thinking = state === "thinking";
  const tilt = state === "listening" ? -2.5 : 0;

  return (
    <div className={`relative aspect-square ${className}`} data-testid="avatar-gembul" data-state={state} role="img" aria-label={t.gembul.alt}>
      <motion.div
        className="absolute inset-0"
        style={{ transformOrigin: "50% 92%" }}
        animate={reduce ? { rotate: tilt } : { rotate: tilt, y: [0, -5, 0], scaleY: [1, 0.99, 1] }}
        transition={{ rotate: { type: "spring", stiffness: 120, damping: 14 }, y: { duration: 3, repeat: Infinity, ease: "easeInOut" }, scaleY: { duration: 3, repeat: Infinity, ease: "easeInOut" } }}
      >
        <AnimatePresence initial={false} mode="popLayout">
          <motion.div
            key={thinking ? "tablet" : "base"}
            className="absolute inset-0"
            initial={{ opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, transition: { duration: 0.12 } }}
            transition={{ type: "spring", stiffness: 380, damping: 26 }}
          >
            <img src={thinking ? art.tablet : art.base} alt="" className="h-full w-full select-none" draggable={false} />
            {!thinking && (
              <img ref={mouth} src={art.mouth} alt="" className="absolute inset-0 h-full w-full select-none" style={{ opacity: 0 }} draggable={false} />
            )}
          </motion.div>
        </AnimatePresence>
      </motion.div>
    </div>
  );
}
