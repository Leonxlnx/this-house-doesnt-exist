// Driving the family car. car.js owns what the car can do while it stands (doors, lamps, radio); here is what happens from the moment somebody sits behind the wheel.
//   physics     physics/vehicle.js: no body in Rapier, so nothing in the house wakes up. Solid things come from the colliders around the car
//   picture     the car of the file is 77 parts, and most of it is melted into the shell of the garage. From the first ride on ONE copy in the frame of the car is drawn (a mesh per material); the parts of the file stay
//               as invisible handles for hand and physics, and what they do (door, wheel, wiper) is written into the copy when it changes
//   place       while it rolls only the copy moves. When it stands, the file's car goes there too: colliders, joints, what lies in it (settle)
//   the driver  sits on the seat of the house; the view belongs to this file until he gets out
// ?no=drive switches all of it off. Keys: W S A D or arrows, Space hand brake, C view, H horn, L lights, G garage door, R back to our driveway, E get out.
import * as THREE from 'three';
import { HOME, Solids, Vehicle, roads } from '../physics/vehicle.js';
import * as gate from './garage_door.js';           // as a whole: bigDoor() may not be there yet
import { clamp, play } from './garage_util.js';
import { minutes, tone } from './life_common.js';
import * as cabin from './car_cabin.js';            // the new inside, as long as the car in the rooms has the old one
import { Head, Lane, Parking, reach } from './car_feel.js';

const KEYS = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space', 'KeyC', 'KeyH', 'KeyL', 'KeyR', 'KeyG', 'KeyE', 'KeyX', 'KeyZ']);
const DEG = 180 / Math.PI, RATIO = 300 / 28, GATE_Z = -1.2, HIGH = 1.80, SETTLE = 0.35;             // degrees of the steering wheel per degree of the front wheels; plane of the garage door; free height the car needs there; seconds it stands before the file's car follows
const HUBS = [[0.812, 0.358, 1.485], [-0.812, 0.358, 1.485], [0.812, 0.358, -1.335], [-0.812, 0.358, -1.335]], ROUND = 0.3696, FLAT = 0.358;
const EYE = new THREE.Vector3(0.375, 1.32, -0.10), RATIOS = [13.5, 8.1, 5.4, 3.9, 3.0, 2.4];      // eyes of the driver; engine turns per turn of the wheels in every gear
const OUTSIDE = /glass|lens|_(brake|drl|low|rev|tail|turn_l|turn_r)$|glow_red\|$/;               // from the seat none of this is seen: panes only grey the street, the lamps are in front of the hood and behind the tailgate
const DASH = 0.8;                                        // watts the instruments throw onto the dash board and the hands at night
const SCREEN = { night: 0.05, room: 0.045, sky: 1.2, matt: 0.5 };      // brightness of the screens in the dark, in the garage by day, under the open sky; roughness of their glass (as smooth as a television they showed the blue of a sky that no roof covered)
const DARKER = { sky: -0.75, room: -0.3, down: -1.4 };                      // stops: the dark cabin fills half the picture, and the street behind the glass was bleached for its sake. down: more of it when he looks at his knees: black plastic came out light grey
const OUT = 'Hold S to roll out backwards, A D steer, Space hand brake, C view, L lights, G garage door, E get out', HINT = 'W S drive, A D steer, Space hand brake, C view, L lights, G garage door, R back home, E get out';
const _p = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _q = new THREE.Quaternion(), _r = new THREE.Quaternion(), _e = new THREE.Euler(0, 0, 0, 'YXZ'), _m = new THREE.Matrix4(), _n = new THREE.Matrix4(), _inv = new THREE.Matrix4(), ONE = new THREE.Vector3(1, 1, 1), UP = new THREE.Vector3(0, 1, 0), RIGHT = new THREE.Vector3(1, 0, 0);
const GLASS = [1092 / 2048, 566 / 2048, 128 / 2048], NOTE = [1500 / 2048, 974 / 2048, 128 / 2048, 128 / 2048], CABIN = 0.25, SATIN = 0.42;                    // cell of the mirror glass in the picture of cars_kit (cars_cells.json, "reflector"); the oil change sticker on the windscreen, which has the light of the day behind it; what the roof leaves of the light inside; least roughness there: glossy black mirrored a sky that no roof covered, as grains of black and white
const CORNER = [[0.6348, 1.4653, 0.3180], [0.5880, 1.4653, 0.3449], [0.6583, 1.4392, 0.3590], [0.6114, 1.4387, 0.3857]], COWL = [-0.80, -0.70, -0.5, -0.25, 0, 0.25, 0.5, 0.70, 0.80];      // where that sticker belongs, in the upper corner of the glass (left, right above; left, right below) and not in front of the oncoming traffic; x of the columns of the strip between dash board and windscreen
const LEANS = new THREE.Matrix4().makeTranslation(0, 1.075, 0.578).multiply(new THREE.Matrix4().makeRotationX(18 / DEG)).multiply(new THREE.Matrix4().makeTranslation(0, -1.052, -0.578));          // the middle screen of the older car hangs over by 9 degrees, the new one leans back by 9 and stands 23 mm higher
const under = (n, root) => { for (let o = n; o; o = o.parent) if (o === root) return true; return false; };
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const drives = (sys) => !(sys.params?.get?.('no') ?? '').split(',').includes('drive');

// ================================================================ the copy that is drawn
/** Reads an attribute as plain numbers, also a packed or interleaved one. */
function numbers(a, w) {
  const n = a.count, out = new Float32Array(n * w), src = a.isInterleavedBufferAttribute ? a.data.array : a.array, step = a.isInterleavedBufferAttribute ? a.data.stride : a.itemSize, off = a.isInterleavedBufferAttribute ? a.offset : 0, k = !a.normalized ? 1 : src instanceof Int8Array ? 1 / 127 : src instanceof Uint8Array ? 1 / 255 : src instanceof Int16Array ? 1 / 32767 : src instanceof Uint16Array ? 1 / 65535 : 1;
  for (let i = 0, o = 0, p = off; i < n; i++, p += step) for (let c = 0; c < w; c++) out[o++] = src[p + c] * k; return out;
}
/** Points or directions of one part into the big list, through a matrix. */
function lay(src, at, m, out, dir) {
  const e = m.elements, d = dir ? 0 : 1; for (let i = 0, o = at * 3; i < src.length; i += 3, o += 3) {
    const x = src[i], y = src[i + 1], z = src[i + 2]; let X = e[0] * x + e[4] * y + e[8] * z + e[12] * d, Y = e[1] * x + e[5] * y + e[9] * z + e[13] * d, Z = e[2] * x + e[6] * y + e[10] * z + e[14] * d; if (dir) { const l = 1 / (Math.hypot(X, Y, Z) || 1); X *= l; Y *= l; Z *= l; } out[o] = X; out[o + 1] = Y; out[o + 2] = Z;
  }
}
const nameOf = (m) => (m.hsRec?.name ?? m.material?.userData?.hs?.name ?? (Array.isArray(m.material) ? m.material[0] : m.material)?.name ?? '').replace(/\.\d{3}$/, ''), plainName = (n) => String(n.userData.name ?? n.name), isPart = (n) => n.isMesh && !/^(col_|tuck_)/.test(plainName(n)) && n.geometry?.attributes?.position?.count > 0;

