"""Unit tests for the optional visual warnings, no media files or decoder needed."""

import io
import unittest

from visual import FPS, SIZE, holds, outside_mask, overlaps


class PictureTests(unittest.TestCase):
    def test_minimum_hold_cut_and_final_hold(self):
        black = bytes(SIZE)
        white = bytes([255]) * SIZE
        runs = holds(io.BytesIO(black * 73 + white * 72 + black * 73))
        self.assertEqual(runs["samples"], 218)
        self.assertEqual(runs["low_change_seconds"], [[0, 3], [145 / FPS, 217 / FPS]])
        with self.assertRaises(ValueError):
            holds(io.BytesIO(white[:-1]))

    def test_require_both_spatial_and_temporal_overlap(self):
        label = ["source", 100, 200, 560, 18, 1256, 61]
        focus = ["focus", 180, 250, 110, 12, 1170, 68]
        subtitle = ["subtitle", 100, 300, 0, 654, 1280, 720]
        self.assertEqual(overlaps([label, focus, subtitle]), [{"rows": [1, 2], "ms": [180, 200]}])
        for index, value in [(1, 200), (4, 61), (5, 560)]:
            moved = focus.copy()
            moved[index] = value
            self.assertEqual(overlaps([label, moved]), [])
        self.assertTrue(overlaps([label, ["subtitle", 100, 300, 0, 60, 1280, 120]]))
        with self.assertRaises(ValueError):
            overlaps([["source", 1, 1, 0, 0, 20, 20]])

    def test_one_edit_layer_only(self):
        dark, light = b"\0\0\0\xff", b"\xff" * 4
        base, mask = (b"two", dark * 2), (b"two", dark + light)
        self.assertEqual(outside_mask(base, mask, mask), 0)
        self.assertEqual(outside_mask(base, (b"two", light * 2), mask), 1)
        with self.assertRaises(ValueError):
            outside_mask(base, (b"other", light), mask)
        with self.assertRaises(ValueError):
            outside_mask(base, mask, (b"two", light * 2))


if __name__ == "__main__":
    unittest.main()
