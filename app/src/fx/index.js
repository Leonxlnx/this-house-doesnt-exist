// Effects: createFx(sys) puts everything of sys.fx in place. What each call does and which options it takes: README.md in this folder.
import * as THREE from 'three';
import { DOWN, SceneGrab, UP, clamp, direction, disposeTextures, noise1, play } from './util.js';
import { Particles } from './particles.js';
import { Basin, Toilet, disposeBasinGeometry } from './basin.js';
import { LIQUIDS, Liquid, disposeLiquidGeometry, liquidOf, mixLiquids } from './liquid.js';
import { disposeStreamGeometry, jet } from './stream.js';
import { Puddles, Tap } from './water.js';
import { CandleFlame, Fire, GasFlame } from './flames.js';
import { Plume, Puffs } from './vapor.js';
import { Spray } from './spray.js';
import { Heat } from './heat.js';
import { Bubbles } from './soap.js';
import { Cloth, Movers } from './cloth.js';
import { ahead } from './painted.js';
import { createWarmup } from '../world/warmup.js';
import { connect } from './short.js';

const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _d = new THREE.Vector3(), _p = new THREE.Vector3(), _v = new THREE.Vector3(), _s = new THREE.Vector3();
const LAMP_SCALE = 0.04;            // scene units per electrical watt when no manifest says it

export class Fx {
  constructor(sys) {
    this.sys = sys; this.LIQUIDS = LIQUIDS; this.liquids = []; this.live = new Set(); this.receivers = new Set(); this.drafts = new Set(); this.count = 0; this.idle = 0; this.samples = null; this.sampled = []; this.warmed = false; this.clothWork = 0;      // points of cloth computed in this frame
    /** Shared uniforms: seconds, size of a pixel at 1 m, scene units per cd/m2. */
    this.time = { value: 0 }; this.pixel = { value: 0.001 }; this.unit = { value: LAMP_SCALE / 100 };
    /** 1 x 1 texture with the exposure of the last picture (null without the render module). */
    this.expo = { value: null };
    /** Wind outdoors: where it blows to (three axes) and its mean speed in m/s. Indoors the air is almost still. */
    this.wind = { dir: new THREE.Vector3(0.8, 0, -0.6), speed: 1.6 };
    this.root = new THREE.Group(); this.root.name = 'fx'; this.root.userData.fx = true; sys.scene.add(this.root);
    connect(sys); this.grab = new SceneGrab(sys); this.particles = new Particles(this); this.puddles = new Puddles(this); this.puffs = new Puffs(this); this.moving = new Movers(this); this.movers = this.moving.list; this.measure();
  }

