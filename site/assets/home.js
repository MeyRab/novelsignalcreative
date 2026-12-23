// Opening scene: loose dots (the noise) gather into a picture for each question.
// Pictures are flat shapes on a 400 x 400 grid: [colour, SVG path].
{
  const disc = (x, y, r) => `M${x - r} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0z`;
  const pictures = [
    [ // price tag
      ['#1b1508', 'M200 10l130 100v250q0 26-26 26H96q-26 0-26-26V110z'],
      ['#ffffff', 'M200 34l112 86v236q0 12-12 12H100q-12 0-12-12V120z'],
      ['#ffd21f', disc(200, 92, 19)],
      ['#d92b1f', disc(146, 192, 36) + disc(254, 300, 36) + 'M256 158l26 16-138 160-26-16z'],
      ['#ffffff', disc(146, 192, 14) + disc(254, 300, 14)]
    ],
    [ // sailing boat, sun and sea
      ['#ffe08a', disc(326, 72, 46)],
      ['#ffffff', 'M206 22q130 110 118 234H206z'],
      ['#f2714e', 'M184 66Q92 150 82 256h102z'],
      ['#06434b', 'M190 14h11v262h-11z'],
      ['#c9773f', 'M42 274h316q-22 66-84 66H128q-58 0-86-66z'],
      ['#8a4b2a', 'M66 312h268q-22 28-60 28H128q-38 0-62-28z'],
      ['#7fd8d6', 'M0 356q34-24 67 0t67 0 67 0 67 0 67 0 65 0v24q-34 24-67 0t-67 0-67 0-67 0-67 0-64 0z']
    ],
    [ // house, tree and path
      ['#7fb069', disc(338, 158, 58) + disc(316, 212, 44) + disc(360, 214, 40)],
      ['#a8683f', 'M330 236h18v100h-18z'],
      ['#fffaf0', 'M58 176h222v160H58z'],
      ['#ffb48a', 'M20 184L169 54l149 130z'],
      ['#c4502f', 'M142 236h54v100h-54z'],
      ['#ffd21f', 'M80 212h40v44H80zM218 212h40v44h-40z'],
      ['#7fb069', 'M0 336h400v20H0z'],
      ['#f4dcb4', 'M142 336h54l50 60H92z']
    ]
  ];
  const top = document.getElementById('top'), canvas = top.querySelector('canvas'), ctx = canvas.getContext('2d');
  const asks = [...top.querySelectorAll('.asks button')], pause = document.getElementById('pause');
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const NOISE = 1100, HOLD = 6400;
  let W, H, size, step, targets, dots = [], scene = 0, start = 0, last = 0, playing = !calm.matches, seen = true, raf = 0;
  let mx = -999, my = -999;

  const sample = shapes => {
    const c = document.createElement('canvas'), n = 400;
    c.width = c.height = n;
    const g = c.getContext('2d', { willReadFrequently: true });
    for (const [colour, d] of shapes) { g.fillStyle = colour; g.fill(new Path2D(d)); }
    const px = g.getImageData(0, 0, n, n).data, out = [], s = 400 / 66;
    for (let row = 0, y = s / 2; y < n; y += s * .87, row++)
      for (let x = row % 2 ? s : s / 2; x < n; x += s) {
        const i = ((y | 0) * n + (x | 0)) * 4;
        if (px[i + 3] > 128) out.push([x / n, y / n, `rgb(${px[i]},${px[i + 1]},${px[i + 2]})`]);
      }
    return out.sort(() => Math.random() - .5);
  };
  const clouds = pictures.map(sample), count = Math.max(...clouds.map(c => c.length));

  const layout = () => {
    const dpr = Math.min(devicePixelRatio || 1, 2), narrow = innerWidth <= 760;
    W = top.clientWidth; H = top.clientHeight;
    canvas.width = W * dpr; canvas.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    size = narrow ? Math.min(W * .84, H * .42) : Math.min(W * .44, H * .8);
    step = size / 66;
    const ox = narrow ? (W - size) / 2 : W * .74 - size / 2, oy = narrow ? H - size - 18 : (H - size) / 2 + 14;
    targets = clouds.map(c => Array.from({ length: count }, (_, i) => {
      const p = c[i % c.length];
      return [ox + p[0] * size, oy + p[1] * size, p[2]];
    }));
    const nx = narrow ? 0 : W * .5, ny = narrow ? H * .56 : 0;
    for (let i = 0; i < count; i++) {
      const d = dots[i] || (dots[i] = { a: Math.random() * 6.28, v: .5 + Math.random(), d: Math.random() * 700, vx: 0, vy: 0, c: '#fff' });
      d.nx = nx + Math.random() * (W - nx); d.ny = ny + Math.random() * (H - ny);
      if (d.x === undefined) { d.x = d.nx; d.y = d.ny; }
    }
    if (!playing) settle();
  };
  const settle = () => { dots.forEach((d, i) => { [d.x, d.y, d.c] = targets[scene][i]; d.vx = d.vy = 0; }); draw(); };
  const draw = () => {
    ctx.clearRect(0, 0, W, H);
    const groups = new Map();
    for (const d of dots) (groups.get(d.c) || groups.set(d.c, []).get(d.c)).push(d);
    const r = step * .47;
    for (const [c, g] of groups) {
      ctx.fillStyle = c; ctx.beginPath();
      for (const d of g) { ctx.moveTo(d.x + r, d.y); ctx.arc(d.x, d.y, r, 0, 6.29); }
      ctx.fill();
    }
  };
  const show = (i, now) => {
    scene = i; start = now;
    asks.forEach((b, k) => b.setAttribute('aria-pressed', k === i));
    top.dataset.s = i;
  };
  const frame = now => {
    raf = 0;
    if (!playing || !seen || document.hidden) return;
    const f = Math.min((now - last) / 16.7, 2.5); last = now;
    if (now - start > HOLD) show((scene + 1) % 3, now);
    const age = now - start;
    dots.forEach((d, i) => {
      const t = targets[scene][i], formed = age > NOISE + d.d;
      let tx, ty, k, damp;
      if (formed) { tx = t[0]; ty = t[1] + Math.sin(now / 700 + t[0] / 60) * 2.5; k = .035; damp = .8; d.c = t[2]; }
      else { d.a += .02 * d.v * f; tx = d.nx + Math.cos(d.a) * 70; ty = d.ny + Math.sin(d.a * 1.3) * 70; k = .012; damp = .9; }
      d.vx += (tx - d.x) * k * f; d.vy += (ty - d.y) * k * f;
      const dx = d.x - mx, dy = d.y - my, q = dx * dx + dy * dy;
      if (q < 8100) { const e = Math.sqrt(q) || 1, p = (90 - e) / 90 * 2.6 * f; d.vx += dx / e * p; d.vy += dy / e * p; }
      const m = Math.pow(damp, f);
      d.vx *= m; d.vy *= m; d.x += d.vx * f; d.y += d.vy * f;
    });
    draw(); raf = requestAnimationFrame(frame);
  };
  const go = () => { if (!raf && playing && seen && !document.hidden) { const n = performance.now(); start += n - last; last = n; raf = requestAnimationFrame(frame); } };
  const setPlaying = on => {
    playing = on; pause.textContent = on ? 'Pause motion' : 'Play motion';
    document.body.classList.toggle('still', !on);
    if (on) go(); else settle();
  };
  asks.forEach((b, i) => b.addEventListener('click', () => { show(i, performance.now()); if (!playing) settle(); }));
  pause.addEventListener('click', () => setPlaying(!playing));
  top.addEventListener('pointermove', e => { const r = canvas.getBoundingClientRect(); mx = e.clientX - r.left; my = e.clientY - r.top; });
  top.addEventListener('pointerleave', () => { mx = my = -999; });
  document.addEventListener('visibilitychange', go);
  new IntersectionObserver(e => { seen = e[e.length - 1].isIntersecting; go(); }).observe(top);
  layout();
  new ResizeObserver(layout).observe(top);
  start = last = performance.now();
  show(0, start);
  setPlaying(playing);
}
