"""Validasi rubrik: total bobot harus 100, dan anchor harus sama persis dengan docs/04."""

import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
DOC = HERE.parents[1] / "docs" / "04-SCORING-RUBRIC.md"


def problems(rubric: dict, doc: str) -> list[str]:
    out = []
    for itype, weights in rubric["weights"].items():
        total = sum(weights.values())
        if total != 100:
            out.append(f"bobot {itype} total {total}, harus 100")
    for dim, anchors in rubric["anchors"].items():
        if dim not in rubric["dimensions"]:
            out.append(f"anchor {dim} tidak punya nama dimensi")
        for score, text in anchors.items():
            if text not in doc:
                out.append(f"anchor {dim} skor {score} tidak sama dengan docs/04")
    return out


if __name__ == "__main__":
    data = yaml.safe_load((HERE / "rubric.v1.yaml").read_text(encoding="utf-8"))
    found = problems(data, DOC.read_text(encoding="utf-8"))
    print("\n".join(f"GAGAL: {p}" for p in found) or f"OK: rubrik {data['version']}")
    sys.exit(1 if found else 0)
