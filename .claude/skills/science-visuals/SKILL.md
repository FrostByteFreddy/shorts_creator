---
name: science-visuals
description: ALWAYS use `science-visuals` when something small is shown in real 3D with three.js: cells, chromosomes, proteins, molecules, a look through the microscope. ALWAYS read `flat-visuals` first, it decides between flat and 3D, and rooms, people and places are drawn flat. Also use it when the user says visuals look bad, flat, simple, cheap or boring, or that a film is confusing to watch. Covers zooming into things, depth, light, crowds, movement, colour roles and the toolkit `kit/micro.js`. Story first: `story-structure`. Shot list: `video-script`.
---

# Pictures that carry an explanation

**Since January 2027 flat drawing is the standard (`flat-visuals`).** What follows is for shots that need real space.

The first version of the pill film had single plastic capsules in front of a flat dark wall. The user: "these animations suck". Every rule here fixes something that was wrong there.

## 1. One journey, not a row of slides
- **Go INTO things.** Room → microscope → light on the slide → chromosomes → cell → protein → molecule. The viewer then always knows where they are and how small it is. Cut to a smaller world only if the picture before showed the door to it.
- A zoom through: the camera speeds up towards a bright or plain spot, the spot fills the picture, the next world starts out of focus and gets sharp. About one second. Keep position, direction and colour over the join.
- The thing of the last shot is the start of the next one: scattered chromosomes SORT THEMSELVES into pairs, no cut to a finished row.
- Zooms are for changes of scale. Everything else stays a hard cut.

## 2. Every picture has three depths
1. In front: dust or something large and blurred.
2. The one thing it is about: sharp, brightest, warmest or most saturated.
3. Behind: more of the same world, duller, darker, blurred.
Never a flat wall. `look.blur` .3 in rooms, .6 to .9 in small worlds. Depth of field shows where to look, so no arrows are needed.

## 3. Small things behave like small things
From "Design principles for molecular animation" (sources below):
- Nothing ever stands still. Everything jitters and drifts.
- Many copies, not one. Most of them do nothing.
- Most meetings fail. Show a miss before the hit.
- Molecules do not fly in from far away like rockets. Short ways, wandering.
- Crowded, not empty.
- Two surfaces never pass through each other where something binds.

## 4. Real shapes
- Chromosome: two arms, pinched, ridged. Protein: lumpy, with lobes and a real slot. Drug: its real structural formula. An expert sees it at once, everybody else feels it.
- ALWAYS check molecules against the official formula: `python3 tests/molecules.py`, add new ones there. Two of six from memory were wrong.
- Things the voice calls different must LOOK different: other outline, not only another colour.
- A part that was added to a thing stays on it in every later scene.
- Say in `facts.md` what is drawn from memory and what is not to scale.

## 5. One colour = one role, for the whole film
Write the list first. Pill film: green glow = switched on, yellow = brake and everything that fits its pocket, red = ill or foreign, blue = the protein. Background always less saturated than the roles.

## 6. Light
- Edges catch light (`skin`), so things stand out from the dark.
- No jumps from dark to white between shots. Stay in one range of brightness for the whole film.
- Glow only where it means something. White faces or benches that bloom = lamp too strong.
- Turn the sun with the camera when it goes round to the back (`W.key(camera)`).

