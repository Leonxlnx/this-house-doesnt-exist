// The game in the arcade cabinet of the loft: "Meteor Mile". No default export: arcade.js runs it, shows it and gives it its sounds.
// Everything is drawn into a frame buffer of 320 x 240 points like in 1982, no canvas is needed, so a test can play it too.
//
// Fly one mile through the rocks, then the next one, faster. Points: 50 for every hundredth of a mile, rocks 100 to 250, 50 for a close pass (doubled when several follow each other), 2000 for a full mile.
// Boost burns fuel and the way goes by faster, close passes fill the tank. The shield takes one hit and needs 20 seconds. One extra ship at 20000 points. Two players take turns.
export const W = 320, H = 240;
const { sin, cos, floor, min, max, abs, hypot, PI, sqrt, round } = Math, clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const rgb = (r, g, b) => ((255 << 24) | (b << 16) | (g << 8) | r) >>> 0;
const C = { night: rgb(9, 10, 18), cream: rgb(246, 227, 180), white: rgb(255, 250, 232), orange: rgb(234, 106, 28), gold: rgb(246, 166, 35), red: rgb(214, 59, 34), wine: rgb(118, 26, 30), grey: rgb(120, 124, 140), dim: rgb(58, 60, 78), blue: rgb(92, 172, 220), green: rgb(120, 200, 110), teal: rgb(40, 92, 120), r0: rgb(58, 44, 44), r1: rgb(104, 78, 68), r2: rgb(160, 122, 94), r3: rgb(218, 178, 138) };
const HEAT = [C.white, C.cream, C.gold, C.orange, C.red, C.wine];

// ================================================================ letters, 5 x 7, one number per column
const G = { 0: [62, 81, 73, 69, 62], 1: [0, 66, 127, 64, 0], 2: [66, 97, 81, 73, 70], 3: [33, 65, 69, 75, 49], 4: [24, 20, 18, 127, 16], 5: [39, 69, 69, 69, 57], 6: [60, 74, 73, 73, 48], 7: [1, 113, 9, 5, 3], 8: [54, 73, 73, 73, 54], 9: [6, 73, 73, 41, 30], A: [126, 17, 17, 17, 126], B: [127, 73, 73, 73, 54], C: [62, 65, 65, 65, 34], D: [127, 65, 65, 34, 28], E: [127, 73, 73, 73, 65], F: [127, 9, 9, 9, 1], G: [62, 65, 73, 73, 122], H: [127, 8, 8, 8, 127], I: [0, 65, 127, 65, 0], J: [32, 64, 65, 63, 1], K: [127, 8, 20, 34, 65], L: [127, 64, 64, 64, 64], M: [127, 2, 12, 2, 127], N: [127, 4, 8, 16, 127], O: [62, 65, 65, 65, 62], P: [127, 9, 9, 9, 6], Q: [62, 65, 81, 33, 94], R: [127, 9, 25, 41, 70], S: [70, 73, 73, 73, 49], T: [1, 1, 127, 1, 1], U: [63, 64, 64, 64, 63], V: [31, 32, 64, 32, 31], W: [63, 64, 56, 64, 63], X: [99, 20, 8, 20, 99], Y: [7, 8, 112, 8, 7], Z: [97, 81, 73, 69, 67], '.': [0, 96, 96, 0, 0], '-': [8, 8, 8, 8, 8], '!': [0, 0, 95, 0, 0], ':': [0, 54, 54, 0, 0], ',': [0, 80, 48, 0, 0], "'": [0, 5, 3, 0, 0], '/': [32, 16, 8, 4, 2] };

