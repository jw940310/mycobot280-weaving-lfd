#!/usr/bin/env bash
# 모든 파트를 ../stl 로 렌더한다.
#   OPENSCAD=/path/to/openscad ./render.sh          (기본값: openscad)
set -euo pipefail
OPENSCAD="${OPENSCAD:-openscad}"
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HERE/../stl"
mkdir -p "$OUT"

PARTS=(body_left body_right sensor_deck marker_cube pivot_plate)

for p in "${PARTS[@]}"; do
  printf '  %-14s' "$p"
  "$OPENSCAD" -D "part=\"$p\"" -o "$OUT/$p.stl" "$HERE/parts.scad" 2>"$OUT/$p.log"
  printf 'ok  (%s)\n' "$(du -h "$OUT/$p.stl" | cut -f1)"
done
echo "→ $OUT"
