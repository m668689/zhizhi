"""Check a downloaded shot handoff locally. No network, uploads or publishing."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON field")
    return obj


def text(value):
    return isinstance(value, str) and bool(value.strip())


def https(value):
    if not text(value) or any(c.isspace() or c == "\\" for c in value):
        return False
    try:
        url = urlsplit(value)
        return (url.scheme == "https" and bool(url.hostname) and url.username is None
                and url.port != 0)
    except ValueError:
        return False


def index(rows, prefix, errors):
    result = {}
    if not isinstance(rows, list) or not rows:
        errors.append(f"missing {prefix} rows")
        return result
    for i, row in enumerate(rows, 1):
        key = row.get("id") if isinstance(row, dict) else None
        if not text(key) or not re.fullmatch(prefix + r"[0-9]{3,}", key):
            errors.append(f"invalid {prefix} ID at row {i}")
        elif key in result:
            errors.append(f"duplicate ID {key}")
        else:
            result[key] = row
    return result


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def check(path, expected=None):
    return check_bytes(path.read_bytes(), path.parent, expected)


def check_bytes(raw, directory, expected=None):
    plan = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    if not isinstance(plan, dict) or type(plan.get("schema")) is not int or plan["schema"] != 1:
        raise ValueError("expected a schema 1 plan")
    episode, revision = plan.get("episode"), plan.get("revision")
    if not text(episode) or not re.fullmatch(r"[A-Z0-9]+-[0-9]+", episode):
        raise ValueError("invalid episode ID")
    if type(revision) is not int or revision < 1:
        raise ValueError("revision must be a positive integer")

    errors = []
    if plan.get("inventory_complete") is not True:
        errors.append("inventory is incomplete")
    assets = index(plan.get("assets"), "A", errors)
    shots = index(plan.get("shots"), "S", errors)
    used = set()
    for key, shot in shots.items():
        if shot.get("placeholder") is not False:
            errors.append(f"{key}: placeholder or unknown status")
        if not text(shot.get("decision")) or not text(shot.get("cue")):
            errors.append(f"{key}: missing viewer decision or cue")
        if text(shot.get("no_claim")):
            if shot.get("source") or shot.get("anchor"):
                errors.append(f"{key}: choose evidence or an explanation for no claim")
        elif not (https(shot.get("source")) and text(shot.get("anchor"))):
            errors.append(f"{key}: missing source URL or paragraph anchor")
        times = shot.get("ms")
        if not (isinstance(times, list) and len(times) == 3
                and all(type(t) is int for t in times) and 0 <= times[0] <= times[1] < times[2]):
            errors.append(f"{key}: expected [start, cue, end] in milliseconds")
        refs = shot.get("assets")
        if not isinstance(refs, list) or not refs:
            errors.append(f"{key}: no linked assets")
            continue
        if all(text(ref) for ref in refs) and len(set(refs)) != len(refs):
            errors.append(f"{key}: duplicate asset reference")
        for ref in refs:
            if not text(ref) or ref not in assets:
                errors.append(f"{key}: unknown asset ID")
            else:
                used.add(ref)

    files = {}
    payload = directory.resolve() / "payload"
    if not payload.is_dir() or payload.is_symlink() or payload.resolve() != payload:
        errors.append("need a local payload directory beside the plan")
    else:
        for key, asset in assets.items():
            name = asset.get("file")
            if not text(name) or not re.fullmatch(key + r"\.[A-Za-z0-9]{1,12}", name):
                errors.append(f"{key}: expected a file named {key}.<extension>")
                continue
            item = payload / name
            if item.is_symlink() or not item.is_file() or item.stat().st_size == 0:
                errors.append(f"{key}: missing, linked or empty local copy")
                continue
            files[name] = digest(item)
            if "sha256" in asset:
                expected_file = asset["sha256"]
                if not text(expected_file) or expected_file.lower() != files[name]:
                    errors.append(f"{key}: file differs from registered SHA-256")
        if any(item.name not in files for item in payload.iterdir()):
            errors.append("unlisted or invalid entries in payload")

    voice = plan.get("voice_asset")
    if text(voice) and voice in assets:
        used.add(voice)
        locked = plan.get("voice_sha256")
        name = assets[voice].get("file")
        if not text(name) or not text(locked) or locked.lower() != files.get(name):
            errors.append("voice does not match the approved digest")
    else:
        errors.append("no final voice asset")

    for key, asset in assets.items():
        if not https(asset.get("url")) or not text(asset.get("file")) or key not in used:
            errors.append(f"{key}: incomplete mapping (HTTPS link, file, use in shot or voice)")
        if asset.get("rights") != "own" and not (
                asset.get("rights") == "cleared" and text(asset.get("proof_ref"))):
            errors.append(f"{key}: missing reuse decision or proof reference")

    if errors:
        raise ValueError("\n".join(errors))

    manifest = {"schema": 1, "episode": episode, "revision": revision,
                "plan_sha256": hashlib.sha256(raw).hexdigest(), "files": files}
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("ascii")
    bundle = hashlib.sha256(encoded).hexdigest()
    if expected is not None and bundle != expected.lower():
        raise ValueError("bundle differs from the expected handoff")
    return {"status": "PREPARED" if expected is None else "MATCHED",
            "bundle_sha256": bundle, "manifest": manifest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--expect", help="bundle SHA-256 from production control")
    args = parser.parse_args()
    try:
        result = check(args.plan, args.expect)
    except (ValueError, OSError) as exc:
        print(f"BLOCKED\n{exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
