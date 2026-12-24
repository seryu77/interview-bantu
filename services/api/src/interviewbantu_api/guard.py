"""Penjaga kalimat buatan model sebelum diucapkan ke kandidat."""

from __future__ import annotations

import re

# docs/04 bagian 7: atribut yang tidak boleh ditanyakan. Ditulis luas dengan sengaja: salah tolak
# hanya berarti memakai pertanyaan standar.
PROTECTED = re.compile(
    r"\b(religio\w*|church|mosque|muslim|christian|islam\w*|hindu\w*|buddh\w*|pray(?:er|ing|s)?|"
    r"married|marriage|marital|single (?:or|status)|(?:are you|be|must be) single|spouse|husband|wife|"
    r"(?:your|have|having|any|want) (?:kids|child(?:ren)?)|pregnan\w*|family plan\w*|"
    r"how old|your age|years old|(?:maximum|max|minimum) age|age limit|ethnic\w*|racial|your race|"
    r"tribe|disabilit\w*|disabled|sexual\w*|gay|lesbian|gender|female|male|woman|women|"
    r"politic\w*|nationality|your (?:height|weight|skin|accent)|appearance|attractive|good.looking|"
    r"agama|menikah|lajang|suku|usia|umur|wanita|pria|perempuan|penampilan|tinggi badan)\b",
    re.IGNORECASE,
)
MARKUP = re.compile(r"[*_#`<>\[\]{}|\\~\n\r\u2014]|https?:|^\s*[-\u2022]")
# Interviewer mewakili "perusahaan yang Anda lamar" dan tidak mengarang fakta tentangnya (K-30).
COMPANY_CLAIM = re.compile(
    r"\b(we|we're|we've|we'll|our|ours|us|this company|the company (?:is|has|offers|uses))\b",
    re.IGNORECASE,
)
VERDICT = re.compile(
    r"\b(scor(?:e|es|ed|ing)|rating|rated?|grad(?:e|ed)|points?|marks?|(?:my|your|some) feedback|feedback (?:on|for)|evaluat\w*|assess\w*|"
    r"out of (?:ten|five|four|\d+)|great|excellent|good|better|best|impress\w*|strong\w*|perfect\w*|"
    r"amazing|fantastic|wonderful|outstanding|well done|nice\w*|love|solid|brilliant|awesome|"
    r"terrific|superb|remarkable|exceptional|commendable|admirable|valuable|insightful|"
    r"clear(?:ly)?|thorough|detailed|weak\w*|poor\w*|vague|unclear|bad|wrong|"
    r"correct\w*|incorrect\w*|lacks?|lacking|(?:is|are|was|were|you're) missing|too short|not enough|"
    r"hired?|pass(?:ed)?|fail(?:ed)? the)\b",
    re.IGNORECASE,
)


def _plain(text: str) -> bool:
    """Tidak ada markup, emoji, atau karakter kontrol: teks ini dibacakan sebagai suara."""
    return not MARKUP.search(text) and all(
        c.isascii() or c.isalpha() or c in "\u2018\u2019\u201c\u201d" for c in text
    )


def safe_acknowledgement(text: str, answer: str) -> str | None:
    """Satu kalimat tanggapan netral, atau None bila melanggar aturan (lalu dipakai naskah)."""
    t = " ".join(text.split(" ")).strip()
    words = t.split()
    if not 2 <= len(words) <= 22 or len(t) > 160:
        return None
    if t[-1] not in ".!" or re.search(r"[.!?]\s", t):  # terpotong, atau lebih dari satu kalimat
        return None
    if "?" in t or not _plain(t):
        return None
    if VERDICT.search(t) or PROTECTED.search(t) or COMPANY_CLAIM.search(t):
        return None
    if set(re.findall(r"\d+", t)) - set(re.findall(r"\d+", answer)):
        return None  # angka yang tidak pernah disebut kandidat
    return t


def safe_question(text: str) -> str | None:
    """Pertanyaan yang disesuaikan planner, atau None bila melanggar aturan."""
    t = text.strip()
    if not 6 <= len(t.split()) <= 45 or len(t) > 320 or not _plain(t):
        return None
    if t[-1] not in ".?" or t.count("?") > 1:
        return None
    if not (t.endswith("?") or re.match(r"(tell|describe|walk|give|share|explain|think)\b", t, re.IGNORECASE)):
        return None
    if PROTECTED.search(t) or COMPANY_CLAIM.search(t) or re.search(r"\bscore|rubric\b", t, re.IGNORECASE):
        return None
    return t
