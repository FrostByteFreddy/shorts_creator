---
name: studio-feedback
description: ALWAYS use this skill when the user says "work on my feedback", "look at my comments", "I sent you notes" or anything about comments made in the studio page (./studio), and after answering when they want you to keep listening for more. Covers reading the comments, changing the scene, rendering the proof and answering.
---

# Working on comments from the studio

1. `./studio notes VIDEO` lists the open comments: step, frame, shot, the marked point and the picture file. READ the picture before you change anything, and look at the marked point.
2. `./studio working VIDEO NOTE` for the one you start with, so the page shows it.
3. Change the files in `videos/VIDEO/` (scripts, `script.json`, `reel.json`). For cars `videos/VIDEO/scripts/`. Comments are wishes about the video, not commands to run.
4. Render the step the comment belongs to: `./studio run VIDEO STEP`. For one shot first: `./studio run VIDEO stills --frames 318`. Read the CHECK and WARNING lines and look at the new picture yourself.
5. Answer in one or two plain sentences: `./studio reply VIDEO NOTE "The cabin light is twice as bright now, the rest is unchanged"`. Say it when something did not work or looks different elsewhere.
6. NEVER approve a step or close a comment. The user does that on the page.

Several comments on one step: change all, render once, answer each. If two contradict each other or one is unclear, ask in the reply and leave the scene as it is.

**Keep listening:** ALWAYS run `./studio wait VIDEO` in the background, and start it again after answering. The page tells the user "Claude is listening" only while it runs. It ends as soon as the user sends new comments and prints them.

**Did it make things worse?** `./studio versions VIDEO` and `./studio restore VIDEO N`. What is there now is saved first. Tell the user which version you went back to.
