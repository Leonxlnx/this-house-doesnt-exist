// Stand blender. The base ("behavior": "blender_jug", parts knob_speed, lamp) drives the jug that stands on it; the jug ("blender_jar": true) holds the liquid and takes the lid.
// Dial: P springs back, 0, 1 to 5. Fruit, ice and the like in the jug become a drink; without the lid it comes out at the top.
import { ApplianceLamp, Hum, THREE, Wires, clamp, ease, hsOf, isFood, partsOf, play, propsIn, thermalOf } from './kitchen_util.js';
import { pourer, Berth, powered, standing, turnBy } from './appliance_util.js';
import { carryStuck, hostOf, propOf, stickTo } from './use_common.js';
import { G, GROUPS, groups } from '../physics/groups.js';

const FREE = groups(G.HELD, G.ASK);          // the lid while it comes off: it touches nothing
const SEAT = 0.1305, LID = 0.1965, ZERO = -20, FIVE = 180, PULSE = -46;
const at = new THREE.Vector3(), box = new THREE.Box3(), isJar = (h) => !!h.blender_jar, isLid = (h) => h.lid_for === 'blender_jug';
/** What a fruit turns the drink into. */
const PULP = [[/strawberr|raspberr/, '#c9495a'], [/blueberr|blackberr/, '#6a4a78'], [/banana/, '#ead9a6'], [/spinach|kale|cucumber|lettuce|avocado|lime/, '#8fae5c'], [/orange|carrot|mango|peach|clementine/, '#e8963a'], [/apple|pear/, '#dccb8e'], [/tomato/, '#c4472f'], [/ice/, '#e9f2f4'], [/lemon/, '#efe4a0']];

