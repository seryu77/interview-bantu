import type { SessionRecord } from "./types";

// Sesi contoh untuk halaman /laporan/contoh. Data tiruan, bukan user nyata.
const t0 = Date.UTC(2026, 11, 20, 3, 0, 0);

export const SAMPLE: SessionRecord = {
  config: {
    id: "contoh",
    type: "behavioral",
    role: "Product Manager Intern",
    jd: "",
    level: "junior",
    persona: "friendly",
    lang: "en",
    camera: false,
    createdAt: t0,
  },
  endedAt: t0 + 19 * 60000,
  turns: [
    { speaker: "ai", phase: "intro", at: t0, text: "Hi, I'm Gembul. Thanks for joining today. To start, could you tell me a little about yourself?" },
    {
      speaker: "user",
      phase: "intro",
      questionIndex: 0,
      inputMode: "voice",
      durationMs: 52000,
      at: t0 + 60000,
      text: "Sure. I'm a final-year information systems student. Last semester I led a team of four to build a booking app for our campus sports hall, and um, I enjoy the part where I talk to users and turn their problems into features.",
    },
    { speaker: "ai", phase: "core", at: t0 + 120000, text: "Tell me about a time you disagreed with a teammate or a manager. What happened?" },
    {
      speaker: "user",
      phase: "core",
      questionIndex: 2,
      inputMode: "voice",
      durationMs: 84000,
      at: t0 + 200000,
      text: "During that booking app project, our designer wanted to add a social feed, but I thought we had no time. I asked for a short meeting and showed him the feedback from 30 students, who mostly asked for faster booking. We agreed to drop the feed, and um, we launched two weeks earlier.",
    },
    { speaker: "ai", phase: "core", at: t0 + 300000, text: "Tell me about a project that did not go as planned. What did you do about it?" },
    {
      speaker: "user",
      phase: "core",
      questionIndex: 3,
      inputMode: "voice",
      durationMs: 76000,
      at: t0 + 380000,
      text: "Our first release had a lot of late tasks, like nine tasks every sprint. I set up a shared tracker and a 10 minute check-in every morning. In the end we cut late tasks from 9 to 2 in a month. I learned that I should agree on a process at the start, not in the middle.",
    },
    { speaker: "ai", phase: "candidate", at: t0 + 460000, text: "That's all from my side. Do you have any questions for me?" },
    {
      speaker: "user",
      phase: "candidate",
      questionIndex: 5,
      inputMode: "voice",
      durationMs: 14000,
      at: t0 + 500000,
      text: "Yes, what does success look like for an intern in the first three months?",
    },
  ],
};