export class Copy {
  /** root: the car of the file. shell(): the meshes that hold its body, in the frame of the house. group: where the copy goes. */
  constructor(sys, root, shell, group) { this.sys = sys; this.root = root; this.shell = shell; this.group = group; this.parts = []; this.sets = new Map(); this.wheels = []; this.screens = []; this.late = []; this.inner = null; this.inners = []; this.glass = []; this.ready = false; this.job = null; this.tris = 0; }
  /** A piece of the work, ms long. true when all is there. */
  work(ms = 1.5) { if (this.ready) return true; this.job ??= this.make(); const t = performance.now(); do { if (this.job.next().done) { this.ready = true; this.job = null; return true; } } while (performance.now() - t < ms); return false; }
  *make() {
    const { root } = this, cab = cabin.pieces(); this.fresh = !!cab || cabin.fresh(this.sys, root); root.updateWorldMatrix(true, true); const inv = (this.inv = new THREE.Matrix4().copy(root.matrixWorld).invert()), front = [], all = [], add = (m, frame, still, skin = false) => { const name = nameOf(m), key = `${name}|${m.hsRec?.group ?? this.groupOf(m) ?? ''}`; all.push({ m, name, key, still, frame, skin }); };
    const visit = (n, skin) => { const part = this.sys.hs(n)?.part; skin ||= /^wiper_/.test(part ?? ''); if (part === 'wheel_fl' || part === 'wheel_fr') { front[part === 'wheel_fl' ? 0 : 1] = n; return; } if (isPart(n)) { if (part === 'cluster' || part === 'screen') { this.screens.push(n); return; } if (!cab || !/^(cars_|screen_black)/.test(nameOf(n))) add(n, inv, false, skin); } for (const c of n.children) visit(c, skin); }; visit(root, false); if (!cab) for (const m of this.shell) if (isPart(m)) add(m, inv, true);
    if (cab) { const at = new Map(); root.traverse((n) => { const p = this.sys.hs(n)?.part; if (p && !at.has(p)) at.set(p, n); }); for (const q of cab) { if (/^wheel_f[lr]$/.test(q.part ?? '')) continue; const node = q.part ? at.get(q.part) ?? null : null; if (q.part && !node) continue; all.push({ m: node ?? root, src: q, name: q.mat, key: `${q.mat}|${q.group ?? ''}`, still: !node, frame: inv, skin: /^wiper_/.test(q.part ?? '') }); } }
    const sizes = new Map(); for (const p of all) { const s = sizes.get(p.key) ?? { v: 0, i: 0 }; s.v += p.src?.n ?? p.m.geometry.attributes.position.count; s.i += p.src?.i ?? p.m.geometry.index?.count ?? p.m.geometry.attributes.position.count; sizes.set(p.key, s); } yield;
    for (const p of all) { let s = this.sets.get(p.key); if (!s) { const z = sizes.get(p.key); z.v += p.name === 'cars_kit' ? 4 + COWL.length * 2 : 4; z.i += 12; this.sets.set(p.key, (s = { key: p.key, name: p.name, group: p.key.split('|')[1] || null, pos: new Float32Array(z.v * 3), nor: new Float32Array(z.v * 3), uv: new Float32Array(z.v * 2), idx: new Uint32Array(z.i), v: 0, i: 0, mesh: null, inn: [], lined: p.name === 'cars_cabin', glass: /^cars_kit$/.test(p.name) ? [[], [], []] : null })); } yield* this.melt(p, s); yield; }
    for (const s of this.sets.values()) { if (/paint/.test(s.name)) this.plate(s); if (s.glass && !this.fresh) { this.cowl(s); this.sticker(s); } this.mesh(s); yield; }
    for (const k of [0, 1]) if (front[k]) { const g = this.round(front[k]); yield; for (const w of [k, k + 2]) this.wheels[w] = g.map(([name, geo]) => this.put(geo, name, null, 'wheel')); }
    this.screens = this.screens.map((n) => { const m = new THREE.Mesh(n.geometry, n.material); m.name = 'drive_screen'; m.raycast = () => {}; m.castShadow = false; _m.multiplyMatrices(inv, n.matrixWorld); if (cab && this.sys.hs(n)?.part === 'screen') _m.premultiply(LEANS); _m.decompose(m.position, m.quaternion, m.scale); this.late.push(m); return { of: n, mesh: m }; });
  }
  groupOf(m) { for (let o = m; o && o !== this.root.parent; o = o.parent) { const g = this.sys.hs(o)?.group ?? o.userData.group; if (g) return g; } return null; }
  /** In portions: the largest part has 60,000 corners, in one go that was a jerk of 22 ms for somebody who only walks past the car. */
  *melt(p, s) {
    const src = p.src ? cabin.unpack(p.src) : null, g = src ? null : p.m.geometry, A = g?.attributes, P = src?.P ?? numbers(A.position, 3); if (P.length > 9000) yield; const N = src?.N ?? (A.normal ? numbers(A.normal, 3) : new Float32Array(P.length)); if (P.length > 9000) yield; const M = src && p.still ? new THREE.Matrix4() : new THREE.Matrix4().multiplyMatrices(this.inv, p.m.matrixWorld), at = s.v, n = P.length / 3; for (let o = 0; o < P.length; o += 24000) { lay(P.subarray(o, o + 24000), at + o / 3, M, s.pos, false); lay(N.subarray(o, o + 24000), at + o / 3, M, s.nor, true); if (P.length > 24000) yield; } if (src) s.uv.set(src.U, at * 2); else if (A.uv) s.uv.set(numbers(A.uv, 2), at * 2);
    const I = src ? { array: src.I, count: src.I.length } : g.index, c = I ? I.count : n, flip = M.determinant() < 0, pos = s.pos, rear = (q) => { const x = Math.abs(pos[q * 3]); return x > 0.6 && x < 1 && Math.hypot(pos[q * 3 + 1] - FLAT, pos[q * 3 + 2] - HUBS[2][2]) < 0.372; };
    for (let i = 0; i < c; i += 3) { if (i % 12000 === 11997) yield; let a = at + (I ? I.array[i] : i), b = at + (I ? I.array[i + 1] : i + 1); const d = at + (I ? I.array[i + 2] : i + 2); if (flip) { const t = a; a = b; b = t; } if (p.still && rear(a) && rear(b) && rear(d)) continue; if (s.lined) { s.inn.push(a, b, d); continue; } if (s.glass) { const g = this.mirrored(s, a, b, d); if (g >= 0) { s.glass[g].push(a, b, d); continue; } if (!p.skin && this.inside(s, a, b, d)) { s.inn.push(a, b, d); continue; } } s.idx[s.i++] = a; s.idx[s.i++] = b; s.idx[s.i++] = d; }      // the rear wheels are part of the body in the file: they turn here
    s.v += n; if (!p.still) this.parts.push({ m: p.m, s, at, n, P, N, was: p.m.matrixWorld.clone(), shown: true, folds: !!s.glass && [1, 2].some((k) => { const q = s.glass[k].at(-1); return q >= at && q < at + n; }) });
  }
  /** Which mirror a triangle belongs to: 0 the one on the windscreen, 1 left, 2 right, -1 none. */
  mirrored(s, a, b, d) { const [U, V, W] = GLASS, { uv, pos } = s; for (const q of [a, b, d]) { const u = uv[q * 2] - U, v = uv[q * 2 + 1] - V; if (!(u > 0 && u < W && v > 0 && v < W)) return -1; } const x = pos[a * 3]; return Math.abs(x) < 0.3 ? 0 : x > 0.8 ? 1 : x < -0.8 ? 2 : -1; }          // those on the doors may be folded in
  /** Does it look into the cabin? Seats and console always, what lies at the shell only when it faces the middle. */
  inside(s, a, b, d) {
    const { pos: P, nor: N, uv } = s; if (uv[a * 2] > NOTE[0] && uv[a * 2] < NOTE[0] + NOTE[2] && uv[a * 2 + 1] > NOTE[1] && uv[a * 2 + 1] < NOTE[1] + NOTE[3]) return false; for (const q of [a, b, d]) { const i = q * 3, x = P[i], y = P[i + 1], z = P[i + 2]; if (Math.abs(x) > 0.93 || y < 0.29 || y > 1.67 || z > 1.10 || z < -2.24) return false; if ((Math.abs(x) > 0.70 || y > 1.42 || z > 0.70 || z < -1.9) && N[i] * -x + N[i + 1] * (1.25 - y) + N[i + 2] * (-0.3 - z) < 0) return false; } return true;
  }
  /** What must not lie in the lists of the world, which put a thing away with its room as soon as it wears a material of its own (records.js): cabin, mirrors, screens. After adopt(). */
  join(sys) {
    if (this.joined) return; this.joined = true; this.world = sys.world; for (const m of this.late) this.group.add(m); for (const s of [...this.sets.values()].filter((q) => q.inn?.length || q.glass)) {
      const part = (idx, name) => { const g = new THREE.BufferGeometry(), src = s.mesh.geometry, p = s.pos; for (const k of ['position', 'normal', 'uv']) g.setAttribute(k, src.attributes[k]); g.setIndex(new THREE.BufferAttribute(s.v < 65536 ? new Uint16Array(idx) : new Uint32Array(idx), 1)); this.bound(g);
        const m = new THREE.Mesh(g, s.mesh.material); m.name = `drive_${name}`; m.raycast = () => {}; m.castShadow = false; m.receiveShadow = true; this.group.add(m); this.tris += idx.length / 3; return m; };
      if (s.inn.length) { const q = { of: s.mesh, mesh: part(s.inn, s.lined ? 'lining' : 'cabin'), base: null }; this.inners.push(q); if (!s.lined) this.inner = q; } if (s.lined) s.mesh.visible = false; if (s.glass) this.glass = s.glass.filter((l) => l.length).map((l) => part(l, 'mirror')); s.inn = []; s.glass = null;
    }
    this.tone();
  }
  bound(g) { const b = (g.boundingBox ??= new THREE.Box3()).makeEmpty(), P = g.attributes.position.array; for (const q of g.index.array) b.expandByPoint(_a.set(P[q * 3], P[q * 3 + 1], P[q * 3 + 2])); b.getBoundingSphere((g.boundingSphere ??= new THREE.Sphere())); }
  /** The cabin wears what the body wears (the light of the place comes with it), darker and less glossy. */
  tone() {
    const { world } = this; for (const q of this.inners) {
      const base = q.of.hsRec?.material ?? q.of.material; if (base === q.base) continue; q.base = base; const old = q.own; let m = base;
      if (world?.materials?.unique && base.userData.hs) { m = world.materials.unique(base); m.color.multiplyScalar(CABIN); const r = m.userData.u?.uHsOrm?.value; if (r) r.x = Math.max(r.x, SATIN); q.own = m; } else q.own = null; q.mesh.material = m; if (old) setTimeout(() => world.materials.drop?.(old), 1500);
      if (q === this.inner) for (const g of this.glass) if (!this.seen) g.material = base;
    }
  }
  /** The mirrors show what is behind (render/mirrors.js draws the largest one, small and in every second picture), but only for the driver. */
  mirrors(on) {
    const M = this.sys.render?.parts?.mirrors; if (!M?.remove || on === !!this.seen) return; this.seen = on; for (const g of this.glass) { if (on) this.sys.render.addMirror(g); else { M.remove(g); g.material = this.inner?.base ?? g.material; } }
  }
  /** A sheet between the wheels, seen by nobody: without it the sun shines through the floor, which is not one of the parts that cast a shadow. */
  plate(s) { const at = s.v, X = 0.66, Z = [-2.2, 2.2], y = 0.265; for (const [k, x, z] of [[0, -X, Z[0]], [1, X, Z[0]], [2, X, Z[1]], [3, -X, Z[1]]]) { s.pos.set([x, y, z], (at + k) * 3); s.nor.set([0, -1, 0], (at + k) * 3); } for (const q of [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2]) s.idx[s.i++] = at + q; s.v += 4; }
  /** Behind the dash board one looked into the engine: a strip closes the gap up to the foot of the glass. It wears what the dash board beside it wears. */
  cowl(s) {
    const { pos: P, nor: N, uv } = s; let like = -1; for (let i = 0; i < s.v; i++) { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; if (Math.abs(x) < 0.45 && y > 1.040 && y < 1.057 && z > 0.78 && z < 0.97 && N[i * 3 + 1] > 0.7) { like = i; break; } } if (like < 0 || !s.inn.length) return; const at = s.v;
    for (let k = 0; k < COWL.length; k++) { const x = COWL[k], z = 1.036 - 0.253 * x * x, end = Math.abs(x) > 0.6; for (const [q, y, d] of [[0, end ? 0.985 : 1.044, end ? 0.06 : 0.075], [1, 1.090, 0.002]]) { const i = at + k * 2 + q; P.set([x, y, z - d], i * 3); N.set([0, 0.846, -0.533], i * 3); uv[i * 2] = uv[like * 2]; uv[i * 2 + 1] = uv[like * 2 + 1]; } if (k) { const a = at + k * 2 - 2; s.inn.push(a, a + 1, a + 2, a + 1, a + 3, a + 2, a, a + 2, a + 1, a + 1, a + 2, a + 3); } } s.v += COWL.length * 2;
  }
  sticker(s) { const { pos: P, uv } = s, [U, V, W, H] = NOTE, e = 1.5 / 2048; for (let i = 0; i < s.v; i++) { const u = uv[i * 2], v = uv[i * 2 + 1]; if (u < U - e || u > U + W + e || v < V - e || v > V + H + e || P[i * 3 + 2] < 0.5 || P[i * 3 + 1] < 1.15) continue; P.set(CORNER[(v > V + H / 2 ? 2 : 0) + (u > U + W / 2 ? 1 : 0)], i * 3); } }
  mesh(s) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(s.pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(s.nor, 3)); g.setAttribute('uv', new THREE.BufferAttribute(s.uv, 2)); g.setIndex(new THREE.BufferAttribute(s.v < 65536 ? new Uint16Array(s.idx.subarray(0, s.i)) : s.idx.slice(0, s.i), 1)); s.idx = null;
    g.computeBoundingSphere(); if (s.i / 3 > 20000) g.boundingSphere.radius += 0.6; s.mesh = this.put(g, s.name, s.group, s.name);
  }
  put(geo, name, lamp, as) { const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ name })); m.name = `drive_${as}`; m.raycast = () => {}; m.userData.castShadow = as === 'wheel' || /paint/.test(name); m.castShadow = m.userData.castShadow; m.receiveShadow = true; if (lamp) m.userData.group = lamp; this.group.add(m); this.tris += geo.index.count / 3; return m; }
  /** A front wheel in the frame of its hub, and round: in the file its tyre is pressed flat on the floor (carfit_common.py, _band). Serves the rear one on the same side too. */
  round(node) {
    const sets = new Map(), rim = []; _inv.copy(node.matrixWorld).invert(); node.traverse((m) => { if (!isPart(m)) return; const name = nameOf(m), A = m.geometry.attributes, M = _m.multiplyMatrices(_inv, m.matrixWorld), P = new Float32Array(A.position.count * 3), N = new Float32Array(P.length); lay(numbers(A.position, 3), 0, M, P, false); lay(A.normal ? numbers(A.normal, 3) : N, 0, M, N, true); for (let i = 0; i < P.length; i += 3) { const r = Math.hypot(P[i + 1], P[i + 2]); if (r > 0.33 && P[i + 1] > 0) rim.push([Math.abs(P[i]), r]); }
      const I = m.geometry.index; (sets.get(name) ?? sets.set(name, []).get(name)).push({ P, N, U: A.uv ? numbers(A.uv, 2) : new Float32Array(A.position.count * 2), I: I ? I.array : Uint16Array.from({ length: A.position.count }, (_, k) => k), flip: M.determinant() < 0 }); });
    const radius = (x) => { let best = 1, r = ROUND; for (const [a, b] of rim) { const d = Math.abs(a - x); if (d < best) { best = d; r = b; } } return r; };
    return [...sets].map(([name, l]) => {
      const v = l.reduce((a, p) => a + p.P.length / 3, 0), pos = new Float32Array(v * 3), nor = new Float32Array(v * 3), uv = new Float32Array(v * 2), idx = []; let at = 0;
      for (const p of l) { for (let i = 0; i < p.P.length; i += 3) if (p.P[i + 1] < -FLAT + 0.0003 && Math.abs(p.P[i + 2]) < 0.12) { const x = p.P[i] / 1.049, r = radius(Math.abs(x)); p.P[i] = x; p.P[i + 1] = -Math.sqrt(Math.max(0.1, r * r - p.P[i + 2] ** 2)); } pos.set(p.P, at * 3); nor.set(p.N, at * 3); uv.set(p.U, at * 2); for (let i = 0; i < p.I.length; i += 3) { const [a, b, c] = p.flip ? [1, 0, 2] : [0, 1, 2]; idx.push(at + p.I[i + a], at + p.I[i + b], at + p.I[i + c]); } at += p.P.length / 3; }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(idx); g.computeBoundingSphere(); return [name, g];
    });
  }
  /** What a door, the wheel or a wiper does is written into the copy. frame: the inverse of where the car of the file stands. */
  follow(frame) {
    for (const p of this.parts) {
      const e = p.m.matrixWorld.elements, w = p.was.elements; let same = true; for (let i = 0; i < 16; i++) if (Math.abs(e[i] - w[i]) > 1e-6) { same = false; break; } if (same) continue; p.was.copy(p.m.matrixWorld); if (p.folds) this.turned = 20; _m.multiplyMatrices(frame, p.m.matrixWorld);
      lay(p.P, p.at, _m, p.s.pos, false); lay(p.N, p.at, _m, p.s.nor, true); const g = p.s.mesh?.geometry; if (!g) continue; for (const a of [g.attributes.position, g.attributes.normal]) { a.addUpdateRange(p.at * 3, p.n * 3); a.needsUpdate = true; a.onUploadCallback = cleared; }
    }
    if (this.turned > 0 && --this.turned === 0) { const on = this.seen; this.mirrors(false); for (const g of this.glass) this.bound(g.geometry); this.mirrors(!!on); }          // a mirror came to rest: the plane of its glass is measured anew
    for (const s of this.screens) { if (s.mesh.material !== s.of.material) s.mesh.material = s.of.material; } this.tone();
  }
  /** The car of the file went somewhere else as a whole: nothing changed in it. */
  moved() { for (const p of this.parts) p.was.copy(p.m.matrixWorld); }
  dispose() { this.mirrors(false); for (const q of this.inners) if (q.own) this.world?.materials?.drop?.(q.own); for (const m of [...this.group.children]) { if (m.geometry && !this.screens.some((s) => s.mesh === m)) m.geometry.dispose(); } }
}
function cleared() { this.clearUpdateRanges(); }

