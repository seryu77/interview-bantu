"""Memuat rubrik versioned dan menghitung skor sesi.

Rumus (docs/04-SCORING-RUBRIC.md bagian 5):
    skor = sum(w_i * (s_i - 1) / 3) / sum(w_i) * 100
hanya untuk dimensi yang bukan N/A.
"""

from pathlib import Path

import yaml

RUBRIC_PATH = Path(__file__).resolve().parents[4] / "packages" / "rubric" / "rubric.v1.yaml"


def load_rubric(path: Path = RUBRIC_PATH) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def session_score(weights: dict[str, float], scores: dict[str, float | None]) -> float:
    """weights: bobot per dimensi untuk satu tipe interview.
    scores: skor 1-4 per dimensi, None berarti N/A (dibuang)."""
    used = {d: w for d, w in weights.items() if scores.get(d) is not None}
    total_weight = sum(used.values())
    if total_weight == 0:
        raise ValueError("Tidak ada dimensi yang bisa dihitung")
    acc = sum(w * (scores[d] - 1) / 3 for d, w in used.items())  # type: ignore[operator]
    return acc / total_weight * 100
