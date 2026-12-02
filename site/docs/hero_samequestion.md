# Skeleton Crew hero: same question, different words

The front-page hero (`site/index.html` `#sk-hero`, `site/skeleton-hero.css`, `site/skeleton-hero.js`)
tells one story: people and students ask the **same** question a hundred different ways. Sending each one
to a big model wastes VRAM. We recognize the same question, answer it from storage for zero tokens, and
save the GPU for the hard ones.

## What the page shows

1. **Hook copy** — "Everyone asks the same thing, a hundred different ways. Why burn a GPU for it?" then
   the payoff: "We spot the same question in new words, answer it from storage for zero tokens, and save
   the GPU for the hard ones."
2. **Top-right live callouts** — a small on-theme stack that pops on each cache hit: "SAME QUESTION",
   "Cache hit · GPU call avoided", "0 tokens · $0 · ~0.1 s", and "ONE CORE → MANY APPS" when the reuse
   panel scrolls into view or the demo switches lanes. Transform/opacity only, always on (project rule:
   no pause / reduced-motion / hidden-tab stop).
3. **Self-serve same-question demo** — a visitor types their own rewording (or clicks a chip) and watches
   the system recognize it as the same question and answer from cache. Three lanes:
   - **Lookup** — "capital of France" rewordings.
   - **Student assignment** — the palindrome assignment reworded.
   - **Help-desk architecture FAQ** — "explain the system architecture" / "how is this built?" in any
     words, answered the same from cache. The answer doubles as a mini explainer of this project.
4. **One core, many apps** — the architecture-reuse panel: one shared `skeleton/core` branches to Coder,
   Help Desk and Store. Each node links to its real folder on `dev` so a reader can verify it.

## Honesty

The static GitHub Pages page has no live backend, so the self-serve match is local — the same honesty
label the existing hero replay uses. The answer text and the numbers are the real ones:

- France: `$0.000010` saved, 14 tokens kept off the big model (demo.json `chat.examples[0]` WARM final).
- Palindrome: 115 tokens kept (demo.json WARM `is_palindrome` final).
- Architecture: 835 tokens kept per help-desk ticket (model tokens/ticket cut 1,208 → 373,
  `skeleton/RESULTS.md`).
- App cards: Coder 92.7% hit, Help Desk 86% hit, Store 86% hit, all 0 wrong (`skeleton/RESULTS.md`).

Nothing is faked. `python site/build.py --check` stays green (the hero sits outside the BUILD-marked
regions).

## Screenshots

- Desktop: `site/docs/img/hero_desktop.png` — the self-serve France lane answered from cache, top-right
  callout firing.
- Phone: `site/docs/img/hero_phone.png` — same, 390px width, two callouts stacked.
