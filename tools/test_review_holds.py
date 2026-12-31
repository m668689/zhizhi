import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tools import review_holds as review


class HoldTests(unittest.TestCase):
    def test_cut_and_end_of_video(self):
        a, b = bytes([10]), bytes([90])
        self.assertEqual(list(review.holds([a] * 18 + [b] * 20)), [(0, 18), (18, 38)])
        self.assertEqual(list(review.holds([a] * 17 + [b] * 17)), [])

    def test_slow_drift_does_not_count_as_hold(self):
        # Each step changes the mean by only 0.5, but the drawing keeps moving.
        drift = [bytes([i // 2, (i + 1) // 2]) for i in range(30)]
        self.assertEqual(list(review.holds(drift)), [])

    def test_empty_or_truncated_output_is_not_a_pass(self):
        for size in (0, review.SIZE + 1):
            with self.assertRaises(ValueError):
                list(review.frames(io.BytesIO(bytes(size))))

    def test_clock_rollover(self):
        self.assertEqual(review.clock(361), "01:00.17")

    @unittest.skipUnless(shutil.which("ffmpeg"), "requires ffmpeg")
    def test_changing_subtitle_band(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "subtitle test.mkv"
            source = ("color=gray:s=320x160:r=24:d=4[top];"
                      "testsrc2=s=320x20:r=24:d=4[sub];[top][sub]vstack")
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source,
                            "-c:v", "ffv1", str(path)], check=True)
            self.assertEqual(review.scan(path), [(0, 24)])
