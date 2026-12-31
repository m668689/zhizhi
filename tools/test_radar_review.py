import io
import unittest

from tools.radar_review import FIELDS, review, timestamp


NOW = timestamp("2027-01-04T10:00+08:00")
OLD = "2027-01-02T02:00Z"
NEW = "2027-01-04T09:00+08:00"


def item(key="A", kind="news", at=OLD, url="https://example.org/a", anchor="p1", check=OLD):
    return ",".join((key, kind, at, url, anchor, check))


def run(*rows):
    return review(io.StringIO("\n".join([",".join(FIELDS), *rows])), NOW)


class RadarTests(unittest.TestCase):
    def test_repost_cannot_renew_original_at_exact_expiry(self):
        rows = [item(), item(at=NEW, check="")]
        for order in (rows, rows[::-1]):
            self.assertEqual(run(*order), [("RECHECK", "A")])

    def test_explicit_review_can_renew(self):
        self.assertEqual(run(item(), item(check=NEW)), [("REVIEW", "A")])

    def test_untouched_and_mismatched_records(self):
        self.assertEqual(run(item(check="", at=NEW)), [("VERIFY", "A")])
        for other in (item(kind="release"), item(anchor="p2"), item(url="https://example.org/b")):
            self.assertEqual(run(item(), other), [("RECONCILE", "A")])

    def test_missing_evidence(self):
        for row in (item(url="C:/clip.mp4"), item(url=""), item(anchor=" "),
                    item(url="https://user:password@example.org")):
            self.assertEqual(run(row), [("MISSING", "A")])

    def test_cap_after_grouping_and_order_by_expiry(self):
        rows = [item(str(i), kind="evergreen") for i in range(6)]
        fresh = item("Z", kind="release")
        expect = [("REVIEW", k) for k in "Z01234"] + [("DEFER", "5")]
        self.assertEqual(run(*rows, fresh, fresh), expect)

    def test_bad_clock_and_malformed_rows_abort_report(self):
        for row in (item(check="2027-01-05T00:00Z"), item(at=NEW),
                    item(at="2027-01-02T01:00"), item(kind="unknown"),
                    item(key=""), item() + ",extra", "short"):
            with self.assertRaises(ValueError):
                run(item(), row)

    def test_release_and_evergreen_boundaries(self):
        for kind, stamp in (("release", "2026-12-28T02:00Z"),
                            ("evergreen", "2026-12-05T02:00Z")):
            self.assertEqual(run(item(kind=kind, at=stamp, check=stamp)), [("RECHECK", "A")])
