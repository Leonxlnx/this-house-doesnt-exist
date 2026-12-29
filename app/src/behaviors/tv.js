// Television: {"behavior":"tv","group":"<light group>"} on the root, a mesh with a screen material (part "screen"), a small lamp (part "standby").
// Four channels are drawn here on a canvas while somebody watches: the coast, a cooking show and the weather out of real photographs (screen_photos.js), a football match painted. The remote
// (remote.js) calls key(part); a click on the TV is its power button. The light group follows the brightness of the picture.
import { filmed, lay, photo } from './screen_photos.js';
const W = 960, H = 540, TAU = Math.PI * 2, FONT = 'Inter, "Helvetica Neue", Arial, sans-serif';
const STRENGTH = 0.2;                        // emission of a white pixel, scene units: one is about 2500 nits, a television has 300 to 500
const BOOT = [0.35, 1.5], VOLUMES = 20, GLOW = 0.1;                                // seconds: logo on, picture on; steps of the volume; the light changes 10 times a second
const { sin, cos, floor, min, max, abs, PI } = Math;
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x), mix = (a, b, t) => a + (b - a) * t, smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); }, frac = (x) => x - floor(x);
const rng = (s) => () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const layer = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c.getContext('2d'); };

/** Fractal noise 0..1 that repeats at the borders, as an array of w * h. fx, fy: cells of the first octave. */
function fbm(w, h, fx, fy, octaves, seed) {
  const out = new Float32Array(w * h), r = rng(seed); let amp = 0.5, sum = 0;
  for (let o = 0; o < octaves; o++, fx *= 2, fy *= 2, amp *= 0.5) {
    const g = new Float32Array(fx * fy); for (let i = 0; i < g.length; i++) g[i] = r(); sum += amp;
    for (let y = 0, i = 0; y < h; y++) {
      const v = (y / h) * fy, j = floor(v), b = v - j, tb = b * b * (3 - 2 * b), r0 = (j % fy) * fx, r1 = ((j + 1) % fy) * fx;
      for (let x = 0; x < w; x++, i++) { const u = (x / w) * fx, k = floor(u), a = u - k, ta = a * a * (3 - 2 * a), k0 = k % fx, k1 = (k + 1) % fx; out[i] += amp * mix(mix(g[r0 + k0], g[r0 + k1], ta), mix(g[r1 + k0], g[r1 + k1], ta), tb); }
    }
  }
  for (let i = 0; i < out.length; i++) out[i] /= sum; return out;
}
const px = [0, 0, 0, 255];
/** Paints a layer pixel by pixel. f(x, y, i) writes r, g, b, a into px. */
function paint(w, h, f) { const c = layer(w, h), d = c.createImageData(w, h); for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) { px[3] = 255; f(x, y, i); d.data.set(px, i * 4); } c.putImageData(d, 0, 0); return c.canvas; }
const tone = (a, b, t) => { for (let i = 0; i < 3; i++) px[i] = mix(a[i], b[i], t); };
const box = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); c.fill(); };
const text = (c, s, x, y, size, color = '#fff', weight = 500, align = 'left') => { c.font = `${weight} ${size}px ${FONT}`; c.fillStyle = color; c.textAlign = align; c.textBaseline = 'middle'; c.fillText(s, x, y); };

