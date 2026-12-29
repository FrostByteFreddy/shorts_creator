---
name: photoreal-car-scene
description: ALWAYS use this skill when building or changing a car, street, courtyard or environment in Blender that should look real, including asphalt, puddles, buildings, leaves, wheels, stance and paint, or when the user says it looks "animated", fake, too smooth or unfinished. Covers which assets to start from and the realism fixes that worked.
---

# Photoreal car scenes

Target: "We're aiming for realism here" and "AS MUCH DETAIL AS POSSIBLE".

## Start from real things
- For a hero car or building, ALWAYS start from a good existing model or scan. The self-modelled street and car got "what the fuck is that model, rough edges everywhere". Scripted modelling suits concepts, props and fillers.
- ALWAYS look at real photos first instead of "guessing what looks good". Take real dimensions and check them.
- Before any download, ask with file name, source and size. Mind the licence if anything gets published.
- Worked example in the repo: the RS6 snow scene, `scripts/rs6_*.py`.

## Reference pictures from agy: ALWAYS, for every scene
Added after agy's pictures showed at once why the snow on a bumper looked fake.
1. As soon as there is a rough still per shot, let `agy` generate one photorealistic reference PER SHOT, before detailing and before any long render. The reference is an edit of our own render: same framing, camera, light and plate, changed only where it does not look like a photo.
2. In the same call ask for a blunt verdict: does it look real, and what are the 2-3 biggest differences (where, what, size)?
3. Save them in `renders/<project>/refs/ref_NNNN.png` and show the user the render and reference side by side. Their OK on the references sets the target.
4. Rebuild the differences in 3D, render the same frames, compare side by side again. Never paste generated images into the video.
5. Repeat the verdict after every big look change. Do not start a draft on a look that nobody has judged.

How to call it (one folder per 2-3 frames, calls in parallel, about 4 minutes):
`cd DIR && agy --mode accept-edits --add-dir DIR --print-timeout 275s -p "PROMPT"`
Put `render_NNNN.png` files and one approved picture (`style_target.png`) into DIR, and write the user's dislikes into the prompt. Give it only the renders, no personal details.
agy has an image quota: on 2026-12-30 it stopped after 11 pictures (error 429, reset about 5 hours later). Do the most important shots first.
The references are generated, not photos: check facts (lamp shape, badges, plate font) against real photos.

## Ground: the part that gives it away
- Procedural asphalt was rejected twice as "too smooth". Use a scanned texture with REAL displacement and adaptive dicing (turn the normal map into height if the scan has none).
- Puddles need ripples (wind plus drip rings) and should drift slightly in video. A flat mirror looks fake.
- For sharp masks such as puddle edges use Map Range, not ColorRamp. ColorRamp is too coarse and leaves white rings.

## The car must stand on the ground
- ALWAYS measure the tyre-to-ground gap on all four wheels. An 18 mm gap was noticed at once as "not standing".
- Flatten the tyre contact patch slightly and keep a contact shadow.
- Liked: lowered, 20 inch chrome wheels, slight camber, blacked-out trim, smoked lights.

## Surroundings
- Romanian bloc courtyard at night after rain: lit windows with depth, weathered facades, cables, balconies, wet leaves on the ground and car, water beads on the paint.
- No other cars. No leaves hanging in the air.
- Look in ALL directions the cameras will see. Rear shots once showed bare horizon, and eight more blocs fixed it.
- Black windows hide the missing driver.

## Modelling by script
- Smooth car body: one mathematical surface, with windows, lamps and gaps cut in exactly.
- Preview close-ups at full resolution before calling it done. Jagged edges do not show in small previews.
- If half the car is mirrored, flipped normals turn glass black. Use the Backfacing output to correct the IOR.
- When an artefact's cause is unclear, switch material inputs off one by one instead of guessing.

## Order of work
One finished still first. Animate only after the user approves the look, and then leave approved parts alone. For light, use `night-car-lighting`.