/** Soft shadow under the car: what the sky does not reach. */
function blob() {
  const c = document.createElement('canvas'); c.width = 64; c.height = 128; const x = c.getContext('2d'), d = x.createImageData(64, 128); for (let j = 0; j < 128; j++) for (let i = 0; i < 64; i++) { const u = Math.abs(i - 31.5) / 32, v = Math.abs(j - 63.5) / 64, f = smooth(1, 0.62, u) * smooth(1, 0.80, v); d.data[(j * 64 + i) * 4 + 3] = 255 * 0.78 * f; } x.putImageData(d, 0, 0);
  const t = new THREE.CanvasTexture(c), m = new THREE.Mesh(new THREE.PlaneGeometry(2.35, 5.3).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ name: 'drive_shade', map: t, transparent: true, depthWrite: false, color: 0x000000, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })); m.name = 'drive_shade'; m.userData.fx = true; m.raycast = () => {}; m.castShadow = m.receiveShadow = false; m.position.y = 0.03; return m;
}

// ================================================================ the ride
export class Drive {
  constructor(car) {
    const { sys, node } = car; this.car = car; this.sys = sys; this.root = node; this.group = new THREE.Group(); this.group.name = 'car_drive'; this.on = false; this.camera = 'seat'; this.keys = new Set(); this.hits = []; this.copy = null; this.shown = false; this.off = [];
    this.v = null; this.at = new THREE.Matrix4(); this.stood = 0; this.home = true; this.look = { yaw: 0, pitch: 0, idle: 9 }; this.lean = 0; this.back = { yaw: 0, far: 5.4 }; this.jolt = new THREE.Vector3(); this.ask = 0; this.opened = false; this.riders = []; this.aboard = new Set(); this.leave = 0; this.shut = 0; this.sound = {}; this.anchors = new Map(); this.cols = null; this.held = false; this.edge = new Set(); this.sig = 0; this.sigT = 0; this.told = false; this.head = new Head(); this.lane = new Lane(); this.park = null; this.guided = 2; this.push = 0; this.was = 0; this.byHand = false; this.nightT = 0; this.list = []; this.town = null; this.far = null; this.near = 0;
    this.state = { x: 0, z: 0, y: 0, yaw: 0, speed: 0, driving: false, camera: 'seat', node, group: this.group };
  }
  dispose() { this.release(); this.dash?.remove?.(); this.dash = null; this.copy?.dispose(); try { this.sys.world?.release?.(this.group); } catch { /* it goes anyway */ } this.group.removeFromParent(); this.far?.remove?.(); for (const s of Object.values(this.sound)) s?.stop?.(0.1); this.sound = {}; if (this.sys.car === this.state) this.sys.car = null; this.on = false; }
  /** Where a thing of the car is while it rolls (car.js asks for sounds and lamps). */
  anchor(n) { return this.anchors.get(n) ?? null; }
  get moving() { return this.on && !!this.v && !this.v.still; }

