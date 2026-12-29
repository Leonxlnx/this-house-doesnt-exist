// Panes, things to throw and a house with panes for the headless tests of broken glass.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { createPanes } from '../src/physics/panes.js';
import { kit as physicsKit } from './physics.lib.mjs';
export * from './physics.lib.mjs';

const mats = new Map(); export const mat = (name) => mats.get(name) ?? mats.set(name, new THREE.MeshStandardMaterial({ name })).get(name);
/**
 * The physics kit with panes switched on (the hook in physics/index.js does it when it is there). Without the damage that things take from a hit
 * (physics/damage.js): here only the glass counts, and a mug that breaks in the garden would be counted with it. damage: true leaves it on.
 */
export async function kit({ damage = false } = {}) {
  const k = await physicsKit(); if (k.sys.damage && !damage) for (const m of ['hit', 'fixed', 'update', 'step']) k.sys.damage[m] = () => {}; k.panes = k.sys.panes ?? createPanes(k.sys, k.phys); k.sys.camera.position.set(0, 1.6, 3); k.sys.camera.updateMatrixWorld(true);
  const b = k.build; k.build = (root) => { const r = b(root); k.panes.finish(); return r; }; k.dust = 0; k.sys.fx = { glassDust: ({ count }) => { k.dust += count; } }; return k;
}
/** Quads that look along +-z, like the panes of the house: one per face of each sheet. */
export function quads(w, h, zs) { return mergeGeometries(zs.map(([z, s]) => { const g = new THREE.PlaneGeometry(w, h); if (s < 0) g.rotateY(Math.PI); g.translate(0, 0, z); return g; })); }
/**
 * A window in the plane z = 0 of its node, glass w x h: frame 5 cm wide, one box collider over everything like the real sashes.
 * two: insulated (two sheets 3 mm, 16 mm between them). hs: joint of the sash.
 */
export function sash(k, { name = 'win_test_u1_lower', at = [0, 1.5, 0], w = 1.2, h = 0.9, two = true, hs = null, glass = 'glass_thin', T = 0.04, parent = k.scene } = {}) {
  const s = k.node(name, at, parent, hs), F = 0.05, g = new THREE.Mesh(quads(w, h, two ? [[-0.011, -1], [-0.008, 1], [0.008, -1], [0.011, 1]] : [[-0.0015, -1], [0.0015, 1]]), mat(glass)); g.name = name + '_1'; s.add(g);
  k.box('bar1', [w + 2 * F, F, T], [0, h / 2 + F / 2, 0], s); k.box('bar2', [w + 2 * F, F, T], [0, -h / 2 - F / 2, 0], s); k.box('bar3', [F, h, T], [w / 2 + F / 2, 0, 0], s); k.box('bar4', [F, h, T], [-w / 2 - F / 2, 0, 0], s);
  k.box('col_' + name, [w + 2 * F, h + 2 * F, T], [0, 0, 0], s); s.glass = g; return s;
}
/** Loose thing with a physics material. */
export function thing(k, name, { mat: m = 'wood', mass = 0.3, size = [0.08, 0.08, 0.08], r = 0, at = [0, 1.5, 1.2], hs = {} } = {}) {
  const d = { prop: true, mass, mat: m, ...hs }, n = r ? k.ball(name, r, at, { ...d, collider: 'sphere' }) : k.box(name, size, at, k.scene, { ...d, collider: 'box' }); n.userData.id = name; n.userData.at = at; return n;
}
/** Throws a thing from where it was made (loading let it fall to the floor). */
export function fling(k, node, v, w = [2, 3, 1]) { const b = k.phys.body(node); k.phys.place(node, new THREE.Vector3(...node.userData.at), new THREE.Quaternion()); b.setLinvel({ x: v[0], y: v[1], z: v[2] }, true); b.setAngvel({ x: w[0], y: w[1], z: w[2] }, true); }
export const ground = (k, m = 'wood') => k.box('col_floor', [40, 0.4, 40], [0, -0.2, 0], k.node('floor_' + m, [0, 0, 0], k.scene, { mat: m }));
/** Lowest point of all shards, and how many lie below the floor. */
export function sunk(k, y = 0) { let n = 0, low = Infinity; for (const r of k.phys.shards) { low = Math.min(low, r.p1.y); if (r.p1.y < y - 0.02) n++; } return { n, low }; }
/** How much slower than undisturbed this process runs right now: the machine is shared. Fastest against middle of many short loops. */
export function load() { const t = []; for (let i = 0; i < 40; i++) { const a = performance.now(); let s = 0; for (let j = 0; j < 4e5; j++) s = (s + j * 7) % 1013; t.push(performance.now() - a + (s < 0 ? 1 : 0)); } t.sort((a, b) => a - b); return t.reduce((a, b) => a + b, 0) / t.length / t[0]; }
/** Runs and measures the time of the slowest step and picture and how long the rest takes. */
export function timed(k, seconds) {
  const { phys } = k, steps = [], pics = [], fixed = phys.fixed, update = phys.update; phys.fixed = (h) => { const t = performance.now(); fixed(h); steps.push(performance.now() - t); }; phys.update = (a, b) => { const t = performance.now(); update(a, b); pics.push(performance.now() - t); };
  k.run(seconds); phys.fixed = fixed; phys.update = update; const f = []; for (let i = 0; i < pics.length; i++) f.push((steps[2 * i] ?? 0) + (steps[2 * i + 1] ?? 0) + pics[i]); return { frames: f, worst: Math.max(...f), at: f.indexOf(Math.max(...f)), mean: f.reduce((a, b) => a + b, 0) / f.length };
}
