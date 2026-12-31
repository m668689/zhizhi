# Material radar · Monday review

Keep a private export from space 2. Run this before space 3 spends time
scoring candidates. The [K7M4 snapshot](workbench-data.json) lists timers
and gaps but contains **no live radar rows**. This example uses fictional
events and the first scheduled Monday review as a fixed clock.

```sh
python tools/radar_review.py docs/radar.example.csv --as-of 2027-01-04T10:00+08:00
python -m unittest tools.test_radar_review
```

Use Python 3.9+ and UTF-8 CSV with the [example header](radar.example.csv).
Keep the previous rows when appending observations. Overwriting history or
assigning a new ID to a repost defeats the check.

- **event_id** groups one claim and its primary evidence across scans.
  Use a stable ASCII ID, e.g. `ZZ-024`. Use another ID for a materially new
  claim or revision. Reconcile conflicting source links, kinds or paragraph
  anchors for one ID before scoring. Keep a canonical URL free of secrets.
- **kind** sets a trial review interval of 48 hours for `news`, 7 days for
  `release`, 30 days for `evergreen`. Revisit these after four weeks.
- **source_at** is the item's publication time, including the original
  record in the export. Another feed item can carry a later date. The oldest
  date wins until a real verification exists. Never substitute scan time
  for an unknown publication date. Set aside undated items for manual review.
- **primary_url** and **anchor** locate the original HTTPS page and passage.
  **verified_at** stays blank until someone has reopened that passage and
  checked the claim. A repost or a successful link fetch cannot supply this
  time. All timestamps need a UTC offset. Malformed rows or impossible times
  stop the report with a nonzero exit.

## One weekly decision

At 09:00 collect links. At Monday 10:00 clear conflicts, missing sources
and expired evidence before shortlisting. The example returns:

| Output | Action |
| --- | --- |
| RECHECK A | Original verification is exactly 48 hours old. The 09:00 repost cannot extend it. Recheck if still relevant, otherwise archive. |
| MISSING C | Replace the PC path with a primary link and locate the passage. |
| VERIFY D | No check recorded. Confirm the claim before scoring. |
| REVIEW B | Consider for the shortlist. Reopen the page at script lock. |

Only six verified, unexpired events enter REVIEW per report, earliest due
first. DEFER stays outside that shortlist. RECONCILE means conflicting
records. Keep the full private export, move only one primary and one backup
to space 3, and archive repeatedly deferred items at the weekly review.
The tool has no persistent state and does not delete anything.

The report is a sorting aid. A zero exit means the CSV was processed.
It cannot confirm access, changes behind an unchanged URL, rights to
media, or any human decision. Keep the original three approval gates.
