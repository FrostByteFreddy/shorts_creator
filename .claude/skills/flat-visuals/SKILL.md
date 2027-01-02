---
name: flat-visuals
description: ALWAYS use `flat-visuals` FIRST for the look of every explainer, documentary, mystery or story video made with three.js, on any topic, before writing a `scene.js` or choosing between flat and 3D. ALWAYS use it when the user says a video looks cheap, like a 3D program, boring, samey, or when people or rooms look bad. Covers the choice of style, a place that is really that place, people who act, not repeating the hero picture, secrets the picture must keep, movement, words, sound, and the toolkit `kit/flat.js`. Inside cells and molecules in real 3D: `science-visuals`. What happens: `story-structure`. Sentences: `script-voice`. Files and shot list: `video-script`.
---

# Pictures that look designed

## Where this comes from
Five rounds with two strict reviewers (Gemini, codex), January 2027. They saw our films as evidence, answered apart from each other, then tore each other's list apart, and judged test pictures without knowing which was ours.
- The same picture in four styles, blind: **flat drawing 7 of 10 from both, realistic 3D 1 and 3, last from both.** Eleven rounds of polishing details in realistic 3D had changed nothing (5 and 6 of 10).
- Reason: simple shapes look intended in a flat picture and unfinished in a 3D one. Code draws simple shapes.
- A flat picture alone does not make a good film. The first flat film got 4 and 6. What was missing then is parts 2 to 7 below, and that is where the work belongs.
- Scores move by 1 from run to run. One number proves nothing, the same complaint from both does.

## 1. Style
- ALWAYS flat (`kit/flat.js`), unless the thing itself can only be understood in space (a knot, a pocket in a protein, an orbit). Then 3D for that shot only.
- Everything in one film comes from one list at the top of `scene.js`: 5 to 7 colours, each with one meaning. Bright red or orange only for what the story is about.
- No pure black, no pure white. Shadows get a colour, light another one, both chosen for THIS topic (violet suits a mine, on bread it looks like mould). Far things paler and closer to the sky.
- Every large surface gets its material (`feel`) and a lit edge (`rim`), always from the upper left. Shadows only where something really lies on something.
- The picture goes on outside its frame. Never an object floating in an empty middle.

## 2. A place that is that place
The reviewers' sharpest point: our swamp in Louisiana had desert hills, because hills were quick.
- Before drawing, write FIVE things one sees only there and then (plants, skyline, roofs, tools, clothes, light). At least three are in the first wide picture. Look them up, do not guess.
- NEVER take sky, sun, hills or trees from another film. A new topic gets a new horizon and a new palette.
- Topic without a place (bread, money, sleep)? Then the five things belong to the SUBJECT: what the crust does, what the counter and the ledger looked like that year. The thing itself is the place, and one goes into it.
- Close things need their details: a house has a door, a pump a spout, a form has real fields.

## 3. People do something
- Use `who` and give every figure an action of the sentence: pulls, shovels, eats, jumps back. Standing in a row only when the row is the point, like a queue that grows round the block. Then no two people alike in pose, distance and clothes.
- The moment that matters is seen CLOSE: hand on the switch, two people at the stuck drill. Figure at least a third of the picture high. Tiny people only for scale.
- Show it on the body before anybody explains it: lean back, arms up, stop.

## 4. Every picture earns its place
Write for each shot: what is different at its end? No answer = cut it.
- The hero picture (the cut through the ground, the map, the balance) may return as often as the explanation needs, if each time something NEW has visibly happened in it. Coming back only because nothing else is there = another view: from above, from inside, very close.
- Something one cannot see (heat, moisture, debt, panic) gets ONE image before anything is drawn, and keeps it to the end. Going close? Show first where on the big thing we are.
- Time jumps are marked the same way each time: clock, calendar, or the light.
- Sizes change because the camera TRAVELS (part 5), not because of a cut. Same picture twice only if the comparison is the point, like first and last.
- No still longer than 3 seconds unless it is silence on purpose.
- What the voice compares, the picture SHOWS: thirty-five football pitches are drawn and fall in. A "maybe" is shown too: push the map by one room and the dot lies outside.
- Records, numbers, two accounts of the same thing: draw the evidence and let it change in front of the viewer (a line is written, a stamp lands, two maps slide over each other). Begin close on the line that matters, then pull back. Each account gets its own picture, and what is missing is shown as missing.
- A model or an invented form must not pass for a real document: simple, no fake signatures or file numbers. What is ours goes into `facts.md`.
- Do not draw the noun of every sentence. Show cause, change, size, place.

