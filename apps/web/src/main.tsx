import "@fontsource-variable/albert-sans";
import { MotionConfig } from "motion/react";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import App from "./App";
import { I18nProvider } from "./i18n";
import "./index.css";

// Versi lama menyimpan transkrip di browser. Sekarang sesi ada di server (K-41), sisanya dibersihkan.
localStorage.removeItem("ib.sessions.v1");

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <I18nProvider>
        <MotionConfig reducedMotion="user">
          <App />
        </MotionConfig>
      </I18nProvider>
    </BrowserRouter>
  </StrictMode>,
);
