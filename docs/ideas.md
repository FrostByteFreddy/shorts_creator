# What the first whole film showed
Notes from making `05_what_if_you_fell_through_the_earth` from story to final, on the page, like a user (30 December 2026).

## Broken, fixed on the way
- **Wrong colours in every video.** Drafts from jpg pictures were saved in a colour format most players show too bright, finals without saying which colours they use. Now HD colours (BT.709), written into the file and tested.
- Captions on wide pictures stood on the faces. They are smaller and lower now, and no word appears before its line begins.
- The progress panel jumped as soon as the first picture came. The place for the picture is there from the start, and between two scenes the last one stays.
- Percent began at 0 again in every scene. The step list and the tab title show the whole job now.
- "Take approval back" appeared exactly where "Approve" was, a double click undid it. Now the next step is there: "Next: Storyboard".
- "... is new and 207 more" said nothing. Now: "The studio was updated, 7 scenes changed".
- Seconds in warnings can be clicked and play from there.
- "Next: Final" and "Render final" sit in the same place. The second half of a double click no longer starts a render.
- The question before a final spoke of test frames, which films do not have.
- A new explainer with three.js as engine starts with `scene.js` now, before it always got a Blender scene. Turning a video that only has a `scene.js` into a film would have crashed.
- Pictures of results that are out of date are dimmed in the step list.
- **Blunders nobody saw in thumbnails**, found by the user: the paper lay behind a fist, hands went through the helmet, the hand missed the shovel. Draft and final are looked over now (`pipeline/look_over.js`), and all hands and faces are there enlarged (`build/look.jpg`).
- **Cut-off voice**: two lines stopped in the middle of a sentence on purpose, with a computer voice that sounds like a mistake. The script check says so now. The ends of words were also cut 60 ms after the last loud moment, and long sounds stopped hard at a cut.

## Worth doing, best first
1. **Notes on the scene next to the storyboard.** After a new story the old `scene.js` stays and nothing says that it no longer fits. The step list could show "5 of 41 shots have no scene yet" before anybody renders.
2. **Play a scene live.** Scenes in three.js could move in the page without rendering. Then a wrong hand costs seconds, not a draft.
3. **Hear sounds.** The list of 43 sounds has no play button, and a warning "hardly to be heard" has no "louder" next to it.
4. **One shot again.** On the draft: click a shot, "Render only this one" with the comment on it.
5. **"Script: To read" blocks nothing.** Either it counts, or it needs no approval and no dot.
6. **Room on the right.** At small window heights Properties, History and Steps each show three lines. History could fold.
7. **Backup.** Approvals, versions, comments and finished videos exist only on this PC.
8. Properties show the old result while a new one is being made.
9. The hint "says what one sees anyway" also counts words on signs.
10. A change of the description of a shot makes the scene anew, although the picture is the same.
11. Show the enlarged hands and faces on the page, next to the warnings, so everybody can look, not only who opens the file.
12. The look-over knows scenes in three.js only. Blender scenes have their own `CHECK` lines.
