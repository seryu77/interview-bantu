"""Membaca jawaban kandidat: bagian cerita mana yang sudah ada, dan mana yang perlu ditanyakan lagi.

Dua pembaca mengisi `Review` yang sama. Gemini (writer.py) membaca maknanya. Aturan di file ini hanya
mencari tanda kata, dipakai di mode naskah dan sebagai cadangan. Jawaban boleh campuran Indonesia dan
Inggris. Batas jumlah follow-up selalu dijaga kode, bukan model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

from .plan import Question

# action: apa yang kandidat lakukan sendiri. situation: konteks atau contoh nyata.
# detail: untuk pertanyaan yang bukan cerita, misalnya harapan di tahun pertama.
Part = Literal["result", "action", "situation", "detail"]
STORY: tuple[Part, ...] = ("result", "action", "situation")

MAX_PROBES_PER_QUESTION = 2  # docs/02 bagian 3.4
MAX_PROBES_PER_SESSION = 5
THIN_WORDS = 25


@dataclass(frozen=True)
class Review:
    missing: tuple[Part, ...] = ()  # urut dari yang paling perlu ditanyakan
    ack: str = ""  # tanggapan yang sudah lolos penyaring. Kosong berarti pakai naskah
    probes: dict[Part, str] = field(default_factory=dict)  # yang kosong memakai naskah


_SELF = re.compile(r"\bI\b|\b(?:my|myself|saya|aku|gue|gw|gua)\b|\b(?:ku|di)?sendiri\b")
_ACTION = re.compile(
    r"\b(?:\w{3,}ed|(?:am|was|were|still) \w{3,}ing|led|made|built|\w*wrote|ran|split|cut|kept|began|went to|told|gave|took|did|held|spoke|met|found|taught|set|sent|"
    r"brought|chose|got|discuss\w*|talk\w*|diskusi\w*|ngobrol\w*|rapat|meeting|bikin|buat|membuat|"
    r"(?:nge|me|di)?kerja(?:in|kan)|bantu\w*|membantu|cari|mencari|ngomong\w*|bicara\w*|tanya\w*|"
    r"pakai|pake|memakai|coba|mencoba|ubah|mengubah|perbaiki|memperbaiki|handle\w*|pimpin|memimpin)\b",
    re.IGNORECASE,
)
_RESULT = re.compile(
    r"\b(?:results?|resulted|outcomes?|in the end|at the end|finally|eventually|ended up|turned out|"
    r"worked out|it worked|work(?:s|ed|ing) again|went ahead|as planned|on time|jalan lagi|launched|shipped|released|delivered|increased?|decreased?|reduced|improved|"
    r"grew|dropped|fell|doubled|saved|won|solved|resolved|succeeded|successful\w*|failed|approved|accepted|"
    r"achieved|(?:we|I|it|project) (?:finished|completed)|(?:was|were|got) (?:finished|completed|fixed)|"
    r"akhirnya|hasil\w*|berhasil|sukses|gagal|turun|naik|meningkat\w*|menurun\w*|berkurang|bertambah|"
    r"selesai|beres|kelar|tercapai|dirilis|menang|disetujui)\b",
    re.IGNORECASE,
)
# Kandidat memang tidak punya jawaban. Mendesak lagi tidak adil dan tidak menambah apa pun.
_STUCK = re.compile(
    r"\b(?:(?:do not|don't|can't|cannot|can not) (?:know|remember|recall|think of)|no idea|not sure|"
    r"i forgot|never (?:had|experienced|happened)|(?:don't|do not) have (?:an?|any) (?:example|experience)|"
    r"no (?:result|outcome)s? yet|(?:ng?gak|tidak|tak|kurang|ga|gak) (?:tahu|tau|ingat|inget|yakin|punya)|"
    r"lupa|belum (?:pernah|ada|kelihatan))\b",
    re.IGNORECASE,
)


# Hasilnya memang belum ada, jadi menanyakannya lagi percuma.
_PENDING = re.compile(
    r"\b(?:belum (?:ada|kelihatan|tahu|tau) hasil\w*|hasilnya belum|no (?:result|outcome)s? yet|"
    r"(?:don't|do not) have (?:the |any )?(?:result|outcome)s? yet)\b",
    re.IGNORECASE,
)


def is_story(q: Question) -> bool:
    """Pertanyaan yang meminta cerita pengalaman, jadi butuh aksi dan hasil."""
    return "A2" in q.targets


def is_stuck(latest: str) -> bool:
    return len(latest.split()) < THIN_WORDS and bool(_STUCK.search(latest))


def mentions_self(text: str) -> bool:
    return bool(_SELF.search(text))


def result_pending(text: str) -> bool:
    return bool(_PENDING.search(text))


def has_cue(part: Part, text: str) -> bool:
    if part == "result":
        return bool(_RESULT.search(text))
    if part == "action":
        return mentions_self(text) and bool(_ACTION.search(text))
    return len(text.split()) >= THIN_WORDS


def rule_review(q: Question, answers: list[str]) -> Review:
    """`answers`: semua jawaban untuk pertanyaan ini, yang terakhir paling akhir."""
    if is_stuck(answers[-1]):
        return Review()
    text = " ".join(answers)
    if not is_story(q):
        return Review(missing=() if has_cue("detail", text) else ("detail",))
    missing = [p for p in STORY if not has_cue(p, text)]
    # Belum ada kejadian apa pun: minta contohnya dulu, menanyakan hasilnya akan terasa aneh.
    if "situation" in missing and not _ACTION.search(text) and not has_cue("result", text):
        missing.remove("situation")
        missing.insert(0, "situation")
    return Review(missing=tuple(missing))


# (tanggapan, pertanyaan) per bagian. Terbuka, netral, dan tidak menuntun jawabannya.
SCRIPT_PROBES: dict[str, dict[Part, tuple[str, str]]] = {
    "friendly": {
        "result": ("Okay, I follow so far.", "And after that, what actually changed? How did it turn out?"),
        "action": ("I see, so that was a team effort.", "Which part did you do yourself?"),
        "situation": ("Thanks.", "Could you take me through one specific example? What was going on at the time?"),
        "detail": ("Okay.", "Could you tell me a bit more about that, maybe with a specific example?"),
    },
    "firm": {
        "result": ("Understood.", "What was the result?"),
        "action": ("You mentioned the team.", "What did you personally do?"),
        "situation": ("Okay.", "Give me a specific example, please. What was the situation?"),
        "detail": ("Okay.", "Please be more specific. What would be an example?"),
    },
}  # fmt: skip
