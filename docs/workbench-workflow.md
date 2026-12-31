# Workbench & workflow — help wanted: how to optimize, what loopholes?

Sanitized snapshot, 2026-12-30. No credentials, personal data, private
chats, or third-party media. This is the production system behind
Episode 1 — we are asking: **how would you optimize this, how should
it actually be run week to week, and what loopholes / failure modes
are we missing?**

Machine-readable version: [`workbench-data.json`](workbench-data.json).

## The five-space workbench (K7M4, rebuilt 2026-12-28)

Five linked spaces, one job each. A coding agent writes specs/tools;
Muse builds scenes/character/compositing and relays between spaces;
the owner approves positioning, voice, character, and publish.

| # | Space | Job | Main inputs | Main outputs |
|---|---|---|---|---|
| 1 | Production control | Episode state, stage gates, blockers, publish intercept | Status from spaces 2–5 | Go / no-go per stage |
| 2 | Material radar | Daily scan for fresh AI topics/sources, register candidates | Public web, primary sources | Candidate list with source links |
| 3 | Topic & script | Five-dimension topic scoring, evidence, script, storyboard | Radar candidates | Scored topic, script, shot list |
| 4 | Character styling | Locked host design (V3 short-hair), wardrobe/hairstyle combos, differentials | Library originals only | Approved host stills per shot |
| 5 | Experience & experiments | Per-episode review, rules learned, A/B ideas | Finished episodes, feedback | Updated rules, experiment queue |

Timers: radar daily 09:00; experience review Mondays 10:00
(first run 2027-01-04). Simulated handover (35 steps) and
publish-intercept checks passed at rebuild.

Hard constraints we already know:

- **Spaces cannot read local PC files.** A path-only material
  reference counts as missing; material must be uploaded or linked.
  Cross-space handover is relayed by ID, manually, by Muse.
- **Nothing auto-publishes.** Missing owner confirmation OR missing
  AI-generated-content declaration blocks publishing.
- **Public information is citable.** This is a science-explainer
  series; freshness matters, and publicly available information
  (news, docs, announcements, papers) can be cited and explained.
  Only directly reusing someone else's media files themselves
  (their video/images/voice/model weights) needs a separate check.

## Pipeline

```text
radar candidate
  -> five-dimension topic score
  -> evidence from primary sources
  -> script
  -> storyboard / shot list
  -> high-risk sample shots (host face, stepped diagram, sourced page)
  -> voice lock (final local voice, blind listen test)
  -> synthesis (host differentials, diagrams, subtitles)
  -> full-watch review (fix known defects before shipping)
  -> owner confirmation + AI declaration
  -> publish
  -> per-episode review -> rules back into space 5
```

Human gates: script final, sample shots, pre-publish.
Sample first, then parallelize; quantifiable checks should become
scripts — in practice most checks are still manual (see loopholes).

Current state: Ep1 publish-ready but held (account/platform
decision). REAL-001 stopped at material stage. ZZ-002 diagrams +
voice draft done, character shots 08/10 waiting on generation
quota, material IDs A001–A010 not yet mapped to files, so the
pipeline blocks advancement.

## Shot table — current fields and the gap

