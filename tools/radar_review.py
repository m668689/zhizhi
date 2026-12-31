"""Build a bounded, read-only review list from a private radar export."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
from urllib.parse import urlsplit

FIELDS = ["event_id", "kind", "source_at", "primary_url", "anchor", "verified_at"]
TTL = {"news": timedelta(hours=48), "release": timedelta(days=7),
       "evergreen": timedelta(days=30)}


def timestamp(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.utcoffset() is None:
        raise ValueError("timezone required")
    return stamp.astimezone(timezone.utc)


def linked(value):
    try:
        url = urlsplit(value)
        return (url.scheme == "https" and bool(url.hostname) and url.username is None
                and not any(c.isspace() for c in value))
    except ValueError:
        return False


def review(stream, now, limit=6):
    reader = csv.DictReader(stream, strict=True)
    if reader.fieldnames != FIELDS:
        raise ValueError("expected header: " + ",".join(FIELDS))
    groups = {}
    for row in reader:
        try:
            if None in row or None in row.values():
                raise ValueError
            key, kind, source, url, anchor, checked = (row[f].strip() for f in FIELDS)
            if not re.fullmatch(r"[A-Za-z0-9_-]+", key) or kind not in TTL:
                raise ValueError
            issued = timestamp(source)
            verified = timestamp(checked) if checked else None
            if issued > now or (verified and not issued <= verified <= now):
                raise ValueError
        except ValueError:
            raise ValueError(f"invalid ID, kind, columns or time on line {reader.line_num}") from None
        groups.setdefault(key, []).append((kind, issued, url, anchor, verified))

    flags, ready = [], []
    for key, records in sorted(groups.items()):
        # Never borrow a review stamp across a changed claim/source or paragraph.
        if len({(kind, url, anchor) for kind, _, url, anchor, _ in records}) != 1:
            flags.append(("RECONCILE", key))
            continue
        kind, _, url, anchor, _ = records[0]
        if not linked(url) or not anchor:
            flags.append(("MISSING", key))
            continue
        oldest = min(row[1] for row in records)
        verified = max((row[4] for row in records if row[4]), default=None)
        due = (verified or oldest) + TTL[kind]
        if now >= due:
            flags.append(("RECHECK", key))
        elif not verified:
            flags.append(("VERIFY", key))
        else:
            ready.append((due, key))

    # Earliest expiry first for human triage, independent of topic scores.
    return flags + [("REVIEW" if i < limit else "DEFER", key)
                    for i, (_, key) in enumerate(sorted(ready))]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--as-of", required=True, help="ISO timestamp with UTC offset")
    args = parser.parse_args()
    try:
        with args.file.open(encoding="utf-8-sig", newline="") as stream:
            report = review(stream, timestamp(args.as_of))
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    for action, event in report:
        print(action, event)