  // ---------------------------------------------------------------- once
  vehicle() {
    if (this.v) return this.v; const { sys } = this, roll = roads(() => !!sys.town);
    this.solids = new Solids(sys.physics, { skip: (r) => { let k = r._car; if (k === undefined) k = r._car = this.mine(r) ? 1 : 0; return k === 1 || r.held === true || this.aboard.has(r); }, ground: roll, loose: (r) => (r.mass > 0 && r.mass < 170 ? r.mass : 0) });
    this.v = new Vehicle({ ground: roll, near: (x, z, r, list) => { this.solids.near(x, this.v.y, z, r, list); sys.town?.solids?.(x, z, r, (o) => list.push(o)); } }); return this.v;
  }
  /** Also a box that panes.js made of a batch of the world: a batch is a drawing, and its glass box stands where the car stood when the house was made, unseen, in the way of the car that comes home. */
  mine(r) { return !!r.node && (r.node.isBatchedMesh === true || under(r.node, this.root) || (this.body?.includes(r.node) ?? false)); }
  /** The body of the car in the shell of the garage: only the car wears these materials. The batches of the world hang in the same group and wear them too: those are drawings of parts, not parts (they came along as a second set of doors, 21 m away). */
  shell() { const real = (n) => !n.isBatchedMesh && !n.isInstancedMesh && (!!n.hsRec || !this.sys.world?.adopt); let top = this.root; while (top.parent && !top.userData.room && !top.parent.isScene) top = top.parent; const l = []; top.traverse((n) => { if (isPart(n) && real(n) && /^cars_/.test(nameOf(n)) && !under(n, this.root)) l.push(n); }); return l; }
  /** The copy joins the scene while the car of the file is still there: its shaders are made while somebody sits down, and the car is never away for a picture. */
  show() {
    if (this.shown) return; this.shown = true; const { sys, root } = this; this.body = this.shell(); this.copy ??= new Copy(sys, root, this.body, this.group); this.copy.work(1e9); root.updateWorldMatrix(true, true); this.copy.follow(_inv.copy(root.matrixWorld).invert());
    sys.scene.add(this.group); this.placeIt(); this.pose(); this.group.updateMatrixWorld(true); try { sys.world?.adopt?.(this.group); } catch (e) { sys.report?.('car: light of the copy', e); } this.copy.join(sys); try { this.group.add((this.shade = blob())); } catch { this.shade = null; } this.since = sys.frame ?? 0;
    for (const n of ['eye_head', 'eye_dome', 'horn_at', 'motor_at', 'radio_at', 'cluster', 'screen', 'shifter']) { const o = this.car.p.get(n); if (!o) continue; const a = new THREE.Object3D(); a.name = `drive_${n}`; _m.multiplyMatrices(_inv.copy(root.matrixWorld).invert(), o.matrixWorld).decompose(a.position, a.quaternion, a.scale); this.group.add(a); this.anchors.set(n, a); }
    this.car.again?.();
  }
  /** From now on only the copy is drawn. */
  swap() { this.show(); if (this.alone) return; this.alone = true; const { sys, root } = this; for (const n of this.body) { n.visible = false; sys.world?.touch?.(n); } root.visible = false; sys.world?.touch?.(root); }
  /** The body starts where the car of the file stands. */
  placeIt() { const v = this.vehicle(), { root } = this; if (v.placed) return; v.placed = true; root.getWorldPosition(_a); _b.set(0, 0, 1).transformDirection(root.matrixWorld); v.place(_a.x, _a.z, Math.atan2(_b.x, _b.z)); if (_a.x > 15 && _a.x < 24 && _a.z < 0 && _a.z > -9) this.park = new Parking({ x: v.x, z: v.z, yaw: v.yaw }); }
  /** Colliders and joints of the car, once: they move with it as one. */
  own() {
    if (this.cols) return; const phys = this.sys.physics;             // on the ground of the house or on the fixed body of the room (crowd.js, image.js): all of them stand at the origin
    this.cols = []; for (const [h, r] of phys.recs) { if (r.kind !== 'static' && r.kind !== 'pick') continue; if (!this.mine(r)) continue; const c = phys.world.getCollider(h), b = c?.parent?.(); if (c && (!b || b.isFixed())) this.cols.push(c); } this.joints = phys.list.filter((j) => under(j.node, this.root));
  }

