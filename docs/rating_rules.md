# 50 rules to rate a film

Every rule gets 0 (broken), 1 (half) or 2 (kept), with a time as proof. Sum = points of 100. `./studio review VIDEO` gives the draft and this list to Gemini (sees and hears) and codex (sees pictures, reads the text). A rule that cannot apply to a film counts 2, and the reviewer says why.
90 = ready to publish. 75 = good draft. Below 60 the story or the style is wrong, not the details. Scores swing by a few points from run to run: the same complaint from both counts more than the sum.

## Story
1. Within 10 seconds one sees the strange thing itself, not a title or an explanation.
2. Within 30 seconds the question of the film is asked, in one sentence.
3. Within 60 seconds one knows who or what is at stake.
4. Every step follows from the one before ("because of that"), never "and then".
5. Nothing is mentioned that was not introduced: person, place, machine, map, "it".
6. At every moment one question is open. The biggest opens first and closes last.
7. The obvious answer is taken seriously, then tested in front of the viewer.
8. At least one turn after the middle changes what one believed.
9. The end answers the question of the beginning in plain words, and says honestly what nobody knows.
10. The last picture is the first one with a new meaning, or stronger. Then it stops.

## Words
11. Somebody who hears it once and does something else understands every sentence.
12. One thought in a sentence, mixed lengths, the short one carries the blow.
13. Every technical thing is explained by what it does for the people in the story.
14. Numbers only when one can picture them. At most one in a sentence.
15. Claims have an owner: who said, measured or saw it.
16. The voice says what the picture cannot show, it never reads the picture aloud.
17. At least one person has a name, does something and changes what happens.
18. No lecture, no drama words, no questions to "you" that nobody would ask.

## Pictures
19. Each picture has ONE thing to look at, and one finds it within a second.
20. The place is unmistakable: this country, this year, this kind of work.
21. Few colours, each with one meaning that stays the same.
22. Sizes change, by the camera travelling: very wide, people, hands. Not by cutting.
23. The film lives in ONE place. One always knows where one is, the same spot is seen before, during and after.
24. Something real is shown: photo, map, document, recording. Marked as what it is.
25. What is drawn or guessed cannot be mistaken for evidence.
26. Scale is shown with something everybody knows.
27. Light and colour change with the state of things: calm, danger, relief.
28. People act with their whole body, close enough to read.
29. Depth: something in front, something behind, something beyond the frame.
30. Any frozen frame could be a poster: order, edges, no empty middle by accident.

## Explaining
31. First WHERE (map or whole thing), then closer, never losing the way.
32. Cause and effect are seen in one picture, moving, not only told.
33. What one cannot see (weight, pressure, time) gets one clear image and keeps it.
34. Comparisons are drawn, not only spoken.
35. Evidence is worked on in front of the viewer: a line marked, two maps laid on each other.
36. A "maybe" looks different from a "known".
37. Labels: at most five words, next to the thing, there long enough to read twice.

## Movement and cuts
38. At every moment somebody or something ACTS, and it is what the sentence is about. A camera sliding over a still drawing does not count.
39. One scene is ONE take: no cut inside it, however long. The rhythm comes from what happens and how fast the camera travels.
40. A cut only when the film leaves the place (photo, map, other time), and it carries something over: a shape, a direction, a sound.
41. The travelling shows how places hang together: through the ground, into a room, from cause to effect.
42. Things have weight: they start slowly, swing, settle. Nothing slides like a slide show.
43. The camera moves only for a reason.

## Sound
44. Every word is understood at the first try, also over the loudest moment.
45. Each place sounds like that place, real things sound real.
46. What one sees hitting, one hears, to the frame, in the right weight.
47. Music follows the story, leaves and comes back, never fills.
48. Real quiet before or after the moment that matters most.

## The whole
49. No fault pulls one out: flicker, cut-off words, limbs through things, sound cut short, things that were elsewhere before.
50. One would tell a friend about it, and can say in one sentence what one remembers.

## How a round leads somewhere
Learned on the lake film: four rounds, every complaint worked on, and the sum stayed between 68 and 77. From one round to the next 12 to 15 of the 50 marks changed by themselves, and the two reviewers gave the same mark on only 28 to 34 rules. Ticking off single comments moves the sum less than that noise. So the sum only says "good draft" or "not yet". Whether a round was worth it, three other things decide:
1. **Faults that stay.** `videos/ID/faults.json` holds every real fault with a number until it is gone. Both reviewers must say about each one: gone, half or still, with time and proof. Look yourself before you strike one out. `decided` = what the user wants like this, nobody complains about it again.
2. **A viewer who answers.** `./studio viewer VIDEO`: somebody sees the film once and answers the same questions every round (`quiz.json`). Two are traps the film never tells. A wrong answer names the sentence or picture that does not work.
3. **Old against new, blind.** `./studio compare VIDEO OLD NEW`: both films without names, in both orders. Only what wins twice counts. Did the new one not win? Go back to the old one and try something else. The same round twice tests the judge.

One BIG change per round, one habit in all shots, never thirty small ones: otherwise nobody knows what helped.
