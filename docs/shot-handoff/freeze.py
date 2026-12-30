"""Freeze the two whole-sheet UTF-8 CSV exports without copying review details."""

import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from check import check_bytes

SHOTS = "镜头号|检查结果|主素材|辅素材 1|辅素材 2|占位|观众要判断什么|触发词|开始毫秒|触发毫秒|结束毫秒|原始来源|原文段落|无事实陈述的理由|角色动作|字幕"
ASSETS = "素材号|检查结果|文件名|复用结论|授权凭据号|试读方|试读版号|试读结果|稳定 HTTPS 链接|登记 SHA-256|收方 SHA-256|核对人|核对时间与时区"


def read_sheet(path, header, limit):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        data = [[value.strip() for value in row] for row in csv.reader(stream, strict=True)]
    width = 1 + len(header.split("|"))
    if (len(data) < 8 or data[7][1:width] != header.split("|")
            or len(data[4]) < (11 if header == SHOTS else 5)
            or data[4][1:5:2] != ["期号", "当前版号"]):
        raise ValueError(f"{path.name}: expected the whole tab with headers on row 8")
    rows = []
    for line, row in enumerate(data[8:], 9):
        if not any(row):
            continue
        if any(row[width:]) or row[0] or line > 8 + limit:
            raise ValueError(f"{path.name} row {line}: outside template")
        row += [""] * (width - len(row))
        if not row[1]:
            raise ValueError(f"{path.name} row {line}: missing ID")
        rows.append(row)
    return data[4], rows


def freeze(shots_csv, assets_csv, output):
    top, shots = read_sheet(shots_csv, SHOTS, 40)
    other, assets = read_sheet(assets_csv, ASSETS, 80)
    if top[2:5:2] != other[2:5:2]:
        raise ValueError("tabs belong to different episodes or revisions")
    if top[5:10:2] != ["镜头已齐", "锁音素材号", "锁音 SHA-256"] or top[6] != "是":
        raise ValueError("reconcile the storyboard and confirm the inventory first")
    plan = dict(schema=1, episode=top[2], revision=int(top[4]), inventory_complete=True,
                voice_asset=top[8], voice_sha256=top[10].lower(), shots=[], assets=[])
    for r in shots:
        plan["shots"].append(dict(
            id=r[1], assets=[key for key in r[3:6] if key], placeholder=r[6] != "否",
            decision=r[7], cue=r[8], ms=list(map(int, r[9:12])), source=r[12],
            anchor=r[13], no_claim=r[14], host_action=r[15], subtitle=r[16]))
    for r in assets:
        # A sender can prepare before the first read. Never ignore a reported failure.
        if any(r[6:9] + r[11:14]):
            at = datetime.fromisoformat(r[13]) if r[13] else None
            if not (r[6] and r[7] == top[4] and r[8] == "能打开"
                    and r[11].lower() == r[10].lower() and r[12] and at
                    and at.utcoffset() is not None and at <= datetime.now(timezone.utc)):
                raise ValueError(f"{r[1]}: incomplete, stale or failed access check")
        plan["assets"].append(dict(
            id=r[1], file=r[3], rights={"自有": "own", "获准": "cleared"}.get(r[4]),
            proof_ref=r[5], url=r[9], sha256=r[10].lower()))
    raw = json.dumps(plan, ensure_ascii=False, indent=2).encode("utf-8")
    result = check_bytes(raw, output.parent)
    with output.open("xb") as stream:
        stream.write(raw)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("shots_csv", "assets_csv", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(freeze(**vars(args)), indent=2))
    except (ValueError, OSError, csv.Error) as error:
        sys.exit(f"BLOCKED\n{error}")
