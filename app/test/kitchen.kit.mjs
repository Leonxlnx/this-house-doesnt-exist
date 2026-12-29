// Helpers of the kitchen tests: stubs for effects and screens, appliances from plain boxes, a picture that can be drawn without a browser.
import * as THREE from 'three';
import { house } from './interact.kit.mjs';
import { createFx } from '../src/fx/index.js';

export * from './interact.kit.mjs';
export { THREE };

/** A canvas context that only counts, enough for every draw function to run through. */
export function paper() {
  const texts = []; let polys = 0; const nothing = () => {};
  const ctx = new Proxy({ texts, get polys() { return polys; } }, { get: (o, k) => (k in o ? o[k] : k === 'fillText' ? (t) => texts.push(String(t)) : k === 'fill' ? () => polys++ : k === 'measureText' ? (t) => ({ width: String(t).length * 10 }) : k.startsWith?.('create') ? () => ({ addColorStop: nothing }) : nothing), set: (o, k, v) => { o[k] = v; return true; } });
  return ctx;
}
/** Effects that only remember what they were told. */
export function stubs(sys) {
  const made = []; const make = (kind) => (a, b) => { const o = b ?? a ?? {}, h = { kind, o, node: b ? a : o.at ?? o.from, level: 0, flow: 0, rate: 0, pan: 0, sparks: 0, bubbles: 0, stir: 0, disposed: false, ...pick(o), spark() { this.sparks++; }, dispose() { this.disposed = true; } }; made.push(h); return h; };
  const pick = (o) => Object.fromEntries(['level', 'flow', 'rate', 'hot', 'open'].filter((k) => typeof o[k] === 'number' || typeof o[k] === 'boolean').map((k) => [k, o[k]]));
  sys.fx = { made, receivers: new Set(), of: (k) => made.filter((m) => m.kind === k) };
  for (const k of ['flame', 'heat', 'steam', 'smoke', 'water', 'shower', 'puff', 'spill', 'splash', 'draft', 'crumbs']) sys.fx[k] = make(k);
  sys.fx.basin = (node, o) => { const h = make('basin')(node, o); Object.assign(h, { litres: 0, max: o.max ?? 60, depth: o.shape?.depth ?? 0.2, w: o.shape?.size?.[0] ?? 0.5, d: o.shape?.size?.[1] ?? 0.4, add(l) { this.litres = Math.max(0, this.litres + l); if (this.litres > this.max) { o.onOverflow?.(this.litres - this.max); this.litres = this.max; } }, disturb() { this.disturbed = (this.disturbed ?? 0) + 1; }, get height() { return (this.litres / this.max) * this.depth; }, get surfaceY() { return node.getWorldPosition(new THREE.Vector3()).y + this.height; }, inside: () => true, catches: () => false }); sys.fx.receivers.add(h); return h; };
  sys.fx.liquid = (node, o) => { const h = make('liquid')(node, o); Object.assign(h, { capacity: o.capacity ?? 1, litres: (o.level ?? 0) * (o.capacity ?? 1), liquid: 'water', add(l) { this.litres = Math.max(0, Math.min(this.capacity, this.litres + l)); }, get surfaceY() { return node.getWorldPosition(new THREE.Vector3()).y + 0.05; }, catches: () => false }); Object.defineProperty(h, 'level', { get() { return h.litres / h.capacity; }, set(v) { h.litres = v * h.capacity; } }); sys.fx.receivers.add(h); return h; };
  sys.screens = []; sys.screen = (node, w, h, draw, o = {}) => { const ctx = paper(), s = { node, w, h, draw, ctx, level: 1, hz: o.hz, drawn: 0, redraw() { ctx.texts.length = 0; draw(ctx, sys.time, s); s.drawn++; }, stop() {} }; sys.screens.push(s); s.redraw(); return s; };
  return sys.fx;
}
/** A house with a floor. fx: true = stubs that remember, 'real' = the effects of the app without a picture, false = none. */
export async function kitchen(behaviors, { fx = true } = {}) {
  const k = await house(behaviors); if (fx === 'real') { k.fx = createFx(k.sys); const frame = k.frame; k.frame = (m) => { frame(m); k.fx.update(1 / 60); }; } else if (fx) stubs(k.sys); k.solid('floor', [12, 0.1, 12], [0, -0.05, 0], 'wood');
  /** Part: empty with hs, optionally a box with a collider in it. size and at in three axes. */
  k.part = (parent, part, at, hs = {}, size = null, shift = [0, 0, 0]) => { const n = k.node(part, at, parent, { part, ...hs }); if (size) { k.box(`${part}_mesh`, size, shift, n); k.box(`col_${part}`, size, shift, n); } return n; };
  k.prop = (name, size, at, hs = {}) => { const n = k.node(name, at, k.scene, { prop: true, mass: 0.4, mat: 'ceramic', ...hs }); k.box(`${name}_mesh`, size, [0, size[1] / 2, 0], n); k.box(`col_${name}`, size, [0, size[1] / 2, 0], n); return n; };
  k.joint = (n) => k.sys.joints.of(n);
  k.use = (n, more) => k.hands.use(n, more);
  k.clean = () => { if (k.problems.length) throw new Error(`problems: ${k.problems.slice(0, 3).join(' | ')}`); };
  k.heard = (name) => k.sounds.filter(([n]) => n === name).length;
  k.one = (name) => k.hands.byBehavior(name)[0];
  return k;
}
