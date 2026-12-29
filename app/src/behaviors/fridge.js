// French door fridge: lamps that follow the doors, the folding centre seal, drawers that only pass a wide open door, a door alarm, a touch display,
// and a dispenser for water, cubes and crushed ice. Put a glass under it (click with the glass in the hand) and it fills up.
import { ApplianceLamp, Beeper, Hum, THREE, Wires, clamp, drive, ease, hsOf, liquidIn, lockIf, ownBox, partsOf, play, setDown } from './kitchen_util.js';

/** The clear drawers pass the door from here on, degrees. */
const WIDE = 112.5, AJAR = 2.5, ALARM_AFTER = 60;
const ICE = 40, MELT = 420;                      // pieces of ice in the house, seconds until they are gone
const PUSH = { speed: 1.1 }, DRAWERS = [['crisper_l', 'Open the left door all the way'], ['crisper_r', 'Open the right door all the way'], ['deli', 'Open both doors all the way']];
const MODES = { water: 'Water', cubed: 'Cubed ice', crushed: 'Crushed ice' };
const BRIGHT = '#cfe6f2', DIM = '#7f8a91', RED = '#ff8a5c', W = 1414, H = 854;
/** Touch fields of the display in its picture: [name, x0, x1, y0, y1]. */
const FIELDS = [['freezer', 330, 620, 210, 490], ['plus', 628, 790, 270, 392], ['minus', 628, 790, 392, 500], ['fridge', 800, 1240, 210, 490], ['ice', 100, 346, 505, 720], ['fast', 346, 612, 505, 720], ['filter', 612, 853, 505, 720], ['alarm', 853, 1073, 505, 720], ['lock', 1073, 1310, 505, 720]];
export const fieldAt = (u, v) => { const x = u * W, y = v * H; for (const f of FIELDS) if (x >= f[1] && x < f[2] && y >= f[3] && y < f[4]) return f[0]; return null; };
/** What a touch does, as [off, on] where the thing can be switched. */
const SAY = { freezer: 'Set freezer', fridge: 'Set fridge', plus: 'Warmer', minus: 'Colder', filter: 'Check water filter', ice: ['Switch on ice maker', 'Switch off ice maker'], fast: ['Fast cooling', 'Stop fast cooling'], alarm: ['Switch on door alarm', 'Switch off door alarm'], lock: ['Lock display', 'Unlock display'] };
const v = new THREE.Vector3(), a = new THREE.Vector3(), eye = new THREE.Vector3(), DOWN = new THREE.Vector3(0, -1, 0);

let cube = null, chips = null, ice = null;
/** Rounded cube of 21 mm, and three sorts of splinters. */
function shapes() {
  if (cube) return; ice = new THREE.MeshStandardMaterial({ name: 'fridge_ice', color: 0xe4eef2, roughness: 0.2, transparent: true, opacity: 0.6 }); cube = new THREE.BoxGeometry(1, 1, 1, 4, 4, 4); let P = cube.attributes.position;
  for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); const l = (Math.abs(v.x) ** 6 + Math.abs(v.y) ** 6 + Math.abs(v.z) ** 6) ** (1 / 6); v.multiplyScalar(0.5 / l); P.setXYZ(i, v.x * 0.021, v.y * 0.017, v.z * 0.021); } cube.computeVertexNormals(); cube.computeBoundingBox();
  chips = [1, 2, 3].map((s) => { const g = new THREE.BoxGeometry(0.013, 0.007, 0.010, 1, 1, 1).toNonIndexed(), Q = g.attributes.position, r = (k) => { const x = Math.sin(k * 91.7 + s * 37.1) * 9871.3; return x - Math.floor(x); }; for (let i = 0; i < Q.count; i++) { v.fromBufferAttribute(Q, i); const k = (v.x > 0 ? 1 : 0) + (v.y > 0 ? 2 : 0) + (v.z > 0 ? 4 : 0); Q.setXYZ(i, v.x * (0.6 + 0.8 * r(k)), v.y * (0.6 + 0.9 * r(k + 9)), v.z * (0.6 + 0.8 * r(k + 21))); } g.computeVertexNormals(); g.computeBoundingBox(); return g; });
}
function bar(ctx, c, x0, y0, x1, y1) { ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); void c; }
const SEG = { a: [0, 0, 1, 0], g: [0, 0.5, 1, 0.5], d: [0, 1, 1, 1], f: [0, 0, 0, 0.5], b: [1, 0, 1, 0.5], e: [0, 0.5, 0, 1], c: [1, 0.5, 1, 1] }, ON = { 0: 'abcdef', 1: 'bc', 2: 'abged', 3: 'abgcd', 4: 'fgbc', 5: 'afgcd', 6: 'afgedc', 7: 'abc', 8: 'abcdefg', 9: 'abcdfg', '-': 'g' };
function number(ctx, text, x, y, h, c) {
  const w = h * 0.52, t = h * 0.105, g = t * 0.75; ctx.lineWidth = t; ctx.lineCap = 'round';
  for (const ch of text) { for (const [k, [p, q, r, s]] of Object.entries(SEG)) { const flat = q === s; ctx.strokeStyle = ON[ch]?.includes(k) ? c : '#0a0b0c'; bar(ctx, c, x + p * w + (flat ? g : 0), y + q * h + (flat ? 0 : g), x + r * w - (flat ? g : 0), y + s * h - (flat ? 0 : g)); } x += h * 0.68; }
  return x;
}

