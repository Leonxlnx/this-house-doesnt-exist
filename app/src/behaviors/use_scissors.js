// Scissors: cut paper, cards, tape and tissue along the way the hand goes. {"behavior": "use_scissors"}. Right button (or left button on the paper) and move: the blades open and close
// about every four centimetres, the slit follows them. Where the cut reaches an edge or itself, the pieces fall apart. E snips in the air.
import * as THREE from 'three';
import { Ink } from './use_ink.js';
import { cutSheet, slitsOf } from './use_sheet.js';
import { Rub, Steer, boxOf, burst, clamp, handFrame, isHeld, isPaper, islands, onPlane, orient, pivot, recOf, sound, split, touch, v3 } from './use_common.js';

const SPEED = 0.22, BITE = 0.042, WIDE = 34 * Math.PI / 180, SHUT = 2 * Math.PI / 180;      // m/s of cutting, metres per snip, angle between the blades
const EDGE = 0.028;                                                                        // a cut that starts this near to an edge starts at the edge
const THICK = 0.006, NOT = /magazine|newspaper|book|parcel|box|envelope|notepad|pad$|sticky notes/;
const _p = v3(), _n = v3(), _t = v3(), _l = v3(), _d = v3(), _q = new THREE.Quaternion(), _r = v3(), _w = v3(), _m = new THREE.Matrix4();
const cross = (a, b, c, d) => { const o = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); return o(a, b, c) * o(a, b, d) < 0 && o(c, d, a) * o(c, d, b) < 0; };

