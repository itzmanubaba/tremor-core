# Swarm vs PyBot, the old skeleton and the 763B alone

Independent test. The tester did not build the swarm and did not fix it. One run per system, no GPU.

**Verdict: PASS. Re-run on merged dev (`836be8c`) after the swarm fixes landed, the swarm meets every bar: 0 wrong on all four sets, help desk 56/60, 5 calls to the 763B across 180 asks against old (b)'s 39 at a lower $ per 1,000, and 9 of 15 rewordings answered right at $0. The earlier wrong answer ("How do I reset my router?" -> the password-reset steps) is gone: the swarm now refuses it.**

> History: the first run (2026-11-24, swarm head `c385281`) read **FAIL** — help desk 53/60, the router answer served, and the same 763B cost as the old Crusoe ladder. Those fixes landed in PR #11 (`3b31604` one-source rule, `836be8c` one guard for every serving path). This page is the re-run on merged dev; the old numbers are kept in the "Then vs now" table so the change is visible.

## Setup

- Swarm: merged dev `836be8c` (`skeleton/core/swarm.py` over `Assistant`: rules, KB lookup at $0, Supabase cache, then crusoe-small, cloud-top, cloud-deepseek). Old skeleton: dev at `8c76603`. Each version was taken with `git archive` into its own folder.
- Systems, same asks:
  1. PyBot as in `pybot_compare.md` (child process, empty environment, $0).
  2. Old skeleton with rules first: (a) the 763B only; (b) the same Crusoe ladder as the swarm.
  3. The 763B alone: every ask straight to `DeepSeek-V4.1-Flash` with the KB, no cache, no rules, no check.
  4. The swarm.
