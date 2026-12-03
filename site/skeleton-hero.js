/* Skeleton Crew hero: the first view. Two parts, both always on (project rule: no pause/reduced-motion stop).
   1) The looping "Capital of France" cache miss -> paraphrase hit, using the saved trace in demo.json
      (chat.examples[0]). Each hit fires a top-right callout.
   2) A self-serve "same question, different words" demo with three lanes a visitor can drive by typing:
      (a) capital-of-France rewordings, (b) the palindrome assignment reworded, (c) the help-desk architecture
      FAQ reworded. On a static page the match is local (same honesty label as the hero replay); the answer text
      and the saved numbers are the real ones from demo.json / skeleton docs. Nothing is faked.
   The two hero buttons dismiss the hero so the castle (already loaded behind it) takes over. One page, one URL. */
(() => {
  const hero = document.getElementById('sk-hero');
  if (!hero) return;
  const $ = (id) => document.getElementById(id);
  const usd = (x) => '$' + Number(x).toFixed(6);

  /* ---- top-right live callouts: a small stack that pops on each cache hit, then fades. Transform/opacity only. ---- */
  const coBox = $('sk-callouts');
  function callout(lines) {
    if (!coBox) return;
    const el = document.createElement('div');
    el.className = 'sk-callout';
    el.innerHTML = lines.map((t, i) => `<span class="sk-co-${i === 0 ? 'head' : 'sub'}">${t}</span>`).join('');
    coBox.appendChild(el);
    // force reflow so the entry transition runs, then flag for exit after a hold.
    requestAnimationFrame(() => el.classList.add('in'));
    setTimeout(() => { el.classList.remove('in'); el.classList.add('out'); }, 2600);
    setTimeout(() => { el.remove(); }, 3300);
    // keep the stack short and cheap.
    while (coBox.children.length > 3) coBox.firstChild.remove();
  }

  function dismiss(go) {
    hero.hidden = true;
    if (go) location.hash = go; // #hall (the rooms / Great Hall) in the no-JS fallback
    const gl = document.querySelector('.m-gl') || document.getElementById('stage');
    if (gl && gl.focus) try { gl.focus(); } catch (e) { /* ignore */ }
  }
  $('sk-enter').addEventListener('click', () => dismiss(''));   // let the castle game (if any) run
  $('sk-skip').addEventListener('click', () => dismiss('#hall'));

  /* ---- the live castle tour behind the glass hero ----
     The hero is see-through, so the castle plays behind it. Start the auto-tour (CastleTour) once the game is ready,
     so a skeleton walks up to the gate, into the Great Hall, past the app doors to the one-core board and the help
     desk, while the hero's numbers stay on top. ?tour=1 (or #tour) starts it at once and is screen-capture friendly;
     without it, the tour still starts quietly behind the hero so the first view is a moving castle, not a still. */
  const wantTour = /[?&]tour=1\b/.test(location.search) || location.hash === '#tour';
  function startTourBehind() {
    // wait for the castle game and its tour to be ready, then run the tour behind the hero. Guard: only once.
    if (startTourBehind.done) return; 
    let tries = 0;
    const tick = () => {
      tries += 1;
      if (window.CastleTour && window.MovieGame && window.ChimeraMode) {
        startTourBehind.done = true;
        if (!window.CastleTour.running()) window.CastleTour.start();
        return;
      }
      if (tries < 80) setTimeout(tick, 150);   // up to ~12 s for the 3D world to load
    };
    tick();
  }
  if (wantTour) {
    // ?tour=1: a clean auto-tour for the demo. Dismiss the hero chrome is NOT needed (glass), but the capture wants
    // the moving castle front and centre, so fade the hero scrim a touch and start the tour immediately.
    document.documentElement.classList.add('sk-tour');
    startTourBehind();
  } else {
    // otherwise, start the tour quietly behind the glass after a short beat (the castle is the backdrop, always moving).
    setTimeout(startTourBehind, 1200);
  }

  /* ---- data: the real France trace; filled from demo.json when it loads. ---- */
  const france = { answer: 'The capital of France is Paris.', saved: 1.043e-5, keptTokens: 14 };

  fetch('demo.json').then((r) => r.ok ? r.json() : null).then((d) => {
    const ex = d && d.chat && d.chat.examples && d.chat.examples[0];
    if (ex) {
      france.answer = ex.answer || france.answer;
      const fin = (ex.repeat || []).find((s) => s[0] === 'final');
      if (fin) { france.saved = fin[1].dollars_saved ?? france.saved; france.keptTokens = fin[1].tokens_kept_off_big ?? france.keptTokens; }
    }
    setupTry();   // build the self-serve lanes once France data is known (uses france.answer/saved/keptTokens)
  }).catch(() => { setupTry(); }).finally(run);

  /* ---- 1) the looping France hit/miss animation ---- */
  let timer = null;
  function reset() {
    for (const id of ['sk-s1', 'sk-s2']) $(id).classList.remove('on', 'hit', 'miss');
    $('sk-a1').textContent = '';
    $('sk-a2').textContent = '';
    $('sk-rate').textContent = '0%';
    $('sk-saved').textContent = usd(0);
  }
  function run() {
    reset();
    const steps = [
      () => { $('sk-s1').classList.add('on', 'miss'); },
      () => { $('sk-a1').textContent = france.answer + '  ·  teacher paid'; $('sk-rate').textContent = '0%'; },
      () => { $('sk-s2').classList.add('on', 'hit'); },
      () => {
        $('sk-a2').textContent = france.answer + '  ·  ' + france.keptTokens + ' tokens kept off the big model';
        $('sk-rate').textContent = '50%';           // 1 hit of 2 asks
        $('sk-saved').textContent = usd(france.saved);
        callout(['SAME QUESTION', 'Cache hit · GPU call avoided', '0 tokens · $0 · ~0.1 s']);
      },
    ];
    let i = 0;
    const delays = [500, 1100, 900, 1000, 2600];    // last gap holds the result, then loops
    clearTimeout(timer);
    const tick = () => {
      if (i < steps.length) { steps[i](); }
      const wait = delays[Math.min(i, delays.length - 1)];
      i += 1;
      if (i > steps.length) { i = 0; timer = setTimeout(run, 0); return; }
      timer = setTimeout(tick, wait);
    };
    tick();
  }

  /* ---- 2) the self-serve three-lane demo ----
     Each lane holds the canonical question, a real answer, the real saved numbers, and the key words that mark a
     rewording of it. A typed ask is matched to the lane whose key words it best covers (the same shape the cache's
     normalize-then-match does; here it is a local word match, labelled as a demo on the static page). */
  const LANES = [
    {
      id: 'france', label: 'Lookup · same fact',
      answer: france.answer, saved: france.saved, kept: france.keptTokens, ms: 105,
      must: ['capital'], any: ['france', 'french', 'paris'],
    },
    {
      id: 'palindrome', label: 'Student assignment · same task',
      answer: 'Here is is_palindrome(s): strip non-letters, lowercase, and compare the string to its reverse — '
            + 'return s2 == s2[::-1]. The checked solution passes the assignment tests (" A man, a plan, a canal: Panama ", empty string).',
      saved: 8.613e-5, kept: 115, ms: 108,
      must: ['palindrome'], any: ['is_palindrome', 'assignment', 'write', 'code', 'function'],
    },
    {
      id: 'arch', label: 'Help desk · same architecture FAQ',
      answer: 'Skeleton Crew is one class, Assistant(config).ask(prompt, context). Every question goes first to the '
            + 'free PyBot-style layer (rules + knowledge-base lookup) and the shared answer cache; only a miss calls '
            + 'the 30B, and only what it cannot do reaches the 763B. Two apps add just two hooks each — knowledge() '
            + 'and verify() — so Coder (a classroom) and Help Desk (support) share one core and one cache.',
      saved: null, kept: 835, ms: 120,   // 835 = model tokens/ticket cut 1,208 -> 373 (skeleton/RESULTS.md, help desk)
      must: [], any: ['architect', 'system', 'built', 'design', 'set up', 'setup', 'work', 'structure', 'how does', 'walk me'],
    },
  ];

  function norm(s) { return (s || '').toLowerCase().replace(/[^a-z0-9_ ]+/g, ' ').replace(/\s+/g, ' ').trim(); }

  function matchLane(text) {
    const t = ' ' + norm(text) + ' ';
    let best = null, bestScore = 0;
    for (const lane of LANES) {
      const mustOk = lane.must.every((w) => t.includes(' ' + w));
      if (!mustOk) continue;
      let score = lane.must.length * 2;
      for (const w of lane.any) if (t.includes(norm(w))) score += 1;
      if (score > bestScore) { bestScore = score; best = lane; }
    }
    return bestScore > 0 ? best : null;
  }

  function setupTry() {
    const form = $('sk-form'), input = $('sk-input'), result = $('sk-result');
    if (!form || !input || !result) return;
    LANES[0].answer = france.answer; LANES[0].saved = france.saved; LANES[0].kept = france.keptTokens;

    function show(lane, asked) {
      if (!lane) {
        result.hidden = false;
        $('sk-result-badge').textContent = 'New question';
        $('sk-result-badge').className = 'sk-result-badge miss';
        $('sk-result-match').textContent = 'This goes to the model';
        $('sk-result-answer').textContent = 'That is not one of the two cached questions, so the Skeleton Crew would '
          + 'send it to the model (and cache the checked answer for next time). Try a rewording of France, the '
          + 'palindrome assignment, or the system architecture.';
        $('sk-result-meta').textContent = 'No cache hit · this one would cost a model call';
        return;
      }
      result.hidden = false;
      $('sk-result-badge').textContent = 'Cache hit · 0 tokens';
      $('sk-result-badge').className = 'sk-result-badge hit';
      $('sk-result-match').textContent = lane.label;
      $('sk-result-answer').textContent = lane.answer;
      const savedTxt = lane.saved != null ? usd(lane.saved) + ' saved · ' : '';
      $('sk-result-meta').textContent = savedTxt + lane.kept + ' tokens kept off the big model · ~'
        + lane.ms + ' ms · GPU call avoided';
      callout(['SAME QUESTION', 'Cache hit · GPU call avoided', lane.kept + ' tokens kept · $0']);
    }

    let lastLaneId = null;
    function drive(text) {
      const lane = matchLane(text);
      // switching to a different cached lane shows the "one core -> many apps" point: fire the reuse callout.
      if (lane && lane.id !== lastLaneId && lastLaneId !== null) callout(['ONE CORE → MANY APPS', 'Same core answers all three', 'thin config on top']);
      if (lane) lastLaneId = lane.id;
      show(lane, text);
    }
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      drive(text);
    });
    for (const chip of document.querySelectorAll('.sk-chip')) {
      chip.addEventListener('click', () => {
        input.value = chip.getAttribute('data-q') || chip.textContent.replace(/[“”"]/g, '').trim();
        drive(input.value);
        input.focus();
      });
    }

    // fire the reuse callout once when the architecture panel scrolls into view.
    const reuse = $('sk-reuse');
    if (reuse && 'IntersectionObserver' in window) {
      let fired = false;
      const io = new IntersectionObserver((entries) => {
        for (const en of entries) {
          if (en.isIntersecting && !fired) {
            fired = true;
            callout(['ONE CORE → MANY APPS', 'skeleton/core powers all of them', 'verify it in the repo']);
            io.disconnect();
          }
        }
      }, { threshold: 0.5 });
      io.observe(reuse);
    }
  }
})();
