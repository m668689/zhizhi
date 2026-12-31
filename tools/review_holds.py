"""List low-motion candidates for editorial review. No video or audio is written."""
import argparse
from pathlib import Path
import subprocess

# Episode 1 has a bottom subtitle strip. Compare only the upper 80% at 6 Hz.
HZ = 6
SIZE = 160 * 72
MIN_SAMPLES = 3 * HZ


def changed(a, b):
    # A small allowance for compression noise on a held drawing (8-bit luma).
    return sum(abs(x - y) for x, y in zip(a, b)) > len(a) * 0.6


def holds(samples):
    """Half-open sample ranges. Check the first sample too, to catch slow pans."""
    anchor = last = None
    start = count = 0
    for frame in samples:
        if anchor is None:
            anchor = frame
        elif changed(last, frame) or changed(anchor, frame):
            if count - start >= MIN_SAMPLES:
                yield start, count
            start, anchor = count, frame
        last = frame
        count += 1
    if count - start >= MIN_SAMPLES:
        yield start, count


def frames(stream):
    seen = False
    while True:
        frame = stream.read(SIZE)
        if not frame:
            if not seen:
                raise ValueError("no video samples")
            return
        if len(frame) != SIZE:
            raise ValueError("incomplete video sample")
        seen = True
        yield frame


def scan(path):
    if not path.is_file():
        raise ValueError("expected a local video file")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path.resolve()),
           "-map", "0:v:0", "-an", "-vf",
           f"setpts=PTS-STARTPTS,fps={HZ},scale=160:90,crop=160:72:0:0,format=gray",
           "-f", "rawvideo", "pipe:1"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        with proc.stdout as stream:
            spans = list(holds(frames(stream)))
        if proc.wait():
            raise ValueError("video decoding failed")
    return spans


def clock(sample):
    minutes, rem = divmod(sample, HZ * 60)
    return f"{minutes:02d}:{rem / HZ:05.2f}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    try:
        results = scan(parser.parse_args().file)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print("Start        End          Review holds >= 3s (approx.)")
    for first, end in results:
        print(f"{clock(first)}     {clock(end)}     {(end-first) / HZ:.2f}s")
