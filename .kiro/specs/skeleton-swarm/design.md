# Design: skeleton swarm

How the one skeleton and its free layer are built, and why. Ties the requirements (`requirements.md`) to code and to the measured runs (`docs/research/swarm_vs_pybot.md`, `skeleton/RESULTS.md`).

## 1. The skeleton (`skeleton/core/assistant.py`)

`Assistant(config, knowledge, verify)` wraps the router engine (`packages/chimera-core/`). One method:

```
ask(prompt, context) -> dict
  section = f"{config.namespace}:{sha256(knowledge.version)}"   # R2
  hit = cache.lookup(prompt, section)                           # exact hash, then cosine 0.97 + guard
  if hit and verify(hit): return hit (tier="cache", 0 tokens)
  for tier in config.ladder:          # e.g. ["crusoe-small", "cloud-deepseek"]
      ans = tier.generate(prompt, knowledge(prompt), context)
      if verify(ans):                 # R3
          cache.store(prompt, ans, section) if tier is a top model   # R5
          return ans
  return fallback                     # R3.3
```

The cache key is the question alone; the knowledge version only picks the section (R2.3), so a long catalog does not blur the match and new facts never return an old answer. Only a `verify`-passing answer is cached (R3.1), and a top-model answer that passes is stored to teach the paraphrase cache (R5).

`config` is a per-app TOML: `mode` (demo/live), `namespace`, `ladder`, `max_tokens`, `instructions`. Demo mode (R6.4) swaps the tiers for stub models and the Supabase cache for an in-memory table (`core/demo.py`), so CI and offline tests need no keys.

## 2. The free layer (`skeleton/core/swarm.py`, `rules.py`, `kblookup.py`)

Tried before any model (R4). Three gates in order, each cheaper than the next tier:

1. **Rules** (`rules.py`): greetings and small talk get a fixed reply. A small-talk line with a short tail still matches.
2. **Knowledge-base lookup** (`kblookup.py`): the question's single best entry is found by the cache's `all-MiniLM-L6-v2` embedder (live) or word overlap (demo). An answer is served straight only when cosine and margin clear the thresholds, the guard agrees, and every sentence is backed by one entry (`one_source`, R4.3). The answer may state only numbers and weekdays found in that entry (R4.4).
3. **Paraphrase cache**: the shared Supabase cache, taught by the top model (R5).

**Why facts, not cosine, decide agreement (R4.5).** Early runs let a high-cosine runner-up block an answer or let a fluent small model answer a question the base did not cover, which served a wrong answer (`n01` "reset my router" -> password steps; store `t15` "vegan"). The fix: a runner-up inside the margin is ignored only when its facts agree with the best entry's (same kind of fact, one set holds the other). A runner-up with different prices, aisles or hours, or with no facts, means "not sure" and the question climbs. Cosine never decides agreement. This is the "fix in a type constraint, not the judge prompt" rule applied to the swarm.

**One source per sentence (R4.3).** A wrong answer in an early run joined two entries ("ship to Canada" + "express is $14.99"). The `one_source` rule now requires one knowledge-base entry to back every sentence, checked before anything is served on every path.

## 3. The tier ladder (engine, specified elsewhere)

Shared Supabase cache (exact hash, then cosine 0.97 + guard) -> `crusoe-small` (Crusoe Nemotron 3.5 Lightning 30B, confidence gate on logprobs) -> `cloud-deepseek` (DeepSeek-V4.1-Flash, 763B). No self-hosted GPU on the default path (R9). `MODAL_QWEN_URL` optionally inserts a Modal H200 30B. Thinking is off on every tier. Detail: `.kiro/specs/cache-and-verify/`.

## 4. The two apps + bonus

| App | Folder | knowledge | verify |
|---|---|---|---|
| 1. School Assignments (coder), Classroom Mode | `skeleton/apps/coder/` | the files you name; a paper or chapter | tests pass on a temp copy; a summary uses only numbers from the text |
| 2. Help Desk AI Assistant | `skeleton/apps/helpdesk/` | `kb.json` (FAQ, policies, hours, steps) | every number is in the KB; no "I don't know" when the KB answers |
| Bonus: food-store helper | `skeleton/apps/store/` | `foods.json` (items, aisles, prices, hours, specials) | prices and aisles exist; specials override regular prices |

Classroom mode (R6.3) replays a class asking the same assignments and readings: student 1 pays, the rest reuse the checked answer. The coder re-runs the tests on each cached patch before a student sees it (R3.4). The help desk (R7) and store (R8) are web apps on their own ports (8766, 8767), kept off the one-URL front page (8765).

## 5. Correctness properties (map to tests)

| # | Property | Requirement | Test |
|---|---|---|---|
| S1 | A `verify`-failing answer is never cached | R3.1 | `tests/test_skeleton_core.py`, `tests/test_props_skeleton.py` |
| S2 | A failed check climbs exactly one tier | R3.2 | `tests/test_skeleton_core.py` |
| S3 | No tier passing -> fixed fallback, never an unchecked answer | R3.3 | `tests/test_skeleton_swarm.py` |
| S4 | The cache section changes with `knowledge.version` | R2.1, R2.2 | `tests/test_skeleton_core.py` |
| S5 | A served answer's every sentence is backed by one KB entry (`one_source`) | R4.3 | `tests/test_props_swarm.py` |
| S6 | An out-of-base question is refused, not guessed | R4.6 | `tests/test_props_swarm_break.py` |
| S7 | A runner-up with disagreeing facts blocks a straight answer | R4.5 | `tests/test_props_swarm.py` |
| S8 | A coder patch's tests are re-run before a cached patch is served | R3.4 | `tests/test_skeleton_coder.py` |
| S9 | An item on special today is not served its regular price | R8.2 | `tests/test_skeleton_store.py` |
| S10 | The default `--no-gpu` path runs with no self-hosted GPU | R9.2 | `tests/test_skeleton_store_nogpu.py` |

The shared cache, guard, scrub and speculative accept-rule properties (P1-P19) stay in `.kiro/specs/chimera-speculative-os/`.

## 6. Measured outcome (single runs, no repeats)

- Swarm vs the old Crusoe ladder, all 180 asks: 763B calls 5 vs 39, $0.070 vs $0.148 per 1,000, 0 wrong on all four sets. Verdict PASS (`docs/research/swarm_vs_pybot.md`).
- Help desk 56/60 (the KB ceiling: the 4 misses are general, non-KB trivia the bot refuses); blind 60/60.
- Coder classroom: 92.7% of 150 student questions from the cache, 0 wrong (`skeleton/RESULTS.md`).
- Known loss: few reworded questions reach a cached answer at cosine 0.97 (help desk 8 of 39, store 4 of 39). A looser paraphrase match would help more than more rules.
