#!/bin/bash
# forest -> animation -> evening look = build/rs6_final.blend
set -e -o pipefail; cd "$(dirname "$0")/.."; . ./env.sh; b(){ blender -b "$1" --python-exit-code 1 --python "$2" 2>&1 | grep -E 'CHECK (prob|look|cuts|saved|snow|grid|lumps|grains)|Error:|line '; }
b build/rs6_ready.blend scripts/rs6_forest.py; b build/rs6_forest.blend scripts/rs6_anim.py; b build/rs6_anim.blend scripts/rs6_snow.py; b build/rs6_snow.blend scripts/rs6_look.py
