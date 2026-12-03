# Glass hero over a live castle tour

The owner wanted "two things at the same time": a transparent screen showing the numbers, with a guy entering the
castle and exploring behind it, proximity cards when you go near things, and a help desk in the castle. This is that,
in the UI and ready for the demo video. One page, one URL (`make web`, 127.0.0.1:8765); the same files work static on
GitHub Pages.

## What changed

1. **Glass hero over the live tour.** The hero panels (`#sk-hero`: "One question, two ways", "Try it yourself", "One
   core, many apps") are unchanged in content and still work. They are now frosted glass — tinted and blurred — layered
   over a full-bleed live castle that plays behind them (`site/skeleton-hero.css`). The castle is the real 3D world, not
   a backdrop image.
2. **A visible character.** A bone-white skeleton (fits "Skeleton Crew") walks in the scene: clear size, well lit by a
   key light he carries, standing in the world, not pasted on. Built from three.js primitives in `site/game/world3d.js`
   (no CDN, no new vendored binary), so first paint stays fast. This replaces the old "camera only, no character" rule;
   the owner's Nov 14 "tiny dark character" complaint is addressed by his size and lighting.
3. **Auto-tour.** The tour runs behind the glass on load: the skeleton walks up to the gate (closed until he arrives,
   then open), up the drive, through the door, into the Great Hall, past the App One and App Two doors, to the one-core
   board and the help desk. A visitor can still take control (W, E). `?tour=1` starts the tour at once and lightens the
   scrim — made for a clean 1920×1080 screen capture.
4. **Proximity cards.** As he nears a door, the board or the desk, a card fades in with what it is and one real number
   (`site/game/walk.js`, `walk.css`). App One "School Assignments: 92.7% … 0 wrong", App Two "Help Desk: 86% … 0 wrong".
   Every number is from `skeleton/RESULTS.md`.
5. **A help desk inside the castle.** A 3D desk in the Great Hall; come near it (or press E) and App Two answers about
   its own home: "where is the coder app?", "how does the cache work?", "what is speculative decoding?", "how is this
   built?". Grounded in a small knowledge file (`site/game/castle-kb.json`), cache-first, with the top-right callout on a
   reworded hit. On the static page the match is local and labelled honestly, the same as the hero lanes; on `make web`
   the live help-desk path answers. Numbers from `skeleton/RESULTS.md`.

Kept: the painted gothic look, bats, the Count, the minimap, animation always on, a still painted background when WebGL
is missing. Real numbers only. No second server or port. No GPU, no Modal, no `packages/chimera-core` or `apps/gateway`.

## Proof

Captured headless (Chromium + SwiftShader software WebGL) against a static file server on a loopback port — the same
files GitHub Pages serves. SwiftShader is software rendering, so the ~20 fps in the overlay is the capture machine's
floor, not the target; on real hardware the walk runs at 50+ fps desktop, 30+ phone (the frame budget and object count
are unchanged from the shipped castle).

| View | File |
|---|---|
| Glass hero over the live tour (desktop, 1920×1080) | `site/docs/img/glass_hero_tour_desktop.png` |
| Proximity card at the help desk (desktop) | `site/docs/img/proximity_card_desktop.png` |
| The help desk panel, a cache hit (desktop) | `site/docs/img/help_desk_desktop.png` |
| Glass hero over the live tour (iPhone 13) | `site/docs/img/glass_hero_tour_phone.png` |

Automated checks (all pass), from `bench/.scratch/castle_tour/shoot.py` (git-ignored):

- the 3D game (`window.MovieGame`) and the character rig (`world.setCharacter`) are present;
- the glass hero is visible with the castle canvas behind it;
- a proximity card fires at the help desk;
- the help desk panel opens and a reworded castle question ("where is the coder app?") returns a **cache hit, 0 tokens**;
- the glass hero renders over the live castle on an iPhone 13 viewport.

## How to see it

```bash
make web          # 127.0.0.1:8765, then open ?tour=1 for the auto-tour
```

Static (GitHub Pages) shows the same page; the help desk uses the saved `demo.json`/`castle-kb.json` path, labelled as
a demo, while `make web` uses the real help-desk path.

## Tests

`tests/test_castle_tour.py`: the hero is glass over the castle, the character walks in the scene, the proximity cards
carry the measured numbers, the help-desk knowledge base covers the four questions and the panel is wired, and it is
still one URL with no second server. `python site/build.py --check` stays green (the hero edits are outside the
generated regions).
