"""Memuat rubrik versioned dan menghitung skor sesi.

Rumus (docs/04-SCORING-RUBRIC.md bagian 5):
    skor = sum(w_i * (s_i - 1) / 3) / sum(w_i) * 100
hanya untuk dimensi yang bukan N/A.
"""

import math
from functools import lru_cache
from pathlib import Path

import yaml

# Sumbernya selalu packages/rubric. Saat paket di-build, file itu disalin ke dalam paket (pyproject.toml).
_PACKAGED = Path(__file__).with_name("rubric.v1.yaml")
RUBRIC_PATH = (
    _PACKAGED
    if _PACKAGED.exists()
    else Path(__file__).resolve().parents[4] / "packages" / "rubric" / "rubric.v1.yaml"
)

# Urutan sama dengan daftar `readiness` di YAML (rendah ke tinggi).
READINESS = ("low", "growing", "ready", "strong")
SIGNALS = ("strongNo", "no", "yes", "strongYes")


@lru_cache(maxsize=4)
def load_rubric(path: Path = RUBRIC_PATH) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def round_half_up(n: float) -> int:
    """round() Python membulatkan 2.5 ke 2 (half-to-even). Skor harus naik di titik tengah."""
    return math.floor(n + 0.5)


def display_score(n: float) -> float:
    """Skor dimensi untuk tampilan: kelipatan 0,5 terdekat, tengah dibulatkan ke atas."""
    return round_half_up(n * 2) / 2


def dimension_weights(interview_type: str) -> dict[str, float]:
    """Bobot per dimensi. Bobot kelompok (delivery, nonverbal, technical) dibagi rata ke anggotanya."""
    rubric = load_rubric()
    out: dict[str, float] = {}
    for key, weight in rubric["weights"][interview_type].items():
        members = rubric["groups"].get(key, [key])
        for dim in members:
            out[dim] = weight / len(members)
    return out


def session_score(weights: dict[str, float], scores: dict[str, float | None]) -> float:
    """weights: bobot per dimensi untuk satu tipe interview.
    scores: skor 1-4 per dimensi, None berarti N/A (dibuang)."""
    used = {d: w for d, w in weights.items() if scores.get(d) is not None}
    total_weight = sum(used.values())
    if total_weight == 0:
        raise ValueError("Tidak ada dimensi yang bisa dihitung")
    acc = sum(w * (scores[d] - 1) / 3 for d, w in used.items())  # type: ignore[operator]
    return acc / total_weight * 100


def band_index(score: int) -> int:
    """Indeks readiness 0-3 dari skor sesi bulat."""
    bands = load_rubric()["readiness"]
    return max(i for i, b in enumerate(bands) if score >= b["min"])


def hiring_signal(
    score: int, weights: dict[str, float], shown: dict[str, float | None]
) -> str:
    """Sinyal mengikuti pita skor, lalu dibatasi "no" bila ada dimensi utama yang bernilai 1."""
    i = band_index(score)
    main = load_rubric()["signal"]["main_weight"]
    if any(w >= main and shown.get(d) == 1 for d, w in weights.items()):
        i = min(i, SIGNALS.index("no"))
    return SIGNALS[i]
