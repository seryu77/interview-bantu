import { AnimatePresence, motion, type HTMLMotionProps } from "motion/react";
import { useEffect, useRef, type ReactNode } from "react";
import { Link, type LinkProps } from "react-router";

type Variant = "primary" | "lime" | "ghost" | "outline" | "danger";
type Size = "md" | "lg" | "sm";

const base =
  "inline-flex items-center justify-center gap-2 rounded-full font-semibold select-none disabled:opacity-45 disabled:cursor-not-allowed whitespace-nowrap";
const variants: Record<Variant, string> = {
  primary: "bg-brand text-white hover:bg-brand-deep",
  lime: "bg-lime text-ink border-2 border-ink shadow-[0_4px_0_#15132b] hover:bg-lime-deep",
  ghost: "text-ink hover:bg-ink/5",
  outline: "border-2 border-ink/15 text-ink hover:border-ink/40 bg-white",
  danger: "bg-danger text-white hover:bg-red-700",
};
const sizes: Record<Size, string> = {
  sm: "min-h-10 px-4 text-sm",
  md: "min-h-12 px-5 text-[15px]",
  lg: "min-h-14 px-7 text-base",
};

export function btnClass(variant: Variant = "primary", size: Size = "md", extra = "") {
  return `${base} ${variants[variant]} ${sizes[size]} ${extra}`;
}

const tap = { scale: 0.96 };
const hover = { y: -2 };

type ButtonProps = HTMLMotionProps<"button"> & { variant?: Variant; size?: Size };

export function Button({ variant = "primary", size = "md", className = "", type = "button", ...rest }: ButtonProps) {
  return (
    <motion.button
      type={type}
      whileTap={rest.disabled ? undefined : tap}
      whileHover={rest.disabled ? undefined : hover}
      transition={{ type: "spring", stiffness: 500, damping: 30 }}
      className={btnClass(variant, size, className)}
      {...rest}
    />
  );
}

export function ButtonLink({
  variant = "primary",
  size = "md",
  className = "",
  ...rest
}: LinkProps & { variant?: Variant; size?: Size }) {
  return (
    <Link
      className={btnClass(variant, size, `transition-transform duration-200 ease-[cubic-bezier(.22,1,.36,1)] hover:-translate-y-0.5 active:scale-95 ${className}`)}
      {...rest}
    />
  );
}

export function Logo({ dark = false }: { dark?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <svg viewBox="0 0 40 40" className="h-9 w-9" aria-hidden="true">
        <rect x="2" y="2" width="36" height="36" rx="12" fill="#3a55f5" />
        <path d="M11 15 a4 4 0 0 1 4 -4 h10 a4 4 0 0 1 4 4 v6 a4 4 0 0 1 -4 4 h-5 l-5 4 v-4 a4 4 0 0 1 -4 -4 z" fill="#d4f25a" />
        <circle cx="16.5" cy="18" r="1.6" fill="#15132b" />
        <circle cx="23.5" cy="18" r="1.6" fill="#15132b" />
      </svg>
      <span className={`font-display text-xl font-bold tracking-tight ${dark ? "text-room-text" : "text-ink"}`}>
        Interview<span className={dark ? "text-lime" : "text-brand"}>Bantu</span>
      </span>
    </span>
  );
}

export function Pill({ children, tone = "brand" }: { children: ReactNode; tone?: "brand" | "lime" | "muted" | "coral" }) {
  const tones = {
    brand: "bg-brand-tint text-brand-deep",
    lime: "bg-lime text-ink",
    muted: "bg-ink/6 text-ink-soft",
    coral: "bg-coral-tint text-[#a3361d]",
  };
  return <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${tones[tone]}`}>{children}</span>;
}

/** Dialog modal dengan fokus terkunci sederhana, Escape untuk menutup, dan animasi masuk/keluar. */
export function Dialog({
  open,
  onClose,
  title,
  children,
  dark = false,
  testId,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
  dark?: boolean;
  testId?: string;
}) {
  const panel = useRef<HTMLDivElement>(null);
  const lastFocus = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!open) return;
    lastFocus.current = document.activeElement as HTMLElement;
    const t = setTimeout(() => panel.current?.querySelector<HTMLElement>("button, [href], input")?.focus(), 30);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key === "Tab" && panel.current) {
        const items = panel.current.querySelectorAll<HTMLElement>("button, [href], input, textarea");
        if (!items.length) return;
        const first = items[0];
        const last = items[items.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      clearTimeout(t);
      window.removeEventListener("keydown", onKey);
      lastFocus.current?.focus?.();
    };
  }, [open, onClose]);

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          key="dialog"
          className="fixed inset-0 z-50 flex items-end justify-center p-4 sm:items-center"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0, transition: { duration: 0.15 } }}
        >
          <div className="absolute inset-0 bg-ink/55 backdrop-blur-sm" onClick={onClose} aria-hidden="true" />
          <motion.div
            ref={panel}
            role="dialog"
            aria-modal="true"
            aria-labelledby="dialog-title"
            data-testid={testId}
            className={`relative w-full max-w-md rounded-3xl p-6 shadow-2xl ${dark ? "bg-tile text-room-text" : "bg-white text-ink"}`}
            initial={{ y: 24, scale: 0.96 }}
            animate={{ y: 0, scale: 1 }}
            exit={{ y: 12, scale: 0.98, transition: { duration: 0.12 } }}
            transition={{ type: "spring", stiffness: 380, damping: 30 }}
          >
            <h2 id="dialog-title" className="text-xl font-bold">
              {title}
            </h2>
            {children}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
