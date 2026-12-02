#!/usr/bin/env bash
# Build the model and render chest / waist views plus a comparison sheet.  Usage: torso_build.sh <out_dir>
HERE="$(cd "$(dirname "$0")" && pwd)"; OUT="$1"
"$HERE/../../.venv/Scripts/python.exe" -u "$HERE/../cad/model.py" "$(cygpath -w "$OUT")" | grep -E "warn|pieces|size" || exit 1
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P "$HERE/render_torso.py" -- "$(cygpath -w "$OUT")" ref 2>/dev/null | grep -E "RENDER DONE|Error|Traceback"
"$HERE/../../.venv/Scripts/python.exe" "$HERE/torso_sheet.py" "$(cygpath -w "$OUT/to_sheet.png")" "CHEST AND WAIST:$(cygpath -w "$OUT")"
