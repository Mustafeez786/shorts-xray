# Help with shorts-xray

Every change gets an answer. Small ones are the best ones.

**Without code**
- X-ray one of your own Shorts and open an issue with the picture and what you changed because of it. Flops are welcome.
- Tell us where the x-ray was wrong. That is the most useful thing of all.
- Check a line in [what-is-known.md](skills/shorts-xray/references/what-is-known.md). If the source says something else now, correct it. A new line needs a link.

**With code**
- One reading per pull request, with a test that makes a small video which has the fault (see [tests](tests/test_xray.py)).
- Only numpy, pillow and ffmpeg. Nothing that needs a key or sends a video away.
- No score for "viral". It would be a lie.

Run the tests: `pip install numpy pillow && python3 -m unittest discover tests`
