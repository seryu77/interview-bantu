"""Validasi rubrik: total bobot tiap tipe interview harus 100."""

import sys
from pathlib import Path

import yaml

path = Path(__file__).parent / "rubric.v1.yaml"
rubric = yaml.safe_load(path.read_text(encoding="utf-8"))

ok = True
for itype, weights in rubric["weights"].items():
    total = sum(weights.values())
    status = "OK" if total == 100 else "GAGAL"
    print(f"{itype:<12} total={total} {status}")
    ok = ok and total == 100

sys.exit(0 if ok else 1)
