---
name: video-script
description: ALWAYS use `video-script` for `story.json`, `script.json`, shot lists and storyboards. ALWAYS use it before writing, rewriting or judging the story, script, shot list or storyboard of any video here, when the user asks for a video idea, says a video is boring, "mid", wacky or has no nice cuts or sounds, or sends "Please fill in the story" / "Please write the script" from the studio. Covers the eight types of scripts, beats, silence, cuts, sounds, and the checks.
---

# Writing a video

A film that lists facts with one picture per sentence is boring, however well it is drawn. That was the first Earth film: voice 81 % of the time, no pause over 1.2 s, no sound anybody could hear. Sources for everything below: `docs/production.md`.

This skill is about the files and the shot list. WHAT happens and why: `story-structure`, read it before the story. HOW it is said: `script-voice`, read it before the text. Where they differ from this page, they win.

## Order
1. **Story** (`story.json`): type, length, four answers, idea in one sentence, beats. The user approves it.
2. **Script** (`script.json`): text and pictures together, then `./studio check VIDEO`.
3. **Storyboard**: real voice, cuts and sounds with simple pictures. The user approves it. Building scenes before that is wasted work.
4. Scenes, draft, final.

## Type first
`app/formats.json` holds the eight types: story, experiment, mystery, explainer, documentary, eerie, product, reel. Each has its own questions, beats with shares, share of voice, longest talk, silence, and what ruins it. READ the entry before writing. Under 60 s the short beats count.
If the user named no type, pick one, say why in one sentence, and go on.

## Story
- Suggest THREE ideas that really differ (other person, other want, other ending), one sentence each, in `ideas`. Put the best into `idea` and say why.
- A good idea has a certain person who wants a certain thing NOW, something to see, and a turn. "What if ..." alone is a topic, not an idea.
- Every beat: what happens, what is different afterwards. `why`: the cause in one sentence, never empty. Link to the one before with `but` or `therefore`. If only `and then` fits, cut the beat.
- Plant the ending early: a thing, a habit, a sentence.
- Never overwrite what the user wrote.

## Script
A line is `["Text", pause, {"beat": "want", "pace": 0.9, "shots": [...]}]`. Empty text = nobody speaks, `pause` is how long.
A shot: `name, see, size (wide medium close detail), move, cut, why, at, sound, space (echo: open hall close under), music, text`. `at` = words of the line, `"end"` or seconds.
- Write what one SEES first. Then say what the picture cannot show. The reason for something is nearly always one of those things: never cut it.
- Read it aloud. Short sentences, one thought each. Contractions, no lecture.
- Before a joke, a shock or a reveal: silence. The picture gets the punchline, not the voice.
- Humour, after three rejected penguin jokes: the joke grows out of what the person wants, never a funny extra (hats, cameras, score cards). Nobody in the picture knows that it is funny. The voice never mentions or explains it. Hold the look too long. Same thing twice, the third time one small change. The last joke costs the person something. No slang, no memes.
- One scene = ONE take, in one place, reused through the film. Shots are then stations of one camera path: `cut: "action"` between them, a real cut only when the film leaves the place. Write into `see` what somebody DOES, not only what is there. Hints of `check` about equal sizes and lengths are meant for cuts, ignore them inside a take.
- Every cut that is not plain needs a reason in `why`: which movement, shape or sound carries over.
- Give nearly every shot a sound (`./studio sounds`). One clear sound beats four.
- Numbers only when people can picture them: "forty minutes", "a playing card on a basketball". NEVER km/h, bar, pressure or temperature figures in a story. The user calls that bullshit.
- No "imagine if", "did you know", "little did he know", no summary at the end. Stop after the payoff.

## Passes before showing it
1. Cause: does every beat need the one before, and is the reason SAID? Jump test in `story-structure`.
2. Mute: understandable without the voice?
3. Blind: does the voice alone already tell everything? Then cut it.
4. Facts: each claim is in `facts.md` with a source, or it goes. A joke may exaggerate, but nobody may take it for a fact.
5. `./studio check VIDEO`: read every hint. Follow it or know why not.
6. Cold reader by `codex` or `agy`, prompt in `story-structure`: which questions stay open, where would they stop watching? Take what is right, not everything.

## Storyboard pictures
`board.py`: `from draw import *` and `PICTURES = {'ticket': pic(...)}`, by the name of the shot. Film with equal names in two scenes: `'s02.ticket'`. Upright videos: `tall(...)` instead of `pic(...)`, 1080 x 1920.

## Scenes
- three.js: `export default ({ cut }) => ...` returns `shots: { ticket: [from, to, look from, look to, lens] }`; `cut.ticket.start / .end / .t(now)`.
- Blender: `from cuts import cuts; C = cuts(D)`, then `C['ticket'].start`.
- Sounds in the scene file only for things the script cannot know, such as the exact frame of a hit. Never the same sound in both.

## Say honestly
The checks measure rhythm, not whether it is good. You cannot hear the result: say so, and let the user judge voice and sounds.