  // ---------------------------------------------------------------- getting in and out
  enter() {
    const { sys, car, root } = this, p = sys.player; this.show(); const { v } = this; this.on = true; this.leave = 0; car.always = true;             // also when the garage is out of sight
    root.updateWorldMatrix(true, true); this.gather(); this.own(); this.at.copy(root.matrixWorld);
    this.solids.forget(); p.enabled = false; p.frozen = true; this.look.yaw = turnTo(v.yaw + Math.PI, p.yaw); this.look.pitch = p.pitch; this.look.idle = 0; this.blend = 0; this.from = sys.camera.position.clone(); this.turnFrom = sys.camera.quaternion.clone(); this.camera = 'seat';
    this.head.rest(); this.lane.drop(); this.byHand = false; this.push = this.was = 0; this.keys.clear(); this.edge.clear(); this.free?.(); this.free = sys.input?.capture?.((e) => this.key(e)) ?? null; for (const k of ['KeyW', 'KeyS', 'KeyA', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']) if (sys.input?.down?.(k)) sys.input.fake?.(k, false);
    const onBlur = () => this.keys.clear(); globalThis.addEventListener?.('blur', onBlur); this.unblur = () => globalThis.removeEventListener?.('blur', onBlur);
    if (!this.told) { this.told = true; sys.ui?.note?.(this.within() ? OUT : HINT, 8); } sys.car = this.state; sys.town?.want?.(); this.report(); sys.events?.emit?.('drive', { on: true, node: root, x: v.x, z: v.z }); car.lone = 0;
  }
  /** Gives keys and view back. */
  release() {
    if (!this.on) return; const { sys } = this, p = sys.player; this.on = false; this.free?.(); this.free = null; this.unblur?.(); this.keys.clear(); if (sys.interact && Object.hasOwn(sys.interact, 'look')) delete sys.interact.look; if (p) { p.enabled = true; p.frozen = false; } this.state.driving = false; this.dirty = true; this.dash?.set?.(0); this.dim = false; this.expose(0); for (const k of ['tyres', 'wind']) { this.sound[k]?.stop?.(0.3); this.sound[k] = null; }
    sys.events?.emit?.('drive', { on: false, node: this.root, x: this.v?.x, z: this.v?.z });
  }
  key(e) {
    if (e.ctrlKey || e.altKey || e.metaKey || !KEYS.has(e.code)) return false; if (e.type === 'keyup') { this.keys.delete(e.code); return true; } if (!e.repeat && !this.keys.has(e.code)) this.edge.add(e.code); this.keys.add(e.code); return true;
  }
  /** E: the car stops, one gets out on the side that is free. */
  exit(dt) {
    const { sys, car, v } = this, p = sys.player, s = p.seats?.now; if (!s) { this.release(); return; } if (this.leave === 1) { if (v.still && this.home) { this.leave = 2; this.wait = 0; } return; }
    const me = p.seats.me; if (this.leave === 2) {
      let best = null; for (const [side, list] of [['fl', [[1.55, -0.15], [1.5, -0.45], [1.75, 0], [1.9, -0.5]]], ['fr', [[-1.55, -0.2], [-1.5, -0.5], [-1.8, -0.2]]], ['fl', [[1.3, -2.0], [1.4, -2.9], [0, -3.1]]]]) { for (const [x, z] of list) { _a.set(x, 0.1, z).applyMatrix4(this.at); const y = this.floor(_a.x, _a.z, _a.y); if (y === null || Math.abs(y - v.y) > 0.6 || !me.fits(_a.x, y, _a.z, me.tall, null)) continue; _b.set(side === 'fl' ? 0.7 : -0.7, 0.9, z < -1 ? -0.3 : z).applyMatrix4(this.at); if (z > -1 && this.wall(_b, _a.x, y + 0.9, _a.z)) continue; best = { side, x: _a.x, y, z: _a.z }; break; } if (best) break; }
      if (!best) { sys.ui?.note?.('No room to open the door', 2.4); this.leave = 0; return; } this.way = best; car.j['door_' + best.side]?.unlock?.(); car.j['door_' + best.side]?.target?.(best.side === 'fl' ? 44 : 36, { speed: 95 }); if (car.run) car.stop(); this.leave = 3; this.wait = 0.45; this.ground(best); return;
    }
    if ((this.wait -= dt) > 0) return; const w = this.way, S = p.seats; S.track(s, true); s.back = new THREE.Vector3(w.x, w.y, w.z); p.position.copy(s.back); p.eye.copy(sys.camera.position); _e.setFromQuaternion(sys.camera.quaternion); p.yaw = _e.y; p.pitch = _e.x; this.release(); this.leave = 0;
    S.wayOut = () => ({ x: w.x, y: w.y, z: w.z, low: false }); try { S.stand(_a.set(w.x - v.x, 0, w.z - v.z).normalize().clone(), true); } finally { delete S.wayOut; } this.shut = 1.5; if (this.auto) this.late = 9;               // the lamps that came on by themselves show the way to the door, then they go out
  }
  wall(from, x, y, z) { _c.set(x - from.x, y - from.y, z - from.z); const d = _c.length(); return !!this.sys.physics.raycast(from, _c.divideScalar(d), d, { filter: (r) => (r.kind === 'static' || r.kind === 'joint') && !this.mine(r) }); }
  /** Ground somebody can stand on: what the physics has, else what the car rolls on. */
  floor(x, z, y) { const h = this.sys.physics.raycast(_b.set(x, y + 0.7, z), _c.set(0, -1, 0), 1.9, { filter: (r) => (r.kind === 'static' || r.kind === 'joint') && !this.mine(r) }); if (h) return h.point.y; const o = {}; return this.v.world.ground(x, z, o) ? o.y : null; }
  /** The far streets have no floor of their own for feet: a plate under the place where one gets out, until the next ride. */
  ground(w) {
    const phys = this.sys.physics; if (this.plate) { try { phys.recs.delete(this.plate.handle); phys.world.removeCollider(this.plate, false); } catch { /* gone with the world */ } this.plate = null; }
    if (this.sys.physics.raycast(_b.set(w.x, w.y + 0.5, w.z), _c.set(0, -1, 0), 0.8, { filter: (r) => r.kind === 'static' })) return; const R = this.sys.RAPIER; if (!R) return; const c = phys.world.createCollider(R.ColliderDesc.cuboid(30, 0.1, 30).setTranslation(w.x, w.y - 0.1, w.z).setCollisionGroups(this.cols[0]?.collisionGroups?.() ?? 0xffffffff), phys.ground); const n = new THREE.Object3D(); n.name = 'car_plate'; n.visible = false; this.sys.scene.add(n); phys.rec?.(c, { kind: 'static', node: n, mat: 'stone', room: null, body: null }); this.plate = c;
  }

  // ---------------------------------------------------------------- what lies in the car
  gather() {
    const phys = this.sys.physics; this.riders = []; this.aboard.clear(); _inv.copy(this.root.matrixWorld).invert(); this.root.getWorldPosition(_a); _a.y += 0.9; for (const r of phys.near(_a, { x: 2.7, y: 1, z: 2.7 })) {
      if (r.kind !== 'prop' || !r.body || !r.node?.parent || r.held) continue; _b.copy(r.p1).applyMatrix4(_inv); if (Math.abs(_b.x) > 0.86 || _b.y < 0.2 || _b.y > 1.62 || _b.z < -2.3 || _b.z > 1.35) continue; _m.compose(r.p1, r.q1, ONE).premultiply(_inv); const o = { rec: r, node: r.node, p: new THREE.Vector3(), q: new THREE.Quaternion(), s: new THREE.Vector3(), front: _b.z > -0.45, was: r.node.visible }; _m.decompose(o.p, o.q, o.s); this.riders.push(o); this.aboard.add(r);
    }
  }
  /** While it rolls they are only drawn along; those behind the front seats are seen by nobody unless he turns round. */
  ride() {
    const turned = Math.abs(this.look.yaw) > 0.9; for (const o of this.riders) { const n = o.node, see = o.was && this.camera === 'seat' && (o.front || turned); if (n.visible !== see) { n.visible = see; this.sys.world?.touch?.(n); } if (!see || !n.parent) continue; _m.compose(o.p, o.q, ONE).premultiply(this.at); if (!n.parent.isScene) _m.premultiply(_n.copy(n.parent.matrixWorld).invert()); _m.decompose(n.position, n.quaternion, _a); n.updateMatrixWorld(true); this.sys.world?.touch?.(n); }
  }
  /** The car of the file comes after: colliders, joints, things in it. Now hand and foot find everything where one sees it. */
  settle() {
    const { root, sys } = this, phys = sys.physics, T = _n.copy(this.at).multiply(_inv.copy(root.matrixWorld).invert()).clone(); this.home = true; root.updateWorldMatrix(true, true); this.copy.follow(_inv.copy(root.matrixWorld).invert());
    _m.copy(this.at); if (!root.parent.isScene) _m.premultiply(_inv.copy(root.parent.matrixWorld).invert()); _m.decompose(root.position, root.quaternion, _a); root.updateMatrix(); root.updateMatrixWorld(true); sys.world?.touch?.(root); this.copy.moved();
    T.decompose(_a, _q, _b); const t = new THREE.Vector3(), q = new THREE.Quaternion(); for (const c of this.cols) { if (!c.isValid()) continue; const o = c.translation(), r = c.rotation(); t.set(o.x, o.y, o.z).applyMatrix4(T); q.set(r.x, r.y, r.z, r.w).premultiply(_q); c.setTranslationWrtParent(t); c.setRotationWrtParent(q); }
    for (const j of this.joints) {
      if (j.owner.body) { if (j.body) j.writeBody(true); continue; } j.initFrame(); if (j.rapier) { const w = _r.copy(j.Q).multiply(new THREE.Quaternion().setFromUnitVectors(RIGHT, j.axis)); j.rapier.setLocalFrame1(j.P, w); } if (j.body) j.writeBody(true); else { const f = j.follow; j.follow = true; j.moveColliders(); j.follow = f; }
    }
    for (const o of this.riders) { _m.compose(o.p, o.q, ONE).premultiply(this.at).decompose(t, q, _b); o.node.visible = o.was; phys.place(o.node, t, q); } sys.world?.touch?.(root); const s = sys.player?.seats; if (s?.now && under(s.now.node, root)) s.track(s.now, true);
  }

  // ---------------------------------------------------------------- every picture
  update(dt) {
    const { sys, car } = this, p = sys.player; if (!p || !sys.physics?.raycast) return; if (this.shut > 0 && (this.shut -= dt) <= 0) this.close(); if (this.late > 0 && (this.late -= dt) <= 0 && !this.on && this.auto) { this.auto = false; if (car.beam) this.lights(0); }
    if (!this.on) {
      const s = p.seats; if (s?.settled && p.seated && p.enabled !== false && sys.hs(p.seated).part === this.seatName() && under(p.seated, this.root) && !this.leave) { this.enter(); return; }
      if (!this.shown && p.seated && under(p.seated, this.root) && (!this.copy || this.copy.work(3))) this.show();
      if (this.shown) { this.root.updateWorldMatrix(true, true); this.copy.follow(_inv.copy(this.root.matrixWorld).invert()); if (this.v && this.dirty) { this.pose(); this.dirty = false; } } else if (this.near-- <= 0) { this.near = 20; const d = car.away(); if (d < 9) cabin.load(sys, this.root); if (d < 3.2 && !this.copy && (cabin.settled() || (this.waited = (this.waited ?? 0) + 1) > 20)) this.copy = new Copy(sys, this.root, this.shell(), this.group); } else if (this.copy && !this.copy.ready) this.copy.work(1.2); return;
    }
    if (!p.seats?.now || p.enabled) { if (!p.seats?.now) { this.release(); return; } p.enabled = false; }
    sys.interact?.registry?.stir?.(this.root); this.controls(dt); const { v } = this, c = this.want; v.step(Math.min(dt, 0.1) || 1e-4, c); this.bumps(); this.door(dt);
    if (!this.alone && (!v.still || (sys.frame ?? 0) - this.since > 12)) this.swap(); const still = v.still; if (!still) { this.stood = 0; this.home = false; } else if (!this.home && (this.stood += dt) > SETTLE) { this.pose(); this.settle(); }
    this.pose(); this.astern(dt); if (!this.home) this.ride(); const it = sys.interact; if (it) { if (!this.home || this.camera !== 'seat') { if (!Object.hasOwn(it, 'look')) it.look = () => { if (it.aim) it.aim.target = null; }; } else if (Object.hasOwn(it, 'look')) delete it.look; }
    this.root.updateWorldMatrix(true, true); this.copy.follow(_inv.copy(this.root.matrixWorld).invert()); this.view(dt); this.hear(dt); this.report(); this.glow(dt); if ((this.draw = (this.draw ?? 0) - dt) <= 0) { this.draw = 0.09; car.dial?.redraw?.(); if ((this.turn = ((this.turn ?? 0) + 1) % 4) === 0) car.screen?.redraw?.(); } if (this.leave) this.exit(dt);
  }
  seatName() { return 'seat_driver'; }
  /** In our garage, nose to the wall? */
  within() { const { v } = this; return !!v && v.x > 15 && v.x < 24 && v.z < 0 && v.z > -9 && Math.cos(v.yaw) < 0; }
  report() { const { state: s, v } = this; s.x = v.x; s.y = v.y; s.z = v.z; s.yaw = v.yaw; s.speed = v.u; s.driving = this.on; s.camera = this.camera; s.beam = this.car.beam === 2; }
  held_(...k) { const i = this.sys.input; for (const c of k) if (this.keys.has(c) || i?.down?.(c)) return 1; return 0; }
  hit(k) { return this.edge.has(k) || !!this.sys.input?.pressed?.(k); }

  controls(dt) {
    const { sys, car, v } = this, i = sys.input, m = i?.move ?? { x: 0, y: 0 }, c = (this.want ??= { drive: 0, steer: 0, hand: false, foot: 0 }); let go = this.keys.has('KeyW') + this.keys.has('ArrowUp') - this.keys.has('KeyS') - this.keys.has('ArrowDown') + m.y, side = this.keys.has('KeyA') + this.keys.has('ArrowLeft') - this.keys.has('KeyD') - this.keys.has('ArrowRight') - m.x;
    const pad = i?.pad; if (pad) { const a = pad.buttons?.[7]?.value ?? 0, b = pad.buttons?.[6]?.value ?? 0; if (a + b > 0.05) go = a - b; } go = clamp(go, -1, 1); side = clamp(side, -1, 1); if (Math.abs(go) < 0.12) go = 0; if (Math.abs(side) < 0.08) side = 0; const fresh = go > 0 && !(this.was > 0); this.push = go && go * this.was > 0 ? Math.min(1, this.push + dt * 1.1) : 0.42; this.was = go;          // a key is no pedal: the foot goes down within half a second
    if (this.hit('KeyE') && !this.leave) { this.leave = 1; } if (this.leave === 1 && go && !this.edge.has('KeyE') && this.edge.size) this.leave = 0; if (this.hit('KeyC')) { this.camera = this.camera === 'seat' ? 'behind' : 'seat'; this.look.yaw = this.look.pitch = 0; this.back.yaw = v.yaw; this.blend = 1; }
    if (this.hit('KeyL')) { this.lights(car.beam === 2 ? 0 : 2); this.auto = false; this.byHand = true; } else if (car.run && !this.byHand && !this.leave && (this.nightT -= dt) <= 0) { this.nightT = 2; const d = this.dark(); if (d && car.beam === 0) { this.lights(2); this.auto = true; } else if (!d && this.auto && car.beam === 2) { this.lights(0); this.auto = false; } } if (this.hit('KeyR')) this.back_(); if (this.hit('KeyG')) this.remote();
    const horn = this.held_('KeyH'); if (horn && !this.honk) { car.horn = true; car.hornT = 0; } else if (!horn && this.honk) car.horn = false; this.honk = !!horn;
    // the engine starts with the first foot on a pedal, belts and doors take care of themselves
    if (go && !car.run && !(car.crank > 0) && !this.leave) { car.crank = 0.55; play(sys, 'relay', this.anchor('motor_at'), 0.6); this.close(); if (this.dark() && car.beam === 0) { this.lights(2); this.auto = true; } this.call(); } if (go && car.run && v.still) this.close();
    const ready = car.run && !this.leave; c.drive = ready ? (Math.abs(go) === 1 ? go * this.push : go) : 0; c.steer = side; c.hand = !!this.held_('Space'); c.foot = this.leave ? 1 : 0; const P = this.park?.step(v, ready ? go : 0, side !== 0, fresh); c.most = P?.most ?? null; c.mostBack = P?.back ?? null; c.help = (ready && P?.help) || this.lane.step(dt, v, side !== 0 || c.hand); if (ready && P?.brake) { c.drive = 0; c.foot = P.brake; } this.tell(P); if (!car.run && !v.still) c.foot = 0.6; if (ready && this.stop(go)) { c.drive = 0; c.foot = 1; } this.edge.clear();
    car.want.brake = car.run && (v.brakes || c.hand || c.foot > 0.05 || (v.still && !go)) ? 1 : 0; const gear = !car.run ? 0 : v.gear < 0 ? 1 : 3; if (car.run && car.gear !== gear && (go || v.still)) { car.gear = gear; car.j.shifter?.target?.(-14 + 7 * gear, { speed: 60, force: 60 }); }
    // the wheel in the hands, and the indicators as a careful driver sets them
    const w = car.j.steering_wheel, deg = clamp(v.steer * DEG * RATIO, -428, 428); if (w && Math.abs((w.value ?? 0) - deg) > 0.05) w.set(deg); const s = Math.abs(v.u) < 9 && Math.abs(v.u) > 0.4 && Math.abs(v.steer) > 0.22 ? Math.sign(v.steer) * (v.u < 0 ? 1 : 1) : 0; if (s && v.u > 0) { this.sigT += dt; if (this.sigT > 0.35) this.sig = s; } else if (Math.abs(v.steer) < 0.05 || v.still) { this.sigT = 0; this.sig = 0; }
    const t = car.j.turn_signal; if (this.sig !== (this.sigWas ?? 0)) { this.sigWas = this.sig; car.stalk = this.sig; car.phase = 0; t?.set?.(clamp(this.sig * (t.max ?? 7), t.min ?? -7, t.max ?? 7)); car.stalk = this.sig; }
    // engine: speed from the wheels and the gear, load from the foot
    const k = Math.abs(v.u) / ROUND, gas = (v.gas ?? 0) * (0.25 + 0.75 * clamp(((c.most ?? 15.95) - v.u) / 4)), rpm = (g) => k * RATIOS[g] * 9.55; this.gear ??= 0; if (v.u < 0) this.gear = 0; else { if (this.gear < 5 && rpm(this.gear) > 1750 + 2000 * gas) this.gear++; if (this.gear > 0 && rpm(this.gear) < 1050 + 700 * gas) this.gear--; } const slip = (1 - smooth(1, 7, Math.abs(v.u))) * gas * 950; this.rpm = Math.max(730, rpm(this.gear) + slip); this.load = gas;
  }
  /** Coming home: what the car does by itself, once each time. */
  tell(P) {
    const p = this.park; if (!P || !p) return; if (!p.state && this.v.z > 9.5) this.guided = 0; const n = p.done ? 2 : p.state === 'in' && this.v.z > spotAhead(p) ? 1 : 0; if (n > (this.guided ?? 0)) { this.guided = n; this.sys.ui?.note?.(n === 1 ? 'Straight in: it rolls slowly and stops by itself' : 'Parked. E get out, S roll out again', 4); }
  }
  /** For car.js: what the engine does while somebody drives. */
  motor(dt) { const c = this.car; c.gas += (0.22 * smooth(0.5, 6, Math.abs(this.v.u)) + 0.78 * (this.load ?? 0) - c.gas) * Math.min(1, dt * 6); c.rpm += ((this.rpm ?? 730) - c.rpm) * Math.min(1, dt * 7); c.lone = 0; }
  /** From inside, with the doors shut, all of it is quieter. */
  get quiet() { return this.on && this.camera === 'seat' && !this.car.open ? 0.45 : 1; }
  lights(b) { const c = this.car; c.beam = b; c.j.headlights?.set?.(b * 35); c.beam = b; play(this.sys, 'knob_tick', this.anchor('cluster'), 0.3); }
  dark() { const m = minutes(this.sys); return m > 20.3 * 60 || m < 6 * 60; }
  /** The screens of a car are as bright as the day around it: dim at night, strong under the open sky, and the instruments light the dash board a little. */
  glow(dt) {
    const { car, v, sys } = this, m = minutes(sys), day = smooth(5.6 * 60, 7.6 * 60, m) * (1 - smooth(18.6 * 60, 20.6 * 60, m)), out = v.x < 15 || v.x > 24 ? 1 : smooth(-3.4, -0.4, v.z), goal = SCREEN.night + (SCREEN.room - SCREEN.night) * day * (1 - out) + (SCREEN.sky - SCREEN.night) * day * out; this.lum ??= goal; this.lum *= (goal / this.lum) ** Math.min(1, dt * 1.6); this.expose(this.camera === 'seat' ? day * (out * (DARKER.sky + DARKER.down * smooth(0.15, 0.5, -this.look.pitch)) + (1 - out) * DARKER.room) : 0);
    for (const s of [car.dial, car.screen]) if (s && Math.abs((s.lit ?? 0) - this.lum) > this.lum * 0.02) { s.lit = this.lum; s.level = this.lum; if (!s.matt) { s.matt = true; s.material?.color?.multiplyScalar?.(0.3); if (s.material) s.material.metalness = 1; const r = s.material?.userData?.u?.uHsOrm?.value; if (r) r.x = r.y = SCREEN.matt; } }
    const dim = car.run && day < 0.35; if (dim && !this.dash) { const n = new THREE.Object3D(); n.name = 'drive_dash'; n.position.set(0.24, 1.17, 0.30); this.group.add(n); this.dash = sys.lights?.small?.(n, { type: 'point', watts: DASH, kelvin: 7000, range: 1.1, level: 0 }) ?? null; } if (this.dash && this.dim !== dim) { this.dim = dim; this.dash.set?.(dim ? 1 : 0); }
  }
  /** Stops the picture is darker while one sits in there; everything else about the exposure stays as it is. */
  expose(ev) { const r = this.sys.render; if (!r?.setExposure || Math.abs(ev - (this.ev ?? 0)) < 0.004) return; const base = (r.parts?.post?.settings?.ev ?? 0) - (this.ev ?? 0); this.ev = ev; r.setExposure({ ev: base + ev }); }
  close() { const { car } = this; if (!car.j) return; for (const d of ['door_fl', 'door_fr', 'door_rl', 'door_rr', 'tailgate', 'hood']) { const j = car.j[d]; if (j && (j.open01 ?? 0) > 0.005) { if (!this.on && d !== 'door_fl' && d !== 'door_fr') continue; j.target?.(0, { speed: 110 }); } } }

  // ---------------------------------------------------------------- the garage door
  gate() {
    let d = null; try { d = gate.bigDoor?.(this.sys) ?? null; } catch { d = null; } if (d) return d; const o = [...(this.sys.byBehavior?.('garage_door') ?? [])].find((b) => b.role === 'door')?.opener; if (!o) return null;
    return { open: () => { if (!(o.moving && o.goal > 0) && o.open01 < 0.99) o.run(1); }, close: () => { if (o.open01 > 0.01) o.run(-1); }, get open01() { return o.open01; }, get moving() { return o.moving; }, get clear() { return Math.max(0, o.open01 * 2.39); } };
  }
  /** The remote on the sun visor: G, or a finger on its key. */
  remote() { const { sys } = this; if (!this.gate()) return; play(sys, 'button_down', this.anchor('screen') ?? this.car.at('visor_l'), 0.4, 1.4); sys.events?.emit?.('remote', { target: 'door_garage_big', from: this.root }); this.opened = false; }
  call() { const { v } = this, d = this.gate(); if (!d || d.open01 > 0.97) return; if (v.z < 0.5 && v.x > 15 && v.x < 24 && v.z > -9) { d.open(); this.opened = true; this.sys.ui?.note?.('The garage door opens', 2.4); } }
  door(dt) {
    if ((this.ask -= dt) > 0) return; this.ask = 0.2; const { v } = this, d = this.gate(); if (!d) return; const near = v.x > 13.5 && v.x < 25.5;
    if (near && v.z > 0.5 && v.z < 17 && v.u * Math.cos(v.yaw) < -0.6 && Math.abs(v.x - 19.6) < 3.4 + 0.25 * v.z && d.open01 < 0.97 && !(d.wants > 0)) { d.open(); this.opened = true; }                      // coming home
    else if (this.opened && (!near || v.z > 21) && d.open01 > 0.02) { d.close(); this.opened = false; }
  }
  /** Never through the door: the foot stays on the brake until it is high enough. */
  stop(go) {
    const { v } = this; if (v.x < 15.5 || v.x > 23.7 || v.z > 9 || v.z < -9) return false; const d = this.gate(); if (!d || d.clear > HIGH) return false; const q = v.corners(); let lo = Infinity, hi = -Infinity; for (let i = 1; i < 8; i += 2) { lo = Math.min(lo, q[i]); hi = Math.max(hi, q[i]); }
    const vz = v.u * Math.cos(v.yaw), wish = Math.abs(vz) > 0.15 ? Math.sign(vz) : Math.sign(go * Math.cos(v.yaw)), gap = hi < GATE_Z + 0.02 && wish > 0 ? GATE_Z - 0.06 - hi : lo > GATE_Z && wish < 0 ? lo - GATE_Z - 0.06 : null; if (gap === null) return false; if (gap < (vz * vz) / 9 + 0.32 && go) { d.open(); this.opened = true; return true; } return gap < (vz * vz) / 9 + 0.32;
  }

  /** Backwards: how far the next thing behind the car is (left, middle, right), for the screen in the middle, and the beeps every car has. */
  astern(dt) {
    const { v, sys, car } = this, on = car.run && car.gear === 1 && !this.leave; this.rear ??= [9, 9, 9]; if (!on) { this.rear.fill(9); return; } this.peep = Math.max(0, (this.peep ?? 0) - dt);
    if ((this.scanT = (this.scanT ?? 0) - dt) <= 0) { this.scanT = 0.12; _b.set(0, 0, -1).transformDirection(this.at); for (let i = 0; i < 3; i++) { _a.set(0.66 * (1 - i), 0.52, -2.36).applyMatrix4(this.at); const h = sys.physics.raycast(_a, _b, 2.4, { filter: (r) => r.kind !== 'pick' && r.kind !== 'player' && !this.mine(r) && !this.aboard.has(r) }); this.rear[i] = h ? h.distance : 9; } }
    const d = Math.min(...this.rear); if (d > 1.5 || v.still) return; if (this.peep <= 0) { this.peep = d < 0.32 ? 0.11 : 0.14 + d * 0.42; tone(sys, { at: this.anchor('radio_at') ?? this.group, freq: 1040, partials: [1, 0.15], db: 50, gain: 0.3, attack: 0.003, hold: d < 0.32 ? 0.1 : 0.07, decay: 0.03 }); }
  }

  // ---------------------------------------------------------------- bumps, light, sound
  bumps() {
    const { v, sys } = this; if (!v.hits.length) return; let most = 0, at = null; for (const h of v.hits) {
      const o = h.thing, r = o?.rec; if (h.speed > most && !(o?.m > 0 && o.m < 0.4)) { most = h.speed; at = h; }
      if (o?.m && r?.body) { const m = o.m, k = m < 40 ? 1.12 : 0.8; r.body.setLinvel({ x: h.vx * k, y: Math.min(3.2, 0.5 + Math.abs(h.speed) * (m < 8 ? 0.35 : 0.12)), z: h.vz * k }, true); r.body.setAngvel({ x: h.vz * 0.7, y: 0.5, z: -h.vx * 0.7 }, true); }
    }
    if (this.quietT > sys.time) return; this.quietT = sys.time + 0.14; if (most < 0.3) return; const k = clamp(most / 6), p = _a.set(at.x, v.y + 0.6, at.z).clone(); if (!at.end) { sys.audio?.impact?.(most > 2.5 ? 'metal_thin' : 'plastic', at.thing?.rec?.mat ?? 'wood', 8 + 60 * k, p); if (most > 1.2) sys.audio?.impact?.('wood', 'rubber', 20 + 80 * k, p); }
    this.jolt.set(at.nx * k * 0.09, -0.02 * k, at.nz * k * 0.09); sys.events?.emit?.('carbump', { node: this.root, speed: most, x: at.x, z: at.z, thing: at.thing?.rec?.node ?? null });
  }
  hear(dt) {
    const { sys, v, sound: s } = this, u = Math.abs(v.u), q = this.quiet, at = this.group, kind = v.wheels[0].kind, soft = kind === 'grass' || kind === 'gravel'; if (!sys.audio?.noise) return; if (u < 0.3) { for (const k of ['tyres', 'wind', 'squeal']) if (s[k]) { s[k].stop?.(0.4); s[k] = null; } return; }
    s.tyres ??= sys.audio.noise({ at, color: 'brown', db: 66, gain: 0, cut: 900 }) ?? null; s.wind ??= sys.audio.noise({ at: this.anchor('eye_dome') ?? at, color: 'pink', db: 58, gain: 0, cut: 700 }) ?? null; const set = (h, g, cut) => { if (!h) return; h.gain = g; if ('cut' in h) h.cut = cut; };
    set(s.tyres, q * (soft ? 0.55 : 0.4) * smooth(0, 13, u) * (kind === 'concrete' ? 1.15 : 1), soft ? 420 : 650 + 45 * u); set(s.wind, q * 0.6 * smooth(5, 17, u) ** 1.4, 500 + 40 * u); const sq = v.slip * (soft ? 0.3 : 1); if (sq > 0.15) { s.squeal ??= sys.audio.noise({ at, color: 'pink', db: 70, gain: 0, cut: soft ? 900 : 2600 }) ?? null; set(s.squeal, q * 0.6 * sq, soft ? 700 : 2400); } else if (s.squeal) { s.squeal.stop?.(0.2); s.squeal = null; }
  }

  // ---------------------------------------------------------------- where it is drawn, from where one looks
  pose() {
    const { v, group } = this; if (!v) return; const inside = this.on && this.camera === 'seat' && this.blend > 0.6; if (inside !== this.inside && this.copy?.ready) { this.inside = inside; for (const s of this.copy.sets.values()) if (OUTSIDE.test(s.key)) { s.mesh.visible = !inside; this.sys.world?.touch?.(s.mesh); } for (const w of this.copy.wheels) for (const m of w ?? []) { m.visible = !inside; this.sys.world?.touch?.(m); } this.copy.mirrors(inside); } _q.setFromAxisAngle(UP, v.yaw).multiply(_r.setFromAxisAngle(RIGHT, -v.pitch)); _q.multiply(_r.set(0, 0, Math.sin(v.roll / 2), Math.cos(v.roll / 2))); group.position.set(v.x, v.y, v.z); group.quaternion.copy(_q); this.at.compose(group.position, group.quaternion, ONE);
    for (let i = 0; i < 4; i++) { const w = v.wheels[i], h = HUBS[i]; _q.setFromAxisAngle(UP, w.turn).multiply(_r.setFromAxisAngle(RIGHT, w.spin)); for (const m of this.copy?.wheels[i] ?? []) { m.position.set(h[0], h[1] + clamp(w.drop, -0.09, 0.09), h[2]); m.quaternion.copy(_q); } } 
  }
  view(dt) {
    const { sys, v, look: l } = this, cam = sys.camera, p = sys.player, i = sys.input, k = 0.0021 * (p.sensitivity ?? 1), dx = i?.dx ?? 0, dy = i?.dy ?? 0; if (dx || dy) { l.yaw -= dx * k; l.pitch -= dy * k; l.idle = 0; } else l.idle += dt; const u = Math.abs(v.u);
    if (l.idle > 1.1 && u > 1.2) { const f = Math.exp(-dt * 2.2); l.yaw *= f; l.pitch = l.pitch * f; } l.yaw = this.camera === 'seat' ? clamp(l.yaw, -2.5, 2.5) : l.yaw; this.jolt.multiplyScalar(Math.exp(-dt * 7)); const j = this.jolt;
    if (this.camera === 'seat') {
      l.pitch = clamp(l.pitch, -1.2, 1.1); const into = clamp(v.steer * 0.42, -0.20, 0.20) * smooth(0.5, 3, u) * (v.u < 0 ? 0 : 1); this.lean += (into - this.lean) * (1 - Math.exp(-dt * 2.4)); const side = Math.sin(clamp(l.yaw, -1.57, 1.57)); const H = this.head; H.step(Math.min(dt, 0.1), v.still ? 0 : v.aside, v.still ? 0 : v.ahead); _a.copy(EYE); _a.x += 0.05 * side + H.x; _a.z += 0.02 + H.z; _a.applyMatrix4(this.at).add(_c.set(-j.x, -j.y, -j.z)); _e.set(v.pitch * 0.45 - 0.085 + l.pitch + H.nod, v.yaw + Math.PI + this.lean + l.yaw, v.roll * -0.35 + H.tilt); _q.setFromEuler(_e);
    } else {
      l.pitch = clamp(l.pitch, -0.9, 0.55); const goal = v.yaw, d = turnTo(this.back.yaw, goal); this.back.yaw += d * (1 - Math.exp(-dt * (0.6 + 3.2 * smooth(0, 5, u)))); const yaw = this.back.yaw + l.yaw, up = 0.20 - l.pitch, far = 5.7 + clamp(v.ahead * 0.10, -0.3, 0.45), B = this.back; B.y = B.y === undefined || Math.abs(B.y - v.y) > 1 || this.blend === 0 ? v.y : B.y + (v.y - B.y) * (1 - Math.exp(-dt * 5)); _b.set(v.x, B.y + 1.35, v.z); _c.set(-Math.sin(yaw) * Math.cos(up), Math.sin(up), -Math.cos(yaw) * Math.cos(up));
      // houses, trees and parked cars of the town are no bodies of the physics: reach() asks for them
      const see = { filter: (r) => (r.kind === 'static' || r.kind === 'joint') && !this.mine(r) }, L = this.list; L.length = 0; sys.town?.solids?.(v.x + _c.x * 3, v.z + _c.z * 3, 4.5, (o) => L.push(o)); let free = far + 0.3; for (const s of [0, -0.35, 0.35]) { _p.set(_b.x + Math.cos(yaw) * s, _b.y, _b.z - Math.sin(yaw) * s); const h = sys.physics.raycast(_p, _c, free, see); if (h) free = Math.min(free, h.distance); free = reach(L, _p.x, _p.y, _p.z, _c.x, _c.y, _c.z, free); } const max = Math.max(1.2, free - 0.3); this.back.far += (max - this.back.far) * (max < this.back.far ? 1 - Math.exp(-dt * 20) : 1 - Math.exp(-dt * 2)); _a.copy(_b).addScaledVector(_c, this.back.far); _a.y = Math.max(_a.y, B.y + 0.35); _a.add(_c.set(j.x, -j.y, j.z)); _m.lookAt(_a, _b.set(v.x + Math.sin(yaw) * 1.2, B.y + 1.15, v.z + Math.cos(yaw) * 1.2), UP); _q.setFromRotationMatrix(_m);
    }
    if (this.blend < 1) { this.blend = Math.min(1, this.blend + dt / 0.45); const f = smooth(0, 1, this.blend); _a.lerpVectors(this.from, _a, f); _q.copy(_r.copy(this.turnFrom).slerp(_q, f)); } cam.position.copy(_a); cam.quaternion.copy(_q); if (!cam.matrixAutoUpdate) cam.updateMatrix(); p.eye.copy(_a); _e.setFromQuaternion(_q); p.yaw = _e.y; p.pitch = _e.x; p.position.set(v.x, v.y + 0.02, v.z); p.velocity.set(0, 0, 0);
  }
  /** R: when one got stuck somewhere. */
  back_() { const { v, sys } = this; this.solids.forget(); v.place(HOME.x, HOME.z, HOME.yaw); this.stood = 0; this.home = false; this.leave = 0; this.look.yaw = this.look.pitch = 0; this.back.yaw = v.yaw; this.jolt.set(0, 0, 0); sys.ui?.note?.('Back in our driveway', 1.8); }
}
const spotAhead = (p) => p.spot.z + 2.5;
const turnTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));
