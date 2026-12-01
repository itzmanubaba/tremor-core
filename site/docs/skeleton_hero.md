# Skeleton Crew front-page hero

The GitHub Pages site (`site/`, served at the one URL / one page) now opens with a Skeleton Crew hero as the first
view, above the walk-in castle. It names Skeleton Crew and its two showcased apps, animates the Capital-of-France
paraphrase cache, and links to each app. "Walk into the castle" dismisses the hero so the castle takes over.

Files: `site/index.html` (hero markup, after `<body>`), `site/skeleton-hero.css`, `site/skeleton-hero.js`.
No second server or port; `python site/build.py --check` stays green (the hero is outside the build regions).

## What it shows (real numbers only)

- **Capital-of-France cache miss -> hit.** "So what is the capital of France?" is a MISS; the teacher (Crusoe 763B)
  answers and fills the cache. "Tell me the capital of France." is then a 0-token CACHE HIT. The answer, the dollars
  saved and the tokens kept off the big model are read live from `site/demo.json` (`chat.examples[0]`, the saved
  France trace: answer "The capital of France is Paris.", `dollars_saved` 1.043e-5, 14 tokens kept off the big model).
  A live hit-rate counter (0% -> 50%, one hit of two asks) and a cost-saved counter run on a loop; animation is always
  on (project rule: no pause / reduced-motion stop).
- **App 1 - Coder (classroom): 92.7% cache hit rate on 150 students.** Sourced in `README.md:7`, `skeleton/README.md`,
  `RESULTS.md`. Links to `skeleton/apps/coder`.
- **App 2 - Help Desk: 56 of 60 right, 0 wrong.** Links to `skeleton/apps/helpdesk`.

## Proof (Chromium headless, local static server)

| View | Hero first? | Hit rate | Saved | Coder stat | Help Desk stat | Dismiss works? |
|---|---|---|---|---|---|---|
| Desktop 1280x900 | yes | 50% | $0.000010 | 92.7% cache hit rate | 56 of 60 right, 0 wrong | yes |
| Phone 390x844 | yes | 50% | $0.000010 | 92.7% cache hit rate | 56 of 60 right, 0 wrong | yes |

Console errors: only `/api/stats` and `/events` 404 (backend endpoints the plain static server does not serve; the
live `make web` server provides them). No error from the hero's own CSS/JS or from `demo.json`.

![Skeleton Crew hero, desktop](img/skeleton_hero_desktop.png)

![Cache hit reached: 50% hit rate, dollars saved](img/skeleton_hero_hit.png)

![Skeleton Crew hero, phone](img/skeleton_hero_phone.png)
