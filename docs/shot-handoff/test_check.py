"""Run with python -B docs/shot-handoff/test_check.py. Synthetic bytes only."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from check import check


class Example:
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.plan = Path(tmp.name) / "plan.json"
        self.payload = self.plan.parent / "payload"
        self.payload.mkdir()
        (self.payload / "A001.txt").write_bytes(b"diagram")
        (self.payload / "A002.txt").write_bytes(b"narration")
        self.data = {
            "schema": 1, "episode": "DEMO-001", "revision": 1, "inventory_complete": True,
            "voice_asset": "A002", "voice_sha256": hashlib.sha256(b"narration").hexdigest(),
            "assets": [
                {"id": "A001", "url": "https://example.org/a", "file": "A001.txt", "rights": "own"},
                {"id": "A002", "url": "https://example.org/b", "file": "A002.txt", "rights": "own"},
            ],
            "shots": [
                {"id": "S001", "decision": "One source or two?", "assets": ["A001"],
                 "source": "https://example.org/report", "anchor": "Summary, paragraph 2",
                 "placeholder": False, "ms": [0, 400, 900], "cue": "source"},
                {"id": "S002", "decision": "Ready to check?", "assets": ["A001"],
                 "no_claim": "Transition to exercise", "placeholder": False,
                 "ms": [900, 900, 1800], "cue": "check"},
            ],
        }

    def prepare(self, expected=None):
        self.plan.write_bytes(json.dumps(self.data).encode("utf-8"))
        return check(self.plan, expected)


class HandoffTests(Example, unittest.TestCase):
    def test_repeatable_handoff_and_shared_asset(self):
        result = self.prepare()
        self.assertEqual(result["status"], "PREPARED")
        received = self.prepare(result["bundle_sha256"])
        self.assertEqual(received["status"], "MATCHED")
        self.assertEqual(len(received["manifest"]["files"]), 2)
        self.assertNotIn("https://", json.dumps(received))

    def test_changed_bytes_under_same_name(self):
        original = self.prepare()
        (self.payload / "A001.txt").write_bytes(b"replaced")
        with self.assertRaisesRegex(ValueError, "differs"):
            check(self.plan, original["bundle_sha256"])

    def test_changed_cue_with_same_revision(self):
        original = self.prepare()
        self.data["shots"][0]["ms"][1] += 1
        with self.assertRaisesRegex(ValueError, "differs"):
            self.prepare(original["bundle_sha256"])

    def test_voice_change_needs_a_new_lock(self):
        (self.payload / "A002.txt").write_bytes(b"new narration")
        with self.assertRaisesRegex(ValueError, "voice does not match"):
            self.prepare()

    def test_reject_incomplete_or_invalid_shots(self):
        for field, value, error in [
            ("id", "S002", "duplicate ID"),
            ("assets", ["A999"], "unknown asset"),
            ("assets", ["A001", "A001"], "duplicate asset"),
            ("placeholder", True, "placeholder"),
            ("placeholder", "false", "placeholder"),
            ("ms", [0, 900, 900], "milliseconds"),
            ("anchor", "", "anchor"),
            ("source", "file:///report", "source URL"),
        ]:
            with self.subTest(field=field, value=value):
                shot = self.data["shots"][0]
                old, shot[field] = shot[field], value
                with self.assertRaisesRegex(ValueError, error):
                    self.prepare()
                shot[field] = old

    def test_reject_broken_mapping_or_unconfirmed_media(self):
        for field, value, error in [
            ("id", "A002", "duplicate ID"),
            ("url", "C:/clips/card.png", "incomplete mapping"),
            ("url", "https://user:pass@example.org", "incomplete mapping"),
            ("file", "../card.txt", "expected a file"),
            ("file", "A001.png", "local copy"),
            ("rights", "pending", "reuse decision"),
            ("rights", "cleared", "proof reference"),
        ]:
            with self.subTest(field=field):
                asset = self.data["assets"][0]
                old, asset[field] = asset[field], value
                with self.assertRaisesRegex(ValueError, error):
                    self.prepare()
                asset[field] = old

    def test_extra_files_and_empty_files(self):
        (self.payload / "other.txt").write_bytes(b"do not include")
        with self.assertRaisesRegex(ValueError, "unlisted"):
            self.prepare()
        (self.payload / "A001.txt").write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "empty"):
            self.prepare()

    def test_duplicate_fields_do_not_silently_replace_an_earlier_value(self):
        self.plan.write_text('{"schema": 1, "schema": 1}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
            check(self.plan)

    def test_public_example_blocks_without_guessing_materials(self):
        with self.assertRaises(ValueError) as result:
            check(Path(__file__).with_name("zz-002.example.json"))
        details = str(result.exception)
        self.assertIn("inventory is incomplete", details)
        self.assertEqual(details.count("incomplete mapping"), 10)
        for key in ("S008", "S010"):
            self.assertIn(key + ": placeholder", details)
        self.assertIn("no final voice", details)


if __name__ == "__main__":
    unittest.main()
