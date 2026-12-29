"""Makes small videos with known faults and checks that the x-ray sees each one. python3 -m unittest"""
import csv, json, subprocess, sys, tempfile, unittest
from pathlib import Path

XRAY = next(Path(__file__).resolve().parent.parent.glob("skills/*/scripts/xray.py"))
BUSY = "testsrc2=s=1080x1920:r=30"
STILL = "color=c=0x336699:s=1080x1920:r=30,drawbox=x=300:y=700:w=400:h=400:color=yellow:t=fill"


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


class Xray(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def make(self, name, picture, seconds, tone=True, extra=(), filters=None):
        out = self.dir / name
        args = ["-f", "lavfi", "-t", seconds, "-i", picture]
        if tone:
            args += ["-f", "lavfi", "-t", seconds, "-i", "sine=f=440:r=44100"]
        if filters:
            args += ["-vf", filters]
        ff(*args, "-pix_fmt", "yuv420p", "-preset", "ultrafast", *extra, out)
        return out

    def look(self, path):
        r = subprocess.run([sys.executable, str(XRAY), str(path), "--json"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        for p in d["pictures"]:
            self.assertGreater(Path(p).stat().st_size, 5000)
        return d, " | ".join(f["level"] + " " + f["text"] for f in d["findings"])

    def test_good_video(self):
        d, t = self.look(self.make("good.mp4", BUSY, 5))
        self.assertNotIn("FIX", t)
        self.assertEqual(d["dead_spots"], [])
        self.assertEqual(d["diagnosis"], "HEALTHY PULSE")
        self.assertLess(d["sound_starts"], 0.3)

    def test_nothing_moves(self):
        d, t = self.look(self.make("still.mp4", STILL, 4))
        self.assertIsNone(d["first_move"])
        self.assertIn("FIX Nothing moves in the whole video", t)
        self.assertEqual(d["diagnosis"], "FLATLINE")

    def test_dead_spot_is_found_where_it_is(self):
        a, b, c = self.make("a.mp4", BUSY, 3), self.make("b.mp4", STILL, 3), self.make("c.mp4", BUSY, 3)
        out = self.dir / "dead.mp4"
        ff("-i", a, "-i", b, "-i", c, "-filter_complex", "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1", "-preset", "ultrafast", out)
        d, _ = self.look(out)
        self.assertEqual(len(d["dead_spots"]), 1)
        self.assertAlmostEqual(d["dead_spots"][0][0], 3, delta=0.4)
        self.assertAlmostEqual(d["dead_spots"][0][1], 6, delta=0.4)
        self.assertEqual(len(d["cuts"]), 2)
        self.assertEqual(d["diagnosis"], "SKIPS A BEAT")

    def test_slow_start(self):
        a, b = self.make("s1.mp4", STILL, 2), self.make("s2.mp4", BUSY, 4)
        out = self.dir / "slow.mp4"
        ff("-i", a, "-i", b, "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1", "-preset", "ultrafast", out)
        d, t = self.look(out)
        self.assertAlmostEqual(d["first_move"], 2, delta=0.3)
        self.assertIn("FIX Nothing moves until", t)
        self.assertEqual(d["diagnosis"], "OVERSLEPT")

    def test_empty_opening(self):
        a, b = self.make("e1.mp4", "color=c=black:s=1080x1920:r=30", 1), self.make("e2.mp4", BUSY, 4)
        out = self.dir / "empty.mp4"
        ff("-i", a, "-i", b, "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1", "-preset", "ultrafast", out)
        d, t = self.look(out)
        self.assertIn("FIX It opens on an empty picture", t)
        self.assertEqual(d["diagnosis"], "BLACKOUT")

    def test_black_bars(self):
        d, t = self.look(self.make("bars.mp4", "testsrc2=s=1080x608:r=30", 4, filters="pad=1080:1920:0:656:black"))
        self.assertGreater(d["bars_top_bottom"], 0.5)
        self.assertIn("Black bars", t)
        self.assertEqual(d["diagnosis"], "BROKEN BONE")

    def test_landscape(self):
        self.assertIn("not 9:16", self.look(self.make("wide.mp4", "testsrc2=s=1280x720:r=30", 4))[1])

    def test_phone_video_with_rotation_flag(self):
        src = self.make("flat.mp4", "testsrc2=s=1920x1080:r=30", 4)
        out = self.dir / "turned.mp4"
        ff("-display_rotation", 90, "-i", src, "-c", "copy", out)
        d, t = self.look(out)
        self.assertEqual((d["width"], d["height"]), (1080, 1920))
        self.assertNotIn("not 9:16", t)

    def test_no_sound_and_late_sound(self):
        self.assertIn("No sound", self.look(self.make("mute.mp4", BUSY, 4, tone=False))[1])
        late = self.dir / "late.mp4"
        ff("-f", "lavfi", "-t", 5, "-i", BUSY, "-f", "lavfi", "-t", 3, "-i", "sine=f=440", "-af", "adelay=2000:all=1", "-pix_fmt", "yuv420p", "-preset", "ultrafast", late)
        d, t = self.look(late)
        self.assertIn("Silent until 2.0 s", t)
        self.assertEqual(d["diagnosis"], "SILENT TYPE")

    def test_late_bloomer_and_words_to_post(self):
        a, b = self.make("l1.mp4", BUSY, 4), self.make("l2.mp4", "color=c=gray:s=90x160:r=30,noise=alls=100:allf=t,scale=1080:1920", 5)
        out = self.dir / "bloom.mp4"
        ff("-i", a, "-i", b, "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1", "-preset", "ultrafast", out)
        r = subprocess.run([sys.executable, str(XRAY), str(out)], capture_output=True, text=True)
        self.assertIn("X-RAY SAYS: LATE BLOOMER", r.stdout)
        self.assertIn("What does yours say?", r.stdout)

    def test_very_short_and_long(self):
        self.look(self.make("tiny.mp4", BUSY, 0.6))
        d, t = self.look(self.make("long.mp4", "testsrc2=s=270x480:r=5", 185))
        self.assertIn("Longer than 3 minutes", t)

    def test_compare_uses_real_views(self):
        box = self.dir / "box"
        box.mkdir()
        for n in ("one.mp4", "two.mp4"):
            (box / n).write_bytes(self.make(n, BUSY, 3).read_bytes())
        with open(box / "views.csv", "w", newline="") as fh:
            csv.writer(fh).writerows([["file", "views"], ["one.mp4", "120"], ["two", "4,500"]])
        r = subprocess.run([sys.executable, str(XRAY), "--compare", str(box), "--views", str(box / "views.csv"), "--json"], capture_output=True, text=True)
        rows = json.loads(r.stdout)
        self.assertEqual([(m["file"], m["views"]) for m in rows], [("two.mp4", 4500), ("one.mp4", 120)])

    def test_compare_csv(self):
        box = self.dir / "csv"
        box.mkdir()
        name = "second, with a long filename.mp4"
        video = self.make("still.mp4", STILL, 2, tone=False)
        for n in ("first.mp4", name):
            (box / n).write_bytes(video.read_bytes())
        with open(box / "views.csv", "w", newline="") as fh:
            csv.writer(fh).writerows([["file", "views"], [name, "4,500"]])
        r = subprocess.run([sys.executable, str(XRAY), "--compare", str(box), "--csv",
                            "--views", str(box / "views.csv")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = list(csv.DictReader(r.stdout.splitlines()))
        self.assertEqual([(m["file"], m["views"]) for m in rows], [(name, "4500"), ("first.mp4", "")])
        self.assertEqual(float(rows[0]["seconds"]), 2)
        self.assertEqual(rows[0]["cuts"], "0")
        self.assertEqual(rows[0]["first_move"], "")
        self.assertGreater(float(rows[0]["dead_seconds"]), 1.5)
        self.assertEqual(rows[0]["opening_vs_rest"], "")

    def test_bad_input_says_so(self):
        for bad in (self.dir / "missing.mp4", XRAY):
            r = subprocess.run([sys.executable, str(XRAY), str(bad)], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
