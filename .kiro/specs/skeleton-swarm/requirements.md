# Requirements: skeleton swarm

Scope: the one skeleton (`skeleton/core/assistant.py`), the PyBot-style free layer and paraphrase cache (`skeleton/core/swarm.py`, `rules.py`, `kblookup.py`), and the two showcased apps built on them (`skeleton/apps/coder/`, `skeleton/apps/helpdesk/`) plus the bonus app (`skeleton/apps/store/`). The underlying tier ladder is specified in `.kiro/specs/cache-and-verify/` and `.kiro/specs/chimera-speculative-os/`; this spec covers the skeleton layer on top. Measured: `docs/research/swarm_vs_pybot.md`, `skeleton/RESULTS.md`.

## Requirements

### R1 One core, two hooks per app
**User story:** As a developer, I want to add an app by writing two functions and a TOML, so that no app needs a core change.
1. THE skeleton SHALL expose one class `Assistant(config, knowledge, verify)` with one method `ask(prompt, context) -> dict`.
2. EACH app SHALL supply exactly two hooks: `knowledge(prompt) -> str` and `verify(answer) -> bool`, plus a TOML config.
3. THE skeleton SHALL NOT require an app to change `skeleton/core/`.
4. `ask()` SHALL return `answer`, `tier`, `model`, `tokens`, `tokens_saved`, `dollars`, `dollars_saved`, `cache_hit`, `latency_ms`, `verified`, `tried` and `steps`.

### R2 The knowledge hook keys the cache section
1. THE skeleton SHALL use `knowledge.version` as part of the cache namespace (`namespace:hash`).
2. WHEN the knowledge text changes, THE skeleton SHALL treat the new version as a fresh cache section, so a new fact never returns an old answer.
3. THE cache key SHALL be the question alone; the knowledge and context SHALL only select the section.

### R3 The verify hook gates every cached answer
1. WHEN `verify(answer)` returns false, THE skeleton SHALL NOT cache that answer.
2. WHEN `verify(answer)` returns false, THE skeleton SHALL climb one tier and ask again.
3. WHEN no tier produces a passing answer, THE skeleton SHALL serve a fixed fallback (for example "I don't know") rather than an unchecked answer.
4. A cached coder patch SHALL have its tests re-run before it is served.

### R4 The free layer answers common questions at $0
**User story:** As an operator, I want the common questions answered with no model call, so that most traffic costs nothing.
1. BEFORE any model call, THE swarm SHALL try deterministic rules and a knowledge-base lookup.
2. THE swarm SHALL serve a knowledge-base answer straight only WHEN the question's single best entry clears the configured cosine and margin thresholds AND the cache guard agrees.
3. THE swarm SHALL require that one knowledge-base entry backs every sentence of a served answer (`one_source`), checked before serving on every path.
4. THE swarm SHALL only state numbers and weekdays that appear in the question's selected entry.
5. WHEN a runner-up entry falls inside the margin, THE swarm SHALL ignore it only if its facts agree with the best entry's; cosine SHALL NOT decide agreement.
6. WHEN the knowledge base does not cover the question, THE swarm SHALL refuse rather than guess.

### R5 The paraphrase cache is taught by the top model on a miss
1. WHEN a checked answer comes from the top model (Crusoe 763B), THE skeleton SHALL store it so a later paraphrase that clears cosine 0.97 is served for $0.
2. THE skeleton SHALL store only answers that passed `verify`.
3. Everything stored SHALL pass `memory/safety.py scrub()` first.

### R6 App 1 — School Assignments (coder), Classroom Mode
**User story:** As a class, we ask the same assignment, so the first student pays and the rest reuse the checked answer.
1. THE coder SHALL accept a task with the files to edit and a test command, and SHALL verify by running the tests on a temp copy.
2. WHEN tests pass, THE coder SHALL cache the patch; WHEN they fail, THE coder SHALL climb a tier and SHALL NOT cache.
3. IN classroom mode, THE first student's question SHALL pay a model call and later identical or paraphrased questions SHALL be served from the cache.
4. THE coder SHALL run offline in demo mode with stub models and no keys.

### R7 App 2 — Help Desk AI Assistant
**User story:** As a support user, I want answers only from the knowledge base, so the bot never invents a policy.
1. THE help desk SHALL answer only from `kb.json`, quoting numbers (days, prices, hours) exactly.
2. WHEN the knowledge base does not answer the ticket, THE help desk SHALL reply with the fixed fallback.
3. THE help desk SHALL serve 0 wrong answers on the author's 60-set and the blind 60-set (`docs/research/swarm_vs_pybot.md`).
4. THE help desk SHALL run on its own port (8766), separate from the one-URL front page on 8765.

### R8 Bonus app — food-store helper
1. THE store SHALL answer from `foods.json` (items, aisles, prices, hours, specials) and SHALL refuse what the catalog does not hold.
2. THE store SHALL NOT serve a regular price for an item that is on special today.
3. THE store is a labeled bonus; it SHALL NOT be removed, because benchmarks and tests depend on it.

### R9 No GPU required for the default path
1. THE app tomls SHALL default to `ladder = ["crusoe-small", "cloud-deepseek"]`: shared cache, then Crusoe 30B, then the 763B.
2. THE skeleton SHALL run the default path with no self-hosted GPU, needing only `CRUSOE_API_KEY` and `CHIMERA_DB_URL`.
3. WHERE `MODAL_QWEN_URL` is set, THE ladder MAY place a Modal H200 30B (`gpu-h200`) ahead of the ladder.

### R10 Honest, verified reporting
1. EVERY number in `skeleton/RESULTS.md` and `docs/research/swarm_vs_pybot.md` SHALL name the file it came from.
2. Reports SHALL state losses next to wins (the reworded-cache gap, no-fact questions paying every time, single runs with no repeats).
3. THE swarm SHALL be shown PASS only against a committed bar (0 wrong on every set; help desk >= 56/60; fewer 763B calls and $ than the old ladder).

Related properties: the cache, guard, scrub and accept-rule properties are in `.kiro/specs/chimera-speculative-os/` (P1-P19); the swarm's serving-guard properties are in `tests/test_props_swarm.py` and `tests/test_props_swarm_break.py`.
