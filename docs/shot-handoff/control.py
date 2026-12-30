"""Optional single-writer checks. Only space 1 writes its private episode log."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from check import check, digest, text, unique_keys


def append(path, event, create=False):
    event["at"] = datetime.now(timezone.utc).isoformat()
    line = json.dumps(event, sort_keys=True) + "\n"
    with path.open("x" if create else "a", encoding="utf-8", newline="\n") as stream:
        stream.write(line)


def history(path):
    data = path.read_text(encoding="utf-8")
    if not data.endswith("\n"):
        raise ValueError("restore the incomplete control log")
    entries = [json.loads(row, object_pairs_hook=unique_keys) for row in data.splitlines()]
    pinned = None
    for row in entries:
        if not (isinstance(row, dict) and text(row.get("episode")) and text(row.get("bundle"))
                and type(row.get("revision")) is int and row["revision"] > 0
                and text(row.get("at")) and datetime.fromisoformat(row["at"]).utcoffset() is not None):
            raise ValueError("invalid control record")
        if row.get("action") == "pin":
            if pinned and (row["episode"] != pinned["episode"] or row["revision"] <= pinned["revision"]):
                raise ValueError("out-of-order control log")
            pinned = row
        elif (not pinned or row.get("action") not in ("opened", "denied")
              or not all(text(row.get(k)) for k in ("receiver", "by", "proof"))
              or any(row[k] != pinned[k] for k in ("episode", "revision", "bundle"))):
            raise ValueError("receipt does not match its registration")
    return entries


def current(events, pin, advance=False):
    if events[0]["episode"] != pin["episode"]:
        raise ValueError("wrong episode log")
    last = max(i for i, item in enumerate(events) if item["action"] == "pin")
    previous = events[last]
    if advance and pin["revision"] > previous["revision"]:
        return []
    if pin["revision"] != previous["revision"]:
        raise ValueError("not the current revision")
    if pin["bundle"] != previous["bundle"]:
        raise ValueError("conflicting bundle at current revision")
    return events[last + 1:]


def control(log, action, plan=None, receiver=None, by=None, proof=None, **release):
    if action == "denied":
        # A real access failure may leave the recipient with no downloaded package.
        events = history(log)
        row = next(item for item in reversed(events) if item["action"] == "pin")
        pin = {name: row[name] for name in ("episode", "revision", "bundle")}
        return access(log, pin, current(events, pin), action, receiver, by, proof)
    if log.resolve().is_relative_to(plan.resolve().parent):
        raise ValueError("keep the independent control log outside the package")
    result = check(plan)
    m = result["manifest"]
    pin = dict(episode=m["episode"], revision=m["revision"], bundle=result["bundle_sha256"])
    if action == "start":
        append(log, dict(action="pin", **pin), create=True)
        return dict(status="PINNED", **pin)
    if action in ("form", "preflight") and release["form"].resolve().is_relative_to(plan.resolve().parent):
        raise ValueError("keep the review form outside the package")
    events = history(log)
    records = current(events, pin, action == "advance")
    if action == "advance":
        if any(row.get("bundle") == pin["bundle"] for row in events):
            return {"status": "UNCHANGED"}
        append(log, dict(action="pin", **pin))
        return dict(status="PINNED", **pin)
    return access(log, pin, records, action, receiver, by, proof, **release)


def access(log, pin, records, action, receiver, by, proof, **release):
    if not text(receiver) or receiver != receiver.strip():
        raise ValueError("name the destination")
    receipt = next((row for row in reversed(records) if row["receiver"] == receiver), None)
    if action in ("opened", "denied"):
        if not (text(by) and text(proof)):
            raise ValueError("specify the actual checker and a private evidence reference")
        if receipt and receipt["action"] == action:
            return {"status": "DUPLICATE", "access": receipt["action"]}
        if action == "opened" and any(row["receiver"] == receiver and row["proof"] == proof
                                      for row in records):
            raise ValueError("reopen and provide fresh evidence after a hold")
        append(log, dict(action=action, receiver=receiver, by=by, proof=proof, **pin))
        return {"status": "RECEIVED" if action == "opened" else "ON_HOLD"}
    if not receipt or receipt["action"] != "opened":
        raise ValueError("no successful access check for this destination and revision")
    return preflight(pin, receipt, action, **release)


GATES = ("script", "samples", "voice", "full_watch", "owner", "ai_declaration")


def preflight(pin, receipt, action, render, copy, account, platform, form):
    if not (text(account) and text(platform) and render.is_file() and render.stat().st_size
            and copy.is_file() and text(copy.read_text(encoding="utf-8-sig"))):
        raise ValueError("need a render, UTF-8 post text, platform and account")
    target = dict(**pin, receiver=receipt["receiver"], received=receipt["at"],
                  access_proof=receipt["proof"],
                  render_sha256=digest(render), copy_sha256=digest(copy),
                  account=account, platform=platform)
    if action == "form":
        empty = dict(approved=False, by="", at="", proof="")
        record = dict(target=target, **{gate: empty for gate in GATES})
        with form.open("x", encoding="utf-8") as stream:
            json.dump(record, stream, ensure_ascii=False, indent=2)
        return {"status": "AWAITING_REVIEW"}
    if action != "preflight" or not form.is_file():
        raise ValueError("review form missing")
    record = json.loads(form.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    if not isinstance(record, dict) or record.get("target") != target:
        raise ValueError("review target changed")
    for gate in GATES:
        review = record.get(gate)
        if not (isinstance(review, dict) and review.get("approved") is True
                and all(text(review.get(key)) for key in ("by", "at", "proof"))):
            raise ValueError(f"missing approval or evidence for {gate}")
        at = datetime.fromisoformat(review["at"])
        if at.utcoffset() is None or at > datetime.now(timezone.utc):
            raise ValueError(f"{gate}: need the actual time with timezone")
        if gate in ("owner", "ai_declaration", "full_watch"):
            if at < datetime.fromisoformat(receipt["at"]).replace(microsecond=0):
                raise ValueError(f"{gate}: review must cover this delivery")
    return {"status": "RECORDS_PRESENT", "target": target}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="one private JSONL file per episode")
    verbs = parser.add_subparsers(dest="action", required=True)
    for name in ("start", "advance", "opened", "denied", "form", "preflight"):
        sub = verbs.add_parser(name)
        if name != "denied":
            sub.add_argument("plan", type=Path)
        if name in ("start", "advance"):
            continue
        sub.add_argument("--receiver", required=True)
        if name in ("opened", "denied"):
            sub.add_argument("--by", required=True)
            sub.add_argument("--proof", required=True)
        else:
            for field in ("render", "copy", "account", "platform", "form"):
                sub.add_argument("--" + field, required=True,
                                 type=str if field in ("account", "platform") else Path)
    args = parser.parse_args()
    try:
        result = control(**vars(args))
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"BLOCKED\n{error}")
    print(json.dumps(result, indent=2))
    return 1 if args.action == "denied" else 0


if __name__ == "__main__":
    sys.exit(main())