  // ---------------------------------------------------------------- what others call
  water(o) { return new Tap(this, o); }
  basin(node, o) { return new Basin(this, node, o); }
  toilet(node, o) { return new Toilet(this, node, o); }
  liquid(node, o) { return new Liquid(this, node, o); }
  /** With `ring`: a gas burner. Without: a candle. */
  flame(o = {}) { return o.ring ? new GasFlame(this, o) : new CandleFlame(this, o); }
  candle(o) { return new CandleFlame(this, o); }
  fire(o) { return new Fire(this, o); }
  steam(o) { return new Plume(this, 'steam', o); }
  smoke(o) { return new Plume(this, 'smoke', o); }
  shower(o) { return new Spray(this, o); }
  sprinkler({ kind = 'spin', reach = 4.5, at, from = at, ...o } = {}) {
    // with 45 degrees and some drag a drop flies about v2 / 11 metres
    const speed = Math.sqrt(reach * 11.5); return new Spray(this, { from, mode: kind === 'swing' ? 'swing' : 'spin', jets: kind === 'swing' ? 18 : 3, radius: kind === 'swing' ? 0.2 : 0.11, spread: kind === 'swing' ? 0.55 : 0.75, speed, drop: 0.0014, drag: 0.8, life: 2.1, turn: kind === 'swing' ? 0.5 : 7, max: 0.16, sound: ['sprinkler'], ...o });
  }
  heat(what, o) { return new Heat(this, what, o); }
  cloth(o) { return new Cloth(this, o); }
  splash(o) { this.particles.splash(o); }
  crumbs(o) { this.particles.crumbs(o); }
  glassDust(o) { this.particles.glassDust(o); }
  sparks(o) { this.particles.sparks(o); }
  puff(o) { this.puffs.emit(o); }
  /** Soap bubbles: soap().blow({at, dir, speed, radius}). */
  soap() { return (this.films ??= new Bubbles(this)); }
  /** A puddle. at: point, litres, liquid name or record. */
  spill({ at, litres = 0.02, liquid = 'water', normal = UP }) { return this.puddles.add(this.particles.at(at), litres / 1000, liquidOf(liquid), normal); }
  /** A cloth, a sponge or a broom at a point: takes crumbs, splinters, drops and part of a puddle away. Returns {bits, litres}. */
  wipe(at, radius = 0.06) { const p = this.particles.at(at); return { bits: this.particles.wipe(p, radius), litres: this.puddles.wipe(p, radius) * 1000 }; }
  /** Moving air in a place: an open window, a fan, a vent. dir in three axes or a Blender axis name. {level, dispose()} */
  draft({ at, dir = UP, speed = 0.6, radius = 1.2, level = 1 }) {
    const d = { at, dir: this.direction(dir) ?? UP.clone(), speed, radius, level, position: new THREE.Vector3(), dispose: () => { this.drafts.delete(d); } }; this.drafts.add(d); return d;
  }

