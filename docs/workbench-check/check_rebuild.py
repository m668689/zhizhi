"""Compare two local K7M4 snapshots. Never write to the workbench or the inputs."""

import argparse
import json
from pathlib import Path
import sys


APPROVAL = "owner confirmation + AI declaration"
GATES = ("script final", "sample shots", "pre-publish")
TOPIC_SPACE = 3


def unique_fields(pairs):
    # A repeated JSON key would silently overwrite the first id or timer.
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON field")
        obj[key] = value
    return obj


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def read_snapshot(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
    if not isinstance(data, dict) or not isinstance(data.get("spaces"), list):
        raise ValueError("expected an object with a spaces list")
    for key in ("human_gates", "pipeline"):
        if not isinstance(data.get(key), list) or not all(map(has_text, data[key])):
            raise ValueError(f"expected a list of strings for {key}")

    spaces, names, problems = {}, {}, []
    for index, row in enumerate(data["spaces"]):
        if not isinstance(row, dict) or type(row.get("id")) is not int or row["id"] < 1:
            raise ValueError(f"spaces[{index}] needs a positive integer id")
        sid = row["id"]
        for key in ("name", "job"):
            if not has_text(row.get(key)):
                raise ValueError(f"space {sid} needs a non-empty {key}")
        if "timer" in row and not has_text(row["timer"]):
            raise ValueError(f"space {sid} needs a non-empty timer or no timer field")
        view = row.get("main_view")
        if sid == TOPIC_SPACE and view is not None and not isinstance(view, str):
            raise ValueError(f"space {sid} main_view must be text or null")
        if sid in spaces:
            problems.append(f"duplicate space {sid}")
            continue
        spaces[sid] = row
        name = " ".join(row["name"].casefold().split())
        if name in names:
            problems.append(f"duplicate name in spaces {names[name]} and {sid}")
        names[name] = sid

    stages = data["pipeline"]
    if (
        stages.count(APPROVAL) != 1
        or stages.count("publish") != 1
        or stages.index(APPROVAL) > stages.index("publish")
    ):
        problems.append("expected one owner confirmation + AI declaration before publish")
    return spaces, data["human_gates"], problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="known-good K7M4 snapshot")
    parser.add_argument("after", type=Path, help="snapshot after the rename or rebuild")
    args = parser.parse_args()
    side = "before"
    try:
        before, gates, errors = read_snapshot(args.before)
        if errors:
            raise ValueError(", ".join(errors))
        if set(before) != {1, 2, 3, 4, 5}:
            raise ValueError("expected K7M4 space IDs 1 through 5")
        if not all("timer" in before[sid] for sid in (2, 5)):
            raise ValueError("missing radar or review timer")
        if tuple(gate for gate in gates if gate in GATES) != GATES:
            raise ValueError("check required human_gates and their order")
        side = "after"
        after, new_gates, changes = read_snapshot(args.after)
    except (OSError, ValueError) as exc:
        print(f"INVALID {side}: {exc}", file=sys.stderr)
        return 2

    for sid in sorted(before.keys() - after.keys()):
        changes.append(f"missing space {sid}")
    for sid in sorted(after.keys() - before.keys()):
        changes.append(f"unexpected space {sid}")
    for sid in sorted(before.keys() & after.keys()):
        old, new = before[sid], after[sid]
        if old["name"] != new["name"]:
            print(f"RENAME space {sid}")
        if old["job"] != new["job"]:
            changes.append(f"space {sid}: job changed")
        if old.get("timer") != new.get("timer"):
            action = "changed"
            if "timer" not in old:
                action = "added"
            elif "timer" not in new:
                action = "removed"
            changes.append(f"space {sid}: timer {action}")
    if gates != new_gates:
        missing = [gate for gate in GATES if gate not in new_gates]
        detail = "missing " + ", ".join(missing) if missing else "check steps and order"
        changes.append(f"human_gates changed: {detail}")

    views = {
        "before": before[TOPIC_SPACE].get("main_view"),
        "after": after.get(TOPIC_SPACE, {}).get("main_view"),
    }
    unknown = [side for side, view in views.items() if not has_text(view)]
    if not unknown and views["before"] != views["after"]:
        changes.append(f"space {TOPIC_SPACE}: main_view changed")
    for change in changes:
        print("DIFF", change)
    if unknown:
        print(
            f"REVIEW space {TOPIC_SPACE}: main_view missing ({', '.join(unknown)}). "
            "Open the five-dimension view and verify its columns and filters."
        )
    if changes:
        return 1
    if unknown:
        return 3
    print("MATCH recorded fields only. Verify the live view and timers before switching.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