/** The picture: buf is RGBA, 32 bits a point. */
export class Picture {
  constructor() { this.buf = new Uint32Array(W * H); }
  clear(c) { this.buf.fill(c); }
  dot(x, y, c) { x |= 0; y |= 0; if (x >= 0 && y >= 0 && x < W && y < H) this.buf[y * W + x] = c; }
  box(x, y, w, h, c) { x = round(x); y = round(y); const x1 = min(W, x + w), y1 = min(H, y + h); for (let j = max(0, y); j < y1; j++) this.buf.fill(c, j * W + max(0, x), max(j * W + max(0, x), j * W + x1)); }
  frame(x, y, w, h, c) { this.box(x, y, w, 1, c); this.box(x, y + h - 1, w, 1, c); this.box(x, y, 1, h, c); this.box(x + w - 1, y, 1, h, c); }
  text(t, x, y, c, k = 1, align = 0, c2 = null) {
    const s = String(t).toUpperCase(); x = round(x - align * (s.length * 6 - 1) * k); y = round(y);
    for (const ch of s) { const g = G[ch]; if (g) for (let i = 0; i < 5; i++) for (let j = 0; j < 7; j++) if (g[i] & (1 << j)) this.box(x + i * k, y + j * k, k, k, c2 && j > 3 ? c2 : c); x += 6 * k; }
  }
  /** Sprite: {w, h, d: colours, 0 = clear}, middle at x, y. */
  put(s, x, y) { x = round(x - s.w / 2); y = round(y - s.h / 2); for (let j = 0; j < s.h; j++) { const yy = y + j; if (yy < 0 || yy >= H) continue; for (let i = 0; i < s.w; i++) { const c = s.d[j * s.w + i]; if (c && x + i >= 0 && x + i < W) this.buf[yy * W + x + i] = c; } } }
  ring(x, y, r, c, a0 = 0, a1 = PI * 2) { const n = max(8, round(r * 6)); for (let i = 0; i < n; i++) { const a = a0 + ((a1 - a0) * i) / n; this.dot(x + r * cos(a), y + r * sin(a), c); } }
}

// ================================================================ sprites
const rng = (s) => () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const TURN = 24, SIZES = [6, 11, 18];
/** Rocks: ball with bumps and craters, light from the upper left, TURN pictures of one turn. */
function rock(R, seed) {
  const r = rng(seed), b = [0, 1, 2, 3].map(() => [0.03 + 0.07 * r(), 2 + floor(r() * 5), r() * 6]), pits = Array.from({ length: 3 + floor(R / 3) }, () => { const a = r() * PI * 2, d = sqrt(r()) * 0.8; return [cos(a) * d, sin(a) * d, 0.12 + 0.22 * r()]; }), D = 2 * R + 5, out = [];
  for (let f = 0; f < TURN; f++) {
    const t = (f / TURN) * PI * 2, c = cos(t), s = sin(t), d = new Uint32Array(D * D);
    for (let j = 0; j < D; j++) for (let i = 0; i < D; i++) {
      const x = (i - D / 2 + 0.5) / R, y = (j - D / 2 + 0.5) / R, u = x * c + y * s, v = y * c - x * s, l = hypot(u, v), a = Math.atan2(v, u); let e = 0.97; for (const [h, k, p] of b) e += h * sin(a * k + p); if (l > e) continue;
      const q = l / e, nz = sqrt(max(0, 1 - q * q)); let g = -0.62 * (x / e) - 0.60 * (y / e) + 0.50 * nz; for (const [px, py, pr] of pits) { const k = hypot(u - px, v - py) / pr; if (k < 1) { const du = u - px, dv = v - py, wx = du * c - dv * s, wy = du * s + dv * c; g += -0.20 + (0.75 * (wx + wy)) / pr * k * 0.6; } } g += ((i * 7 + j * 13) % 5 === 0 ? 0.05 : 0);
      d[j * D + i] = g > 0.72 ? C.r3 : g > 0.38 ? C.r2 : g > 0.02 ? C.r1 : C.r0;
    }
    out.push({ w: D, h: D, d });
  }
  return out;
}
const pattern = (rows, map) => { const w = rows[0].length, d = new Uint32Array(w * rows.length); rows.forEach((r, j) => [...r].forEach((ch, i) => { d[j * w + i] = map[ch] ?? 0; })); return { w, h: rows.length, d }; };
const SHIP = ['.......w.......', '.......w.......', '......www......', '......wbw......', '.....wwbww.....', '.....wbbbw.....', '.....wbbbw.....', '....wwwbwww....', '....wowwwow....', '...wwowwwoww...', '..gwwowwwowwg..', '.gwrwowwwowrwg.', 'gwrrwowwwowrrwg', 'wrr.gwwwwwg.rrw', 'r...gg.d.gg...r', '....dd...dd....'];
let art = null;
const sprites = () => (art ??= { ship: pattern(SHIP, { w: C.cream, b: C.blue, o: C.orange, r: C.red, g: C.grey, d: C.dim }), small: pattern(['..w..', '..w..', '.wbw.', '.wow.', 'wwoww', 'r.w.r'], { w: C.cream, b: C.blue, o: C.orange, r: C.red }), rocks: SIZES.map((R, k) => [0, 1, 2].map((i) => rock(R, 31 + 7 * k + i))) });