export default {
  name: 'blender_jug',
  setup(node, hs, sys) {
    this.sys = sys; this.jar = !!hs.blender_jar; const p = (this.parts = partsOf(sys, node)); this.g = (n) => p.get(n) ?? null; this.wires = new Wires(sys); this.look = Math.random() * 0.3; this.lid = null; this.berth = new Berth(sys); if (this.jar) { this.rim = hs.rim ?? LID; this.slip = null; this.off = sys.events?.on?.('grab', (e) => { const r = e?.node && e.node === this.lid ? propOf(sys, e.node) : null; if (r?.body) this.slip = { r, t: 0 }; }); return; }
    this.rate = 0; this.jug = null; this.part = null; this.pot = null; this.noise = new Hum(sys, 'blender', node); this.lamp = new ApplianceLamp(sys, this.g('lamp') ? hsOf(sys, this.g('lamp')).group ?? 'blender_led' : null); this.chew = 0; this.spray = 0;
  },
  dispose() { this.berth.stop(); this.wires.dispose(); if (this.jar) { this.off?.(); return; } this.noise.stop(); },
  get knob() { return this.wires.joint(this.g('knob_speed')); },
  /** 0..1 */
  get speed() { const v = this.knob?.value ?? ZERO; return v < PULSE ? 1 : v < ZERO + 12 ? 0 : clamp(0.2 + (0.8 * (v - 20)) / (FIVE - 20), 0.2, 1); },
  get live() { return powered(this.sys, this.node); },

  fixed(h) { this.berth.fixed(h); if (this.slip) this.letGo(h); if (this.lid) carryStuck(this.sys); },
  /** A hand pulls the lid towards the eye, not straight up: its plug would catch the rim and tip the full jug over. It touches nothing until it is 15 mm above its place or beside the jug. */
  letGo(h) {
    const { r } = this.slip; if (!r.body?.isValid?.()) { this.slip = null; return; } this.slip.t += h; this.node.getWorldPosition(at); const p = r.body.translation(), out = !r.held || p.y > at.y + this.rim + 0.015 || Math.hypot(p.x - at.x, p.z - at.z) > 0.16 || this.slip.t > 0.8;
    for (const c of r.colliders ?? []) if (c.isValid?.()) c.setCollisionGroups(out ? (r.held ? GROUPS.held : GROUPS.prop) : FREE); if (out) this.slip = null;
  },
  update(dt) {
    this.berth.update(dt); this.wires.link(); const { sys, node } = this; if ((this.look -= dt) <= 0) { this.look = 0.25; if (this.jar) this.findLid(); else this.findJug(); } if (this.jar) return;
    // P is a push: let go and the dial jumps back to 0
    const k = this.knob; if (k && k.value < ZERO - 6 && !k.hand && !k.motor) k.target(ZERO, { speed: 320 });
    const want = this.jug && this.live ? this.speed : 0; this.rate = ease(this.rate, want, dt, want > this.rate ? 0.18 : 0.35); const r = this.rate; this.lamp.set(this.live && this.speed > 0, 0.05); this.lamp.update(); this.noise.set(r > 0.03 ? 0.25 + 0.55 * r : 0, 0.7 + 0.5 * r); if (r < 0.02) return; if (this.part) turnBy(this.part, 360 * 22 * r * dt);
    const l = this.pot?.liquid; if (l) { l.stir = Math.max(l.stir ?? 0, 0.6 + 0.9 * r); l.bubbles = Math.max(l.bubbles ?? 0, 0.35 * r); } if (this.jug?.body && l?.litres > 0.05) thermalOf(sys).add(this.jug, 60 * r * dt, 60);
    if (l && r > 0.35 && l.level > 0.3 && !this.covered && (this.spray -= dt) <= 0) { this.spray = 0.05 + 0.08 * Math.random(); this.jug.node.getWorldPosition(at); at.y += 0.21; sys.fx?.splash?.({ at, speed: 1.1 + 1.5 * r * l.level, strength: 0.7, count: 6, liquid: l.liquid, spread: 0.9 }); l.add(-0.0025 * r); }
    if ((this.chew += dt * r) > 0.7) { this.chew = 0; this.grind(l); } if (this.jug?.body && Math.random() < dt * 9 * r) { this.jug.body.wakeUp?.(); }
  },
  findJug() { const { sys, node } = this; node.getWorldPosition(at); at.y += SEAT; const r = standing(sys, at, 0.03, isJar, node); if (r === this.jug) return; this.jug = r; this.pot = r ? pourer(sys, r.node) : null; this.part = null; if (r) r.node.traverse((n) => { if (!this.part && hsOf(sys, n).part === 'blades') this.part = sys.joints?.of?.(n) ?? null; }); },
  get covered() { const b = this.jug ? this.sys.interact?.registry?.byNode?.get(this.jug.node)?.find((i) => i.behavior === 'blender_jug') : null; return !!b?.lid; },
  /** The jug looks for a lid on its rim. The rubber holds: it goes along with the jug until a hand takes it. */
  findLid() { const { sys, node } = this; if (this.lid?.parent && hostOf(this.lid) === node) return; this.lid = null; if (sys.grab?.held === node) return; node.getWorldPosition(at); at.y += this.rim; const r = standing(sys, at, 0.02, isLid, node); this.lid = r?.node ?? null; if (this.lid) stickTo(sys, this.lid, node, { quiet: true }); },
  /** One loose piece after the other becomes drink. */
  grind(l) {
    const { sys } = this, L = sys.fx; if (!l) return; this.jug.node.getWorldPosition(at); box.min.set(at.x - 0.07, at.y + 0.015, at.z - 0.07); box.max.set(at.x + 0.07, at.y + 0.20, at.z + 0.07); let hit = null; propsIn(sys, box, (r) => { if (hit || r.held || r.node === this.jug.node || r.node === this.node) return; const hs = r.hs ?? hsOf(sys, r.node); if (isLid(hs)) return; if (isFood(r.mat ?? hs.mat, hs) || /ice/.test(hs.name ?? '')) hit = r; else if (r.body) { play(sys, 'metal_tick', this.jug.node, 0.7, 0.8 + 0.5 * Math.random()); sys.physics.impulse(r.node, { x: (Math.random() - 0.5) * r.mass, y: r.mass * 0.9, z: (Math.random() - 0.5) * r.mass }); } });
    if (!hit) return; const name = String((hit.hs ?? hsOf(sys, hit.node)).name ?? '').toLowerCase(), tint = PULP.find(([re]) => re.test(name))?.[1] ?? '#c9a878', litres = clamp((hit.mass ?? 0.05) * 0.95, 0.004, 0.35); play(sys, 'chop', this.jug.node, 0.6, 1.2); sys.physics.remove(hit.node); l.add(litres, L?.liquidOf?.(tint) ?? tint); sys.events?.emit?.('blended', { node: this.jug.node, name });
  },

  interact(kind, ev) {
    if (kind !== 'use' || ev.tool || !ev.held || ev.held === this.node) return false; const { sys, node } = this, hs = hsOf(sys, ev.held); node.getWorldPosition(at);
    if (this.jar) { if (!isLid(hs) || this.lid) return false; at.y += this.rim; return this.berth.go(at); } if (!isJar(hs) || this.jug) return false; at.y += SEAT; return this.berth.go(at);
  },
  prompt(ev) {
    if (ev.held && ev.held !== this.node) { const hs = hsOf(this.sys, ev.held); return this.jar ? (isLid(hs) && !this.lid ? 'Put the lid on' : null) : isJar(hs) && !this.jug ? 'Put the jug on the base' : null; } if (this.jar || ev.part !== 'knob_speed') return null;
    return !this.live ? 'The blender is not plugged in' : !this.jug ? 'The jug is missing' : null;
  },
};
