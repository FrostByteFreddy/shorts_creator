---
name: blender-render-workflow
description: ALWAYS use this skill before starting, estimating, stopping, resuming or speeding up any Blender render on this PC, and when the user asks how long it takes, wants to preview an animation, asks for progress, or says the PC is loud, hot or lagging. Covers approval steps, the grey playback version, drafts, resumable overnight renders and Blender 5.3 scripting pitfalls.
---

# Rendering on a normal PC

The numbers below were measured on an RTX 3060 12 GB, i7-8700K (12 threads), 31 GB RAM, Blender 5.3.1, Cycles with OptiX. Measure again on another PC before giving a time. Everything runs headless through Python scripts, no Blender MCP. ALWAYS render through the studio (`./studio run VIDEO STEP`): it queues, continues after a stop, and shows progress.

## Approval steps. NEVER skip to the final render
1. **Motion preview** with the song (`preview`): approve cuts and camera moves. Costs little.
2. **Stills**, one per shot (`stills`): approve the look.
3. **Draft video** with music, half size, few samples (`draft`). Tell the user what the draft leaves out.
4. **Time a few full-quality frames** (`test`), give a real estimate, get a yes, then `final`.

To play a car scene live in Blender, in `videos/ID/work/` after the preview: `blender build/rs6_play.blend --python scripts/rs6_play_start.py`, then Space.

Check one frame per shot before each draft, and look at every draft yourself before showing it.

## Long renders
- The studio renders single frames and skips the ones that exist, so any stop costs one frame. A script of your own must do the same (`scripts/rs6_frames.py`).
- The studio runs one render at a time and waits for a Blender started elsewhere. Two copies fight over the GPU.
- Renders go on when the terminal or the page is closed. `--no-wait` starts one without watching it, `./studio status VIDEO` shows the steps, the page shows the progress.
- A photoreal car scene took 25-65 s per full-size frame, so 25 s of video take a night.

## Keep the PC usable
- PC too slow? Edit > Preferences on the page: Render priority (19 = most polite) and CPU threads for Blender. They count from the next start.
- Stop with `./studio stop VIDEO`. Stop only what you started, unless asked.

## Files
- The studio keeps versions and approved scene files. Save a state with a name: `./studio save VIDEO "name"`.
- Car reels: scripts in `videos/ID/scripts/`, scenes in `videos/ID/work/build/`, results in `videos/ID/.studio/results/`. `/tmp` is lost on reboot.

## Blender 5.3 and shell pitfalls
- Every headless script that renders calls `use_gpu()` from `kit/cycles_gpu.py`: it finds NVIDIA, AMD, Apple and Intel cards. Preferences are not enough with `--factory-startup`.
- Pass `--python-exit-code 1`, or script errors still exit with 0.
- Compositor: `scene.compositing_node_group`. Sound: `sequence_editor.strips.new_sound`. Fcurves no longer sit directly on the action, so keyframing every frame is the simple way.
- Harmless messages: "HIPEW initialization failed", `use_nodes` deprecation.
- The shell may be zsh (always on a Mac): unmatched globs abort the command, and `$VAR` is not split into words. Put longer commands in a bash script that also runs with bash 3.2.
- Give ffmpeg and blender `</dev/null` inside loops, or they swallow the input.
- After a text replacement in a script, assert that it matched. Otherwise the old version gets rendered.
