// The house itself for physics/damage.js: gypsum board, tiles, the TV on its wall mount, hinges, drawers that come out of their runners.
import * as THREE from 'three';
import { material } from '../physics/materials.js';
import { hsOf, isCol, ownCols } from '../physics/shapes.js';
import { cell, look } from './damage_draw.js';
import { divide, flatGeometry, geometryOf, noise, refine, soupOf } from './damage_shape.js';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), UP = new THREE.Vector3(0, 1, 0);
const PAINTED = /^(paint_wall|paint_ceiling|drywall)/, SAG = 0.55 * (Math.PI / 180);
const nameOf = (m) => m.hsRec?.name || (Array.isArray(m.material) ? m.material[0] : m.material)?.name || '';
/** Doors one walks through, on upright hinges. A fridge or an oven has other hinges, a garage door none that sag. */
const ROOM_DOOR = /^door_(int|front)$/;
const DRAWERS = new Set(['drawer_soft', 'drawer_old']);

export class House {
  constructor(D) { this.D = D; this.T = D.table; this.queue = []; this.seen = new WeakSet(); this.known = -1; this.doors = new Map(); this.out = new Map(); this.over = 0; this.tvs = new Map(); this.spots = []; this.ray = new THREE.Raycaster(); this.walls = new Map(); this.holes = []; this.checked = 0; }
  get sys() { return this.D.sys; }
  get phys() { return this.D.phys; }

  /** r: wall, floor, door ... that was hit by the thing o. */
  hit(r, o, J, c, speed) { const E = 0.5 * Math.min(o.mass, 8) * speed * speed * material(o.mat).hard ** 1.5; if (E < 2 || this.queue.length > 6) return; const n = c.normal.clone(), at = c.point.clone();
    // what breaks at once has no contact to ask any more, then physics says "in its middle, upwards" (the same in tumble.js Marks.hit): against a wall it is where it was flying to. On a floor both are the same
    if (n.y > 0.999 && o.body && o.lv && at.distanceToSquared(o.body.translation()) < 1e-8) { const v = o.lv.length(); if (v > 1 && -o.lv.y / v < 0.8) { n.copy(o.lv).multiplyScalar(-1 / v); at.addScaledVector(n, -Math.min(o.radius ?? 0.04, 0.12)); } }
    if (o.bc) { _v.copy(o.bc).applyQuaternion(o.q1).add(o.p1).sub(at); if (_v.dot(n) < 0) n.negate(); } this.queue.push({ r, o, E, at, n, v: speed, size: o.bh ? [o.bh.x, o.bh.y, o.bh.z].sort((a, b) => a - b) : [0.02, 0.03, 0.04], along: o.lv?.clone() ?? new THREE.Vector3() }); }          // n: out of the wall
  fixed() { const q = this.queue.shift(); if (!q) return; if (q.act) { this.D.safe('house', q.act); return; } const { r } = q; if (r.kind === 'joint') { this.D.safe('door', () => this.leaf(r.joint, q.E, q.n)); return; } if (hsOf(r.node).behavior === 'tv' || this.tvs.has(r.node)) { this.D.safe('tv', () => this.tv(r.node, q)); return; } if (q.E < (r.mat === 'wood' ? this.T.floor.from : this.T.tile.from)) return; if (r.mat === 'stone' && material(q.o.mat).hard >= 0.85) { this.D.safe('tile', () => this.tile(q)); return; } if (r.mat === 'wood' && q.n.y > 0.8 && material(q.o.mat).hard >= 0.85) { this.D.safe('floor', () => this.board(q)); return; } if (Math.abs(q.n.y) < 0.6 || q.at.y > 1.9) this.D.safe('wall', () => this.wall(q)); }

