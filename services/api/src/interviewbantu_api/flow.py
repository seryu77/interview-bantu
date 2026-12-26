"""Keputusan orchestrator: state machine deterministik tanpa I/O.

Fungsi di sini hanya menentukan langkah AI berikutnya. Alur yang sama dipakai REST dan nanti WebSocket.
"""

from __future__ import annotations

import re

from pydantic import BaseModel

from .plan import Config, InterviewPlan, Question
from .review import (
    MAX_PROBES_PER_QUESTION,
    MAX_PROBES_PER_SESSION,
    SCRIPT_PROBES,
    Part,
    Review,
    rule_review,
)
from .writer import Step

ACKS = {
    "friendly": ["Thanks for sharing that.", "That's helpful, thank you.", "I see, thank you."],
    "firm": ["Noted.", "Okay.", "Understood."],
}
REPEAT_ACK = {"friendly": "Of course.", "firm": "Certainly."}
CLOSING = {
    "friendly": (
        "Thank you for your time today, I enjoyed our conversation. I'm putting your report together "
        "now, and you'll see it in a moment."
    ),
    "firm": "Thank you. That concludes the interview. Your report is being prepared now.",
}
# Jawaban umum, bukan fakta perusahaan (K-30).
CANDIDATE_ANSWER = {
    "friendly": (
        "Good question. The team will share the specific details in the next stage. In general, people "
        "in a role like this work closely with their manager and get regular feedback in the first months."
    ),
    "firm": (
        "The hiring team will cover the specifics in the next stage. In general, people starting in a role "
        "like this agree on goals for the first months and check in regularly with their manager."
    ),
}

_DECLINE = re.compile(
    r"^\W*(?:no|nope|none|nothing|not really|not (?:at the moment|right now|for now)|"
    r"i don't|i do not|i have no|i'm (?:good|fine|okay|ok)|all good|that's all|"
    r"thanks|thank you)\b",
    re.IGNORECASE,
)
# Tanda bahwa kandidat bertanya. STT sering tidak menulis tanda tanya, jadi kata tanya ikut dicek.
_ASKS = re.compile(
    r"\?|\b(?:what|when|where|who|which|why|how (?:is|are|do|does|did|many|much|long|often|big|would|will|"
    r"soon)|could you|can you|would you|will you|do you|does|is there|are there|is the|are the|do i|"
    r"should i|will i|would i|can i|may i|could i|tell me|i'd like to (?:know|ask)|"
    r"i want to (?:know|ask)|i wanted to (?:know|ask)|i was wondering|i wonder|i'm (?:curious|wondering)|"
    r"(?:one|a|my) (?:quick |last |small )?question)\b",
    re.IGNORECASE,
)


def has_no_question(answer: str) -> bool:
    """True bila kandidat menolak bertanya. "No, but what is the salary range?" tetap pertanyaan."""
    return bool(_DECLINE.match(answer)) and not _ASKS.search(answer)


# Permintaan mengulang harus berupa permintaan utuh di awal kalimat. Cerita seperti
# "I asked him to repeat the question" adalah jawaban biasa.
_LEAD = (
    r"^\W*(?:(?:sorry|pardon(?: me)?|excuse me|wait|hmm+|um+|uh+|oh|okay|ok|yes|please|i'm sorry|"
    r"i am sorry|hi|hello|but)\W+)*"
)
_REPEAT = re.compile(
    _LEAD
    + r"(?:"
    + r"(?:(?:could|can|would|will) you|i'd like you to|please|may you)?\s*(?:please\s+)?(?:kindly\s+)?"
    + r"(?:repeat|rephrase|say|ask)\s+(?:that|it|this|the question|your question|the last question|"
    + r"the last part|yourself)(?:\s+(?:again|once more|one more time|for me|please|question))*"
    + r"|(?:could|can|would) you (?:please )?(?:repeat|rephrase)"
    + r"|(?:could|can|may) i (?:hear|have) (?:that|it|the question) (?:again|once more|one more time)"
    + r"|what (?:was|is) (?:the|your) (?:last )?question(?: again)?"
    + r"|what did you (?:say|ask)"
    + r"|come again"
    + r"|(?:one more time|once more)"
    + r"|i (?:didn't|did not|couldn't|could not|can't) (?:catch|hear|get|understand) "
    + r"(?:that|you|it|the question|your question)"
    + r"(?: (?:last|part|bit|question|clearly|well|properly|at all|sorry))*"
    + r")\W*(?P<rest>.*)$",
    re.IGNORECASE | re.DOTALL,
)
_BARE_PARDON = re.compile(r"^\W*(?:sorry|pardon(?: me)?|excuse me|repeat(?: please)?)\W*\?\W*$", re.IGNORECASE)


