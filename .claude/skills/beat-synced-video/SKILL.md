---
name: beat-synced-video
description: ALWAYS use this skill when cutting, timing or animating anything to music - car reels, edits, beat drops, on-beat cuts, whip pans, light hits, hazards blinking to a song, or when the user says something feels "off beat". Covers measuring tempo and drum hits, turning beats into frames, transitions that land on the beat, and proving the sync on the finished video.
---

# Cutting to the beat

Measure, never guess. Cuts placed by feel or on a pure BPM grid were rejected three times. What finally worked was cutting only where a drum hit was measured, then checking the finished video independently.

The two tools are in `scripts/` next to this file (numpy + ffmpeg).

## 1. Song
- ALWAYS use a real song the user picks or supplies. NEVER compose or synthesise music for a reel. (The quiet `"bed"` under a voice is for explainers and films only.)
- Copy it to `assets/music/`. Leave the original alone.

## 2. Measure
```
python3 .claude/skills/beat-synced-video/scripts/song_grid.py SONG
python3 .claude/skills/beat-synced-video/scripts/song_grid.py SONG --bpm 155 --start 86.681 --beats 52 --fps 30
```
- First call: tempo candidates, plus loudness every 2 s. The drop is where `sub` jumps (CHOKE: 20 -> 46 dB). Half and double tempo score alike; take the one the hi-hats follow.
- Choose `--start` so it sits exactly on a beat, with the drop about a third of the way in.
- Second call: which drum hits on which beat, and how many ms late. Beats marked "nothing" are not cut points.
- For vocals, plot a spectrogram (250-6500 Hz) with beat lines and read where the voice comes in.

## 3. Beats to frames
Real hits sit a little behind the grid. Add the measured median offset before rounding:
```python
BEAT = 60 / BPM
fr = lambda b: 1 + round((b * BEAT + (OFFSET if b else 0)) * FPS)   # CHOKE: OFFSET = .010
bt = lambda f: (f - 1) / FPS / BEAT                                 # frame -> beat
```
Write shots, cuts and light cues in BEATS and convert once. Then a new song only changes the constants.

## 4. Where to cut
- ALWAYS on a full beat with an audible kick, snare or tick. Quiet intro: cut on the ticks, not on empty beats. The sound suddenly stopping also works as a cut.
- NEVER on a half beat, and never on a voice entry that has no drum under it. Voice entries are great cut points when a kick or snare lands there too.
- The biggest change (lights slam on) goes on the drop.

## 5. Transitions END on the beat
The most important rule, in the user's words: "The transition should STOP on the beat, not START on the beat."
- Whip pan: the OUTGOING shot accelerates over the last 0.5 beat before the cut. On the hit the picture changes and the new shot is already still.
```python
WHIP = {22: (0, 26), 32: (30, 0)}            # beat of the cut -> (yaw, pitch) in degrees
t = clamp((b - cut + .5) / .5) ** 2.6        # applied to the outgoing camera only
```
- Hazards and other blinks peak on the beat and decay within it. Look at the actual frames to confirm they are visible.
- Drop effect: exposure +1.3 stops with exponential decay over 5 frames, plus barrel warp and colour split for 6 frames. One or two such effects per video at most.

## 6. Prove it
ALWAYS run this on a finished mp4 (a grey playblast is enough) before saying the cuts are on beat:
```
python3 .claude/skills/beat-synced-video/scripts/beat_check.py VIDEO.mp4 --bpm 155 --cuts 59,106,141,187 --stops 12
```
It reads cuts from pixels and hits from sound, not from the planned numbers. Every gap must be under one frame (CHOKE: worst 12 ms, one frame = 33 ms). Tell the user the measured worst gap. How the motion FEELS is their call, so ask.

Worked example: `scripts/rs6_anim.py` in the project (cuts, light cues, shot list). For pacing and camera taste, also use `reel-animation-style`.
