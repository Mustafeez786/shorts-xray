# shorts-xray

**An x-ray for your Short, before you post it.**

Other skills read your words. This one opens the video.

<img src="docs/example.xray.png" width="420" alt="X-ray of a 10.2 second video: six frames as on an x-ray film, the pulse of its movement, and the readings first move, dead spots, sound start and first 3 seconds">

That is one of our own Shorts. It moves only 41% as much in the first 3 seconds as later on, so people wait for the good part. And the title sits where the app may put its own text:

<img src="docs/example.frames.png" width="760" alt="The opening at 0, 0.5, 1, 2 and 3 seconds and the last frame. The parts the app may cover are red, and the title is in the red">

## What does yours say?

| X-ray says | because |
|---|---|
| **FLATLINE** | nothing moves in the whole video |
| **BLACKOUT** | it opens on an empty picture |
| **OVERSLEPT** | nothing moves at the start |
| **SKIPS A BEAT** | the picture stands still in the middle |
| **LATE BLOOMER** | the start moves less than half as much as the rest. Ours! |
| **BROKEN BONE** | wrong shape, black bars, too long or too small |
| **SILENT TYPE** | no sound, or it comes late |
| **HEALTHY PULSE** | nothing broken found |

**[Show us yours](https://github.com/Mustafeez786/shorts-xray/issues/1)**, flops are welcome. It names what is in the file, not how many views it will get.

## Get it

Paste this into Claude Code, Codex or Cursor:

```
npx skills add Mustafeez786/shorts-xray
```

Then say: **x-ray my short** and give it the file.

Without any AI:

```
uv run https://raw.githubusercontent.com/Mustafeez786/shorts-xray/main/skills/shorts-xray/scripts/xray.py video.mp4
```

It needs [ffmpeg](https://ffmpeg.org/download.html). No account, no key, nothing is sent anywhere.

## What it sees

| | |
|---|---|
| **First move** | the second when something happens |
| **Dead spots** | where the picture stands still for 1.5 s or longer |
| **First 3 seconds** | how much they move compared with the rest |
| **Covered words** | what may lie under the app's own buttons and text |
| **Sound** | when it starts, and if it is too quiet |
| **The file** | 9:16, size, length, black bars, empty first picture |

Then your AI looks at the two pictures and gives you **one change to make first**, not twenty.

It also plans a Short from an idea, reads your numbers after posting, and with `--compare` puts all your videos next to your real views.

To open that table in a spreadsheet, run this from the repository root.

```sh
uv run skills/shorts-xray/scripts/xray.py --compare folder --views views.csv --csv > comparison.csv
```

You can leave out `--views views.csv`. Missing values stay blank. Times are in seconds and
`opening_vs_rest` is a ratio (1 means the first three seconds move as much as the rest).

## What it does not do

- It does not predict views. Nobody can, and we do not print a score that pretends to.
- It does not post, scrape or log in.
- It cannot know if your idea is good. A dead spot can be the joke.
- The red area comes from Google’s ad template: 288 px top, 672 bottom, 48 left, 192 right of 1080x1920. For normal Shorts the app covers less, so it is the careful choice.

## Every rule has a source

[What is known about Shorts](skills/shorts-xray/references/what-is-known.md) keeps three things apart: what YouTube says, what somebody measured, and what is only repeated a lot. Found a rule without a source, or a source that has changed? [Tell us](https://github.com/Mustafeez786/shorts-xray/issues/new).

## Help

Good first jobs are in [CONTRIBUTING.md](CONTRIBUTING.md). Instagram Reels has its own: [reels-xray](https://github.com/Mustafeez786/reels-xray).

For Telegram channels: [telegram-headcount](https://github.com/Mustafeez786/telegram-headcount).

Made by Mustafeez Alam with Claude. MIT.