def wants_repeat(answer: str) -> bool:
    if len(answer.split()) > 25:
        return False
    if _BARE_PARDON.match(answer):
        return True
    m = _REPEAT.match(answer)
    if not m:
        return False
    # Sisa kalimat boleh sopan santun atau permintaan yang sama, tapi bukan isi jawaban.
    rest = m["rest"].strip()
    if not rest:
        return True
    if re.match(r"(?:again|please|thanks|thank you|sorry|for me|i\b.*\b(?:catch|hear|miss))", rest, re.IGNORECASE):
        return True
    return bool(_REPEAT.match(rest)) and len(rest) < len(answer)


class FlowState(BaseModel):
    q: int = 0
    probed: bool = False  # pertanyaan ini sudah pernah digali
    probed_parts: list[str] = []  # bagian yang sudah ditanyakan, tidak pernah ditanyakan dua kali
    probes: int = 0  # jumlah follow-up di seluruh sesi
    asked: str = ""  # pertanyaan terakhir tanpa tanggapan, untuk diulang dan untuk evaluator


class Decision(BaseModel, arbitrary_types_allowed=True):
    state: FlowState
    steps: list[Step]
    is_answer: bool = True  # False untuk permintaan mengulang: tidak dinilai

    @property
    def done(self) -> bool:
        return self.steps[-1].kind == "close"


def _spoken(q: Question) -> str:
    return q.repeat_text or q.text


def opening(plan: InterviewPlan) -> Decision:
    q = plan.questions[0]
    return Decision(state=FlowState(asked=_spoken(q)), steps=[Step("ask", q.phase, q.text, 0)])


def next_probe(q: Question, st: FlowState, review: Review) -> Part | None:
    """Bagian yang digali berikutnya. None bila cukup, atau jatahnya habis."""
    asked = len(st.probed_parts) or int(st.probed)  # sesi lama hanya mencatat `probed`
    if not q.probe or asked >= MAX_PROBES_PER_QUESTION or st.probes >= MAX_PROBES_PER_SESSION:
        return None
    if st.probed and not st.probed_parts:
        return None
    return next((p for p in review.missing if p not in st.probed_parts), None)


def needs_review(plan: InterviewPlan, st: FlowState, answer: str) -> bool:
    return plan.questions[st.q].phase != "candidate" and not wants_repeat(answer)


def decide(
    c: Config,
    plan: InterviewPlan,
    st: FlowState,
    answer: str,
    review: Review | None = None,
    reply: str = "",
) -> Decision:
    """Langkah AI setelah kandidat menjawab. Tidak mengubah `st`, state baru ada di hasil.

    `review`: hasil membaca jawaban. Tanpa itu, aturan di review.py yang menilai jawaban ini saja.
    `reply`: jawaban untuk pertanyaan kandidat di akhir, kosong berarti naskah.
    """
    q = plan.questions[st.q]
    if wants_repeat(answer):
        asked = st.asked or _spoken(q)
        step = Step("repeat", q.phase, asked, st.q, ack=REPEAT_ACK[c.persona])
        return Decision(state=st, steps=[step], is_answer=False)

    if q.phase == "candidate":
        steps = [Step("close", "closing", CLOSING[c.persona], st.q)]
        if not has_no_question(answer):
            line = reply or CANDIDATE_ANSWER[c.persona]
            steps.insert(
                0, Step("answer_candidate", "candidate", line, st.q, by_model=bool(reply))
            )
        return Decision(state=st, steps=steps)

    review = review or rule_review(q, [answer])
    if part := next_probe(q, st, review):
        ack, line = SCRIPT_PROBES[c.persona][part]
        tailored = review.probes.get(part, "")
        line = tailored or line
        return Decision(
            state=FlowState(
                q=st.q,
                probed=True,
                probed_parts=[*st.probed_parts, part],
                probes=st.probes + 1,
                asked=line,
            ),
            steps=[
                Step(
                    "probe", q.phase, line, st.q,
                    ack=review.ack or ack, by_model=bool(review.ack or tailored),
                )
            ],
        )  # fmt: skip

    i = st.q + 1
    nxt = plan.questions[i]
    ack = review.ack or ACKS[c.persona][i % len(ACKS[c.persona])]
    return Decision(
        state=FlowState(q=i, probes=st.probes, asked=_spoken(nxt)),
        steps=[Step("ask", nxt.phase, nxt.text, i, ack=ack, by_model=bool(review.ack))],
    )
