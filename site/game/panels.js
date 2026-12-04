/* Panels over the walk-in movie: a room's posters and data, and the chat with the Count.
   Data: rooms.js posters (real numbers from bench/*.md), the Halloween dashboard (/api/stats, /events, /api/evals),
   the saved results in demo.json (site/build.py: bench/*.md, bench/*.csv, .kiro/, tests/) and /api/chat through
   world/chat.js. Nothing here invents a number: each block names the file it was read from. */
(function () {
  'use strict';
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const BASE = 'https://github.com/manvendersingh21/tremor-core/blob/dev/';
  const DASH = { observatory: 'live', ledger: 'evals', ladder: 'how' };  // rooms that also show the dashboard
  const src = (f) => `<p class="fn"><a href="${BASE}${esc(f)}" target="_blank" rel="noopener">${esc(f)}</a></p>`;
  const usd0 = (v) => '$' + Math.round(v).toLocaleString('en-US');

  function posters(list) {
    if (!list || !list.length) return '';
    return '<div class="m-posters">' + list.map((p) =>
      `<article class="m-poster"><h3>${esc(p.title)}</h3>${p.big ? `<p class="big">${esc(p.big)}</p>` : ''}${p.steps ? `<ol>${p.steps.map((s) => `<li>${esc(s)}</li>`).join('')}</ol>` : ''}` +
      p.lines.map((t) => `<p>${esc(t)}</p>`).join('') + `<p class="fn"><a href="${BASE}${esc(p.src[1])}" target="_blank" rel="noopener">${esc(p.src[0])}</a></p></article>`).join('') + '</div>';
  }

  /* ---------- saved-result blocks, one per room that has one (both LIVE and DEMO: these are measured runs) ---------- */
  function workshop(D) {
    const k = D.kiro;
    return `<div class="m-keys"><div><b>${k.properties}</b><span>property tests (Hypothesis)</span></div><div><b>${k.bugs_found}</b><span>real bugs found</span></div>` +
      `<div><b class="m-win">${k.bugs_fixed}</b><span>fixed, ${k.xfail_left} xfail left</span></div><div><b>${k.property_files}</b><span>property test files in tests/</span></div></div>` + posters(k.posters);
  }
  const h200s = (s) => { const m = /^(\d+) \((\d+%)\)$/.exec(s); return m ? `${m[1]} H200${m[1] === '1' ? '' : 's'}, ${m[2]} busy` : s + ' H200s busy'; };
  function cost(D, h) {
    const c = D.cost, rows = c.scale[h || 'no_repeats'];
    const bar = (v, max, cls, label) => `<div class="m-bar-row"><span class="m-bl">${label}</span><span class="m-bt"><i class="${cls}" style="width:${Math.max(0.6, v / max * 100).toFixed(2)}%"></i></span><b>${usd0(v)}</b></div>`;
    const sv = (s) => {   // "-$2,889 (-611%)" -> "$2,889 a month more (+611%)", in red: a loss stays visible
      const m = /^-(\$[\d,]+) \(-([\d.]+%)\)$/.exec(s);
      return m ? `<b class="m-lose">${esc(m[1])} a month more (+${esc(m[2])})</b>` : `<b class="m-win">${esc(s.replace(/ \(/, ' a month saved ('))}</b>`;
    };
    return `<section class="m-cost" aria-label="Monthly cost chart"><div class="m-cost-h"><h3>The bill: a month of coding calls</h3>` +
      `<span class="m-seg" role="group" aria-label="Share of repeats"><button type="button" data-h="no_repeats" aria-pressed="${h !== 'repeats_30'}">no repeats</button><button type="button" data-h="repeats_30" aria-pressed="${h === 'repeats_30'}">30% repeats</button></span></div>` +
      rows.map((r) => {
        const max = Math.max(r.gpt55_only, r.cascade_gpt55, r.top763_only, r.cascade_763);
        return `<div class="m-cost-g"><h4>${r.calls_a_day.toLocaleString('en-US')} calls a day <small>${esc(h200s(r.h200s))}</small></h4>` +
          bar(r.gpt55_only, max, 'gpt', 'GPT-5.5 only') + bar(r.cascade_gpt55, max, 'lad', 'Ladder, GPT-5.5 for failures') +
          `<p class="m-sv">vs GPT-5.5: ${sv(r.saved_gpt55)}</p>` +
          bar(r.top763_only, max, 'top', '763B only') + bar(r.cascade_763, max, 'lad', 'Ladder, 763B for failures') +
          `<p class="m-sv">vs 763B: ${sv(r.saved_763)}</p></div>`;
      }).join('') +
      `<table class="m-t"><tr><th>Tier</th><th>$ per 1,000 calls</th><th>Pass</th></tr>${c.per_1k.map((r) => `<tr><td>${esc(r.tier)}</td><td>${esc(r.usd_per_1k)}</td><td>${esc(r.pass)}</td></tr>`).join('')}</table>` +
      `<p class="m-note">An idle H200 still bills ${esc(c.idle_h200_day)} a day. The 30B failed ${esc(c.pass_30b)} coding tasks; the ladder re-asks the big model for those.</p>${src(c.file)}</section>`;
  }
  function crypt(D) {
    const b = D.bank;
    return `<div class="m-keys">${D.cache.slice(0, 3).map((r) => `<div><b>${esc(r[1].split(' (')[0])}</b><span>${esc(r[0])}</span></div>`).join('')}</div>` +
      `<table class="m-t"><tr><th>Cache</th><th>Measured</th><th>File</th></tr>${D.cache.map((r) => `<tr><td>${esc(r[0])}</td><td>${esc(r[1])}</td><td><a href="${BASE}${esc(r[2])}" target="_blank" rel="noopener">${esc(r[2])}</a></td></tr>`).join('')}</table>` +
      `<h3 class="m-h3">The solved-problem bank (${esc(b.size)})</h3><table class="m-t"><tr><th>Run</th><th>Served</th><th>Hint only</th><th>Miss</th><th>Wrong served</th><th>30B calls</th><th>Big calls</th><th>Big $</th></tr>` +
      b.runs.map((r) => `<tr><td>${esc(r.name)}</td><td>${r.served} of ${r.problems}</td><td>${r.hint_only}</td><td>${r.miss}</td><td class="m-win">${r.wrong_caught}</td><td>${r.calls_30b}</td><td>${r.calls_big}</td><td>$${r.big_usd.toFixed(4)}</td></tr>`).join('') + '</table>' + src(b.file);
  }
  function tower(D) {
    const s = D.spec, x = (v) => parseFloat(v);
    const pick = (re) => s.rows.find((r) => re.test(r.run)), big = pick(/alone$/), e = pick(/EAGLE/), k4 = pick(/^Cross-box, 30B drafter, K=4$/);
    const keys = [[big, 'tok/s, the 235B alone', big && big.tok_s, ''], [e, 'same box, EAGLE-3 head', e && e.vs, 'm-win'], [k4, 'a 30B drafter on a second box, K=4', k4 && k4.vs, 'm-lose']].filter((x) => x[0]);
    return `<div class="m-keys">${keys.map(([, l, v, c]) => `<div><b class="${c}">${esc(v)}</b><span>${esc(l)}</span></div>`).join('')}</div><h3 class="m-h3">${esc(s.title)}</h3><table class="m-t"><tr><th>Run</th><th>Who drafts, who checks</th><th>tok/s</th><th>vs 235B alone</th><th>Same output</th></tr>` +
      s.rows.map((r) => `<tr><td>${esc(r.run)}</td><td>${esc(r.how)}</td><td>${esc(r.tok_s)}</td><td class="${x(r.vs) > 1.001 ? 'm-win' : x(r.vs) < 0.999 ? 'm-lose' : ''}">${esc(r.vs)}</td><td>${esc(r.same)}</td></tr>`).join('') +
      '</table>' + note(s.rows) + src(s.file);
  }
  function note(rows) {   // read off the rows above, not typed
    const e = rows.find((r) => /EAGLE/.test(r.run)), cross = rows.filter((r) => /^Cross-box/.test(r.run)), m = e && /^(\d+)\/(\d+)$/.exec(e.same);
    const out = [];
    if (e && m) out.push(`Same-box EAGLE-3 ran ${esc(e.vs)} as fast, but its output differed from the 235B alone on ${m[2] - m[1]} of ${m[2]} prompts.`);
    if (cross.length) out.push(`A drafter on a second box was slower than the 235B alone in ${cross.filter((r) => parseFloat(r.vs) < 1).length} of ${cross.length} runs.`);
    return out.length ? `<p class="m-note">${out.join(' ')}</p>` : '';
  }
  function gpus(D) {   // the cost case: what the 30B costs per 1,000 calls on each box (bench/results_company_cost.md)
    const c = D.cost, rows = c.per_1k.filter((r) => /^30B on/.test(r.tier));
    const pick = (re, cls) => { const r = rows.find((x) => re.test(x.tier)); return r ? `<div><b class="${cls}">${esc(r.usd_per_1k)}</b><span>${esc(r.tier)} · pass ${esc(r.pass)}</span></div>` : ''; };
    return `<div class="m-keys">${pick(/busy 100% of the day/, 'm-win')}${pick(/busy 10%/, '')}${pick(/tuned V100.*busy 100%/, 'm-win')}${pick(/one request at a time$/, 'm-lose')}${pick(/before tuning/, 'm-lose')}</div>` +
      `<p class="m-note">Per 1,000 coding calls. An idle H200 still bills ${esc(c.idle_h200_day)} a day, so the price per call depends on how busy it is.</p>${src(c.file)}`;
  }
  /* ---------- the two app rooms: the visitor drives the real same-question -> cache-hit demo ----------
     Same shape as the hero's self-serve lanes (site/skeleton-hero.js): a typed rewording is matched to a question
     already in the cache by a local word match (labelled a demo here, as the hero labels it), and the saved answer
     and real numbers from skeleton/RESULTS.md come back for 0 tokens. Each hit fires the top-right callouts so the
     visitor sees the cache working. No number is invented. */

  /* top-right live callouts over the game (the hero's #sk-callouts is gone once you walk in, so this makes its own). */
  function calloutHost() {
    let box = document.getElementById('m-callouts');
    if (!box) {
      box = document.createElement('div');
      box.className = 'm-callouts'; box.id = 'm-callouts';
      box.setAttribute('aria-live', 'polite'); box.setAttribute('aria-label', 'Live demo callouts');
      (document.querySelector('.m-root') || document.body).appendChild(box);
    }
    return box;
  }
  function callout(lines) {
    const box = calloutHost(), el = document.createElement('div');
    el.className = 'm-callout';
    el.innerHTML = lines.map((t, i) => `<span class="m-co-${i === 0 ? 'head' : 'sub'}">${esc(t)}</span>`).join('');
    box.appendChild(el);
    requestAnimationFrame(() => el.classList.add('in'));
    setTimeout(() => { el.classList.remove('in'); el.classList.add('out'); }, 2600);
    setTimeout(() => { el.remove(); }, 3300);
    while (box.children.length > 3) box.firstChild.remove();
  }

  const norm = (s) => (s || '').toLowerCase().replace(/[^a-z0-9_ ]+/g, ' ').replace(/\s+/g, ' ').trim();
  function bestLane(text, lanes) {
    const t = ' ' + norm(text) + ' ';
    let best = null, score0 = 0;
    for (const lane of lanes) {
      if (!lane.must.every((w) => t.includes(' ' + w))) continue;
      let sc = lane.must.length * 2;
      for (const w of lane.any) if (t.includes(norm(w))) sc += 1;
      if (sc > score0) { score0 = sc; best = lane; }
    }
    return score0 > 0 ? best : null;
  }

  /* the self-serve block: an input, example chips, and a result card that pops a callout on a cache hit. */
  function selfServe(el, cfg) {
    el.innerHTML =
      `<div class="m-try"><p class="m-try-lead">${esc(cfg.lead)}</p>` +
      `<div class="m-chips">${cfg.chips.map((c) => `<button type="button" class="m-chip" data-q="${esc(c)}">${esc(c)}</button>`).join('')}</div>` +
      `<form class="m-tryform"><input type="text" class="m-tryinput" maxlength="160" autocomplete="off" placeholder="${esc(cfg.placeholder)}" aria-label="Your reworded question"><button type="submit" class="m-tryask">Ask</button></form>` +
      `<div class="m-tryresult" hidden><div class="m-tryhead"><span class="m-trybadge"></span><span class="m-trymatch"></span></div><p class="m-tryanswer"></p><p class="m-trymeta"></p></div>` +
      `<p class="m-trynote">${esc(cfg.note)}</p></div>`;
    const form = el.querySelector('.m-tryform'), input = el.querySelector('.m-tryinput'), res = el.querySelector('.m-tryresult');
    const badge = el.querySelector('.m-trybadge'), match = el.querySelector('.m-trymatch'), ans = el.querySelector('.m-tryanswer'), meta = el.querySelector('.m-trymeta');
    function show(lane) {
      res.hidden = false;
      if (!lane) {
        badge.textContent = 'New question'; badge.className = 'm-trybadge miss';
        match.textContent = 'This goes to the model';
        ans.textContent = cfg.missText;
        meta.textContent = 'No cache hit · this one would cost a model call';
        return;
      }
      badge.textContent = 'Cache hit · 0 tokens'; badge.className = 'm-trybadge hit';
      match.textContent = lane.label;
      ans.textContent = lane.answer;
      meta.textContent = lane.kept + ' tokens kept off the big model · ~' + lane.ms + ' ms · model call avoided';
      callout(['SAME QUESTION', 'Cache hit · model call avoided', lane.kept + ' tokens kept · $0']);
    }
    const drive = (text) => show(bestLane(text, cfg.lanes));
    form.addEventListener('submit', (e) => { e.preventDefault(); const t = input.value.trim(); if (t) drive(t); });
    el.querySelectorAll('.m-chip').forEach((c) => c.addEventListener('click', () => { input.value = c.dataset.q; drive(input.value); input.focus(); }));
  }

  /* App 1: the classroom. The palindrome assignment reworded, served from the cache. Numbers: skeleton/RESULTS.md.
     Returns a render function (el) => void: it needs event listeners, so it renders into the container itself. */
  function classroom() {
    return (el) => {
      const keys = '<div class="m-keys"><div><b class="m-win">92.7%</b><span>of 150 student questions from the cache, 0 wrong</span></div>' +
        '<div><b>162 ms</b><span>a cache hit (median); a model answer took 1,412 ms</span></div>' +
        '<div><b>$0.0007</b><span>spent on 150 questions, vs ~$0.0263 all-763B</span></div></div>';
      el.innerHTML = keys + '<div class="m-selfserve"></div>';
      selfServe(el.querySelector('.m-selfserve'), {
        lead: 'Reword the palindrome assignment in your own words. The first student paid a model; you get the checked answer back for free.',
        placeholder: 'e.g. can you write is_palindrome for me?',
        chips: ['Write is_palindrome(s) for assignment 3', 'code a palindrome checker please', 'how do I check if a string is a palindrome?'],
        missText: 'That is not one of the assignments already in the cache, so the classroom would send it to the model and cache the checked answer for next time. Try a rewording of the palindrome assignment.',
        note: 'Demo match on this page: the palindrome assignment is already in the cache, so your reworded ask is recognized and served from the saved answer. The live app uses the real embedder + router and runs the tests before caching. Numbers are from skeleton/RESULTS.md; nothing is faked.',
        lanes: [{
          label: 'Student assignment · same task', kept: 115, ms: 162,
          must: ['palindrome'], any: ['is_palindrome', 'assignment', 'write', 'code', 'function', 'checker', 'check', 'string'],
          answer: 'Here is is_palindrome(s): strip non-letters, lowercase, and compare the string to its reverse — return s2 == s2[::-1]. The checked solution passes the assignment tests (" A man, a plan, a canal: Panama ", empty string).',
        }],
      });
    };
  }

  /* App 2: the help desk. A support or architecture question reworded, served from the cache. Same core as App 1. */
  function helpdesk() {
    return (el) => {
      const keys = '<div class="m-keys"><div><b class="m-win">86.0%</b><span>of 200 support tickets from the cache, 0 wrong</span></div>' +
        '<div><b>113 ms</b><span>a cache hit (median); a model answer took 996 ms</span></div>' +
        '<div><b>1,208 → 373</b><span>model tokens per ticket, from 30 to 200 tickets</span></div></div>';
      el.innerHTML = keys + '<div class="m-selfserve"></div>';
      selfServe(el.querySelector('.m-selfserve'), {
        lead: 'Reword a support question or ask how this system is built. The first customer paid; you are answered from storage.',
        placeholder: 'e.g. how do I get my money back?  or  how is this built?',
        chips: ['How do I get a refund?', 'how do I reset my password?', 'how is the whole system built?'],
        missText: 'That is not one of the tickets already in the cache, so the help desk would send it to the model and cache the checked answer for next time. Try a rewording of a refund, a password reset, or the system architecture.',
        note: 'Demo match on this page: these questions are already in the cache, so your reworded ask is recognized and served from the saved answer. The live app uses the real embedder + router with a knowledge-base check. Numbers are from skeleton/RESULTS.md; nothing is faked.',
        lanes: [
          {
            label: 'Help desk · refund policy', kept: 230, ms: 113,
            must: [], any: ['refund', 'money back', 'return', 'get my money'],
            answer: 'Open Orders, pick the order and click Return or refund. Unused items can be returned within 30 days of delivery. Refunds go back to the original payment method within 5 to 7 business days after the item reaches the warehouse.',
          },
          {
            label: 'Help desk · password reset', kept: 180, ms: 113,
            must: ['password'], any: ['reset', 'forgot', 'change', 'sign in', 'login'],
            answer: 'Go to the sign-in page and click Forgot password. Enter your account email. Open the reset link we email you within 15 minutes and choose a new password. The link works for 24 hours.',
          },
          {
            label: 'Help desk · same architecture FAQ', kept: 835, ms: 120,
            must: [], any: ['architect', 'system', 'built', 'build', 'design', 'set up', 'setup', 'work', 'structure', 'how does', 'walk me', 'core'],
            answer: 'Skeleton Crew is one class, Assistant(config).ask(prompt, context). Every question goes first to the free rules + knowledge-base lookup and the shared answer cache; only a miss calls the 30B, and only what it cannot do reaches the 763B. The help desk adds just two hooks, knowledge() and verify(), so it shares one core and one cache with the classroom.',
          },
        ],
      });
    };
  }

  /* A DATA entry is EITHER a string builder D -> html (the measured rooms) or an "interactive" marker whose builder
     returns a render function el -> void (the app rooms, which need live listeners). INTERACTIVE lists the latter. */
  const DATA = { workshop, ledger: (D) => cost(D), crypt, tower, gpus, classroom, helpdesk };
  const INTERACTIVE = new Set(['classroom', 'helpdesk']);

  function room(pb, d, opts) {
    const r = (window.ROOMS || []).find((x) => x.id === d.id);
    const view = DASH[d.id], demo = /[?&]demo=1\b/.test(location.search) ? '&demo=1' : '';
    pb.innerHTML = `<p class="m-lead">${esc(r ? r.say.join(' ') : '')}</p>` + (DATA[d.id] ? '<div class="m-data"><p class="m-loading">Reading the saved results…</p></div>' : '') +
      (view ? `<iframe class="m-dash" title="${esc(d.title)}: dashboard" src="${opts.site || ''}dashboard/halloween.html?view=${view}&embed=1${demo}"></iframe>` : '') + posters(r && r.posters);
    if (!DATA[d.id]) return;
    const el = pb.querySelector('.m-data');
    if (INTERACTIVE.has(d.id)) { DATA[d.id]()(el); return; }   // numbers are literals; no demo.json needed
    if (!window.ChimeraMode) return;
    window.ChimeraMode.demo().then((D) => {
      el.innerHTML = DATA[d.id](D);
      el.addEventListener('click', (e) => { const b = e.target.closest('[data-h]'); if (b) el.innerHTML = cost(D, b.dataset.h); });
    }).catch(() => { el.innerHTML = '<p class="m-err">The saved results (demo.json) could not be read. The posters below still hold every number.</p>'; });
  }

  function chat(pb) {
    pb.classList.add('m-chat');
    pb.innerHTML = '<div class="m-chathead"><i class="m-portrait" aria-hidden="true"></i><div><b>Count Cuspid</b><span>Ask me anything. Watch the ladder light up: the cache first, then our own 30B, then the 763B, with the time and tokens of each step.</span></div></div><div class="m-chatbox"></div>';
    return window.CastleChat.mount(pb.lastChild, {
      endpoint: '/api/chat', health: '/api/health', placeholder: 'Ask the Count',
      greeting: 'Good evening. Ask me anything. Your question goes through the real ladder: the Supabase cache, then our own 30B, then the Crusoe 763B. You will see each step it takes. Press "Ask twice" to watch the cache answer the second time.',
    });
  }

  /* ---------- the architecture, shown in the Great Hall: one shared core, many apps, with connecting lines ----------
     The "baffle them: how much runs on one core" read. Each node links to its real folder on dev (verify it). Paths
     were checked to exist on dev. Hit rates are the real ones from skeleton/RESULTS.md. target=_blank rel=noopener. */
  const TREE = 'https://github.com/manvendersingh21/tremor-core/tree/dev/';
  function arch(host) {
    const node = (cls, href, tag, name, sub) =>
      `<a class="a-node ${cls}" href="${TREE}${esc(href)}" target="_blank" rel="noopener noreferrer"><span class="a-tag">${esc(tag)}</span><span class="a-name">${esc(name)}</span><span class="a-sub">${esc(sub)}</span></a>`;
    host.innerHTML =
      '<h3>One core, many apps</h3>' +
      '<p class="a-lead">All of these are the <b>same</b> core: the free rules, the knowledge-base lookup, the paraphrase cache and the test gate. Each app adds only two hooks, <code>knowledge()</code> and <code>verify()</code>. Open any folder to check it in the repo.</p>' +
      '<div class="a-tree">' +
      node('core', 'skeleton/core', 'Shared core', 'skeleton/core', 'rules · KB lookup · paraphrase cache · test gate') +
      '<div class="a-branch" aria-hidden="true"><span></span><span></span><span></span></div>' +
      '<div class="a-apps">' +
      node('app', 'skeleton/apps/coder', 'App 1', 'Coder', 'a classroom · 92.7% from cache') +
      node('app', 'skeleton/apps/helpdesk', 'App 2', 'Help Desk', 'support · 86% from cache') +
      node('app', 'skeleton/apps/store', 'Bonus', 'Store', 'a shopper · 86% from cache') +
      '</div></div>' +
      '<p class="a-foot">0 wrong cache answers in every app (skeleton/RESULTS.md).</p>';
  }

  /* ---------- the help desk in the Great Hall: App Two answering about its OWN home (the castle + the project) ----------
     A visitor asks "where is the coder app?", "how does the cache work?", "what is speculative decoding?", "how is this
     built?". Same self-serve shape and honesty label as the hero lanes and the app rooms: a reworded question is matched
     to a knowledge-base entry (site/game/castle-kb.json) by a local word match (a demo on the static page); on `make web`
     the live help-desk path answers. Grounded in castle-kb.json, skeleton/README.md and skeleton/RESULTS.md. 0 tokens on a hit. */
  function deskPanel(pb, opts) {
    const site = (opts && opts.site) || '';
    pb.classList.add('m-deskpanel');
    pb.innerHTML = '<div class="m-chathead"><i class="m-portrait" aria-hidden="true"></i><div><b>The help desk</b>'
      + '<span>App Two, at home in the castle. Ask about the castle or the project: where an app is, how the cache works, '
      + 'what speculative decoding is, how this is built. A reworded question you have asked before comes back from the cache for 0 tokens.</span></div></div>'
      + '<div class="m-keys"><div><b class="m-win">86.0%</b><span>of 200 support tickets from the cache, 0 wrong (skeleton/RESULTS.md)</span></div>'
      + '<div><b>113 ms</b><span>a cache hit (median); a model answer took 996 ms</span></div></div>'
      + '<div class="m-selfserve"><p class="m-loading">Reading the castle knowledge base…</p></div>';
    const el = pb.querySelector('.m-selfserve');
    fetch(site + 'game/castle-kb.json', { cache: 'no-store' }).then((r) => r.json()).then((kb) => {
      selfServe(el, { lead: kb.lead, placeholder: kb.placeholder, chips: kb.chips, missText: kb.missText, note: kb.note2, lanes: kb.lanes });
    }).catch(() => { el.innerHTML = '<p class="m-err">The castle knowledge base (game/castle-kb.json) could not be read.</p>'; });
  }

  window.MoviePanels = { room, chat, arch, callout, helpdesk: deskPanel };
})();
