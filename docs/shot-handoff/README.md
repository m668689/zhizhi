# A one-episode handoff pilot

**先试一镜一图**，下载[中文工作簿](zhizhi.xlsx)，按[四个试验和 12 项验收单](runbook.zh-CN.md)操作。
黄色格可填，C 列提示缺项。不要把填过的私有表格传回本仓库。

Fix the shared mapping first. A single owner can start with the [two-tab workbook](zhizhi.xlsx)
alone, one shot and one image. [The field test](runbook.zh-CN.md) includes a weekly
schedule and Episode 1 regression points. All scripts are optional.

Start with [ZZ-002](../status.md). Its public snapshot mentions material IDs
A001–A010 and two character shots waiting on quota. The [starter plan](zz-002.example.json)
uses **S008** and **S010** for those shot slots and keeps **A001–A010** in a
separate inventory. These are proposed labels. No association, file, clearance,
approval or historical review has been inferred. The example is deliberately
incomplete. It should fail the final-input check.

## One editable table

Keep one private workbook in a location the owner and Muse can actually open.
Give production control (space 1) responsibility for accepting changes. Use the
following two tabs. Filter the same data for each space. If a space cannot read
the workbook, send the frozen export and approved files through a supported
upload or link. Ask that space to return its revision and proposed changes.

| Tab | Fields | Rule |
| --- | --- | --- |
| Shots | `id`, `decision`, `source`, `anchor`, `assets`, `ms`, `cue`, `placeholder` | One viewer decision per shot. Use `S001` etc. Link one or more asset IDs. An asset may serve several shots. |
| Assets | `id`, `file`, `url`, `rights`, optional `proof_ref` | One row per material, including the final narration. Use `A001` etc. Record the stable HTTPS link and name the downloaded copy `A001.png`, for example. |

- A source identifies a claim. Give a paragraph or section and enough context
  to find it again. For a transition with no factual claim, supply a non-empty
  `no_claim` reason instead of a source and anchor.
- `ms` is `[start, trigger, end]` on the final narration timeline.
  The trigger must fall inside the shot, including the start and excluding the end.
  Keep the trigger word in `cue`. Add `host_action` and `subtitle` for the editor.
- Only mark a material `own` or `cleared` after checking it. For `cleared`,
  give a private permission record ID in `proof_ref`. Citing a source and
  reusing its media are separate decisions.
- At the top level set `schema` to 1 and keep the episode ID and a positive
  integer revision. Set `inventory_complete` only after reconciling the full
  shot list with the storyboard. Put the final narration's ID in `voice_asset`
  and its approved SHA-256 in `voice_sha256`. For example, after approval run
  `(Get-FileHash -Algorithm SHA256 ./payload/A011.wav).Hash` in PowerShell
  if the track is A011. Keep the approval record separately.

## Try the check

Python 3.10 or newer, standard library only. From the repository root run

```sh
python -B -m unittest discover -s docs/shot-handoff -v
python -B docs/shot-handoff/check.py docs/shot-handoff/zz-002.example.json
```

The tests use synthetic bytes and temporary directories. The second command should exit 1 with
`BLOCKED`, including ten incomplete mappings. You can still cut timing with
labelled grey frames. Keep them out of the final input folder.

For a real handoff, keep a **private copy outside this repository**.
Save the export as `plan.json` and put exactly the listed files in a sibling
`payload/` folder. Keep raw voice training data, credentials, signed links
and review evidence out of the export. Share only with authorized recipients.
The test fixture shows the shape of a complete plan.

```text
private-revision/
  plan.json
  payload/
    A001.png
    A011.wav
```

1. Freeze the folder. Run `python -B docs/shot-handoff/check.py PATH/plan.json`.
   On `PREPARED`, record `episode`, `revision`, `bundle_sha256` and the manifest
   in space 1. The manifest includes the exact plan bytes' digest and one
   digest per file. Reformatting the plan changes the bundle.
2. Have the recipient open the actual links with their own permissions.
   Download to a **fresh** folder. On a PC with Python, run
   `python -B docs/shot-handoff/check.py PATH/plan.json --expect DIGEST`
   using the value obtained independently from space 1.
3. On `MATCHED`, record the real receiver, time and result against that
   revision. If a space cannot execute the tool, Muse can check a downloaded
   copy on its behalf. Record who actually checked it and separately confirm
   that the destination space can open its inputs.
4. Treat retries with the same episode, revision and digest as one delivery.
   Stop on a different digest at the same revision or an older revision.
   Recover the frozen copy or issue a new revision. Recheck dependent shots
   after any edit. A new voice invalidates cue timing, subtitles and lip sync.

## Keep the release decision separate

