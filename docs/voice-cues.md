# Check one on-camera sample before batch animation

Start with one short shot that has a gesture and a diagram reveal. Use a
local, uncompressed PCM WAV for **that shot** (Python 3.9+, standard library).
Keep the voice, marks and records private. The [fictional sheet](voice-cues.example.json)
intentionally has no approval or input hashes and should trigger review.

## Rehearse first

1. Before voice lock, try the framing, gaze, outfit and diagram layers on a
   rough cut. Write the viewer decision. Choose the word and which occurrence
   should carry the reveal. Leave final lip generation and exact timing open.
2. Finish the blind listen, pauses, trim and speed edits. After actual owner
   approval, run `python tools/voice_cues.py final.wav` and record the first
   value (SHA-256 of the entire file) as `voice_inputs.approved`. Keep the
   original approval separately in production control.
3. At word alignment, lip generation and animation timing, run the same
   command on **each step's actual input WAV at the time of use**. Record
   those values under `word_marks`, `lip_sync` and `actions` respectively.
   Do not copy the approved value into missing fields later. If a step used
   an old input, repeat the affected work. A WAV header change also triggers
   review. A renamed but byte-identical file is fine.
4. Use integer milliseconds from the start of this WAV, including silence.
   Keep narration start inclusive and end exclusive. Enter every occurrence
   of the trigger words in `marks` in time order after listening. Enter
   actual gesture peaks and diagram reveals from the edit. For example,
   “自信” at 300 and 1450 ms with occurrence 2 targets 1450. A peak at 300
   should be reported as 1150 ms early. The arm can start moving earlier.
5. Run `python tools/voice_cues.py final.wav shot.json`. Exit 2 means invalid
   input. Exit 1 means check voice provenance or timing. The trial tolerance
   is ±100 ms for the peak and reveal. Exit 0 means the supplied records
   agree. No words, approvals or rendered actions are inferred from audio.

## Hand review

- Normal speed: ask what the host is pointing at. Watch once muted and check
  that the gaze and fingertip lead to the same evidence.
- Half speed: check lip closure on pauses, teeth and the frame of the reveal.
  If the face fails, try a diagram with narration before regenerating a batch.
- Inspect the last frame before and first frames after an outfit change.
  Hide the new outfit layer to distinguish a contaminated base from a
  transition overlap. Recheck hair and cuffs against the clean V3 base.
- Recheck downstream episode time offsets if this shot changes length.
  Keep sample sign-off, script approval and pre-publish review separate.

Run `python -m unittest tools.test_voice_cues` for synthetic checks with a
temporary silent WAV. No recording, speech model or hosted service is used.
