import re

_END = re.compile(r"([.!?…]+[\"')\]]*)(\s+|$)")


def split_sentences(buffer: str, min_chars: int = 20) -> tuple[list[str], str]:
    """Pecah buffer streaming menjadi kalimat lengkap + sisa.

    Kalimat lebih pendek dari min_chars digabung dengan kalimat berikutnya supaya TTS tidak
    menerima potongan terlalu kecil. Catatan: singkatan seperti "Dr." bisa terpotong, diterima di v0.
    """
    out: list[str] = []
    start = 0
    for m in _END.finditer(buffer):
        candidate = buffer[start : m.end(1)].strip()
        if len(candidate) >= min_chars:
            out.append(candidate)
            start = m.end()
    return out, buffer[start:]
