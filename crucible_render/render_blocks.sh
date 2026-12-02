#!/usr/bin/env bash
# Render every scene written by vanguard_v2/bricks/br_export.py:  render_blocks.sh <br_export_out_dir> <png_dir> [extra render.mjs options]
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$1"; OUT="$2"; shift 2
for s in trailer trailer_map armoured armoured_map convoy exploded; do
  [ -f "$SRC/$s/scene.json" ] || continue
  case "$s" in
    trailer*|exploded) V=three_quarter,rear34,side,top,front,back ;;
    convoy)            V=hero,side,rear34,top ;;
    *)                 V=front,three_quarter,side,back,rear34 ;;
  esac
  node "$HERE/render.mjs" "$SRC/$s" "$OUT/$s" --views "$V" --size 1400x900 "$@"
done
