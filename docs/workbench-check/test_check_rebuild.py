"""CLI regression cases using temporary copies of the public snapshot."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parent / "workbench-data.json"


class RebuildTest(unittest.TestCase):
    def setUp(self):
        self.before = json.loads(PUBLIC.read_text(encoding="utf-8"))
        self.after = json.loads(PUBLIC.read_text(encoding="utf-8"))
        self.spaces = self.after["spaces"]

    def check(self, code, *messages):
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder) / name for name in ("before.json", "after.json")]
            for path, snapshot in zip(paths, (self.before, self.after)):
                raw = snapshot if isinstance(snapshot, str) else json.dumps(snapshot)
                path.write_text(raw, encoding="utf-8")
            original = [path.read_bytes() for path in paths]
            result = subprocess.run(
                [sys.executable, "-B", str(HERE / "check_rebuild.py"), *paths],
                capture_output=True, text=True, cwd=folder,
            )
            self.assertEqual(original, [path.read_bytes() for path in paths])
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, output)
        self.assertNotIn("Traceback", output)
        for message in messages:
            self.assertIn(message, output)

    def test_public_data_cannot_prove_view_parity(self):
        self.check(3, "REVIEW", "main_view")

    def test_rename_and_reordering_keep_identity(self):
        self.before["spaces"][2]["main_view"] = self.spaces[2]["main_view"] = "score-v1"
        self.spaces[2]["name"] = "New title"
        self.spaces.reverse()
        self.check(0, "RENAME space 3", "MATCH")

    def test_duplicate_instead_of_rename(self):
        self.spaces.append(dict(self.spaces[2], id=6))
        self.check(1, "unexpected space 6", "duplicate name")

    def test_replacement_with_the_same_count(self):
        self.spaces[2]["id"] = 6
        self.check(1, "missing space 3", "unexpected space 6")

    def test_reused_id_with_another_job(self):
        self.spaces[3]["job"] = self.spaces[1]["job"]
        self.check(1, "space 4: job changed")

    def test_duplicate_id_does_not_hide_a_missing_space(self):
        self.spaces[3]["id"] = 2
        self.check(1, "duplicate space 2", "missing space 4")

    def test_timer_moved_and_weekly_schedule_changed(self):
        self.spaces[0]["timer"] = self.spaces[1].pop("timer")
        self.spaces[4]["timer"] = "Tuesdays 10:00"
        self.check(1, "space 1: timer added", "space 2: timer removed", "space 5: timer changed")

    def test_gates_are_ordered(self):
        self.after["human_gates"].reverse()
        self.check(1, "human_gates")

    def test_missing_gate_and_late_approval_are_both_reported(self):
        self.after["human_gates"].pop()
        stages = self.after["pipeline"]
        stages.append(stages.pop(stages.index("owner confirmation + AI declaration")))
        self.check(1, "human_gates changed: missing pre-publish", "before publish")

    def test_missing_publish_guard_even_with_all_human_gates(self):
        self.after["pipeline"].remove("owner confirmation + AI declaration")
        self.check(1, "before publish")

    def test_changed_view(self):
        self.before["spaces"][2]["main_view"] = "score-v1"
        self.spaces[2]["main_view"] = "unfiltered"
        self.check(1, "main_view changed")

    def test_missing_view_evidence_after_restore(self):
        self.before["spaces"][2]["main_view"] = "score-v1"
        self.check(3, "REVIEW", "main_view missing (after)")

    def test_blank_view_is_not_evidence(self):
        self.before["spaces"][2]["main_view"] = None
        self.spaces[2]["main_view"] = " "
        self.check(3, "main_view missing (before, after)")

    def test_incomplete_baseline_is_not_a_reference(self):
        self.before["spaces"].pop()
        self.check(2, "before")

    def test_malformed_id_is_not_equal_to_one(self):
        self.spaces[0]["id"] = True
        self.check(2, "after", "id")

    def test_duplicate_json_key_is_not_silently_overwritten(self):
        self.after = '{"spaces": [], "spaces": []}'
        self.check(2, "after", "duplicate JSON field")

    def test_malformed_json(self):
        self.after = '{"spaces": ['
        self.check(2, "INVALID after")


if __name__ == "__main__":
    unittest.main()