// ================================================================ the game
export const TABLE = [['JES', 104900], ['MRK', 88420], ['NOR', 61200], ['THE', 9050], ['DAN', 4300]];
const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ.-!', MILE = 100, TOP = 16;                     // MILE: hundredths
const HINTS = ['INSERT COIN', 'ONE MILE. NO BRAKES.', 'CLOSE PASSES FILL THE TANK'];

export class Mile {
  constructor(seed = 1, table = null) {
    this.rand = rng(seed); this.table = (table ?? TABLE).map((x) => [...x]); this.credits = 0; this.sounds = []; this.t = 0; this.stars = Array.from({ length: 90 }, () => ({ x: this.rand() * W, y: this.rand() * H, z: 0.25 + 0.75 * this.rand() ** 2 })); this.mode = 'attract'; this.wait = 0; this.demo = true; this.players = []; this.now = 0; this.reset(); this.flash = 0;
  }
  say(n, k = 1) { if (!this.demo || n === 'coin') this.sounds.push([n, k]); }
  coin() { this.credits = min(99, this.credits + 1); this.sounds.push(['coin', 1]); if (this.mode === 'attract') this.wait = 0; }
  /** Starts with 1 or 2 players. false: not enough coins. */
  start(n = 1) { if (this.mode !== 'attract' && this.mode !== 'over') return false; if (this.credits < n) { this.sounds.push(['no', 1]); return false; } this.credits -= n; this.demo = false; this.players = Array.from({ length: n }, () => ({ score: 0, lives: 3, mile: 1, way: 0, extra: false })); this.now = 0; this.reset(); this.mode = 'ready'; this.wait = 2.2; this.say('start'); return true; }
  reset() { this.ship = { x: W / 2, y: H - 46, vx: 0, vy: 0, on: true }; this.rocks = []; this.shots = []; this.bits = []; this.words = []; this.fuel = 1; this.shield = 0; this.cool = 0; this.gun = 0; this.next = 0.6; this.chain = 0; this.chainT = 0; this.gate = null; this.speed = 1; }
  get p() { return this.players[this.now] ?? (this.ghost ??= { score: 0, lives: 3, mile: 1, way: 0, extra: false }); }
  get playing() { return this.mode !== 'attract' && this.mode !== 'over'; }
  add(n) { const p = this.p; p.score += n; if (!p.extra && p.score >= 20000) { p.extra = true; p.lives++; this.say('extra'); this.word('EXTRA SHIP', W / 2, 96, C.green); } }
  word(t, x, y, c = C.cream) { this.words.push({ t, x, y, c, a: 1.1 }); }

  /** in: {x, y: -1..1, fire, boost, shield: pressed now}. dt in seconds. */
  step(dt, inp) {
    dt = min(dt, 0.05); this.t += dt; this.flash = max(0, this.flash - dt); const demo = this.mode === 'attract'; if (demo) { this.wait += dt; inp = this.pilot(); if (this.wait > 34) { this.wait = 0; this.ghost = null; this.reset(); } }
    if (this.mode === 'name') { this.letters(dt, inp); return; } if (this.mode === 'over') { this.wait -= dt; this.drift(dt, 1); if (this.wait <= 0) this.toAttract(); return; }
    if (this.mode === 'ready') { this.wait -= dt; this.drift(dt, 1.4); if (this.wait <= 0) this.mode = 'fly'; return; }
    if (this.mode === 'dead') { this.wait -= dt; this.drift(dt, 0.5); this.move(dt, 0.5); if (this.wait <= 0) this.after(); return; }
    this.fly(dt, inp);
  }
  toAttract() { this.mode = 'attract'; this.demo = true; this.wait = 0; this.ghost = null; this.players = []; this.reset(); }
  drift(dt, k) { for (const s of this.stars) { s.y += (30 + 150 * s.z) * k * dt; if (s.y > H) { s.y -= H; s.x = this.rand() * W; } } }

