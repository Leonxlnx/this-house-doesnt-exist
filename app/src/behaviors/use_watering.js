// Watering can. {"behavior": "use_watering", "litres": 1.1}. Hold the right button on a plant: the can tips, the rainier the emptier it is, and water falls where one looks. Wet soil turns dark and
// dries slowly; a pot that has had enough runs over at its foot. Water beside the pot makes a puddle. Held under a running tap (or put in the sink below it) it fills up again.
import * as THREE from 'three';
import { RAD, Rub, Steer, adopt, boxOf, clamp, isHeld, lerp, matName, meshesOf, note, onPlane, propOf, recOf, release, smooth, sound, toNode, touch, v3, handFrame } from './use_common.js';

const FULL = 1.6, FLOW = 0.055, UPWARD = 48 * RAD, SPEED = 0.95, ABOVE = 0.15, SOIL = /soil|dirt|potting/;          // litres, litres a second, angle of the rose, metres a second, height over the soil
const _a = v3(), _b = v3(), _p = v3(), _w = v3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
/** Pots that got water: litres now, soil meshes, the look before. */
const pots = new Map(), wet = new Map();
const dark = (m, k) => { const key = `${m.uuid}:${k}`; let w = wet.get(key); if (!w) { w = m.clone(); w.name = `${m.name}_wet${k}`; w.color.multiplyScalar(k === 2 ? 0.42 : 0.66); w.roughness = Math.max(0.3, (m.roughness ?? 1) - 0.18 * k); wet.set(key, w); } return w; };
function soilOf(node) { const l = []; for (const m of meshesOf(node)) if (!Array.isArray(m.material) && SOIL.test(matName(m) + ' ' + m.name)) l.push(m); return l; }
/** Litres a pot takes until it runs over: a fifth of its volume. */
const roomIn = (rec) => clamp(rec?.bh ? 1.6 * rec.bh.x * rec.bh.z * Math.min(rec.bh.y, 0.2) * 1000 * 0.35 : 1.2, 0.12, 4);
export function water(sys, node, litres, point) {
  let p = pots.get(node); if (!p) { const s = soilOf(node); if (!s.length) return 0; const r = recOf(sys, node); pots.set(node, (p = { sys, node, soil: s.map((m) => [m, m.material]), n: 0, room: roomIn(propOf(sys, node)), k: 0, over: 0, rec: r })); }
  p.n += litres; const spare = Math.max(0, p.n - p.room); if (spare > 0) { p.n = p.room; p.over += spare; if (p.over > 0.02) { const b = (p.box ??= boxOf(node)), a = Math.random() * 6.28, at = node.localToWorld(v3((b.min.x + b.max.x) / 2 + Math.cos(a) * ((b.max.x - b.min.x) / 2 + 0.02), b.min.y + 0.004, (b.min.z + b.max.z) / 2 + Math.sin(a) * ((b.max.z - b.min.z) / 2 + 0.02))); try { sys.fx?.spill?.({ at, litres: p.over }); } catch { /* no puddle */ } p.over = 0; } } shade(p); void point; return litres;
}
function shade(p) { const s = p.n / p.room, k = s > 0.34 ? 2 : s > 0.05 ? 1 : 0; if (k === p.k) return; p.k = k; for (const [m, was] of p.soil) { release(p.sys, m); m.material = k ? dark(was, k) : was; adopt(p.sys, m); touch(p.sys, m); } }
export const litresIn = (node) => pots.get(node)?.n ?? 0;
export default {
  name: 'use_watering',
  setup(node, hs, sys) { this.sys = sys; this.litres = hs.litres ?? 1.1; this.steer = new Steer(sys); this.rub = new Rub(sys, 'water'); this.on = false; this.tip = 0; this.flow = 0; this.spray = null; this.given = 0; this.log = 0; this.cup = { kind: 'can', node, surfaceY: -100, catches: (p) => this.catches(p), accept: (m3) => this.fill(m3 * 1000) }; sys.fx?.receivers?.add?.(this.cup); },
  dispose() { if (this.steer.on) this.steer.stop(); this.rub.stop(); this.spray?.dispose?.(); this.sys.fx?.receivers?.delete?.(this.cup); },
  /** Body, rose and the direction of the spout from the drawing: the foot is the body, the long side beyond it the spout. */
  learn() {
    if (this.rose) return; const pts = []; for (const m of meshesOf(this.node)) { const M = toNode(this.node, m), P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) pts.push(v3().fromBufferAttribute(P, i).applyMatrix4(M)); } const all = new THREE.Box3().setFromPoints(pts), foot = new THREE.Box3().setFromPoints(pts.filter((p) => p.y < all.min.y + 0.03)), c = foot.getCenter(v3()); let sg = v3(1, 0, 0), far = 0; for (const k of ['x', 'z']) for (const s of [1, -1]) { const e = (s > 0 ? all.max[k] - c[k] : c[k] - all.min[k]); if (e > far) { far = e; sg = v3(k === 'x' ? s : 0, 0, k === 'z' ? s : 0); } }
    this.dir = sg; const tip = pts.filter((p) => p.clone().sub(c).dot(sg) > far - 0.022), t = new THREE.Box3().setFromPoints(tip).getCenter(v3()); this.rose = t; this.c = c.setY(all.min.y); this.r = Math.max(0.04, (foot.max.z - foot.min.z) * 0.5 * (Math.abs(sg.x) ? 1 : 0) + (foot.max.x - foot.min.x) * 0.5 * (Math.abs(sg.z) ? 1 : 0)); this.top = Math.min(all.max.y - all.min.y, 0.20); this.out = sg.clone().multiplyScalar(Math.cos(UPWARD)).add(v3(0, Math.sin(UPWARD), 0));
  },
  catches(p) { if (!this.rose || this.litres >= FULL || this.on) return false; _w.copy(this.c).applyMatrix4(this.node.matrixWorld); return Math.hypot(p.x - _w.x, p.z - _w.z) < this.r * 0.95 && Math.abs(_a.set(0, 1, 0).applyQuaternion(this.node.getWorldQuaternion(_q)).y) > 0.86; },
  fill(l) { const was = this.litres; this.litres = Math.min(FULL, this.litres + l); if (was < FULL && this.litres >= FULL) { note(this.sys, 'The can is full'); sound(this.sys, 'water_hit', this.node); } },
  can(ev) { const n = ev.node && recOf(this.sys, ev.node)?.node; return n && ev.distance < 1.9 && (pots.has(n) || soilOf(n).length) ? 'Water plant' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (!ev.tool || !isHeld(sys, node)) return false;
    if (kind === 'press') { if (!(ev.distance < 1.9) || !ev.point) return false; this.learn(); if (this.litres < 0.01) { note(sys, 'The can is empty'); sound(sys, 'water_hit', node, 0.6); return true; } if (!this.steer.start(node, this.rose, { speed: 1.5 })) return false; this.on = true; this.p = ev.point.clone(); this.away = handFrame(sys, v3(0, 1, 0)).away.clone(); this.told = 0; return true; }
    if (kind === 'drag') { if (this.on && ev.hand) { const q = onPlane(sys, ev.hand, this.p, v3(0, 1, 0), _p); if (q) { _w.copy(q).sub(sys.camera.position); if (Math.hypot(_w.x, _w.z) < 1.9) this.p.lerp(q, 0.25); } } return true; }
    if (kind === 'release') { this.end(); return true; } return false;
  },
  end() { this.on = false; if (this.steer.on) this.steer.stop(); if (this.log > 0.004) this.sys.events?.emit?.('watered', { node: this.last ?? null, litres: this.log }); this.log = 0; },
  /** How far it has to be tipped before water comes: less water, more tilt. */
  get need() { return lerp(62, 16, clamp(this.litres / FULL)) * RAD; },
  fixed(h) {
    const { sys, node } = this, r = propOf(sys, node); if (!r?.body) return; if (!this.rose) { if (r.awake || r.held) this.learn(); if (!this.rose) return; }
    if (this.on) {
      if (!isHeld(sys, node) || !this.steer.on && this.tip > 0) { this.end(); } else {
        this.tip = Math.min(this.need + 14 * RAD, this.tip + h * 1.7); const e = UPWARD - this.tip, vy = SPEED * Math.sin(e), t = (vy + Math.sqrt(vy * vy + 2 * 9.81 * ABOVE)) / 9.81, far = SPEED * Math.cos(e) * t; _q.setFromUnitVectors(this.dir, this.away); _q2.setFromAxisAngle(_a.crossVectors(v3(0, 1, 0), this.away).normalize(), this.tip).multiply(_q); this.steer.aim(_b.copy(this.p).addScaledVector(this.away, -far).setY(this.p.y + ABOVE), _q2); this.steer.fixed(h);
      }
    } else if (this.tip > 0) this.tip = Math.max(0, this.tip - h * 3);
    // what comes out depends on how the can really stands, also when it is only thrown over
    _q.copy(r.q1); const nose = -Math.asin(clamp(_a.copy(this.dir).applyQuaternion(_q).y, -1, 1)), share = this.litres > 0.004 ? smooth((nose - this.need) / (12 * RAD)) : 0; this.flow += (share - this.flow) * (1 - Math.exp(-h * 9)); if (this.flow < 0.01) this.flow = 0;
    this.cup.surfaceY = !this.on ? _w.copy(this.c).applyQuaternion(r.q1).add(r.p1).y + lerp(0.015, this.top * 0.85, this.litres / FULL) : -100; if (!this.flow) return; const l = Math.min(this.litres, this.flow * FLOW * h); this.litres -= l; this.given += l; if (this.litres <= 0.004) { this.litres = 0; note(sys, 'The can is empty'); }
    if (this.given > 0.0035) { const n = this.given; this.given = 0; this.land(r, n); }
  },
  /** Where the water arrives: follows the middle jet through the air. */
  land(r, litres) {
    const { sys } = this, p = _p.copy(this.rose).applyQuaternion(r.q1).add(r.p1), v = _w.copy(this.out).applyQuaternion(r.q1).multiplyScalar(SPEED).clone(), from = p.clone(); let hit = null; for (let i = 0; i < 14 && !hit; i++) { const to = from.clone().addScaledVector(v, 0.045); v.y -= 9.81 * 0.045; const d = to.clone().sub(from), len = d.length(); hit = sys.physics.raycast(from, d.normalize(), len, { exclude: this.node }); from.copy(to); } if (!hit) return;
    const at = hit.point, n = (hit.rec ?? recOf(sys, hit.node))?.node ?? hit.node; let to = n && water(sys, n, litres, at) ? n : null; if (!to) for (const x of pots.keys()) if (x.parent && x.getWorldPosition(_a).distanceTo(at) < 0.12) { water(sys, x, litres, at); to = x; break; } if (to) { this.log += litres; this.last = to; if (Math.random() < 0.3) sound(sys, 'water_hit', at, 0.5, 0.8); } else { let sink = false; for (const c of sys.fx?.receivers ?? []) if (c !== this.cup && c.catches?.(at)) sink = true; if (!sink) try { sys.fx?.spill?.({ at, litres }); } catch { /* no puddle */ } }
  },
  update(dt) {
    if (this.flow > 0 && !this.spray && this.rose) { try { this.spray = this.sys.fx?.shower?.({ from: this.node, offset: this.rose.clone(), dir: this.out.clone(), mode: 'rose', jets: 36, radius: 0.020, spread: 0.20, speed: SPEED + 0.25, drop: 0.0010, max: FLOW, level: 0, life: 0.7, density: 0.6, sound: null }) ?? null; } catch (e) { this.sys.report?.('watering can', e); this.spray = { level: 0 }; } }
    if (this.spray) this.spray.level = this.flow; this.rub.to(this.flow * 0.6, this.node.position, dt);
    if ((this.t = (this.t ?? 0) + dt) > 4) { for (const [n, p] of pots) { if (p.sys !== this.sys) continue; if (!n.parent) { pots.delete(n); continue; } if (p.by !== undefined && p.by !== this) continue; p.by = this; p.n = Math.max(0, p.n - (p.room * this.t) / 900); shade(p); if (!p.n) pots.delete(n); } this.t = 0; }
  },
};
