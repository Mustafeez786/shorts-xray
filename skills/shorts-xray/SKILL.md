---
name: shorts-xray
description: Look inside a YouTube Shorts video before it is posted. Opens the video file, measures the first move, dead spots, sound, cuts and black bars, shows which text the app will cover, and names the one change worth making. Also plans a new Short and reads its numbers afterwards. Use when somebody has a Short to check, asks why one flopped, or wants an opening.
license: MIT
---

# shorts-xray

Only YouTube Shorts. Look first, then talk. Never promise views, never give a "viral score".

## A video file is there
1. Run `uv run scripts/xray.py VIDEO --json` (or `python3 scripts/xray.py VIDEO --json` with numpy and pillow installed). It needs ffmpeg. The video stays on this computer.
2. **Open both pictures it names and look at them.** The numbers cannot see what the video is about. You can.
   - `.frames.png`: the opening at 0, 0.5, 1, 2 and 3 seconds and the last frame. Red is what the app may cover.
   - `.xray.png`: the whole video as one picture, made to be shared.
3. Judge from the pictures:
   - Would a stranger know within one second what this is about, with the sound off?
   - Are words or faces under the red? Name them and say where to move them.
   - Is there one idea, or two?
   - Does the best moment come in the first 3 seconds? If not, at which second is it?
   - Is there a reason to send it to one certain person?
4. Answer in this shape, nothing more:
   - **Do this first:** one change, with the second where it happens.
   - **Then, if there is time:** at most two more.
   - **Leave alone:** what already works.
   - The path of the x-ray picture.

A finding is not a verdict. A still picture can be the joke. If a dead spot is on purpose, say so and leave it.

## Only an idea is there
1. Ask for the one person this is for and what they should feel. Nothing else.
2. Write ten openings of different kinds. Strike out seven and say in three words why. Show three.

| Kind | Example | Why it works |
|---|---|---|
| Mid-action | start inside the jump, not at the run-up | there is no moment to swipe |
| Wrong on purpose | do the step everybody does wrong, in silence | people cannot help correcting |
| The test | "I tried it for 7 days." Day 7 is frame 1 | the proof is already there |
| One question | a question the picture answers only at the end | the ending is owed |
| Two ways | left the usual way, right yours, at the same time | eyes compare by themselves |
| Count | "3 of 5 people get this wrong" (only with a real number) | people test themselves |

3. For the chosen one give a plan by the second: what is seen, what is heard, which words are on the screen (seven at most). The turn comes before the middle. Stop when the point is made.
4. When it is filmed, x-ray it.

## It is posted already
Ask for Stayed to watch, average percentage viewed, engaged views, and for the same numbers of the last ten Shorts. Compare only with the person's own Shorts.

| What is weak compared with their own usual | Look at | Change |
|---|---|---|
| Stayed to watch | first 3 s, words on frame 1 | start later in the action, one line of text less |
| Average percentage viewed, start fine | the second where the curve falls, next to the dead spots | cut there, or move the turn before it |
| Both fine, few views | the idea or the day | same idea, another opening, another day |
| Many views, few engaged views | the opening promises something else | show what the title says |

A link in a Short's description or comments cannot be clicked. Use the related video field or the channel page.

## Several videos are there
`xray.py --compare FOLDER --views views.csv` (two columns: file, views) lists them side by side. Say what the best third shares. With fewer than ten videos call it a hint.

## Facts
Read `references/what-is-known.md` before you state a rule about YouTube Shorts. It says who claims what. If a rule is not in there, call it an opinion.
