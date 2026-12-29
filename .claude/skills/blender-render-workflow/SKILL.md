---
name: blender-render-workflow
description: ALWAYS use this skill before starting, estimating, stopping, resuming or speeding up any Blender render on this PC, and when the user asks how long it takes, wants to preview an animation, asks for progress, or says the PC is loud, hot or lagging. Covers approval steps, the grey playback version, drafts, resumable overnight renders and Blender 5.3 scripting pitfalls.
---

# Rendering on a normal PC

The numbers below were measured on an RTX 3060 12 GB, i7-8700K (12 threads), 31 GB RAM, Blender 5.3.1, Cycles with OptiX. Measure again on another PC before giving a time. Everything runs headless through Python scripts, no Blender MCP.

## Approval steps. NEVER skip to the final render
1. **Still** of the main shot: approve the look.
2. **Playable version** in Blender with the song: approve cuts and camera moves. Costs seconds.
   ```
   blender -b build/rs6_anim.blend --python-exit-code 1 --python scripts/rs6_play.py --
   blender build/rs6_play.blend --python scripts/rs6_play_start.py      # then Space to play
   ```
3. **Draft video** with music, half size, 12 samples (`scripts/rs6_draft.sh`). Tell the user what the draft leaves out.
4. **Time a few full-quality frames**, give a real estimate, get a yes, then render.

Check one frame per shot before each draft, and look at every draft yourself before showing it.

## Long renders
- ALWAYS render single frames, never straight to video, and skip frames that exist (`scripts/rs6_frames.py`). Then any stop costs one frame.
- Before starting, check with `pgrep -af 'blender -b'` that no render is running. Two copies fight over the GPU.
- Start long ones with `nohup ... &`, so closing the terminal does not kill them, and give the user a command that shows the progress.
- After a stop, check the newest frame is complete.
- A photoreal car scene took 25-65 s per full-size frame, so 25 s of video take a night.

## Keep the PC usable
- Default to ONE render at low priority: `nice -n 19 ionice -c 3 taskset -c ...`, leaving a few threads for the browser.
- Stop only processes you started, unless asked.

## Files
- Save each round under a new name. NEVER overwrite an approved .blend.
- Scripts in `scripts/`, scenes in `build/`, results in `renders/`. `/tmp` is lost on reboot.

## Blender 5.3 and shell pitfalls
- Enable OptiX in every headless script (`compute_device_type = 'OPTIX'`, `get_devices()`, set `use`). Preferences are not enough with `--factory-startup`.
- Pass `--python-exit-code 1`, or script errors still exit with 0.
- Compositor: `scene.compositing_node_group`. Sound: `sequence_editor.strips.new_sound`. Fcurves no longer sit directly on the action, so keyframing every frame is the simple way.
- Harmless messages: "HIPEW initialization failed", `use_nodes` deprecation.
- The shell is zsh: unmatched globs abort the command, and `$VAR` is not split into words. Put longer commands in a bash script.
- Give ffmpeg and blender `</dev/null` inside loops, or they swallow the input.
- After a text replacement in a script, assert that it matched. Otherwise the old version gets rendered.
