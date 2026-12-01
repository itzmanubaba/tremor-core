---
inclusion: always
---

# Product Overview: Skeleton Crew

## What this is
One small skeleton, `Assistant(config).ask(prompt, context)`, that answers each question at the cheapest tier that gets it right. Two showcased apps are built on the one skeleton for the Kiroween "Skeleton Crew" category, and a third is a labeled bonus:

1. **School Assignments (coder), Classroom Mode** — `skeleton/apps/coder/`. A terminal coding helper. A class gets the same assignment; the first student pays for a model call, every student after gets the checked, cached answer for $0.
2. **Help Desk AI Assistant (helpdesk)** — `skeleton/apps/helpdesk/`. A web support chat. It answers only from a knowledge base, climbs a tier on a failed check, and refuses when the base does not cover the question.
3. **Food-store helper (store), bonus** — `skeleton/apps/store/`. A third, different app on the same core with no core change. Kept because the benchmarks and tests depend on it. Labeled a bonus, not one of the two submitted apps.

The underlying router (`packages/chimera-core/`) is the engine: a shared Supabase cache, then the free layer, then a self-hosted 30B, then the 763B cloud model. The Skeleton Crew entry is the headline; the router is what makes it cheap.

## The shared skeleton
`core/assistant.py` is one class. Each app adds two hooks and nothing else:

- `knowledge(prompt) -> str`: the facts the models may use (a support knowledge base, a store catalog, the files to edit). Its `version` picks the cache section, so new facts never get old answers.
- `verify(answer) -> bool`: the app's own answer check (tests pass, numbers match the knowledge base). A failing answer is never cached, and the question climbs one tier.

A question flows: cache (exact hash, then cosine 0.97) -> on a miss, the free layer, then the 30B, then the 763B -> verify -> only a checked answer is cached.

`core/swarm.py` adds the **PyBot-style free layer**: deterministic rules and a knowledge-base lookup that answer common questions at $0 before any model is called, plus a **semantic paraphrase cache** that the Crusoe 763B teaches on a miss. The free layer refuses rather than guess; a refusal on an out-of-base question is correct.

## Verified results (single runs, no repeats)
Numbers come from the files named. Losses sit next to wins.

| Measure | Result | File |
|---|---|---|
| Help desk, author's 60-set | **56/60 right, 0 wrong**. This is the knowledge-base ceiling: the 4 misses are general, non-KB asks (trivia a help desk is told to refuse). | `docs/research/swarm_vs_pybot.md` |
| Help desk, blind 60-set (written from the KB only) | **60/60, 0 wrong**, including all 30 rewordings, 10 near-misses, 10 small-talk lines, 10 refusals. | `docs/research/swarm_vs_pybot.md` |
| Swarm vs the old Crusoe ladder (old (b)), all 180 asks | **763B calls 5 vs 39; $0.070 vs $0.148 per 1,000**. 0 wrong on all four sets. Verdict: **PASS**. | `docs/research/swarm_vs_pybot.md` |
| Coder classroom, 150 student questions | **92.7% from the cache**, 14 model calls (3 climbs), 0 wrong cache answers. | `skeleton/RESULTS.md` |
| Help desk, 200 tickets (live) | 86.0% from the cache, 0 wrong. | `skeleton/RESULTS.md` |
| Store (bonus), 200 questions (live) | 86.0% from the cache, 0 wrong. | `skeleton/RESULTS.md` |
| Blind store, 20-set | 18/20, 0 wrong (2 misses are a refused list ask and a special-vs-regular price, not wrong answers). | `docs/research/swarm_vs_pybot.md` |

What worked: cache and free-layer answers cost $0 and return in about 0.1 s. The free layer plus the test gate served 0 wrong answers on every set. Against the old Crusoe ladder, the swarm cut 763B calls almost eight-fold.

What failed or is weak: few **reworded** questions reach a cached answer at cosine 0.97 (help desk 8 of 39, store 4 of 39); a looser paraphrase match would help more than more rules (`project.skeleton_crew.rewording_cache_gap`). Questions the knowledge base cannot answer pay a 30B and a 763B call every time. These are single runs with no repeats.

## Optional Modal speculative-decoding tier (demo/proof only)
A multi-stage speculative-decoding tier on Modal GPUs is kept for the demo and the write-up, not the product path. Use only numbers that cite their source file (`bench/results_spec_modal.md`); do not invent speed-ups. Any Modal app is shut to 0 after its job. It is off by default.

## Pillars
- **The test gate.** No cache or small-model answer is trusted until it passes the app's `verify`. That is why every set serves 0 wrong answers.
- **Honest token economics.** Report tokens and dollars per tier, including the cases where the cascade costs more (against a cheap 763B at low volume, it does).
- **Bring your own box.** A company lists its own hardware in the tier pool; the saving is real against a frontier price, small against a cheap big model.

## Surfaces
- **Front page (`site/`, built):** one URL, `make web`, `127.0.0.1:8765`. A Capital-of-France cache hit/miss demo (free, no GPU), the walk-in painted castle, the Halloween dashboard, and chat through the router. Owned by the UI worker.
- **Two apps (built):** coder (classroom) and helpdesk, above.
- **Bonus app (built):** store.
- **Gateway (built):** OpenAI-compatible, keys per tenant.

## Not built (planned)
Solved-problem bank, N+1 memory end to end, the phone agent, the Android tier on a real phone. Marked **(planned)** wherever named.