## 5. One take, one place
The user's wish after the first drafts looked like a row of standing pictures: like the series "Adolescence", one scene is one shot, and the same places come back.
- Build ONE world for the film and put everything into it at its real place: the rig on the lake, the mine under it, the hall in one of the rooms of the mine. Then fly through it with one camera path over the whole film. In `08_the_lake_that_vanished`: `PATH`, `fly(t)`, `K_` (place in the land) and `G_` (place in a room).
- A cut only when the film leaves the place: a map, a document, a photo, another year. Come back to the same spot afterwards.
- A big room inside a small one: draw it large, set it into the room with a scale, and swap it behind a dark `veil` while the camera goes through the wall. Keep the rooms where they are, one learns the way.
- The camera alone is not movement. In every shot somebody or something ACTS: climbs the ladder, turns the tongs, the house sinks, a hand lays one map on the other and draws the ring.
- Measure it: how much of the picture changes within 0.2 seconds. The lake film went from 14 % to 22 %. Maps and papers were the stillest, so a hand works on them.
- Reviewers who see stills ask for more cuts and sizes. Do not follow that, the long take is the user's decision.
- Real material (photos, maps, satellite) comes with `./studio find` and `get`, see `docs/material.md`, always with its label in the picture.

## 6. Keep the secret, if there is one
Not every topic is a mystery. Without one, only the second point counts.
- Write down what the viewer must not know yet, and until which shot. Then check EVERY earlier picture for it: what is visible at the edge, underground, in the background? We showed the mine before the question, and the leak before "nobody knows who made it".
- Things keep their place, number and name through the film: three levels stay three levels, a rig is never also a tower and a platform.

## 7. Words, movement, sound
- Two kinds of words: `head` for place, date, number, `text` for names of things. At most five words. Real things (form, ledger, headline) may carry more. `pin` keeps them in one corner in all shots. Check the FIRST and LAST frame of every shot: word cut off, word on something of the same colour, ground ending before the edge of the picture.
- Nothing starts or stops like a machine: `out` for what arrives, `into` for what falls or leaves, `spring` for what lands. Brothers start one after another (`row`).
- The camera moves for a reason: falling with the thing, pulling back to show the size. A zoom is no replacement for something happening.
- Sound fits weight and material: heavy things low and slow, a crust cracks, a bolt clicks. Serious films: no `pop`, `bonk`, `blip`, and `loud` at most for the one big moment. One quiet background of the place (`water soft`, `room`, `birds`) under every scene. Not every movement gets a sound.
- Every shot is a place, and the place has an echo: `"space"` in the shot (`open` outside, `hall`, `close` paper and hands, `under` water). The same echo everywhere was the first thing both reviewers heard.
- Silence is a sound too: after the big moment 2 to 3 seconds with the quiet background of the place only, no voice, no music. Not completely empty either, that sounds like a fault.
- Made-up sounds are good enough for switches, clicks, hums, low thuds. Birds, water, engines, metal, footsteps never sound real: use recordings in `assets/sounds/NAME.mp3` (they replace the made-up one of that name). Ask before each download.
- For a listening test export stereo and with room at the top (`-ac 2 -b:a 192k`), or the reviewer judges the export, not the film. Only `agy` can hear.
- Music follows the story: `"bed": {"key": "D", "first": "calm", "moods": {"shot": "uneasy"}}` in `script.json`, moods `calm uneasy driven sad warm none`. `none` right before the sentence that matters. Or a real song with `music`.

## Not rules
One reviewer wanted quotas: four kinds of shots, silence twice, four sounds a minute. The other showed good films that break each of them. So: no quotas. Ask what the moment needs.