  // ---------------------------------------------------------------- shared by the effects
  liquidOf(x) { return liquidOf(x); }
  mix(a, va, b, vb) { return mixLiquids(a, va, b, vb); }
  indexOf(liquid) { let i = this.liquids.indexOf(liquid); if (i < 0) { i = this.liquids.length < 64 ? this.liquids.length : (this.count = (this.count + 1) % 64); this.liquids[i] = liquid; } return i; }
  direction(d) { return direction(this.sys, d); }
  near(p, metres) { return this.sys.camera.position.distanceToSquared(p) < metres * metres; }
  /** May a ball of r metres around p be in the picture? A little generous at the edge. mesh: what the world draws there, if it knows it. */
  sees(p, r, mesh = null) {
    const w = this.sys.world, rec = mesh?.hsRec, c = this.sys.camera, m = c.projectionMatrix?.elements; if (rec && rec.batched !== true && rec.culled === true) return false; if (!m || !c.matrixWorldInverse) return true;
    if (w?.visibility && w.visibility.visibleOutside === false && w.roomAt?.(p) === null) return false; _s.copy(p).applyMatrix4(c.matrixWorldInverse); const z = -_s.z; if (z < -r) return false; const f = Math.max(z, 0);
    return Math.abs(_s.x) < f / m[0] + r * 1.5 && Math.abs(_s.y) < f / m[5] + r * 1.5;
  }
  /** Speed of the air at a point, m/s. */
  windAt(p, out) {
    const t = this.time.value, w = this.wind, outdoors = this.sys.world?.roomAt ? this.sys.world.roomAt(p) === null : false;
    if (outdoors) { const g = w.speed * (0.75 + 0.45 * noise1(t * 0.23 + p.x * 0.05, 1) + 0.25 * noise1(t * 0.9 + p.z * 0.1, 2)), turn = 0.5 * noise1(t * 0.11, 3), c = Math.cos(turn), s = Math.sin(turn); out.set((w.dir.x * c - w.dir.z * s) * g, w.dir.y * g + 0.06 * g * noise1(t * 0.7, 4), (w.dir.x * s + w.dir.z * c) * g); }
    else out.set(0.018 * noise1(t * 0.17 + p.x, 5), 0, 0.018 * noise1(t * 0.19 + p.z, 6));
    for (const d of this.drafts) { if (d.level <= 0) continue; const r = p.distanceTo(d.position) / d.radius; if (r < 2.2) out.addScaledVector(d.dir, d.speed * d.level * Math.exp(-r * r) * (0.85 + 0.3 * noise1(t * 1.1, 7))); }
    const pl = this.sys.player, v = pl?.velocity; if (v && pl.enabled !== false) { const dx = p.x - pl.position.x, dz = p.z - pl.position.z, r2 = (dx * dx + dz * dz) / 0.2; if (r2 < 6 && Math.abs(p.y - pl.position.y - 1) < 1.2) { const k = 0.55 * Math.exp(-r2); out.x += v.x * k; out.z += v.z * k; } }
    return out;
  }
  /** Nearest solid thing within `length` along dir (any length): {node, point, normal, distance} or null. */
  ray(from, dir, length, exclude = null) { try { return this.sys.physics?.raycast?.(from, dir, length, exclude ? { exclude } : {}) || null; } catch { return null; } }
  groundBelow(p, max = 4) { const h = this.ray(_a.set(p.x, p.y + 0.004, p.z), DOWN, max); return h?.point ? h.point.y : p.y - 0.001; }
  fallTime(p, v, y) { const t = jet.timeTo(p, v, y); return Number.isFinite(t) ? t : 0; }
  /**
   * Follows a jet through the air. until: 'floor' ignores vessels and basins, a number is a world height, otherwise the first thing it meets.
   * Returns {t, point, normal, node, receiver, hit}: receiver = basin or liquid whose surface it reaches.
   */
  trace(from_, speed, { exclude = null, skip = null, until = null, max = 4 } = {}) {
    const p = _p.copy(from_), v = _v.copy(speed);                     // own copies: the vessels asked below use the scratch vectors of their module
    const at = (t, o) => o.set(p.x + v.x * t, p.y + v.y * t - 4.905 * t * t, p.z + v.z * t), r = { t: jet.timeTo(p, v, p.y - max), point: new THREE.Vector3(), normal: new THREE.Vector3(0, 1, 0), node: null, receiver: null, hit: false };
    if (typeof until === 'number') { r.t = Math.max(this.fallTime(p, v, until), 0.01); at(r.t, r.point); r.hit = true; return r; }
    const N = 7; let from = _a.copy(p), t0 = 0, solid = null;
    for (let i = 1; i <= N && !solid; i++) { const t1 = r.t * (i / N) ** 0.8, to = at(t1, _b), len = _d.subVectors(to, from).length(), h = len > 1e-6 ? this.ray(from, _d, len, exclude) : null; if (h) solid = { t: t0 + ((t1 - t0) * h.distance) / len, h }; from.copy(to); t0 = t1; }
    if (solid) { r.t = v.y < 0 && solid.h.point && solid.h.normal.y > 0.5 ? jet.timeTo(p, v, solid.h.point.y) : solid.t; r.node = solid.h.node; r.normal.copy(solid.h.normal); r.hit = true; }
    if (until !== 'floor') for (const c of this.receivers) {
      if (c === skip) continue; const y = c.surfaceY; if (y >= p.y) continue; const t = jet.timeTo(p, v, y), own = solid && c.node && (isInside(solid.h.node, c.node) || (c.kind === 'liquid' && isInside(c.node, solid.h.node)));       // also the tank inside a machine, whose rough collider closes the top
      if (!(t < r.t) && !own) continue;
      if (c.catches(at(t, _b))) { r.t = t; r.receiver = c; r.node = c.node; r.normal.copy(UP); r.hit = true; }
    }
    // it meets the inside of a pot or a cup above what is in there: it runs down the wall and belongs to it all the same
    if (solid && !r.receiver && until !== 'floor' && solid.h.point && Math.abs(solid.h.normal.y) < 0.6) for (const c of this.receivers) {
      if (c === skip || c.kind !== 'liquid' || !c.node || !(isInside(solid.h.node, c.node) || isInside(c.node, solid.h.node)) || !c.catches(solid.h.point)) continue;
      if (_b.subVectors(solid.h.point, c.pos).setY(0).dot(solid.h.normal) < 0) { r.receiver = c; r.node = c.node; break; }          // the wall looks towards the middle, so it is not the outside
    }
    r.t = Math.max(r.t, 0.004); at(r.t, r.point); return r;
  }
  /** One drop leaves at p (m3). It falls, lands, sounds, and adds to what is below. liquid: a name ('water') or what liquidOf() gives. */
  drop(p, m3, what = 'water', v = null) { const V = v ?? _d.set(0, 0, 0), liquid = liquidOf(what), t = this.trace(p, V); this.particles.drops.emit(p.x, p.y, p.z, V.x, V.y, V.z, Math.cbrt((3 * m3) / (4 * Math.PI)), { floor: t.point.y, rest: 0, liquid }); }
  /** A flying drop has reached its floor (called by the drops). */
  receive(p, m3, speed, liquid, radius) {
    for (const r of this.receivers) if (Math.abs(p.y - r.surfaceY) < 0.03 && r.catches(p)) { r.accept(m3, p, speed, liquid, radius, false); if (radius > 0.0018) play(this.sys, 'drip', p, clamp(speed / 4) * 0.5, 0.9 + 0.3 * Math.random()); return true; }
    if (radius < 0.0019) return false;
    this.puddles.add(p, m3, liquid); this.particles.splash({ at: p, speed: speed * 0.45, strength: 0.1, count: 4, liquid }); play(this.sys, 'drip_hard', p, clamp(speed / 4) * 0.35, 0.9 + 0.3 * Math.random()); return false;
  }
  /** m3 of a steady stream arrive during dt. target: result of trace(), source: whose stream it is (keeps the splash rhythm). */
  land(m3, point, speed, liquid, radius, target, dt, source) {
    const q = m3 / Math.max(dt, 1e-4), r = target.receiver, dry = !r || r.height < 0.003, flat = target.normal.y > 0.8;
    if (r) r.accept(m3, point, speed, liquid, radius, true); else { const b = this.basinUnder(point); if (b) b.add(m3 * 1000, liquid); else if (target.hit && flat) this.puddles.add(point, m3, liquid, target.normal); }
    if (dry && flat && target.hit && q > 4e-6) this.puddles.film(source, point, target.normal, q, speed);
    if (!target.hit || !this.near(point, 8)) return; const force = clamp(speed / 2.6) * clamp(q / 7e-5, 0.1, 1.4);
    source.splashT = (source.splashT ?? 0) + dt * force * (dry ? 55 : r.kind === 'liquid' ? 10 : 26); while (source.splashT > 1) { source.splashT -= 1; this.particles.splash({ at: point, normal: target.normal, speed: speed * (dry ? 0.75 : 0.6), strength: 0.10 + 0.25 * force, count: 1, liquid, into: r ? 'pool' : 'dry', floor: point.y, spread: dry ? 1.35 : 0.8 }); }
  }
  basinUnder(p) { for (const r of this.receivers) if (r.kind === 'basin' && r.catches(p)) return r; return null; }

