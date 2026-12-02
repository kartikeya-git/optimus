#!/usr/bin/env bash
# Build the model and render shoulder-only views plus a comparison sheet.  Usage: shoulder_build.sh <out_dir>
HERE="$(cd "$(dirname "$0")" && pwd)"; OUT="$1"
"$HERE/../../.venv/Scripts/python.exe" -u "$HERE/../cad/model.py" "$(cygpath -w "$OUT")" | grep -E "warn|pieces|size" || exit 1
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P "$HERE/render_shoulder.py" -- "$(cygpath -w "$OUT")" ref 2>/dev/null | grep -E "RENDER DONE|Error|Traceback"
"$HERE/../../.venv/Scripts/python.exe" "$HERE/shoulder_sheet.py" "$(cygpath -w "$OUT/sh_sheet.png")" "SHOULDER:$(cygpath -w "$OUT")"
