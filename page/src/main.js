// The page: unpacks the house, draws it, lets somebody walk in it. Nothing is asked from anywhere.
import { createHouse } from './house.js';
import { Phone } from './phone.js';
import { KIND, bytes } from './unpack.js';

const EYE = 1.66, WALK = 1.5, FAST = 3, BODY = 0.2, NEAR = 0.03, FAR = 900, $ = (id) => document.getElementById(id), clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const touchy = (() => { try { return matchMedia('(hover: none) and (pointer: coarse)').matches; } catch { return false; } })();

export function start(SET) {
  const log = (globalThis.__house = { t: {}, long: 0, errors: [] }), now = () => performance.now(), canvas = $('view'), veil = $('veil'), bar = $('bar'), say = $('help'), t0 = now();
  const fail = (text) => { $('word').textContent = text; bar.parentNode.style.display = 'none'; };
  const ratio = { now: Math.min(globalThis.devicePixelRatio || 1, touchy ? 1.5 : 1.25), least: 0.6 }, wide = () => Math.max(1, Math.round(innerWidth * ratio.now)), high = () => Math.max(1, Math.round(innerHeight * ratio.now)); canvas.width = wide(); canvas.height = high();
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: true, depth: true, stencil: false, powerPreference: 'high-performance' }); if (!gl) { fail('This browser cannot draw the house. It needs WebGL 2.'); return null; }
  const house = createHouse({ gl, index: SET.index, layers: SET.layers, look: { maxExposure: 1300 }, report: (w, e) => { log.errors.push(`${w}: ${e?.message ?? e}`); } }); house.begin();
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); veil.classList.remove('away'); fail('The graphics card has let go of the house. Load the page again.'); lost = true; }); let lost = false;

  // ---- unpacking: in workers when they are allowed, otherwise here, a few milliseconds at a time
  const jobs = new Map(), waiting = [], hands = []; let nr = 0, mode = 'ask', slices = [];
  const here = () => { if (mode === 'here') return; mode = 'here'; for (const h of hands.splice(0)) { try { h.w.terminate(); } catch { /* it never was one */ } if (h.job) waiting.unshift(h.job); } waiting.sort((a, b) => a.nr - b.nr); turn(); };
  function crew() {
    try {
      const url = URL.createObjectURL(new Blob([$('unpack').textContent], { type: 'text/javascript' })), many = clamp((navigator.hardwareConcurrency || 4) - 1, 1, touchy ? 2 : 3); let up = false;
      const hire = () => { const w = new Worker(url), h = { w, job: null, up: false }; w.onmessage = ({ data }) => { if (!h.up) { h.up = true; if (!up) { up = true; mode = 'crew'; for (let i = 1; i < many; i++) hire(); } next(h); return; } const j = h.job; h.job = null; if (data.error) j.no(new Error(data.error)); else j.ok(data.r); next(h); }; w.onerror = (e) => { e.preventDefault?.(); if (!h.up) { if (!up) here(); } else if (h.job) { const j = h.job; h.job = null; j.no(new Error(e.message)); } }; hands.push(h); }; hire();      // the first one says whether there may be any
      setTimeout(() => { if (!up) here(); }, 2500);
    } catch { here(); }
  }
  const next = (h) => { if (h.job || !h.up || !waiting.length) return; const j = (h.job = waiting.shift()); h.w.postMessage({ nr: j.nr, kind: j.kind, s: j.s }); j.s = null; };
  /** In the page: one block after the other, 9 ms, then a picture. */
  let turning = false; const breathe = () => new Promise((ok) => { const c = new MessageChannel(); c.port1.onmessage = () => { c.port1.close(); ok(); }; c.port2.postMessage(0); }), frame = () => new Promise((ok) => (document.hidden ? setTimeout(ok, 4) : requestAnimationFrame(() => ok())));
  async function turn() { if (turning) return; turning = true; while (waiting.length) { const j = waiting.shift(); try { const g = work(j.kind, j.s); let r, t = now(); do { r = g.next(); const d = now() - t; if (d > (shown ? 9 : 40)) { log.long = Math.max(log.long, d); await (shown ? frame() : breathe()); t = now(); } } while (!r.done); j.ok(r.value); } catch (e) { j.no(e); } } turning = false; }
  function* work(kind, s) { return yield* KIND[kind](yield* bytes(s)); }
  const unpack = (kind, s) => new Promise((ok, no) => { waiting.push({ nr: ++nr, kind, s, ok, no }); if (mode === 'here') turn(); else for (const h of hands) next(h); });

  // ---- the blocks of the page, in their order, as they arrive
  let done = 0, shown = false, floors = null, spawn = null; const total = SET.blocks.length, there = new Set(), first = new Set(SET.first), step1 = () => { done++; const n = [...first].filter((x) => there.has(x)).length; bar.style.transform = `scaleX(${n / first.size})`; };
  async function image(p) { const b = new Blob([p.data], { type: 'image/webp' }); if (globalThis.createImageBitmap) try { return { ...p, data: null, image: await createImageBitmap(b, { premultiplyAlpha: 'premultiply', colorSpaceConversion: 'none' }) }; } catch { try { return { ...p, data: null, image: await createImageBitmap(b) }; } catch { /* then as an element */ } } const i = new Image(), u = URL.createObjectURL(b); i.src = u; await i.decode(); URL.revokeObjectURL(u); return { ...p, data: null, image: i }; }
  async function got(id) {
    const el = $(`b-${id}`), s = el.textContent; el.remove(); const kind = KIND[id] ? id : 'room';
    try {
      const r = await unpack(kind, s); if (kind === 'sun') house.sun(r); else if (kind === 'air') { house.air(r.words); floors = r.floors; place(SET.rooms[0], true); }
      else { r.pics = await Promise.all(r.pics.map(image)); await house.add(id, r); }
      there.add(id); log.t[id] = Math.round(now()); step1(); list(); open();
    } catch (e) { log.errors.push(`${id}: ${e?.stack ?? e}`); if (first.has(id)) fail('The house could not be unpacked.'); }
  }
  function open() { if (shown || lost || !house.built() || [...first].some((x) => !there.has(x))) return; shown = true; log.t.first = Math.round(now()); log.waited = Math.round(now() - t0); requestAnimationFrame(() => requestAnimationFrame(() => { veil.classList.add('away'); setTimeout(() => veil.remove(), 700); $('rooms').classList.add('on'); help(); })); }

  // ---- the person
  const pose = { x: 5.8, y: 0, z: -1.2, yaw: 0, pitch: 0 }, vel = { x: 0, z: 0 }, eye = { x: 0, y: 0, z: 0 }, phone = new Phone(), q = [0, 0, 0, 1], V = new Float32Array(16), Pm = new Float32Array(16), at = [0, 0, 0], view = { view: V, proj: Pm, eye: at, ids: null, dt: 0 }; let phase = 0, foot = 0, room = SET.rooms[0].id, last = 0, cut = false;
  const height = (f, i) => f.y + (f.data[i] - 1) * f.unit;
  /** The floor under a place, the one nearest to where the feet are: {f, y, d: metres to the next thing in the way}. */
  function ground(x, z, y, reach = 0.5) { let best = null; for (const f of floors ?? []) { const u = (x - f.x) / f.cell, v = (z - f.z) / f.cell, i = Math.floor(u), j = Math.floor(v); if (i < 1 || j < 1 || i >= f.w - 1 || j >= f.h - 1) continue; const k = j * f.w + i; if (!f.data[k]) continue; const h = height(f, k); if (Math.abs(h - y) > reach) continue; const a = clamp(u - 0.5, 0, f.w - 2), b = clamp(v - 0.5, 0, f.h - 2), i0 = Math.floor(a), j0 = Math.floor(b), fx = a - i0, fy = b - j0, o = j0 * f.w + i0, n = f.near, n0 = n[o], n1 = n[o + 1], n2 = n[o + f.w], n3 = n[o + f.w + 1], d = ((n0 * (1 - fx) + n1 * fx) * (1 - fy) + (n2 * (1 - fx) + n3 * fx) * fy) * 0.1 - 0.5; if (!best || d > best.d) best = { f, y: h, d, gx: (n1 - n0) * (1 - fy) + (n3 - n2) * fy, gz: (n2 - n0) * (1 - fx) + (n3 - n1) * fx }; } if (best) best.d *= best.f.cell; return best; }
  function move(dx, dz) {
    if (!floors) return; const n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / 0.04)); for (let i = 0; i < n; i++) {
      let x = pose.x + dx / n, z = pose.z + dz / n, g = ground(x, z, foot); if (!g) { g = ground(x, pose.z, foot); if (g) z = pose.z; else { g = ground(pose.x, z, foot); if (g) x = pose.x; else { vel.x = vel.z = 0; return; } } }
      for (let k = 0; k < 3 && g && g.d < BODY; k++) { const l = Math.hypot(g.gx, g.gz); if (l < 1e-3) break; const s = Math.min(BODY - g.d, 0.03), X = x + (g.gx / l) * s, Z = z + (g.gz / l) * s, m = ground(X, Z, foot); if (!m) break; x = X; z = Z; g = m; } if (!g) return; const was = ground(pose.x, pose.z, foot); if (g.d < BODY * 0.55 && (!was || g.d < was.d)) return; pose.x = x; pose.z = z; foot = g.y;
    }
  }
  let held = null; // the place one jumped to: its name stays until one walks away from it
  function place(r, still = false) { const [x, z, tx, tz, y = 0, pitch = -0.08] = r.at; pose.x = x; pose.z = z; let g = ground(x, z, y, 1.2); for (let k = 0; k < 12 && g && g.d < BODY; k++) { const l = Math.hypot(g.gx, g.gz); if (l < 1e-3) break; const m = ground(pose.x + (g.gx / l) * 0.05, pose.z + (g.gz / l) * 0.05, g.y); if (!m) break; pose.x += (g.gx / l) * 0.05; pose.z += (g.gz / l) * 0.05; g = m; } foot = pose.y = g ? g.y : y; pose.yaw = Math.atan2(x - tx, z - tz); pose.pitch = pitch; vel.x = vel.z = 0; phone.reset(pose.yaw, pose.pitch); house.jump(); room = r.id; held = { id: r.id, x: pose.x, z: pose.z }; cut = true; idle = 0; if (!still) mark(); }
  const inside = () => { const h = pose.y + 1, id = SET.index.boxes.find((b) => pose.x > b[0] && pose.x < b[3] && h > b[1] && h < b[4] && pose.z > b[2] && pose.z < b[5])?.[6] ?? (pose.z > -4 ? 'ext_street' : 'ext_yard'); return id === 'f1_foyer' && pose.y > 1.9 && SET.see.f2_hall ? 'f2_hall' : id; };      // the foyer is two floors high

  // ---- keys, mouse, fingers
  const down = new Set(), acc = { x: 0, y: 0 }, stick = { x: 0, y: 0 }, fingers = new Map(); let locked = false, refused = false, drag = null, idle = 0, walked = 0;
  const KEYS = { KeyW: 'f', ArrowUp: 'f', KeyS: 'b', ArrowDown: 'b', KeyA: 'l', ArrowLeft: 'l', KeyD: 'r', ArrowRight: 'r', ShiftLeft: 's', ShiftRight: 's' };
  addEventListener('keydown', (e) => { if (e.ctrlKey || e.metaKey || e.altKey) return; const k = KEYS[e.code]; if (k) { if (e.target?.closest?.('#rooms') && e.code.startsWith('Arrow')) return; down.add(k); e.preventDefault(); idle = 0; } else if (e.code === 'Escape') shut(); });
  addEventListener('keyup', (e) => { const k = KEYS[e.code]; if (k) down.delete(k); }); addEventListener('blur', () => { down.clear(); drag = null; });
  document.addEventListener('pointerlockchange', () => { locked = document.pointerLockElement === canvas; if (!locked) down.clear(); });
  document.addEventListener('pointerlockerror', () => { refused = true; });
  const lock = () => { if (refused || locked || !canvas.requestPointerLock) return; try { const p = canvas.requestPointerLock(); p?.catch?.(() => { refused = true; }); } catch { refused = true; } };
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('pointerdown', (e) => {
    globalThis.focus?.(); canvas.focus({ preventScroll: true }); shut(); idle = 0; if (e.pointerType === 'touch') { fingers.set(e.pointerId, { x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, left: e.clientX < innerWidth * 0.5 }); try { canvas.setPointerCapture(e.pointerId); } catch { /* it goes on without */ } return; }
    if (!locked && e.button === 0) { drag = { x: e.clientX, y: e.clientY, far: 0 }; try { canvas.setPointerCapture(e.pointerId); } catch { /* it goes on without */ } }
  });
  addEventListener('pointermove', (e) => {
    const f = fingers.get(e.pointerId); if (f) { if (!f.left) { acc.x += (e.clientX - f.x) * 1.9; acc.y += (e.clientY - f.y) * 1.9; } f.x = e.clientX; f.y = e.clientY; idle = 0; return; }
    if (locked) { if (Math.abs(e.movementX) < 500 && Math.abs(e.movementY) < 500) { acc.x += e.movementX; acc.y += e.movementY; } idle = 0; } else if (drag) { const x = e.clientX - drag.x, y = e.clientY - drag.y; drag.far += Math.abs(x) + Math.abs(y); acc.x -= x * 1.5; acc.y -= y * 1.5; drag.x = e.clientX; drag.y = e.clientY; idle = 0; }
  });
  const up = (e) => { fingers.delete(e.pointerId); if (drag && e.pointerType !== 'touch') { const d = drag; drag = null; if (e.type === 'pointerup' && d.far < 6) lock(); } }; addEventListener('pointerup', up); addEventListener('pointercancel', up);

  function step(dt) {
    pose.yaw -= acc.x * 0.0021; pose.pitch = clamp(pose.pitch - acc.y * 0.0021, -1.5, 1.5); const turned = acc.x || acc.y; acc.x = acc.y = 0; stick.x = stick.y = 0; for (const f of fingers.values()) if (f.left) { stick.x += (f.x - f.x0) / 55; stick.y -= (f.y - f.y0) / 55; }
    let mx = (down.has('r') ? 1 : 0) - (down.has('l') ? 1 : 0) + stick.x, my = (down.has('f') ? 1 : 0) - (down.has('b') ? 1 : 0) + stick.y; const l = Math.hypot(mx, my); if (l > 1) { mx /= l; my /= l; } const top = (down.has('s') || l > 1.7 ? FAST : WALK) * (my < 0 ? 0.75 : 1), sn = Math.sin(pose.yaw), cs = Math.cos(pose.yaw), wx = (-sn * my + cs * mx) * top, wz = (-cs * my - sn * mx) * top, a = 1 - Math.exp(-dt * (l ? 9 : 12));
    vel.x += (wx - vel.x) * a; vel.z += (wz - vel.z) * a; if (Math.hypot(vel.x, vel.z) < 0.01) vel.x = vel.z = 0; const x0 = pose.x, z0 = pose.z; if (vel.x || vel.z) move(vel.x * dt, vel.z * dt); const v = Math.hypot(pose.x - x0, pose.z - z0) / Math.max(dt, 1e-4); phase += (v * dt) / 0.72; walked += v * dt; if (v > 0.05 || turned || l) idle = 0; else idle += dt;
    pose.y += (foot - pose.y) * (1 - Math.exp(-dt * 11)); if (Math.abs(foot - pose.y) < 5e-4) pose.y = foot;
    const h = phone.update(dt, { yaw: pose.yaw, pitch: pose.pitch, amount: SET.calm ? 0 : 0.8, speed: clamp(v / WALK, 0, 1.7), phase, moving: v > 0.05 || !!turned, sway: 0, lean: 0, bow: 0, effort: 0, seated: false }), c1 = Math.cos(h.pitch / 2), s1 = Math.sin(h.pitch / 2), c2 = Math.cos(h.yaw / 2), s2 = Math.sin(h.yaw / 2), c3 = Math.cos(h.roll / 2), s3 = Math.sin(h.roll / 2);
    q[0] = s1 * c2 * c3 + c1 * s2 * s3; q[1] = c1 * s2 * c3 - s1 * c2 * s3; q[2] = c1 * c2 * s3 - s1 * s2 * c3; q[3] = c1 * c2 * c3 + s1 * s2 * s3; eye.x = pose.x + cs * h.side - sn * h.fwd; eye.y = pose.y + EYE + h.up; eye.z = pose.z - sn * h.side - cs * h.fwd; if (walked > 1.5) quiet();
  }
  function camera() {
    const w = wide(), h = high(); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; } const aspect = w / h, t = Math.tan((76 * Math.PI) / 360), tan = aspect >= 1 ? t / aspect : t * 0.92, f = 1 / tan; Pm.fill(0); Pm[0] = f / aspect; Pm[5] = f; Pm[10] = (FAR + NEAR) / (NEAR - FAR); Pm[11] = -1; Pm[14] = (2 * FAR * NEAR) / (NEAR - FAR);
    const [x, y, z, W] = q, r = [1 - 2 * (y * y + z * z), 2 * (x * y + z * W), 2 * (x * z - y * W), 2 * (x * y - z * W), 1 - 2 * (x * x + z * z), 2 * (y * z + x * W), 2 * (x * z + y * W), 2 * (y * z - x * W), 1 - 2 * (x * x + y * y)]; for (let c = 0; c < 3; c++) { V[c * 4] = r[c]; V[c * 4 + 1] = r[3 + c]; V[c * 4 + 2] = r[6 + c]; V[c * 4 + 3] = 0; } for (let k = 0; k < 3; k++) V[12 + k] = -(r[k * 3] * eye.x + r[k * 3 + 1] * eye.y + r[k * 3 + 2] * eye.z); V[15] = 1; at[0] = eye.x; at[1] = eye.y; at[2] = eye.z;
  }
  // ---- one picture after the other; none while nothing moves
  const pace = { sum: 0, n: 0, still: 0, k: '' };
  function tick(t) {
    requestAnimationFrame(tick); if (lost || document.hidden) { last = 0; return; } const real = last ? (t - last) / 1000 : 0, dt = clamp(real, 0, 0.1); last = t; if (!shown) { open(); return; } log.gap = Math.max(log.gap ?? 0, real * 1000);
    step(dt); const k = `${innerWidth}x${innerHeight} ${there.size} ${done}`; if (k !== pace.k) { pace.k = k; pace.still = 0; } if (idle > 6 && !cut) { pace.still++; if (pace.still > 90) return; } else pace.still = 0; const zone = inside(); if (held && Math.hypot(pose.x - held.x, pose.z - held.z) > 0.8) held = null; const id = held?.id ?? zone; if (id !== room) { room = id; mark(); }
    camera(); view.ids = SET.see[zone] ?? null; view.dt = dt; cut = false; log.drawn = house.draw(view); log.frames = (log.frames ?? 0) + 1;
    // too slow: fewer points, once everything is there
    if (done === total && !log.fixed && real > 0) { pace.sum += real; if (++pace.n >= 45) { const m = pace.sum / pace.n; pace.sum = pace.n = 0; pace.slow = m > 0.026 ? (pace.slow ?? 0) + 1 : 0; if (pace.slow >= 2 && ratio.now > ratio.least) { pace.slow = 0; ratio.now = Math.max(ratio.least, ratio.now * 0.82); } } }
  }

  // ---- the few words
  const btn = $('where'), box = $('list'); let opened = false; const items = SET.rooms.map((r) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = r.name; b.onclick = () => { place(r); shut(); canvas.focus({ preventScroll: true }); }; box.append(b); return { r, b }; });
  const named = (id) => SET.rooms.find((r) => r.id === id) ?? SET.rooms[0]; function mark() { btn.textContent = named(room).name; for (const { r, b } of items) if (r.id === room) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current'); }
  function list() { for (const { r, b } of items) b.disabled = !there.has(r.id); } const shut = () => { opened = false; box.hidden = true; btn.setAttribute('aria-expanded', 'false'); }; btn.onclick = () => { opened = !opened; box.hidden = !opened; btn.setAttribute('aria-expanded', String(opened)); }; list(); mark();
  let told = false; function help() { say.textContent = touchy ? 'Left thumb walks, right thumb looks around' : 'Click and look around, walk with W A S D'; say.classList.add('on'); setTimeout(quiet, 14000); } function quiet() { if (told) return; told = true; say.classList.remove('on'); }
  requestAnimationFrame(tick); crew(); Object.defineProperties(log, Object.getOwnPropertyDescriptors({ house, pose, place, move, ground: (x, z, y, r) => ground(x, z, y, r), down, acc, SET, there, ratio, get shown() { return shown; }, get mode() { return mode; }, get room() { return room; }, set still(v) { SET.calm = v; phone.reset(pose.yaw, pose.pitch); }, foot: () => foot }));
  return got;
}
