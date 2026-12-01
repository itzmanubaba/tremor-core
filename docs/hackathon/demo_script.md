# Demo video script: Skeleton Crew — target 2:45, strictly under 3:00

For the Kiroween 2026 YouTube upload (must be public and under 3 minutes). Every number on screen comes from the file named in its row. Say the numbers exactly as written, and spell them as words in the narration.

## Before you record

1. `make web`, then open `http://127.0.0.1:8765` in Chrome at 1280x720. The Skeleton Crew hero is the first view (`site/docs/skeleton_hero.md`).
2. Seed the Capital-of-France cache once before recording, so shot 1 shows the MISS then the HIT (the hero animates both from `site/demo.json`).
3. A scratch classroom for the coder: the demo set in `skeleton/apps/coder/classroom.py` (5 students, one assignment).
4. The help desk running on `127.0.0.1:8766` (`.venv/bin/python -m skeleton.apps.helpdesk`).
5. Open these files in tabs, zoomed so one table fills the screen: `skeleton/RESULTS.md`, `docs/research/swarm_vs_pybot.md`, `bench/results_spec_modal.md`, and the `.kiro/` tree.
6. Hide `.env`, the shell history and any window showing a host, an IP, a port or a key path.

## Shot list and timing

| # | Time | Screen | Do | Number on screen | Source |
|---|---|---|---|---|---|
| 1 | 0:00-0:35 | Front-page hero (Capital of France) | let it animate: MISS -> teacher fills cache -> HIT | hit rate 0% -> 50%, 0 tokens on the hit, dollars saved | `site/docs/skeleton_hero.md`, `site/demo.json` |
| 2 | 0:35-1:25 | Terminal: coder classroom | run the 5-student class | student 1 pays one model call, tests pass; students 2-5 served from the cache, 0 tokens; a modified file misses | `skeleton/RESULTS.md` (92.7% of 150, 0 wrong) |
| 3 | 1:25-2:00 | Help desk web UI (8766) | ask a KB question, then a reworded one, then a trivia question it refuses | 56 of 60 right, 0 wrong; 763B calls 5 vs 39; $0.070 vs $0.148 | `docs/research/swarm_vs_pybot.md` |
| 4 | 2:00-2:35 | `bench/results_spec_modal.md`, Phase A table | point at the same-box EAGLE-3 row, then the cross-box rows | same box EAGLE-3 162.2 tok/s = 1.80x; cross-box 0.09x to 0.27x | `bench/results_spec_modal.md` |
| 5 | 2:35-2:45 | `.kiro/` tree + `docs/handoff/property-tests.md` | scroll specs, hooks, the 4 PBT bug rows | 7 specs, hooks, property tests found 4 bugs, all fixed | `docs/handoff/property-tests.md` |

## Narration (spell numbers as words; read at a calm pace)

**Shot 1 — front page (0:00).** "This is Skeleton Crew. One small skeleton answers every question at the cheapest place that gets it right. Watch. I ask for the capital of France. Nobody has asked yet, so it is a miss: the big teacher model answers and fills a shared cache. I ask again, worded differently. Now it is a cache hit, in about a tenth of a second, for zero tokens and zero dollars. The first asker pays once; everyone after is free."

**Shot 2 — App one, School Assignments (0:35).** "App one is a classroom coding helper. A whole class gets the same assignment. The first student's code is written by a model and checked by running the tests. Once the tests pass, the answer is cached. Students two through five ask the same thing and get the checked answer for zero tokens. Live, a class of one hundred fifty student questions took only fourteen model calls: ninety-two point seven percent came from the cache, with zero wrong answers. And a student who changes the file gets a fresh model call, because the tests are re-run every time before a cached patch is served."

**Shot 3 — App two, Help Desk (1:25).** "App two is a help-desk assistant on the web. It answers only from the company knowledge base. A direct question is answered for free by the rules-and-lookup layer. A reworded question still finds the answer. A trivia question it does not know, it refuses, rather than make something up. On sixty help-desk questions it got fifty-six right with zero wrong — the four it misses are general trivia a help desk should refuse. Against the old cloud ladder it cut calls to the big model from thirty-nine down to five across one hundred eighty questions, and the cost from fourteen point eight cents down to seven cents per thousand."

**Shot 4 — Modal speculative decoding (2:00).** "We also tested multi-stage speculative decoding on Modal GPUs, as a proof. A small model drafts tokens and a big model checks them. Inside the big model's own box, the EAGLE-3 method ran the two-hundred-thirty-five-billion model at one hundred sixty-two tokens a second, one point eight times faster than the big model alone. But drafting from a separate box lost badly: between about nine and twenty-seven percent of the big model's own speed, because every round pays a network trip. So speculative decoding only helps when the drafter lives inside the big box."

**Shot 5 — Kiro (2:35).** "We built this with Kiro: steering, seven specs, save hooks, custom agents, an MCP server and property tests. Those property tests, written from the specs, found four real bugs in the cache and the safety scrub. All four are fixed. Skeleton Crew: one skeleton, two apps, zero wrong answers. For Kiroween twenty twenty-six."

## Numbers to check before upload

| Said on screen | File | Line to look for |
|---|---|---|
| 0 tokens on the France cache hit | `site/demo.json` | `chat.examples[0]`, dollars_saved 1.043e-5, 14 tokens kept off |
| 92.7% of 150, 0 wrong | `skeleton/RESULTS.md` | Coder class row: 139 of 150, 14 model calls |
| 56 of 60 right, 0 wrong | `docs/research/swarm_vs_pybot.md` | "Help desk right >= 56/60: PASS" |
| 763B calls 5 vs 39; $0.070 vs $0.148 | `docs/research/swarm_vs_pybot.md` | "All four sets together (180 asks)" |
| EAGLE-3 162.2 tok/s, 1.80x | `bench/results_spec_modal.md` | Phase A: "Same box: EAGLE-3 head" |
| cross-box 0.09x to 0.27x | `bench/results_spec_modal.md` | Phase A cross-box rows |
| 4 bugs found, all fixed | `docs/handoff/property-tests.md` | "Failures found (4) ... now all fixed" |

If the live trace shows a different number, say the number on screen. Do not read the script number over it.

## Note on an older recorded cut

An earlier recorded cut (`site/docs/demo_cut.mp4`, narration in `site/docs/demo_video.md`) follows the older CHIMERA shot list (castle walk, FizzBuzz cache hit). This script is the current Skeleton Crew cut; record to this one.