  update(dt) {
    if (this.known !== this.phys.list.length || (this.checked += dt) > 5) { this.known = this.phys.list.length; this.checked = 0; for (const j of this.phys.list) if (j.mode === 'body' && !this.seen.has(j)) this.watch(j); }
    const p = this.sys.interact?.pull, j = p?.active ? p.joint : null; if (!j || j.kind !== 'slide' || !this.loose(j)) { this.over = 0; return; } if (j.q < j.hi - 0.004) { this.over = 0; return; } if (p.speed > 0.05) this.over += p.speed * dt; if (this.over > this.T.drawer.pull) { this.over = 0; p.end?.(); this.pullOut(j, 0.45); }
  }
  loose(j) { return j.mode === 'body' && DRAWERS.has(j.feel.name) && !hsOf(j.node).behavior && j.hi - j.lo > 0.2 && j.bh.y < 0.25; }          // tall pull-outs (pantry, bin) run on rails at the floor and stay in
  watch(j) {
    this.seen.add(j); if (j.kind === 'hinge' && j.arm > 0.4) j.on('close', ({ speed = 0 }) => { const E = 0.5 * j.m * speed * speed; if (E > this.T.door.from) this.queue.push({ act: () => this.leaf(j, E, null) }); });
    if (j.kind === 'slide' && this.loose(j)) j.on('opened', ({ speed = 0 }) => { if (speed > this.T.drawer.yank) this.queue.push({ act: () => { this.sys.interact?.pull?.end?.(); this.pullOut(j, speed * 0.4); } }); });
  }

