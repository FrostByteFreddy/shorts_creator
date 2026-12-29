# Shorts creator
Makes vertical videos (1080x1920, 30 fps) by script: car reels cut to music, and explainer videos with voice, captions and sound. Everything runs headless from the project root.

## First thing in a new session
- `./setup.sh check` shows what is installed. If something needed is missing, explain it and let the user run `./setup.sh`.
- Read `config.env`. `VIDEO_TYPE` is what the user wants to make, `ENGINE` is `blender` or `unreal`. If the file is missing, let them run `./setup.sh`.
- If the user has no concrete idea yet, suggest 3 topics that fit `VIDEO_TYPE`.

## Engine
- Scenes are ALWAYS built in Blender by a Python script. `ENGINE` only decides who renders the frames.
- `./reel VIDEO draft` follows `config.env`. For one run: `ENGINE=unreal ./reel VIDEO draft`.
- Any other .blend in Unreal: `UNREAL_ROOT=... unreal/render.sh SCENE.blend OUTDIR PERCENT SAMPLES FRAMES`.
- Unreal prints `LOST ...` lines for everything it could not take over (fog, calculated materials, light linking, particles, bending parts). ALWAYS pass these on to the user. Never claim both engines give the same picture.
- For photoreal car scenes recommend Blender: their look depends on exactly those lost things.

## Two kinds of video
| Kind | Where | How |
|---|---|---|
| Explainer | `videos/NN_name/` | `script.json` (text), `facts.md` (sources), `scene.py` (uses `kit/bl.py`), then `./reel NN_name all`. Copy `videos/02_tower_crane` as a start |
| Car reel | `scripts/` | the RS6 is the example, one set of scripts per car. `scripts/get_assets.sh rs6`, `scripts/rs6_from_zero.sh`, `scripts/rs6_draft.sh` |

Other wishes in `VIDEO_TYPE` (product shots, building tours, their own idea) have no ready example. Say so, agree on one still first, and start from the closer of the two kinds: with voice from the crane, with music from the RS6.

## Rules
- Runs on Mac (Apple Silicon) and Linux. In a new shell run `. ./env.sh` first: it finds ffmpeg, Blender and Python. Keep shell scripts working with the old bash 3.2 and BSD tools of a Mac.
- The Mac side has not been tested yet. If something fails there, fix it in the repo.
- Use the skills in `.claude/skills` before planning, lighting, cutting or rendering.
- Order: one still, playable preview or stills of all shots, half-size draft, then the final. Get the user's OK before each step that takes long.
- Look at the pictures yourself before showing them. Give times only from frames measured on this PC.
- Ask before every download: file, source, size, licence. Note credits in `credits.txt` of the video.
- Facts in explainers need sources. Check movements by script (`CHECK` lines) so nothing passes through anything else.
- Publishing is always the user's decision.
- Never commit models, songs, renders or `config.env`. `.gitignore` covers them.

## Helpers, both optional
- `agy` (Google Antigravity): photoreal reference pictures and second opinions, see `photoreal-car-scene`. `cd DIR && agy --mode accept-edits --add-dir DIR -p "PROMPT"`
- `codex`: second opinion on facts, scripts and timing. `codex exec "PROMPT"`
- Without them: skip that step and say so. Give them only what they need, no personal details.
