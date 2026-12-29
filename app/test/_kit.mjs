// Small headless stand-in for the engine: a scene, sys, and helpers to build test furniture with the same hs metadata as the real GLBs.
import * as THREE from 'three';
import RAPIER from '@dimforge/rapier3d-compat';
import * as axes from '../src/core/axes.js';
import { createPhysics } from '../src/physics/index.js';
import { H as STEP } from '../src/core/loop.js';

/** Seconds of one step: that of the app, or HZ=120 node app/test/x.test.mjs for another one. A picture is 1/60 s, that is PER steps. */
export const H = process.env.HZ ? 1 / +process.env.HZ : STEP, PER = Math.max(1, Math.round(1 / 60 / H));

let ready = null;
export async function kit() {
  await (ready ??= RAPIER.init());
  const scene = new THREE.Scene(), log = [], listeners = new Map(), problems = [];
  const sys = {
    THREE, RAPIER, scene, camera: new THREE.PerspectiveCamera(65, 1.6, 0.02, 500), axes, time: 0, dt: 1 / 60, frame: 0, quality: 'high', shot: false,
    state: new Map(), events: { on(n, f) { (listeners.get(n) ?? listeners.set(n, new Set()).get(n)).add(f); return () => listeners.get(n).delete(f); }, emit(n, d) { log.push(['event', n, d]); listeners.get(n)?.forEach((f) => f(d)); } },
    audio: { play: (n, o) => { log.push(['play', n, o]); }, loop: () => ({ gain: 0, rate: 1, stop() {} }), impact: (a, b, j) => { log.push(['impact', a, b, j]); } },
    input: { keys: new Set(), move: { x: 0, y: 0 }, look: { x: 0, y: 0 }, dx: 0, dy: 0, wheel: 0, locked: true, enabled: true, edges: new Set(), ups: new Set(), down(c) { return this.keys.has(c); }, pressed(c) { return this.edges.has(c); }, released(c) { return this.ups.has(c); }, button(i) { return this.keys.has('Mouse' + i); }, lock() {}, unlock() {}, capture() { return () => {}; } },
    report: (w, e) => { problems.push(`${w}: ${e?.message ?? e}`); console.error('  report', w, e?.stack ?? e); },
  };
  const phys = await createPhysics(sys);
  const k = {
    THREE, RAPIER, scene, sys, phys, log, problems, hooks: [],
    /** Mesh box: size and position in three axes (x, y up, z). */
    box(name, size, at, parent = scene, hs = null) { const m = new THREE.Mesh(new THREE.BoxGeometry(...size)); m.name = name; m.position.set(...at); if (hs) m.userData = { id: hs.id ?? name, hs: JSON.stringify(hs) }; parent.add(m); return m; },
    node(name, at, parent = scene, hs = null) { const o = new THREE.Object3D(); o.name = name; o.position.set(...at); if (hs) o.userData = { id: hs.id ?? name, hs: JSON.stringify(hs) }; parent.add(o); return o; },
    lathe(name, profile, at, hs, parent = scene, seg = 48) { const m = new THREE.Mesh(new THREE.LatheGeometry(profile.map(([x, y]) => new THREE.Vector2(x, y)), seg)); m.name = name; m.position.set(...at); m.userData = { id: name, hs: JSON.stringify(hs) }; parent.add(m); return m; },
    ball(name, r, at, hs, parent = scene) { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 16)); m.name = name; m.position.set(...at); m.userData = { id: name, hs: JSON.stringify(hs) }; parent.add(m); return m; },
    build(root = scene) { phys.addTree(root, 'test'); scene.updateMatrixWorld(true); return phys; },
    /** Steps the simulation; fn(t) runs before every step. */
    run(seconds, fn) { const n = Math.round(seconds / H); for (let i = 0; i < n; i++) { fn?.(i * H); for (const f of k.hooks) f(H); phys.fixed(H); sys.time += H; if (i % PER === PER - 1) { phys.update(PER * H, 1); scene.updateMatrixWorld(true); } } },
  };
  return k;
}
