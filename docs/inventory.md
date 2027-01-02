# Inventory: what the studio can do and how each part is checked

Last full pass: 30 December 2026. Update this when a part is added, or when a check is added or dropped.

`unit` = `python3 -m unittest discover tests` (no Blender, about 30 s) · `cubes` = `python3 tests/real_cubes.py` (real Blender, tiny pictures, about a minute) · `click` = tried in the browser

## Making a video

| Part | Checked by |
|---|---|
| New: car (RS6), small music reel, explainer, copy of another one | unit (all but the RS6 render), cubes, click (copy) |
| Delete: moves to `.studio/trash`, not while rendering | unit, click |
| Motion preview, solid and lit | cubes (size, fps, frame count, right subject in every shot, sound length, beat) |
| Stills, one per shot or chosen frames | cubes, click |
| Draft, test frames, final; the final keeps the test frames | cubes, click |
| Sizes 9:16, 16:9, square; 24, 30, 60 fps | cubes |
| Explainer without a voice | cubes |
| Explainer with voice and captions | by hand with `02_tower_crane` |
| Beat check | cubes (cuts on a kick at 480 BPM) |
| Real material (`find`, `get`): licences, credits, broken answers, names | unit (invented answers, no internet) |
| Two reviewers (`review`): tables, sums, older rounds, one missing | unit (stand-ins for agy and codex) |
| three.js scenes: draft, same picture every time, a scene can switch between Blender and three.js | unit, cubes, click (`05_what_if_you_fell_through_the_earth`) |
| Unreal through the studio (cube reel: look and draft) | by hand, 30 December 2026 |
| The complete RS6 reel through the studio | **not checked yet**: every building step ran, the renders did not |
| Mac | **not checked yet** |

## Story, script and sound

| Part | Checked by |
|---|---|
| Eight types of scripts, long and short beats; an old video can get a story | unit |
| Story page: type, length, answers, idea, beats, switching the type keeps the answers, save | unit, click |
| Order Story, Storyboard, Draft is locked until approved | unit, click (in a separate test studio) |
| Pictures, cuts and sounds next to the text, silence, wrong input is explained | unit, click |
| Changing pictures does not record the voice again | unit |
| Storyboard with sound from the shot list; a short video and a film | unit, click (both, the film has 41 shots) |
| Cameras of a three.js scene found by the name of the shot | click (one cube) |
| The same for Blender (`kit/cuts.py`) | **not checked yet** |
| Flat pictures (`kit/flat.js`): layers stay apart however far the camera is | unit, by eye (`08_the_lake_that_vanished`) |
| Storyboard from the real pictures of a flat scene (`from_scene` in `kit/draw.py`) | unit, click |
| Own music by moods (`pipeline/bed.py`): length, goes quiet at `none` | unit; **how it sounds has to be judged by ear** |
| 54 made-up sounds: each makes a sound, they differ; echo per shot (`space`) | unit (wrong `space` is explained), measured; **how they sound has to be judged by ear** |
| "Let Claude fill in" (sends a comment) | click. "Let Claude write it" uses the same code, **not clicked** |

## Films and the cast

| Part | Checked by |
|---|---|
| A video becomes a film, scenes come, go and join, one text for all | unit, click |
| Storyboard with the real voice, only changed scenes are spoken again | unit, click (10 scenes, 9 min 54 s) |
| Storyboard player: jump, play, captions, scenes in the timeline, mark in the picture | click |
| Scenes tab, open a scene and go back | click |
| Characters shared between videos, approved scenes keep their version | unit; the page has no Cast panel yet |
| Draft and final of the whole film: scenes joined at exact lengths, one voice, one music, unchanged scenes keep their frames | unit, cubes (one Blender and one three.js scene) |
| The same with a real film: draft of 8 scenes, 4534 frames, 2 min 31 s, played in the page | click (`05_what_if_you_fell_through_the_earth`) |
| Look-over for blunders: an arm in a cube is found, with its second in the film | cubes, click |
| Final of a real film: 3377 frames in full HD, 4 min 50 s beside another render, colours, length, loudness and picture checked, played in the page | click (`05_what_if_you_fell_through_the_earth`) |

## Working with it

| Part | Checked by |
|---|---|
| The studio starts again with new code while a page is open: clicks wait, new lists arrive, an old page reloads itself but never with unsaved text, every failed click says so | unit (`tests/test_reconnect.py`, server side), click (headless Brave) |
| Stop, continue from finished frames, queue, waiting for foreign renders | unit, click |
| Approve, take back, the final waits for the draft | unit, cubes, click |
| Outdated results and why | unit, click |
| After a change only the frames where it shows are rendered, two are checked against the old ones (Blender only; scenes with simulations or particles render everything) | unit, cubes, click |
| Voice and sound in the timeline, the line being read lights up | click |
| History: save, name, go back, Step Backward and Forward | unit, click |
| Compare two results | click |
| Comments: mark in the picture, send, answer, reopen, delete, for a moment or the whole step, also on sound, unsent text stays with its step | unit, click |
| Settings per video, preferences for all, presets | unit, click |
| Song upload, tempo, plate, optional steps | unit, click |
| Script editor, asks what to keep when someone else changed the file | unit, click |
| Cleaning up old frames, log | unit, click |
| Zoom, hand, timeline, keyboard, menus, panels, tabs | click |
| Changing the engine of an explainer adds the starter scene it needs, never overwrites one | unit |
| The page starts itself again after changes in `app/` | by hand |
| Sources as a table with links, tabs come back after a reload, engine in the New Video window | click |
| Terminal commands | unit |
| Only this PC and this page may use the server | unit |

## Material, reviews, own voice

| Part | Checked by |
|---|---|
| `./studio find` and `get`: maps, land, satellite, photos, recordings, with licence and credits | by hand, used in `08_the_lake_that_vanished` |
| `./studio review`: draft and 50 rules to Gemini and codex, scores kept per round | by hand, three rounds. Scores swing by a few points |
| `./studio compare`, `./studio viewer`: reading answers, counting, both orders, traps | unit (`tests/test_judge.py`). The judge itself: same round twice must come out as no difference |
| My Voice: name, permission, recording sentence by sentence, checks for short, quiet and noisy takes, delete | unit, click with an artificial tone. **Not with a real microphone** |
| Speaking with the own voice (`voice/`, `pipeline/own_voice.py`) | **not run yet, the model is not installed** |