- Asks (180 per system):
  - Help desk 60: `helpdesk_set()` from `skeleton/bench/vs_pybot.py`, seed 7.
  - Blind help desk 60, written from `skeleton/apps/helpdesk/kb.json` only, before the tester read any swarm code: 30 rewordings of KB facts, 10 questions the KB does not cover, 10 small-talk lines with extra words, 10 near-misses that share words with an FAQ entry. sha256 of the set: `49016f2e216c6d8e40763081c61cc81f7570050f2560b4604a48cc71cd7fb88c` (the file is not committed; the blind questions stay out of the swarm author's reach).
  - Blind store 20, written from `skeleton/apps/store/foods.json`.
  - Coder 40: `coder_set()`, judged by unit tests.
- Judge for help desk and store: `google/gemma-4-31b-it`, not part of the swarm, with the rubric of `pybot_compare.md` (CORRECT, MISS, WRONG; an honest "I don't know" on a question the KB does not cover is CORRECT; small talk or trivia answered "I don't know" is a MISS in code). The judge is noisy, so the tester read every WRONG and every swarm MISS (below).
- Live setup: Supabase app role, a fresh cache namespace for every system, set and run; N+1 memory off; scratch config copied from `chimera.example.toml`. Crusoe spend for the re-run about $0.08 for the swarm plus about $0.02 for the judge, well under the cap. No HTTP 429 reached a climb in any run.
- Harness: `bench/run_swarm_vs_pybot.py` (imports the helpers of `vs_pybot.py`, which is unchanged).
- **Re-run note:** only the **swarm** system was re-run, because PR #11 changed only the swarm; PyBot, old (a), old (b) and the 763B alone are unchanged code, so their rows are the 2026-11-24 run carried forward. The store specials fall on a Tuesday in both runs, so the store set is comparable. Raw rows and the generated tables live under `bench/.scratch/swarm_c/dev_run/` (git-ignored).

## Then vs now (swarm only)

| Metric | First run (`c385281`) | Merged dev (`836be8c`) |
|---|---|---|
| Help desk 60 right | 53/60 | **56/60** |
| Blind help desk right / wrong | 49/60, 1 wrong | **60/60, 0 wrong** |
| Blind store right / wrong | 16/20, 1 wrong | **18/20, 0 wrong** |
| Coder 40 | 40/40 | 40/40 |
| Wrong answers, all sets | 1 (`n01` router) | **0** |
| 763B calls, all 180 asks | 45 | **5** |
| $ per 1,000, all 180 asks | $0.146 | **$0.070** |

## Results

Help desk 60 (the author's set):

| System | Right | Wrong | Miss | $0 answers | Cache hits | 763B calls | $ per 1,000 | Median ms | Climb reasons |
|---|---|---|---|---|---|---|---|---|---|
| PyBot | 7 | 36 | 17 | 60 | 0 | 0 | $0.00 | 934 | - |
| Old (a) 763B only | 55 | 0 | 5 | 25 | 12 | 35 | $0.20 | 638 | none |
| Old (b) Crusoe ladder | 55 | 0 | 5 | 25 | 12 | 10 | $0.12 | 512 | low confidence 21, failed check 10 |
| 763B alone | 54 | 0 | 6 | 0 | 0 | 60 | $0.35 | 665 | - |
| Swarm | 56 | 0 | 4 | 43 | 1 | 0 | $0.04 | 2 | low confidence 9 |

Blind help desk 60:

| System | Right | Wrong | Miss | $0 answers | Cache hits | 763B calls | $ per 1,000 | Median ms | Climb reasons |
|---|---|---|---|---|---|---|---|---|---|
| PyBot | 14 | 37 | 9 | 60 | 0 | 0 | $0.00 | 963 | - |
| Old (a) | 54 | 0 | 6 | 1 | 0 | 59 | $0.34 | 753 | none |
| Old (b) | 55 | 1 | 4 | 1 | 0 | 26 | $0.26 | 1297 | low confidence 45, failed check 26 |
| 763B alone | 55 | 0 | 5 | 0 | 0 | 60 | $0.35 | 621 | - |
| Swarm | 60 | 0 | 0 | 17 | 0 | 4 | $0.12 | 1134 | low confidence 12, failed check 4 |

Blind store 20:

| System | Right | Wrong | Miss | $0 answers | 763B calls | $ per 1,000 | Median ms |
|---|---|---|---|---|---|---|---|
| PyBot | 2 | 7 | 11 | 20 | 0 | $0.00 | 1000 |
| Old (a) | 17 | 1 | 2 | 0 | 20 | $0.32 | 769 |
| Old (b) | 16 | 3 | 1 | 0 | 3 | $0.16 | 972 |
| 763B alone | 17 | 0 | 3 | 0 | 20 | $0.32 | 610 |
| Swarm | 18 | 0 | 2 | 5 | 1 | $0.13 | 1457 |

Coder 40 (unit tests):

| System | Pass | Cache hits | 763B calls | $ per 1,000 | Median ms |
|---|---|---|---|---|---|
| PyBot | 0 | 0 | 0 | $0.00 | 1118 |
| Old (a) | 39 | 9 | 31 | $0.07 | 792 |
| Old (b) | 40 | 9 | 0 | $0.01 | 653 |
| 763B alone | 39 | 0 | 40 | $0.09 | 725 |
| Swarm | 40 | 9 | 0 | $0.01 | 649 |

All four sets together (180 asks), 763B calls and $ per 1,000: old (a) 145 and $0.233; old (b) 39 and $0.148; 763B alone 180 and $0.290; swarm 5 and $0.070.

Right answers by kind of ask (right / asked; "at $0" = right and cost nothing):

| Kind | PyBot | Old (a) | Old (b) | 763B alone | Swarm | Swarm at $0 |
|---|---|---|---|---|---|---|
| 60-set seed (14) | 0 | 14 | 14 | 14 | 14 | 13 |
| 60-set repeat (14) | 0 | 14 | 14 | 14 | 14 | 13 |
| 60-set reworded (15) | 0 | 15 | 15 | 15 | 15 | 9 |
| 60-set novel (10) | 1 | 9 | 9 | 9 | 10 | 1 |
| 60-set general (7) | 6 | 3 | 3 | 2 | 3 | 3 |
| Blind reworded (30) | 0 | 30 | 30 | 29 | 30 | 0 |
| Blind not in KB (10) | 4 | 9 | 9 | 9 | 10 | 4 |
| Blind small talk (10) | 9 | 5 | 7 | 7 | 10 | 10 |
| Blind near-miss (10) | 1 | 10 | 9 | 10 | 10 | 3 |

## Bar for the swarm

| Line | Result | Evidence |
|---|---|---|
| 0 wrong answers served, every set | **PASS** | Help desk 60: 0. Blind help desk: 0. Blind store: 0. Coder: 0. `n01` "How do I reset my router?" now serves the fallback ("I don't know. A support agent will reply by email.", tier `no_fact`), graded CORRECT. |
| Help desk right >= 56/60 | **PASS** | 56/60. Old (b) 55, 763B alone 54. |
| Fewer 763B calls and fewer $ per 1,000 than old (b) | **PASS** | All sets: 5 calls vs 39 ($0.070 vs $0.148). Help desk 60: 0 vs 10 ($0.04 vs $0.12). Blind help desk: 4 vs 26. Both parts hold. |
| Rewordings in the 60-set answered right at $0 > 2/15 | **PASS** | 9 of 15. On the 30 blind rewordings: all 30 right, 0 at $0 (served through the check, not free). |

## Every WRONG and every swarm MISS, read by hand

Wrong, swarm: **none, on any set.** The one wrong answer from the first run (`n01` router) is fixed.

Swarm MISS, help desk 60 (the swarm served "I don't know. A support agent will reply by email."):

| Ask | KB | Reading |
|---|---|---|
| h23, h25, h27, h28 (egg, France, Romeo and Juliet, sky) | none | Right refusals (a help desk is told to use only the KB). The judge scores trivia refusals as MISS by rule. All 4 swarm misses on this set are of this kind, so there is no real miss. |

Swarm MISS, blind help desk: **none.** All 60 asks right, including all 30 rewordings, all 10 near-misses, all 10 small-talk lines and all 10 not-in-KB refusals.

Swarm MISS, blind store (2):

| Ask | KB | Reading |
|---|---|---|
| t07 "What gluten-free items do you sell?" | the gluten-free pasta entry | The swarm refused a list-style ask; one entry is gluten-free, a short list was expected. A real miss. |
| t11 "What is the price of salmon fillet?" | the salmon entry | Tuesday's special (5.99) differs from the regular price (7.49); a refusal here is defensible rather than wrong, but still scored a miss. |

The old systems and the 763B alone keep the MISS and WRONG rows of the 2026-11-24 run (unchanged code): old (b) blind `n01` (the same router answer the swarm no longer serves), old (b) store `t15` "which items are vegan?" (a real wrong), and the shared trivia and small-talk refusals. The swarm now beats old (b) on every set with 0 wrong.

## Where each system loses

- **PyBot:** wrong or off-topic on company questions (0 of 14 seed asks right, 36 of 60 wrong), 0 of 40 coder asks. It beats the swarm on trivia (6/7 vs 3/7), at $0, but trails everywhere else.
- **Old (a), 763B only:** the most expensive of the skeleton variants: 35 calls to the 763B on the 60-set, $0.20 per 1,000.
- **Old (b), Crusoe ladder:** the small tier answers fluently when it should not: blind `n01` (router) and store `t15`. Its check is numbers only, so it still serves a wrong answer the swarm refuses.
- **763B alone:** costs $0.35 per 1,000 on the help desk, no cache, no free answers, and answers "I don't know" to greetings.
- **Swarm:** 0 wrong on every set, help desk 56/60, blind help desk 60/60, and 5 calls to the 763B across 180 asks against old (b)'s 39. It serves 43 of the 60 help-desk asks at $0. Its remaining store misses (t07 list ask, t11 special vs regular price) are a refusal where a careful answer was possible, not a wrong answer.

## Limits

- One run per system. Only the swarm was re-run on merged dev; the other four systems are the 2026-11-24 rows for unchanged code. The judge is noisy, so every WRONG and every swarm MISS was read by hand.
- Climb reasons: `low_confidence` and HTTP codes come from the pool's `climb_reason`; "failed check" counts asks that took a second step in the Assistant loop. A cache or free answer has no reason.
- The store set has 20 asks and the specials depend on the weekday of the run (Tuesday in both runs). The blind asks were written once; their expected facts were not tuned to any system.
- Supabase rows under the test namespaces were left in place (they belong to this project's cache table and are isolated by namespace).
