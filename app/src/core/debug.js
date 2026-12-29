// window.__house: what tests, stills and critics use. Coordinates in Blender axes, metres, degrees. See app/README.md.
import * as THREE from 'three';
import { toThree, toBlender } from './axes.js';
import { isMissing } from './stubs.js';

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

export function createDebug(sys, { errors }) {
  let cam = null, loop = null, readyResolve, yaw = 0; const mods = {}, side = new THREE.Quaternion();
  const ready = new Promise((r) => { readyResolve = r; });
  const m = new THREE.Matrix4(), up = new THREE.Vector3(0, 1, 0);

  const node = (q) => {
    if (q?.isObject3D) return q;
    const n = sys.find?.(q) ?? sys.world?.find?.(q) ?? null;
    if (!n) throw new Error(`nothing called "${q}"`);
    return n;
  };
  /** The joint of a node, or of the first jointed part inside it. */
  const jointOf = (q) => {
    const n = node(q); let j = sys.joints.of(n); if (j) return j;
    n.traverse((c) => { j ??= sys.joints.of(c); });
    if (!j) throw new Error(`"${q}" has no joint`);
    return j;
  };

  const api = {
    ready, sys, errors: errors.list,

    /** Fixed camera for stills. pos, target in Blender axes; fov = angle of the longer image side in degrees (24 mm phone lens: 73.7, 26 mm: 69.4). */
    async view({ pos, target, dir, fov, room, roll = 0 } = {}) {
      cam ??= { pos: new THREE.Vector3(), quat: new THREE.Quaternion(), fov: sys.view.fov };
      if (pos) toThree(pos, cam.pos);
      const t = target ? toThree(target) : dir ? toThree(dir).add(cam.pos) : null;
      if (t) { m.lookAt(cam.pos, t, up); cam.quat.setFromRotationMatrix(m); if (roll) cam.quat.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), THREE.MathUtils.degToRad(roll))); }
      if (fov) cam.fov = fov;
      if (!isMissing(sys.player)) sys.player.enabled = false;
      await sys.world.loadAround(cam.pos, room);
      loop.simulate(0);
      return { room: sys.world.current, visible: [...(sys.world.visibility?.visibleRooms ?? [])] };
    },
    /** Give the camera back to the player. */
    walk() { cam = null; yaw = 0; sys.setFov(sys.view.fov); if (!isMissing(sys.player)) sys.player.enabled = true; },
    /** The camera of view() looks this many degrees to the left (minus: right) of where it was put; pos: it goes there without loading or waiting. For measurements in motion (tools/perf.mjs). */
    turn(deg = 0, pos = null) { yaw = THREE.MathUtils.degToRad(deg); if (pos && cam) toThree(pos, cam.pos); },
    /** For films (tools/film.mjs): puts the camera of view() somewhere, without loading, waiting or a step. Blender axes, metres, degrees. */
    aim(pos, target, fov, roll = 0) {
      if (!cam) throw new Error('call view() first'); toThree(pos, cam.pos); m.lookAt(cam.pos, toThree(target), up); cam.quat.setFromRotationMatrix(m);
      if (roll) cam.quat.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), THREE.MathUtils.degToRad(roll))); if (fov) cam.fov = fov;
    },
    /** Accumulate n frames for a clean still. */
    async converge(frames = 96) {
      loop.simulate(0);
      if (mods.render?.converge) { sys.renderer?.info.reset(); await mods.render.converge(frames); return; }
      for (let i = 0; i < frames; i++) { loop.draw(0); if (i % 16 === 15) await wait(0); }
    },
    /** Deterministic simulation: 120 steps and 60 updates per second, no wall clock, no drawing. */
    async step(seconds = 1) {
      const n = Math.max(1, Math.round(seconds * 60)), was = sys.paused; sys.paused = true;
      try { for (let i = 0; i < n; i++) { loop.simulate(1 / 60); if (i % 120 === 119) await wait(0); } } finally { sys.paused = was; }
      return sys.time;
    },
    frame(dt = 1 / 60) { loop.advance(dt); },
    play() { sys.paused = false; }, pause() { sys.paused = true; },

    /** Use a thing: an id, or {ray: {pos, target}} in Blender axes = what a click at that place does. */
    async use(q) {
      let hit = null, n;
      if (q?.ray) {
        const o = toThree(q.ray.pos), d = toThree(q.ray.target).sub(o).normalize();
        hit = sys.physics.raycast(o, d, q.ray.max ?? 4); if (!hit) return false; n = hit.node;
      } else n = node(q);
      if (mods.interact?.use) return (await mods.interact.use(n, hit ?? { point: n.getWorldPosition(new THREE.Vector3()), normal: up.clone() })) ?? true;
      return false;
    },
    async press(q, seconds = 0.12) {
      const n = node(q);
      if (mods.interact?.press) return mods.interact.press(n, seconds);
      const j = jointOf(n); j.target(j.max); await api.step(seconds); j.target(j.min); return true;
    },
    /** Set a joint to 0..1 of its range. {move: true} drives it with its motor instead of jumping. */
    joint(q, v = 1, { move = false } = {}) { const j = jointOf(q), x = j.min + (j.max - j.min) * v; if (move) j.target(x); else j.set(x); return j.open01; },
    group(id, level = 1, seconds = 0) { sys.lights.group(id).set(level, seconds); },
    time(preset, seconds = 0) { sys.setTime(preset, seconds); },

    async loadAll() { await sys.world.loadAll(); },
    visible() { return { rooms: [...sys.world.visibility.visibleRooms], outside: sys.world.visibility.visibleOutside, ...sys.world.visibility.stats }; },
    /** Entities whose id, asset or hs name contains the text: [id, asset, room, blender position]. */
    list(filter = '') {
      const out = [], v = new THREE.Vector3();
      for (const r of sys.world.rooms.values()) for (const e of r.entities) {
        if (!`${e.id} ${e.asset} ${e.hs?.name ?? ''} ${e.hs?.joint ?? ''} ${e.hs?.behavior ?? ''}`.includes(filter)) continue;
        out.push([e.id ?? e.node.name, e.asset, r.id, toBlender(e.node.getWorldPosition(v)).map((x) => +x.toFixed(3))]);
      }
      return out;
    },
    stats() {
      const i = sys.renderer?.info, out = {
        fps: +loop.fps.toFixed(1), ms: +loop.ms.toFixed(2),
        cpu: Object.fromEntries(Object.entries(loop.cpu).map(([k, v]) => [k, +v.toFixed(2)])),
        calls: i?.render.calls, triangles: i?.render.triangles, programs: i?.programs?.length, textures: i?.memory.textures, geometries: i?.memory.geometries,
        texturesMB: +(sys.world?.textures?.megabytes?.() ?? 0).toFixed(1),
        bodies: sys.physics?.world?.bodies?.len?.() ?? 0, time: +sys.time.toFixed(2), room: sys.world?.current, quality: sys.quality, errors: errors.list.length,
      };
      for (const [name, mod] of Object.entries(mods)) {
        try { const s = mod?.stats?.(); if (s) for (const [k, v] of Object.entries(s)) out[`${name}.${k}`] = v; } catch (e) { errors.report(`${name}.stats`, e); }
      }
      return out;
    },
    /** Real cost of a frame in ms: draws n frames and waits for the GPU after each one. */
    async gpu(frames = 30) {
      const gl = sys.renderer.getContext(), px = new Uint8Array(4), sync = () => { gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); };
      loop.advance(1 / 60); sync(); const t = [];
      for (let i = 0; i < frames; i++) { const t0 = performance.now(); loop.advance(1 / 60); sync(); t.push(performance.now() - t0); if (i % 10 === 9) await wait(0); }
      sys.renderer.resetState?.(); t.sort((a, b) => a - b);
      return { median: +t[t.length >> 1].toFixed(2), best: +t[0].toFixed(2), worst: +t[t.length - 1].toFixed(2) };
    },
  };

  return {
    api, resolveReady: () => readyResolve(api),
    attach(l) { loop = l; }, setModule(name, mod) { mods[name] = mod; },
    /** Runs after all updates: the debug camera wins over the player. */
    override() {
      if (!cam) return;
      const c = sys.camera; c.position.copy(cam.pos); c.quaternion.copy(cam.quat); c.scale.setScalar(1);
      if (yaw) c.quaternion.premultiply(side.setFromAxisAngle(up, yaw));
      const v = sys.verticalFov(cam.fov); if (Math.abs(c.fov - v) > 1e-4) { c.fov = v; c.updateProjectionMatrix(); }
    },
    get active() { return !!cam; },
  };
}
