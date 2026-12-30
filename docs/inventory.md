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
| Unreal through the studio | **not checked yet** |
| The complete RS6 reel through the studio | **not checked yet**: every building step ran, the renders did not |
| Mac | **not checked yet** |

## Working with it

| Part | Checked by |
|---|---|
| Stop, continue from finished frames, queue, waiting for foreign renders | unit, click |
| Approve, take back, the final waits for the draft | unit, cubes, click |
| Outdated results and why | unit, click |
| History: save, name, go back, Step Backward and Forward | unit, click |
| Compare two results | click |
| Comments: mark in the picture, send, answer, reopen, delete, unsent text survives a reload | unit, click |
| Settings per video, preferences for all, presets | unit, click (presets: unit only) |
| Song upload, tempo, plate, optional steps | unit; file dialog in the browser: **not checked yet** |
| Script editor, someone else changed the file meanwhile | unit, click |
| Cleaning up old frames, log | unit, click |
| Zoom, hand, timeline, keyboard, menus, panels, tabs | click |
| Terminal commands | unit |
| Only this PC and this page may use the server | unit |
