# Shorts creator
Makes vertical videos (1080x1920, 30 fps) by script: car reels cut to music, and explainer videos with voice, captions and sound. Everything runs headless from the project root.

## First thing in a new session
- `./setup.sh check` shows what is installed. If something needed is missing, explain it and let the user run `./setup.sh`.
- Read `config.env`. `VIDEO_TYPE` is what the user wants to make, `ENGINE` is `blender`, `unreal` or `three`. If the file is missing, let them run `./setup.sh`.
- If the user has no concrete idea yet, suggest 3 topics that fit `VIDEO_TYPE`.

## The studio (`./studio`)
- The web page the user works in. `./studio help` lists the same things for the terminal. ALWAYS render through it (`./studio run VIDEO STEP`, or the short `./reel`), never by calling blender by hand: then the user sees progress, versions and results.
- `reel.json` in `videos/ID/`: kind, title, song, own settings (`settings`), for cars the building chain (`chain`). Explainers also have `script.json`.
- Car reels run in `videos/ID/work/`, which looks like the project root to the scripts (own `build/` and `scripts/`, shared assets). Change `videos/ID/scripts/`, never the template in `scripts/`, unless the user wants every new reel to have it.
- Scripts read `REEL_FPS`, `REEL_BPM`, `REEL_SONG`, `REEL_SIZE` instead of fixed numbers. A setting a script mentions counts as its input.
- Work on the user's comments: skill `studio-feedback`. While the user works on a video, ALWAYS keep `./studio wait VIDEO` running in the background and start it again after every answer: the page shows whether somebody is listening. Approving is ALWAYS the user's job, never use `--force` or `approval` settings to get around it.
- The studio page starts itself again when a file in `app/*.py` changed and has no syntax error, so it never shows old code. Running renders go on.
- Changes in `app/`: run `python3 -m unittest discover tests`. Changes in `pipeline/`, `kit/` or `app/jobs.py`: also `python3 tests/real_cubes.py` (real Blender with tiny cubes). `docs/inventory.md` lists what is checked how.
- A change renders only the frames where it shows: `pipeline/prints.py` takes a fingerprint of everything in each frame. Things outside the view count too, because of shadows. So shrink to 0 or hide what a shot does not need, then later changes to it stay cheap.
- "Test" also means using the page like the user does, and looking at it while jobs run.
- ALWAYS test with cubes (`./studio new NAME reel`), never with the RS6 scene: it takes the whole PC of the user.

## Engine
- Scenes for Blender and Unreal are ALWAYS built in Blender by a Python script, the engine only decides who renders the frames.
- `three` (three.js) is for simple, non-realistic explainer and film scenes, never for cars. It draws `scene.js` instead of `scene.py`, in a headless browser without internet. A scene may have both files, the engine setting picks one. Without `scene.js` it falls back to Blender. Needs `./setup.sh` (three.js section) and a Chromium-type browser.
- `scene.js` returns `{shots, sound, draw(t)}`. `draw(t)` must depend on `t` only, never on the frame before or on chance (use `rnd` from `kit/kit.js`). `kit/teller.js` = a narrator on screen (a drop of water), its mouth follows the real voice. `kit/soft.js` = hands and bodies with one skin, `kit/tree.js` = trees with seasons. Shared parts of a film are js files in its folder, imported as `film/NAME.js`; characters need `cast/ID/build.js`.
- Draft and final of a three.js scene are looked over (`pipeline/look_over.js`): limbs through things, hands that miss, jumps. These become warnings. ALWAYS look at `build/look.jpg` of every scene yourself before you show a draft: all hands and faces enlarged, no rule knows how one holds a ticket. Thumbnails hide such things.
- `./reel VIDEO draft` follows `config.env`. For one run: `ENGINE=unreal ./reel VIDEO draft`.
- Any other .blend in Unreal: `UNREAL_ROOT=... unreal/render.sh SCENE.blend OUTDIR PERCENT SAMPLES FRAMES`.
- Unreal prints `LOST ...` lines for everything it could not take over (fog, calculated materials, light linking, particles, bending parts). ALWAYS pass these on to the user. Never claim both engines give the same picture.
- For photoreal car scenes recommend Blender: their look depends on exactly those lost things.

