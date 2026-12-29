---
name: night-car-lighting
description: ALWAYS use this skill when lighting a car in Blender, especially night scenes, black or dark paint, headlights, tail lights, hazards, streetlamps, wet ground or studio car shots, and when the user says a light looks weird, too bright, pink or fake. Use BEFORE the generic lighting skill. Has the tested light setup and values from the approved W140 night scene.
---

# Lighting cars, especially at night

## Principles
- Every visible light needs a source in the scene: streetlamp, stairwell, windows, the car itself. No purple neon, no fog wall.
- Contrast warm against cool: orange sodium `(1, .50, .16)` against cool skylight `(.62, .76, 1)`.
- Black paint shows only what it reflects. Give it LONG soft area lights to draw the shoulder line, not more brightness.
- One clear key. A second bright streetlamp behind the car was "WAYYY too bright".
- Chrome looks black in a dark studio. Give it a lit backdrop gradient to reflect.

## Approved night setup (watts, metres, nose at -X, car about 5 m long)
| Light | Setup |
|---|---|
| Streetlamp key | sodium, 1500 W, 6.6 m high, behind and slightly beside the car |
| Far streetlamp | sodium, 900 W, in the background |
| Facade wash | 3 sodium spots, 1500 W, so the roofline stands out against the buildings |
| Skyglow side | area 9 x 2.2 m, 700 W, cool, 9.5 m to the side: draws the shoulder line |
| Window rim | area 7 x 1.6 m, 420 W, warm `(1, .62, .32)`, from the other side |
| Front glow | area 5 x 1.1 m, 230 W, near white |
| Wheel strips | areas, 110 W and 70 W, wheels only |
| Mist | volume density .0016, anisotropy .55. Any more looks like fog |

View: AgX, "Medium High Contrast", exposure .45. Bloom strength .08 and light streaks .005, no more.

## Helper lights must stay hidden
- ALWAYS use light linking (`light_linking.receiver_collection`) so softboxes hit only the car, or only the wheels.
- Set `visible_camera = False` on helpers, and `visible_glossy = False` on lamps that would show up as discs in reflections.
- ALWAYS check every camera angle. A helper that looks good from the front turned the doors silver from behind. Fade it out per shot (rear shots: FRONT 0, FILL .45).

## Headlights
- Halogen look: bright bulbs INSIDE the reflectors plus one soft spot per lamp (about 75 W, 58 degrees, fully soft edge).
- On the drop: 2.6x brightness, decaying over about half a beat.

## Tail lights and hazards
- An evenly glowing lens looks fake. Build two small hot spots per side with a soft halo, fine vertical ribs (2.4 mm) and a chamber wall between them.
- Deep red `(1, .014, .001)`. If the core turns pink it is too strong, so turn it down. Smoked dark lenses are the approved "bad ass" look.
- No plain black areas in the lamp ("looks like duct tape"): use ribbed smoked plastic and let a little red bleed into it, never brighter than the red below.
- The number plate must not be the brightest thing on the car.
- Hazards: light the INNER indicator lens. A bulb behind the wrong surface was invisible, and that went unnoticed for several drafts.

## Changing light over time
Keep one function `cue(beat)` that returns multipliers per light group (HEAD, KEY, FILL, TAIL ...) and keyframe from it. Hold values steady inside a shot. See `scripts/rs6_anim.py`; the evening light is in `scripts/rs6_look.py`.

## Before showing it
Render one frame per shot plus a sharp close-up of every lamp that is on. Look for pink cores, visible discs, silver panels, empty black areas and lights that do not show.