  fly(dt, inp) {
    const p = this.p, s = this.ship, r = this.rand, hard = 1 + 0.22 * (p.mile - 1) + 0.25 * (p.way / MILE); const boost = inp.boost && this.fuel > 0.01; this.fuel = clamp(this.fuel + (boost ? -0.30 : 0.018) * dt, 0, 1); this.speed += ((boost ? 1.75 : 1) - this.speed) * min(1, dt * 6); if (boost && !this.boosting) this.say('boost'); this.boosting = boost;
    s.vx += (inp.x * 150 - s.vx) * min(1, dt * 14); s.vy += (inp.y * 105 - s.vy) * min(1, dt * 14); s.x = clamp(s.x + s.vx * dt, 9, W - 9); s.y = clamp(s.y + s.vy * dt, 90, H - 22); this.drift(dt, this.speed * hard ** 0.5);
    if (this.cool > 0) this.cool -= dt; if (this.shield > 0) this.shield -= dt; if (inp.shield && this.cool <= 0) { this.shield = 4; this.cool = 20; this.say('shield'); }
    this.gun -= dt; if (inp.fire && this.gun <= 0 && this.shots.length < 5) { this.gun = 0.17; this.shots.push({ x: s.x, y: s.y - 10 }); this.say('fire'); }
    const w0 = floor(p.way); p.way += dt * 1.45 * this.speed * hard ** 0.35; if (floor(p.way) > w0) this.add(50 * p.mile);
    if (p.way > MILE - 7 && !this.gate) this.gate = { y: -30 }; if (this.gate) { this.gate.y += 78 * this.speed * hard ** 0.5 * dt; }
    if (p.way >= MILE && (!this.gate || this.gate.y > s.y)) { p.way = 0; p.mile++; this.gate = null; this.add(2000 * (p.mile - 1)); this.fuel = 1; this.cool = 0; this.flash = 0.25; this.say('mile'); this.word(`MILE ${p.mile - 1} DONE`, W / 2, 84, C.gold); for (const q of this.rocks) this.burst(q.x, q.y, 6); this.rocks.length = 0; this.next = 1.6; }
    if ((this.next -= dt * this.speed) <= 0) { this.next = (0.30 + 0.42 * r()) / hard; const k = r() < 0.18 ? 2 : r() < 0.55 ? 1 : 0; this.spawn(k, r() * W, -26, (r() - 0.5) * 46 * hard ** 0.5, 52 + 46 * r()); }
    for (const q of this.shots) q.y -= 330 * dt; this.shots = this.shots.filter((q) => q.y > TOP); if ((this.chainT -= dt) < 0) this.chain = 0; this.move(dt, this.speed * hard ** 0.5); this.hits(); }
  spawn(k, x, y, vx, vy) { this.rocks.push({ k, x, y, vx, vy, a: this.rand() * TURN, w: (this.rand() - 0.5) * 14, s: floor(this.rand() * 3), hp: k === 2 ? 3 : k + 1, near: false }); }
  move(dt, k) {
    for (const q of this.rocks) { q.x += q.vx * dt; q.y += (q.vy + 40 * (k - 1)) * k * dt; q.a += q.w * dt; if (q.x < -24 || q.x > W + 24) q.vx = -q.vx; } this.rocks = this.rocks.filter((q) => q.y < H + 24);
    for (const b of this.bits) { b.x += b.vx * dt; b.y += b.vy * dt; b.a -= dt; } this.bits = this.bits.filter((b) => b.a > 0); for (const w of this.words) { w.y -= 14 * dt; w.a -= dt; } this.words = this.words.filter((w) => w.a > 0);
  }
  burst(x, y, n, k = 1) { for (let i = 0; i < n; i++) { const a = this.rand() * PI * 2, v = (20 + 90 * this.rand()) * k; this.bits.push({ x, y, vx: cos(a) * v, vy: sin(a) * v, a: 0.3 + 0.5 * this.rand(), c: this.rand() < 0.4 ? 1 : 0 }); } }
  hits() {
    const s = this.ship, out = [];
    for (const q of this.rocks) {
      const R = SIZES[q.k]; let gone = false; for (const b of this.shots) if (!b.off && hypot(b.x - q.x, b.y - q.y) < R + 2) { b.off = true; if (--q.hp <= 0) { gone = true; break; } this.burst(b.x, b.y, 3); this.say('chip'); }
      const d = hypot(s.x - q.x, (s.y - q.y) * 0.9); if (!gone && d < R + 5) { if (this.shield > 0) { gone = true; this.shield = min(this.shield, 0.35); this.say('save'); } else { this.die(); return; } } else if (!gone && !q.near && d < R + 14) { q.near = true; this.chain = min(8, this.chainT > 0 ? this.chain * 2 : 1); this.chainT = 2.2; this.add(50 * this.chain); this.fuel = min(1, this.fuel + 0.10); this.word(`CLOSE ${50 * this.chain}`, s.x, s.y - 22, C.blue); this.say('close', this.chain); }
      if (gone) { this.add([100, 150, 250][q.k]); this.burst(q.x, q.y, 6 + 6 * q.k); this.say('boom', q.k); if (q.k) for (const m of [-1, 1]) this.spawnLater(out, q, m); } else out.push(q);
    }
    this.rocks = out; this.shots = this.shots.filter((b) => !b.off);
  }
  spawnLater(out, q, m) { const l = this.rocks; this.rocks = out; this.spawn(q.k - 1, q.x + m * SIZES[q.k - 1], q.y, q.vx * 0.5 + m * (24 + 30 * this.rand()), q.vy * 0.95); this.rocks = l; }
  die() { const s = this.ship; s.on = false; this.burst(s.x, s.y, 46, 1.3); this.flash = 0.12; this.say('die'); if (this.mode === 'attract') { this.wait = 0; this.ghost = null; this.reset(); return; } this.p.lives--; this.mode = 'dead'; this.wait = 1.8; }
  after() {
    const p = this.p; if (p.lives <= 0 && !p.done) { p.done = true; if (p.score > this.table.at(-1)[1]) { this.mode = 'name'; this.name = [0, 0, 0]; this.at = 0; this.wait = 25; this.was = {}; return; } }
    const n = this.players.length; for (let i = 1; i <= n; i++) { const k = (this.now + i) % n; if (this.players[k].lives > 0) { this.now = k; this.reset(); this.mode = 'ready'; this.wait = 1.6; return; } } this.mode = 'over'; this.wait = 6; this.say('over');
  }
  letters(dt, inp) {
    this.wait -= dt; this.drift(dt, 0.6); const w = this.was, hit = (k, on) => { const t = w[k] ?? -1; if (!on) { w[k] = -1; return false; } if (t < 0) { w[k] = 0.32; return true; } if ((w[k] -= dt) <= 0) { w[k] = 0.10; return true; } return false; }, n = LETTERS.length;
    if (hit('u', inp.y < -0.5 || inp.x > 0.5)) { this.name[this.at] = (this.name[this.at] + 1) % n; this.say('tick'); } if (hit('d', inp.y > 0.5 || inp.x < -0.5)) { this.name[this.at] = (this.name[this.at] + n - 1) % n; this.say('tick'); }
    if (hit('f', inp.fire) || this.wait <= 0) { this.say('ok'); if (++this.at > 2 || this.wait <= 0) { this.table.push([this.name.map((i) => LETTERS[i]).join(''), this.p.score]); this.table.sort((a, b) => b[1] - a[1]); this.table.length = 5; this.saved = true; this.after(); } }
  }
  /** Who flies while nobody plays. */
  pilot() { const s = this.ship; let x = 0, y = 0; for (const q of this.rocks) { const dy = s.y - q.y; if (dy < -20 || dy > 92) continue; const dx = s.x - q.x, r = SIZES[q.k] + 20; if (abs(dx) < r) x += (dx >= 0 ? 1 : -1) * (1.6 - abs(dx) / r) * (1.3 - dy / 100); } x += clamp((W / 2 - s.x) / 160, -0.35, 0.35); y = clamp((H - 52 - s.y) / 40, -0.5, 0.5); const fire = this.rocks.some((q) => abs(q.x - s.x) < SIZES[q.k] + 3 && q.y < s.y - 20 && q.y > 24); return { x: clamp(x, -1, 1), y, fire, boost: false, shield: this.rocks.some((q) => hypot(q.x - s.x, q.y - s.y) < SIZES[q.k] + 9) }; }

