# Implementation Plan: skeleton swarm

Ticked `[x]` only where evidence exists (a file in the tree or a test). Verified on 2026-12-01 against dev head `aab6a68`: `make test` = 496 passed, 1 skipped, 1 deselected.

## Core and free layer
- [x] 1. One skeleton `Assistant(config, knowledge, verify).ask()` (R1). Evidence: `skeleton/core/assistant.py`, `tests/test_skeleton_core.py`.
- [x] 2. Knowledge version keys the cache section; verify gates every cached answer (R2, R3). Evidence: `tests/test_skeleton_core.py`, `tests/test_props_skeleton.py`.
- [x] 3. Free layer: rules + KB lookup at $0 (R4). Evidence: `skeleton/core/swarm.py`, `rules.py`, `kblookup.py`, `tests/test_skeleton_swarm.py`.
- [x] 4. `one_source` rule: one KB entry backs every sentence, checked before serving (R4.3). Evidence: `tests/test_props_swarm.py`, `docs/research/swarm_vs_pybot.md` (4b fix).
- [x] 5. Fact-based agreement margin, not cosine (R4.5). Evidence: `tests/test_props_swarm.py`, `skeleton/RESULTS.md` (run 3 change 1).
- [x] 6. Paraphrase cache taught by the top model on a miss; scrub before store (R5). Evidence: `skeleton/core/assistant.py`, `packages/chimera-core/cache/pgvector_cache.py`, `memory/safety.py`.
- [x] 7. Serving-guard property tests, incl. the break set (R4, R10). Evidence: `tests/test_props_swarm.py`, `tests/test_props_swarm_break.py` (30/30 with `--runxfail`, de-xfailed on dev, PR #15).

## App 1 — School Assignments (coder), Classroom Mode
- [x] 8. Coder app: edits by file + test command, verify by running tests on a temp copy (R6.1, R6.2). Evidence: `skeleton/apps/coder/coder.py`, `skeleton/core/edits.py`, `tests/test_skeleton_coder.py`.
- [x] 9. Classroom mode: student 1 pays, the rest reuse the checked answer (R6.3). Evidence: `skeleton/apps/coder/classroom.py`, `tests/test_skeleton_classroom.py`, `skeleton/RESULTS.md` (92.7% of 150, 0 wrong).
- [x] 10. Demo mode runs offline with stub models, no keys (R6.4). Evidence: `skeleton/core/demo.py`, `tests/test_skeleton_coder_cli.py`.

## App 2 — Help Desk AI Assistant
- [x] 11. Help desk app, KB-only answers, fixed fallback, port 8766 (R7). Evidence: `skeleton/apps/helpdesk/helpdesk.py`, `kb.json`, `tests/test_skeleton_helpdesk.py`.
- [x] 12. 0 wrong on the author 60-set and blind 60-set; 56/60 (the KB ceiling) (R7.3). Evidence: `docs/research/swarm_vs_pybot.md` (PASS, 56/60, blind 60/60).

## Bonus app — food-store helper
- [x] 13. Store app on `foods.json`, refuses what the catalog lacks, port 8767 (R8.1). Evidence: `skeleton/apps/store/store.py`, `foods.json`, `tests/test_skeleton_store.py`.
- [x] 14. An item on special today is not served its regular price (R8.2). Evidence: `tests/test_skeleton_store.py`, `skeleton/RESULTS.md` (run2a special-vs-regular fix).

## No-GPU default path
- [x] 15. App tomls default to `["crusoe-small", "cloud-deepseek"]`; no self-hosted GPU needed (R9). Evidence: `skeleton/apps/*/*.toml` (merged in PR #17), `tests/test_skeleton_store_nogpu.py`.
- [ ] 16. Optional Modal H200 30B (`gpu-h200`) via `MODAL_QWEN_URL` (R9.3). Wired in `chimera.example.toml`; not exercised end to end on the app path.

## Reporting
- [x] 17. `skeleton/RESULTS.md` and `docs/research/swarm_vs_pybot.md` with losses next to wins, every number sourced (R10). Evidence: both files.
- [x] 18. Independent re-run on merged dev (swarm PASS) (R10.3). Evidence: `docs/research/swarm_vs_pybot.md` (`836be8c` re-run), Independent Test C (`ef636db`, PR #16).

## Known gaps (not done)
- [ ] 19. Looser paraphrase match so reworded questions hit the cache (help desk 8/39, store 4/39 today). The biggest remaining win (`project.skeleton_crew.rewording_cache_gap`, `bench/results_paraphrase_cache.md`).
- [ ] 20. Repeat the single-run benchmarks so they have error bars.
- [ ] 21. Allow a company's own public contact details through the scrub so phone-number answers can cache (a core change, not made).