// ------------------------------------------------------------------ 1: the sea, for hours
function coast() {
  const hor = 214, shore = 408, S = 512, cloud = fbm(1024, 210, 5, 3, 5, 3), rock = fbm(1400, 150, 20, 5, 5, 8), ridge = fbm(1400, 1, 6, 1, 5, 21), wave = fbm(S, S, 9, 34, 5, 5), lace = fbm(S, 128, 26, 12, 4, 13), grain = fbm(W, 136, 90, 20, 3, 17), far = layer(S * 2, S);
  const sky = paint(W, hor + 6, (x, y) => { tone([92, 142, 190], [222, 228, 224], (y / hor) ** 1.3); const s = Math.exp(-(((x - 690) / 300) ** 2) - ((y - hor) / 120) ** 2); px[0] += 26 * s; px[1] += 16 * s; });
  const clouds = paint(1024, 210, (x, y, i) => { const d = smooth(0.50, 0.74, cloud[i] + 0.10 * (y / 210) - 0.05), up = cloud[max(0, i - 1024 * 5)]; tone([190, 198, 208], [255, 252, 246], clamp(0.6 + (cloud[i] - up) * 5)); px[3] = 225 * d * smooth(0, 40, y) * (1 - 0.5 * smooth(150, 210, y)); });
  const cliffs = paint(1400, 150, (x, y, i) => {
    const edge = 150 - (28 + 150 * clamp(ridge[x] - 0.30) * smooth(1400, 700, x)), t = y - edge; if (t < 0) { px[3] = 0; return; } const v = rock[i], up = rock[max(0, i - 1400)];
    tone(t < 14 + 40 * v ? [104, 122, 84] : [150, 138, 120], [70, 74, 66], clamp(0.35 + (v - 0.5) * 1.4 + (up - v) * 6)); for (let k = 0; k < 3; k++) px[k] = mix(px[k], [196, 210, 220][k], 0.42 + 0.2 * (x / 1400)); px[3] = 255 * smooth(0, 1.6, t);
  });
  const sea = paint(S, S, (x, y, i) => { const a = wave[i], b = wave[(i + S * 3) % (S * S)], s = clamp(0.42 + (a - b) * 5 + (a - 0.5) * 0.5); tone([22, 66, 86], [128, 176, 184], s); if (s > 0.86) tone(px, [240, 246, 244], (s - 0.86) * 5); }); far.drawImage(sea, 0, 0); far.drawImage(sea, S, 0);
  const foam = paint(S, 128, (x, y, i) => { px[0] = 248; px[1] = 251; px[2] = 250; px[3] = 235 * smooth(0.38, 0.60, lace[i]) + 20; });
  const sand = paint(W, 136, (x, y, i) => { tone([146, 128, 102], [214, 197, 166], smooth(12, 92, y)); const n = (grain[i] - 0.5) * 34; px[0] += n; px[1] += n; px[2] += n; }), haze = layer(1, 1).createLinearGradient(0, hor, 0, hor + 90); haze.addColorStop(0, 'rgba(214,224,224,.75)'); haze.addColorStop(1, 'rgba(214,224,224,0)');
  let pattern = null;
  const crest = (c, y, thick, seed, t, up) => { c.beginPath(); for (let x = 0; x <= W; x += 24) c.lineTo(x, y + 7 * sin(x * 0.008 + seed) + 4 * sin(x * 0.021 + seed * 3 + t * 0.4)); for (let x = W; x >= 0; x -= 24) c.lineTo(x, y + 7 * sin(x * 0.008 + seed) + 4 * sin(x * 0.021 + seed * 3 + t * 0.4) + (up ? -1 : 1) * thick * max(0.03, 0.34 + 0.46 * sin(x * 0.011 + seed * 5 + t * 0.35) + 0.26 * sin(x * 0.043 + seed * 9 - t * 0.2))); c.closePath(); c.fill(); };
  return {
    name: 'Coastline', sound: 'tv_coast', light: () => 0.62,
    draw(c, t) {
      const pan = sin(t * 0.028) * 70; c.drawImage(sky, 0, 0); const o = frac(t / 260) * 1024; c.drawImage(clouds, -o, 0); c.drawImage(clouds, 1024 - o, 0); c.drawImage(cliffs, -190 + pan * 0.5, hor - 148);
      for (let y = hor; y < shore + 30; y += 3) { const p = (y - hor) / (shore - hor), d = 1 / (p * 0.95 + 0.045), w = min(S, 210 + 60 * d), x = frac((pan * -0.4 + 40 * sin(d * 9)) / S + 1) * S; c.drawImage(far.canvas, x, floor(frac((d * 90 + t * (10 + 7 * d ** 0.5)) / S) * (S - 2)), w, 1.5, 0, y, W, 3.4); }
      c.fillStyle = haze; c.fillRect(0, hor, W, 90); pattern ??= c.createPattern(foam, 'repeat');
      c.drawImage(sand, 0, H - 136); const run = 22 + 20 * sin(t * 0.55);
      c.save(); c.beginPath(); c.moveTo(0, shore - 14); for (let x = 0; x <= W; x += 32) c.lineTo(x, shore + run + 9 * sin(x * 0.009 + 1) + 5 * sin(x * 0.023 + t * 0.3)); c.lineTo(W, shore - 14); c.closePath(); c.fillStyle = 'rgba(122,150,148,.78)'; c.fill(); c.restore();
      c.save(); c.fillStyle = pattern; c.globalAlpha = 0.85; crest(c, shore + run, 16, 1, t, true);
      for (let i = 0; i < 4; i++) { const p = frac(t / 13 + i / 4), y = mix(hor + 62, shore + 4, p ** 1.25), a = smooth(0, 0.35, p) * smooth(1, 0.9, p); c.globalAlpha = 0.30 * a; c.fillStyle = '#123c4a'; crest(c, y + 2, 5 + 13 * p, i * 2.3, t, false); c.globalAlpha = a; c.fillStyle = pattern; crest(c, y + 1, 3 + 17 * p * p, i * 2.3, t, true); c.globalAlpha = 0.45 * a; crest(c, y - 1, 6 + 26 * p * p, i * 2.3, t, true); }
      c.restore();
      c.strokeStyle = 'rgba(60,66,70,.85)'; c.lineCap = 'round'; for (let i = 0; i < 3; i++) { const q = frac(t / (46 + 9 * i) + i * 0.37), x = mix(-40, W + 40, i & 1 ? 1 - q : q), y = 78 + 34 * i + 14 * sin(t * 0.4 + i * 2), s = 9 - 2 * i, f = sin(t * (3.1 + i * 0.4)) * smooth(-0.2, 0.5, sin(t * 0.33 + i * 2)) * 0.7; c.lineWidth = 2.2 - 0.4 * i; c.beginPath(); c.moveTo(x - s * 1.7, y - s * (0.35 + f)); c.quadraticCurveTo(x - s * 0.7, y - s * (0.5 + f * 0.5), x, y); c.quadraticCurveTo(x + s * 0.7, y - s * (0.5 + f * 0.5), x + s * 1.7, y - s * (0.35 + f)); c.stroke(); }
      text(c, 'Coastline', W - 34, H - 30, 17, 'rgba(255,255,255,.62)', 600, 'right');
    },
  };
}

