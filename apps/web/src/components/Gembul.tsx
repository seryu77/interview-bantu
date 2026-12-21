// Gembul, maskot InterviewBantu (K-38). Gambar dari design/mascot/gembul (dibuat oleh build.py).
// Animasi: melayang pelan saat diam, "pop" saat ekspresi berganti, goyang saat di-hover.
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import bangga from "../assets/gembul/bangga.svg";
import cv from "../assets/gembul/cv.svg";
import kaget from "../assets/gembul/kaget.svg";
import lesu from "../assets/gembul/lesu.svg";
import melambai from "../assets/gembul/melambai.svg";
import mic from "../assets/gembul/mic.svg";
import mikir from "../assets/gembul/mikir.svg";
import papan from "../assets/gembul/papan.svg";
import santai from "../assets/gembul/santai.svg";
import semangat from "../assets/gembul/semangat.svg";
import { useI18n } from "../i18n";

const ART = { santai, semangat, mikir, kaget, bangga, lesu, melambai, mic, cv, papan };
export type GembulMood = keyof typeof ART;

interface Props {
  mood?: GembulMood;
  size?: number;
  bubble?: string;
  bubbleSide?: "left" | "right" | "top";
  className?: string;
  float?: boolean;
  testId?: string;
}

export default function Gembul({ mood = "santai", size = 160, bubble, bubbleSide = "right", className = "", float = true, testId = "gembul" }: Props) {
  const { t } = useI18n();
  const reduce = useReducedMotion();

  const bubblePos =
    bubbleSide === "left"
      ? "right-[88%] top-[2%]"
      : bubbleSide === "top"
        ? "bottom-[92%] left-1/2"
        : "left-[88%] top-[2%]";

  return (
    <div className={`${/\babsolute\b/.test(className) ? "" : "relative"} inline-block shrink-0 ${className}`} style={{ width: size, height: size }} data-testid={testId} data-mood={mood}>
      <motion.div
        className="h-full w-full"
        animate={float && !reduce ? { y: [0, -6, 0], scaleY: [1, 0.985, 1] } : undefined}
        transition={{ duration: 2.8, repeat: Infinity, ease: "easeInOut" }}
        whileHover={reduce ? undefined : { rotate: [0, -4, 4, -2, 0], transition: { duration: 0.6 } }}
        style={{ transformOrigin: "50% 90%" }}
      >
        <AnimatePresence mode="popLayout" initial={false}>
          <motion.img
            key={mood}
            src={ART[mood]}
            alt={t.gembul.alt}
            width={size}
            height={size}
            draggable={false}
            className="h-full w-full select-none"
            initial={{ opacity: 0, scale: 0.82, y: 8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.9, transition: { duration: 0.12 } }}
            transition={{ type: "spring", stiffness: 420, damping: 18 }}
          />
        </AnimatePresence>
      </motion.div>
      <AnimatePresence>
        {bubble && (
          <motion.p
            key={bubble}
            initial={{ opacity: 0, scale: 0.8, y: 6 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, transition: { duration: 0.1 } }}
            transition={{ type: "spring", stiffness: 380, damping: 22, delay: 0.15 }}
            className={`pointer-events-none absolute z-10 w-max max-w-[220px] rounded-2xl border-2 border-ink bg-white px-3.5 py-2 text-sm font-bold leading-snug text-ink shadow-[0_4px_0_#15132b] ${bubblePos}`}
            style={bubbleSide === "top" ? { x: "-50%" } : undefined}
            data-testid={`${testId}-bubble`}
          >
            {bubble}
          </motion.p>
        )}
      </AnimatePresence>
    </div>
  );
}
