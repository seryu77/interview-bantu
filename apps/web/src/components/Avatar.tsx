// Avatar interviewer berbentuk ilustrasi SVG. Mulut digerakkan LipSync setiap frame,
// gerak idle (napas, kedip, lirik mata, anggukan) memakai GSAP.
import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { useEffect, useId, useRef } from "react";
import type { InterviewerId } from "../lib/catalog";
import { LipSync, SHAPES, type MouthShape } from "../lib/lipsync";

export type AvatarState = "idle" | "speaking" | "listening" | "thinking";

interface Props {
  who: InterviewerId;
  state: AvatarState;
  lipsync?: LipSync;
  smile?: number; // 0 netral, 1 tersenyum
  className?: string;
  title?: string;
}

const LOOKS = {
  bella: {
    skin: "#f1c19c",
    skinShade: "#dea47f",
    hair: "#2e1f1b",
    hairHi: "#4a332c",
    suit: "#1f2a5c",
    suitShade: "#18214b",
    shirt: "#f6f2ea",
    iris: "#4a2f22",
    lip: "#c45a66",
    accent: "#ffc93c",
  },
  brian: {
    skin: "#c98d68",
    skinShade: "#b37854",
    hair: "#1d1712",
    hairHi: "#33281f",
    suit: "#3a4150",
    suitShade: "#2e3440",
    shirt: "#dfe8f7",
    iris: "#2b1d14",
    lip: "#9e5547",
    accent: "#3a55f5",
  },
} as const;

const CX = 200;
const CY = 247;

function mouthD(m: MouthShape, smile: number) {
  const halfW = 13 + m.wide * 11;
  const h = 1.2 + m.open * 17;
  const corner = CY - 1.5 - smile * 3 + m.open * 2;
  const up = CY - h * 0.42 - 1.5;
  const low = CY + h + 1 + smile * 2 * (1 - m.open);
  return `M ${CX - halfW} ${corner} C ${CX - halfW * 0.45} ${up}, ${CX + halfW * 0.45} ${up}, ${CX + halfW} ${corner} C ${CX + halfW * 0.5} ${low}, ${CX - halfW * 0.5} ${low}, ${CX - halfW} ${corner} Z`;
}

