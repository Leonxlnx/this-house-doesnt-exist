// Headless house for the interaction tests: real physics, real hands, a scripted mouse. No renderer, no browser.
import * as THREE from 'three';
import RAPIER from '@dimforge/rapier3d-compat';
import * as axes from '../src/core/axes.js';
import { createPhysics } from '../src/physics/index.js';
import { Interact } from '../src/interact/index.js';

const H = 1 / 120; let ready = null;

export async function house(behaviors = {}) {
  await (ready ??= (async () => { const w = console.warn; console.warn = () => {}; await RAPIER.init(); console.warn = w; })());
  const scene = new THREE.Scene(), listeners = new Map(), problems = [], sounds = [], lights = new Map(), captures = new Set(), kv = new Map();
  const input = {
    keys: new Set(), edges: new Set(), move: { x: 0, y: 0 }, look: { x: 0, y: 0 }, dx: 0, dy: 0, wheel: 0, locked: true, enabled: true,
    down: (c) => input.enabled && input.keys.has(c), pressed: (c) => input.enabled && input.edges.has(c), released: () => false, button: (i) => input.down('Mouse' + i),
    lock() { input.locked = true; }, unlock() { input.locked = false; }, capture(f) { captures.add(f); return () => captures.delete(f); },
  };
  const sys = {
    THREE, RAPIER, scene, camera: new THREE.PerspectiveCamera(52, 16 / 9, 0.02, 500), axes, input, time: 0, dt: 1 / 60, frame: 0, quality: 'high', shot: false, view: { fov: 76 }, canvas: { clientHeight: 900, clientWidth: 1600, style: {} },
    setFov(f) { sys.view.fov = f; }, state: { get: (k, d) => (kv.has(k) ? kv.get(k) : d), set: (k, v) => kv.set(k, v), has: (k) => kv.has(k) },
    events: { on(n, f) { (listeners.get(n) ?? listeners.set(n, new Set()).get(n)).add(f); return () => listeners.get(n).delete(f); }, emit(n, d) { listeners.get(n)?.forEach((f) => f(d)); } },
    audio: { play: (n, o) => sounds.push([n, o]), loop: () => ({ gain: 0, rate: 1, stop() {} }), impact() {} },
    lights: { group(id) { let g = lights.get(id); if (!g) lights.set(id, (g = { level: 0, get on() { return this.level > 0; }, set(l) { this.level = l; sys.events.emit('light', { id, level: l }); }, toggle() { this.set(this.on ? 0 : 1); } })); return g; }, small: () => ({ set() {} }) },
    report: (w, e) => problems.push(`${w}: ${e?.message ?? e}`),
  };
  const phys = await createPhysics(sys), hands = new Interact(sys, new Map(Object.entries(behaviors))); sys.interact = hands;
  sys.player.handheld = 0; sys.player.sensitivity = 1;
  const k = {
    THREE, scene, sys, phys, hands, input, problems, sounds, captures,
    box(name, size, at, parent = scene, hs = null) { const m = new THREE.Mesh(new THREE.BoxGeometry(...size)); m.name = name; m.position.set(...at); if (hs) m.userData = { id: hs.id ?? name, hs: JSON.stringify(hs) }; parent.add(m); return m; },
    node(name, at, parent = scene, hs = null) { const o = new THREE.Object3D(); o.name = name; o.position.set(...at); if (hs) o.userData = { id: hs.id ?? name, hs: JSON.stringify(hs) }; parent.add(o); return o; },
    lathe(name, profile, at, hs, parent = scene) { const m = new THREE.Mesh(new THREE.LatheGeometry(profile.map(([x, y]) => new THREE.Vector2(x, y)), 40)); m.name = name; m.position.set(...at); m.userData = { id: name, hs: JSON.stringify(hs) }; parent.add(m); return m; },
    ball(name, r, at, hs, parent = scene) { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 16)); m.name = name; m.position.set(...at); m.userData = { id: name, hs: JSON.stringify(hs) }; parent.add(m); return m; },
    /** A solid block of the house: floor, table, cabinet front. */
    solid(name, size, at, mat = 'wood', hs = {}) { const n = k.node(name, [0, 0, 0], scene, { mat, ...hs }); k.box(name + '_mesh', size, at, n); k.box('col_' + name, size, at, n); return n; },
    build() { scene.updateMatrixWorld(true); phys.addTree(scene, 'test'); for (const step of hands.roomLoaded({ id: 'test', group: scene })) void step; return k; },
    /** Stand at (x, z) and look at a point. */
    stand(x, z, target) { const eye = new THREE.Vector3(x, 1.68, z), d = new THREE.Vector3(...target).sub(eye); sys.player.teleport(new THREE.Vector3(x, 0, z), Math.atan2(-d.x, -d.z), Math.atan2(d.y, Math.hypot(d.x, d.z))); k.frames(3); },
    look(target) { const d = new THREE.Vector3(...target).sub(sys.camera.position); sys.player.yaw = Math.atan2(-d.x, -d.z); sys.player.pitch = Math.atan2(d.y, Math.hypot(d.x, d.z)); },
    /** One picture: two physics steps and one update, in the order of core/loop.js. mouse: {dx, dy, wheel}. */
    frame(mouse = null) {
      if (mouse) { input.dx = input.look.x = mouse.dx ?? 0; input.dy = input.look.y = mouse.dy ?? 0; input.wheel = mouse.wheel ?? 0; }
      for (let i = 0; i < 2; i++) { hands.fixed(H); phys.fixed(H); sys.time += H; }
      phys.update(2 * H, 1); hands.update(2 * H); scene.updateMatrixWorld(true); sys.camera.updateMatrixWorld(true); sys.frame++;
      input.edges.clear(); input.dx = input.dy = input.look.x = input.look.y = input.wheel = 0;
    },
    frames(n, fn) { for (let i = 0; i < n; i++) k.frame(fn?.(i)); },
    seconds(s, fn) { k.frames(Math.round(s * 60), fn); },
    down(c) { input.keys.add(c); input.edges.add(c); }, up(c) { input.keys.delete(c); },
    click(c = 'Mouse0', frames = 4) { k.down(c); k.frames(frames); k.up(c); k.frame(); },
    /** Presses a key of the real keyboard while something captures it. */
    type(code, type = 'keydown', more = {}) { for (const f of captures) if (f({ type, code, repeat: false, ...more }) === true) return true; return false; },
    at(node) { return node.getWorldPosition(new THREE.Vector3()); },
  };
  return k;
}

/** Tiny test runner: tests of one file share a process. node <file> [part of a name]. */
export function suite() {
  const tests = [], notes = []; const ok = (c, m) => { if (!c) throw new Error(m); };
  return {
    test: (name, fn) => tests.push([name, fn]), ok, say: (...a) => notes.push(a.join(' ')),
    near: (a, b, tol, m) => ok(Math.abs(a - b) <= tol, `${m}: got ${(+a).toFixed(4)}, want ${(+b).toFixed(4)} +- ${tol}`),
    async run() {
      const only = process.argv[2]; let bad = 0;
      for (const [name, fn] of tests) { if (only && !name.includes(only)) continue; notes.length = 0; const t = performance.now(); try { await fn(); console.log(`ok    ${name} (${Math.round(performance.now() - t)} ms)${notes.length ? '  ' + notes.join(', ') : ''}`); } catch (e) { bad++; console.log(`FAIL  ${name}: ${e.message}${notes.length ? '  [' + notes.join(', ') + ']' : ''}\n${String(e.stack).split('\n').slice(1, 4).join('\n')}`); } }
      console.log(bad ? `${bad} failed` : 'all passed'); process.exit(bad ? 1 : 0);
    },
  };
}