// ------------------------------------------------------------------ 2: a football match
function match() {
  const r = rng(9), L = 105, B = 68, tilt = 0.30, F = 1330, CT = cos(tilt), ST = sin(tilt), cam = { x: L / 2, h: 21, y: -39 }, TEAM = [{ shirt: '#f1ede2', trim: '#2d425c', shorts: '#2d425c' }, { shirt: '#a5452f', trim: '#f0e6d6', shorts: '#efe6d8' }], SKIN = ['#e0b18c', '#8a5a3c', '#c98f66', '#5d3b28'];
  const crowd = paint(1800, 96, (x, y) => { const n = r(), row = y % 9; if (row > 6 || n < 0.22) tone([44, 48, 56], [58, 62, 70], r()); else if (n < 0.40) tone([236, 228, 214], [200, 190, 176], r()); else if (n < 0.55) tone([160, 72, 52], [196, 96, 70], r()); else tone([70, 88, 118], [128, 116, 106], r()); }), rough = layer(256, 256); rough.drawImage(paint(256, 256, (() => { const n = fbm(256, 256, 24, 60, 4, 4); return (x, y, i) => { px[0] = px[1] = px[2] = n[i] > 0.5 ? 255 : 0; px[3] = abs(n[i] - 0.5) * 120; }; })()), 0, 0);
  const o = [0, 0, 1], to = (X, Y, Z = 0) => { const dy = Y - cam.y, dz = cam.h - Z, d = dy * CT + dz * ST; o[0] = W / 2 + (F * (X - cam.x)) / d; o[1] = 226 - (F * (dy * ST - dz * CT)) / d; o[2] = F / d; return o; };
  const men = []; for (let s = 0; s < 2; s++) [[3, 34], [20, 12], [18, 27], [18, 41], [20, 56], [38, 18], [35, 34], [38, 50], [56, 14], [58, 34], [55, 54]].forEach(([x, y], i) => men.push({ s, i, hx: s ? L - x : x, hy: y, x: s ? L - x : x, y, vx: 0, vy: 0, run: r() * 9, skin: SKIN[floor(r() * 4)], hair: r() < 0.5 ? '#2a2019' : '#5b432c' }));
  const ball = { x: 52, y: 34, z: 0, from: null, to: men[6], t: 0, T: 1, fx: 52, fy: 34, lift: 0 }; let holder = men[6], hold = 0.6, grass = null, clock = 63 * 60 + 12;
  const pass = () => { let best = null, bs = -1e9; const dir = holder.s ? -1 : 1; for (const m of men) { if (m === holder || (m.s !== holder.s && r() > 0.05)) continue; const d = Math.hypot(m.x - holder.x, m.y - holder.y); if (d < 6 || d > 38) continue; const v = (m.x - holder.x) * dir * 0.35 - abs(d - 16) * 0.4 + r() * 16 - (m.i === 0 ? 12 : 0); if (v > bs) { bs = v; best = m; } } if (!best) { hold = 0.5; return; } const d = Math.hypot(best.x - holder.x, best.y - holder.y); Object.assign(ball, { from: holder, to: best, t: 0, T: 0.35 + d / 19, fx: ball.x, fy: ball.y, lift: d > 22 ? 0.13 * d : 0.15 }); holder = null; };
  const step = (dt) => {
    clock += dt; if (holder) { ball.x = holder.x + holder.vx * 0.12; ball.y = holder.y + holder.vy * 0.12 - 0.3; ball.z = 0.12; if ((hold -= dt) < 0) pass(); } else { ball.t += dt / ball.T; const q = min(ball.t, 1); ball.x = mix(ball.fx, ball.to.x, q); ball.y = mix(ball.fy, ball.to.y, q); ball.z = 0.12 + ball.lift * 4 * q * (1 - q); if (q >= 1) { holder = ball.to; hold = 0.7 + 1.9 * r(); } }
    for (const m of men) { const own = m === holder, dir = m.s ? -1 : 1, near = Math.hypot(ball.x - m.x, ball.y - m.y), chase = !own && holder && holder.s !== m.s && near < 9; let tx = m.hx + (ball.x - L / 2) * (m.i === 0 ? 0.05 : 0.62) + 3 * sin(m.run * 0.13 + m.i), ty = m.hy + (ball.y - B / 2) * (m.i === 0 ? 0.12 : 0.42) + 3 * cos(m.run * 0.11 + m.i * 2); if (own) { tx = m.x + dir * 8; ty = m.y + 5 * sin(m.run * 0.2); } else if (chase) { tx = ball.x + dir * -1; ty = ball.y; } else if (m === ball.to && !holder) { tx = m.x + dir * 3; ty = m.y; }
      tx = clamp(tx, 1, L - 1); ty = clamp(ty, 1, B - 1); const dx = tx - m.x, dy = ty - m.y, d = Math.hypot(dx, dy) || 1, v = min(own ? 4.6 : chase ? 6.4 : 5.6, d * 0.9), k = 1 - Math.exp(-dt * 2.6); m.vx += ((dx / d) * v - m.vx) * k; m.vy += ((dy / d) * v - m.vy) * k; m.x += m.vx * dt; m.y += m.vy * dt; m.run += dt * (2 + 2.3 * Math.hypot(m.vx, m.vy)); }
    const lead = holder ? (holder.s ? -4 : 4) : 0; cam.x += (clamp(ball.x + lead, 26, L - 26) - cam.x) * (1 - Math.exp(-dt * 1.3));
  };
  const line = (c, pts, close = false) => { c.beginPath(); for (const [x, y] of pts) { to(x, y); c.lineTo(o[0], o[1]); } if (close) c.closePath(); c.stroke(); }, limb = (c, x0, y0, x1, y1, x2, y2) => { c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.lineTo(x2, y2); c.stroke(); }, ring = Array.from({ length: 41 }, (_, i) => [L / 2 + 9.15 * cos((i / 40) * TAU), B / 2 + 9.15 * sin((i / 40) * TAU)]), areas = [0, 1].flatMap((s) => [16.5, 5.5].map((d) => { const x = s ? L - d : d, e = s ? L : 0, w = d > 6 ? 20.16 : 9.16; return [[e, B / 2 - w], [x, B / 2 - w], [x, B / 2 + w], [e, B / 2 + w]]; }));
  const man = (c, m) => {
    to(m.x, m.y); const [x, y, s] = o, v = Math.hypot(m.vx, m.vy), a = sin(m.run * 1.5) * clamp(v / 4.5) * 0.36, lean = clamp(m.vx / 6, -1, 1) * 0.10, k = TEAM[m.s], keeper = m.i === 0;
    c.fillStyle = 'rgba(14,34,10,.34)'; c.beginPath(); c.ellipse(x + 0.55 * s, y - 0.02 * s, 0.62 * s, 0.13 * s, -0.12, 0, TAU); c.fill(); const hip = y - 0.88 * s, side = m.vx >= 0 ? 1 : -1; c.lineCap = 'round'; c.lineJoin = 'round';
    c.lineWidth = 0.13 * s; c.strokeStyle = m.skin; for (const q of [a, -a]) limb(c, x, hip, x + (q * 0.55 + 0.05 * side) * s, y - (0.46 - abs(q) * 0.1) * s, x + (q - 0.12 * side * max(0, -q * side) * 3) * s, y - (0.10 + 0.30 * max(0, -q * side)) * s); c.strokeStyle = k.trim; c.lineWidth = 0.12 * s; for (const q of [a, -a]) limb(c, x + q * 0.8 * s, y - 0.26 * s, x + q * 0.95 * s, y - (0.08 + 0.26 * max(0, -q * side)) * s, x + (q + 0.10 * side) * s, y - (0.05 + 0.24 * max(0, -q * side)) * s);
    c.strokeStyle = k.shorts; c.lineWidth = 0.21 * s; for (const q of [a, -a]) limb(c, x, hip, x, hip, x + q * 0.42 * s, y - 0.62 * s); const tx = x + lean * s, sh = y - 1.42 * s; c.strokeStyle = keeper ? '#c9b23c' : k.shirt; c.lineWidth = 0.11 * s; for (const q of [-a, a]) limb(c, tx, sh, tx + (q * 0.6 - 0.05 * side) * s, y - 1.16 * s, tx + (q * 0.9 + 0.12 * side) * s, y - (1.02 + 0.1 * abs(q)) * s);
    c.lineWidth = 0.34 * s; limb(c, x, hip - 0.06 * s, x, hip - 0.06 * s, tx, sh + 0.10 * s); c.fillStyle = m.skin; c.beginPath(); c.arc(tx + lean * 0.4 * s, y - 1.66 * s, 0.125 * s, 0, TAU); c.fill(); c.fillStyle = m.hair; c.beginPath(); c.arc(tx + lean * 0.4 * s - 0.02 * side * s, y - 1.70 * s, 0.12 * s, PI * 0.95, TAU + 0.15); c.fill();
  };
  return {
    name: 'Saturday match', sound: 'tv_match', light: () => 0.42,
    draw(c, t, dt) {
      step(dt); c.fillStyle = '#2b3038'; c.fillRect(0, 0, W, H); to(L / 2, B + 5); const top = o[1], shift = (L / 2 - cam.x) * o[2] * 0.72; c.drawImage(crowd, W / 2 - 1300 + shift, top - 150, 2600, 134);
      c.fillStyle = 'rgba(255,255,255,.55)'; for (let i = 0; i < 3; i++) { const f = frac(sin(floor(t * 9 + i) * 91.7) * 437.5), g = frac(sin(floor(t * 9 + i) * 31.3) * 737.5); c.fillRect(W * f, top - 148 + 110 * g, 3, 3); }
      c.fillStyle = '#477f38'; c.fillRect(0, top - 18, W, H); for (let i = -2; i < 21; i++) { c.fillStyle = i & 1 ? '#4f8a3e' : '#437a35'; c.beginPath(); for (const [x, y] of [[i * 5.25, -14], [i * 5.25 + 5.3, -14], [i * 5.25 + 5.3, B + 5], [i * 5.25, B + 5]]) { to(x, y); c.lineTo(o[0], o[1]); } c.closePath(); c.fill(); }
      grass ??= c.createPattern(rough.canvas, 'repeat'); c.save(); c.globalAlpha = 0.20; c.translate((-cam.x * 20) % 256, 0); c.fillStyle = grass; c.fillRect(-256, top - 10, W + 512, H); c.restore();
      const by = top - 20; c.fillStyle = '#e9e6dc'; c.fillRect(0, by - 18, W, 20); for (let i = -1; i < 7; i++) { const x = i * 230 + ((shift * 1.0 + 4600 - t * 14) % 230); text(c, ['Orvane', 'Fern and field', 'Bay ferries'][(i + 60 - floor((shift + 4600 - t * 14) / 230)) % 3] ?? 'Orvane', x, by - 8, 14, ['#2d425c', '#5a6b46', '#a5452f'][(i + 6) % 3], 700); }
      c.strokeStyle = 'rgba(240,244,236,.85)'; c.lineWidth = 2.2; line(c, [[0, 0], [L, 0], [L, B], [0, B]], true); line(c, [[L / 2, 0], [L / 2, B]]); line(c, ring); for (const a of areas) line(c, a);
      c.lineWidth = 3.2; c.strokeStyle = '#f6f6f2'; for (const x of [0, L]) { const p = [[B / 2 - 3.66, 0], [B / 2 - 3.66, 2.44], [B / 2 + 3.66, 2.44], [B / 2 + 3.66, 0]]; c.beginPath(); for (const [y, z] of p) { to(x, y, z); c.lineTo(o[0], o[1]); } c.stroke(); }
      men.sort((a, b) => b.y - a.y); let drawn = false; for (const m of men) { if (!drawn && m.y < ball.y) { drawn = true; this.ball(c); } man(c, m); } if (!drawn) this.ball(c);
      c.fillStyle = 'rgba(24,32,44,.88)'; box(c, 40, 32, 306, 40, 8); c.fillStyle = TEAM[0].shirt; c.fillRect(54, 42, 5, 20); c.fillStyle = TEAM[1].shirt; c.fillRect(158, 42, 5, 20); text(c, 'Harbor', 66, 53, 17, '#fff', 600); text(c, '2', 138, 53, 19, '#fff', 700, 'center'); text(c, 'Ridge', 170, 53, 17, '#fff', 600); text(c, '1', 236, 53, 19, '#fff', 700, 'center'); text(c, `${floor(clock / 60)}:${String(floor(clock % 60)).padStart(2, '0')}`, 330, 53, 17, '#cfd6de', 500, 'right');
    },
    ball(c) { to(ball.x, ball.y); c.fillStyle = 'rgba(14,34,10,.35)'; c.beginPath(); c.ellipse(o[0] + ball.z * 4, o[1], 0.16 * o[2], 0.06 * o[2], 0, 0, TAU); c.fill(); to(ball.x, ball.y, ball.z); c.fillStyle = '#fbfbf7'; c.beginPath(); c.arc(o[0], o[1], 0.135 * o[2] + 0.6, 0, TAU); c.fill(); },
  };
}

