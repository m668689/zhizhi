"""Rehearse with synthetic inputs. This never contacts a service."""

import csv
from datetime import datetime, timezone
import hashlib
import json
import shutil
import unittest

from check import check
from control import control, GATES, history
from freeze import ASSETS, SHOTS, freeze
from test_check import Example


class ControlTests(Example, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.digest = self.prepare()["bundle_sha256"]
        root = self.plan.parent
        self.log = root / "control.jsonl"
        sender = root / "sender"
        sender.mkdir()
        self.plan = self.plan.rename(sender / "plan.json")
        self.payload = self.payload.rename(sender / "payload")
        self.copy = root / "receiver" / "plan.json"
        shutil.copytree(sender, self.copy.parent)
        self.access = dict(receiver="edit", by="demo", proof="test-1")
        self.release = dict(receiver="edit", render=root / "render.bin", copy=root / "post.txt",
                            account="demo", platform="demo", form=root / "review.json")
        self.release["render"].write_bytes(b"test pixels")
        self.release["copy"].write_text("test caption", encoding="utf-8")
        control(self.log, "start", self.plan)

    def receive(self):
        return control(self.log, "opened", self.copy, **self.access)["status"]

    def test_pin_is_independent_and_cannot_be_reinitialized(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            control(self.plan.parent / "log", "start", self.plan)
        with self.assertRaises(FileExistsError):
            control(self.log, "start", self.plan)
        self.assertEqual(control(self.log, "advance", self.plan)["status"], "UNCHANGED")
        self.assertEqual(len(history(self.log)), 1)

    def test_wrong_episode_and_out_of_order_registrations_fail_closed(self):
        self.data["episode"] = "OTHER-002"
        self.prepare()
        with self.assertRaisesRegex(ValueError, "wrong episode"):
            control(self.log, "advance", self.plan)
        original = self.log.read_bytes()
        self.log.write_bytes(original + original)
        with self.assertRaisesRegex(ValueError, "out-of-order"):
            self.receive()
        self.log.write_bytes(original[:-1])
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.receive()

    def test_no_implicit_approval_for_other_receivers(self):
        self.receive()
        with self.assertRaisesRegex(ValueError, "no successful access"):
            control(self.log, "form", self.plan, **dict(self.release, receiver="other"))
        for key in ("receiver", "by", "proof"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                control(self.log, "opened", self.copy, **dict(self.access, **{key: " "}))

    def test_same_name_replacement_and_same_revision_edits(self):
        (self.copy.parent / "payload" / "A001.txt").write_bytes(b"different")
        with self.assertRaisesRegex(ValueError, "conflicting"):
            self.receive()
        self.data["shots"][0]["cue"] = "edit"
        self.prepare()
        with self.assertRaisesRegex(ValueError, "conflicting"):
            control(self.log, "advance", self.plan)

    def test_duplicate_and_revocation_even_without_local_files(self):
        self.assertEqual(self.receive(), "RECEIVED")
        self.assertEqual(self.receive(), "DUPLICATE")
        self.assertEqual(len(history(self.log)), 2)
        self.copy.rename(self.copy.with_suffix(".old"))
        result = control(self.log, "denied", **dict(self.access, proof="denial"))
        self.assertEqual(result["status"], "ON_HOLD")
        with self.assertRaisesRegex(ValueError, "no successful access"):
            control(self.log, "form", self.plan, **self.release)
        with self.assertRaisesRegex(ValueError, "fresh evidence"):
            control(self.log, "opened", self.plan, **self.access)

    def test_old_bundle_matches_itself_but_cannot_reenter(self):
        self.receive()
        self.data["revision"] += 1
        self.prepare()
        control(self.log, "advance", self.plan)
        self.assertEqual(check(self.copy, self.digest)["status"], "MATCHED")
        with self.assertRaisesRegex(ValueError, "current revision"):
            self.receive()
        with self.assertRaisesRegex(ValueError, "current revision"):
            control(self.log, "advance", self.copy)
        with self.assertRaisesRegex(ValueError, "no successful access"):
            control(self.log, "form", self.plan, **self.release)

    def sign_example(self):
        self.receive()
        control(self.log, "form", self.plan, **self.release)
        form = self.release["form"]
        record = json.loads(form.read_bytes())
        with self.assertRaisesRegex(ValueError, "script"):
            self.verify()
        for name in GATES:
            record[name] = dict(approved=True, by="demo", proof="test-" + name,
                                at=datetime.now(timezone.utc).isoformat())
        form.write_text(json.dumps(record), encoding="utf-8")
        self.assertEqual(self.verify()["status"], "RECORDS_PRESENT")
        return record

    def verify(self, **changes):
        return control(self.log, "preflight", self.plan, **dict(self.release, **changes))

    def test_each_review_is_required(self):
        record = self.sign_example()
        for gate in GATES:
            for field in ("approved", "by", "proof", "at"):
                with self.subTest(gate=gate, field=field):
                    changed = dict(record, **{gate: dict(record[gate], **{field: None})})
                    self.release["form"].write_text(json.dumps(changed), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, gate):
                        self.verify()

    def test_unknown_historical_review_time_is_not_inferred(self):
        record = self.sign_example()
        for stamp in ("2001-01-01T00:00:00+00:00", "2001-01-01", "2999-01-01T00:00:00+00:00"):
            record["owner"]["at"] = stamp
            self.release["form"].write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "owner"):
                self.verify()

    def test_preflight_is_bound_to_exact_target_and_receipt(self):
        self.sign_example()
        for field in ("platform", "account"):
            with self.assertRaisesRegex(ValueError, "target changed"):
                self.verify(**{field: "other"})
        for field in ("copy", "render"):
            path = self.release[field]
            saved = path.read_bytes()
            path.write_bytes(b"replaced")
            with self.assertRaisesRegex(ValueError, "target changed"):
                self.verify()
            path.write_bytes(saved)
        control(self.log, "denied", **dict(self.access, proof="denial"))
        control(self.log, "opened", self.copy, **dict(self.access, proof="new read"))
        with self.assertRaisesRegex(ValueError, "target changed"):
            self.verify()

    def test_revision_invalidates_approvals(self):
        self.sign_example()
        self.data["revision"] += 1
        self.prepare()
        control(self.log, "advance", self.plan)
        control(self.log, "opened", self.plan, **dict(self.access, proof="rev2"))
        with self.assertRaisesRegex(ValueError, "target changed"):
            self.verify()


class ExportTests(Example, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.shots = self.plan.parent / "shots.csv"
        self.assets = self.plan.parent / "assets.csv"
        self.voice = self.data["voice_sha256"]
        self.image = hashlib.sha256(b"diagram").hexdigest()
        self.row = ["", "A001", "", "A001.txt", "自有", "", "demo-space", "1",
                    "能打开", "https://example.org/1", self.image, self.image.upper(),
                    "demo-user", "2001-01-01T09:00+08:00"]

    def export(self):
        top = ["x", "期号", "DEMO-001", "当前版号", "1", "镜头已齐", "是", "锁音素材号",
               "A002", "锁音 SHA-256", self.voice]
        shot = ["", "S008", "", "A001", "", "", "否", "保留来源？", "来源",
                "0", "0", "500", "https://example.org/src", "段落 1"]
        voice = ["", "A002", "", "A002.txt", "自有", "", "", "", "",
                 "https://example.org/2", self.voice]
        for path, header, data in [(self.shots, SHOTS, [shot]), (self.assets, ASSETS, [self.row, voice])]:
            with path.open("w", encoding="utf-8-sig", newline="") as stream:
                csv.writer(stream).writerows([[], [], [], [], top, [], [],
                                               ["x"] + header.split("|"), *data])
        return freeze(self.shots, self.assets, self.plan)

    def test_export_uses_registered_bytes_omits_receipts_and_never_overwrites(self):
        result = self.export()
        self.assertEqual(result, check(self.plan))
        self.assertNotIn("demo-user", self.plan.read_text(encoding="utf-8"))
        with self.assertRaises(FileExistsError):
            self.export()
        (self.payload / "A001.txt").write_bytes(b"same name")
        with self.assertRaisesRegex(ValueError, "registered SHA"):
            check(self.plan)

    def test_no_export_on_failed_or_outdated_read(self):
        for field, value in [(8, "无权限"), (7, "2"), (11, self.voice), (13, ""),
                             (13, "2999-01-01T00:00+00:00")]:
            with self.subTest(field=field):
                saved, self.row[field] = self.row[field], value
                with self.assertRaisesRegex(ValueError, "access check"):
                    self.export()
                self.assertFalse(self.plan.exists())
                self.row[field] = saved


if __name__ == "__main__":
    unittest.main()
