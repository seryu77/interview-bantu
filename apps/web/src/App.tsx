import { useEffect, useState } from "react";

type Health = { status: string } | null;

export default function App() {
  const [health, setHealth] = useState<Health>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    fetch("/api/v1/health")
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setError(true));
  }, []);

  return (
    <main className="min-h-screen flex flex-col items-center justify-center gap-4 p-6">
      <h1 className="text-4xl font-bold">InterviewBantu</h1>
      <p className="text-lg text-gray-600">Latihan wawancara kerja dengan AI, langsung lewat suara.</p>
      <p className="text-sm">
        Status API:{" "}
        {error ? "tidak terhubung" : health ? health.status : "memeriksa..."}
      </p>
    </main>
  );
}