// ------------------------------------------------------------------ 3: a cooking show
function kitchen() {
  const r = rng(31), wood = fbm(W, H, 5, 60, 5, 2), simmer = fbm(256, 256, 7, 7, 5, 6), smoke = fbm(256, 256, 4, 4, 4, 12);
  const counter = paint(W, H, (x, y, i) => { const v = wood[i], l = sin((v * 9 + y * 0.03) * TAU) * 0.5 + 0.5; tone([150, 108, 72], [196, 152, 108], clamp(v * 0.9 + l * 0.18)); const s = 1.06 - 0.34 * ((x / W - 0.36) ** 2 + (y / H - 0.3) ** 2); px[0] *= s; px[1] *= s; px[2] *= s; });
  const sauce = paint(256, 256, (x, y, i) => { const v = simmer[i], u = simmer[(i + 256 * 2) % 65536], g = clamp(0.5 + (v - u) * 7); tone([132, 30, 14], [206, 70, 30], clamp((v - 0.3) * 1.7)); if (g > 0.82) tone(px, [255, 206, 160], (g - 0.82) * 2.2); }), steam = paint(256, 256, (x, y, i) => { px[0] = px[1] = px[2] = 255; px[3] = 150 * smooth(0.46, 0.78, smoke[i]) * smooth(128, 60, Math.hypot(x - 128, y - 128)); });
  const bubbles = Array.from({ length: 34 }, () => ({ a: r() * TAU, d: Math.sqrt(r()) * 0.9, s: 5 + 15 * r(), t: r(), v: 0.7 + r() })), basil = Array.from({ length: 7 }, (_, i) => ({ a: (i / 7) * TAU + r(), d: 0.25 + 0.55 * r(), s: 20 + 12 * r(), q: r() * 6 })), slices = []; let cut = 0, last = -1;
  const leaf = (c, x, y, s, a, dark) => { c.save(); c.translate(x, y); c.rotate(a); const g = c.createLinearGradient(-s, -s * 0.5, s, s * 0.5); g.addColorStop(0, dark ? '#2f5a26' : '#3f7a30'); g.addColorStop(1, dark ? '#477a35' : '#6da24c'); c.fillStyle = g; c.beginPath(); c.moveTo(-s, 0); c.bezierCurveTo(-s * 0.4, -s * 0.72, s * 0.5, -s * 0.55, s, 0); c.bezierCurveTo(s * 0.5, s * 0.55, -s * 0.4, s * 0.72, -s, 0); c.fill(); c.strokeStyle = 'rgba(214,232,180,.55)'; c.lineWidth = 1.4; c.beginPath(); c.moveTo(-s, 0); c.lineTo(s * 0.9, 0); for (let i = -1; i < 3; i++) { c.moveTo(i * s * 0.28, 0); c.lineTo(i * s * 0.28 + s * 0.22, -s * 0.30); c.moveTo(i * s * 0.28, 0); c.lineTo(i * s * 0.28 + s * 0.22, s * 0.30); } c.stroke(); c.restore(); };
  const tomato = (c, x, y, s) => { c.fillStyle = 'rgba(40,20,8,.35)'; c.beginPath(); c.ellipse(x + s * 0.18, y + s * 0.72, s * 1.02, s * 0.42, 0, 0, TAU); c.fill(); const g = c.createRadialGradient(x - s * 0.35, y - s * 0.4, s * 0.05, x, y, s * 1.05); g.addColorStop(0, '#ffb79a'); g.addColorStop(0.14, '#e4553a'); g.addColorStop(0.7, '#b92a1b'); g.addColorStop(1, '#6f130d'); c.fillStyle = g; c.beginPath(); c.ellipse(x, y, s, s * 0.9, 0, 0, TAU); c.fill(); for (let i = 0; i < 5; i++) leaf(c, x + cos(i * 1.257) * s * 0.2, y - s * 0.62 + sin(i * 1.257) * s * 0.1, s * 0.26, i * 1.257, true); };
  const pan = (c, t) => {
    const x = 470, y = 292, R = 330, k = 0.66, turn = t * 0.5; c.drawImage(counter, 0, 0); c.fillStyle = 'rgba(28,14,6,.45)'; c.beginPath(); c.ellipse(x + 26, y + 40, R * 1.08, R * k * 1.12, 0, 0, TAU); c.fill(); let g = c.createLinearGradient(x - R, y - R * k, x + R, y + R * k); g.addColorStop(0, '#8f9294'); g.addColorStop(0.3, '#3a3c3f'); g.addColorStop(0.7, '#25272a'); g.addColorStop(1, '#6e7173'); c.fillStyle = g; c.beginPath(); c.ellipse(x, y, R * 1.05, R * k * 1.07, 0, 0, TAU); c.fill(); c.fillStyle = '#191a1c'; c.beginPath(); c.ellipse(x, y + 4, R, R * k, 0, 0, TAU); c.fill();
    c.save(); c.beginPath(); c.ellipse(x, y + 22, R * 0.965, R * k * 0.93, 0, 0, TAU); c.clip(); c.translate(x, y + 22); c.scale(1, k); c.save(); c.rotate(turn * 0.35); c.drawImage(sauce, -R * 1.45, -R * 1.45, R * 2.9, R * 2.9); c.globalAlpha = 0.5; c.rotate(-turn * 0.21 + 1); c.drawImage(sauce, -R * 1.45, -R * 1.45, R * 2.9, R * 2.9); c.restore();
    for (const b of bubbles) { b.t += this_dt * b.v; if (b.t > 1) { b.t = 0; b.a = r() * TAU; b.d = Math.sqrt(r()) * 0.92; } const s = b.s * smooth(0, 0.7, b.t) * 1.5, bx = cos(b.a) * b.d * R, bz = sin(b.a) * b.d * R; if (b.t < 0.82) { const q = c.createRadialGradient(bx - s * 0.3, bz - s * 0.4, 1, bx, bz, s + 1); q.addColorStop(0, 'rgba(255,214,176,.85)'); q.addColorStop(0.35, 'rgba(214,84,40,.55)'); q.addColorStop(1, 'rgba(110,22,10,.65)'); c.fillStyle = q; c.beginPath(); c.arc(bx, bz, s, 0, TAU); c.fill(); } else { c.strokeStyle = `rgba(255,190,150,${(1 - b.t) * 3})`; c.lineWidth = 2; c.beginPath(); c.arc(bx, bz, s * (1 + (b.t - 0.82) * 3), 0, TAU); c.stroke(); } }
    for (const l of basil) leaf(c, cos(l.a + turn * 0.5) * l.d * R, sin(l.a + turn * 0.5) * l.d * R, l.s * 1.2, l.q + turn * 0.7, false); g = c.createRadialGradient(-60, -120, R * 0.5, 0, 0, R * 1.05); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(30,4,0,.55)'); c.fillStyle = g; c.fillRect(-R, -R, 2 * R, 2 * R); c.restore();
    const a = turn * 2.1, sx = x + cos(a) * R * 0.52, sy = y + 22 + sin(a) * R * k * 0.5; c.lineCap = 'round'; c.strokeStyle = 'rgba(50,8,2,.4)'; c.lineWidth = 30; c.beginPath(); c.moveTo(sx + 12, sy + 16); c.lineTo(sx + 250, sy - 150); c.stroke(); c.strokeStyle = '#a87745'; c.lineWidth = 21; c.beginPath(); c.moveTo(sx, sy); c.lineTo(1010 + cos(a) * 26, -30 + sin(a) * 30); c.stroke(); c.strokeStyle = 'rgba(232,192,140,.75)'; c.lineWidth = 6; c.beginPath(); c.moveTo(sx + 2, sy - 7); c.lineTo(1005 + cos(a) * 26, -38 + sin(a) * 30); c.stroke(); c.fillStyle = '#8c3418'; c.beginPath(); c.ellipse(sx, sy + 4, 32, 21, -0.6, 0, TAU); c.fill();
    c.save(); c.globalCompositeOperation = 'screen'; for (let i = 0; i < 6; i++) { const q = frac(t * 0.16 + i / 6), s = 240 + 320 * q; c.globalAlpha = 0.55 * smooth(0, 0.25, q) * smooth(1, 0.45, q); c.drawImage(steam, x - 170 + 60 * ((i * 2) % 5) + 40 * sin(t * 0.5 + i) - s / 2, y - 40 - 300 * q - s / 2, s, s); } c.restore();
  };
  const board = (c, t) => {
    c.drawImage(counter, 0, 0); c.fillStyle = 'rgba(28,14,6,.42)'; box(c, 128, 134, 700, 380, 24); const g = c.createLinearGradient(110, 110, 110, 490); g.addColorStop(0, '#e6cda4'); g.addColorStop(1, '#cfae7e'); c.fillStyle = g; box(c, 110, 110, 700, 372, 22); c.globalAlpha = 0.28; c.drawImage(counter, 110, 128, 700, 336); c.globalAlpha = 1; tomato(c, 880, 180, 62); tomato(c, 846, 90, 54); tomato(c, 940, 74, 58);
    const p = t * 1.7, n = floor(p); if (n !== last) { last = n; cut++; slices.push({ x: 392 - r() * 30, y: 300 + r() * 26 - 13, a: r() * 0.5 - 0.25, q: 0 }); if (slices.length > 15) slices.shift(); } const lift = abs(sin(p * PI)) ** 0.7;
    slices.forEach((s, i) => { s.q = min(1, s.q + this_dt * 3); const age = slices.length - i, x = s.x - age * 15 * s.q, y = s.y + sin(age * 1.9) * 22; c.fillStyle = 'rgba(60,30,10,.25)'; c.beginPath(); c.ellipse(x + 5, y + 8, 27, 58, s.a - 0.25, 0, TAU); c.fill(); c.fillStyle = '#b32a1a'; c.beginPath(); c.ellipse(x, y, 26, 58, s.a - 0.25, 0, TAU); c.fill(); c.fillStyle = '#d95a3c'; c.beginPath(); c.ellipse(x, y, 21, 51, s.a - 0.25, 0, TAU); c.fill(); c.fillStyle = '#f0b184'; for (let k = 0; k < 4; k++) { c.beginPath(); c.ellipse(x + cos(k * PI / 2 + 0.6) * 9, y + sin(k * PI / 2 + 0.6) * 26, 4.5, 11, k * 0.8, 0, TAU); c.fill(); } });
    tomato(c, 500, 296, 72); c.save(); c.translate(420, 250 - 46 * lift); c.rotate(0.10 - 0.10 * lift); c.fillStyle = 'rgba(30,16,8,.30)'; c.beginPath(); c.moveTo(14, 130 + 46 * lift); c.lineTo(60, -190 + 46 * lift); c.lineTo(96, -180 + 46 * lift); c.lineTo(40, 130 + 46 * lift); c.fill(); const b = c.createLinearGradient(-12, 0, 26, 0); b.addColorStop(0, '#f4f6f7'); b.addColorStop(0.45, '#b9c0c4'); b.addColorStop(1, '#8d959a'); c.fillStyle = b; c.beginPath(); c.moveTo(-6, 120); c.quadraticCurveTo(-14, -40, -4, -170); c.lineTo(24, -170); c.lineTo(20, 60); c.closePath(); c.fill(); c.fillStyle = '#2c2420'; box(c, -8, -350, 36, 186, 12); c.fillStyle = '#d8dadb'; for (const y of [-310, -258, -206]) { c.beginPath(); c.arc(10, y, 4, 0, TAU); c.fill(); }
    c.fillStyle = '#d9a27e'; for (let i = 0; i < 4; i++) box(c, -24, -300 + i * 36, 66, 33, 16); c.fillStyle = '#c98f6b'; box(c, 28, -330, 190, 170, 60); c.fillStyle = '#e9e4da'; box(c, 130, -360, 330, 210, 40); c.restore();
  };
  let this_dt = 0;
  return {
    name: 'The slow kitchen', sound: 'tv_kitchen', light: () => 0.34,
    draw(c, t, dt) {
      this_dt = dt; const shot = t % 26; if (shot < 16) pan(c, t); else board(c, t); const q = shot < 16 ? smooth(2, 2.6, shot) * smooth(9, 8.4, shot) : 0;
      if (q > 0) { c.globalAlpha = q; c.fillStyle = 'rgba(248,244,236,.94)'; box(c, 44 - 20 * (1 - q), 410, 420, 88, 10); text(c, 'Slow tomato sauce', 70 - 20 * (1 - q), 440, 27, '#33302b', 600); text(c, 'Forty minutes on a low flame', 70 - 20 * (1 - q), 473, 18, '#7a7267', 500); c.globalAlpha = 1; }
      text(c, 'The slow kitchen', W - 34, 34, 17, 'rgba(255,255,255,.72)', 600, 'right');
    },
  };
}

