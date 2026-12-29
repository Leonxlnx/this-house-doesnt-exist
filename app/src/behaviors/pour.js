// Everything one can pour out of: glasses, mugs, pitchers, bottles, cartons, cans. {"behavior": "pour", "container": {...}} on the prop.
// Right button with it in the hand: it is tilted over the glass, pot or sink one looks at, just as far as the liquid needs, and held there. The mouse moves
// the lip, the wheel pours faster or slower, letting go sets it upright. It stops by itself when the glass is full; whoever presses again spills.
// A click (or a left click on the glass) pours one portion. E with a cup in the hand and nothing else to use: a sip.
//
// container: {capacity (litres), inner: [r bottom, r top, depth], base (z of the inner floor), content, level 0..1}                          as in INTERFACE.md
//   optional: profile [[r, z], ...] of the inside from bottom to top (bottles: exact shoulder and neck), flow (litres per second), celsius (coffee in a pot 80),
//             fill (0..1, how full somebody pours it; wine glasses 0.42), drink: false (nobody drinks from it), seal: "tab" | "cork" (closed until it is opened for the first time), color, opacity (instead of a known content)
// parts:    spout (empty at the lip), handle (says where the hand is), cap or lid: with a joint it is opened by it and closed when the thing stands again, without one it
//           is screwed off, waits in the other hand and comes back when the bottle stands. Thrown away open, the cap falls as a thing of its own: a click with it on the bottle closes that.
//           A hinged lid on a thing with a spout (kettle, coffee pot) stays shut: the water runs through the spout. A loose lid in the mouth ("lid_for" in its hs) has to be taken off first.
// Event `poured` {from, node (what it went into, or null), point, litres, liquid} at the end of every pouring, also when the thing was dropped in the middle of it.
import { THREE, clamp, hsOf, liquidIn, myTurn, ownBox, partsOf, play, propsIn, smooth, thermalOf } from './kitchen_util.js';
import { Steer } from './use_common.js';

const G = 9.81, WEIR = 0.42 * Math.sqrt(2 * G), RAD = Math.PI / 180, UP = new THREE.Vector3(0, 1, 0);
/** Farther from the eye than this nobody pours into anything, metres: then the right button throws (at a bare place) or says so (at a mug). */
const REACH = 1.8;
/** A glass is full here: people leave a finger. A wine glass is filled to its widest place. */
const FULL = 0.86, WINE = 0.42, MOST = 132 * RAD;
/** One click pours this many litres when there is no glass that gets full. */
const PORTION = 0.15;
/** Honey and the like are thinned to this much of water: fx divides the flow by the viscosity, which is right for a trickle and 20 times too little for a full neck. */
const THICK = 900;
/** Nobody drinks these. */
const NO_DRINK = /soap|detergent|oil|honey|soup/;
/** Where the other hand holds the cap: right, up and forward of the eye. */
const OTHER = [-0.21, -0.23, 0.43];
const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), eyeR = new THREE.Vector3(), eyeF = new THREE.Vector3(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), m1 = new THREE.Matrix4(), box = new THREE.Box3();

/** Inside of the thing as [[r, y], ...]. Written out by the asset, or a cone, or a bottle when the mouth is much narrower than the floor. */
export function profileOf(k) {
  if (Array.isArray(k.profile) && k.profile.length > 1) return k.profile; const i = k.inner ?? [0.03, 0.035, 0.09], y = k.base ?? 0.004, [r0, r1, h] = i;
  if (r1 < r0 * 0.6 && h > 2.4 * r0) return [[r0 * 0.9, y], [r0, y + h * 0.03], [r0, y + h * 0.6], [r0 * 0.82, y + h * 0.68], [r1 * 1.25, y + h * 0.78], [r1, y + h * 0.83], [r1, y + h]];
  return [[r0 * 0.94, y], [r0, y + Math.min(0.006, h * 0.15)], [r1, y + h]];
}
/** Height of the liquid above the lip that lets q (m3/s) over it: the weir of fx/liquid.js turned round. */
export function headFor(q, rim, spout, nu) { let lo = 0, hi = rim * 1.6; for (let i = 0; i < 16; i++) { const h = (lo + hi) / 2, w = spout ? 0.012 + h : 2 * Math.sqrt(2 * rim * h); if ((WEIR * Math.min(w, rim * 2) * h ** 1.5) / (1 + 0.02 * nu) < q) lo = h; else hi = h; } return (lo + hi) / 2; }
/** Tilt (radians) at which the liquid at rest stands `head` above a lip at radius r and height y. */
export function tiltFor(vessel, m3, r, y, head) {
  const over = (t) => vessel.plane(m3, Math.sin(t), Math.cos(t)) - (Math.cos(t) * y - Math.sin(t) * r); let lo = 0, hi = MOST; if (over(hi) < head) return MOST;
  for (let i = 0; i < 13; i++) { const t = (lo + hi) / 2; if (over(t) < head) lo = t; else hi = t; } return (lo + hi) / 2;
}
const clearGlass = (node) => { let clear = false; node.traverse((n) => { if (clear || !n.isMesh || /^col_/.test(n.name)) return; const m = Array.isArray(n.material) ? n.material[0] : n.material; clear = !!m && (m.transparent || m.transmission > 0 || /glass|clear/.test(m.name ?? '') || m.userData?.hs?.type === 'glass'); }); return clear; };
/** How far somebody fills this vessel. */
const fullOf = (sys, node, l) => { const f = node ? hsOf(sys, node).container?.fill : null; if (f > 0) return f; const V = l.vessel, r = V.rim / V.R; return l.capacity <= 0.9 && V.rim > 0.02 && r > 0.5 && r < 0.92 ? WINE : FULL; };
/** The pouring thing in a hand, or null. */
export const pourOf = (sys, node) => (node ? sys.interact?.registry?.byNode?.get(node)?.find((i) => i.behavior === 'pour') ?? null : null);

