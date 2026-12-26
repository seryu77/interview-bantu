import { AnimatePresence, motion, type HTMLMotionProps } from "motion/react";
import { useEffect, useRef, type ReactNode } from "react";
import { Link, type LinkProps } from "react-router";
import { useI18n } from "../i18n";

type Variant = "primary" | "lime" | "ghost" | "outline" | "danger";
type Size = "md" | "lg" | "sm";

const base =
  "inline-flex items-center justify-center gap-2 rounded-lg font-semibold select-none disabled:opacity-45 disabled:cursor-not-allowed whitespace-nowrap";
const variants: Record<Variant, string> = {
  primary: "bg-brand text-white hover:bg-brand-deep",
  lime: "bg-lime text-ink hover:bg-lime-deep",
  ghost: "text-ink hover:bg-ink/5",
  outline: "border border-ink/30 text-ink hover:border-ink bg-transparent",
  danger: "bg-danger text-white hover:bg-red-800",
};
const sizes: Record<Size, string> = {
  sm: "min-h-10 px-4 text-sm",
  md: "min-h-12 px-5 text-[15px]",
  lg: "min-h-14 px-7 text-base",
};

export function btnClass(variant: Variant = "primary", size: Size = "md", extra = "") {
  return `${base} ${variants[variant]} ${sizes[size]} ${extra}`;
}

const tap = { scale: 0.98 };

type ButtonProps = HTMLMotionProps<"button"> & { variant?: Variant; size?: Size };

export function Button({ variant = "primary", size = "md", className = "", type = "button", ...rest }: ButtonProps) {
  return (
    <motion.button
      type={type}
      whileTap={rest.disabled ? undefined : tap}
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
      className={btnClass(variant, size, `transition-colors duration-200 ${className}`)}
      {...rest}
    />
  );
}

export function Logo({ dark = false }: { dark?: boolean }) {
  return <span className={`font-display text-xl font-semibold tracking-tight ${dark ? "text-room-text" : "text-ink"}`}>InterviewBantu</span>;
}

export function Pill({ children, tone = "brand" }: { children: ReactNode; tone?: "brand" | "lime" | "muted" | "coral" }) {
  const tones = {
    brand: "bg-brand-tint text-brand-deep",
    lime: "bg-lime text-ink",
    muted: "bg-ink/6 text-ink-soft",
    coral: "bg-coral-tint text-coral",
  };
  return <span className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-sm font-medium ${tones[tone]}`}>{children}</span>;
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
  // onClose sering berupa fungsi baru di tiap render; ref mencegah fokus dipindah berulang kali.
  const close = useRef(onClose);
  close.current = onClose;

  useEffect(() => {
    if (!open) return;
    lastFocus.current = document.activeElement as HTMLElement;
    const t = setTimeout(() => panel.current?.querySelector<HTMLElement>("button, [href], input")?.focus(), 30);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close.current();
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
  }, [open]);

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
            className={`relative w-full max-w-md rounded-2xl p-6 shadow-2xl ${dark ? "bg-tile text-room-text" : "bg-white text-ink"}`}
            initial={{ y: 24, scale: 0.96 }}
            animate={{ y: 0, scale: 1 }}
            exit={{ y: 12, scale: 0.98, transition: { duration: 0.12 } }}
            transition={{ type: "spring", stiffness: 380, damping: 30 }}
          >
            <h2 id="dialog-title" className="text-xl font-semibold">
              {title}
            </h2>
            {children}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

/** Layar tunggu satu halaman penuh. Baru terlihat setelah sesaat, supaya muatan cepat tidak berkedip. */
export function Loading({ label, dark = false }: { label: string; dark?: boolean }) {
  return (
    <div className={`flex min-h-screen items-center justify-center p-6 ${dark ? "dark-room bg-room text-room-text" : ""}`} data-testid="loading">
      <motion.p role="status" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }} className={dark ? "text-room-muted" : "text-ink-soft"}>
        {label}
      </motion.p>
    </div>
  );
}

export function LoadError({ onRetry, dark = false }: { onRetry: () => void; dark?: boolean }) {
  const { t } = useI18n();
  return (
    <div className={`flex min-h-screen flex-col items-center justify-center gap-6 p-6 text-center ${dark ? "dark-room bg-room text-room-text" : ""}`} data-testid="load-error">
      <p role="alert" className="max-w-md text-lg">{t.common.offline}</p>
      <Button variant={dark ? "lime" : "primary"} onClick={onRetry} data-testid="load-retry">{t.common.retry}</Button>
    </div>
  );
}
