import json
from pathlib import Path
import tempfile
import unittest
import wave

from tools.voice_cues import check, identify, unique_fields


EXAMPLE = Path(__file__).resolve().parents[1] / "docs" / "voice-cues.example.json"


class VoiceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.wav"
        with wave.open(str(self.path), "wb") as wav:
            wav.setparams((1, 2, 8000, 0, "NONE", ""))
            wav.writeframes(bytes(40000))  # 2.5 seconds of silence
        self.audio = identify(self.path)
        self.sheet = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.inputs = self.sheet["voice_inputs"]
        for key in self.inputs:
            self.inputs[key] = self.audio[0]
        self.cue = self.sheet["cues"][0]

    def test_silence_fixture_and_missing_approval(self):
        self.assertEqual(self.audio[1], 2500)
        self.assertEqual(check(self.sheet, *self.audio), [])
        self.inputs["approved"] = None
        self.assertIn("approved", check(self.sheet, *self.audio)[0])

    def test_same_name_and_duration_but_different_audio(self):
        self.path.write_bytes(self.path.read_bytes()[:-1] + b"\x01")
        new = identify(self.path)
        self.assertEqual(new[1], self.audio[1])
        self.assertEqual(len(check(self.sheet, *new)), 4)
        for key in ("approved", "actions", "word_marks"):
            self.inputs[key] = new[0]
        self.assertEqual(check(self.sheet, *new), ["lip_sync: missing or different voice input"])

    def test_second_occurrence_not_first(self):
        self.cue["gesture_peak_ms"] = 300
        self.assertIn("-1150 ms", check(self.sheet, *self.audio)[0])
        for value in (0, 3, True):
            self.cue["occurrence"] = value
            with self.assertRaises(ValueError):
                check(self.sheet, *self.audio)

    def test_tolerance_and_end_exclusive(self):
        self.cue["gesture_peak_ms"] = 1350
        self.cue["reveal_ms"] = 1550
        self.assertEqual(check(self.sheet, *self.audio), [])
        self.cue["gesture_peak_ms"] = 1349
        self.cue["reveal_ms"] = 2300
        issues = check(self.sheet, *self.audio)
        self.assertIn("-101 ms", issues[0])
        self.assertIn("outside narration", issues[1])

    def test_marks_must_be_ordered_and_inside_narration(self):
        for time in (300, 299, 2300, "1450"):
            self.sheet["marks"][1][1] = time
            with self.assertRaises(ValueError):
                check(self.sheet, *self.audio)

    def test_narration_cannot_outlast_file(self):
        self.sheet["narration_ms"][1] = 2501
        with self.assertRaises(ValueError):
            check(self.sheet, *self.audio)

    def test_truncated_audio(self):
        self.path.write_bytes(self.path.read_bytes()[:-2])
        with self.assertRaises(ValueError):
            identify(self.path)

    def test_duplicate_json_field(self):
        with self.assertRaises(ValueError):
            json.loads('{"approved":null,"approved":"abc"}', object_pairs_hook=unique_fields)
