#!/bin/bash
# scripts/rs6_from_zero.sh [CANTON NUMBER]    RS6 snow scene from the downloaded files to build/rs6_final.blend
set -e -o pipefail; cd "$(dirname "$0")/.."; . ./env.sh; mkdir -p build renders; scripts/get_assets.sh rs6 check
python3 scripts/swiss_arms.py; python3 scripts/swiss_plate.py "${1:-BE}" "${2:-5806}"
b() { blender -b "$@" 2>&1 | grep -E 'CHECK (prob|saved|look|snow)|Error:|line ' || [ "${PIPESTATUS[0]}" = 0 ]; }
b --factory-startup --python-exit-code 1 --python scripts/rs6_car.py; b build/rs6_black.blend --python-exit-code 1 --python scripts/rs6_detail.py; scripts/rs6_build.sh
echo "done: build/rs6_final.blend. Next: scripts/rs6_draft.sh"
