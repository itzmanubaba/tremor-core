# Tasks: terminal agent

Status: `apps/terminal/` and `tests/test_terminal.py` are committed on dev (verified 2026-12-01 with `git ls-files`). The terminal agent is the predecessor of the Skeleton Crew coder app (`skeleton/apps/coder/`).

- [x] 1. REPL, flags, slash commands (R2, R3) `apps/terminal/cli.py`
- [x] 2. Edit parser, diff, apply, undo (R2) `apps/terminal/edits.py`
- [x] 3. Router wiring, cache namespace, no Mac cache (R1, R5, R6) `apps/terminal/routing.py`
- [x] 4. Repair loop with tier climb (R3) `apps/terminal/agent.py`
- [x] 5. Safety: redaction, blocked files, risk gate (R4) `apps/terminal/safety.py`
- [x] 6. Offline tests with a fake router `tests/test_terminal.py`
- [x] 7. Commit and push `apps/terminal/`. Corrected 2026-12-01: `git ls-files apps/terminal/` lists the module and `tests/test_terminal.py`; it is committed on dev.
- [x] 8. Live run and `bench/results_terminal_agent.md` (R7). Evidence: `bench/results_terminal_agent.md` (15/15 both; $0.00102 vs $0.00415; median 92 s vs 5.5 s, 30B before tuning). Corrected 2026-12-01: the file exists; the earlier "does not exist" note was stale.
- [ ] 9. Property tests P1 to P8 as `tests/test_props_terminal.py`