  // ================================================================ picture
  draw(g) {
    const S = sprites(), p = this.p, blink = (hz) => floor(this.t * hz) % 2 === 0, titles = this.mode === 'attract' && this.wait < 9, board = this.mode === 'over' || (this.mode === 'attract' && this.wait >= 9 && this.wait < 17); g.clear(this.flash > 0 && blink(20) ? C.wine : C.night);
    for (const s of this.stars) { const c = s.z > 0.75 ? C.cream : s.z > 0.45 ? C.grey : C.dim; g.dot(s.x, s.y, c); if (this.speed > 1.25 && s.z > 0.4) g.box(s.x, s.y - 5 * s.z * this.speed, 1, floor(5 * s.z * this.speed), C.dim); }
    if (titles) { this.title(g, S); return; } if (this.mode === 'name') { this.entry(g); return; }
    if (this.gate) { const y = this.gate.y; for (let x = 0; x < W; x += 16) { g.box(x, y, 8, 5, C.cream); g.box(x + 8, y, 8, 5, C.red); g.box(x, y + 5, 8, 5, C.red); g.box(x + 8, y + 5, 8, 5, C.cream); } g.box(0, y - 2, W, 1, C.gold); g.box(0, y + 11, W, 1, C.gold); }
    for (const q of this.shots) { g.box(q.x - 1, q.y - 3, 2, 6, C.gold); g.dot(q.x, q.y - 4, C.white); } for (const q of this.rocks) g.put(S.rocks[q.k][q.s][((floor(q.a) % TURN) + TURN) % TURN], q.x, q.y);
    const s = this.ship; if (s.on && this.mode !== 'dead' && !board) { const f = 5 + 5 * this.speed + 3 * sin(this.t * 60); for (const dx of [-3, 3]) for (let i = 0; i < f; i++) g.box(s.x + dx - (i < f * 0.5 ? 1 : 0), s.y + 8 + i, i < f * 0.5 ? 2 : 1, 1, HEAT[min(5, floor((i / f) * 5))]); g.put(S.ship, s.x, s.y); if (this.shield > 0 && (this.shield > 1 || blink(12))) { g.ring(s.x, s.y, 13, C.blue); g.ring(s.x, s.y, 14, C.teal); } }
    for (const b of this.bits) { const c = b.c ? HEAT[min(5, floor((0.8 - b.a) * 7))] : b.a > 0.35 ? C.r2 : C.r0; g.box(b.x, b.y, b.a > 0.3 ? 2 : 1, b.a > 0.3 ? 2 : 1, c); } for (const w of this.words) g.text(w.t, w.x, w.y, w.a > 0.3 || blink(16) ? w.c : C.dim, 1, 0.5);
    // the line on top, tank and shield below
    g.box(0, 0, W, TOP - 2, C.night); g.text(this.players.length > 1 ? `${this.now + 1}UP` : 'SCORE', 6, 4, C.orange); g.text(String(p.score), this.players.length > 1 ? 30 : 42, 4, C.white); g.text('HIGH', 132, 4, C.orange); g.text(String(max(this.table[0][1], p.score)), 160, 4, C.white); g.text(`MILE ${p.mile}`, W - 8, 4, C.cream, 1, 1);
    const y = H - 9; g.box(0, H - 14, W, 14, C.night); for (let i = 0; i < min(5, p.lives - (this.mode === 'attract' ? 1 : 0)); i++) g.put(S.small, 10 + i * 9, y + 2); g.text('FUEL', 66, y - 1, this.fuel < 0.2 && blink(6) ? C.red : C.grey); g.frame(92, y - 1, 52, 7, C.dim); g.box(94, y + 1, round(48 * this.fuel), 3, this.fuel < 0.2 ? C.red : C.gold); g.text('SHIELD', 154, y - 1, C.grey); g.frame(192, y - 1, 32, 7, C.dim); g.box(194, y + 1, round(28 * clamp(1 - this.cool / 20, 0, 1)), 3, this.cool <= 0 ? C.blue : C.teal);
    g.frame(234, y - 1, 80, 7, C.dim); g.box(236, y + 1, round((76 * p.way) / MILE), 3, C.orange); g.box(236 + round((76 * p.way) / MILE), y - 1, 1, 7, C.white);
    if (this.mode === 'ready') { g.text(this.players.length > 1 ? `PLAYER ${this.now + 1}` : `MILE ${p.mile}`, W / 2, 98, C.cream, 2, 0.5); if (blink(4)) g.text('GET READY', W / 2, 122, C.gold, 1, 0.5); }
    if (board) this.board(g); if (this.mode === 'over') g.text('GAME OVER', W / 2, 34, C.red, 2, 0.5, C.orange);
    if (this.mode === 'attract') { if (!board) g.text('DEMO', W / 2, 40, C.dim, 1, 0.5); if (blink(2)) g.text(this.credits ? 'PRESS 1 PLAYER' : 'INSERT COIN', W / 2, 196, C.gold, 1, 0.5); }
    if (this.mode === 'attract' || this.mode === 'over') g.text(`CREDIT ${this.credits}`, W - 8, 218, C.grey, 1, 1);
  }
  title(g, S) {
    const t = this.wait, y = 58 - 60 * max(0, 1 - t * 1.6) ** 2; for (let i = 0; i < 46; i++) { const u = i / 45, x = 60 + 262 * u, h = 30 * (1 - 0.55 * u) + 3 * sin(this.t * 9 + i); for (let k = 0; k < 5; k++) { const hh = h * (1 - k * 0.19); g.box(x, y + 22 - 34 * u - hh / 2, 6, round(hh), HEAT[5 - k]); } } g.put(S.rocks[2][0][floor(this.t * 9) % TURN], 52, y + 24);
    for (const [c, d] of [[C.wine, 3], [C.red, 2]]) { g.text('METEOR', 164 + d, y + d, c, 4, 0.5); g.text('MILE', 196 + d, y + 34 + d, c, 4, 0.5); } g.text('METEOR', 164, y, C.white, 4, 0.5, C.gold); g.text('MILE', 196, y + 34, C.white, 4, 0.5, C.gold);
    g.text(HINTS[1], W / 2, 142, C.cream, 1, 0.5); if (floor(this.t * 2) % 2 === 0) g.text(this.credits ? (this.credits > 1 ? 'PRESS 1 OR 2 PLAYERS' : 'PRESS 1 PLAYER') : HINTS[0], W / 2, 172, C.gold, 1, 0.5); g.text('1 COIN 1 PLAY', W / 2, 190, C.grey, 1, 0.5); g.text(`CREDIT ${this.credits}`, W - 8, 226, C.grey, 1, 1); g.text('DORSEY 1982', 8, 226, C.dim);
  }
  board(g) { g.box(66, 56, 188, 124, C.night); g.frame(66, 56, 188, 124, C.orange); g.text('BEST PILOTS', W / 2, 64, C.gold, 1, 0.5); this.table.forEach(([n, s], i) => { const y = 82 + i * 18, c = [C.white, C.cream, C.gold, C.orange, C.red][i]; g.text(String(i + 1), 84, y, c, 1); g.text(n, 108, y, c, 2); g.text(String(s), 240, y, c, 2, 1); }); }
  entry(g) { const y = 104; g.text('A NEW BEST PILOT', W / 2, 40, C.gold, 1, 0.5); g.text(String(this.p.score), W / 2, 58, C.white, 2, 0.5); this.name.forEach((i, k) => { const x = 104 + k * 44; if (k !== this.at || floor(this.t * 6) % 4) g.text(LETTERS[i], x, y, k === this.at ? C.white : C.cream, 5, 0, k === this.at ? C.gold : null); g.box(x, y + 40, 25, 2, k === this.at ? C.orange : C.dim); }); g.text('STICK PICKS, FIRE TAKES', W / 2, 172, C.grey, 1, 0.5); g.text(String(max(0, floor(this.wait))), W / 2, 190, C.dim, 1, 0.5); }
}