## 7. Rooms
- ALWAYS try to tell it with things first: a bench with two coats on their hooks, cut-outs sliding over a table, a capsule on a sill, a glass half empty. Figures built from code got 2 of 10 in four reviews, whatever their faces looked like. If somebody has to be there: small, far away, dark against the light (`person` from the pill film's `parts.js`).
- Things have a history too. Look up what it looked like THEN: the pill of the film was a capsule at first, tablets came later. An expert sees that at once.
- ALWAYS light rooms with `W.mood`: dark room, light from a window or lamp behind or beside, bright edge on people. A bare bright box looks like a toy.
- Every room gets the things of its time and place (1960: wood, green lamp, slide box; 1990: glass board with formulas). Never the same shelf twice.
- People DO the thing the voice talks about. No joke falls (somebody tipping over) in serious films: show what stops, such as organs as lights and a heartbeat line going flat.

## A narrator on screen
- `teller` from `kit/teller.js`: a drop of water with eyes, brows, hands, and a mouth that follows the voice. ALWAYS think of it when the voice has a thought and nothing happens in the picture: a question, a doubt, "nobody knows". It looks at the thing, then at the viewer.
- Four or five short appearances in four minutes. Small, beside the thing, in an empty part of the picture, whole body inside the frame to the last picture of the shot.
- NEVER where somebody is ill or dies, or next to patient numbers.
- Tried in the pill film and taken out again (`NARRATOR = false` in its `parts.js`): both reviewers found a cartoon drop wrong for a serious film about cancer. Good for lighter topics and experiments. ALWAYS compare one version with and one without.
- Give it a reason in the story (here: it began with tap water and ends with a glass of water). Another film may need another figure, built the same way.
- Show the thing that is measured instead of a crowd of figures: 54 tubes of blood say "blood counts", 54 small people do not.

## 8. No captions in films
Off for films. Put a word in the picture only if the voice needs it: names of things, years, 9 and 22. `label` draws on layer 1, which stays sharp and in front. Keep it inside the picture to the last frame of the shot. ALWAYS use `hud` for dates, places and names: fixed place of the picture, the same corner for all dates. Two things that are compared stand side by side, each with its word.

## Toolkit `kit/micro.js` (`import { ... } from '/files/micro.js'`)
`deep` background · `dust` · `skin` edge light, glass · `halo` · `blob` · `cell` · `chrom`, `plain` · `threads` · `dna` · `protein` (`lamp`, `pocket`, `dim`) · `lumpOf` · `beads` · `Mol`, `imatinib`, `asciminib`, `atp`, `molecule` (`part(i, k)` grows a part) · `burst` · `jitter`. Camera as a function of time: `go` in the pill film's `parts.js`. Example with everything: `videos/06_the_pill_that_should_not_have_worked`.

## Hands, bodies, trees
- `soft(name, [[a, b, r, r2], ...], mat, parent, { melt })` from `kit/soft.js`: limbs that flow into one skin. ALWAYS use it for bodies and animals, never separate balls and tubes.
- `hand(p, mat, { side, bend, sleeve, cuff })` from `kit/soft.js`, `.reach(point, [rx, ry, rz], 'tip' | 'pinch')` puts the fingertip on a point. A hand that pushes a card shows a person without a face. If it cannot grip a small thing believably, leave it out: full dish, cut, empty dish tells the same.
- `tree(parent, [x, y, 0], { seed, tall, leaves, bark })` from `kit/tree.js`, `.leaf(size, colour)` for seasons, `.sway(t)`.

## Traps
- Chromosomes: the two halves close together, or one chromosome looks like two.
- Glass does not count for depth of field: it is blurred like what is behind it. Lower `look.blur`, or make it opaque (water drops).
- Signs need `depthTest` and `depthWrite`, or they are blurred too.
- `draw(t)` must set light and `look` again in EVERY shot, otherwise a frame depends on the one before.
- The camera goes in close: check that no head is cut off and nothing stands in the way.

- A picture all white or black: one pixel is NaN, and the blur spreads it. In shaders clamp before `pow`. Hide things one by one to find it.

## Second opinions
Render the whole film small (half size, 10 pictures a second, with voice), give it to `agy` under about 6 MB, and ask for numbers and the 12 changes that help most. Never tell them which number you want. Fix, repeat.

## Before showing it
Five pictures of every shot on one sheet, look at all of them: Is it clear within a second what to look at? Is anything flat, empty, cut off, overexposed? Does a face have both eyes? Then `build/look.jpg`.

Sources: [Design principles for molecular animation, Frontiers in Bioinformatics 2024](https://www.frontiersin.org/journals/bioinformatics/articles/10.3389/fbinf.2024.1353807/full). Only read as search summaries: [colour in molecular pictures, 2022](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9377702/), [Drew Berry on camera and colour](https://www.wehi.edu.au/about/history/drew-berry/), [six motion design transitions](https://schoolofmotion.com/blog/six-essential-motion-design-transitions-tutorial). The numbers for blur and timing are our own.