export default {
  name: 'pour',
  setup(node, hs, sys) {
    const k = (this.k = hs.container ?? {}); this.sys = sys; this.parts = partsOf(sys, node); this.steer = new Steer(sys); this.liquid = null; this.phase = ''; this.th = 0; this.lip = null; this.cover = null; this.uncovered = false; this.sink = false; this.found = { lid: null, load: null }; this.to = { node: null, liquid: null, rec: null, centre: new THREE.Vector3(), R: 0.03, under: 0 };
    this.shift = new THREE.Vector3(); this.dir = new THREE.Vector3(); this.aim = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.q0 = new THREE.Quaternion(); this.quat = new THREE.Quaternion(); this.want = 0; this.faster = 1; this.auto = 0; this.out = 0; this.t = 0; this.wait = 0; this.warm = Number.isFinite(k.celsius) ? k.celsius : null;
    this.cap = null; this.joint = null; this.capOff = 0; this.capPhase = ''; this.loose = null; this.sealed = !!k.seal; const p = this.parts.get('cap') ?? this.parts.get('lid') ?? null;
    this.jointNode = null; this.opened = false; this.rest = 0; if (p && hsOf(sys, p).joint) { if (this.parts.get('cap') || !this.parts.get('spout')) this.jointNode = p; } else if (p) { p.updateMatrix(); this.cap = { node: p, parent: p.parent, p0: p.position.clone(), q0: p.quaternion.clone(), from: new THREE.Vector3(), fromQ: new THREE.Quaternion(), off: ownBox(p, new THREE.Box3()).getCenter(new THREE.Vector3()), t: 0 }; }
    // what can be seen has its liquid from the start, a carton in a cupboard gets it when somebody takes it
    this.due = k.level > 0 && (clearGlass(node) || (!p && !k.seal)); if (this.due && myTurn(sys, node, true)) this.fill();
  },
  dispose() { if (this.capPhase === 'away' && this.node.parent) this.release(); this.steer.stop(false); this.liquid?.dispose?.(); this.liquid = null; },

  /** The liquid is made when somebody needs it: forty empty glasses in a cupboard cost nothing. */
  fill() {
    if (this.liquid) return this.liquid; const { sys, k, node } = this; if (!sys.fx?.liquid || !node.parent) return null; const profile = profileOf(k); this.rim = profile[profile.length - 1][0]; this.mouth = profile[profile.length - 1][1]; let spout = null;
    const s = this.parts.get('spout'); node.updateWorldMatrix(true, true); if (s) { s.getWorldPosition(a); node.worldToLocal(a); const r = Math.hypot(a.x, a.z); if (r > this.rim * 0.7) spout = { dir: { x: a.x / r, z: a.z / r }, length: Math.max(r - this.rim, 0.002), drop: this.mouth - a.y }; }
    try { this.liquid = sys.fx.liquid(node, { profile, capacity: k.capacity, level: k.level ?? 0, color: k.color ?? k.content ?? 'water', opacity: k.opacity, viscosity: sys.fx.LIQUIDS?.[k.color ?? k.content]?.nu > 1000 ? THICK : undefined, spout, lid: this.shut, onPour: (l) => this.ran(l) }); } catch (e) { sys.report?.('pour', e); }
    this.lip = spout ? { x: spout.dir.x, z: spout.dir.z, r: this.rim + spout.length, y: this.mouth - spout.drop, spout: true } : { x: 0, z: 0, r: this.rim, y: this.mouth, spout: false }; return this.liquid;
  },
  /** What left the lip. A stream that meets the inside of the glass above its water runs down the wall: that is in the glass, too. */
  ran(litres) {
    if (!this.phase) return; this.out += litres; const { to, liquid: l } = this, T = l?.target, g = to.liquid; if (!g || !T || T.receiver || !T.node || !T.hit) return; for (let n = T.node; n !== to.node; n = n.parent) if (!n) return;
    g.node.localToWorld(b.set(0, g.vessel.y1, 0)); if (T.point.y < b.y - 0.002 && Math.hypot(T.point.x - b.x, T.point.z - b.z) < g.vessel.R + 0.002 && !this.sys.fx.basinUnder?.(T.point)) g.add(litres, l.liquid);
  },
  get held() { return this.sys.grab?.held === this.node; },
  get litres() { return this.liquid ? this.liquid.litres : (this.k.level ?? 0) * (this.k.capacity ?? 0); },
  get lidJoint() { return this.jointNode ? (this.joint ??= this.sys.joints?.of?.(this.jointNode) ?? null) : null; },
  /** Nothing gets out. */
  get shut() { if (this.sealed) return true; if (this.cap) return this.capOff < 0.5; const j = this.lidJoint; return this.jointNode ? !j || j.open01 < 0.35 : false; },
  /** Can something be poured in from above? */
  get open() { return !this.shut; },

  // ---------------------------------------------------------------- where it goes
  /** The opening below the place somebody looks at: of the thing itself, or of a glass right beside that place. */
  opening(node, point) {
    const { sys, to } = this, reg = sys.interact?.registry; to.node = to.liquid = to.rec = null; if (!node && !point) return to;
    const take = (n) => {
      const rec = this.propOver(n), root = rec?.node ?? n; if (!root || root === this.node) return false; for (const i of reg?.chain(root) ?? []) if (typeof i.fill === 'function' && i.hs?.container && i !== this) i.fill();
      const l = liquidIn(sys, root); if (!l || l === this.liquid || (l.lid && !this.lidOf(root)) || (l.n && l.n.y < 0.75) || !l.vessel) return false; if (!rec && point && Math.hypot(...[0, 2].map((i) => l.node.localToWorld(b.set(0, l.vessel.y1, 0)).getComponent(i) - point.getComponent(i))) > l.vessel.rim + 0.03) return false; to.node = root; to.liquid = l; to.rec = rec; to.R = l.vessel.rim; to.under = rec?.bc ? root.getWorldPosition(a).y + rec.bc.y - rec.bh.y : -1e3; return true;
    };
    if (node && take(node)) return to; if (!point) return to; box.min.set(point.x - 0.09, point.y - 0.06, point.z - 0.09); box.max.set(point.x + 0.09, point.y + 0.2, point.z + 0.09); let best = null, d = 0.085;
    propsIn(sys, box, (r) => { if (r.node === this.node || !hsOf(sys, r.node).container) return; r.node.getWorldPosition(a); const x = Math.hypot(a.x - point.x, a.z - point.z); if (x < d) { d = x; best = r.node; } }); if (best) take(best); return to;
  },
  /** The loose thing a node belongs to: somebody who looks at the lid of a kettle means the kettle. */
  propOver(n) { const m = this.sys.physics?.byNode; for (let o = n; o && m; o = o.parent) { const r = m.get(o); if (r?.kind === 'prop') return r; } return null; },
  /** The hinged lid of the thing that is poured into, or null. */
  lidOf(node) { const n = partsOf(this.sys, node).get('lid'); return n && hsOf(this.sys, n).joint ? this.sys.joints?.of?.(n) ?? null : null; },
  centre(out) { const l = this.to.liquid; if (!l) return out.copy(this.to.centre); return this.to.node ? l.node.localToWorld(out.set(0, l.vessel.y1, 0)) : out; },
  eyes() { const e = this.sys.camera.matrixWorld.elements; eyeR.set(e[0], 0, e[2]).normalize(); eyeF.set(eyeR.z, 0, -eyeR.x); },

  // ---------------------------------------------------------------- begin and end
  /** auto: litres to pour by itself, 0 = as long as the button is down. Returns false when there is nothing to pour or nowhere to pour it. */
  start(node, point, normal, auto = 0) {
    const { sys, to } = this, l = this.fill(); if (!this.held || !l || l.litres < 0.0004) return false; if (this.phase === 'pour' || this.phase === 'come') { this.stop(); return true; } if (this.phase) return true;
    this.opening(node, point); const p = to.liquid ? this.centre(a) : point; if (!p) return false; if (p.distanceTo(sys.camera.position) > REACH) { if (to.liquid) sys.ui?.note?.('Too far away to pour'); return !!to.liquid; }        // a bare place that is far away: the thing may be thrown there, but nobody throws a glass because the mug stands a step too far
    if (!to.liquid) { if (normal && normal.y < 0.5) return false; to.centre.copy(p); to.centre.y += 0.05; to.R = 0.028; to.under = p.y; to.node = node ?? null; } this.sink = !to.liquid && !!sys.fx?.basinUnder?.(to.centre); if (this.sink) to.R = 0.08;
    this.full = to.liquid ? fullOf(sys, to.node, to.liquid) : FULL; this.brim = !!to.liquid && (to.liquid.level ?? 0) >= this.full - 0.02; if (this.brim && auto) return false; if (this.look().lid) { sys.ui?.note?.('Take the lid off first'); return true; } this.auto = auto; this.shift.set(0, 0, 0); this.faster = 1; this.out = 0; this.t = 0; this.th = 0; this.head = 0.002; this.enough = false; this.up = 0;
    const j = (this.cover = to.liquid ? this.lidOf(to.node) : null); this.uncovered = !!j && !(j.open01 > 0.6); if (this.uncovered) j.target(j.farValue);                       // the lid of the kettle goes up first
    if (this.shut) this.unlock(); if (this.shut || this.uncovered) this.phase = 'open'; else this.approach(); return true;
  },
  /** Turns the lip towards the glass and leads the thing there. */
  approach() {
    const { dir, lip, node, sys } = this, rec = sys.physics?.recOf?.(node); if (!rec?.body) { this.phase = ''; return; } this.eyes(); dir.copy(eyeR).multiplyScalar(-0.93).addScaledVector(eyeF, 0.36).normalize();        // held on the right, it pours to the left
    this.turnTo(dir); a.set(lip.x * lip.r, lip.y, lip.z * lip.r); this.tall = lip.y - (rec.bc.y - rec.bh.y); this.phase = this.steer.start(node, a, { speed: 1.1, ghost: !this.look().load }) ? 'come' : ''; this.t = 0; if (this.phase) { this.steer.at(this.aim); this.vel.set(0, 0, 0); this.spin = 0; const V = this.liquid.vessel; this.calm = clamp((G * 0.45 * (V.y1 - V.y0) * (1 - this.liquid.level)) / V.R, 1.6, 5); this.pose(1 / 60); }        // a full one is carried slowly
  },
  /** Upright pose with the lip towards `dir`. A spout decides, then the side away from the handle (side: a quarter turn from it, the handle to the right), a round thing stays as it is turned. */
  turnTo(dir, side = false) {
    const { lip, node, sys } = this, rec = sys.physics.recOf(node); if (!lip.spout) {
      const h = this.parts.get('handle'); if (h) { h.getWorldPosition(b); node.worldToLocal(b); } else b.copy(rec.bc); b.y = 0; if (b.length() > (h ? 0.004 : 0.006)) { b.normalize(); if (side) b.set(-b.z, 0, b.x); else b.negate(); } else { const q = rec.body.rotation(); b.copy(dir).applyQuaternion(q1.set(q.x, q.y, q.z, q.w).invert()); b.y = 0; if (b.lengthSq() < 1e-6) b.set(1, 0, 0); b.normalize(); } lip.x = b.x; lip.z = b.z;
    }
    this.q0.setFromUnitVectors(b.set(lip.x, 0, lip.z), dir);
  },
  stop() { if (!this.phase || this.phase === 'back') return; if (this.phase === 'open') { this.phase = ''; return; } if (this.phase === 'sip') { this.size = Math.min(this.size, this.gulp); return; } this.phase = 'back'; this.t = 0; this.auto = 0; },
  done() { this.phase = ''; this.steer.stop(true); if (this.liquid) this.liquid.lid = this.shut; const j = this.uncovered ? this.cover : null; if (j) j.target(j.home / (j.unit || 1)); this.uncovered = false; this.tell(); },
  /** The thing was dropped, thrown or taken away in the middle of it. */
  lost() { this.phase = ''; this.steer.stop(false); this.tell(); },
  /** Says what was poured, however it ended. */
  tell() { if (this.out > 1e-5) this.sys.events?.emit('poured', { from: this.node, node: this.to.node, point: this.centre(new THREE.Vector3()), litres: this.out, liquid: this.liquid?.liquid }); this.out = 0; },
  /** What lies loose in the thing: a lid of its own on the mouth, or a load (ice, a spoon, fruit) that must not fall through it while it is led. */
  look() {
    const { sys, node } = this, V = this.liquid?.vessel, found = this.found; found.lid = found.load = null; const rec = sys.physics?.recOf?.(node); if (!V || !rec?.bc) return found; node.updateWorldMatrix(true, false); box.min.set(-V.R, V.y0, -V.R); box.max.set(V.R, V.y1 + 0.03, V.R); box.applyMatrix4(node.matrixWorld);
    propsIn(sys, box, (r) => { if (r === rec || r.held || r.node === this.loose) return; if (hsOf(sys, r.node).lid_for) { node.worldToLocal(r.node.getWorldPosition(b)); if (b.y > V.y0 + (V.y1 - V.y0) * 0.6 && Math.hypot(b.x, b.z) < V.R * 0.5) found.lid = r.node; return; } r.bc ? r.node.localToWorld(b.copy(r.bc)) : r.node.getWorldPosition(b); node.worldToLocal(b); if (b.y > V.y0 && b.y < V.y1 && Math.hypot(b.x, b.z) < V.R) found.load = r.node; }); return found;
  },

  // ---------------------------------------------------------------- every picture
  update(dt) {
    const { sys } = this; if (this.warm !== null && (this.liquid || myTurn(sys, this.node))) this.heat(); if (this.capPhase || this.cap) this.moveCap(dt); if (this.liquid) { const l = this.shut || this.phase === 'sip' || this.phase === 'come'; if (this.liquid.lid !== l) { this.liquid.lid = l; this.liquid.still = 0; } } else if (this.held || (this.due && myTurn(sys, this.node))) { this.due = false; this.fill(); }
    if (this.opened) this.closeLid(dt); if (!this.phase) return; if (!this.held) { this.lost(); return; } this.t += dt; if (this.phase === 'open') { if (!this.shut && !(this.uncovered && this.cover.open01 < 0.6)) this.approach(); else if (this.t > 3) this.phase = ''; return; }
    if (!this.steer.on) { this.lost(); return; } if (this.phase === 'sip') { this.sip(dt); return; } this.pose(dt); const th = thermalOf(sys); if (th.hot.size) { this.carryHeat(th); th.update(); }
    if (this.phase === 'back' && this.th < 0.09 && this.t > 0.12) this.done(); else if (this.phase !== 'back' && this.to.liquid && this.centre(a).distanceTo(sys.camera.position) > REACH + 0.25) this.stop();
  },
  fixed(h) { if (this.steer.on) this.steer.fixed(h); },
  /** The speed somebody pours at: small mouths and thick things slowly, a pitcher with a will, a glass into the sink all at once. m3/s */
  rate() { const { k, liquid: l } = this, nu = l.liquid?.nu ?? 1; let q = k.flow ?? (nu > 1000 ? 0.008 : nu > 30 ? 0.014 : clamp(0.03 + 0.035 * (k.capacity ?? l.capacity ?? 0.3), 0.03, 0.11)); if (this.sink && nu < 30) q = Math.max(q, 0.16); if (!k.flow && this.rim < 0.02) q = Math.min(q, 0.045); return (q * this.faster) / 1000; },
  /** Tilt and place of the lip for this moment. */
  pose(dt) {
    const { liquid: l, lip, to, dir, phase } = this, lv = to.liquid?.level ?? 0, V = l.vessel, empty = l.litres < 0.0003, coming = phase === 'come';
    if (phase === 'pour') {
      this.up += dt; if (to.liquid && !this.brim && lv >= this.full) this.enough = true; if (this.auto && this.out >= this.auto) this.enough = true; let q = this.rate() * (0.3 + 0.7 * smooth(0, 1.1, this.up)); if (to.liquid && !this.brim) q *= 1 - 0.65 * smooth(this.full - 0.2, this.full, lv);
      const rim = this.rim, D = to.R * 1.8 - 0.006, drop = Math.max(this.aim.y - (to.liquid?.surfaceY ?? to.under), 0.03); let v = 0.4; for (let i = 0; i < 3; i++) v = (D * G) / (Math.sqrt(0.1225 * v * v + 2 * G * drop) - 0.35 * v); this.most = (v * v) / (0.5625 * 2 * G); if (rim < 0.02) q /= 0.69;                                                                                           // the neck glugs: a third of the time nothing comes
      this.head = Math.min(headFor(q, rim, lip.spout, l.liquid?.nu ?? 1), this.most); this.want = !V ? 70 * RAD : tiltFor(V, l.m3, lip.r, lip.y, this.enough ? -0.012 : this.head);
      if ((this.enough && this.auto) || empty) { if ((this.wait += dt) > (empty ? 0.7 : 0.25)) this.stop(); } else this.wait = 0;
    } else if (coming) { this.want = !V ? 45 * RAD : Math.max(0, tiltFor(V, l.m3, lip.r, lip.y, -0.002) - 7 * RAD) * (this.far > 0.09 ? 0.45 : 1); } else this.want = 0;
    const slow = coming ? 130 : phase === 'back' ? 260 : 95, down = 260, d = this.want - this.th, tick = Math.min(dt, 0.05); this.spin += clamp(clamp(d * 9, -down * RAD, slow * RAD) - this.spin, -22 * tick, (coming ? 12 : 7) * tick); this.th = Math.max(0, this.th + this.spin * tick);
    if (phase === 'pour' && l.slope) { const calm = Math.exp(-dt * 9); l.slope.x *= calm; l.slope.z *= calm; l.rate.x *= calm; l.rate.z *= calm; }                 // what runs over the lip takes the slosh with it
    // the stream flies a little forward: the lip stays so far behind the middle, just inside the near edge, and as low as body and table allow
    const p = this.centre(a).add(this.shift), v = Math.max(0.16, 0.75 * Math.sqrt(2 * G * Math.max(this.head, 0.0005))), fall = Math.max(this.aim.y - (to.liquid?.surfaceY ?? to.under), 0.02), far = v * ((Math.sqrt(0.1225 * v * v + 2 * G * fall) - 0.35 * v) / G), sin = Math.sin(this.th), cos = Math.cos(this.th);
    let s = clamp(-far, -(to.R - 0.006), 0); if (to.R + s > 0.05) s = 0.05 - to.R; let y = 0.022; if (phase === 'pour' || (phase === 'back' && l.pouring)) y = Math.max(y, ((to.R + s + 0.005) * cos) / Math.max(sin, 0.05)); else { s = -(to.R + 0.022); y = 0.05; }
    y = clamp(Math.max(y, to.under + this.tall * cos + 0.014 - p.y), 0.02, 0.32); p.addScaledVector(dir, s); p.y += y;
    if (coming && Math.hypot(this.aim.x - p.x, this.aim.z - p.z) > 0.05) p.y += 0.035;                                          // over the edge, not through it
    // a hand starts and stops softly, or the water would be on the counter before the glass
    const A = coming ? this.calm : 5, gap = c.copy(p).sub(this.aim), r = (this.far = gap.length()), step = Math.min(dt, 0.05); if (r > 1e-6) gap.multiplyScalar(Math.min(1, r / 0.08, Math.sqrt(1.3 * A * r)) / r); this.vel.add(gap.sub(this.vel).clampLength(0, 1.6 * A * step)); this.aim.addScaledVector(this.vel, step); b.crossVectors(UP, dir); this.quat.setFromAxisAngle(b, this.th).multiply(this.q0); this.steer.aim(this.aim, this.quat);
    if (coming && ((this.steer.err < 0.03 && r < 0.02 && Math.abs(d) < 0.12) || this.t > 2.6)) { this.phase = 'pour'; this.up = 0; this.wait = 0; }
  },

  // ---------------------------------------------------------------- warm and cold
  /** What comes hot out of the asset ("celsius"). */
  heat() { const r = this.sys.physics?.byNode?.get(this.node); if (!r?.body) return; const T = this.warm; this.warm = null; if (!this.fill()) return; const th = thermalOf(this.sys), h = th.of(r); th.look(h); h.T = T; },
  /** Hot coffee warms the mug it runs into, cold milk cools the coffee. */
  carryHeat(th) { const { to, liquid: l } = this; if (!to.rec || !l.pouring) return; th.wetted(to.rec, th.temperature(this.node), 0, true); },

  // ---------------------------------------------------------------- a sip
  /** Only from glasses and cups, and only what one drinks. */
  get drinkable() { const { k, liquid: l } = this; if (k.drink !== undefined) return !!k.drink; const names = this.sys.fx?.LIQUIDS; if (NO_DRINK.test(String(k.content ?? ''))) return false; if (names && l) for (const n in names) if (names[n] === l.liquid && NO_DRINK.test(n)) return false; return (k.capacity ?? 0.3) <= 0.75 && (this.rim ?? 0) > 0.009; },
  drink() {
    const l = this.fill(); if (this.phase || !this.held || !l || l.litres < 0.0015 || this.shut || !this.drinkable) return false; const { dir, lip } = this; this.eyes(); dir.copy(eyeF).negate(); this.turnTo(dir, true); this.tall = lip.y; if (!this.steer.start(this.node, a.set(lip.x * lip.r, lip.y, lip.z * lip.r), { speed: 0.9, ghost: !this.look().load })) return false;
    this.phase = 'sip'; this.t = 0; this.th = 0; this.gulp = 0; const hot = thermalOf(this.sys).temperature(this.node) > 58; this.size = Math.min(hot ? 0.007 : 0.024, l.litres); this.steer.at(this.aim); return true;
  },
  sip(dt) {
    const { liquid: l, lip, dir, sys, t } = this, V = l.vessel, cam = sys.camera.position, there = t > 0.35 && this.steer.err < 0.03, over = this.gulp >= this.size || t > 2.6; this.eyes(); dir.copy(eyeF).negate(); this.q0.setFromUnitVectors(b.set(lip.x, 0, lip.z), dir);
    this.want = over ? 0 : Math.min(there && V ? tiltFor(V, l.m3, lip.r, lip.y, 0.0008) : 0.12, 100 * RAD); const d = this.want - this.th; this.th += clamp(d, -2.6 * dt, 1.9 * dt); a.copy(cam).addScaledVector(eyeF, 0.085).addScaledVector(UP, -0.088); if (over) a.addScaledVector(eyeF, 0.12).addScaledVector(UP, -0.12);
    this.aim.lerp(a, 1 - Math.exp(-dt / 0.09)); b.crossVectors(UP, dir); this.quat.setFromAxisAngle(b, this.th).multiply(this.q0); this.steer.aim(this.aim, this.quat);
    if (there && !over && Math.abs(d) < 0.06) { if (!this.gulp) play(sys, 'sip', cam, 0.5, 0.94 + 0.12 * Math.random()); const x = Math.min(this.size - this.gulp + 1e-6, (this.size / 0.55) * dt); this.gulp += x; l.add(-x); }
    if (over && this.th < 0.15) { this.phase = ''; this.steer.stop(true); l.lid = this.shut; if (this.gulp > 0) sys.events?.emit('drink', { node: this.node, litres: this.gulp, liquid: l.liquid }); }
  },

  // ---------------------------------------------------------------- caps, lids, tabs, corks
  unlock() {
    const { sys, node } = this; if (this.sealed) { this.sealed = false; const tab = this.k.seal === 'tab', T = this.parts.get('tab') ?? node; play(sys, tab ? 'can_open' : 'cork_pop', T, 0.5); if (tab) sys.fx?.puff?.({ at: this.top(new THREE.Vector3()), size: 0.01, density: 0.12, seconds: 0.5, white: 1, count: 2, speed: 0.12, rise: 0.05 }); }
    const j = this.lidJoint; if (this.jointNode && !j) this.jointNode = null;                       // a lid that nobody can move is no lid
    if (j && j.open01 < 0.35) { j.target(j.farValue ?? j.max); this.opened = true; this.rest = 0; } else if (this.cap && !this.loose && this.capOff < 1 && this.capPhase !== 'off') { this.capPhase = 'off'; this.cap.t = 0; if (this.k.seal !== 'cork') play(sys, 'bottle_cap', this.cap.node, 0.3, 0.9); }
  },
  /** The lid that was opened for pouring is closed as soon as the thing stands again. */
  closeLid(dt) { const j = this.lidJoint, r = this.sys.physics?.byNode?.get(this.node); if (!j) { this.opened = false; return; } if (this.held || this.phase || (r?.speed ?? 0) > 0.04) { this.rest = 0; return; } if ((this.rest += dt) < 0.45) return; this.opened = false; if (j.open01 > 0.05) j.target(j.home !== undefined ? j.home / (j.unit || 1) : j.min); },
  top(out) { this.node.updateWorldMatrix(true, false); return this.node.localToWorld(out.set(0, this.mouth ?? 0.1, 0)); },
  /** 'off': turns and rises, then goes to the other hand. 'away': stays there. 'on': comes back and is screwed down. */
  moveCap(dt) {
    const k = this.cap, p = this.capPhase; if (!k || !p || this.loose) return; const n = k.node, { sys } = this; k.t += dt; const rec = sys.physics?.byNode?.get(this.node), screw = this.k.seal === 'cork' ? 0 : -3 * Math.PI, TURN = 0.55, GO = 0.35;
    if (p === 'off') { const u = Math.min(k.t / TURN, 1), w = smooth(0, 1, (k.t - TURN) / GO); this.lifted(u, screw); if (w > 0) this.toOther(w); if (u >= 1) this.capOff = 1; if (w >= 1) this.capPhase = 'away'; }
    else if (p === 'away') {
      this.toOther(1); const v = rec?.speed ?? 0, q = rec?.body?.rotation(), used = this.held || this.phase; if (!used && (!q || v > 1.5)) { this.release(); return; }
      if (used || v > 0.04 || 1 - 2 * (q.x * q.x + q.z * q.z) < 0.94) k.t = 0; else if (k.t > 0.35) { this.capPhase = 'on'; k.t = 0; k.from.copy(n.position); k.fromQ.copy(n.quaternion); }
    } else if (p === 'on') {
      if (this.held && this.phase) { this.capPhase = 'off'; k.t = TURN; } const w = smooth(0, 1, k.t / GO), u = clamp((k.t - GO) / TURN); if (w < 1) { this.lifted(1, screw); a.copy(n.position); q1.copy(n.quaternion); n.position.lerpVectors(k.from, a, w); n.quaternion.slerpQuaternions(k.fromQ, q1, w); } else { this.capOff = 1 - u; this.lifted(1 - u, screw); }
      if (u >= 1) { this.capOff = 0; this.capPhase = ''; n.position.copy(k.p0); n.quaternion.copy(k.q0); play(sys, 'bottle_cap', n, 0.18, 1.1); }
    }
    this.show(n);
  },
  /** Pose of the cap when it is unscrewed by u: it turns against the clock and climbs out of the thread. */
  lifted(u, turn) { const k = this.cap, s = 1 - (1 - u) ** 2; k.node.quaternion.setFromAxisAngle(UP, -turn * s).multiply(k.q0); k.node.position.copy(k.p0); k.node.position.y += 0.008 * u + 0.022 * smooth(0.6, 1, u); },
  /** Moves it from its place above the neck to the other hand, w = 1: it is there. */
  toOther(w) {
    const k = this.cap, n = k.node, cam = this.sys.camera, e = cam.matrixWorld.elements; k.parent.updateWorldMatrix(true, false); a.set(e[12], e[13], e[14]); for (let i = 0; i < 3; i++) { a.x += e[i * 4] * OTHER[i] * (i === 2 ? -1 : 1); a.y += e[i * 4 + 1] * OTHER[i] * (i === 2 ? -1 : 1); a.z += e[i * 4 + 2] * OTHER[i] * (i === 2 ? -1 : 1); }
    k.parent.worldToLocal(a); m1.copy(k.parent.matrixWorld).invert(); q1.setFromRotationMatrix(m1); this.eyes(); q2.setFromAxisAngle(UP, Math.atan2(-eyeF.x, -eyeF.z)); q1.multiply(q2).multiply(k.q0); a.sub(b.copy(k.off).applyQuaternion(q1)); n.position.lerp(a, w); n.quaternion.slerp(q1, w);
  },
  show(n) { if (!n.matrixAutoUpdate) { n.updateMatrix(); } n.matrixWorldNeedsUpdate = true; this.sys.world?.touch?.(n); },
  /** The bottle flew away without its cap: the cap is a loose thing now. */
  release() {
    const k = this.cap, { sys, node } = this; if (!k || this.loose || !sys.physics?.adopt) return; k.node.updateWorldMatrix(true, false); const g = new THREE.Group(); g.name = 'cap'; g.userData = { id: `${node.userData?.id ?? 'bottle'}_cap`, hs: JSON.stringify({ prop: true, mass: 0.004, mat: 'plastic', name: 'cap' }) }; k.node.matrixWorld.decompose(g.position, g.quaternion, c); sys.scene.add(g); g.updateMatrixWorld(true); g.attach(k.node); this.loose = g; this.capPhase = 'loose'; sys.physics.adopt(g);
  },
  /** The cap is in the hand and the hand is at the bottle: on it goes. */
  putCapOn() {
    const k = this.cap, g = this.loose; if (!k || !g) return false; const { sys } = this; sys.physics.remove(g, { keepNode: true }); k.parent.attach(k.node); g.removeFromParent(); this.loose = null; k.from.copy(k.node.position); k.fromQ.copy(k.node.quaternion); k.t = 0; this.capPhase = 'on'; return true;
  },

  // ---------------------------------------------------------------- the hand
  interact(kind, ev) {
    if (ev.tool) {
      if (kind === 'press') { const on = this.start(ev.node, ev.point, ev.normal); this.refused = on ? -1 : this.sys.time; return on; } if (kind === 'use') return this.refused === this.sys.time ? false : this.pours(ev) || this.drink();
      if (!this.phase) return kind === 'release'; if (kind === 'drag') { this.eyes(); this.shift.addScaledVector(eyeR, ev.dx).addScaledVector(eyeF, ev.dy).clampLength(0, 0.3); if (ev.wheel) this.faster = clamp(this.faster * 1.25 ** Math.sign(ev.wheel), 0.3, 3); return true; }
      if (kind === 'release') { if (this.phase === 'sip') return true; const n = ev.time < 0.26 && this.phase !== 'back' && !this.brim ? this.portion() : 0; if (n) this.auto = n; else this.stop(); return true; } return false;
    }
    if (!ev.held || ev.held === this.node) return false; if (ev.held === this.loose) return (kind === 'press' || kind === 'use') && this.putCapOn();
    const p = pourOf(this.sys, ev.held); if (!p) return false; if (kind === 'press') { this.by = p.start(this.node, ev.point, null) ? p : null; return !!this.by; } if (kind === 'use') return p.start(this.node, ev.point, null, 9);
    if (!this.by) return false; ev.tool = true; try { return this.by.interact(kind, ev); } finally { ev.tool = false; if (kind === 'release') this.by = null; }
  },
  /** Litres of a short click: a glass gets full, over a sink it is emptied, a plant gets a little. Nobody pours water on the bare floor or counter with a click. */
  portion() { const { to, sys } = this; if (to.liquid || this.sink) return 9; return to.node && (sys.physics?.recOf?.(to.node)?.kind === 'prop' || sys.interact?.registry?.chain?.(to.node)?.length) ? PORTION : 0; },
  /** E: into the glass one looks at. Everything else is a sip, or nothing. */
  pours(ev) { if (!ev.node || !this.fill()) return false; this.opening(ev.node, ev.point); return !!this.to.liquid && this.start(ev.node, ev.point, ev.normal, 9); },
  prompt(ev) { if (!ev.held || ev.held === this.node) return null; if (ev.held === this.loose) return 'Put the cap back on'; const p = pourOf(this.sys, ev.held); return p && this.open && p.litres > 0.0004 && (this.liquid ? this.liquid.level < fullOf(this.sys, this.node, this.liquid) - 0.02 : true) ? 'Pour' : null; },
};
