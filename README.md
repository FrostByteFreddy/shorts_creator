# Shorts Creator

Makes vertical videos (1080x1920) for Shorts, Reels and TikTok. You type what you want, Claude Code writes the 3D scene, renders it and puts the video together.

- **Explainer videos**: how a machine works, with voice, captions, music and sound effects
- **Car reels**: a car in a realistic scene, cut to the beat of a song

![Left Blender, right Unreal, twice](docs/engines.jpg)
*The same two moments, each Blender (left) and Unreal (right).*

## Quick start

```bash
git clone https://github.com/FrostByteFreddy/shorts_creator.git
cd shorts_creator
./setup.sh
claude
```

`./setup.sh` asks two questions, then checks what you have and asks before it installs anything:

1. **What kind of videos?** Car reels, explainer videos, product shots, building tours, or your own idea
2. **Blender, Unreal or three.js?**

The answers are saved in `config.env`, and Claude reads them. Run it again to change them. `./setup.sh check` only looks. Car reels and explainers come with a finished example; the others Claude builds from scratch with you.

Open the studio in a second terminal, it shows everything in your browser:

```bash
./studio
```

Then just write to Claude, for example:

> Open the tower crane example and render a draft

> Make a new explainer: how does a lift safety brake work?

> I want a reel with a black RS6 in the snow. My song is in ~/Music/song.mp3

## What you need