`check.py` is a read-only consistency check inspired by [BagIt manifests](https://www.rfc-editor.org/rfc/rfc8493.html).
It never fetches links. A digest cannot establish origin, access, rights,
truth of an approval, or freshness of the expected revision. A complete
inventory can still omit a real shot if the storyboard was never reconciled.

Keep the script, sample and pre-publish reviews. Watch the actual render,
including subtitle and source-bar overlap, and bind the owner decision and
AI declaration evidence to the final file digest, account and platform.
Changing that tuple requires a new decision. Missing evidence keeps the
episode on hold. Check the visible platform result after manual publication.
No command here uploads or publishes anything.

## Optional commands

Use one **private** parent directory `P` outside the checkout. In the examples
below replace `P`, `ID`, `REF` and the destination and platform names with real
values. Run from the repository root. There is no server or package install.

### Freeze from the workbook

Use the first tab for the episode (C5), revision (E5), complete storyboard
flag (G5), voice ID (I5), approved digest (K5) and shots. The second tab holds
assets. Enter one A ID per slot in D–F on the first tab. Each asset needs a
registered SHA-256 in K on the second tab. For a fresh handoff leave the
recipient fields G–I and L–N blank until an actual read. If filled, use a
time with an offset such as `2026-12-30T19:15:00+08:00`. Archive each receipt
privately before a new read. Use JSON directly if you exceed 40 shots,
80 assets or three assets per shot.

Export both **entire** tabs as comma-delimited UTF-8 CSV with the headers
on row 8. Put the exact inputs in `P/send/payload`. Only send the frozen
plan and payload to authorized recipients. The two CSVs stay private.

```sh
python -B docs/shot-handoff/freeze.py P/shots.csv P/assets.csv P/send/plan.json
```

The command checks both tabs and downloaded bytes before creating a new
file. Existing plans are never overwritten. It excludes checker identities
and read times from the plan. An empty read record can produce `PREPARED`
but cannot supply a receipt. A filled failed read blocks the export.

### Keep an independent record in space 1

One trusted operator, one local append-only log per episode. Do not run
concurrent writers or accept a log from a received package. Keep a second,
versioned copy. Check its latest revision against space 1 after restoring.
Use `start` **once**. On subsequent versions use `advance` with the new
sender plan. Each new revision needs a new receipt and new release review.

```sh
python -B docs/shot-handoff/control.py P/control.jsonl start P/send/plan.json
python -B docs/shot-handoff/control.py P/control.jsonl opened P/receive/plan.json --receiver edit --by ID --proof REF
```

Run `opened` only after an actual successful read into the fresh receive
directory. `--proof` points to a private record of that attempt. Record
each destination separately. A repeated success is a no-op. On revocation,
even with no download, record the failure immediately with
`python -B docs/shot-handoff/control.py P/control.jsonl denied --receiver edit --by ID --proof REF`.
Expect `ON_HOLD` and exit 1. Recovery requires fresh evidence.

### Check the manual review record

```sh
python -B docs/shot-handoff/control.py P/control.jsonl form P/send/plan.json --receiver edit --render P/cut.mp4 --copy P/post.txt --platform PLATFORM --account ACCOUNT --form P/review.json
```

The new private form starts with six unapproved gates. Keep `target` intact.
Only after each real check, fill in `by`, `at` (ISO with offset), `proof`
(private record ID) and `approved`. Use a new form for each new target.
Repeat the same command replacing the subcommand `form` with `preflight`.
`RECORDS_PRESENT` means the supplied evidence fields and target match.
It cannot authenticate a reviewer, detect a rewritten log, verify a platform
checkbox or inspect access remotely. Check the page again after manual posting.

### Optional picture warnings

```sh
python -B docs/shot-handoff/visual.py --video media/ep1-why-ai-makes-things-up-180s.mp4
python -B docs/shot-handoff/visual.py --layout P/layout.json
python -B docs/shot-handoff/visual.py --stills P/base.png P/outfit.png P/mask.png
```

Only video and still decoding require an existing FFmpeg (`--ffmpeg PATH`).
For a 16:9 cut the video scan compares 24 grayscale samples/s at 160×90,
excluding the bottom 10 rows. Mean absolute luma change ≤0.08 on a 0–255
scale for at least 3 seconds flags a review candidate. A slow drift can also
trigger it. It cannot tell whether viewers need extra reading time.

The layout file is an export from the compositor or a hand measurement.
Use one row per fixed interval with role, start and exclusive end in ms,
then left, top, right and bottom in final output pixels. Split moving boxes
at each change. This example approximates one Episode 1 frame. Rows 1 and 2
overlap. Moving the focus to y=230–286 clears it.

```json
[
  ["source", 122000, 125000, 560, 18, 1256, 61],
  ["focus", 123833, 123875, 110, 12, 1170, 68],
  ["subtitle", 122000, 125000, 0, 654, 1280, 720]
]
```

For a single wardrobe change use registered lossless images of equal size.
An opaque binary mask allows changes on white and protects black. Inspect
any changed protected pixels and check the editable area by eye for ghosting.
These commands report warnings. Exit 0 indicates the scan ran successfully.