export default {
  name: 'fridge',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); this.beeper = new Beeper(sys, node); const g = (n) => this.parts.get(n) ?? null; this.g = g;
    // the light of the shelves ends at the walls; what falls out through the open doors (floor, worktop, who stands there) comes from a second one at the opening, both groups fridge_l
    this.lamps = { l: new ApplianceLamp(sys, 'fridge_l', g('light_top'), 1.2, [-0.065, 0, -0.03]), f: new ApplianceLamp(sys, 'fridge_f', g('light_freezer'), 0.8, [0, -0.14, 0]), d: new ApplianceLamp(sys, 'fridge_d', g('light_dispenser'), 0.42) }; this.spill = new ApplianceLamp(sys, 'fridge_l', g('light_low'), 1.9, [0, -0.62, 0.36], 10); this.node = node; this.glow = false;
    this.set = { freezer: 0, fridge: 37 }; this.T = { freezer: 0.4, fridge: 37.4 }; this.pick = 'fridge'; this.picked = 0; this.iceOn = true; this.fast = 0; this.alarmOn = true; this.locked = false; this.filter = 0; this.open = 0; this.ringing = false; this.cooling = true; this.hum = new Hum(sys, 'fridge_hum', node); this.humT = 0; this.nextIce = 200 + 200 * Math.random();
    this.mode = 'water'; this.run = null; this.tap = null; this.motor = new Hum(sys, 'mixer', g('dispenser_ice') ?? node); this.pieces = []; this.dropT = 0; this.at = new THREE.Vector3(); this.key = '';
    this.face = {}; const d = g('dispenser_display'); this.glass = d ? ownBox(d) : null; try { this.screen = d ? sys.screen?.(d, W, H, (ctx) => this.draw(ctx), { hz: 0 }) ?? null : null; } catch (e) { sys.report?.('fridge display', e); }
    for (const m of Object.keys(MODES)) this.wires.on(g(`dispenser_btn_${m}`), 'press', () => { if (this.locked) { this.beeper.beep(0.25, 0.6); return; } this.mode = m; this.beeper.beep(0.16, 1.2); this.show(); });
    this.wires.on(g('dispenser_paddle'), 'press', () => { if (!this.fill) this.start('hand'); }); this.wires.on(g('dispenser_paddle'), 'release', () => { if (this.run === 'hand') this.stop(); });
    this.wires.on(g('door_btn_light'), 'press', () => { this.glow = !this.glow; }); this.wires.on(g('freezer'), 'open', () => this.mist()); this.show();
  },
  j(n) { return this.wires.joint(this.g(n)); },
  val(n) { return this.j(n)?.value ?? 0; },

  // ---------------------------------------------------------------- frame
  update(dt) {
    this.wires.link(); this.beeper.update(dt); const l = this.val('door_l'), r = this.val('door_r'), z = this.val('freezer'), any = l > AJAR || r > AJAR || z > 0.02;
    this.lamps.l.set(l > AJAR || r > AJAR, 0.12); this.lamps.f.set(z > 0.02, 0.12); this.lamps.d.set(this.glow || !!this.run, 0.2); this.lamps.l.update(); this.lamps.f.update(); this.lamps.d.update(); if (this.lamps.l.want) { const away = this.node.worldToLocal(eye.copy(this.sys.camera.position)).z < -0.42; this.lamps.l.hide(away); this.spill.hide(away); }
    this.follow(l, r, z); this.alarm(any, dt); this.climate(l > AJAR || r > AJAR, z > 0.02, dt); this.serve(dt, l); this.melt(dt);
    if (this.picked > 0 && (this.picked -= dt) <= 0) this.show(); if (this.filter > 0 && (this.filter -= dt) <= 0) this.show();
  },
  /** Parts that depend on a door: the centre seal folds away, drawers wait for a wide door and go in before it closes. */
  follow(l, r, z) {
    const seal = this.j('mullion'), fold = 86 * clamp(l / 6); if (seal && Math.abs(seal.value - fold) > 0.2) seal.set(fold);          // led by the door itself, as the cam at the top of a real one does it: folded away before it could touch the right door
    for (let i = 0; i < 3; i++) { const j = this.j(DRAWERS[i][0]), door = i === 0 ? l : i === 1 ? r : Math.min(l, r), why = DRAWERS[i][1]; if (!j) continue; if (door < WIDE - 3 && j.value > 0.004) { if (j.locked) j.unlock(); drive(j, 0, PUSH); } else lockIf(j, door < WIDE && j.value <= 0.004, why); }
    const lid = this.j('dairy_lid'); if (lid) { lid.feel.gravity = false; if (r < 60 && lid.value > 1 && !lid.motor && !lid.hand) lid.target(0); }          // its pins are tight: opened it stays up (with its weight it fell shut within a second), and it goes down before the door is shut
    const bucket = this.j('ice_bucket'); if (bucket) { if (l < 60 && bucket.value > 0.004) { if (bucket.locked) bucket.unlock(); drive(bucket, 0, PUSH); } else lockIf(bucket, l < 70, 'Open the left door first'); }
    const basket = this.j('freezer_basket'); if (basket) { if (z < 0.33 && basket.value > 0.004) { if (basket.locked) basket.unlock(); if (basket.value > z - 0.004) basket.set(Math.max(0, z - 0.006)); else drive(basket, 0, PUSH); } else lockIf(basket, z < 0.33, 'Pull the drawer out first'); }
  },
  alarm(any, dt) {
    if (!any) { if (this.ringing) { this.ringing = false; this.beeper.stop(); this.show(); } this.open = 0; return; }
    const before = this.open; this.open += dt; if (!this.alarmOn || this.open < ALARM_AFTER || this.open > ALARM_AFTER + 300) { if (this.ringing) { this.ringing = false; this.show(); } return; }
    if (!this.ringing || Math.floor(before / 5) !== Math.floor(this.open / 5)) { this.ringing = true; this.beeper.row(3, 0.35, 0.5); } if (Math.floor(before * 2) !== Math.floor(this.open * 2)) this.show();
  },
  /** Slow temperatures, and the compressor that comes and goes with them. */
  climate(l, z, dt) {
    const T = this.T, cold = this.fast > 0 ? 3 : 0; if (this.fast > 0 && (this.fast -= dt) <= 0) this.show(); const F0 = T.fridge, Z0 = T.freezer;
    T.fridge += (l ? 0.035 * (1 - T.fridge / 72) * 2 : 0.0022) * dt; T.freezer += (z ? 0.05 : 0.0024) * dt; if (this.cooling) { T.fridge -= 0.0062 * dt; T.freezer -= 0.0070 * dt; }
    T.fridge += (this.set.fridge - T.fridge) * dt * 0.0012; T.freezer += (this.set.freezer - T.freezer) * dt * 0.0012;
    if (T.fridge > this.set.fridge + 0.8 - cold || T.freezer > this.set.freezer + 1 - cold) this.cooling = true; else if (T.fridge < this.set.fridge - 0.3 - cold && T.freezer < this.set.freezer - 0.3 - cold) this.cooling = false;
    if (Math.round(F0) !== Math.round(T.fridge) || Math.round(Z0) !== Math.round(T.freezer)) this.show();
    this.humT = ease(this.humT, this.cooling ? 1 : 0, dt, 1.6); this.hum.set(this.humT > 0.01 ? this.humT * (this.fast > 0 ? 0.62 : 0.46) * (l || z ? 1.3 : 1) : 0, 0.92 + 0.08 * this.humT);
    if (this.iceOn && (this.nextIce -= dt) <= 0) { this.nextIce = 260 + 340 * Math.random(); play(this.sys, 'ice_maker_drop', this.g('dispenser_ice') ?? this.node, 0.25); }
  },
  mist() { const f = this.g('freezer'); if (!f) return; f.getWorldPosition(v); this.sys.fx?.puff?.({ at: [v.x, v.y, v.z], size: 0.4, density: 0.045, seconds: 2.4, white: 1, count: 3, rise: -0.18 }); },

  // ---------------------------------------------------------------- dispenser
  start(by) { if (this.locked) { this.beeper.beep(0.3, 0.6); return false; } if (this.val('door_l') > AJAR) return false; this.run = by; this.dropT = 0.35; return true; },
  stop() { this.run = null; this.fill = null; if (this.tap) this.tap.flow = 0; this.motor.set(0); },
  serve(dt, l) {
    if (this.run && l > AJAR) this.stop(); const F = this.fill;
    if (F) {
      // the glass was set down for it: wait until it stands, stop when it is full or taken away
      F.t += dt; const far = F.node.getWorldPosition(v).distanceTo(F.spot); if (!this.run) { if (F.t > 0.35 && far < 0.03 && this.sys.grab?.held !== F.node) { if (!this.start('glass')) { this.fill = null; return; } F.t = 0; } else if (F.t > 2.5) { this.fill = null; return; } }
      else { const q = liquidIn(this.sys, F.node), full = this.mode === 'water' ? (q ? q.level > 0.84 : F.t > 7) : F.count >= F.want; if (full || far > 0.06 || F.t > 25) { this.stop(); return; } }
    }
    const water = this.run && this.mode === 'water', out = this.g('dispenser_water'); if (water && out) this.tap ??= this.sys.fx?.water?.({ from: out, radius: 0.0024, flow: 0, air: 0 }) ?? null; if (this.tap) this.tap.flow = water ? 0.032 : 0;
    const solid = this.run && this.mode !== 'water'; this.motor.set(solid ? (this.mode === 'crushed' ? 0.17 : 0.1) : 0, this.mode === 'crushed' ? 0.8 : 0.62);                    // the auger, about 62 dB(A), the crusher 67
    if (solid && (this.dropT -= dt) <= 0) { this.dropT = this.mode === 'cubed' ? 0.42 + 0.2 * Math.random() : 0.13; this.drop(this.mode === 'cubed'); if (this.fill) this.fill.count++; }
  },
  drop(whole) {
    const at = this.g('dispenser_ice'), ph = this.sys.physics; if (!at || !ph?.adopt) return; shapes(); while (this.pieces.length >= ICE) this.gone(this.pieces[0]); at.getWorldPosition(v); const m = new THREE.Mesh(whole ? cube : chips[Math.floor(Math.random() * 3)], ice); m.name = 'ice'; m.castShadow = true; m.receiveShadow = true;
    m.userData.hs = JSON.stringify({ prop: true, name: whole ? 'ice cube' : 'crushed ice', mass: whole ? 0.007 : 0.0015, mat: 'glass', friction: 0.05, collider: 'box' }); m.position.set(v.x + (Math.random() - 0.5) * 0.012, v.y, v.z + (Math.random() - 0.5) * 0.012); m.quaternion.setFromEuler(new THREE.Euler(Math.random() * 6, Math.random() * 6, Math.random() * 6));
    this.sys.scene.add(m); const rec = ph.adopt(m); if (!rec) { m.removeFromParent(); return; } ph.impulse?.(m, { x: 0, y: -0.7 * rec.mass, z: 0 }); this.pieces.push({ m, t: 0, whole }); play(this.sys, 'ice_drop', m, whole ? 0.5 : 0.25, whole ? 1 : 1.4);
  },
  /** Ice gets smaller at the end and leaves its water where it lay. */
  melt(dt) { for (let i = this.pieces.length - 1; i >= 0; i--) { const p = this.pieces[i]; p.t += dt; if (!p.m.parent) { this.pieces.splice(i, 1); continue; } if (p.t > MELT * 0.6) p.m.scale.setScalar(Math.max(0.25, 1 - 0.75 * ((p.t / MELT - 0.6) / 0.4))); if (p.t > MELT && this.sys.grab?.held !== p.m) this.gone(p); } },
  gone(p) {
    const i = this.pieces.indexOf(p); if (i >= 0) this.pieces.splice(i, 1); if (!p.m.parent) return; p.m.getWorldPosition(v); const litres = p.whole ? 0.006 : 0.001; let into = null; for (const r of this.sys.fx?.receivers ?? []) if (r.catches?.(v)) { into = r; break; }
    if (into) into.add(litres, 'liquid' in into ? this.sys.fx.liquidOf?.('water') : undefined); else this.sys.fx?.spill?.({ at: v.clone(), litres, liquid: 'water' }); this.sys.physics.remove(p.m);
  },

  // ---------------------------------------------------------------- display
  show() {
    const T = this.T, near = (x, s) => (this.picked > 0 ? s : Math.abs(x - s) < 1.6 ? s : Math.round(x)); this.face = { freezer: near(T.freezer, this.set.freezer), fridge: near(T.fridge, this.set.fridge), ice: this.iceOn, fast: this.fast > 0, filter: this.filter > 0, alarm: this.alarmOn, ringing: this.ringing, lock: this.locked, mode: MODES[this.mode], pick: this.picked > 0 ? this.pick : null };
    this.face.blink = this.ringing && Math.floor(this.open * 2) % 2 === 0; const key = JSON.stringify(this.face); if (key !== this.key) { this.key = key; this.screen?.redraw?.(); }
  },
  draw(ctx) {
    const f = this.face; ctx.fillStyle = '#030304'; ctx.fillRect(0, 0, W, H); if (f.fridge === undefined) return; ctx.textBaseline = 'alphabetic'; const T = (x, y, s, t, c, al = 'center') => { ctx.fillStyle = c; ctx.textAlign = al; ctx.font = `400 ${s}px "Segoe UI", "Helvetica Neue", Arial, sans-serif`; ctx.fillText(t, x, y); };
    T(707, 176, 30, 'Halvorn', DIM); const cz = f.pick === 'fridge' ? DIM : BRIGHT, cf = f.pick === 'freezer' ? DIM : BRIGHT; T(400, 262, 40, 'Freezer', cz); T(1014, 262, 40, 'Fridge', cf);
    const z = String(f.freezer), zx = 412 - (z.length - 1) * 80; const e1 = number(ctx, z, zx, 306, 150, cz), e2 = number(ctx, String(f.fridge), 930, 306, 150, cf); T(Math.max(e1 - 6, 508), 346, 46, '°F', cz, 'left'); T(Math.max(e2 - 6, 1128), 346, 46, '°F', cf, 'left');
    ctx.strokeStyle = BRIGHT; ctx.lineWidth = 7; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; bar(ctx, 0, 676, 352, 738, 352); bar(ctx, 0, 707, 321, 707, 383); bar(ctx, 0, 676, 430, 738, 430);
    const tint = (on, warn) => (warn ? RED : on ? BRIGHT : DIM), I = [[214, 'Ice maker', f.ice], [478, 'Fast cool', f.fast], [746, f.filter ? 'Good' : 'Filter', f.filter], [960, 'Alarm', f.alarm, f.blink], [1186, f.lock ? 'Locked' : 'Lock', f.lock]];
    for (const [x, t, on, warn] of I) { T(x, 640, 34, t, tint(on, warn)); if (on || warn) { ctx.fillStyle = tint(on, warn); ctx.beginPath(); ctx.arc(x, 672, 6, 0, 7); ctx.fill(); } }
    ctx.lineWidth = 6; const S = (x, on, warn, lines) => { ctx.strokeStyle = tint(on, warn); ctx.beginPath(); for (const L of lines) { ctx.moveTo(x + L[0], L[1]); for (let i = 2; i < L.length; i += 2) ctx.lineTo(x + L[i], L[i + 1]); } ctx.stroke(); };
    const flake = [[0, 536, 0, 588], [-23, 549, 23, 575], [-23, 575, 23, 549]]; S(214, f.ice, 0, flake); S(478, f.fast, 0, [...flake, [-32, 592, 32, 592]]); S(960, f.alarm, f.blink, [[-20, 582, -20, 560, -14, 544, 0, 538, 14, 544, 20, 560, 20, 582, -20, 582], [-8, 592, 8, 592]]); S(1186, f.lock, 0, [[-20, 558, 20, 558, 20, 590, -20, 590, -20, 558], [-12, 558, -12, 544, -6, 537, 6, 537, 12, 544, 12, 558]]);
    ctx.strokeStyle = tint(f.filter); ctx.beginPath(); ctx.moveTo(746, 534); ctx.bezierCurveTo(760, 552, 770, 562, 770, 574); ctx.bezierCurveTo(770, 588, 760, 598, 746, 598); ctx.bezierCurveTo(732, 598, 722, 588, 722, 574); ctx.bezierCurveTo(722, 562, 732, 552, 746, 534); ctx.stroke();
    if (this.mode !== 'water' || this.run) T(707, 780, 34, f.mode, BRIGHT);
  },
  touch(field) {
    if (this.locked && field !== 'lock') { this.beeper.beep(0.25, 0.6); return; } this.beeper.beep(0.16, 1.2); const S = this.set;
    if (field === 'freezer' || field === 'fridge') { this.pick = field; this.picked = 5; } else if (field === 'plus' || field === 'minus') { if (this.picked <= 0) this.pick = 'fridge'; const s = field === 'plus' ? 1 : -1; if (this.pick === 'fridge') S.fridge = clamp(S.fridge + s, 33, 45); else S.freezer = clamp(S.freezer + s, -6, 8); this.picked = 4; }
    else if (field === 'ice') this.iceOn = !this.iceOn; else if (field === 'fast') this.fast = this.fast > 0 ? 0 : 1800; else if (field === 'filter') this.filter = 3; else if (field === 'alarm') { this.alarmOn = !this.alarmOn; this.beeper.stop(); } else if (field === 'lock') this.locked = !this.locked; this.show();
  },
  /** The touch field under a point of the door, or null. */
  field(ev) {
    const d = this.g('dispenser_display'); if (!d || !this.glass || this.glass.isEmpty() || !ev.point) return null; a.copy(ev.point); d.updateWorldMatrix(true, false); d.worldToLocal(a); const b = this.glass; if (Math.abs(a.z - b.max.z) > 0.02) return null;
    const x = (a.x - b.min.x) / (b.max.x - b.min.x), y = (b.max.y - a.y) / (b.max.y - b.min.y); return x < 0 || x > 1 || y < 0 || y > 1 ? null : fieldAt(x, y);
  },
  /** In front of the niche of the dispenser? */
  niche(ev) { const o = this.g('dispenser_water'); if (!o || !ev.point || this.val('door_l') > AJAR) return false; a.copy(ev.point); o.updateWorldMatrix(true, false); o.worldToLocal(a); return Math.abs(a.x) < 0.1 && a.y > -0.23 && a.y < 0.06 && Math.abs(a.z) < 0.12; },
  /** Where a glass stands under the outlet. */
  spot(held) { const o = this.g('dispenser_water'), s = this.sys; o.getWorldPosition(this.at); if (this.mode !== 'water') this.g('dispenser_ice')?.getWorldPosition(this.at); const h = s.physics?.raycast?.(this.at, DOWN, 0.4, { exclude: held ? [held] : undefined }); return h && h.normal.y > 0.7 ? h.point.clone().setX(this.at.x).setZ(this.at.z) : null; },

  // ---------------------------------------------------------------- hands
  /** The glass in the hand goes under the outlet and is filled. */
  serveGlass(node) { const at = this.spot(node); if (!at) return false; this.stop(); if (!setDown(this.sys, at)) return false; this.fill = { node, spot: at, t: 0, count: 0, want: this.mode === 'cubed' ? 5 : 16 }; return true; },
  interact(kind, ev) {
    const near = ev.part === 'dispenser_paddle' || (ev.part === 'door_l' && this.niche(ev));
    if ((kind === 'press' || kind === 'use') && near && ev.held && hsOf(this.sys, ev.held).container) return this.serveGlass(ev.held);
    if (kind === 'press') { if (ev.part !== 'door_l' || ev.held) return false; const f = this.field(ev); if (!f) return false; this.touch(f); return true; }
    if (kind !== 'use') return false;
    if (near && this.run) { this.stop(); return true; }
    if (ev.part === 'door_l' || ev.part === 'door_r') {
      const f = ev.part === 'door_l' && this.field(ev); if (f) { this.touch(f); return true; } const j = this.j(ev.part); if (!j || j.locked) return false; const shut = j.value < 15; if (shut) { j.target(j.max, { speed: 95 }); return true; }
      let wait = 0; for (const n of ev.part === 'door_l' ? ['crisper_l', 'deli', 'ice_bucket'] : ['crisper_r', 'deli']) { const b = this.j(n); if (b && b.value > 0.01) { drive(b, 0, { speed: 1.1 }); wait = 0.4; } } if (wait && this.sys.interact?.after) this.sys.interact.after(wait, () => j.target(0, { speed: 95 })); else j.target(0, { speed: 95 }); return true;
    }
    if (ev.part === 'freezer') { const j = this.j('freezer'), b = this.j('freezer_basket'); if (j && j.value > 0.1 && b && b.value > 0.01) { drive(b, 0, { speed: 1.2 }); this.sys.interact?.after?.(0.35, () => j.target(0, { speed: 0.6 })); return true; } }
    return false;
  },
  prompt(ev) {
    const n = ev.part; if (n === 'door_l') { const f = this.field(ev); if (f) { const s = SAY[f]; return typeof s === 'string' ? s : s[(f === 'ice' ? this.iceOn : f === 'fast' ? this.fast > 0 : f === 'alarm' ? this.alarmOn : this.locked) ? 1 : 0]; } }
    if (n === 'dispenser_paddle' || (n === 'door_l' && this.niche(ev))) { if (this.run && this.fill) return 'Stop'; if (ev.held && hsOf(this.sys, ev.held).container) return this.mode === 'water' ? 'Fill with water' : 'Fill with ice'; if (n === 'dispenser_paddle') return this.mode === 'water' ? 'Hold for water' : 'Hold for ice'; }
    if (n?.startsWith?.('dispenser_btn_')) return MODES[n.slice(14)] ?? null; if (n === 'door_btn_light') return this.glow ? 'Switch off dispenser light' : 'Switch on dispenser light'; return null;
  },
  dispose() { for (const k in this.lamps) this.lamps[k].dispose(); this.spill.dispose(); this.wires.dispose(); this.hum.stop(); this.motor.stop(); this.tap?.dispose?.(); this.screen?.stop?.(); for (const p of [...this.pieces]) this.sys.physics?.remove?.(p.m); this.pieces.length = 0; },
};