export default function Avatar({ who, state, lipsync, smile = 0.6, className, title }: Props) {
  const c = LOOKS[who];
  const uid = useId().replace(/:/g, "");
  const root = useRef<SVGSVGElement>(null);
  const mouth = useRef<SVGPathElement>(null);
  const clip = useRef<SVGPathElement>(null);
  const tongue = useRef<SVGEllipseElement>(null);
  const bob = useRef<SVGGElement>(null);
  const stateRef = useRef(state);
  stateRef.current = state;

  // Mulut: interpolasi ke target viseme setiap frame, tanpa render ulang React.
  useEffect(() => {
    let raf = 0;
    const cur: MouthShape = { ...SHAPES.rest };
    const loop = () => {
      const target = stateRef.current === "speaking" && lipsync ? lipsync.target() : SHAPES.rest;
      cur.open += (target.open - cur.open) * 0.38;
      cur.wide += (target.wide - cur.wide) * 0.3;
      const d = mouthD(cur, smile);
      mouth.current?.setAttribute("d", d);
      clip.current?.setAttribute("d", d);
      if (tongue.current) {
        tongue.current.setAttribute("cy", String(CY + 4 + cur.open * 11));
        tongue.current.setAttribute("ry", String(1 + cur.open * 6));
      }
      if (bob.current) bob.current.setAttribute("transform", `translate(0 ${(cur.open * 1.6).toFixed(2)})`);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [lipsync, smile]);

  // Gerak idle: napas, kedip acak, lirik mata.
  useGSAP(
    () => {
      const mm = gsap.matchMedia();
      mm.add("(prefers-reduced-motion: no-preference)", () => {
        gsap.to(".av-body", { scaleY: 1.012, duration: 2.6, yoyo: true, repeat: -1, ease: "sine.inOut", svgOrigin: "200 420" });
        gsap.to(".av-head", { rotation: 1.2, y: -1.5, duration: 3.4, yoyo: true, repeat: -1, ease: "sine.inOut", svgOrigin: "200 300" });
        let blinkCall: gsap.core.Tween;
        const blink = () => {
          gsap.to(".av-eye", { scaleY: 0.08, duration: 0.07, yoyo: true, repeat: 1, ease: "power1.in", transformOrigin: "50% 50%" });
          blinkCall = gsap.delayedCall(gsap.utils.random(2.2, 5.5), blink);
        };
        blinkCall = gsap.delayedCall(1.5, blink);
        let lookCall: gsap.core.Tween;
        const look = () => {
          if (stateRef.current !== "thinking") {
            gsap.to(".av-iris", { x: gsap.utils.random(-2.5, 2.5), y: gsap.utils.random(-1, 1.2), duration: 0.18, ease: "power2.out" });
          }
          lookCall = gsap.delayedCall(gsap.utils.random(1.4, 3.6), look);
        };
        lookCall = gsap.delayedCall(2, look);
        return () => {
          blinkCall?.kill();
          lookCall?.kill();
        };
      });
      return () => mm.revert();
    },
    { scope: root },
  );

  // Reaksi per state: miring saat mendengar, mata ke atas saat berpikir.
  useGSAP(
    () => {
      const tilt = state === "listening" ? -3 : state === "thinking" ? 2 : 0;
      gsap.to(".av-tilt", { rotation: tilt, duration: 0.6, ease: "power3.out", svgOrigin: "200 300" });
      if (state === "thinking") gsap.to(".av-iris", { x: -3, y: -3, duration: 0.3, ease: "power2.out" });
      else gsap.to(".av-iris", { x: 0, y: 0, duration: 0.3 });
      gsap.to(".av-brow", { y: state === "listening" ? -2.5 : state === "thinking" ? -1.5 : 0, duration: 0.4 });
    },
    { scope: root, dependencies: [state] },
  );

  const isBella = who === "bella";

  return (
    <svg
      ref={root}
      viewBox="0 0 400 420"
      className={className}
      role="img"
      aria-label={title ?? (isBella ? "Avatar Bella" : "Avatar Brian")}
      data-testid={`avatar-${who}`}
      data-state={state}
    >
      <defs>
        <clipPath id={`mouth-${uid}`}>
          <path ref={clip} d={mouthD(SHAPES.rest, smile)} />
        </clipPath>
        <linearGradient id={`suit-${uid}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={c.suit} />
          <stop offset="1" stopColor={c.suitShade} />
        </linearGradient>
      </defs>

      <g className="av-body">
        {isBella && (
          <path d="M122 170 C108 240 104 300 118 338 L282 338 C296 300 292 240 278 170 Z" fill={c.hair} />
        )}
        <path d="M30 420 C40 336 112 302 200 302 C288 302 360 336 370 420 Z" fill={`url(#suit-${uid})`} />
        <path d="M166 304 L200 372 L234 304 Z" fill={c.shirt} />
        {isBella ? (
          <>
            <path d="M150 306 L200 372 L176 302 Z" fill={c.suitShade} opacity="0.55" />
            <path d="M250 306 L200 372 L224 302 Z" fill={c.suitShade} opacity="0.55" />
            <circle cx="200" cy="318" r="4" fill={c.accent} />
          </>
        ) : (
          <>
            <path d="M193 306 L207 306 L211 318 L204 376 L196 376 L189 318 Z" fill={c.accent} />
            <path d="M150 306 L198 360 L178 302 Z" fill={c.suitShade} />
            <path d="M250 306 L202 360 L222 302 Z" fill={c.suitShade} />
          </>
        )}
        <path d="M178 258 L222 258 L224 306 C214 316 186 316 176 306 Z" fill={c.skinShade} />
      </g>

      <g className="av-tilt">
        <g className="av-head">
          <g ref={bob}>
            <ellipse cx="129" cy="200" rx="11" ry="17" fill={c.skinShade} />
            <ellipse cx="271" cy="200" rx="11" ry="17" fill={c.skinShade} />
            {isBella && (
              <>
                <circle cx="129" cy="222" r="4.5" fill={c.accent} />
                <circle cx="271" cy="222" r="4.5" fill={c.accent} />
              </>
            )}
            <ellipse cx="200" cy="192" rx="72" ry="86" fill={c.skin} />
            <ellipse cx="160" cy="226" rx="13" ry="8" fill="#ff8a7a" opacity={isBella ? 0.28 : 0.12} />
            <ellipse cx="240" cy="226" rx="13" ry="8" fill="#ff8a7a" opacity={isBella ? 0.28 : 0.12} />
            {!isBella && <path d="M146 230 C160 284 240 284 254 230 C248 262 226 278 200 278 C174 278 152 262 146 230 Z" fill={c.hair} opacity="0.13" />}

            {isBella ? (
              <>
                <path d="M126 186 C118 112 160 88 206 92 C256 96 286 128 276 190 C266 150 238 126 202 128 C168 130 140 150 126 186 Z" fill={c.hair} />
                <path d="M126 180 C114 240 118 292 132 326 L148 324 C136 276 136 224 144 184 Z" fill={c.hair} />
                <path d="M276 180 C288 240 284 292 270 326 L254 324 C266 276 266 224 258 184 Z" fill={c.hair} />
                <path d="M170 104 C196 96 232 104 252 124" stroke={c.hairHi} strokeWidth="5" fill="none" strokeLinecap="round" />
              </>
            ) : (
              <>
                <path d="M130 176 C124 118 160 96 204 96 C250 96 280 122 272 176 C266 150 252 136 236 132 C214 140 178 142 158 132 C144 140 134 156 130 176 Z" fill={c.hair} />
                <path d="M164 118 C190 108 226 110 246 122" stroke={c.hairHi} strokeWidth="4" fill="none" strokeLinecap="round" />
              </>
            )}

            <g className="av-brow">
              <path d="M156 164 C164 158 178 157 188 161" stroke={c.hair} strokeWidth={isBella ? 4 : 6} strokeLinecap="round" fill="none" />
              <path d="M212 161 C222 157 236 158 244 164" stroke={c.hair} strokeWidth={isBella ? 4 : 6} strokeLinecap="round" fill="none" />
            </g>

            {[172, 228].map((x) => (
              <g key={x} className="av-eye">
                <ellipse cx={x} cy="188" rx="11.5" ry="7.5" fill="#fff" />
                <g className="av-iris">
                  <circle cx={x} cy="188" r="5.8" fill={c.iris} />
                  <circle cx={x} cy="188" r="2.6" fill="#120c0a" />
                  <circle cx={x + 2} cy="186" r="1.5" fill="#fff" />
                </g>
                <path
                  d={`M ${x - 12.5} 187 C ${x - 6} 179, ${x + 6} 179, ${x + 12.5} 187`}
                  stroke={c.hair}
                  strokeWidth={isBella ? 2.6 : 2}
                  fill="none"
                  strokeLinecap="round"
                />
              </g>
            ))}

            <path d="M201 196 C197 212 194 220 199 224 C203 226 207 225 209 222" stroke={c.skinShade} strokeWidth="3" fill="none" strokeLinecap="round" />

            <g clipPath={`url(#mouth-${uid})`}>
              <rect x="170" y="220" width="60" height="60" fill="#4a1820" />
              <rect x="176" y={CY - 12} width="48" height="8.5" rx="2" fill="#fbf7f1" />
              <ellipse ref={tongue} cx={CX} cy={CY + 4} rx="12" ry="1" fill="#d66f78" />
            </g>
            <path ref={mouth} d={mouthD(SHAPES.rest, smile)} fill="none" stroke={c.lip} strokeWidth="3.2" strokeLinejoin="round" />
          </g>
        </g>
      </g>
    </svg>
  );
}
