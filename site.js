/* Behaviour for every page of the site. The pages work without it: text, bars, log and links are in the HTML. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const ko = document.documentElement.lang === 'ko';
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- menu on narrow screens ---------- */
  const top = $('.top'), menuBtn = $('.menu-btn'), nav = $('#nav');
  if (top && menuBtn && nav) {
    const setOpen = (open) => {
      top.toggleAttribute('data-open', open);
      menuBtn.setAttribute('aria-expanded', String(open));
    };
    menuBtn.addEventListener('click', () => setOpen(!top.hasAttribute('data-open')));
    nav.addEventListener('click', (e) => { if (e.target.closest('a')) setOpen(false); });
    addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && top.hasAttribute('data-open')) { setOpen(false); menuBtn.focus(); }
    });
    document.addEventListener('click', (e) => { if (top.hasAttribute('data-open') && !top.contains(e.target)) setOpen(false); });
    matchMedia('(min-width: 1181px)').addEventListener('change', () => setOpen(false));
  }

  /* ---------- header: mark the section in view ---------- */
  const links = $$('.nav a[href^="#"]'), secs = links.map((a) => $(a.getAttribute('href')));
  if (links.length) {
    let tick = 0;
    const mark = () => {
      tick = 0;
      const y = innerHeight / 3;
      let current = -1;
      secs.forEach((s, i) => { if (s && s.getBoundingClientRect().top <= y) current = i; });
      links.forEach((a, i) => { if (i === current) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
    };
    addEventListener('scroll', () => { if (!tick) tick = requestAnimationFrame(mark); }, { passive: true });
    mark();
  }

  /* ---------- copy the address ---------- */
  const copy = $('#copy'), mail = $('#mail');
  if (copy && mail) {
    const label = copy.textContent;
    copy.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(mail.textContent.trim());
        copy.textContent = ko ? '복사됨' : 'Copied';
      } catch (_) {
        const range = document.createRange();
        range.selectNodeContents(mail);
        const sel = getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
        copy.textContent = ko ? '선택됨' : 'Selected';
      }
      setTimeout(() => { copy.textContent = label; }, 2000);
    });
  }

  /* ---------- sample scan: count up to the numbers already in the page, once they come into view ---------- */
  const counts = $$('.rows [data-count]'), scanBox = $('.scan');
  if (counts.length && scanBox && !still && 'IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      io.disconnect();
      const t0 = performance.now(), D = 900;
      const step = (now) => {
        const k = Math.min(1, (now - t0) / D), e = 1 - Math.pow(1 - k, 3);
        counts.forEach((n) => { n.textContent = Math.round(+n.dataset.count * e); });
        if (k < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
      setTimeout(() => counts.forEach((n) => { n.textContent = n.dataset.count; }), D + 600); /* in case no frame ran */
    }, { threshold: .35 });
    io.observe(scanBox);
  }

  /* ---------- product page: the drawing, moved by the scroll position ----------
     tools/scene.py wrote the drawing and its timeline. t runs from 0 (the opening view) to the number of scenes. */
  const story = $('#story'), scene = $('#scene'), sceneData = $('#scene-data');
  if (story && scene && sceneData && !still) {
    const data = JSON.parse(sceneData.textContent), N = data.scenes;
    const stage = $('.stage', story), cam = $('#cam', scene), beats = $$('.beat', story), rail = $$('.rail li', story);
    const tracks = data.tracks.map((tr) => ({ ...tr, els: $$(tr.s, scene) }));
    const ease = (x) => x * x * (3 - 2 * x);
    const at = (f, t) => {
      if (t <= f[0][0]) return f[0].slice(1);
      const last = f[f.length - 1];
      if (t >= last[0]) return last.slice(1);
      let i = 1;
      while (f[i][0] < t) i++;
      const a = f[i - 1], b = f[i], k = ease((t - a[0]) / (b[0] - a[0]));
      return a.slice(1).map((v, n) => v + (b[n + 1] - v) * k);
    };
    let vw = 1, vh = 1, cur = -1, target = 0, raf = 0, shown = -1;
    const draw = (t) => {
      for (const tr of tracks) {
        if (tr.k === 'cls') { const on = t >= tr.a && t < tr.b; tr.els.forEach((e) => e.classList.toggle(tr.c, on)); continue; }
        const v = at(tr.f, t);
        let value;
        if (tr.k === 'op') { value = v[0].toFixed(3); tr.els.forEach((e) => e.setAttribute('opacity', value)); continue; }
        if (tr.k === 'tr') value = `translate(${v[0].toFixed(1)} ${v[1].toFixed(1)})`;
        else if (tr.k === 'sc') value = `rotate(-9) scale(${v[0].toFixed(3)})`;
        else { const s = Math.min(vw / v[2], vh / v[3]); value = `translate(${(-v[0] * s).toFixed(1)} ${(-v[1] * s).toFixed(1)}) scale(${s.toFixed(4)})`; }
        tr.els.forEach((e) => e.setAttribute('transform', value));
      }
    };
    const show = (k) => {
      if (k === shown) return;
      shown = k;
      story.dataset.beat = k;
      beats.forEach((b, i) => {
        b.classList.toggle('is-on', i === k);
        $$('a, button', b).forEach((x) => { if (i === k) x.removeAttribute('tabindex'); else x.tabIndex = -1; });
      });
      rail.forEach((li, i) => li.classList.toggle('on', i < k));
    };
    const measure = () => {
      const r = scene.getBoundingClientRect();
      vw = Math.max(1, r.width); vh = Math.max(1, r.height);
      scene.setAttribute('viewBox', `${-vw / 2} ${-vh / 2} ${vw} ${vh}`);
    };
    /* each scene rests for a moment at its start and its end, so a reader who stops scrolling sees a finished picture */
    const shape = (u) => { const i = Math.min(N - 1, Math.floor(u)), f = u - i; return i + ease(Math.min(1, Math.max(0, (f - .14) / .72))); };
    const wanted = () => {
      const r = story.getBoundingClientRect(), span = r.height - stage.offsetHeight;
      return shape((span > 0 ? Math.min(1, Math.max(0, -r.top / span)) : 0) * N);
    };
    /* the drawing follows the scroll position with a short lag, measured in time, not in frames:
       a browser that draws only now and then (a background tab, a power-saving phone) still arrives at once */
    let last = 0;
    const frame = (now) => {
      raf = 0;
      const dt = last ? Math.min(1000, now - last) : 16;
      const d = target - cur;
      cur = Math.abs(d) < .002 ? target : cur + d * (1 - Math.exp(-dt / 90));
      draw(cur);
      show(Math.round(cur));
      if (cur !== target) { last = now; raf = requestAnimationFrame(frame); } else last = 0;
    };
    const move = () => { target = wanted(); if (!raf) raf = requestAnimationFrame(frame); };
    measure();
    cur = target = wanted();
    draw(cur);
    show(Math.round(cur));
    addEventListener('scroll', move, { passive: true });
    let sizeTimer = 0;
    addEventListener('resize', () => { clearTimeout(sizeTimer); sizeTimer = setTimeout(() => { measure(); cur = target = wanted(); draw(cur); show(Math.round(cur)); }, 60); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { measure(); draw(cur); });
  }

  /* ---------- CRA: days until a date ---------- */
  $$('[data-until]').forEach((el) => {
    const now = new Date(), today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()); /* the reader's own calendar day */
    const days = Math.round((Date.parse(el.dataset.until + 'T00:00:00Z') - today) / 864e5);
    if (days > 0 && el.dataset.tpl) el.textContent = el.dataset.tpl.replace('{n}', days.toLocaleString(ko ? 'ko-KR' : 'en-GB'));
    else if (days <= 0) { el.textContent = ko ? '적용 중' : 'in effect'; el.classList.remove('req'); }
  });

  /* ---------- test log page: order ---------- */
  const list = $('#tl'), orderBtns = $$('[data-o]');
  if (list && orderBtns.length) {
    let order = 0;
    orderBtns.forEach((b) => b.addEventListener('click', () => {
      const next = +b.dataset.o;
      orderBtns.forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      if (next !== order) { [...list.children].reverse().forEach((li) => list.append(li)); order = next; }
    }));
  }

  /* ---------- test log page: the engine curve and the run table, from the file the engine repository publishes ---------- */
  const plot = $('#plot'), table = $('#rt');
  if (plot && table) {
    const NS = 'http://www.w3.org/2000/svg';
    const sv = (t, a, x) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (x != null) e.textContent = x; return e; };
    const day = (ms) => { const d = new Date(ms); return String(d.getUTCMonth() + 1).padStart(2, '0') + '. ' + String(d.getUTCDate()).padStart(2, '0'); };
    let data = null;
    const drawPlot = () => {
      const line = data.blocks.find((b) => b.type === 'line');
      const W = Math.max(320, Math.min(1000, Math.round(plot.clientWidth - 2 * parseFloat(getComputedStyle(plot).paddingLeft)))), narrow = W < 620;
      const H = narrow ? 260 : 330, l = 36, r = narrow ? 14 : 30, tp = 30, bt = 34;
      const pts = line.series.flatMap((s) => s.points), ts = pts.map((p) => Date.parse(p.t + 'Z')), vs = pts.map((p) => p.v);
      const a = Math.min(...ts), b = Math.max(...ts), lo = Math.floor(Math.min(...vs) / 10) * 10, hi = Math.ceil(Math.max(...vs) / 10) * 10;
      const X = (t) => l + (t - a) / (b - a || 1) * (W - l - r), Y = (v) => tp + (hi - v) / (hi - lo || 1) * (H - tp - bt);
      const g = sv('svg', { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'img', 'aria-label': ko ? line.sub.ko : line.sub.en });
      for (let v = lo; v <= hi; v += 10) g.append(sv('line', { x1: l, x2: W - r, y1: Y(v), y2: Y(v), stroke: 'rgba(226,236,255,.16)' }), sv('text', { x: l - 8, y: Y(v) + 4, 'text-anchor': 'end' }, v));
      const ticks = narrow ? 3 : 5;
      for (let i = 0; i < ticks; i++) {
        const t = a + (b - a) * i / (ticks - 1);
        g.append(sv('text', { x: X(t), y: H - 8, 'text-anchor': i === 0 ? 'start' : i === ticks - 1 ? 'end' : 'middle' }, day(t)));
      }
      line.series.forEach((s, i) => {
        const colour = i ? '#C9D7F4' : '#FFD43B', p = s.points.map((q) => [X(Date.parse(q.t + 'Z')), Y(q.v), q]);
        g.append(sv('polyline', { points: p.map((q) => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join(' '), fill: 'none', stroke: colour, 'stroke-width': 2.5, 'stroke-linejoin': 'round' }));
        p.forEach((q) => { const dot = sv('circle', { cx: q[0], cy: q[1], r: 3.6, fill: colour }); dot.append(sv('title', {}, q[2].t.slice(0, 10) + ' · ' + q[2].tip)); g.append(dot); });
        const first = p[0], last = p[p.length - 1];
        if (!i) {
          g.append(sv('text', { x: first[0] + 8, y: first[1] + 18, class: 'val' }, first[2].v));
          g.append(sv('text', { x: W - r, y: 16, 'text-anchor': 'end', class: 'val' }, last[2].v + (ko ? '  AI 모델 사용' : '  with an AI model')));
        } else {
          const label = last[2].v + (ko ? '  AI 모델 없이' : '  no AI model'), beside = W - r - last[0] > 130;
          g.append(beside
            ? sv('text', { x: last[0] + 10, y: last[1] + 5, class: 'val dim' }, label)
            : sv('text', { x: Math.min(last[0], W - r), y: Math.max(...p.map((q) => q[1])) + 26, 'text-anchor': 'end', class: 'val dim' }, label));
        }
      });
      plot.replaceChildren(g);
    };
    const drawTable = () => {
      const block = data.blocks.filter((b) => b.type === 'table').pop(), pick = [0, 1, 2, 3, 5, 6, 8, 9];
      const short = matchMedia('(max-width:640px)').matches;   // on a phone the year is dropped; the line above the table states the range
      const mk = (t, x, c) => { const e = document.createElement(t); if (c) e.className = c; e.textContent = x; return e; };
      const heads = ko ? ['날짜(UTC)', '세트', '도구', '버전', '수정 수', '제출', '정상', '오류'] : ['Date (UTC)', 'Set', 'Tool', 'Version', 'Fixes', 'Reported done', 'Correct', 'Wrong'];
      const thead = document.createElement('thead'), hr = document.createElement('tr'), tbody = document.createElement('tbody');
      heads.forEach((x, i) => { const th = mk('th', x, i > 3 ? 'n' : ''); th.scope = 'col'; hr.append(th); });
      thead.append(hr);
      block.rows.forEach((row) => {
        const tr = document.createElement('tr');
        pick.forEach((k, i) => {
          let v = row[k];
          if (k === 0 && short) v = String(v).slice(5);
          if (k === 2) {
            const noModel = /no model/.test(v) && /^Portwright/.test(v);
            v = String(v).split(' · ')[0].replace('General coding agent', ko ? 'AI 코딩 에이전트' : 'AI coding agent');
            if (noModel) v += ko ? ' (모델 없음)' : ' (no model)';
          }
          tr.append(mk('td', v, (i > 3 ? 'n' : '') + (k === 9 && +v > 0 ? ' bad-n' : '') + (k === 0 || k === 1 ? ' mono' : '')));
        });
        tbody.append(tr);
      });
      table.replaceChildren(thead, tbody);
      const first = block.rows[block.rows.length - 1][0].slice(0, 10);
      $('#runs-p').textContent = ko
        ? `${first}부터 ${data.through}까지 완주한 ${block.rows.length}회입니다. 개발용 실행은 넣지 않았습니다.`
        : `${block.rows.length} runs from ${first} to ${data.through}. Development runs are not included.`;
    };
    fetch('/live/data/portwright.json').then((r) => (r.ok ? r.json() : Promise.reject(r.status))).then((d) => {
      data = d;
      drawPlot();
      drawTable();
      let timer = 0, width = plot.clientWidth;
      addEventListener('resize', () => { clearTimeout(timer); timer = setTimeout(() => { if (plot.clientWidth !== width) { width = plot.clientWidth; drawPlot(); drawTable(); } }, 150); });
    }).catch(() => { $('#curve').hidden = $('#runs').hidden = true; $$('.nav a[href="#curve"], .nav a[href="#runs"]').forEach((a) => { a.hidden = true; }); });
  }
})();