// ------------------------------------------------------------------ 4: the weather
function weather() {
  const PLACES = [['Maple Bay', 118, 262, 71], ['Riverton', 292, 188, 78], ['Oak Hill', 440, 278, 80], ['Pine Lake', 372, 92, 69], ['Eastfield', 456, 172, 82]], DAYS = [['Fri', 'sun', 81, 62], ['Sat', 'part', 79, 61], ['Sun', 'rain', 72, 58], ['Mon', 'rain', 70, 57], ['Tue', 'part', 76, 59]];
  let chart = null; const paper = () => {          // the painted map, only when the photograph cannot come
  const mw = 640, mh = 440, land = fbm(mw, mh, 4, 3, 6, 14), relief = fbm(mw, mh, 14, 10, 5, 22), rain = fbm(512, 512, 5, 5, 5, 40);
  const map = paint(mw, mh, (x, y, i) => { const h = land[i] + 0.34 * smooth(0, 260, x) - 0.20, sh = clamp(0.5 + (relief[i] - relief[max(0, i - mw - 1)]) * 7); if (h < 0.42) { tone([58, 104, 140], [104, 156, 184], clamp((h - 0.18) * 3.4)); return; } tone(h < 0.60 ? [142, 164, 112] : [164, 158, 118], h < 0.60 ? [104, 134, 86] : [120, 112, 84], sh); if (h < 0.432) tone(px, [232, 226, 200], 0.6); if (abs(relief[i] - 0.5) < 0.004 && h > 0.45) tone(px, [84, 134, 164], 0.75); });
  const radar = paint(512, 512, (x, y, i) => { const v = rain[i]; px[3] = 0; if (v < 0.56) return; tone(...(v < 0.63 ? [[120, 200, 120], [70, 164, 84], (v - 0.56) / 0.07] : v < 0.69 ? [[70, 164, 84], [236, 206, 84], (v - 0.63) / 0.06] : [[236, 206, 84], [214, 92, 56], min(1, (v - 0.69) / 0.07)])); px[3] = 190 * smooth(0.56, 0.60, v); }); return { map, radar }; };
  const icon = (c, kind, x, y, s, t) => {
    if (kind !== 'rain') { c.strokeStyle = c.fillStyle = '#f2b83c'; const o = kind === 'part' ? -s * 0.28 : 0; c.beginPath(); c.arc(x + o, y + o * 0.7, s * 0.34, 0, TAU); c.fill(); c.lineWidth = s * 0.07; c.lineCap = 'round'; for (let i = 0; i < 8; i++) { const a = (i / 8) * TAU + t * 0.15; c.beginPath(); c.moveTo(x + o + cos(a) * s * 0.46, y + o * 0.7 + sin(a) * s * 0.46); c.lineTo(x + o + cos(a) * s * 0.60, y + o * 0.7 + sin(a) * s * 0.60); c.stroke(); } }
    if (kind === 'sun') return; c.fillStyle = kind === 'rain' ? '#aeb9c4' : '#e6ebef'; c.beginPath(); c.arc(x - s * 0.24, y + s * 0.10, s * 0.24, 0, TAU); c.arc(x + s * 0.06, y - s * 0.04, s * 0.32, 0, TAU); c.arc(x + s * 0.36, y + s * 0.12, s * 0.22, 0, TAU); c.rect(x - s * 0.24, y + s * 0.10, s * 0.60, s * 0.24); c.fill();
    if (kind === 'rain') { c.strokeStyle = '#6fa8d6'; c.lineWidth = s * 0.07; for (let i = 0; i < 3; i++) { const q = frac(t * 1.4 + i * 0.33); c.globalAlpha = 1 - q; c.beginPath(); c.moveTo(x - s * 0.2 + i * s * 0.26, y + s * (0.40 + 0.3 * q)); c.lineTo(x - s * 0.25 + i * s * 0.26, y + s * (0.55 + 0.3 * q)); c.stroke(); } c.globalAlpha = 1; }
  };
  const NEWS = 'Farmers market opens at eight on Saturday      New bridge over the Willow River opens in October      High school band plays in the park on Sunday      Library extends its summer hours      '; let wide = 0;
  return {
    name: 'Evening weather', sound: 'tv_weather', light: () => 0.50, whole: () => photo('weather').state !== 'wait',
    draw(c, t) {
      const g = c.createLinearGradient(0, 0, W, H); g.addColorStop(0, '#1f3f5e'); g.addColorStop(1, '#122840'); c.fillStyle = g; c.fillRect(0, 0, W, H); c.save(); c.beginPath(); c.roundRect(26, 60, 600, 412, 12); c.clip(); const z = 1 + 0.03 * sin(t * 0.12), P = photo('weather');
      if (P.state !== 'gone') { if (P.state === 'here') lay(c, P.image, 600, 412, 1.12 + 0.05 * sin(t * 0.05), 0.5 + 0.35 * sin(t * 0.031), 0.62, 26, 60); c.restore(); }
      else { const { map, radar } = (chart ??= paper()); c.translate(326, 266); c.scale(z, z); c.translate(-326, -266); c.drawImage(map, 6, 46); const o = (t * 16) % 512, p = (t * 5) % 512; c.globalAlpha = 0.85; for (const x of [-512, 0, 512]) for (const y of [-512, 0]) c.drawImage(radar, x + o, y + p); c.globalAlpha = 1;
      for (const [n, x, y, f] of PLACES) { c.fillStyle = 'rgba(16,34,52,.80)'; c.font = `600 17px ${FONT}`; const w = c.measureText(n).width; box(c, x, y, w + 62, 30, 7); text(c, n, x + 10, y + 16, 17, '#fff', 600); text(c, `${f}°`, x + w + 52, y + 16, 18, '#ffd879', 700, 'right'); } c.restore(); }
      text(c, 'Tonight and tomorrow', 28, 34, 25, '#fff', 600); const hour = 18 + floor((t * 0.5) % 12); text(c, `${((hour + 11) % 12) + 1} ${hour % 24 >= 12 ? 'pm' : 'am'}`, 624, 34, 20, '#bcd2e4', 500, 'right');
      DAYS.forEach(([d, k, hi, lo], i) => { const y = 60 + i * 83; c.fillStyle = 'rgba(255,255,255,.08)'; box(c, 644, y, 290, 75, 10); text(c, d, 664, y + 38, 22, '#fff', 600); icon(c, k, 774, y + 37, 46, t); text(c, `${hi}°`, 866, y + 38, 26, '#fff', 700, 'right'); text(c, `${lo}°`, 920, y + 38, 21, '#a9bfd1', 500, 'right'); });
      c.fillStyle = '#f3efe6'; c.fillRect(0, 490, W, 50); c.font = `500 20px ${FONT}`; wide ||= c.measureText(NEWS).width; const x = -((t * 74) % wide); for (let k = 0; k < 3; k++) text(c, NEWS, 150 + x + k * wide, 516, 20, '#26313d', 500); c.fillStyle = '#a5452f'; c.fillRect(0, 490, 132, 50); text(c, 'News', 66, 516, 21, '#fff', 700, 'center');
    },
  };
}
const mark = (s, y) => (c) => text(c, s, W - 34, y, 17, 'rgba(255,255,255,.72)', 600, 'right');
const CHANNELS = [
  () => filmed(W, H, { name: 'Coastline', sound: 'tv_coast', light: () => 0.55, over: mark('Coastline', H - 30), shots: [['earth', [1.12, 0.2, 0.9], [1.12, 0.9, 0.7]], ['coast', [1.16, 0.85, 0.75], [1.04, 0.5, 0.5]]] }, coast), match,
  () => filmed(W, H, { name: 'The slow kitchen', sound: 'tv_kitchen', light: () => 0.24, hold: 30, over: mark('The slow kitchen', 34), shots: [['cooking', [1.5, 0.05, 0.4], [1.42, 0.85, 0.5]], ['cooking', [1.0, 0.5, 0.5], [1.14, 0.62, 0.6]]] }, kitchen), weather,
];

