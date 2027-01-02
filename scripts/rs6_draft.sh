#!/bin/bash
# half-size draft with music -> renders/rs6/draft.mp4; run again to resume
set -e -o pipefail; cd "$(dirname "$0")/.."; . ./env.sh; D=renders/rs6/draft
nice -n 10 blender -b build/rs6_final.blend --python-exit-code 1 --python scripts/rs6_frames.py -- "$PWD/$D" 50 12 1-750 2>&1 | grep --line-buffered -E 'CHECK|Error' || [ "${PIPESTATUS[0]}" = 0 ]
N=$(ls $D/[0-9][0-9][0-9][0-9].png | wc -l); [ "$N" -eq 750 ] || { echo "only $N frames"; exit 1; }
ffmpeg -y -v error -framerate 30 -i $D/%04d.png -i assets/music/cigarettes_cut.wav -vf noise=alls=5:allf=t -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -c:a aac -b:a 256k -shortest -movflags +faststart renders/rs6/draft.mp4
python3 .claude/skills/beat-synced-video/scripts/beat_check.py renders/rs6/draft.mp4 --bpm 144 --cuts 64,126,176,239,314,364,414,464,514,564,614