export default {
  name: 'use_scissors',
  setup(node, hs, sys) { this.sys = sys; this.steer = new Steer(sys); this.rub = new Rub(sys, 'scissors'); this.parts = null; this.angle = null; this.want = 0.2; this.cut = null; this.air = 0; },
  dispose() { this.finish(); this.rub.stop(); this.parts?.undo(); this.parts = null; },
  /** Two halves and the rivet. The pivot lies 12 mm left of the origin (small/scissors). */
  open(a) {
    if (!this.parts) {
      const list = islands(this.node), b = boxOf(this.node), px = this.px = -0.012, blades = list.filter((e) => e.box.min.x < px - 0.06).sort((p, q) => p.box.min.y + p.box.max.y - q.box.min.y - q.box.max.y); if (blades.length < 2) { this.parts = { undo() {} }; this.angle = a; return; }
      const half = new Map([[blades[0], 'low'], [blades[1], 'high']]); for (const e of list) if (!half.has(e)) { const c = e.box.getCenter(v3()); if (c.x > px + 0.006 && e.box.max.x > px + 0.02) half.set(e, c.z < 0 ? 'low' : 'high'); } this.built = {}; for (const [e, n] of [[blades[0], 'low'], [blades[1], 'high']]) { let i = e.tris[0]; for (const k of e.tris) if (e.xyz[k * 3] < e.xyz[i * 3]) i = k; this.built[n] = Math.asin(clamp(e.xyz[i * 3 + 2] / Math.max(0.05, px - e.xyz[i * 3]), -0.9, 0.9)); }
      const key = (e) => `${e.mesh.uuid}:${e.tris[0]}`, names = new Map([...half].map(([e, n]) => [key(e), n])); this.parts = split(this.sys, this.node, (e) => names.get(key(e)) ?? 'body'); for (const n of ['low', 'high']) if (this.parts[n]) pivot(this.parts[n], v3(px, 0, 0)); this.y = (b.min.y + b.max.y) / 2;
    }
    this.angle = a; for (const [n, s] of [['low', 1], ['high', -1]]) { const g = this.parts[n]; if (g) { g.rotation.y = (s * a) / 2 - this.built[n]; touch(this.sys, g); } }
  },
  target(ev) { if (!ev?.node || ev.distance > 1.7 || !ev.normal) return null; const r = recOf(this.sys, ev.node); if (!r || r.kind !== 'prop' || !isPaper(r) || r.held || NOT.test(r.hs.name ?? '')) return null; const face = Ink.of(this.sys, r.node).face(ev.normal); if (!face || face.a !== 1 || Ink.of(this.sys, r.node).hidden) return null; const b = boxOf(r.node); return b.max.y - b.min.y < Math.max(THICK, 0.14 * Math.max(b.max.x - b.min.x, b.max.z - b.min.z)) ? { rec: r, box: b, face } : null; },
  can(ev) { const r = recOf(this.sys, ev?.node); return r && isPaper(r) && r.kind === 'prop' && this.target(ev) ? 'Cut' : null; },
  interact(kind, ev) {
    if (kind === 'drag') { this.cut?.hand.copy(ev.hand); return true; } if (kind === 'release') { this.finish(); return true; } if (!ev.tool || !isHeld(this.sys, this.node)) return false;
    if (kind === 'use') { if (this.sys.input?.down?.('Mouse2')) return false; this.open(this.angle ?? 0.3); this.air = 0.001; return true; } if (kind !== 'press') return false; const t = this.target(ev); if (!t) return false; const node = t.rec.node; this.open(WIDE);
    if (!this.steer.start(this.node, v3(this.px - 0.03, this.y ?? 0.005, 0), { speed: 2 })) return false; const p = node.worldToLocal(ev.point.clone()), n = ev.normal.clone().transformDirection(_m.copy(node.matrixWorld).invert()), { away } = handFrame(this.sys, ev.normal, v3(), v3());
    // from the nearest edge, a little outside, straight to where the person began
    const c = (this.cut = { ...t, node, n, y: p.y, hand: ev.hand.clone(), path: [], pos: [p.x, p.z], dir: away.clone(), len: 0, bite: 0, ready: false, line: null }), b = t.box, side = [[p.x - b.min.x, [b.min.x - 0.004, p.z]], [b.max.x - p.x, [b.max.x + 0.004, p.z]], [p.z - b.min.z, [p.x, b.min.z - 0.004]], [b.max.z - p.z, [p.x, b.max.z + 0.004]]].sort((x, y) => x[0] - y[0])[0]; if (side[0] < EDGE) { c.path.push(side[1]); c.dir.set(p.x - side[1][0], 0, p.z - side[1][1]).transformDirection(node.matrixWorld); } c.path.push([p.x, p.z]); return true;
  },
  finish() { const c = this.cut; this.cut = null; if (this.steer.on) this.steer.stop(); if (this.parts) this.want = 0.2; if (c && c.len > 0.002 && c.rec.body) this.divide(c); else if (c?.line) c.ink.faces.get(c.face.key)?.strokes.splice(c.ink.faces.get(c.face.key).strokes.indexOf(c.line), 1); },
  divide(c) { try { const got = cutSheet(this.sys, c.rec, c.path.slice()); if (got) { this.last = got; burst(this.sys, 'tear', c.rec.p1, 0.05, 0.12); this.sys.events?.emit?.('cut', { node: c.node, pieces: got.map((r) => r.node) }); return true; } } catch (e) { this.sys.report?.('use_scissors', e); } return false; },
  fixed(h) {
    const c = this.cut; if (!c) return; if (!c.rec.body || !c.node.parent || !this.steer.on) { this.cut = null; this.steer.stop(); return; } const { sys } = this, M = c.node.matrixWorld; c.node.updateWorldMatrix(true, false); _n.copy(c.n).transformDirection(M); _p.set(c.pos[0], c.y, c.pos[1]).applyMatrix4(M);
    const goal = onPlane(sys, c.hand, _p, _n, _t); let step = 0; if (goal && c.ready) { _d.copy(goal).sub(_p); _d.addScaledVector(_n, -_d.dot(_n)); const l = _d.length(); if (l > 0.0015) { step = Math.min(SPEED * h, l); _d.divideScalar(l); c.dir.lerp(_d, 1 - Math.exp(-h * 14)).normalize(); _p.addScaledVector(_d, step); } }
    const l = c.node.worldToLocal(_l.copy(_p)); c.pos[0] = l.x; c.pos[1] = l.z; c.len += step; c.bite += step; const last = c.path[c.path.length - 1]; if (Math.hypot(l.x - last[0], l.z - last[1]) > 0.0025) this.point(c, [l.x, l.z]);
    // blades across the paper, the lower one under it: their plane stands on the paper along the cut
    _w.crossVectors(_n, c.dir).normalize(); orient(_r.set(-1, 0, 0), c.dir, _d.set(0, 1, 0), _w, _q); this.steer.aim(_p, _q); this.steer.fixed(h); if (!c.ready && this.steer.err < 0.006) { c.ready = true; sound(sys, 'snip', _p, 0.5); }
    const k = (c.bite % BITE) / BITE; this.want = k < 0.16 ? SHUT + (WIDE - SHUT) * (k / 0.16) : WIDE + (SHUT - WIDE) * ((k - 0.16) / 0.84); if (c.bite >= BITE) { c.bite -= BITE; sound(sys, 'snip', _p); } this.rub.to(step / (SPEED * h), _p, h);
    if (c.out) { const c2 = this.cut; this.cut = null; if (this.divide(c2)) { this.steer.stop(); } else { this.steer.stop(); } }
  },
  point(c, p) {
    const n = c.path.length; c.path.push(p); const b = c.box, outside = p[0] < b.min.x - 0.001 || p[0] > b.max.x + 0.001 || p[1] < b.min.z - 0.001 || p[1] > b.max.z + 0.001; c.ink ??= Ink.of(this.sys, c.node); c.line ??= c.ink.begin(c.face, { color: '#1a1a1a', width: 0.00035, alpha: 0.55, kind: 'slit' }); if (!outside) c.ink.add(c.face, c.line, p[0], p[1]);
    // over the edge, through an older slit or through itself
    if (outside && c.len > 0.004) c.out = true; else { const a = c.path[n - 1]; for (let i = 0; i + 1 < n - 2 && !c.out; i++) if (cross(a, p, c.path[i], c.path[i + 1])) c.out = true; for (const l of slitsOf(c.node)) for (let i = 0; i + 1 < l.length && !c.out; i++) if (cross(a, p, l[i], l[i + 1])) c.out = true; if (c.out) { const d = Math.hypot(p[0] - a[0], p[1] - a[1]) || 1; c.path.push([p[0] + ((p[0] - a[0]) / d) * 0.0008, p[1] + ((p[1] - a[1]) / d) * 0.0008]); } }
  },
  update(dt) {
    if (this.air) { this.air += dt; const k = this.air / 0.32; if (k >= 1) { this.air = 0; this.open(0.3); } else { const was = this.angle; this.open(k < 0.45 ? 0.3 + (WIDE - 0.3) * (k / 0.45) : WIDE + (SHUT - WIDE) * ((k - 0.45) / 0.55)); if (k > 0.5 && was > this.angle && !this.snipped) { this.snipped = true; sound(this.sys, 'snip', this.node); } } if (!this.air) this.snipped = false; return; }
    if (this.angle !== null && Math.abs(this.angle - this.want) > 1e-3) this.open(this.angle + clamp(this.want - this.angle, -dt * 9, dt * 9)); if (!this.cut && this.rub.h) this.rub.to(0, null, dt); this.cut?.ink?.flush();
  },
};
