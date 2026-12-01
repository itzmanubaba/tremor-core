---
inclusion: always
---

# Project Structure & Architectural Conventions

Built items are listed as they exist. Items marked **(planned)** are not built.

```text
/
├── .kiro/                          # steering/, specs/ (incl. skeleton-swarm/), hooks/ (+ scripts/), agents/, settings/mcp.json
├── skeleton/                       # Skeleton Crew entry: one core, two showcased apps + one bonus
│   ├── README.md                   # the skeleton, the two hooks, how to build an app in ~20 lines
│   ├── RESULTS.md                  # live + demo runs for coder (class), help desk, store
│   ├── core/
│   │   ├── assistant.py            # Assistant(config, knowledge, verify).ask(); the climb on a failed check; stats()
│   │   ├── swarm.py                # PyBot-style free layer (rules + KB lookup, $0) + paraphrase cache taught by Crusoe
│   │   ├── rules.py                # deterministic rule answers
│   │   ├── kblookup.py             # knowledge-base fact lookup
│   │   ├── edits.py                # text-only edit parsing for the coder (no model calls)
│   │   └── demo.py                 # demo mode: in-memory cache, word-bag embedder, stub models
│   ├── apps/
│   │   ├── coder/                  # App 1: School Assignments, Classroom Mode (terminal). coder.py, classroom.py, coder.toml
│   │   ├── helpdesk/               # App 2: Help Desk AI Assistant (web, port 8766). helpdesk.py, kb.json, helpdesk.toml, index.html
│   │   └── store/                  # Bonus app: food-store helper (web, port 8767). store.py, foods.json, store.toml, index.html
│   └── bench/                      # run.py (all apps), vs_pybot.py, swarm_smoke.py, smoltalk.py
├── packages/chimera-core/          # the router engine the skeleton runs on
│   ├── router.py                   # SpeculativeCascadeRouter (cache -> tiers)
│   ├── ladder.py                   # LadderRouter (escalate on a failed check)
│   ├── tiers.py, config.py         # tier pool from chimera.toml; config loader
│   ├── cache/                      # exact_cache.py, semantic_cache.py, pgvector_cache.py (the only answer cache), guard.py
│   ├── inference/                  # local_draft.py, cloud_verifier.py, handoff.py, specplus.py, telemetry.py
│   ├── memory/                     # N+1 memory (Aura graph); safety.py scrub()
│   └── firewall/risk_scorer.py     # 0-100 action risk score, approval at >= 70
├── apps/
│   ├── gateway/                    # OpenAI-compatible gateway, keys per tenant, /metrics
│   ├── terminal/                   # `chimera code` terminal agent (predecessor of the coder app)
│   ├── kiro-trimmer/
│   │   ├── cli.py                  # ask, stats, doctor
│   │   ├── mcp_server.py           # router as an MCP server
│   │   ├── hook_interceptor.py     # PostFileSave shield: diff on STDIN -> router review; never blocks a save (exit 0)
│   │   └── common.py               # venv re-exec + chimera_core import for the trimmer scripts
│   └── phantom-phone/hud-web/      # server.py: the one web server (site/, SSE, /api/*)
├── site/                           # the one-URL front page: Skeleton Crew hero (France cache demo) + walk-in castle, dashboard, chat
├── deploy/                         # gateway Docker files, sql/ (shared cache), modal/ (GPU apps)
├── bench/                          # prompts, runners, results (*.md). results_spec_modal.md = Modal speculative decoding
├── docs/
│   ├── research/swarm_vs_pybot.md  # swarm vs PyBot/old ladder/763B: PASS, 56/60, 0 wrong, 5 vs 39 763B calls
│   ├── hackathon/                  # submission.md, checklist.md, demo_script.md, blog_post.md, social_post.md
│   ├── architecture.md, memory.md, vector-store.md, api.md
│   └── handoff/                    # one closing note per worker item
└── tests/                          # offline pytest: skeleton (core, swarm, coder, classroom, helpdesk, store), router, cache, props
```

## Conventions
- The package directory is hyphenated. Import it as `chimera_core` (set up by `conftest.py`).
- Each skeleton app is one TOML plus two hooks (`knowledge`, `verify`). No core change per app.
- Config goes in `chimera.toml` / the per-app TOML. Keys go in `.env`. Neither holds hostnames of private boxes in committed docs.
- Benchmarks write `bench/*.md` with the setup, the numbers and a verdict that names failures.
- Run outputs go under `bench/.scratch/<topic>/` (git-ignored); runners append one row per item and are resumable.