| | Needed? | What for |
|---|---|---|
| Mac or Linux | yes | made and tested on Linux with an RTX 3060 (12 GB) and 31 GB RAM. **Mac is prepared but not tested yet** |
| Homebrew | on a Mac | installs the tools, get it from [brew.sh](https://brew.sh) |
| Blender 5.3 or newer | yes, also for Unreal | builds every scene |
| Claude Code | yes | does the work. Needs a paid Claude plan or an API account |
| Voice and caption tools | for explainers | Kokoro and Whisper, both free, both run on your PC |
| agy | optional | realistic reference pictures, second opinions |
| codex | optional | checks facts and scripts |
| Unreal Engine 5.8 | only if you choose Unreal | renders the frames |

On a Mac take one with Apple Silicon (M1 or newer). The RS6 scene is big: 32 GB memory is better than 16.

## Setup, step by step

`./setup.sh` offers all of this except Unreal, the logins, and Blender on Linux. By hand:

### 1. Blender
Mac:
```bash
brew install --cask blender
```
Blender from blender.org in `/Applications` is found too.

Linux: download it from [blender.org](https://www.blender.org/download/), unpack it, then:
```bash
mkdir -p ~/.local/bin && ln -s /path/to/blender-folder/blender ~/.local/bin/blender
blender --version
```

### 2. Claude Code
```bash
curl -fsSL https://claude.ai/install.sh | bash
```
Open a new terminal, go to this folder and type `claude`. The first time, a browser opens for the login. [Official guide](https://code.claude.com/docs/en/setup)

Always start `claude` inside this folder. That way it reads `CLAUDE.md` and the skills in `.claude/skills`, where all the experience from earlier videos is written down.

### 3. agy (optional)
```bash
curl -fsSL https://antigravity.google/cli/install.sh | bash
```
Type `agy` once and log in with a Google account. Claude calls it by itself when it needs a reference picture. The number of pictures is limited; after about 11 we had to wait around 5 hours.

### 4. codex (optional)
```bash
curl -fsSL https://chatgpt.com/codex/install.sh | sh
```
Type `codex` once and log in with a ChatGPT account. [Official page](https://github.com/openai/codex)

### 5. Voice and captions
```bash
./setup.sh voice
```
Downloads the voice (326 MB) and Whisper (several GB of Python packages, plus about 500 MB the first time you use it).

### 6. Unreal Engine (only if you want it)
Mac: install Unreal Engine 5.8 with the Epic Games Launcher from [unrealengine.com](https://www.unrealengine.com/download). Linux: download it from [unrealengine.com/linux](https://www.unrealengine.com/linux) and unpack it. Both need an Epic account. Then run `./setup.sh` and choose Unreal.

## Blender or Unreal?

Scenes for these two are always built in Blender. The engine decides who renders the frames.

Explainers and films that look drawn are made with three.js (`ENGINE=three`, installed by `./setup.sh`). Measured on one stickman scene of 430 frames at 960 x 540: 15 seconds for the draft instead of 2 min 31 s with Blender. It needs its own scene file (`scene.js`) and a Chromium-type browser.

| | Blender (default) | Unreal |
|---|---|---|
| 120 full-size frames of the tower crane (RTX 3060) | 191 s | 25 s |
| Picture | the reference | very close on simple scenes, highlights look more yellow, thin ropes look dashed |
| Fog, calculated materials, helper lights for one object, particles, bending parts | yes | **lost**, it prints a `LOST` line for each |
| First takeover of a scene | none | crane 45 s, a heavy car scene 205 s |
| Realistic car scene | made for it | car, cameras and movement arrive correctly, but rock, road and snow come out in one plain colour. Needs work by hand in Unreal |
| Good for | realistic car reels, best final picture | explainers, fast drafts |

Switch in `config.env` (`ENGINE=blender`, `unreal` or `three`), or for one run:
```bash
ENGINE=unreal ./reel 02_tower_crane draft
```
Drafts and finals of both engines are kept apart, so you can compare them.

## The studio

`./studio` opens a page in your browser. It is laid out like Photoshop: tools on the left, options on top, panels on the right, timeline at the bottom.

1. Go through the **Steps** (lower right) from top to bottom: motion, look, draft, test frames, final. Explainers also have script, voice and sound.
2. Render a step and look at it. You see frames, time per frame, time left and the newest picture while it works.
3. Not right? Take the **Note tool (N)**, click into the picture or video, write what should change, then **Send to Claude**. Claude reads it in the terminal, changes the scene and answers next to your comment.
4. Right? **Approve**. The final only starts after you approved the draft.

- **History** keeps every state. Going back never deletes anything: what is there now is saved first. Old results count again without rendering.
- **Image > Image Size and Quality**: resolution (Shorts, 4K, square, 16:9, your own), frames per second, engine, samples, compression. **Edit > Preferences** sets the defaults for all videos.
- Only what a change really affects turns to "Needs redo", and it says why.
- Renders keep running when you close the page. Stopped ones continue where they were. If another Blender render is running on the PC, the studio waits for it.
- The page is only reachable from your own PC. The link contains a personal key, do not share it.

**Where everything is saved.** In plain files, there is no database. Your work is in `videos/NAME/` (`story.json`, `script.json`, `reel.json`, scenes), comments in `feedback.json` there. Versions, results and approvals are in `videos/NAME/.studio/`. Git holds only the work itself: comments, versions, approvals and finished videos exist on this PC only, so back up `videos/` if they matter.

Everything also works in the terminal: `./studio help`.

### Story first
A new video starts with what it should become: a story, an experiment, a mystery, an explainer, a documentary, something eerie, a product video or a reel. Each type asks other questions and has its own order of events. You approve three things: the story, the storyboard (real voice, cuts and sounds with simple pictures) and the draft. On the right the page says what probably drags, such as too much talk without a pause.

In the script every line can have pictures, a kind of cut and sounds next to it. A line without text is silence. Your own recordings replace the made-up sounds when you put them into `assets/sounds/`, for example `assets/sounds/whoosh.wav`.

## Explainer videos by hand

```bash
./reel 02_tower_crane all                  # voice, scene, sound and half-size draft
./reel 02_tower_crane stills 100,700,1500  # a few test pictures
./reel 02_tower_crane final                # full size, after you approved the draft
```
The video lands in `videos/02_tower_crane/out/`. If a render stops halfway, start it again: it continues.

A new video is a new folder in `videos/` with `script.json`, `facts.md` and `scene.py` (Blender) or `scene.js` (three.js). Ask Claude, or copy the crane.

## Car reels

The example is a black RS6 in the snow. The car model and the song are not in here, because we may not share them.
```bash
scripts/get_assets.sh rs6      # downloads trees, snow and sky (about 730 MB), then says what you must add
./studio new 03_my_rs6 car     # your own copy of the scene in videos/03_my_rs6, or File > New Video on the page
./studio run 03_my_rs6 preview # cameras and cuts with the song
```
No car yet, or just trying things out? `./studio new 04_try reel` makes a small music reel with three cubes. It needs no downloads and renders in seconds.

The motion preview of a reel shows plain colours without light, so it is quick even for heavy scenes. Image > Image Size and Quality > Motion preview look switches to `lit`.

Every reel has its own scripts, scene files and versions, so several never get in each other's way. The old way without the studio still works: `scripts/rs6_from_zero.sh`, then `scripts/rs6_draft.sh`.

For the model you need a free Sketchfab account. It is **not for commercial use**, see [LICENSES.md](LICENSES.md).

## Folders

| | |
|---|---|
| `studio`, `app/` | the page in your browser, versions, jobs |
| `reel` | short form of `./studio run` |
| `setup.sh`, `config.env`, `env.sh` | setup, your settings, where the tools are |
| `CLAUDE.md`, `.claude/skills/` | what Claude reads: rules, style, lighting, beat matching |
| `videos/` | one folder per video |
| `kit/`, `pipeline/` | shared parts: 3D building blocks, voice, captions, sound, frames |
| `scripts/` | the RS6 car reel, the template for new car reels |
| `tests/` | `python3 -m unittest discover tests` (no Blender), `python3 tests/real_cubes.py` (real Blender, tiny cubes). What is checked how: `docs/inventory.md` |
| `unreal/` | takes a Blender scene over into Unreal and renders it |

## If something goes wrong

- **No captions on a Mac**: the normal Homebrew `ffmpeg` cannot write them. `brew install ffmpeg-full`
- **`blender: command not found`** (Linux): `~/.local/bin` is not in your PATH. Add `export PATH="$HOME/.local/bin:$PATH"` to `~/.bashrc` or `~/.zshrc` and open a new terminal.
- **A render stops**: the reason is in the Log panel of the studio, for Unreal also in `unreal/Saved/`.
- **PC too slow while rendering**: tell Claude, it can slow the render down.
- **Anything else**: tell Claude what you see, or run `./setup.sh check`.
