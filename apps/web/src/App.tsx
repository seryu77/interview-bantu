import { AnimatePresence, motion } from "motion/react";
import { Suspense, lazy, useEffect, useState } from "react";
import { Route, Routes, useLocation } from "react-router";
import Landing from "./pages/Landing";
import { NotFound, Privacy } from "./pages/Simple";

// Landing dimuat langsung. Halaman lain baru diunduh saat dibuka.
const Setup = lazy(() => import("./pages/Setup"));
const Room = lazy(() => import("./pages/Room"));
const Report = lazy(() => import("./pages/Report"));

function ScrollManager() {
  const { pathname, hash } = useLocation();
  useEffect(() => {
    if (hash) {
      const el = document.getElementById(hash.slice(1));
      if (el) {
        requestAnimationFrame(() => el.scrollIntoView({ behavior: "smooth" }));
        return;
      }
    }
    window.scrollTo({ top: 0 });
  }, [pathname, hash]);
  return null;
}

function Toast() {
  const loc = useLocation();
  const [msg, setMsg] = useState<string | null>(null);
  useEffect(() => {
    const m = (loc.state as { toast?: string } | null)?.toast;
    if (!m) return setMsg(null);
    setMsg(m);
    // Tanpa ini notifikasi muncul lagi setiap halaman di-refresh.
    window.history.replaceState({ ...window.history.state, usr: null }, "");
    const id = setTimeout(() => setMsg(null), 3500);
    return () => clearTimeout(id);
  }, [loc.state]);
  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-6 z-50 flex justify-center px-4" aria-live="polite">
      <AnimatePresence>
        {msg && (
          <motion.p
            initial={{ y: 30, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 20, opacity: 0 }}
            className="rounded-full bg-ink px-5 py-3 font-semibold text-paper shadow-xl"
            data-testid="toast"
          >
            {msg}
          </motion.p>
        )}
      </AnimatePresence>
    </div>
  );
}

export default function App() {
  const location = useLocation();
  return (
    <>
      <ScrollManager />
      <AnimatePresence mode="wait">
        <motion.div
          key={location.pathname}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0, transition: { duration: 0.12 } }}
          transition={{ duration: 0.25 }}
        >
          <Suspense fallback={<div className="min-h-screen" />}>
          <Routes location={location}>
            <Route path="/" element={<Landing />} />
            <Route path="/mulai" element={<Setup />} />
            <Route path="/sesi/:id" element={<Room />} />
            <Route path="/laporan/:id" element={<Report />} />
            <Route path="/privasi" element={<Privacy />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
          </Suspense>
        </motion.div>
      </AnimatePresence>
      <Toast />
    </>
  );
}
