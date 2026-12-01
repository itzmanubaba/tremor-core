---
inclusion: always
---

# Technology Stack & Constraints

Describes what is built and measured. Planned items are marked **(planned)**.

## The skeleton and its two hooks
One class, `skeleton/core/assistant.py`: `Assistant(config, knowledge, verify).ask(prompt, context)`. Each app supplies two hooks and nothing else:

- `knowledge(prompt) -> str`, with `knowledge.version`: the facts the models may use. The version picks the cache section (`namespace:hash`), so new facts never return an old answer.
- `verify(answer) -> bool`: the app's answer check. A failing answer is never cached and the question climbs one tier.

`ask()` returns a dict: `answer`, `tier`, `model`, `tokens`, `tokens_saved`, `dollars`, `dollars_saved`, `cache_hit`, `latency_ms`, `verified`, `tried`, `steps`. Config is a per-app TOML; `mode = "demo"` (the default) uses stub models and an in-memory cache and needs no keys; `mode = "live"` uses the tiers in `chimera.toml` and the keys in `.env`.

## The free layer and the paraphrase cache (`skeleton/core/swarm.py`)
PyBot-style, deterministic, $0, tried before any model:

1. **Rules + knowledge-base lookup.** Common questions (greetings, small talk, a direct FAQ or catalog fact) are answered from the data with no model call. An answer is served straight only when the question's single best knowledge-base entry clears the cosine and margin thresholds and the cache guard agrees, and when the answer states only numbers and weekdays found in that entry. The agreement rule looks at facts, not cosine: a runner-up entry inside the margin is ignored only when its facts agree with the best entry's. One entry must back every sentence (`one_source`), checked before anything is served (`docs/research/swarm_vs_pybot.md`).
2. **Semantic paraphrase cache**, taught by the Crusoe 763B on a miss. A checked big-model answer is stored so the next asker, even with different wording that clears cosine 0.97, gets it for $0.

The free layer refuses rather than guess; a refusal on an out-of-base question is the correct answer.

## The tier ladder (the engine, `packages/chimera-core/`)
Cheapest tier first. On a miss in the free layer and cache:

| Tier | What | Notes |
|---|---|---|
| 0 | Shared Supabase cache (Postgres + pgvector, `cache/pgvector_cache.py`) | Exact hash, then cosine **0.97** with the guard. Only checked answers are served. The only answer cache; nothing is cached on the Mac. 0.94 served wrong answers in an earlier run (`bench/results_gpu.md`); 0.97 served none. |
| 1 | `crusoe-small`: Crusoe Nemotron 3.5 Lightning 30B | The Skeleton Crew apps' default small tier. **No self-hosted GPU needed.** Confidence gate on logprobs; a low-confidence or failed-check answer climbs. |
| 1-alt | `gpu-small`: a self-hosted 30B (Ollama `qwen3:30b-instruct`) over an SSH tunnel to your GPU box | Retired from the app default ladders. Still documented in `chimera.example.toml` as an optional owned-hardware tier for the router. Tuned numbers in `bench/results_akash_tuning.md`. |
| 1-alt | `gpu-h200`: the same 30B on a Modal H200 | Optional; set `MODAL_QWEN_URL` in `.env` to put it ahead of the ladder. Off by default. |
| 2 | `cloud-deepseek`: Crusoe `deepseek-ai/DeepSeek-V4.1-Flash` (763B) | The top tier. `CRUSOE_API_KEY` from env or `.env` only. Gets heavy work and every failed check. |

The three app tomls (`skeleton/apps/*/*.toml`) use `ladder = ["crusoe-small", "cloud-deepseek"]`: cache -> Crusoe 30B -> 763B, no GPU. (Owned by the UI/app worktree; this file describes, it does not set them.)

- **Thinking stays OFF** on every tier (`think=false`). The top tier uses low reasoning effort only where its template needs it.
- Heavy tasks go straight to the top. A failed check escalates one tier.
- Every LLM call goes through the router and emits telemetry: `tier_used`, `tokens_saved`, `latency_ms`, `dollars_saved`.

## Optional Modal multi-stage speculative-decoding tier (demo/proof only)
Multi-stage speculative decoding on Modal GPUs, kept for the demo and the write-up, not the product path (`bench/results_spec_modal.md`). Same-box EAGLE-3 was a win; drafter-on-its-own-box was a loss. Use only numbers that cite their source file. Every Modal app is shut to 0 after its job (a short idle scaledown, `modal app stop`, then `modal app list` to prove it).

## Semantic cache details
- Embeddings: `all-MiniLM-L6-v2` (optional `embed` extra). Exact-only mode works without it.
- Store: Postgres + pgvector on Supabase (`cache/pgvector_cache.py`, `docs/vector-store.md`). `[cache] backend = "supabase"` is the only answer cache; `sqlite` is for offline tests only. No cache file on the Mac.
- Order: exact hash, then cosine >= 0.97. Guard (`cache/guard.py`) on for the swarm.
- Known gap: few **reworded** questions reach a cached answer at 0.97 (help desk 8 of 39, store 4 of 39). A looser paraphrase match would help more than more rules.

## Coding standards
- Python 3.11+ (CI runs 3.11 and 3.12). Pydantic v2 for config and router types.
- Tests are offline: `make test` needs no models or keys (see `testing.md`). Property tests use Hypothesis (`tests/_props.py`).
- Secrets live only in `.env` (git-ignored). `.env.example` has variable names, no values. Never put keys, private hostnames, tunnel ports or key paths in docs or `.kiro` files (see `security.md`).
- The package directory is hyphenated; import it as `chimera_core` (set up by `conftest.py`).