  // ---------------------------------------------------------------- shaders ahead of time
  /**
   * Water needs large shaders. The driver takes seconds to build them, and it would do that when the first tap is opened. So a small, invisible
   * sample of every effect is built, compiled and drawn into one pixel in the pauses after the house has loaded. The samples stay: they keep the
   * programs alive. Runs by itself while somebody plays, not for stills.
   */
  async warm() {
    if (this.samples) return; const { sys } = this, group = this.samples = new THREE.Group(), before = new Set(this.root.children), kept = [this.live, this.receivers].map((s) => new Set(s)), at = [0, -200, 0], o = { at, light: false, sound: false }, list = [];
    const make = (fn) => { try { list.push(fn()); } catch (e) { sys.report?.('fx.warm', e); } };
    make(() => new Tap(this, { from: at, sound: false })); make(() => new Toilet(this, at, { sound: false })); const cup = new THREE.Object3D(); make(() => new Liquid(this, cup, { profile: [[0.03, 0], [0.03, 0.1]], sound: false }));
    make(() => new GasFlame(this, { ...o, ring: 0.04 })); make(() => new CandleFlame(this, o)); make(() => new Fire(this, o)); make(() => new Plume(this, 'steam', o)); make(() => new Spray(this, { from: at, sound: false }));
    const bar = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.1, 0.1)); make(() => new Heat(this, bar)); make(() => new Bubbles(this));
    for (const kind of ['towel', 'curtain', 'net']) make(() => new Cloth(this, { at, kind, size: [0.1, 0.1], settle: 0, ...(kind === 'net' ? {} : { grid: [5, 5] }) }));
    for (const x of [...this.live]) if (!kept[0].has(x)) this.live.delete(x); for (const x of [...this.receivers]) if (!kept[1].has(x)) this.receivers.delete(x);
    for (const m of [...this.root.children]) if (!before.has(m)) group.add(m); group.visible = false; group.updateMatrixWorld(true);
    // the pools exist already: meshes of the same geometry and material stand for them
    for (const p of [this.puddles, this.puffs, this.particles.drops, this.particles.glow, this.particles.crumb, this.particles.glass]) { const m = p.mesh, s = m.isInstancedMesh ? new THREE.InstancedMesh(m.geometry, m.material, 1) : new THREE.Mesh(m.geometry, m.material); if (s.isInstancedMesh && m.instanceColor) s.setColorAt(0, new THREE.Color(1, 1, 1)); s.onBeforeRender = m.onBeforeRender; group.add(s); }
    this.sampled = list; group.traverse((m) => { if (m.material) sys.render?.patchMaterial?.(m.material); });
    try { await createWarmup(sys, sys.world.visibility).shaders(group, sys.world.work); } catch (e) { sys.report?.('fx.warm', e); }
    this.warmed = true;
  }

  // ---------------------------------------------------------------- frame
  measure() {
    const c = this.sys.camera, h = this.sys.renderer?.domElement?.height || 1080; this.pixel.value = (2 * Math.tan(THREE.MathUtils.degToRad(c.fov) / 2)) / h;
    this.expo.value = this.sys.render?.parts?.post?.exposure ?? null;
    const w = this.sys.world; this.unit.value = (w?.manifest && w.lampScale ? w.lampScale : LAMP_SCALE) / 100;
  }
  update(dt) {
    if (!(dt > 0)) return; dt = Math.min(dt, 0.1); const { world, renderer, loop } = this.sys;
    if (!this.samples && !this.sys.shot && loop?.frames > 240 && renderer?.compileAsync && world?.work?.waiting === 0 && ++this.idle > 120) this.warm();       // the house is there and for two seconds nothing was loading
    this.time.value += dt; this.clothWork = 0; this.measure();
    for (const d of this.drafts) this.particles.at(d.at, d.position); this.moving.update(dt);
    for (const o of this.live) { try { o.update(dt); } catch (e) { this.live.delete(o); this.sys.report?.(`fx.${o.constructor.name}`, e); } }
    this.particles.update(dt); this.particles.drops.upload(); this.puddles.update(dt); this.puffs.update(dt);
  }
  /** Effects that hang on a node of a room that is gone are taken away with it. */
  roomUnloaded(room) { if (!room?.group) return; for (const o of [...this.live]) { const n = o.node ?? o.anchor?.node; if (n?.isObject3D && isInside(n, room.group)) o.dispose(); } }
  stats() { return { live: this.live.size, drops: this.particles.drops.pool.n, puddles: this.puddles.list.length, copies: this.grab.copies }; }
  dispose() {
    for (const o of [...this.live, ...this.sampled]) o.dispose(); this.sampled = []; this.particles.dispose(); this.puddles.dispose(); this.puffs.dispose(); this.grab.dispose(); this.root.removeFromParent(); this.live.clear(); this.receivers.clear(); this.drafts.clear();
    disposeStreamGeometry(); disposeBasinGeometry(); disposeLiquidGeometry(); disposeTextures();
  }
}
const isInside = (n, root) => { for (let o = n; o; o = o.parent) if (o === root) return true; return false; };

export function createFx(sys) { ahead('noise3', 'bubbles', 'atlas', 'terry', 'weave'); const fx = new Fx(sys); sys.fx = fx; return fx; }
export default createFx;
