#!/bin/sh
# Renders every hero asset. Safe to stop and run again: finished film frames are kept.
cd "$(dirname "$0")" || exit 1
PY=${IB_BLENDER_PY:-$HOME/.cache/ib-blender/bin/python}
mkdir -p out/film out/still out/avatar
[ -f out/still/seat0216.png ] || "$PY" film.py 2560 1440 72 out/still/seat 216
for who in friendly firm; do
  [ -f "out/avatar/$who-think.png" ] || "$PY" avatar.py $who 1600 1000 48
done
"$PY" film.py 1600 900 40 out/film/f 0-216 --keep
