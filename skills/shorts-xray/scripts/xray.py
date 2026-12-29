#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy", "pillow>=10.1"]
# ///
"""shorts-xray: look inside a video before you post it.

Opens the file, measures what really happens in it, and draws one picture of it.
Runs on your computer. Sends nothing. It does not predict views.

  python3 xray.py video.mp4              findings, plus xray.png and frames.png next to the video
  python3 xray.py video.mp4 --json       the same as JSON
  python3 xray.py --compare folder       every video in a folder side by side
  python3 xray.py --compare folder --views views.csv     the same with your real views (file,views)
  python3 xray.py --compare folder --csv > comparison.csv
"""
import argparse, csv, json, re, shutil, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

NAME, PLACE = "shorts-xray", "YouTube Shorts"
REPO = "github.com/Mustafeez786/shorts-xray"
SAFE = (0.15, 0.35, 0.044, 0.178)          # share of the frame the app covers: top, bottom, left, right
FPS, GW, GH = 10, 90, 160
STILL = 0.0025         # mean change per frame (0 to 1) under which a picture counts as standing still
DEAD = 1.5             # seconds of standing still that make a dead spot
CUT = 0.16             # change that counts as a cut
KINDS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}


def die(text):
    sys.exit("%s: %s" % (NAME, text))


def run(cmd):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def need():
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            die("%s is missing. Install ffmpeg (brew install ffmpeg / winget install ffmpeg / apt install ffmpeg)." % tool)


def probe(path):
    out = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)])
    try:
        data = json.loads(out.stdout or b"{}")
    except ValueError:
        data = {}
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if not video:
        die("cannot read a video in %s" % path)
    w, h = int(video["width"]), int(video["height"])
    turn = 0
    for side in video.get("side_data_list", []):
        turn = int(side.get("rotation", turn) or 0)
    turn = int(video.get("tags", {}).get("rotate", turn) or 0)
    if abs(turn) % 180 == 90:
        w, h = h, w
    seconds = float(data.get("format", {}).get("duration") or video.get("duration") or 0)
    audio = any(s.get("codec_type") == "audio" for s in data["streams"])
    return {"width": w, "height": h, "seconds": round(seconds, 2), "audio": audio}


def frames(path, fps, w, h, pix="gray"):
    depth = 1 if pix == "gray" else 3
    out = run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "fps=%s,scale=%d:%d" % (fps, w, h),
               "-f", "rawvideo", "-pix_fmt", pix, "-"]).stdout
    size = w * h * depth
    n = len(out) // size
    if not n:
        die("ffmpeg could not decode %s" % path)
    a = np.frombuffer(out[: n * size], np.uint8)
    return a.reshape((n, h, w) if depth == 1 else (n, h, w, 3))