## A new film starts where the last good one ended
The supermarket film began evenly lit, always at the same distance, people standing in profile. The user saw it at once: all improvements thrown out of the window. Nothing of the lake film had been carried over except the code.
- Before all shots are built: three key pictures of the new film next to three of the last film the user liked, on one sheet. Worse in light, size or action? Work on those first.
- **Light tells where to look.** One dark layer (`tint: true`) behind the people, warm light on the one it is about, one glowing thing in the distance. Darker with fear, brighter with relief.
- **Size**: each minute at least once very wide and once so close that a face, a hand or a word fills a third of the picture. The camera travels there, no cut.
- **Something in front**: dark goods, leaves, a rail before the lens. It gives depth and makes the viewer watch in secret.
- **Hands and heads act**: things are held, put down and handed over, never simply there. `who({ eye })` and `.turn(k, blink)`: who looks at whom is half of every joke.
- Many small colourful things (shelves, crowds) get at most four quiet colours, so that the one person stands out.

## Order of work
1. List of colours, five things of the place, list of secrets.
2. The three hardest shots as single pictures, before the rest. Not good? Change the style now, not in round nine.
3. All shots rough, three pictures each on one sheet. Look at it as if it were somebody else's.
4. Cold reader for the text (`story-structure`).
5. Draft to both reviewers with `./studio review VIDEO` (50 rules, `docs/rating_rules.md`). The same complaint from both = a habit: write it down here.
6. Next round: ONE habit, changed in all shots, never a list of single comments. Keep it only if `./studio compare VIDEO OLD NEW` is won, and `./studio viewer VIDEO` understands no less. Otherwise go back. Faults stay in `faults.json` until they are gone. Why: `docs/rating_rules.md`, last part.
The storyboard may show the real pictures: `PICTURES = from_scene(Path(__file__).parent)` from `kit/draw.py`.

## Toolkit `kit/flat.js`   (`import { ... } from '/files/flat.js'`, x right, z up, bigger y = further back)
| | |
|---|---|
| outlines | `smooth rect round lump wavy above moved`, lists of `[x, z]` |
| `sheet(name, points, colour or [top, low], parent, y, { feel, size, rim, shade, edge, holes, alpha, tint })` | one shape. `feel`: paper rock salt water wall none. `.set(points, holes)` every frame for water, holes, growing things. `tint: true` = coloured glass: night, clear water |
| `line` `.draw(to, from)` `.head(k)` · `struts` · `many` `.put(i, x, z, size, angle)` | strokes that draw themselves, towers and rails, drops and stones |
| `shine` | light, `.fade(k)` |
| `word` `tag` `pin` | words, words with a line to a thing, fixed place in the picture |
| `who({ coat, legs, skin, hat, lamp })` `.pose({ x, z, size, walk, speed, face, arm, arm2, bend, bend2, lean, sit, squat })` | people. `.hand.add(thing)` |
| `view(t => [x, z, width])` | camera: middle and WIDTH of the picture. 16:9 height = width × 0.56. ALWAYS work out whether the top fits |
| `sunkBelow(group, z)` | hides what sinks into the ground |
| `photo` `picture` `shores` | real photos (`soft` = melting edges), pictures, coast lines from `./studio get` |
Example: `videos/08_the_lake_that_vanished`. `look.blur` and `look.bloom` 0.

## Traps
- Words in front stand nearer to the camera than the picture. Use `pin`, not guessed numbers.
- Every pose, rotation and light that one shot changes must be set in every shot that shows the thing. The build says "looks different when it is drawn a second time".
- State that goes on over several shots (water level, what is broken, what has sunk) is written down per shot and compared. Gemini saw a flooded level dry again twelve seconds later, we did not.
- A thing fixed to another tilts with it: the drill stood upright in a falling tower.
- Things that pass by again and again (pillars in a drive) must come back far outside the picture, else they jump in the middle of it.
- Holes of a `sheet` must not touch each other.
- Yellow light over blue glass turns green: colour the glass towards blue.
- The font for `text` comes from the PC, `head` (Anton) from the project. On another PC the text may look slightly different.

## Say honestly
Reviewers see still pictures or a small film. Whether it is exciting, whether the voice sounds human, only a person can say.