Today each space keeps its own records; there is **no single shared
shot table**. Fields we have or know we need (feedback on
[issue #9](https://github.com/wanhenger/suanli-xiaxiang/issues/9)
pushed us to write this down):

| Field | Have it? | Notes |
|---|---|---|
| Shot ID | yes | ZZ-002 A001–A010 exist but are unmapped to files |
| Viewer judgment the shot asks for | no | e.g. "can I cite this?" — not recorded per shot |
| Source link + exact paragraph | partial | Links yes, paragraph-level anchor no |
| Material ID + accessible file | broken | Path-only = missing; mapping incomplete |
| Licence / citation status | partial | Public-info citable; media-file reuse flagged separately |
| Narration start/end | partial | Not tied to animation trigger words |
| Animation trigger word | no | Element should appear on the word that explains it |
| Host action (gaze/gesture/lips) | partial | Lip sync must match final voice, no visible teeth |
| Subtitle text + safe area | partial | Source bar / subtitle collisions found in Ep1 |
| Reviewer + time + verdict | partial | Historical records lack fields; never backfilled |

## Known loopholes (our own list — please attack it)

1. **Manual relay is a single point of failure.** Spaces can't read
   local files, so Muse relays handover by ID (folder + every
   filename/address + a "what I want to say" note). No checksum or
   version manifest; a stale file can silently enter production.
2. **No shared shot table.** Five spaces, five record sets. Duplicate
   IDs, empty links, unmapped material (A001–A010) are caught late,
   by a human, or block the pipeline outright.
3. **Verification deadlock.** Historical records missing new
   verification fields block advancement until a real re-review.
   We refuse to backfill invented reviewer/time/fingerprint — but
   is there a cleaner migration path that keeps the audit honest?
4. **Voice/animation ordering.** Lip sync and gestures were built
   before the final voice was locked, so timing rework is baked in.
   Sample was segment-level with teeth showing.
5. **Quota dependency, no placeholder standard.** Shots 08/10 wait
   on generation quota; there is no grey-box placeholder convention
   for rhythm editing while waiting, and no rule keeping
   placeholders out of the delivery cut.
6. **Character consistency is manual.** Outfit changes ghosted
   (previous outfit showing through). Fix is "library original as
   base, change one layer, overlay-check" — all by eye, no
   automated diff.
7. **Radar produces backlog, not throughput.** Daily scan adds
   candidates faster than scoring/evidence clears them; freshness
   (the point of a science series) decays in the queue.
8. **Five-dimension scoring is unvalidated.** Weights are gut feel;
   no retention data yet to calibrate against. Same for the
   aesthetic library (liked/disliked screenshots + reasons).
9. **Static-frame / collision checks are not automated.** Ep1 had
   ~5s near-static stretches and a misplaced highlight box
   (01:25–01:28) found by outside review, not by our pipeline.
   Subtitle/source-bar collision checks are manual.
10. **Rebuild/rename risk.** An earlier rebuild duplicated spaces
    instead of renaming and dropped the five-dimension main view.
    Feature-parity verification is a manual checklist; space data
    export/backup story is unclear.
    [Compare snapshots before switching over](#check-a-rebuild).
11. **Publish gate is human-only.** Owner confirmation + AI
    declaration intercept works, but nothing verifies the
    declaration was actually ticked on the platform afterwards.
12. **No analytics feedback loop.** No A/B opening test, no
    retention/completion data feeding topic scoring or pacing
    rules. "Good" is currently reviewer opinion.

## Check a rebuild

Keep a known-good export before renaming or rebuilding. Restore into a
copy with timers paused, then export the copy independently. Keep both
files local. From the repository root, run the [read-only checker](workbench-check/check_rebuild.py)
with Python 3.9+ (standard library only).

```sh
python -B docs/workbench-check/check_rebuild.py before.json after.json
```

Use the [snapshot format](workbench-data.json). Keep the same logical
space IDs 1–5 in both exports, even when the display order changes.
Preserve every row, including duplicates. Each row needs `id`, `name`
and `job`. Include `timer` only for scheduled spaces. The checker compares
job and timer text by ID, checks the order of `human_gates` and looks for
one `owner confirmation + AI declaration` stage before `publish` in each
`pipeline`. A new name on the same ID is reported as `RENAME`.

The public snapshot does not record the five-dimension main view.
If available, add a `main_view` string to space 3 in each local export.
Derive it from the actual default view, ordered columns and filters,
for example `"main_view": "scores|D1,D2,D3,D4,D5|active"`. If unknown,
leave it out. Never copy the old value into the new export to pass a check.

| Exit | Meaning | Next step |
|---|---|---|
| 0 | `MATCH` for recorded fields | Open the live view, check permissions and verify timer ownership. |
| 1 | `DIFF` including missing or duplicate spaces | Resolve the differences first. Also follow any `REVIEW` message. |
| 2 | Invalid input or incomplete baseline | Fix the export and rerun. |
| 3 | `REVIEW` with no other differences | Check the main view manually. Comparing the public file to itself gives this result. |

The tool cannot see platform IDs, actual approvals or running jobs.
Stop the old timers before starting their replacements. Run the offline
tests with `python -B -m unittest discover -s docs/workbench-check -v`.

## Questions for helpers

1. What is the **minimum viable shared shot-table schema** for a
   one-person + AI weekly explainer, and where should it live so
   five spaces (and a local PC) all read the same truth?
2. Which of the 12 loopholes above would you fix **first**, and
   what is the cheapest fix that actually holds?
3. What loopholes did we **miss** — data loss, version drift,
   silent stale assets, quota/cost blowups, platform compliance?
4. How would you run this **week to week**: cadence, batching,
   what to automate, what to cut entirely?
5. How do we keep **freshness** (daily radar) without the queue
   rotting, and validate topic scoring before we have analytics?
6. Any proven pattern for **handover between AI spaces/agents**
   with checksums/manifests instead of manual relay?

Concrete schemas, checklists, and "delete this step" answers are
especially welcome. Please reply on the linked help issue or open
an issue here.