  // ================================================================ gypsum board
  /** The painted mesh at a hit: {mesh, p, n} or null. Only rooms at the place are asked. */
  painted(at, n) {
    const rooms = this.sys.world?.rooms?.values ? [...this.sys.world.rooms.values()].filter((r) => r.group && r.aabb?.distanceToPoint?.(at) < 0.3).map((r) => r.group) : [this.sys.scene], list = []; for (const g of rooms) g.traverse((m) => { if (m.isMesh && !m.isBatchedMesh && !isCol(m) && PAINTED.test(nameOf(m))) list.push(m); });
    for (const s of [1, -1]) { this.ray.set(_v.copy(at).addScaledVector(n, 0.12 * s), _w.copy(n).multiplyScalar(-s)); this.ray.far = 0.26; const l = this.ray.layers.mask; this.ray.layers.enableAll(); const h = this.ray.intersectObjects(list, false)[0]; this.ray.layers.mask = l; if (!h?.face) continue; const N = h.face.normal.clone().transformDirection(h.object.matrixWorld); if (N.dot(_w) < 0) return { mesh: h.object, p: h.point.clone(), n: N }; } return null;
  }
  /** 6 J: torn paper. 14 J: a crater down to the core. 28 J: through. A wide thing spreads its energy: what counts is its edge. */
  wall(q) {
    const { D } = this, T1 = this.T.wall, E = q.E * clamp(0.05 / Math.max(q.size[1] * 0.6, 0.012), 0.25, 1.2); if (E < T1.scuff) return; if (this.spots.some((s) => s.distanceTo(q.at) < 0.05)) return; const w = this.painted(q.at, q.n); if (!w) return; this.spots.push(q.at.clone()); const { p, n } = w, k = Math.cbrt(E), b = { E, at: p };
    if (E < T1.crater) { D.decals.add('torn', p, n, UP.clone().addScaledVector(n, -n.y).lengthSq() > 0.01 ? UP : new THREE.Vector3(1, 0, 0), 0.0042 * k, 0.0055 * k); this.dust(p, n, 5, 0.25); D.tell(null, b, 'wall scuffed'); return; }
    const deep = E >= T1.hole, R = deep ? clamp(0.018 + 0.010 * Math.cbrt(E - T1.hole + 1) + Math.min(q.size[1], 0.05) * 0.35, 0.028, 0.065) : clamp(0.0058 * k, 0.012, 0.024); D.job(this.cut(w.mesh, p, n, R, deep)); this.dust(p, n, deep ? 34 : 14, deep ? 1 : 0.5); D.sound('drywall_crunch', p, deep ? 1 : 0.6); D.after(0.25, () => D.sound('crumbs_fall', p, deep ? 0.5 : 0.25)); D.tell(null, b, deep ? 'wall hole' : 'wall crater');
  }
  dust(p, n, count, k) { const { D } = this, at = p.clone().addScaledVector(n, 0.025); D.debris.emit({ kind: 'plaster', n: count, at, dir: n, speed: 0.7 + k * 0.6, spread: 0.7, area: 0.012 + 0.015 * k }); if (k > 0.3) { D.debris.emit({ kind: 'paperbit', n: Math.round(3 * k) + 1, at, dir: n, speed: 0.5, area: 0.02 }); D.puff({ at, size: 0.10 + 0.14 * k, density: 0.35 + 0.25 * k, seconds: 2.5 + 1.5 * k, white: 0.93, count: 4 + Math.round(4 * k), speed: 0.5, rise: 0 }); const u = D.under(p.clone().addScaledVector(n, 0.07)); if (u) D.ground.pour({ kind: 'plaster', at: u.point.clone().addScaledVector(n, 0.02), litres: 0.004 + 0.022 * k, wide: 2.4 }); } }
  /** Cuts a ragged opening into the wall mesh itself and puts its inside behind it: 12.7 mm of gypsum, then the dark between the studs. In slices. */
  *cut(mesh, p, n, R, deep) {
    const { D } = this, g = mesh.geometry; if ((g.index?.count ?? g.attributes.position.count) > 150000) { D.decals.add('torn', p, n, Math.abs(n.y) > 0.8 ? new THREE.Vector3(1, 0, 0) : UP, R); return; }
    mesh.updateWorldMatrix(true, false); const M = mesh.matrixWorld.clone(), soup = soupOf(g, M); yield; refine(soup, p, R * 1.3, Math.max(0.005, R * 0.2), 90000); yield; const e1 = new THREE.Vector3(Math.abs(n.y) > 0.8 ? 1 : 0, Math.abs(n.y) > 0.8 ? 0 : 1, 0).cross(n).normalize(), e2 = new THREE.Vector3().crossVectors(n, e1), seed = D.rand() * 90;
    const fn = (x, y, z) => { const dx = x - p.x, dy = y - p.y, dz = z - p.z, a = dx * e1.x + dy * e1.y + dz * e1.z, b = dx * e2.x + dy * e2.y + dz * e2.z, r = Math.hypot(a, b), c = a / (r || 1), s = b / (r || 1), edge = R * (1 + 0.55 * (noise(c * 1.3 + seed, s * 1.3 + 7) - 0.5) + 0.26 * (noise(c * 4 + seed, s * 4) - 0.5)); return r - edge + Math.max(0, Math.abs(dx * n.x + dy * n.y + dz * n.z) - 0.02) * 10; };
    const { w, d, keys } = soup, near = [], far = []; for (let i = 0; i < d.length; i += 3 * w) { let hit = false; for (let k = 0; k < 3 && !hit; k++) hit = (d[i + k * w] - p.x) ** 2 + (d[i + k * w + 1] - p.y) ** 2 + (d[i + k * w + 2] - p.z) ** 2 < (R * 2.6) ** 2; (hit ? near : far).push(i); } const pick = (l) => { const o = new Float32Array(l.length * 3 * w); l.forEach((i, k) => o.set(d.subarray(i, i + 3 * w), k * 3 * w)); return o; }; yield;
    const x = divide({ keys, w, d: pick(near) }, fn); if (!x.gone.d.length || !x.loops.length) return; const rest = pick(far), all = new Float32Array(rest.length + x.keep.d.length); all.set(rest); all.set(x.keep.d, rest.length); yield; const geo = geometryOf({ keys, w, d: all }, M.clone().invert()); yield;
    let top = mesh; while (top.parent) top = top.parent; if (top !== this.sys.scene) { geo.dispose(); return; }                 // its room was unloaded while this was being cut: no hole that hangs in the void
    if (!this.walls.has(mesh)) { this.walls.set(mesh, g); D.undo(() => { const old = this.walls.get(mesh); if (!old) return; mesh.geometry.dispose(); mesh.geometry = old; this.walls.delete(mesh); }); } else mesh.geometry.dispose(); mesh.geometry = geo; const loop = x.loops.reduce((a, b) => (b.length > a.length ? b : a)); this.inside(loop, p, n, R, deep, e1, e2, mesh);
  }
  /** What one sees through the opening: torn paper round it, the broken core, and behind it the cavity. */
  inside(loop, p, n, R, deep, e1, e2, wall) {
    const { D } = this, P = [], N = [], U = [], c = new THREE.Vector3(); for (const q of loop) c.add(q); c.multiplyScalar(1 / loop.length).sub(p); const L = loop.map((q) => q.clone().sub(p)), a = new THREE.Vector3(), b = new THREE.Vector3();
    const tri = (x, y, z, toward, name) => { a.subVectors(y, x).cross(b.subVectors(z, x)); if (a.lengthSq() < 1e-16) return; a.normalize(); if (a.dot(toward) < 0) { const t = y; y = z; z = t; a.negate(); } const uv = cell(name); for (const q of [x, y, z]) { P.push(q.x, q.y, q.z); N.push(a.x, a.y, a.z); U.push(uv[0] + (uv[2] - uv[0]) * clamp(0.5 + q.dot(e1) / (R * 5) + q.dot(n) * 3, 0, 1), uv[1] + (uv[3] - uv[1]) * clamp(0.5 + q.dot(e2) / (R * 5), 0, 1)); } }, quad = (x, y, z, w, toward, name) => { tri(x, y, z, toward, name); tri(x, z, w, toward, name); };
    const T = deep ? 0.0127 : 0.0065, r = D.rand, low = L.map((q) => c.clone().lerp(q, deep ? 0.90 + 0.16 * r() : 0.62 + 0.2 * r()).addScaledVector(n, -T * (0.85 + 0.3 * r()) - q.dot(n))), rim = L.map((q) => c.clone().lerp(q, 1.05 + 0.32 * r() ** 2).addScaledVector(n, 0.0006)), m = L.length;
    for (let i = 0; i < m; i++) { const j = (i + 1) % m; quad(L[i], L[j], low[j], low[i], _v.copy(c).sub(L[i]).clone(), 'plaster'); quad(L[i].clone().addScaledVector(n, 0.0004), L[j].clone().addScaledVector(n, 0.0004), rim[j], rim[i], n, 'gypsum_paper'); if (!deep) tri(low[i], low[j], c.clone().addScaledVector(n, -T * 1.25), n, 'plaster'); }
    if (deep) { const wide = L.map((q) => { const o = q.clone().sub(c); o.addScaledVector(n, -o.dot(n)); return c.clone().addScaledVector(o.normalize(), R * 2.3); }), back = wide.map((q) => q.clone().addScaledVector(n, -0.088)), front = wide.map((q) => q.clone().addScaledVector(n, -T)), mid = c.clone().addScaledVector(n, -0.088); for (let i = 0; i < m; i++) { const j = (i + 1) % m; quad(front[i], front[j], back[j], back[i], c.clone().sub(wide[i]), 'cavity'); tri(back[i], back[j], mid, n, 'gypsum_paper'); } }
    const mesh = new THREE.Mesh(flatGeometry(P, N, U), look('bits')); mesh.name = 'damage_hole'; mesh.position.copy(p); mesh.userData.castShadow = false; mesh.castShadow = false; mesh.raycast = () => {}; this.sys.scene.add(mesh); D.lit(mesh); const hole = { wall, mesh, gone: false }; this.holes.push(hole); D.undo(() => { if (!hole.gone) D.drop(mesh); this.holes = this.holes.filter((h) => h !== hole); });
  }

