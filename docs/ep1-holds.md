# Episode 1 · review holds before adding animation

Run this on a **local render** before the full watch. Python 3.9+ and FFmpeg
on PATH are sufficient. No audio analysis, model, network service or new
media export is needed.

```sh
python tools/review_holds.py media/ep1-why-ai-makes-things-up-180s.mp4
python -m unittest tools.test_review_holds
```

The script lists holds of at least three seconds. Start with these three
editing decisions from the public cut (media at `12e70ea`). Times are
approximate. The suggestions use the [earlier editorial review](https://github.com/wanhenger/suanli-xiaxiang/issues/9)
alongside the measurements.

| Candidate | Viewer task | One edit to try |
| --- | --- | --- |
| 00:22.67–00:28.17 | Predict the next word | Leave the question open until the narration introduces probability. Reveal the bars then, and carry the selected token to the next shot. |
| 01:09.67–01:15.17 | Decide whether to guess | Show the choices before their scores. Give the viewer a beat, then expose each payoff on its spoken cue. |
| 02:37.33–02:44.50 | Count independent sources | Ask for the count before the two lines converge. Review the end of the reveal around 02:39 separately. Thin lines can move inside a flagged span. |

For a first recut, move the side-by-side citation check at 01:53 to the
opening. Hide the verdict until both cards appear. At the end ask the viewer
to check a fresh example. Measure whether they compare author and year
without a hint. A lower hold count alone says nothing about comprehension.

## Reading the report

- The public cut produced ten candidates with FFmpeg 9.0. Times are relative
  to the first video frame. The end is exclusive. Sampling at 6 Hz puts the
  boundaries within roughly a sample of the observed change.
- FFmpeg scales to 160×90 and removes the bottom 20% for this subtitle layout.
  The mean absolute luma difference must stay at or below 0.6 on a 0–255
  scale against **both** the preceding sample and the start of the hold.
  This tolerates some encoding noise while limiting gradual drift.
- Recheck the crop on other layouts. Mouths, cursor movements, short flashes,
  colour-only changes and fine lines can be missed. Background motion can
  hide a static diagram. Keep intentional reading pauses.
- On the shot sheet record the viewer decision and the narration cue, then
  choose **keep / retime / cut**. Inspect text geometry separately, especially
  the highlight at 01:25.6–01:27.9 and the source strip at 02:02–02:07.
  A clean report does not clear alignment, timing, or publication checks.
