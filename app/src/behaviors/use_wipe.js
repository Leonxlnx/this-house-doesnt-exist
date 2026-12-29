// Cloth, sponge, paper towel, tissue: wipe with it. {"behavior": "use_wipe"}. Right button on a surface and move: it is pressed flat and follows the hand; crumbs, drops and part of a
// puddle go with it, dust too. It takes up water until it is full, then it only smears: E wrings a sponge or a cloth out (over the sink), paper is just wet.
import * as THREE from 'three';
import { Rub, Steer, boxOf, clamp, handFrame, isHeld, note, onPlane, orient, propOf, recOf, sound, v3 } from './use_common.js';

const TAKES = [[/sponge/, 0.060], [/towel|cloth|rag|napkin/, 0.045], [/tissue/, 0.004], [/paper/, 0.012]];       // litres until it is full
const _p = v3(), _n = v3(), _t = v3(), _c = v3(), _q = new THREE.Quaternion();
export default {
  name: 'use_wipe',
  setup(node, hs, sys) { this.sys = sys; const n = hs.name ?? ''; this.full = hs.litres ?? TAKES.find(([re]) => re.test(n))?.[1] ?? 0.02; this.paper = /tissue|paper/.test(n); this.wet = 0; this.job = null; this.steer = new Steer(sys); this.rub = new Rub(sys, 'cloth'); this.way = 0; this.bits = 0; this.drips = 0; },
  dispose() { this.end(); this.rub.stop(); },
  /** Flat side of the thing: thinnest axis of its box. */
  learn() { if (this.box) return; const b = (this.box = boxOf(this.node)), s = b.getSize(v3()), k = s.y <= s.x && s.y <= s.z ? 1 : s.x < s.z ? 0 : 2; this.axis = v3().setComponent(k, 1); this.long = v3().setComponent([0, 1, 2].filter((i) => i !== k).sort((a, c) => s.getComponent(c) - s.getComponent(a))[0], 1); b.getCenter(_c); this.foot = _c.clone().setComponent(k, b.min.getComponent(k)); this.r = clamp(0.32 * (s.x + s.y + s.z - s.getComponent(k)), 0.03, 0.11); this.th = s.getComponent(k); },
  can(ev) { return ev.node && ev.node !== this.node && ev.distance < 1.5 ? 'Wipe' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'drag') { this.job?.hand.copy(ev.hand); return true; } if (kind === 'release') { this.end(); return true; }
    if (!ev.tool || !isHeld(sys, node)) return false; if (kind === 'use') return !sys.input?.down?.('Mouse2') && this.wring(); if (kind !== 'press') return false; const s = sys.grab?.surface, rec = ev.node ? recOf(sys, ev.node) : s?.rec; if (!(ev.distance < 1.5) || rec?.node === node) return false; if (!ev.node && !s) return false;
    this.learn(); if (!this.steer.start(node, this.foot, { speed: 1.6 })) return false; const f = handFrame(sys, ev.normal); this.job = { hand: ev.hand.clone(), p: ev.point.clone(), n: ev.normal.clone(), right: f.right.clone(), last: ev.point.clone(), speed: 0, rec: rec?.kind === 'prop' ? rec : null }; return true;
  },
  end() { if (this.steer.on) this.steer.stop(); this.job = null; this.rub.to(0); },
  take(p, r) {
    let w = null; const k = this.wet >= this.full ? 0.35 : 1; try { w = this.sys.fx?.wipe?.(p, r * k); } catch { /* no particles */ } this.bits += w?.bits ?? 0; const was = this.wet; this.wet = Math.min(this.full * 1.05, this.wet + (w?.litres ?? 0)); if (was < this.full && this.wet >= this.full) { note(this.sys, this.paper ? 'Soaked through' : 'Full of water, wring it out'); this.sys.events?.emit?.('soaked', { node: this.node }); }
  },
  fixed(h) {
    const j = this.job; if (!j) { this.drip(h); return; } if (!this.steer.on || !isHeld(this.sys, this.node)) { this.end(); return; } const goal = onPlane(this.sys, j.hand, j.p, j.n, _t); if (goal && goal.distanceTo(this.sys.camera.position) < 2.2) { _c.copy(goal).sub(j.last); const l = _c.length(); if (l > 1.4 * h) _c.multiplyScalar((1.4 * h) / l); j.last.add(_c); }
    // follows the surface: an edge ends the way of the cloth
    const hit = this.sys.physics.raycast(_p.copy(j.last).addScaledVector(j.n, 0.06), _n.copy(j.n).negate(), 0.12, { exclude: this.node }); if (!hit) { j.last.copy(j.good ?? j.p); } else { j.last.copy(hit.point); (j.good ??= v3()).copy(hit.point); }
    orient(this.axis, j.n, this.long, j.right, _q); this.steer.aim(_p.copy(j.last).addScaledVector(j.n, 0.001), _q); this.steer.fixed(h); this.steer.at(_c); const d = _c.distanceTo(j.at ?? _c); (j.at ??= v3()).copy(_c); j.speed += (d / h - j.speed) * 0.12; if (this.steer.err < 0.03) { j.down = true; this.way += d; if (this.way > 0.018 || !j.once) { j.once = true; this.way = 0; this.take(_c, this.r); } }
  },
  /** Too much water in it: it drips while it is carried. */
  drip(h) { if (this.wet < this.full * 0.98 || this.paper || !isHeld(this.sys, this.node)) return; if ((this.drips -= h) > 0) return; this.drips = 0.5 + Math.random(); const r = propOf(this.sys, this.node); this.wet -= 0.00005; try { this.sys.fx?.drop?.(_p.copy(r.p1), 5e-8, 'water'); } catch { /* no drops */ } },
  wring() { if (this.paper || this.wet < 0.0005) return false; const r = propOf(this.sys, this.node), l = this.wet; this.wet = l * 0.12; sound(this.sys, 'wipe', r.p1, 1, 0.7); for (let i = 0; i < 14; i++) try { this.sys.fx?.drop?.(_p.copy(r.p1).add(_c.set((Math.random() - 0.5) * 0.05, -0.02 - 0.02 * Math.random(), (Math.random() - 0.5) * 0.05)), (l * 0.88) / 14 / 1000, 'water'); } catch { break; } sound(this.sys, 'water_hit', r.p1); return true; },
  update(dt) { const j = this.job; if (j || this.rub.h) this.rub.to(j?.down ? clamp(j.speed / 0.6) : 0, j?.at ?? null, dt); },
};