// ------------------------------------------------------------------ the set
export default {
  name: 'tv',
  setup(node, hs, sys) {
    this.sys = sys; this.id = hs.group ?? null; this.on = false; this.t = 0; this.time = 0; this.last = 0; this.channel = 0; this.volume = 7; this.muted = this.paused = false; this.menu = -1; this.shown = { channel: 0, volume: 0, cut: 0 };
    this.programs = [null, null, null, null]; this.cards = null; this.screen = null; this.panel = null; this.led = null; this.noise = null; this.playing = null; this.wait = 0; this.sent = -1;
    node.traverse((n) => { const p = sys.hs(n).part; if (p === 'screen') this.panel = n; else if (p === 'standby') this.led = n; });
  },
  dispose() { this.silence(); this.screen?.stop?.(); this.screen = null; },
  program(i) { return (this.programs[i] ??= CHANNELS[i]()); },

  // ---------------------------------------------------------------- keys
  /** A key of the remote, named like hs.part there. */
  key(part) {
    if (part === 'power') return this.power(!this.on); const c = /^c([1-4])$/.exec(part);
    if (!this.on) { if (c || part === 'home') { this.power(true); if (c) this.channel = c[1] - 1; } return; }
    if (this.t < BOOT[1]) return;
    if (c) return this.tune(c[1] - 1);
    switch (part) {
      case 'vol_up': case 'vol_down': this.volume = clamp(this.volume + (part === 'vol_up' ? 1 : -1), 0, VOLUMES); this.muted = false; this.shown.volume = 2.4; break;
      case 'mute': this.muted = !this.muted; this.shown.volume = this.muted ? 1e9 : 2; break;
      case 'home': this.menu = this.menu < 0 ? this.channel : -1; break;
      case 'play': if (this.menu < 0) this.paused = !this.paused; break;
      case 'ok': if (this.menu >= 0) this.tune(this.menu); else this.shown.channel = 3; break;
      case 'left': case 'right': if (this.menu >= 0) { this.menu = (this.menu + (part === 'right' ? 1 : 3)) % 4; break; } // falls through
      case 'up': case 'down': case 'ch_up': case 'ch_down': if (this.menu < 0) this.tune((this.channel + (part === 'ch_up' || part === 'up' || part === 'right' ? 1 : 3)) % 4); break;
    }
  },
  tune(i) { this.menu = -1; this.paused = false; if (i !== this.channel) { this.channel = i; this.shown.cut = 0.22; } this.shown.channel = 3.2; },
  power(on) {
    if (on === this.on) return; this.on = on; this.t = 0; this.menu = -1; this.paused = false; if (this.led) this.led.visible = !on;
    if (on) { this.shown.channel = 3.2 + BOOT[1]; this.screen ??= this.panel ? this.sys.screen(this.panel, W * (this.fine = this.sys.shot ? 2 : 1), H * this.fine, (c, t) => this.draw(c, t), { hz: 30, strength: STRENGTH }) : null; if (this.screen) { this.screen.hz = 30; this.screen.level = 1; this.screen.redraw?.(); } }
    else { this.silence(); if (this.screen) { this.screen.level = 0; this.screen.hz = 0; } this.glow(0, 0.05); }
  },
  silence() { this.noise?.stop?.(); this.noise = null; this.playing = null; },
  glow(level, fade) { if (!this.id || (level === this.sent && level > 0)) return; this.sent = level; this.sys.lights.group(this.id).set(level, fade, 'tv'); },

  update(dt) {
    if (!this.on) { if (this.id && this.sys.lights.group(this.id).on === true) this.glow(0, 0); return; }                                 // the evening switches every lamp on, not a TV
    this.t += dt; for (const k in this.shown) if (this.shown[k] > 0) this.shown[k] -= dt; const p = this.t > BOOT[1] ? this.program(this.channel) : null, want = p && !this.muted && !this.paused && this.volume > 0 && this.menu < 0 ? p.sound : null;
    if (want !== this.playing) { this.silence(); if (want) { this.noise = this.sys.audio.loop(want, { at: this.node, gain: 0 }); this.playing = want; } } if (this.noise) this.noise.gain = 0.9 * (this.volume / VOLUMES) ** 1.4;
    if ((this.wait -= dt) > 0) return; this.wait = GLOW; const flicker = 0.03 * sin(this.t * 2.1) + 0.03 * sin(this.t * 5.3); this.glow(p ? Math.sqrt(clamp((this.menu >= 0 ? 0.2 : p.light(this.time)) * (this.shown.cut > 0 ? 0.1 : 1) + flicker)) : 0.12, GLOW);
  },
  interact(kind, ev) { if (kind !== 'use' || ev.held) return false; this.power(!this.on); return true; },
  prompt(ev) { return ev?.held ? null : this.on ? 'Turn off TV' : 'Turn on TV'; },

  // ---------------------------------------------------------------- the picture
  draw(c, now) {
    const dt = clamp(now - this.last, 0, 0.1); this.last = now; if (!this.on) return false; c.setTransform(this.fine ?? 1, 0, 0, this.fine ?? 1, 0, 0); c.globalAlpha = 1; c.textBaseline = 'middle';
    if (this.t < BOOT[1]) { c.fillStyle = '#050506'; c.fillRect(0, 0, W, H); const a = smooth(BOOT[0], BOOT[0] + 0.3, this.t) * smooth(BOOT[1], BOOT[1] - 0.2, this.t); if (a > 0) text(c, 'orvane', W / 2, H / 2, 54, `rgba(236,234,228,${a})`, 500, 'center'); return true; }
    if (this.menu >= 0) { this.home(c); this.overlay(c); return true; }
    if (this.shown.cut > 0) { c.fillStyle = '#000'; c.fillRect(0, 0, W, H); this.overlay(c); return true; }
    if (!this.paused) this.time += dt; c.save(); this.program(this.channel).draw(c, this.time, this.paused ? 0 : dt); c.restore(); this.overlay(c); return true;
  },
  overlay(c) {
    const { channel, volume } = this.shown; if (this.paused) { c.fillStyle = 'rgba(12,14,18,.55)'; c.beginPath(); c.arc(W / 2, H / 2, 46, 0, TAU); c.fill(); c.fillStyle = '#fff'; c.fillRect(W / 2 - 17, H / 2 - 20, 11, 40); c.fillRect(W / 2 + 6, H / 2 - 20, 11, 40); }
    if (channel > 0 && this.menu < 0) { c.globalAlpha = min(1, channel * 3); c.fillStyle = 'rgba(12,14,18,.74)'; const name = this.program(this.channel).name; c.font = `600 24px ${FONT}`; const w = c.measureText(name).width; box(c, 40, H - 98, w + 96, 56, 12); text(c, String(this.channel + 1), 66, H - 69, 28, '#fff', 700, 'center'); text(c, name, 96, H - 69, 24, '#e9e9e6', 600); c.globalAlpha = 1; }
    if (volume > 0) { c.globalAlpha = min(1, volume * 3); c.fillStyle = 'rgba(12,14,18,.74)'; box(c, W / 2 - 170, H - 82, 340, 44, 14); c.fillStyle = '#fff'; c.beginPath(); const x = W / 2 - 146, y = H - 60; c.moveTo(x, y - 5); c.lineTo(x + 6, y - 5); c.lineTo(x + 14, y - 12); c.lineTo(x + 14, y + 12); c.lineTo(x + 6, y + 5); c.lineTo(x, y + 5); c.fill(); if (this.muted) { c.strokeStyle = '#fff'; c.lineWidth = 3; c.lineCap = 'round'; c.beginPath(); c.moveTo(x + 21, y - 6); c.lineTo(x + 33, y + 6); c.moveTo(x + 33, y - 6); c.lineTo(x + 21, y + 6); c.stroke(); text(c, 'Muted', x + 48, y + 1, 18, '#fff', 500); } else { c.fillStyle = 'rgba(255,255,255,.25)'; box(c, x + 34, y - 4, 210, 8, 4); c.fillStyle = '#fff'; box(c, x + 34, y - 4, max(8, (210 * this.volume) / VOLUMES), 8, 4); text(c, String(this.volume), x + 284, y + 1, 18, '#fff', 600, 'right'); } c.globalAlpha = 1; }
  },
  /** The home screen: a card with a still of every channel. */
  home(c) {
    if (!this.cards?.whole) { const w = [0, 1, 2, 3].every((i) => this.program(i).whole?.() ?? true); if (w || !this.cards) { this.cards = [0, 1, 2, 3].map((i) => { const l = layer(W / 2, H / 2); l.scale(0.5, 0.5); this.program(i).draw(l, 6 + i, 0.016); return l.canvas; }); this.cards.whole = w; } }          // again when the photographs are there
    const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#23272d'); g.addColorStop(1, '#111316'); c.fillStyle = g; c.fillRect(0, 0, W, H); text(c, 'What would you like to watch?', 56, 92, 34, '#f2f0ea', 600);
    for (let i = 0; i < 4; i++) { const on = i === this.menu, w = on ? 212 : 196, x = 56 + i * 216 + (on ? -6 : 2), y = 200 - (on ? 6 : 0), h = w * 0.5625; c.save(); c.beginPath(); c.roundRect(x, y, w, h, 12); c.clip(); c.drawImage(this.cards[i], x, y, w, h); c.restore(); if (on) { c.strokeStyle = '#f2f0ea'; c.lineWidth = 4; c.beginPath(); c.roundRect(x - 4, y - 4, w + 8, h + 8, 15); c.stroke(); } text(c, this.program(i).name, x + 2, y + h + 28, 17, on ? '#fff' : '#a5a8ac', on ? 600 : 500); }
  },
};
