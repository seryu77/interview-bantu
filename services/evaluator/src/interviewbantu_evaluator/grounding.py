"""Pemeriksaan di kode terhadap keluaran backend: kutipan harus asli, tulisan ulang tidak mengarang."""

from __future__ import annotations

import re

from .contract import EvaluationRequest, StarQuote

_QUOTE_MARKS = "\"'\u201c\u201d\u2018\u2019`"


def utf16_offset(text: str, index: int) -> int:
    """Offset dalam satuan UTF-16, supaya text.slice(start, end) di JavaScript tepat walau ada emoji."""
    return len(text[:index].encode("utf-16-le", "surrogatepass")) // 2


def locate(quote: str, request: EvaluationRequest, start_at: int = 0) -> tuple[int, int] | None:
    """Posisi kutipan di request.answer, atau None bila tidak persis ada di satu ucapan kandidat.

    Hanya tanda kutip pembungkus yang dimaafkan. Kutipan yang diperbaiki, disingkat, atau
    digabung dari dua ucapan dianggap tidak sah.
    """
    answer = request.answer
    for q in dict.fromkeys((quote.strip(), quote.strip().strip(_QUOTE_MARKS).strip())):
        if not q:
            continue
        for lo, hi in request.part_ranges():
            i = answer.find(q, max(lo, start_at), hi)
            if i >= 0:
                return i, i + len(q)
    return None


def is_meaningful(span: tuple[int, int], request: EvaluationRequest) -> bool:
    """Satu kata seperti "the" memang ada di transkrip, tapi bukan bukti."""
    start, end = span
    if len(request.answer[start:end].split()) >= 2:
        return True
    return any(
        start <= lo + 1 and end >= hi - 1 for lo, hi in request.part_ranges()
    )  # ucapan yang memang hanya satu kata


def star_spans(star: list[StarQuote], request: EvaluationRequest) -> list[tuple[str, int, int]]:
    """Rentang STAR yang tidak saling tumpang tindih, urut posisi. Yang bentrok atau palsu dibuang."""
    taken: list[tuple[str, int, int]] = []
    for s in star:
        at = 0
        while (span := locate(s.quote, request, at)) is not None:
            lo, hi = span
            if all(hi <= a or lo >= b for _, a, b in taken):
                taken.append((s.label, lo, hi))
                break
            at = lo + 1
    return sorted(taken, key=lambda t: t[1])


_NUMBER_WORDS = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "eleven": "11",
    "twelve": "12",
    "hundred": "100",
    "thousand": "1000",
    "million": "1000000",
}
_BRACKET = re.compile(r"(\[[^\]]*\])")
_TOKEN = re.compile(r"\d+(?:[.,]\d+)*|[^\W\d_]+(?:['\u2019][^\W\d_]+)?")


def _facts(text: str) -> tuple[set[str], set[str]]:
    numbers, words = set(), set()
    for t in _TOKEN.findall(text):
        low = t.lower()
        if t[0].isdigit():
            numbers.add(t.replace(",", ""))
        elif low in _NUMBER_WORDS:
            numbers.add(_NUMBER_WORDS[low])
        words.add(low)
    return numbers, words


def ground_rewrite(rewrite: str, answer: str, role: str = "") -> str:
    """Ganti angka dan nama yang tidak pernah disebut kandidat dengan isian kosong.

    Ini jaring pengaman, bukan bukti lengkap: klaim baru tanpa angka atau nama tidak terdeteksi.
    """
    numbers, words = _facts(f"{answer}\n{role}")

    def check(segment: str) -> str:
        def swap(m: re.Match[str]) -> str:
            t, low = m[0], m[0].lower()
            if t[0].isdigit():
                return t if t.replace(",", "") in numbers else "[number]"
            if low in _NUMBER_WORDS and low not in ("zero", "one"):
                return t if _NUMBER_WORDS[low] in numbers else "[number]"
            before = segment[: m.start()].rstrip(" \"'(")
            mid_sentence = bool(before) and before[-1] not in ".!?:\n"
            is_name = t[0].isupper() and mid_sentence and low.split("'")[0] != "i"
            return "[detail]" if is_name and low not in words else t

        return _TOKEN.sub(swap, segment)

    parts = _BRACKET.split(rewrite)
    out = "".join(p if _BRACKET.fullmatch(p) else check(p) for p in parts)
    return re.sub(r"(\[(?:number|detail)\])(?:\s+\1)+", r"\1", out)


def clean(text: str) -> str:
    """Rapikan teks buatan model untuk ditampilkan (tanpa em dash, spasi tunggal)."""
    return " ".join(re.sub(r"\s*\u2014\s*", ", ", text).split())