  // ================================================================ tiles and stone
  tile(q) {
    const { D } = this, { E, at, n } = q; if (this.spots.some((s) => s.distanceTo(at) < 0.04)) return; this.spots.push(at.clone()); const a = D.rand() * 6.283, up = _v.set(Math.cos(a), Math.sin(a) * 0.7, Math.sin(a)).clone(), crack = E >= this.T.tile.crack; D.decals.add(crack ? 'tilecrack' : 'chip', at, n, up, crack ? 0.09 + 0.03 * D.rand() : clamp(0.0022 * Math.cbrt(E), 0.0035, 0.009));
    D.debris.emit({ kind: 'clay', n: crack ? 9 : 4, at: at.clone().addScaledVector(n, 0.006), dir: n, speed: 1.2, area: 0.006 }); D.sound('tile_crack', at, crack ? 0.45 : 0.2); D.tell(null, { E, at }, crack ? 'tile cracked' : 'tile chipped');
  }

  /** Oak gives way: what comes down on its rim (a can, a pan, a hammer) leaves half a moon of 6 to 14 mm. A plate that lies down flat leaves nothing. */
  board(q) {
    const { D } = this, { E, at, n, o } = q; if (this.spots.some((s) => s.distanceTo(at) < 0.012)) return; if (o.q1 && q.size[0] < q.size[2] * 0.93) for (const l of [[1, 0, 0], [0, 1, 0], [0, 0, 1]]) if (Math.abs(_v.fromArray(l).applyQuaternion(o.q1).y) > 0.996) return;          // one of its sides is level within 5 degrees: it came down flat
    this.spots.push(at.clone()); const a = D.rand() * 6.283, s = clamp(0.0021 * Math.cbrt(E), 0.0032, 0.0072); D.decals.add('dent', at, n, _w.set(Math.cos(a), 0, Math.sin(a)).clone(), s * (1.05 + 0.5 * D.rand()), s); D.tell(null, { E, at }, 'floor dented');
  }

