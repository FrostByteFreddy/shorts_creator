#!/bin/bash
# scripts/get_assets.sh rs6 [check]    free Poly Haven files (CC0) for a car scene -> assets/polyhaven, then lists what you have to get yourself. check = only look
cd "$(dirname "$0")/.." || exit 1; . ./env.sh; mkdir -p assets/{polyhaven,music,rs6,sketchfab} build renders
case $1 in
 rs6) PH="blend:fir_tree_01:2k blend:fir_sapling_medium:2k blend:snow_02:4k blend:snow_05:4k hdri:rural_winter_roadside:4k"
   OWN="assets/sketchfab/rs6_c6/rs6.glb|car model, download as GLB: https://sketchfab.com/3d-models/2009-audi-rs6-63719bba5217434c94fed1ee7a985142
assets/music/cigarettes_cut.wav|your own song cut, 25 s at 144 BPM starting on a beat (or change the numbers at the top of scripts/rs6_anim.py)";;
 *) sed -n 2p scripts/get_assets.sh; exit 1;; esac
[ "$2" = check ] || python3 scripts/ph_get.py $PH || exit 1
bad=0; while IFS='|' read -r f how; do if [ -s "$f" ]; then echo "OK       $f"; else echo "MISSING  $f"; echo "         $how"; bad=1; fi; done <<<"$OWN"; exit $bad
