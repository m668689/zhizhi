# 🙏 Help Wanted — Zhizhi (知知) AI Explainer Video Project

## Request for teardown help

**We are asking for help.** Please tear down our finished Episode 1
([`media/ep1-why-ai-makes-things-up-180s.mp4`](media/ep1-why-ai-makes-things-up-180s.mp4),
180.125s) and tell us how to make Episode 2 better. Our format reference is
Douyin AI-explainer creator **咔哒阿柠 (Kada Aning)** — structure only; her
videos/copy/images/voice are **not** included here, please watch her
originals on Douyin to compare.

Please focus on three priorities, in order:

1. **Logic structure** — Does the argument chain hold? Chapter order,
   core-payoff placement, information density, where would you swipe away?
2. **Animation effects** — Differential stills, pop-in timing, host/diagram
   motion vs. slideshow feel, lip sync and host performance. What low-cost
   animation upgrades would help most?
3. **Production workflow** — Our topic → evidence → script → storyboard →
   sample → voice → synthesis → review pipeline and five-space workbench.
   Where is the bottleneck, what should we automate or cut?

Concrete optimization suggestions with timestamps are especially welcome —
please open an Issue. Full brief: [Teardown request](docs/teardown-request.md).

---

Zhizhi is a virtual-host AI explainer series in development. One fixed animated host explains AI topics in short landscape videos: a pain-point opening, diagram-led chapters, differential stills of the host, and plain-language verification steps viewers can repeat.

This repository is the public handover: what we are building, what stage we are at, what broke, and where we are stuck. It contains no credentials, no personal data, and no unlicensed source material.

## Current stage (2026-12-30)

- **Episode 1, "Why does AI confidently make things up?"** — 180.125s, 26 shots. Visual review and a human listen-through passed. Covers, candidate avatars, and publish copy are prepared. **Not uploaded or published**: held pending final account name, avatar, platform choice, and the AI-generated-content declaration.
- **Character** — V3 short-hair is the single locked host design. A character library holds 4 formal designs plus wardrobe / hairstyle / hairpin / glasses combinations. A separate layered dynamic dress-up trial exists; verdict pending.
- **Production workbench (K7M4)** — five linked spaces rebuilt 2026-12-28: production control, material radar, topic & script, character styling, experience & experiments. Simulated handover (35 steps) and publish-intercept checks passed. Radar runs daily 09:00; experience review runs Mondays 10:00 (first run 2027-01-04).
- **REAL-001 drill** — "AI remembered what you said — does that mean it remembers everything?" Five-dimension score 4.55, script v3 (912 chars, 18 shots). **Stopped at the material stage**: no video, voice, or publish yet.
- **ZZ-002** — diagram shots and voice draft done; character shots 08/10 waiting on generation quota; material IDs A001–A010 are not yet mapped to files, so the pipeline correctly blocks advancement.

## What we are doing

Muse builds; the owner approves. Structure is learned from reference creators (structure only — never their copy, images, or voice). Workflow: topic scoring (five dimensions) → evidence from primary sources → script → storyboard → sample shots → voice lock → synthesis → full-watch review → publish only with owner confirmation + AI declaration.

## Problems encountered

- **Voice quality** — interim cloned voice is below expectation (pauses, machine feel, weak emotion). Final voice must run locally and pass a blind listen test. Data purity gate: verify source episodes, segment count, and pitch before any training run; a polluted dataset once produced an unusable model.
- **Host performance** — lip sync must match the final voice with no visible teeth; expression, gaze, and gestures must follow content. A 12.38s test was segment-level only, with teeth showing; fixing it needs audio-driven regeneration or side-profile narration.
- **Workbench chaos** — an earlier rebuild dropped the five-dimension main view and duplicated spaces instead of renaming. Lesson: cumulative version checklist, rename means rename, verify feature parity in the actual main view before reporting done.
- **Character consistency** — outfit trials showed ghosting (previous outfits showing through). Fix: original library image as base, change one item at a time, lock face/hairstyle/hairpin/eye colour/style.
- **Spaces cannot read local PC files** — path-only material references count as missing; material must be uploaded or linked, and cross-space handover is relayed by ID.
- **Verification discipline** — submitted ≠ delivered; status claims need page/output/log evidence. History records are never backfilled with invented reviewer names, times, or fingerprints.

## Where we are stuck

1. Episode 1 publish decision: account name, avatar, platform, AI declaration.
2. REAL-001: historical records lack new verification fields; advancing blocks until a real re-review fills them.
3. ZZ-002: material registration (A001–A010 mapping) incomplete; character shots wait on quota.
4. Voice: final local voice not yet approved; host lip-sync sample not to standard.
5. Local-PC project handover to the cloud coding agent is deferred until the local PC is online.

## Watch Episode 1 — teardown requested

Our finished Episode 1 is included for community teardown:
[`media/ep1-why-ai-makes-things-up-180s.mp4`](media/ep1-why-ai-makes-things-up-180s.mp4)
(180.125s, ~23.4 MiB). Our format reference is Douyin AI-explainer creator
**咔哒阿柠 (Kada Aning)** — structure only; her videos/copy/images/voice are
**not** included here, please watch her originals on Douyin to compare.
We ask for a teardown focused on three priorities, in order:
**(1) logic structure** — does the argument chain hold, chapter order,
core-payoff placement; **(2) animation effects** — differential stills,
pop-in timing, host/diagram motion vs. slideshow feel;
**(3) production workflow** — our topic→evidence→script→storyboard→
sample→voice→synthesis→review pipeline and five-space workbench.
Plus concrete optimizations for Episode 2:
see [Teardown request](docs/teardown-request.md).

## Docs

- [Teardown request](docs/teardown-request.md)
- [Status and blockers](docs/status.md)
- [Handover notes](docs/handover.md)
- [Production workflow](docs/workflow.md)
- [Workbench & workflow help request](docs/workbench-workflow.md) — five spaces, shot-table fields, gates, timers, 12 known loopholes; how to optimize, how to run it, what did we miss? ([data JSON](docs/workbench-data.json))
- [Shot handoff pilot](docs/shot-handoff/README.md) — a partial ZZ-002 template and an offline check for shared shot and asset IDs, file changes and narration timing.

## License / notes

Project documentation plus our own Episode 1 video (for teardown feedback).
No third-party source media, copy, images, or voices are included; the
reference creator's material stays on her own channel. AI-generated content
will be declared as such on publish.