## Story, script, sound
- A new video begins with a type of script (`app/formats.json`: story, experiment, mystery, explainer, documentary, wildlife, eerie, product, reel) and `story.json`. Before writing anything: ALWAYS use `story-structure` for what happens and why. ALWAYS use `script-voice` for every spoken sentence. ALWAYS use `video-script` for the files, shots and storyboard. ALWAYS use `flat-visuals` before writing or changing a `scene.js`: flat drawing (`kit/flat.js`) is the standard, it beat realistic 3D in a blind test. `science-visuals` only for cells, proteins, molecules in real 3D (`kit/micro.js`). Films have no captions. No story goes to the user before the cold-reader test.
- Three approvals by the user: Story, Storyboard, Draft. They are locked in that order. Older videos without `story.json` work as before (menu Image, Begin with a Story).
- Lines of the script can carry shots: picture, size, cut, sound. Times come from `pipeline/shots.py`, so storyboard, scene and sound always fit. Silence is a line without text.
- Real material (maps, satellite, photos, recordings) without accounts: `./studio find` and `get`, sources and licences in `docs/material.md`. Anything not on that list: ask first.
- `./studio review VIDEO` gives a draft to Gemini and codex with the 50 rules of `docs/rating_rules.md`. codex sees only stills and hears nothing.
- The sum of the 50 rules swings by itself. Whether a round helped is decided by `./studio compare VIDEO OLD NEW` (blind, both orders), `./studio viewer VIDEO` (questions in `quiz.json`) and the list `faults.json`. One big change per round, go back if it does not win.
- Explainers and films: one scene is ONE long take in one place that is reused, people and things act in it (`flat-visuals`, part 5). Only car reels are cut to the music.
- The user's own voice: menu Edit, My Voice. Recordings stay in `assets/voices/` on this PC. The model runs in a container without network, `./setup.sh myvoice` loads about 9 GB, so ask first. Only the speaker's own voice, or with their permission.
- Music without a song: `"bed"` in `script.json`, made by `pipeline/bed.py`, follows moods per shot.
- `./studio check VIDEO` = what a program can say about the script. `./studio sounds` = all sounds. `pipeline/sound.py` makes them, loudness in dB against the voice in `pipeline/sounds.json`. Own recordings go to `assets/sounds/NAME.wav`.
- `docs/production.md`: why it is built like this, with sources.

## Three kinds of video
| Kind | Where | How |
|---|---|---|
| Explainer | `videos/NN_name/` | `./studio new NN_name explainer`, then `script.json` (text), `facts.md` (sources), and `scene.js` (flat, `kit/flat.js`, engine `three`) or `scene.py` (Blender, `kit/bl.py`). `videos/02_tower_crane` is the finished example in Blender. Works without a voice too (`--no-voice`) |
| Car reel | `videos/NN_name/scripts/` | `scripts/get_assets.sh rs6`, `./studio new NN_name car` copies the RS6 template from `scripts/`. Another car: change the scripts and the `chain` in `reel.json` |
| Film (long, several scenes) | `videos/NN_name/scenes/s01..` | `./studio new NN_name film`. First script, then storyboard (`board.py`: one simple picture per shot with `kit/draw.py`). Every scene is an own explainer with id `NN_name--s01`. Then draft and final of the film: it joins the pictures of all scenes, voice and music belong to the film. Example: `videos/05_what_if_you_fell_through_the_earth`. Its cuts are older than the rule of one take, for that see `videos/08_the_lake_that_vanished` |

Characters and rooms that several videos share are in `cast/ID/build.py`, scenes get them with `use('stickman')` from `kit/cast.py`. Approved scenes keep the version they were approved with.

Other wishes in `VIDEO_TYPE` (product shots, building tours, their own idea) have no ready example. Say so, agree on one still first, and start from the closest kind: with voice from the crane, with music from the RS6.

## Rules
- Runs on Mac (Apple Silicon) and Linux. In a new shell run `. ./env.sh` first: it finds ffmpeg, Blender and Python. Keep shell scripts working with the old bash 3.2 and BSD tools of a Mac.
- The Mac side has not been tested yet. If something fails there, fix it in the repo.
- Use the skills in `.claude/skills` before planning, lighting, cutting or rendering.
- Order: motion preview, stills of all shots, half-size draft, test frames, then the final. Get the user's OK before each step that takes long.
- Look at the pictures yourself before showing them. Give times only from frames measured on this PC.
- Ask before every download: file, source, size, licence. Note credits in `credits.txt` of the video.
- Facts in explainers need sources. Check movements by script (`CHECK` lines) so nothing passes through anything else.
- Publishing is always the user's decision.
- Never commit models, songs, renders, `config.env` or `.studio/`. `.gitignore` covers them.

## Helpers, both optional
- `agy` (Google Antigravity): photoreal reference pictures and second opinions, see `photoreal-car-scene`. `cd DIR && agy --mode accept-edits --add-dir DIR -p "PROMPT"`
- `codex`: second opinion on facts, scripts and timing. `codex exec "PROMPT"`
- Without them: skip that step and say so. Give them only what they need, no personal details.
