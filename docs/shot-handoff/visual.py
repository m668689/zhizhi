"""Optional editorial warnings for the 16:9 cut, layout boxes and V3 stills."""

import argparse
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys

FPS, SIZE = 24, 160 * 80


def source(ffmpeg, path):
    if not path.is_file():
        raise ValueError("choose a local file")
    return [ffmpeg, "-nostdin", "-v", "error", "-protocol_whitelist", "file,pipe",
            "-i", str(path.resolve()), "-map", "0:v:0", "-an", "-sn", "-dn"]


def holds(stream):
    """Adjacent luma differences on a 24 fps clock. Times are sample positions."""
    previous, start, count = None, 0, 0
    spans = []
    while frame := stream.read(SIZE):
        if len(frame) != SIZE:
            raise ValueError("incomplete video sample")
        if previous is not None:
            change = sum(abs(a - b) for a, b in zip(previous, frame))
            if change > SIZE * 0.08:
                if count - 1 - start >= 3 * FPS:
                    spans.append([start / FPS, (count - 1) / FPS])
                start = count
        previous = frame
        count += 1
    if not count:
        raise ValueError("no video frames")
    if count - 1 - start >= 3 * FPS:
        spans.append([start / FPS, (count - 1) / FPS])
    return {"samples": count, "low_change_seconds": spans}


def scan(ffmpeg, video):
    cmd = source(ffmpeg, video) + [
        "-vf", "fps=24,scale=160:90:flags=area,format=gray,crop=160:80:0:0",
        "-f", "rawvideo", "pipe:1"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as process:
        with process.stdout as frames:
            result = holds(frames)
        if process.wait():
            raise ValueError("video decoding failed")
    return result


def overlaps(rows):
    """Rows are [role, start_ms, end_ms, left, top, right, bottom] in output pixels."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("need at least one layout box")
    axes = ((1, 2), (3, 5), (4, 6))
    for r in rows:
        if (not isinstance(r, list) or len(r) != 7 or r[0] not in ("source", "subtitle", "focus")
                or not all(type(n) is int for n in r[1:])
                or any(not 0 <= r[lo] < r[hi] for lo, hi in axes)):
            raise ValueError("invalid layout box or interval")
    warnings = []
    for (i, a), (j, b) in combinations(enumerate(rows, 1), 2):
        if a[0] != b[0] and all(max(a[lo], b[lo]) < min(a[hi], b[hi])
                                for lo, hi in axes):
            warnings.append(dict(rows=[i, j], ms=[max(a[1], b[1]), min(a[2], b[2])]))
    return warnings


def rgba(ffmpeg, path):
    cmd = source(ffmpeg, path) + ["-frames:v", "1", "-pix_fmt", "rgba", "-c:v", "pam",
                                  "-f", "image2pipe", "pipe:1"]
    raw = subprocess.check_output(cmd)
    header, _, pixels = raw.partition(b"ENDHDR\n")
    if not pixels or len(pixels) % 4:
        raise ValueError("invalid RGBA still")
    return header, pixels


def outside_mask(original, edited, mask):
    if len({header for header, _ in (original, edited, mask)}) != 1:
        raise ValueError("all three stills must use the same canvas")
    a, b, m = original[1], edited[1], mask[1]
    changed, protected = 0, 0
    for i in range(0, len(a), 4):
        if m[i:i+4] == b"\xff\xff\xff\xff":
            continue
        if m[i:i+4] != b"\x00\x00\x00\xff":
            raise ValueError("mask must be opaque black and white")
        protected += 1
        if a[i:i+4] != b[i:i+4]:
            changed += 1
    if not 0 < protected < len(a) // 4:
        raise ValueError("mark both editable and protected areas")
    return changed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    task = parser.add_mutually_exclusive_group(required=True)
    task.add_argument("--video", type=Path)
    task.add_argument("--layout", type=Path)
    task.add_argument("--stills", nargs=3, type=Path, metavar=("BASE", "EDIT", "MASK"))
    args = parser.parse_args()
    try:
        if args.video:
            output = scan(args.ffmpeg, args.video)
        elif args.layout:
            boxes = json.loads(args.layout.read_text(encoding="utf-8-sig"))
            output = {"overlaps": overlaps(boxes)}
        else:
            count = outside_mask(*(rgba(args.ffmpeg, path) for path in args.stills))
            output = {"changed_protected_pixels": count}
        print(json.dumps(output, indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"CHECK FAILED\n{error}")
