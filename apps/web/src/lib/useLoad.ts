import { useCallback, useEffect, useState } from "react";
import { errorKind, type ApiErrorKind } from "./api";

type Load<T> = { state: "loading" } | { state: "ready"; data: T } | { state: "error"; kind: ApiErrorKind };

/** Memuat data sekali per kunci. Hasil dari permintaan yang sudah basi diabaikan. */
export function useLoad<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [load, setLoad] = useState<Load<T>>({ state: "loading" });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let alive = true;
    setLoad({ state: "loading" });
    fn().then(
      (data) => alive && setLoad({ state: "ready", data }),
      (e) => alive && setLoad({ state: "error", kind: errorKind(e) }),
    );
    return () => {
      alive = false;
    };
    // fn dibuat ulang tiap render; yang menentukan adalah deps.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, attempt]);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { ...load, retry };
}
