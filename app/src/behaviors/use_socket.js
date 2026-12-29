// Lamps with a bulb and a plug, beside behaviours lamp and tumble (which breaks the bulb and pulls the plug). {"behavior": ["use_socket", "lamp"]}.
// Lamp in the hand: a short right press switches it, aimed at an outlet or an extension cord it plugs it in; holding the right button unscrews the bulb, which then lies there as a thing.
// A bulb in the hand: click on a lamp screws it in, the old one comes out. An unplugged lamp stays dark until it has power again.
import * as THREE from 'three';
import * as tumble from './tumble.js';
import { isHeld, labelOf, loose, mesh, note, plain, propOf, sound, tapped, touch, v3 } from './use_common.js';

const TURNS = 0.62, HOLD = 0.40, REACH = 0.32;
const _a = v3(), _b = v3();
export const isBulb = (sys, node) => /light bulb$/.test(labelOf(sys, node));
/** Outlets of a room and free sockets of extension cords near a point: {p, n, cord?}. */
export function socketNear(sys, p, r = REACH, not = null) {
  let best = null, d = r; const see = (o, cord = null) => { const l = o.p.distanceTo(p); if (l < d) { d = l; best = { p: o.p.clone(), n: o.n.clone(), cord }; } };
  for (const c of sys.byBehavior?.('use_cord') ?? []) if (c.node !== not) { const o = c.female(); if (o) see(o, c); }
  const groups = sys.world?.rooms?.values ? [...sys.world.rooms.values()].filter((x) => x.group && (!x.aabb?.distanceToPoint || x.aabb.distanceToPoint(p) < 0.3)).map((x) => x.group) : [sys.scene]; for (const g of groups) { let l = null; try { l = tumble.outletsOf?.(sys, g); } catch { /* own way */ } for (const o of l ?? own(sys, g)) see(o); }
  for (const b of sys.byBehavior?.('use_socket') ?? []) if (b.home) see(b.home); return best;
}
/** The same without tumble's list: things called outlet. The white plates of the shell are only found by tumble.js. */
const cache = new WeakMap();
/** Rooms arrive in pieces: it looks again when there is more in the group than last time. */
function own(sys, group) { const had = cache.get(group); if (had && had.n === group.children.length) return had.l; const l = []; cache.set(group, { l, n: group.children.length }); group.traverse((n) => { if (/outlet_plate|(^|\/)outlet/.test(n.userData?.asset ?? '') || sys.hs?.(n)?.outlet) { n.updateWorldMatrix(true, false); const e = n.matrixWorld.elements; l.push({ p: v3(e[12], e[13], e[14]), n: v3(e[8], 0, e[10]).normalize() }); } }); return l; }
/** A bulb as a thing: 60 mm wide, 110 mm long, lying. */
export function bulbThing(sys, pos, quat = null) {
  const cap = new THREE.LatheGeometry([[0, -0.056], [0.005, -0.056], [0.0128, -0.050], [0.0134, -0.034], [0.0128, -0.030], [0, -0.030]].map(([x, y]) => new THREE.Vector2(x, y)), 18), glass = new THREE.LatheGeometry([[0.0128, -0.032], [0.0150, -0.022], [0.0225, -0.002], [0.0290, 0.014], [0.0300, 0.026], [0.0270, 0.040], [0.0190, 0.050], [0.0090, 0.0545], [0, 0.0555]].map(([x, y]) => new THREE.Vector2(x, y)), 22);
  return loose(sys, { name: 'light bulb', mass: 0.034, mat: 'glass', meshes: [mesh(cap, plain('steel', '#c3c6c8', 0.32, { metalness: 1 }), null, 'cap'), mesh(glass, plain('bulb', '#f1efe8', 0.28), null, 'globe')], cols: [{ size: [0.050, 0.052, 0.050], at: [0, 0.024, 0] }, { size: [0.042, 0.030, 0.060], at: [0, 0.024, 0] }, { size: [0.060, 0.030, 0.042], at: [0, 0.024, 0] }, { size: [0.026, 0.052, 0.026], at: [0, -0.030, 0] }], pos, quat, hs: { breakable: true } });
}
export default {
  name: 'use_socket',
  setup(node, hs, sys) { this.sys = sys; this.id = hs.group ?? null; this.out = false; this.source = null; this.home = null; this.want = false; this.t = 0; this.job = null; this.was = true; },
  /** What tumble.js knows about this lamp: cord, bulbs, dead. */
  get plugged() { const r = propOf(this.sys, this.node); return (r && this.sys.tumble?.lamps?.get(r)) ?? null; },
  get group() { return this.id ? this.sys.lights?.group?.(this.id) ?? null : null; },
  get cordOut() { const c = this.plugged?.cord; return !!c && !c.fixed; },
  get broken() { const P = this.plugged, u = P?.glass; return u ? !!u.sheets?.some((x) => x.state === 2) : !!P?.dead && !this.out && !this.cordOut && !!P?.bulbs[0] && !P.bulbs[0].visible; },
  get power() { return !this.cordOut && (!this.source || this.source.powered); },
  prompt(ev) { const { sys } = this; if (ev?.held && isBulb(sys, ev.held)) return this.job ? null : 'Screw bulb in'; if (ev?.held || ev?.tool) return null; if (this.out) return 'Lamp without a bulb'; if (!this.power) return 'Lamp has no power'; return null; },
  can(ev) { return this.cordOut && ev.point && socketNear(this.sys, ev.point) ? 'Plug in' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'use' && ev.held && !ev.tool) { if (isBulb(sys, ev.held)) return this.screwIn(ev.held); const c = sys.interact?.registry?.byNode?.get(ev.held)?.find((b) => b.behavior === 'use_cord'); if (c) { this.plugInto({ ...c.female(), cord: c }); return true; } return false; }
    if (kind === 'use' && !ev.held && !ev.tool && (this.out || !this.power)) { sound(sys, 'lock', node, 0.5); note(sys, this.out ? 'It needs a bulb' : 'It is not plugged in'); return true; }
    if (!ev.tool || !isHeld(sys, node)) return false; if (kind === 'drag') return true;
    if (kind === 'press') { this.spot = ev.point && ev.distance < 1.8 ? socketNear(sys, ev.point, REACH) : null; this.t = 0; this.job = this.spot && (this.cordOut || this.spot.cord) ? 'plug' : 'wait'; return true; }
    if (kind === 'release') { const j = this.job; if (j !== 'out') this.job = null; if (j === 'plug') this.plugInto(this.spot); else if (j === 'wait' && tapped(ev)) { if (this.out || !this.power) sound(sys, 'lock', node, 0.5); else if (this.id) { const on = !(this.group?.on === true); sound(sys, 'lock', node, 0.6); this.group?.set?.(on ? 1 : 0); } } return true; }
    return false;
  },
  bulbAt(out) { const b = this.plugged?.bulbs?.[0]; if (!b) return null; if (!b.geometry.boundingSphere) b.geometry.computeBoundingSphere(); b.updateWorldMatrix(true, false); return out.copy(b.geometry.boundingSphere.center).applyMatrix4(b.matrixWorld); },
  show(on) { for (const b of this.plugged?.bulbs ?? []) { b.visible = on; touch(this.sys, b); } },
  /** The bulb goes to a place beside the lamp and drops from the fingers, or into the hand when that is empty. */
  screwOut(quiet = false) {
    const { sys } = this, P = this.plugged, at = this.bulbAt(v3()); if (!P || !at || this.out) return null; const whole = !this.broken; this.out = true; this.show(false); if (P.glass) { this.limit ??= P.glass.limit; P.glass.limit = Infinity; }          // a bulb that is not there cannot break
    this.refresh(); if (!whole) { note(sys, 'Old bulb thrown away'); return null; }
    const e = sys.camera.matrixWorld.elements; at.add(_a.set(e[8], 0, e[10]).normalize().multiplyScalar(0.16)).add(_b.set(e[0], 0, e[2]).multiplyScalar(-0.14)); const r = bulbThing(sys, at, new THREE.Quaternion().setFromEuler(new THREE.Euler(1.2, Math.random() * 6, 0.3))); if (r && !quiet) sound(sys, 'bulb_turn', at, 1, 1.2); sys.events?.emit?.('bulb_out', { node: this.node, bulb: r?.node ?? null }); return r;
  },
  screwIn(held) {
    const { sys } = this, P = this.plugged; if (!P?.bulbs?.length || this.job) return false; const old = this.out ? null : this.screwOut(true); sys.grab.drop(); sys.physics.remove(held); const u = P.glass; if (u) { if (this.limit !== undefined) u.limit = this.limit; this.limit = undefined; if (this.sheetGone(u)) try { sys.panes.repair(u); } catch (e) { sys.report?.('bulb', e); } } this.show(true);
    this.job = 'in'; this.t = 0; this.next = 0; if (old?.body) sys.interact?.after?.(0.3, () => { if (!sys.grab.held && old.body) sys.grab.take(old.node); }); return true;
  },
  sheetGone: (u) => !!u.sheets?.some((x) => x.state !== 0),
  /** Plugs the lamp into an outlet or an extension cord. */
  plugInto(s) {
    const { sys } = this, c = this.plugged?.cord; if (!s?.p || !c) { note(sys, 'The cord does not reach'); return false; } if (c.p[0].distanceTo(s.p) > c.length * 1.02) { note(sys, 'The cord is too short'); return false; }
    this.source = s.cord ?? null; c.plug = { p: s.p.clone(), n: s.n.clone() }; c.end.copy(s.p); c.fixed = true; c.live = true; c.calm = 0; c.pull = 0; this.lay(c); sound(sys, 'plug_in', s.p); this.refresh(true); sys.events?.emit?.('plug', { node: this.node, into: s.cord?.node ?? null }); return true;
  },
  /** The cord finds its way anew: over the edge, along the floor, with its slack in a loose wave (route() of tumble.js). */
  lay(c) { const r = propOf(this.sys, this.node); if (!c.route || !r) return; c.start.copy(c.from).applyQuaternion(r.q1).add(r.p1); c.out.copy(c.from).setY(0); if (c.out.lengthSq() < 1e-6) c.out.set(0, 0, 1); c.out.normalize().applyQuaternion(r.q1); const long = c.length; c.build = () => {}; try { if (!c.route(this.sys.physics)) c.length = long; } catch (e) { this.sys.report?.('lamp cord', e); } delete c.build; c.fixed = c.live = true; c.calm = c.pull = 0; },
  /** Light or no light, after anything has changed. */
  refresh() { const P = this.plugged; if (!P) return; const works = !this.out && this.power && !this.broken; if (works === this.was && P.dead === !works) return; const on = this.group?.level > 0; if (!works) { if (this.was && !P.dead) this.want = on; P.dead = true; if (!P.others?.()) this.group?.set?.(0, 0.05); } else { P.dead = false; if (this.want) { this.group?.set?.(1); sound(this.sys, 'bulb_on', this.node); } } this.was = works; },
  fixed(h) {
    const P = this.plugged; if (!P) return; const { sys } = this; if (P.cord && !this.home) this.home = { p: P.cord.plug.p.clone(), n: P.cord.plug.n.clone() }; if (this.was && !P.dead) this.want = this.group?.level > 0; if (this.source) { const o = this.source.female?.(), c = P.cord; if (!o || !c?.fixed) this.source = null; else if (o.p.distanceToSquared(c.end) > 1e-6) { c.plug = { p: o.p.clone(), n: o.n.clone() }; c.end.copy(o.p); c.live = true; c.calm = 0; } }
    if (this.was !== (!this.out && this.power && !this.broken)) this.refresh(); if (!this.job || this.job === 'plug') return; this.t += h;
    if (this.job === 'wait') { if (!isHeld(sys, this.node)) this.job = null; else if (this.t > HOLD) { if (this.out || !P.bulbs?.length) { this.job = null; note(sys, 'There is no bulb in it'); } else { this.job = 'out'; this.t = 0; this.next = 0; } } return; }
    if (this.t > this.next) { this.next += 0.17; sound(sys, 'bulb_turn', this.bulbAt(_a) ?? this.node, 0.8, 0.9 + 0.3 * Math.random()); } if (this.t < TURNS) return; if (this.job === 'out') { this.job = null; this.screwOut(); } else { this.job = null; this.out = false; this.refresh(); }
  },
};
