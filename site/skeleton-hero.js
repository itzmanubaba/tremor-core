/* Skeleton Crew hero: the first view. Animates the Capital-of-France cache miss -> paraphrase hit using the real
   saved trace in demo.json (chat.examples[0]). Animation runs on a loop, always on. The two buttons dismiss the
   hero so the castle (already loaded behind it) takes over. One page, one URL. */
(() => {
  const hero = document.getElementById('sk-hero');
  if (!hero) return;
  const $ = (id) => document.getElementById(id);

  function dismiss(go) {
    hero.hidden = true;
    if (go) location.hash = go; // #hall (the rooms / Great Hall) in the no-JS fallback
    const gl = document.querySelector('.m-gl') || document.getElementById('stage');
    if (gl && gl.focus) try { gl.focus(); } catch (e) { /* ignore */ }
  }
  $('sk-enter').addEventListener('click', () => dismiss(''));   // let the castle game (if any) run
  $('sk-skip').addEventListener('click', () => dismiss('#hall'));

  // numbers from the saved France trace; fall back to the known demo values if demo.json is unavailable.
  const data = { answer: 'The capital of France is Paris.', saved: 1.043e-5, keptTokens: 14 };

  fetch('demo.json').then((r) => r.ok ? r.json() : null).then((d) => {
    const ex = d && d.chat && d.chat.examples && d.chat.examples[0];
    if (ex) {
      data.answer = ex.answer || data.answer;
      const fin = (ex.repeat || []).find((s) => s[0] === 'final');
      if (fin) { data.saved = fin[1].dollars_saved ?? data.saved; data.keptTokens = fin[1].tokens_kept_off_big ?? data.keptTokens; }
    }
  }).catch(() => {}).finally(run);

  const usd = (x) => '$' + Number(x).toFixed(6);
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
      () => { $('sk-a1').textContent = data.answer + '  ·  teacher paid'; $('sk-rate').textContent = '0%'; },
      () => { $('sk-s2').classList.add('on', 'hit'); },
      () => {
        $('sk-a2').textContent = data.answer + '  ·  ' + data.keptTokens + ' tokens kept off the big model';
        $('sk-rate').textContent = '50%';           // 1 hit of 2 asks
        $('sk-saved').textContent = usd(data.saved);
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
})();
