"""Check one on-camera sample against the exact PCM WAV used for that shot."""
import argparse
import hashlib
import json
from pathlib import Path
import wave

TOLERANCE_MS = 100  # trial review threshold, not a lip-sync accuracy claim


def identify(path):
    with path.open("rb") as stream:
        with wave.open(stream, "rb") as audio:
            count, rate = audio.getnframes(), audio.getframerate()
            width = audio.getnchannels() * audio.getsampwidth()
            if not count:
                raise ValueError("empty voice track")
            remaining = count
            while remaining:
                n = min(remaining, 8192)
                if len(audio.readframes(n)) != n * width:
                    raise ValueError("truncated voice track")
                remaining -= n
        stream.seek(0)
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
    return digest.hexdigest(), count * 1000 // rate


def label(value):
    return isinstance(value, str) and bool(value.strip())


def check(sheet, digest, duration):
    if not isinstance(sheet, dict) or not all(label(sheet.get(k)) for k in ("shot_id", "viewer_judgment")):
        raise ValueError("shot_id and viewer_judgment required")
    sources = sheet.get("voice_inputs")
    if not isinstance(sources, dict):
        raise ValueError("voice_inputs required")
    issues = [f"{key}: missing or different voice input"
              for key in ("approved", "word_marks", "lip_sync", "actions")
              if sources.get(key) != digest]
    times = sheet.get("narration_ms")
    if not (isinstance(times, list) and len(times) == 2
            and all(type(t) is int for t in times) and 0 <= times[0] < times[1] <= duration):
        raise ValueError("narration_ms outside WAV or invalid")
    start, end = times
    marks, cues = sheet.get("marks"), sheet.get("cues")
    if not (isinstance(marks, list) and marks and isinstance(cues, list) and cues):
        raise ValueError("non-empty marks and cues required")
    previous = start - 1
    by_word = {}
    for mark in marks:
        if not (isinstance(mark, list) and len(mark) == 2 and label(mark[0])
                and type(mark[1]) is int and previous < mark[1] < end):
            raise ValueError("expected ordered [word, ms] marks inside narration")
        previous = mark[1]
        by_word.setdefault(mark[0], []).append(previous)
    for i, cue in enumerate(cues, 1):
        if not isinstance(cue, dict) or not label(cue.get("word")):
            raise ValueError(f"cue {i}: word required")
        hits = by_word.get(cue["word"], [])
        occurrence = cue.get("occurrence")
        if type(occurrence) is not int or not 1 <= occurrence <= len(hits):
            raise ValueError(f"cue {i}: word occurrence missing from marks")
        target = hits[occurrence - 1]
        for field in ("gesture_peak_ms", "reveal_ms"):
            value = cue.get(field)
            if type(value) is not int or not start <= value < end:
                issues.append(f"cue {i}: {field} missing or outside narration")
            elif abs(value - target) > TOLERANCE_MS:
                issues.append(f"cue {i}: {field} {value-target:+d} ms from target {target} ms")
    return issues


def unique_fields(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("duplicate field in cue sheet")
    return values


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wav", type=Path)
    parser.add_argument("sheet", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        fingerprint, length = identify(args.wav)
        if args.sheet is None:
            print(f"{fingerprint}  {length} ms")
        else:
            data = json.loads(args.sheet.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
            problems = check(data, fingerprint, length)
            if problems:
                for problem in problems:
                    print("REVIEW", problem)
                raise SystemExit(1)
            print("Timing records agree. Watch the render and check lips, teeth and gestures.")
    except (OSError, ValueError, EOFError, wave.Error) as error:
        parser.error(str(error) or "invalid WAV")