  // ================================================================ TV
  /** The mount holds 65 J of hits in a row, then its four anchors come out of the wall. */
  tv(node, q) {
    let s = this.tvs.get(node); if (!s) this.tvs.set(node, (s = { dose: 0, down: false })); if (s.down) return; s.dose += q.E; this.D.sound('door_rattle', q.at, clamp(q.E * 0.02, 0.1, 0.6), 1.3); if (s.dose > this.T.tv.fall) this.drop(node, q);
  }
  drop(node, q = null) {
    const { D, phys, sys } = this, s = this.tvs.get(node) ?? this.tvs.set(node, { dose: 0, down: false }).get(node), cols = ownCols(node); if (s.down || phys.byNode.has(node) || !cols.length) return false; s.down = true; node.updateWorldMatrix(true, true); const home = { parent: node.parent, p: node.position.clone(), q: node.quaternion.clone(), s: node.scale.clone() }; let room = null;
    for (const r of new Set(phys.recs.values())) if (r.kind === 'static' && r.node === node) { room = r.room; for (const c of r.colliders ?? []) { phys.recs.delete(c.handle); if (c.isValid()) phys.world.removeCollider(c, true); } }
    const box = new THREE.Box3().setFromObject(cols[0]), mid = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3()), out = this.freeSide(node, mid, size), meshes = []; node.traverse((m) => { if (m.isMesh && !isCol(m) && !/screen/.test(m.name) && hsOf(m).part !== 'screen') meshes.push(m); }); sys.scene.attach(node); node.position.addScaledVector(out, 0.012); node.updateWorldMatrix(true, true); for (const m of meshes) { D.unlit(m); D.lit(m); } sys.world?.touch?.(node);
    const made = phys.addProp(node, { prop: true, mass: 23, mat: 'plastic', collider: 'compound', name: 'TV', damage: false }, room), r = made?.prop; if (!r) return false; r.placed = true; r.free = true; r.moved = true; r.dmg = null; phys.cacheParent(r); r.body.setLinvel(out.clone().multiplyScalar(0.45), true); const tip = _v.crossVectors(UP, out).multiplyScalar(0.5); r.body.setAngvel({ x: tip.x, y: (D.rand() - 0.5) * 0.5, z: tip.z }, true);
    // four holes where the anchors sat
    const w = this.painted(mid.clone().addScaledVector(out, -0.03), out); if (w) { const side = new THREE.Vector3().crossVectors(UP, w.n).normalize(); for (const [x, y] of [[-0.2, 0.17], [0.2, 0.17], [-0.2, -0.17], [0.2, -0.17]]) D.decals.add('torn', w.p.clone().addScaledVector(side, x).addScaledVector(UP, y), w.n, UP, 0.010 + 0.006 * D.rand()); this.dust(w.p.clone().addScaledVector(UP, 0.17), w.n, 16, 0.5); }
    const off = phys.contacts(node, (e) => { if (e.speed < 1.4 || s.dead) return; s.dead = true; for (const b of sys.byBehavior?.('tv') ?? []) if (b.node === node) D.safe('tv off', () => b.power?.(false)); D.safe('screen', () => { for (const u of sys.panes?.of?.(node) ?? []) sys.panes.strike(u, { at: e.point, severity: 2 }); }); D.sound('door_slam', e.point, 0.8, 0.8); D.sound('electric_arc', e.point, 0.3); });
    D.undo(() => { off?.(); if (phys.byNode.has(node)) phys.dropProp(phys.byNode.get(node)); (home.parent ?? sys.scene).add(node); node.position.copy(home.p); node.quaternion.copy(home.q); node.scale.copy(home.s); if (!node.matrixAutoUpdate) node.updateMatrix(); node.updateWorldMatrix(true, true); for (const c of cols) for (const g = phys.staticSteps(c, {}, room); !g.next().done;); sys.world?.touch?.(node); s.down = s.dead = false; s.dose = 0; }, room); D.tell({ node, dmg: { kind: 'tv' } }, { E: s.dose, at: mid }, 'tv falls'); if (q) phys.impulse(node, q.n.clone().multiplyScalar(-2), q.at); return true;
  }
  /** Out of the wall: the side of a flat box where the next wall is farther away. */
  freeSide(node, mid, size) { const n = size.x < size.z ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 0, 1), far = (s) => { const h = this.phys.raycast(mid, _v.copy(n).multiplyScalar(s), 3, { exclude: node, filter: (r) => r.kind === 'static' && r.node !== node }); return h ? h.distance : 3; }; return far(1) >= far(-1) ? n : n.negate(); }

  // ================================================================ hinges
  /** Slams above 60 J and hard hits add up. 300 J: the upper hinge pulls out of the jamb, the leaf hangs 7 mm lower and drags. 700 J: it falls. */
  leaf(j, E, n) {
    if (j.kind !== 'hinge' || j.mode !== 'body' || j.arm < 0.4 || E < this.T.door.from || !ROOM_DOOR.test(j.feel.name ?? '')) return; j.updateFrame(); if (Math.abs(j.A.y) < 0.9) return; let s = this.doors.get(j.node); if (!s) this.doors.set(j.node, (s = { dose: 0, state: 0 })); s.dose += E; if (s.state === 0 && s.dose >= this.T.door.sag) this.sag(j, s); else if (s.state === 1 && s.dose >= this.T.door.fall && j.feel.name === 'door_int') this.fall(j, s, n);
  }
  sag(j, s) {
    const { D } = this, old = { q0: j.q0.clone(), feel: j.feel, latch: j.latchZone }; s.state = 1; j.updateFrame(); const up = UP.clone().applyQuaternion(_q.copy(j.Q).invert()), c = j.bc.clone(); c.addScaledVector(j.axis, -c.dot(j.axis)).normalize(); const k = new THREE.Vector3().crossVectors(up, c).normalize();
    const tilt = _q.setFromAxisAngle(k, SAG); if (_v.copy(c).applyQuaternion(tilt).dot(up) > c.dot(up)) tilt.invert(); j.q0.multiply(tilt); j.initFrame(); j.feel = { ...j.feel, friction: (j.feel.friction ?? 1) * 6 + 5, damping: (j.feel.damping ?? 1) * 1.8, latch: null }; j.latched = false; j.latchZone = 0; j.writeBody(true); j.showPose(j.q); j.wake?.(); const at = this.hinge(j); D.sound('door_slam', at, 0.6, 1.3); D.sound('wood_creak', at, 0.8, 0.8); D.debris.emit({ kind: 'splinter', n: 7, at, speed: 0.7, area: 0.02, scale: 0.6 }); this.dust(at, _v.set(0, -1, 0).clone(), 6, 0.2); D.tell({ node: j.node, dmg: { kind: 'door' } }, { E: s.dose, at }, 'door sags');
    s.undo = () => { if (s.state !== 1) return; j.q0.copy(old.q0); j.feel = old.feel; j.latchZone = old.latch; j.initFrame(); j.writeBody(true); j.showPose(j.q); s.state = 0; s.dose = 0; }; D.undo(() => s.undo(), j.room);
  }
  hinge(j) { return j.P.clone().add(_v.copy(UP).multiplyScalar(j.bh.y * 1.7)); }
  fall(j, s, n) {
    const { D } = this, v = j.v, node = j.node, at = this.hinge(j), dose = s.dose; s.undo?.(); s.state = 2; const save = this.detach(j, { mass: clamp(j.mass, 14, 30), mat: 'wood', name: 'door' }, [[[-1, -1, -1], [1, 1, 1]]]); if (!save) { s.state = 1; return; } const r = save.rec, push = n ? n.clone().setY(0).multiplyScalar(-0.5) : new THREE.Vector3(0.3, 0, 0.3); r.body.setLinvel(push, true); r.body.setAngvel({ x: push.z * 0.8, y: v * 0.3, z: -push.x * 0.8 }, true); D.sound('wood_creak', at, 1, 0.7); D.debris.emit({ kind: 'splinter', n: 14, at, speed: 1.1, area: 0.03 }); D.tell(r, { E: dose, at }, 'door falls'); D.undo(() => { this.attach(save); s.state = 0; s.dose = 0; }, save.room);
  }

  // ================================================================ parts leave their joint
  /**
   * A door or a drawer becomes a loose thing with everything that is mounted on it. boxes: colliders when it has none of its own, [min, max] in parts of its half size (-1..1).
   * -> what attach() needs to put it back
   */
  detach(j, o, boxes) {
    const { phys, sys } = this, { node } = j; if (phys.byNode.get(node)?.joint !== j) return null; j.updateFrame(); const save = { node, parent: node.parent, p0: j.p0.clone(), q0: j.q0.clone(), hs: j.hs, room: j.room, hi: j.hi, P: j.P.clone(), Q: j.Q.clone(), A: j.A.clone(), axis: j.axis.clone(), unit: j.unit, temp: [], rec: null }, kids = phys.list.filter((k) => k !== j && k.owner.body && k.owner.body === j.body);
    const c = j.bc, h = j.bh; for (const k of kids) phys.dropJoint(k); phys.wakeAround(j.body, 0.05); phys.dropJoint(j); if (!ownCols(node).length) for (const [a, b] of boxes) { const m = new THREE.Mesh(new THREE.BoxGeometry(Math.max(0.004, ((b[0] - a[0]) * h.x)), Math.max(0.004, (b[1] - a[1]) * h.y), Math.max(0.004, (b[2] - a[2]) * h.z))); m.name = 'col_dmg'; m.visible = false; m.position.set(c.x + ((a[0] + b[0]) / 2) * h.x, c.y + ((a[1] + b[1]) / 2) * h.y, c.z + ((a[2] + b[2]) / 2) * h.z); node.add(m); save.temp.push(m); }
    sys.scene.attach(node); node.updateWorldMatrix(true, true); const made = phys.addProp(node, { prop: true, collider: 'compound', damage: false, ...o }, save.room); if (!made?.prop) return null; const r = (save.rec = made.prop); r.placed = true; r.moved = true; r.free = true; r.dmg = null; phys.cacheParent(r); for (const k of node.children) phys.addUnder(k, made); for (const k of phys.list) if (k.owner.body === r.body) k.room = save.room; sys.world?.touch?.(node); this.known = -1; return save;
  }
  /** Back on its hinge or runner, at q. */
  attach(save, q = 0) {
    const { phys } = this, { node } = save, r = phys.byNode.get(node); if (r?.held) this.sys.grab?.drop?.(); if (r) phys.dropProp(r); for (const m of save.temp) { m.removeFromParent(); m.geometry.dispose(); } (save.parent ?? this.sys.scene).add(node); node.position.copy(save.p0); node.quaternion.copy(save.q0); if (!node.matrixAutoUpdate) node.updateMatrix(); node.updateWorldMatrix(true, true);
    const made = phys.addJoint(node, save.hs, { kind: 'static', body: null, node: null }, save.room); if (!made?.joint) return null; for (const k of node.children) phys.addUnder(k, made); for (const k of phys.list) if (k === made.joint || k.owner.body === made.body) k.room = save.room; for (const k of phys.list) if (k.feel.name === 'lever_handle' && !k.linkedLever && k.parentJoint === made.joint) { made.joint.lever ??= k; k.linkedLever = true; } if (q) made.joint.set(q / made.joint.unit); this.sys.world?.touch?.(node); this.known = -1; return made.joint;
  }

  // ================================================================ drawers
  /** Pulled over its stops (more than a metre of pulling against the end, so nobody does it by accident) or torn open: it comes out with everything in it and lies in the hand. */
  pullOut(j, speed) {
    const { D, sys } = this; if (!this.loose(j) || this.out.has(j.node)) return null; const a = j.axis, k = Math.abs(a.x) > 0.5 ? 0 : 2, w = 2 - k, s = Math.sign(a.getComponent(k)) || 1, put = (kk, kv, wk, wv, y0, y1) => { const lo = [0, y0, 0], hi = [0, y1, 0]; lo[k] = kk; hi[k] = kv; lo[w] = wk; hi[w] = wv; return [lo, hi]; }, A = j.A.clone(), d = 0.024 / Math.max(j.bh.getComponent(k), 0.05);
    const front = s > 0 ? put(1 - d, 1, -1, 1, -1, 1) : put(-1, -1 + d, -1, 1, -1, 1), bottom = put(-1, 1, -0.94, 0.94, -0.92, -0.92 + 0.024 / Math.max(j.bh.y, 0.03)), left = put(-1, 1, -0.95, -0.90, -0.92, 0.1), right = put(-1, 1, 0.90, 0.95, -0.92, 0.1), back = s > 0 ? put(-1, -1 + d, -0.94, 0.94, -0.92, 0.1) : put(1 - d, 1, -0.94, 0.94, -0.92, 0.1), node = j.node, save = this.detach(j, { mass: clamp(j.mass, 1.5, 9), mat: 'wood', name: 'drawer' }, [front, bottom, left, right, back]); if (!save) return null;
    this.out.set(node, save); save.rec.body.setLinvel(A.multiplyScalar(clamp(speed, 0.2, 1.4)), true); D.sound('drawer_knock', save.rec.p1, 0.8, 0.9); D.sound('metal_tick', save.rec.p1, 0.5, 0.7); D.tell(save.rec, { E: 0, at: save.rec.p1.clone() }, 'drawer out'); D.undo(() => { if (this.out.get(node) === save) { this.out.delete(node); this.attach(save); } }, save.room); D.safe('take', () => sys.grab?.take?.(node)); return save;
  }
  /** Let go close to its place and roughly level: it finds its runners again. */
  dropped(node) {
    const save = this.out.get(node), r = save && this.phys.byNode.get(node); if (!r?.body) return false; _v.copy(r.p1).sub(save.P); const q = clamp(_v.dot(save.A), 0, save.hi + 0.12), off = _v.addScaledVector(save.A, -q).length(), turn = 2 * Math.acos(Math.min(1, Math.abs(r.q1.dot(save.Q)))); if (off > 0.30 || turn > 0.7) return false; this.out.delete(node); const at = r.p1.clone(); this.attach(save, clamp(q, save.hi * 0.25, save.hi * 0.97)); this.D.sound('drawer_knock', at, 0.6, 1.1); this.D.tell({ node, dmg: { kind: 'drawer' } }, { E: 0, at }, 'drawer back'); return true;
  }
  /** A room leaves the memory: what came out of it has no place to go back to, and the inside of a hole goes with its wall. */
  forget(room) {
    const inside = (n) => { for (let o = n; o; o = o.parent) if (o === room.group) return true; return false; }; for (const [n, s] of [...this.out]) if (s.room === room.id) this.out.delete(n); for (const m of [this.doors, this.tvs]) for (const n of [...m.keys()]) if (inside(n)) m.delete(n);
    this.holes = this.holes.filter((h) => { if (!inside(h.wall)) return true; h.gone = true; this.D.drop(h.mesh); return false; }); for (const m of [...this.walls.keys()]) if (inside(m)) { m.geometry.dispose(); this.walls.delete(m); } this.known = -1;
  }
  reset() { this.spots.length = this.queue.length = 0; this.over = 0; for (const s of this.doors.values()) { s.dose = 0; s.state = 0; } for (const s of this.tvs.values()) { s.dose = 0; } this.known = -1; }
}
