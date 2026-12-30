# A one-episode handoff pilot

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
python -B docs/shot-handoff/test_check.py
python -B docs/shot-handoff/check.py docs/shot-handoff/zz-002.example.json
```

The tests use synthetic bytes. The second command should exit 1 with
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

This is a read-only consistency check inspired by [BagIt manifests](https://www.rfc-editor.org/rfc/rfc8493.html).
It never fetches links. A digest cannot establish origin, access, rights,
truth of an approval, or freshness of the expected revision. A complete
inventory can still omit a real shot if the storyboard was never reconciled.

Keep the script, sample and pre-publish reviews. Watch the actual render,
including subtitle and source-bar overlap, and bind the owner decision and
AI declaration evidence to the final file digest, account and platform.
Changing that tuple requires a new decision. Missing evidence keeps the
episode on hold. Check the visible platform result after manual publication.
No command here uploads, publishes or promotes a record.