def sound(path):
    """Loudness ten times a second in dB, and the integrated loudness in LUFS."""
    raw = run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]).stdout
    a = np.frombuffer(raw[: len(raw) // 2 * 2], "<i2").astype(np.float64) / 32768
    n = len(a) // 800
    if not n:
        return np.array([]), None
    level = 20 * np.log10(np.sqrt((a[: n * 800].reshape(n, 800) ** 2).mean(1)) + 1e-6)
    text = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128", "-f", "null", "-"]).stderr.decode("utf8", "replace")
    found = re.findall(r"I:\s+(-?[\d.]+) LUFS", text)
    return level, float(found[-1]) if found else None


def runs(flags):
    out, start = [], None
    for i, on in enumerate(list(flags) + [False]):
        if on and start is None:
            start = i
        elif not on and start is not None:
            out.append((start, i))
            start = None
    return out


def bars(g):
    """Share of the frame lost to black bars, as (top and bottom, left and right)."""
    top = g.max(0)
    rows, cols = np.percentile(top, 98, axis=1) < 24, np.percentile(top, 98, axis=0) < 24

    def edge(line):
        a = next((i for i, v in enumerate(line) if not v), len(line))
        b = next((i for i, v in enumerate(line[::-1]) if not v), len(line))
        return 0 if a >= len(line) else (a + b) / len(line)
    return edge(rows), edge(cols)


def measure(path):
    path = Path(path)
    if not path.is_file():
        die("no such file: %s" % path)
    m = probe(path)
    g = frames(path, FPS, GW, GH)
    f = g.astype(np.float32) / 255
    move = np.abs(np.diff(f, axis=0)).mean((1, 2)) if len(f) > 1 else np.zeros(1)
    cuts = [i for i in range(len(move)) if move[i] > CUT and move[i] == move[max(0, i - 2): i + 3].max()]
    dead = [(a / FPS, b / FPS) for a, b in runs(move < STILL) if (b - a) / FPS >= DEAD]
    first = next((i for i, v in enumerate(move) if v >= STILL), None)
    level, lufs = sound(path) if m["audio"] else (np.array([]), None)
    heard = next((i for i, v in enumerate(level) if v > -45), None)
    a, b = f[0].ravel(), f[-1].ravel()
    flat = a.std() < 0.02 or b.std() < 0.02
    loop = 0.0 if flat else max(0.0, float(np.corrcoef(a, b)[0, 1])) * max(0.0, 1 - 2 * float(np.abs(a - b).mean()))
    tb, lr = bars(g[:: max(1, len(g) // 40)])
    m.update({
        "file": path.name,
        "first_move": None if first is None else round(first / FPS, 1),
        "blank_open": bool(a.std() < 0.02),
        "cuts": [round((c + 1) / FPS, 1) for c in cuts],
        "cuts_in_3s": sum((c + 1) / FPS <= 3 for c in cuts),
        "dead_spots": [[round(x, 1), round(y, 1)] for x, y in dead],
        "loop_match": int(round(loop * 100)),
        "sound_starts": None if heard is None else round(heard / FPS, 1),
        "loudness": lufs,
        "bars_top_bottom": round(tb, 3), "bars_sides": round(lr, 3),
        "opening_vs_rest": round(float(np.median(move[: 3 * FPS]) / max(np.median(move[3 * FPS:]), 1e-6)), 2) if len(move) > 4 * FPS else None,
    })
    return m, move, level


def findings(m):
    """(level, second or None, text). FIX = wrong, LOOK = decide yourself, OK = fine."""
    out, add = [], lambda *a: out.append(a)
    shape = m["width"] / m["height"]
    if abs(shape - 9 / 16) > 0.01:
        add("LOOK" if 0.99 < shape <= 1.01 else "FIX", None, "The picture is %dx%d, not 9:16." % (m["width"], m["height"]))
    elif m["width"] < 720:
        add("FIX", None, "Only %d pixels wide. Export at 1080x1920." % m["width"])
    else:
        add("OK", None, "9:16, %dx%d." % (m["width"], m["height"]))
    if m["seconds"] > 180:
        add("FIX", None, "Longer than 3 minutes: YouTube will not treat it as a Short.")
    if m["bars_top_bottom"] > 0.03 or m["bars_sides"] > 0.03:
        add("FIX", None, "Black bars take %d%% of the frame." % round(100 * max(m["bars_top_bottom"], m["bars_sides"])))
    if m["blank_open"]:
        add("FIX", 0, "It opens on an empty picture.")
    elif m["first_move"] is None:
        add("FIX", 0, "Nothing moves in the whole video.")
    elif m["first_move"] >= 0.8:
        add("FIX", 0, "Nothing moves until %.1f s." % m["first_move"])
    else:
        add("OK", 0, "It moves from %.1f s on." % m["first_move"])
    if m["opening_vs_rest"] is not None and m["opening_vs_rest"] < 0.5:
        add("LOOK", 0, "The first 3 seconds move only %d%% as much as the rest. Does the best moment come too late?" % round(100 * m["opening_vs_rest"]))
    for a, b in m["dead_spots"]:
        if a > 0.2 or m["first_move"] is not None and m["first_move"] < 0.8:
            add("LOOK", a, "Dead spot: the picture stands still for %.1f s." % (b - a))
    if not m["audio"] or m["sound_starts"] is None:
        add("LOOK", None, "No sound at all. Fine if you add it in the app.")
    elif m["sound_starts"] > 0.5:
        add("LOOK", 0, "Silent until %.1f s." % m["sound_starts"])
    else:
        add("OK", 0, "Sound starts at %.1f s." % m["sound_starts"])
    if m["loudness"] is not None and m["sound_starts"] is not None and m["loudness"] < -24:
        add("LOOK", None, "Quiet: %.0f LUFS. Next to other videos it will sound weak." % m["loudness"])
    if m["loop_match"] >= 80:
        add("OK", m["seconds"], "The end runs into the beginning (%d%% match)." % m["loop_match"])
    order = {"FIX": 0, "LOOK": 1, "OK": 2}
    return sorted(out, key=lambda x: (order[x[0]], x[1] or 0))


def diagnosis(m):
    """(name, one line, healthy). The one thing people remember and show. Only from what was measured."""
    if m["first_move"] is None:
        return "FLATLINE", "Nothing moves in the whole video.", False
    if m["blank_open"]:
        return "BLACKOUT", "It opens on an empty picture.", False
    if m["first_move"] >= 0.8:
        return "OVERSLEPT", "Nothing moves until %.1f s." % m["first_move"], False
    dead = sum(b - a for a, b in m["dead_spots"])
    if dead:
        return "SKIPS A BEAT", "%.1f s where the picture stands still." % dead, False
    if m["opening_vs_rest"] is not None and m["opening_vs_rest"] < 0.5:
        return "LATE BLOOMER", "The first 3 seconds move only %d%% as much as the rest." % round(100 * m["opening_vs_rest"]), False
    broken = next((text for kind, _, text in findings(m) if kind == "FIX"), None)
    if broken:
        return "BROKEN BONE", broken, False
    if m["sound_starts"] is None:
        return "SILENT TYPE", "No sound at all.", False
    if m["sound_starts"] > 0.5:
        return "SILENT TYPE", "No sound until %.1f s." % m["sound_starts"], False
    return "HEALTHY PULSE", "Nothing broken found.", True


def font(size):
    return ImageFont.load_default(size)


BG, INK, DIM, LINE, RED, GRID = (6, 14, 24), (222, 240, 250), (112, 146, 168), (120, 220, 255), (255, 92, 82), (18, 38, 56)


def wrap(text, face, wide):
    rows, row = [], ""
    for word in text.split():
        if face.getlength((row + " " + word).strip()) > wide:
            rows.append(row)
            row = word
        else:
            row = (row + " " + word).strip()
    return rows + [row]


def bones(rgb, w, h):
    """A frame the way an x-ray film would show it."""
    im = Image.fromarray(rgb).convert("L").resize((w, h), Image.LANCZOS)
    a = 1 - np.asarray(im, np.float32) / 255
    a = np.clip((a - a.min()) / max(float(np.ptp(a)), 1e-3), 0, 1) ** 1.25
    lo, hi = np.array([8, 22, 38], np.float32), np.array([196, 236, 255], np.float32)
    return Image.fromarray((lo + a[..., None] * (hi - lo)).astype(np.uint8))


def header(d, m, W, X):
    name, _, healthy = diagnosis(m)
    d.text((X, 46), "X-RAY SAYS", font=font(28), fill=DIM)
    d.text((X, 84), name, font=font(80), fill=LINE if healthy else RED)
    d.text((W - X, 46), PLACE, font=font(28), fill=DIM, anchor="ra")
    d.text((W - X, 84), "%.1f seconds" % m["seconds"], font=font(28), fill=DIM, anchor="ra")


def footer(d, W, X):
    d.text((X, 1262), "What does yours say?", font=font(24), fill=INK)
    d.text((W - X, 1262), REPO, font=font(24), fill=LINE, anchor="ra")


def card(path, m, move, out):
    W, H, X = 1080, 1350, 64
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    header(d, m, W, X)
    small = frames(path, max(0.1, 6 / max(m["seconds"], 0.5)), 270, 480, "rgb24")
    pick = [small[min(len(small) - 1, int(round(i * (len(small) - 1) / 5)))] for i in range(6)]
    fw, fh, gap = 150, 267, 10
    for i, frame in enumerate(pick):
        im.paste(bones(frame, fw, fh), (X + i * (fw + gap), 196))
    # pulse: how much the picture changes, second by second
    top, bot = 560, 860
    left, right, mid = X, W - X, (top + bot) // 2
    wide = right - left
    sec = max(m["seconds"], 0.1)
    at = lambda s: left + wide * min(1, s / sec)
    step = 1 if sec <= 16 else 5 if sec <= 75 else 15
    s = 0
    while s <= sec:
        d.line((at(s), top, at(s), bot), fill=GRID, width=2)
        d.text((at(s), bot + 10), "%d" % s, font=font(22), fill=DIM, anchor="ma")
        s += step
    d.text((left, top - 46), "PULSE", font=font(30), fill=INK)
    d.text((right, top - 42), "how much the picture changes", font=font(24), fill=DIM, anchor="ra")
    for a, b in m["dead_spots"]:
        d.rectangle((at(a), top, at(b), bot), fill=(58, 20, 26))
        if at(b) - at(a) > 90:
            d.text(((at(a) + at(b)) / 2, top + 14), "dead", font=font(24), fill=RED, anchor="ma")
    big = np.percentile(move, 96) + 1e-6
    amp = np.clip(move / big, 0, 1) ** 0.6 * (bot - top) * 0.46
    pts = []
    for i, v in enumerate(amp):
        x = left + wide * (i + 0.5) / len(amp)
        pts.append((x, mid - v if i % 2 == 0 else mid + v))
    d.line([(left, mid)] + pts + [(right, mid)], fill=LINE, width=4, joint="curve")
    # four readings
    dead = sum(b - a for a, b in m["dead_spots"])
    show = lambda v: "never" if v is None else "%.1f s" % v
    cells = [("FIRST MOVE", show(m["first_move"]), m["blank_open"] or m["first_move"] is None or m["first_move"] >= 0.8),
             ("DEAD SPOTS", "none" if not dead else "%.1f s" % dead, dead > 0),
             ("SOUND STARTS", show(m["sound_starts"]), m["sound_starts"] is None or m["sound_starts"] > 0.5),
             ("FIRST 3 S", "-" if m["opening_vs_rest"] is None else "%d%%" % min(999, round(100 * m["opening_vs_rest"])), (m["opening_vs_rest"] or 1) < 0.5)]
    cw = wide / 4
    for i, (name, value, bad) in enumerate(cells):
        x = left + i * cw
        d.text((x, 940), name, font=font(24), fill=DIM)
        d.text((x, 972), value, font=font(58), fill=RED if bad else INK)
    bad = [t for t in findings(m) if t[0] != "OK"][:3]
    y = 1078
    room = 4
    for kind, _, text in bad or [("OK", None, "Nothing broken found.")]:
        rows = wrap(text, font(26), wide)
        if len(rows) > room:
            break
        for row in rows:
            d.text((left, y), row, font=font(26), fill=RED if kind == "FIX" else INK)
            y += 36
        room -= len(rows)
    d.line((left, 1238, right, 1238), fill=GRID, width=2)
    footer(d, W, X)
    im.save(out)


def sheet(path, m, out):
    """The opening in full colour with the parts the app covers, for a person or an AI to look at."""
    want = [t for t in (0, 0.5, 1, 2, 3) if t < m["seconds"] - 0.1] + [max(0, m["seconds"] - 0.1)]
    small = frames(path, FPS, 270, 480, "rgb24")
    im = Image.new("RGB", (len(want) * 280 + 10, 540), BG)
    d = ImageDraw.Draw(im)
    top, bottom, l, r = SAFE
    for i, t in enumerate(want):
        x = 10 + i * 280
        pic = Image.fromarray(small[min(len(small) - 1, int(t * FPS))]).convert("RGB")
        veil = Image.new("RGB", pic.size, RED)
        mask = Image.new("L", pic.size, 82)
        ImageDraw.Draw(mask).rectangle((270 * l, 480 * top, 270 * (1 - r), 480 * (1 - bottom)), fill=0)
        im.paste(Image.composite(veil, pic, mask), (x, 10))
        d.text((x + 135, 498), ("last frame" if i == len(want) - 1 else "%.1f s" % t), font=font(24), fill=INK, anchor="ma")
    im.save(out)


def compare(folder, views):
    files = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in KINDS)
    if not files:
        die("no videos in %s" % folder)
    seen = {}
    if views:
        with open(views, newline="", encoding="utf-8-sig") as fh:
            for row in csv.reader(fh):
                if len(row) > 1 and row[1].strip().replace(",", "").isdigit():
                    seen[row[0].strip()] = int(row[1].strip().replace(",", ""))
    rows = []
    for p in files:
        m, _, _ = measure(p)
        m["views"] = seen.get(p.name, seen.get(p.stem))
        rows.append(m)
    rows.sort(key=lambda m: -(m["views"] if m["views"] is not None else -1))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?")
    output = ap.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true")
    output.add_argument("--csv", action="store_true", help="write the comparison table as CSV")
    ap.add_argument("--out", help="folder for the two pictures (default: next to the video)")
    ap.add_argument("--compare", metavar="FOLDER")
    ap.add_argument("--views", metavar="CSV")
    a = ap.parse_args()
    if a.csv and not a.compare:
        ap.error("--csv requires --compare FOLDER")
    need()
    if a.compare:
        rows = compare(a.compare, a.views)
        if a.json:
            print(json.dumps(rows, indent=1))
            return
        if a.csv:
            sys.stdout.reconfigure(encoding="utf-8", newline="")
            writer = csv.writer(sys.stdout)
            writer.writerow(["file", "views", "seconds", "first_move", "cuts", "dead_seconds", "opening_vs_rest"])
            for m in rows:
                dead = sum(y - x for x, y in m["dead_spots"])
                writer.writerow([m["file"], m["views"], m["seconds"], m["first_move"],
                                 len(m["cuts"]), round(dead, 1), m["opening_vs_rest"]])
            return
        print("%-28s %9s %7s %6s %6s %6s %6s" % ("video", "views", "length", "move", "cuts", "dead", "first3"))
        for m in rows:
            print("%-28s %9s %6.1fs %5ss %6d %5.1fs %6s" % (m["file"][:28], "-" if m["views"] is None else m["views"], m["seconds"],
                  m["first_move"], len(m["cuts"]), sum(y - x for x, y in m["dead_spots"]), "-" if m["opening_vs_rest"] is None else "%d%%" % round(100 * m["opening_vs_rest"])))
        if len([m for m in rows if m["views"] is not None]) < 10:
            print("\nFewer than 10 videos with views: read this as a hint, not as a rule.")
        return
    if not a.video:
        ap.error("give a video file, or --compare FOLDER")
    m, move, _ = measure(a.video)
    out = Path(a.out) if a.out else Path(a.video).resolve().parent
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(a.video).stem
    pics = [str(out / (stem + ".xray.png")), str(out / (stem + ".frames.png"))]
    card(a.video, m, move, pics[0])
    sheet(a.video, m, pics[1])
    f = findings(m)
    name, why, _ = diagnosis(m)
    if a.json:
        print(json.dumps({**m, "diagnosis": name, "findings": [{"level": k, "at": t, "text": x} for k, t, x in f], "pictures": pics}, indent=1))
        return
    print("%s  %.1f s  %dx%d\n\n  X-RAY SAYS: %s\n" % (m["file"], m["seconds"], m["width"], m["height"], name))
    for k, t, x in f:
        print("  %-5s %s" % (k, x))
    print("\n  picture to share: %s\n  opening to judge: %s\n  words to post with it: X-ray of my Short: %s. %s What does yours say? %s\n\nThis measures the file. It cannot know if the idea is good, and it does not predict views." % (*pics, name, why, REPO))


if __name__ == "__main__":
    main()
