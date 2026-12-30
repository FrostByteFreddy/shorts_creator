#!/bin/bash
# unreal/render.sh SCENE.blend OUTDIR PERCENT SAMPLES FIRST-LAST|f,f,f    renders frames with Unreal, skips finished ones. Called by ./reel when ENGINE=unreal
set -o pipefail; U="$(cd "$(dirname "$0")" && pwd)"; . "$U/../env.sh"; [ $# = 5 ] || { sed -n 2p "$0"; exit 1; }
[ -f "$1" ] || { echo "no $1"; exit 1; }; B="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; mkdir -p "$2" "$U/Saved"; O="$(cd "$2" && pwd)"; ED="$UNREAL_ROOT/$UE_BIN"; EC="$UNREAL_ROOT/$UE_CMD"; P="$U/ShortsCreator.uproject"
[ -x "$ED" ] && [ -x "$EC" ] || { echo "Unreal Editor not found in '$UNREAL_ROOT'. Set UNREAL_ROOT in config.env"; exit 1; }
LOCK="$U/Saved/lock"; if ! mkdir "$LOCK" 2>/dev/null; then kill -0 "$(cat "$LOCK/pid" 2>/dev/null)" 2>/dev/null && { echo "an Unreal render is already running"; exit 1; }; fi; echo $$ >"$LOCK/pid"
T=""; n=0
collect() { [ -d "$T" ] || return; for f in "$T"/*.jp*g; do [ -s "$f" ] || continue; [ "$(tail -c 2 "$f" | od -An -tx1 | tr -d ' \n')" = ffd9 ] || continue; b=$(basename "$f"); mv "$f" "$O/${b%%.*}.jpg"; n=$((n+1)); done; rm -rf "$T"; }     # keeps finished frames even after a stop
trap 'collect; rm -rf "$LOCK"' EXIT
py() { rm -f "$U/Saved/$2"; "$EC" "$P" -run=pythonscript -script="$U/$1" -nullrhi -unattended -nosplash -nosound </dev/null >"$U/Saved/$2.log" 2>&1; grep -q 'ALL DONE' "$U/Saved/$2" 2>/dev/null || { echo "Unreal step $1 failed:"; tail -15 "$U/Saved/$2" "$U/Saved/$2.log"; exit 1; }; }
# ---- scene: only again when the .blend or these scripts changed
SUM=$(python3 "$U/helper.py" sum "$B" "$U/export_scene.py" "$U/build_level.py" "$REEL_EXPOSURE $REEL_SKY $REEL_SIZE") || exit 1
if [ "$(cat "$U/Saved/scene.sum" 2>/dev/null)" != "$SUM" ]; then
  export REEL_SRC="$U/src"; rm -f "$U/Saved/scene.sum"; t=$SECONDS
  blender -b "$B" --python-exit-code 1 --python "$U/export_scene.py" -- "$REEL_SRC" </dev/null 2>&1 | grep -E '^EXPORT|^LOST|Error|line ' ; [ "${PIPESTATUS[0]}" = 0 ] || exit 1
  py build_level.py build.txt; grep -o "LOST .*" "$U/Saved/build.txt"; echo "$SUM" >"$U/Saved/scene.sum"; echo "scene built in Unreal, $((SECONDS-t)) s"
fi
# ---- frames that are still missing, grouped into stretches
read -r N REEL_RUNS REEL_SIZE < <(python3 "$U/helper.py" missing "$U/src/scene.json" "$O" "$3" "$5"); export REEL_RUNS REEL_SIZE REEL_SAMPLES=$4; [ -n "$N" ] || exit 1
[ "$N" = 0 ] && { echo "all frames already there"; exit 0; }
T=$(mktemp -d "$O/.part_XXXX"); export REEL_OUT="$T"; py queue.py queue.txt; t=$SECONDS
"$ED" "$P" /Game/Reel/L_Reel -game -RenderOffscreen -unattended -nosplash -nosound -NoLoadingScreen -MoviePipelineConfig="$U/Saved/MovieRenderPipeline/QueueManifest.utxt" </dev/null >"$U/Saved/render.log" 2>&1
collect; echo "SHOT $n of $N frames in $((SECONDS-t)) s with Unreal"; [ $n = $N ] || { grep -E 'Error:' "$U/Saved/render.log" | tail -8; exit 1; }
