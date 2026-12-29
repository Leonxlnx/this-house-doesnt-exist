// Every pane in the house can break: windows, glazed doors, cabinet doors, shower glass, picture frames, mirrors, screens, oven windows, bulbs.
// When a room arrives its meshes of glass, mirror and screen materials are searched for thin flat pieces, so no asset has to know about this.
// An asset may say more: hs {"pane": "annealed" | "tempered" | "mirror" | "screen" | "bulb" | "none", "limit": <energy, see KINDS>}.
//
// Started by one line in physics/index.js. It listens to the contacts of physics (phys.tell), runs after every step and once per picture.
// API: sys.panes.units, .of(node), .strike(node or unit, {at, dir, severity}), .repair(unit), .repairAll(), .stats().
// Events: 'pane' {id, kind, state: 'cracked' | 'broken' | 'repaired', node, point, room}, and 'opening' like a window that was opened.
import * as THREE from 'three';
import { G, GROUPS, groups } from './groups.js';
import { hsOf, hullPart, isCol } from './shapes.js';
import { fracture, rng, runFor } from './fracture.js';
import { material } from './materials.js';
import { areaOf, centreOf, crackPattern, depthIn, hull2, prism, rectsAround, solid, tightBox } from './panes_pattern.js';
import { Cubes, Loose, Looks, Rest, geometryOf } from './panes_draw.js';

/**
 * limit: severity that breaks it, in joules of something as hard as steel: 0.5 m v2 x hardness^1.8 (materials.js `hard`). A mug of 350 g at 5 m/s
 * has 4.4, a baseball at 15 m/s 6.5, a book at 7 m/s 0.8, a pillow at 8 m/s 0.2. crack: share of the limit from which a crack stays. ref: thickness (m)
 * the limit is meant for. Patio doors are made of 3 mm tempered glass, that takes about four times as much as a window: a chair that is only tossed bounces off.
 */
const KINDS = {
  annealed: { limit: 4, crack: 0.6, style: 'shatter' }, picture: { limit: 1.2, crack: 0.55, style: 'shatter' }, mirror: { limit: 3.2, crack: 0.5, style: 'web' }, screen: { limit: 1.3, crack: 9, style: 'web' },
  tempered: { limit: 14, crack: 9, cubes: true, ref: 0.003 }, oven: { limit: 12, crack: 9, cubes: true, ref: 0.005 }, bulb: { limit: 0.45, crack: 9, shell: true }, shade: { limit: 1.5, crack: 9, shell: true },
};
const EXPONENT = 1.8, ARM = 1.0, HEAVY = 6;                        // hardness exponent, share of the arm behind a held thing (kg), contact mass never counts for more than this (kg)
/** Things whose physics material says too little about how they hit glass. */
const HARD = [[/baseball|golf|hockey|puck|marble|pebble|rock\b/i, 0.6], [/hammer|wrench|crowbar|chisel|screwdriver|\baxe/i, 1.45], [/knife|scissor|fork/i, 1.15]];
const NOT_GLASS = /liner|sweep|curtain|plastic|acrylic|_clear$|_ice\b|frost$|^fridge|water|liquid|shell_blocker|drink|bottle|vase|\bjar|spectacle|eyewear|lens$|ember|^default$/i;
const LAMP = /lamp|light|pendant|sconce|lantern|chandelier|globe|bulb/i;
const PITCH = 0.022, CUBES = 4400, CLUMPS = 70;                    // tempered glass: size of a tile of seven small pieces (m), most tiles, most real bodies
const MOST = 235, KEEP = 190, RATE = 6;                           // shards in the whole house while breaking, afterwards, new bodies per step
const SHEET = 0.003, THICK = 0.0042;                               // glass without modelled thickness; thinnest collider Rapier handles well
const TEETH = groups(G.STATIC, G.PROP | G.HELD | G.ASK), CHIP = 2.2e-4, SMALL = 6e-3;   // smaller than CHIP (m2): only dust. Smaller than SMALL: a box, and it does not push other pieces around
const FLAT = groups(G.SHARD, G.PROP | G.HELD | G.SHARD | G.PLAYER | G.ASK);        // lies flat on the floor: a door passes over it and does not jam
const SLIP = groups(G.SHARD, G.PROP | G.HELD | G.SHARD | G.STATIC | G.PLAYER | G.ASK), PRESSED = 9;      // jammed under a door for so many looks (4 steps each): it lets the door pass
const LIGHT = groups(G.SHARD, G.PROP | G.HELD | G.STATIC | G.JOINT | G.CONTROL | G.PLAYER | G.ASK);

const IDLE = globalThis.requestIdleCallback?.bind(globalThis);      // not in node and not in every browser

const _m = new THREE.Matrix4(), _n = new THREE.Matrix4(), _v = new THREE.Vector3(), _w = new THREE.Vector3(), _u = new THREE.Vector3(), _q = new THREE.Quaternion(), _k = new THREE.Quaternion(), _s = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1), UP = new THREE.Vector3(0, 1, 0);
const live = (b) => { try { return !!b && b.isValid(); } catch { return false; } };
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));

export function createPanes(sys, phys) {
  const panes = new Panes(sys, phys); sys.panes = phys.panes = panes;
  // physics is wrapped here, on the instance: nothing in index.js has to know about panes
  const own = (name, fn) => { const plain = phys[name].bind(phys); phys[name] = (...a) => fn(plain, ...a); }, safe = (what, fn) => { try { fn(); } catch (e) { phys.report(`panes: ${what}`, e); } };
  own('tell', (plain, r, o, J, c, speed) => { if (r.teeth) safe('teeth', () => panes.nudge(r.teeth, o, c, speed)); else if (panes.byRec.has(r)) safe('hit', () => panes.hit(r, o, c, speed)); if (r.piece?.frozen && !o.piece && (o.mass || o.joint)) panes.thaws.push(r); plain(r, o, J, c, speed); });
  // a splinter of a few grams chips no mug, however fast the two meet; one that lies on the floor counts as floor
  if (phys.onForce) own('onForce', (plain, e, h) => { const a = phys.recs.get(e.collider1()), b = phys.recs.get(e.collider2()), m = a?.piece ? b : b?.piece ? a : null, p = m === a ? b : a; if (!m?.breakable || p.piece.frozen || p.mass > m.mass * 0.15) { plain(e, h); return; } m.breakable = false; try { plain(e, h); } finally { m.breakable = true; } });
  own('fixed', (plain, h) => { plain(h); safe('step', () => panes.fixed(h ?? phys.h)); });
  own('update', (plain, dt, alpha) => { plain(dt, alpha); safe('update', () => panes.update(dt)); });
  own('dropProp', (plain, r) => { if (panes.byRec.has(r)) safe('thing', () => panes.gone(r)); plain(r); if (r.piece) safe('piece', () => panes.lost(r)); });
  if (phys.build) own('build', function* (plain, root, room) { yield* plain(root, room); safe('scan', () => panes.add(root, room ?? null)); }); else own('addTree', (plain, root, room) => { plain(root, room); safe('scan', () => panes.add(root, room ?? null)); });
  own('wakeAround', (plain, body, margin) => { const r = body?.userData; if (r?.bc) panes.thawNear(r.p1 ?? body.translation(), (r.radius ?? r.arm ?? 0.5) + (margin ?? 0.03) + 0.03); plain(body, margin); });
  own('adopt', (plain, node) => { const known = phys.byNode.has(node), r = plain(node); if (!known && r) safe('scan', () => panes.add(node, null)); return r; });
  own('removeRoom', (plain, room) => { safe('unload', () => panes.unload(room)); panes.leaving = room ?? null; try { plain(room); } finally { panes.leaving = null; } safe('moved out', () => panes.rehome(room)); });
  sys.events?.on?.('footstep', (e) => safe('footstep', () => panes.step(e))); return panes;
}

export class Panes {
  constructor(sys, phys) {
    this.sys = sys; this.phys = phys; this.looks = new Looks(sys); this.units = new Set(); this.byRec = new Map(); this.covers = new Map(); this.memory = new Map();
    this.scans = []; this.work = []; this.todo = []; this.late = []; this.grace = []; this.thaws = []; this.waits = []; this.rehearsed = new Set(); this.running = new Set(); this.breaks = new Set(); this.awake = new Set(); this.pieces = new Set(); this.heaps = new Set(); this.count = 0; this.seed = 7; this.warmed = false; this.leaving = null; this.after = []; this.slack = 3; this.frames = 0; this.cost = 0;
  }
  stats() { return { units: this.units.size, waiting: this.scans.length, broken: [...this.units].filter((u) => u.sheets.some((s) => s.state === 2)).length, pieces: this.pieces.size, awake: this.awake.size, breaks: this.breaks.size, cubes: [...this.heaps].reduce((n, h) => n + h.cubes.n, 0) }; }
  of(node) { const out = []; node?.traverse((n) => { for (const u of this.units) if (u.mesh === n) out.push(u); }); return out; }

  // ================================================================ finding the panes
  add(root, room) { this.later(this.scan(root, room), room); }
  later(work, room, way = null) { work.room = room; work.way = way; this.scans.push(work); }
  /** Everything that waits, now: tests, or somebody who throws at once. */
  finish() { while (this.scans.length) runFor(this.scans.shift(), 1e9); }
  search(ms) { const x = runFor(this.scans[0], ms); if (x.done) this.scans.shift(); }
  /** While somebody walks around it goes on between two pictures, when the browser has nothing else to do: it took 1.6 ms of every picture for minutes, and a single step of it 20 ms and more the first time. Without a pause for a quarter of a second it gets a little anyway. */
  between() {
    if (this.asked) return; this.asked = true;
    IDLE((d) => { this.asked = false; if (!this.scans.length) return; const w = this.scans[0]; try { this.search(d.didTimeout ? 1.5 : Math.min(8, Math.max(0.3, d.timeRemaining() - 2))); } catch (e) { this.scans = this.scans.filter((x) => x !== w); this.phys.report('panes: scan', e); } if (this.scans.length) this.between(); }, { timeout: 250 });
  }

  *scan(root, room) {
    const meshes = []; root.updateWorldMatrix(true, true); root.traverse((n) => { if (n.isMesh && !n.isBatchedMesh && !n.isInstancedMesh /* what only draws has no pane: a batch of car glass stood as a box in the garage */ && !isCol(n) && !n.userData.pane && n.geometry?.attributes?.position) { const t = this.typeOf(n); if (t) meshes.push([n, t]); } }); yield;
    if (!meshes.length) return; if (!this.warmed) this.warm(meshes.find(([, t]) => t.type === 'glass')?.[0]);
    const statics = []; for (const r of new Set(this.phys.recs.values())) if (r.kind === 'static' && r.room === room && !r.teeth) for (const c of r.colliders ?? []) statics.push([c, r]); yield;
    for (const [mesh, t] of meshes) {
      for (const u of this.units) if (u.mesh === mesh) this.dismiss(u);                       // searched before: it was away, or fell apart and was put back
      let found = []; try { found = yield* this.sheetsOf(mesh, t); } catch (e) { this.phys.report(`panes of ${mesh.name}`, e); }
      let i = 0; for (const u of found) { u.id = `${room ?? ''}/${pathOf(mesh)}#${i++}`; u.room = room; yield* this.cover(u, statics); this.units.add(u); const m = this.memory.get(u.id); if (m) this.recall(u, m); yield; }
    }
    for (const u of this.units) { const way = u.K.cubes ? 'cubes' : u.K.shell ? 'shell' : 'flat'; if (u.room !== room || this.rehearsed.has(way) || u.sheets[0].state) continue; this.rehearsed.add(way); this.later(this.rehearse(u), room, way); }
  }
  /** Breaks a pane of each kind once for nothing while the house is loading: the first time JavaScript runs this code it takes five times as long. */
  *rehearse(u) {
    const cut = yield* this.cutSheet(u, { sheet: u.sheets[0], mode: 'break', power: 2 }, { x: 0, y: 0, hole: 0.04, sign: 1, speed: 8, sev: u.limit * 2, trial: true }), from = cut?.lumps ?? cut, face = u.face; let n = 0;
    if (from?.loose) {                                                // each piece is let go and taken back within one slice: nobody sees it, nothing touches it
      const b = { u, sheet: u.sheets[0], mode: 'break', job: { x: 0, y: 0, sign: 1, speed: 8, hole: 0.04, all: true, at: u.centre.clone() }, pieces: from.pieces, loose: from.loose, size: from.size, looks: from.looks, rest: from.rest, left: 1 };
      for (let i = 0; i < from.pieces.length && n < 60; i++) { if (!from.pieces[i].stored) continue; const born = this.count; u.face = face ?? 1; this.letGo(b, i); u.face = face; for (const r of this.pieces) if (r.piece.b === b && r.piece.born > born) this.phys.forget(r); if (++n % 2 === 0) yield; }
    }
    cut?.rest?.dispose(); cut?.loose?.dispose(); cut?.cubes?.dispose(); cut?.lumps?.loose.dispose();
  }
  /** Is this mesh glass, and which? {type: 'glass' | 'mirror' | 'screen' | 'emissive', name, pane, limit} or null. */
  typeOf(mesh) {
    const m = [].concat(mesh.material)[0], M = this.sys.world?.materials, name = mesh.hsRec?.name ?? m?.userData?.hs?.name ?? (m?.name ?? '').replace(/\.\d{3}$/, ''); let hs = null; for (let n = mesh, i = 0; n && i < 5; n = n.parent, i++) { const h = hsOf(n); if (h.pane) { hs = h; break; } if (h.joint || h.prop) break; }
    if (hs?.pane === 'none') return null; const type = mesh.hsRec?.type ?? (M && M.has(name) ? M.typeOf(name) : /mirror/i.test(name) ? 'mirror' : /screen|display/i.test(name) ? 'screen' : /bulb/i.test(name) ? 'emissive' : /glass/i.test(name) && !/edge|black/i.test(name) ? 'glass' : null);
    if (hs) return { type: type ?? 'glass', name, pane: hs.pane, limit: hs.limit }; if (NOT_GLASS.test(name)) return null;
    if (type === 'emissive') return /bulb/i.test(name) || /^bulb/i.test(mesh.name) ? { type, name } : null; return type === 'glass' || type === 'mirror' || type === 'screen' ? { type, name } : null;
  }
  kindOf(mesh, t) {
    if (KINDS[t.pane]) return t.pane; if (t.type === 'mirror' || t.type === 'screen') return t.type; let names = t.name, prop = false; for (let n = mesh, i = 0; n && i < 6 && !n.isScene; n = n.parent, i++) { if (n.userData?.room) break; const h = hsOf(n); names += ` ${n.name} ${n.userData?.asset ?? ''} ${n.userData?.id ?? ''} ${h.part ?? ''}`; if (h.prop) prop = true; }
    if (/oven|\brange|microwave|mw_door|toaster/i.test(names)) return 'oven'; if (/patio|slider|shower|bath_fixtures|fireplace|fire_glass|\bcar\b|\bcar_|truck|suv\b|sedan|hatchback|van_/i.test(names)) return 'tempered'; if (prop && /photo|picture|poster|print|frame|clock/i.test(names)) return 'picture'; return 'annealed';
  }

  /** The flat sheets of a mesh, grouped to panes: a double glazed window is one mesh with four faces per light. Lengths in metres in the frame of the mesh without its scale. */
  *sheetsOf(mesh, t) {
    const g = mesh.geometry, P = g.attributes.position, ix = g.index, count = ix ? ix.count : P.count, at = (i) => (ix ? ix.getX(i) : i), kind = this.kindOf(mesh, t); if (P.count > 60000) return [];
    const pose = new THREE.Matrix4(), S = new THREE.Matrix4(); mesh.matrixWorld.decompose(_v, _q, _s); pose.compose(_v, _q, ONE); S.copy(pose).invert().multiply(mesh.matrixWorld); const X = new Float32Array(P.count * 3);
    const key = new Map(), weld = new Int32Array(P.count), par = [], find = (a) => { while (par[a] !== a) a = par[a] = par[par[a]]; return a; };
    for (let i = 0; i < P.count; i++) { _v.fromBufferAttribute(P, i).applyMatrix4(S); X.set([_v.x, _v.y, _v.z], i * 3); const k = `${Math.round(_v.x * 5e3)},${Math.round(_v.y * 5e3)},${Math.round(_v.z * 5e3)}`; let j = key.get(k); if (j === undefined) { j = par.length; par.push(j); key.set(k, j); } weld[i] = j; if (i % 1000 === 999) yield; }
    for (let i = 0; i < count; i += 3) { const a = find(weld[at(i)]); par[find(weld[at(i + 1)])] = a; par[find(weld[at(i + 2)])] = find(a); }
    const comps = new Map(); for (let i = 0; i < count; i += 3) { const r = find(weld[at(i)]); let c = comps.get(r); if (!c) comps.set(r, (c = { tris: [] })); c.tris.push(i); } yield;
    const v = (i, o) => o.fromArray(X, at(i) * 3), flats = [], shells = [], a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), up = _u.copy(UP).applyQuaternion(_q.clone().invert()).clone(), size = new THREE.Box3();
    const normalOf = (i) => { v(i, a); v(i + 1, b); v(i + 2, c); return new THREE.Vector3().crossVectors(b.sub(a), c.sub(a)); };
    const flat = (tris, n) => {                                     // one component or one side of it
      let lo = Infinity, hi = -Infinity; const y = up.clone().addScaledVector(n, -up.dot(n)); if (y.lengthSq() < 0.05) { y.set(Math.abs(n.x) < 0.7 ? 1 : 0, 0, Math.abs(n.x) < 0.7 ? 0 : 1); y.addScaledVector(n, -y.dot(n)); } y.normalize(); const x = new THREE.Vector3().crossVectors(y, n), pts = [];
      for (const i of tris) for (let k = 0; k < 3; k++) { v(i + k, a); const d = a.dot(n); lo = Math.min(lo, d); hi = Math.max(hi, d); pts.push({ x: a.dot(x), y: a.dot(y) }); }
      if (hi - lo > 0.012) return null; const H = hull2(pts, 14); if (H.length < 3) return null; const bb = boxOf(H); return { tris, n, x, y, lo, hi, H, bb, w: bb.x1 - bb.x0, h: bb.y1 - bb.y0 };
    };
    let done = 0; for (const k of comps.values()) {
      let best = 0, n = null, total = 0; for (const i of k.tris) { const m = normalOf(i), l = m.length(); total += l; if (l > best) { best = l; n = m.divideScalar(l); } } if (!n) continue; if (++done % 40 === 0) yield;
      const f = KINDS[kind].shell ? null : flat(k.tris, n); if (f) { if (Math.min(f.w, f.h) >= (t.type === 'screen' || t.pane ? 0.025 : 0.06) && Math.max(f.w, f.h) >= 0.08) flats.push(f); continue; }
      size.makeEmpty(); for (const i of k.tris) for (let j = 0; j < 3; j++) size.expandByPoint(v(i + j, a)); const e = size.getSize(b), most = Math.max(e.x, e.y, e.z); if (most < 0.03 || most > 0.7) continue;
      // the four sides of a square lantern hang together; each is a pane of its own
      const sides = []; let covered = 0; if (k.tris.length <= 48 && t.type === 'glass') for (const i of k.tris) { const m = normalOf(i), l = m.length(); if (l < 1e-9) continue; m.divideScalar(l); const d = v(i, a).dot(m); let s = sides.find((q) => q.n.dot(m) > 0.999 && Math.abs(q.d - d) < 0.002); if (!s) sides.push((s = { n: m, d, tris: [] })); s.tris.push(i); s.l = (s.l ?? 0) + l; }
      const good = sides.map((s) => [flat(s.tris, s.n), s.l]).filter(([q]) => q && Math.min(q.w, q.h) >= 0.05); for (const [, l] of good) covered += l; if (covered > total * 0.7) { for (const [q] of good) flats.push(q); continue; }
      let names = ''; for (let o = mesh, i = 0; o && i < 5 && !o.isScene; o = o.parent, i++) names += ` ${o.name} ${o.userData?.asset ?? ''}`; if (t.type === 'emissive' || t.pane === 'bulb' || (t.type === 'glass' && LAMP.test(names))) shells.push({ tris: k.tris, box: size.clone(), bulb: t.type === 'emissive' || t.pane === 'bulb' });
    }
    yield; const units = [];
    for (const f of flats) {                                        // parallel, on top of each other, less than 45 mm apart: one pane
      let u = units.find((q) => Math.abs(q.n.dot(f.n)) > 0.998 && near(q, f)); if (!u) { u = { n: f.n, x: f.x, y: f.y, H: f.H, bb: f.bb, faces: [] }; units.push(u); }
      const s = Math.sign(u.n.dot(f.n)); u.faces.push({ tris: f.tris, lo: s > 0 ? f.lo : -f.hi, hi: s > 0 ? f.hi : -f.lo });
    }
    const out = []; for (const u of units) {
      u.faces.sort((p, q) => p.lo - q.lo); const sheets = []; for (const f of u.faces) { const s = sheets[sheets.length - 1]; if (s && f.hi - s.lo < 0.009) { s.hi = Math.max(s.hi, f.hi); s.tris.push(...f.tris); } else sheets.push({ lo: f.lo, hi: f.hi, tris: [...f.tris] }); }
      const mid = (sheets[0].lo + sheets[sheets.length - 1].hi) / 2, o = centreOf(u.H), frame = new THREE.Matrix4().makeBasis(u.x, u.y, u.n).setPosition(_v.copy(u.x).multiplyScalar(o.x).addScaledVector(u.y, o.y).addScaledVector(u.n, mid));
      const outline = u.H.map((p) => ({ x: p.x - o.x, y: p.y - o.y })), area = areaOf(outline); if (area < 0.0015) continue;
      out.push(this.unit(mesh, t, kind, S.clone().invert().multiply(frame), outline, area, sheets.map((s) => ({ z: (s.lo + s.hi) / 2 - mid, t: s.hi - s.lo > 0.0008 ? s.hi - s.lo : t.type === 'screen' ? 0.0008 : SHEET, tris: s.tris, state: 0, rest: null }))));
    }
    for (const s of shells) {
      const c0 = s.box.getCenter(new THREE.Vector3()), e = s.box.getSize(new THREE.Vector3()), r = Math.max(e.x, e.y, e.z) / 2, frame = new THREE.Matrix4().makeTranslation(c0.x, c0.y, c0.z); out.push(this.unit(mesh, t, s.bulb ? 'bulb' : 'shade', S.clone().invert().multiply(frame), [{ x: -r, y: -r }, { x: r, y: -r }, { x: r, y: r }, { x: -r, y: r }], 4 * r * r, [{ z: 0, t: 0.0015, tris: s.tris, state: 0, rest: null }]));
    }
    return out;
  }
  unit(mesh, t, kind, toMesh, outline, area, sheets) {
    const K = KINDS[kind], r = rng(Math.round(area * 1e5) + mesh.id * 7 + sheets[0].tris[0])(), thick = K.shell || kind === 'screen' || kind === 'picture' ? 1 : clamp((sheets[0].t / (K.ref ?? 0.003)) ** 1.5, 0.6, 2.5);
    return { mesh, kind, K, glass: t.type, toMesh, outline, area, sheets, limit: (t.limit ?? K.limit * thick) * (0.87 + 0.26 * r), bb: boxOf(outline), radius: Math.max(...outline.map((p) => Math.hypot(p.x, p.y))), rec: null, cover: null, through: false, clear: [0.004, 0.004], plan: null, whole: mesh.geometry, id: '', room: null, marker: null, world: new THREE.Matrix4(), inverse: new THREE.Matrix4(), tick: -1, centre: new THREE.Vector3() };
  }
  /** Pose of the pane now (x right, y up, z = n), and its inverse. */
  pose(u) { if (u.tick !== this.phys.stepCount) { u.tick = this.phys.stepCount; u.world.multiplyMatrices(u.mesh.matrixWorld, u.toMesh); u.inverse.copy(u.world).invert(); u.centre.setFromMatrixPosition(u.world); } return u; }

  /** Which collider stands for this pane, and can something fly through once the glass is gone? */
  *cover(u, statics) {
    const own = this.phys.recOf(u.mesh); this.pose(u); let best = null, gap = 0.045, small = Infinity, n = 0;
    const list = own ? (own.colliders ?? []).map((c) => [c, own]) : statics;
    for (const [c, r] of list) { if (!c.isValid()) continue; if (++n % 60 === 0) yield; const p = c.projectPoint(u.centre, true); if (!p) continue; const d = Math.hypot(p.point.x - u.centre.x, p.point.y - u.centre.y, p.point.z - u.centre.z), h = c.shape?.halfExtents, vol = h ? h.x * h.y * h.z : 1e3; if (d < gap - 0.002 || (d < gap + 0.002 && vol < small)) { gap = Math.min(gap, d); small = vol; best = [c, r]; } }
    if (own?.mass && own.body) { this.attach(u, own); u.clear = [0.02, 0.02]; return; }
    if (!best) {                                                    // glass without any collider: it gets one, as large as itself
      if (own) { this.attach(u, own); return; } if (u.glass === 'screen') return; if (u.K.shell) { this.ball(u); return; } const b = u.bb; _m.copy(u.world); _q.setFromRotationMatrix(_m); _v.set((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2, 0).applyMatrix4(_m); const R = this.phys.R, r = { kind: 'static', node: u.mesh, mat: 'glass', room: u.room, body: null };
      const c = this.phys.world.createCollider(this.phys.desc([{ shape: new R.Cuboid((b.x1 - b.x0) / 2, (b.y1 - b.y0) / 2, 0.004), pos: { x: 0, y: 0, z: 0 }, rot: { x: 0, y: 0, z: 0, w: 1 } }], 'glass', {}, GROUPS.static).setTranslation(_v.x, _v.y, _v.z).setRotation(_q).setDensity(0), this.phys.ground); this.phys.rec(c, r); best = [c, r];
    }
    const [col, rec] = best; this.attach(u, rec); const h = col.shape?.halfExtents; if (!h) return;
    let cov = this.covers.get(col.handle); if (!cov) { const pw = col.translationWrtParent?.() ?? col.translation(), rw = col.rotationWrtParent?.() ?? col.rotation(); cov = { rec, col, half: [h.x, h.y, h.z], pos: new THREE.Vector3(pw.x, pw.y, pw.z), rot: new THREE.Quaternion(rw.x, rw.y, rw.z, rw.w), body: live(col.parent?.()) && rec.body ? rec.body : null, groups: col.collisionGroups(), holes: new Map(), made: [col], handle: col.handle }; this.covers.set(col.handle, cov); }
    // the pane in the frame of the collider: which side is the thin one?
    const cw = cov.made[0].translation(), cr = cov.made[0].rotation(); _n.compose(_v.set(cw.x, cw.y, cw.z), _q.set(cr.x, cr.y, cr.z, cr.w), ONE).invert().multiply(u.world); const e = _n.elements, z = [e[8], e[9], e[10]], k = z.reduce((q, x, i) => (Math.abs(x) > Math.abs(z[q]) ? i : q), 0);
    const mid = [e[12], e[13], e[14]][k] * Math.sign(z[k]); u.clear = [Math.max(0.002, cov.half[k] + mid), Math.max(0.002, cov.half[k] - mid)];                  // from the glass to the back and the front of its frame
    if (Math.abs(z[k]) < 0.999 || rec.joint?.mode === 'control') return; const [i, j] = [0, 1, 2].filter((x) => x !== k), rect = { x0: Infinity, x1: -Infinity, y0: Infinity, y1: -Infinity };
    for (const p of u.outline) { _v.set(p.x, p.y, 0).applyMatrix4(_n); const a = _v.getComponent(i), b = _v.getComponent(j); rect.x0 = Math.min(rect.x0, a); rect.x1 = Math.max(rect.x1, a); rect.y0 = Math.min(rect.y0, b); rect.y1 = Math.max(rect.y1, b); }
    u.cover = cov; u.hole = { rect, i, j, k }; u.through = (u.kind === 'annealed' || u.kind === 'tempered') && cov.half[k] < (/(^|\/)(win|door)_/.test(pathOf(u.mesh)) ? 0.14 : 0.055);      // the frame of a front door is deep, the back of a cabinet is no hole
  }
  /** A bulb or a glass shade that hangs free: a small ball, so that something thrown at it meets it. */
  ball(u) { const R = this.phys.R, c = this.phys.world.createCollider(this.phys.desc([{ shape: new R.Ball(Math.max(0.02, u.radius * 0.66)), pos: { x: 0, y: 0, z: 0 }, rot: { x: 0, y: 0, z: 0, w: 1 } }], 'glass', {}, GROUPS.static).setTranslation(u.centre.x, u.centre.y, u.centre.z).setDensity(0), this.phys.ground), r = { kind: 'static', node: u.mesh, mat: 'glass', room: u.room, body: null }; this.phys.rec(c, r); u.ball = c; this.attach(u, r); }
  attach(u, rec) { u.rec = rec; let s = this.byRec.get(rec); if (!s) this.byRec.set(rec, (s = new Set())); s.add(u); }

  // ================================================================ hits
  hardOf(o) { if (typeof o.hs?.hard === 'number') return o.hs.hard; const name = `${o.node?.name ?? ''} ${o.node?.userData?.asset ?? ''} ${o.node?.userData?.id ?? ''}`; for (const [re, h] of HARD) if (o.mass && re.test(name)) return h; return material(o.mat).hard; }
  /** Severity of a meeting: how much of the energy can work on the glass. */
  severity(r, o, speed) {
    const of = (x) => (x.mass && x.body ? x.mass + (x.held ? ARM : 0) : Infinity), a = of(r), b = of(o); if (a === Infinity && b === Infinity) return 0;
    return 0.5 * Math.min(HEAVY, a === Infinity ? b : b === Infinity ? a : (a * b) / (a + b)) * speed * speed * this.hardOf(o) ** EXPONENT;
  }
  /** Called while Rapier hands out the contacts of a step: decide now (the thing still knows how fast it was), change the world after the step. */
  hit(r, o, c, speed) {
    const units = this.byRec.get(r); if (!units || (o.piece && o.mass < 0.05)) return; const sev = this.severity(r, o, speed); if (sev < 0.02) return;
    const prop = !!(r.mass && r.body); let best = null, score = -Infinity, late = null;
    for (const u of units) {
      if (!u.sheets.some((s) => s.state < 2)) { if (u.fell === this.phys.stepCount) { _v.copy(c.point).applyMatrix4(this.pose(u).inverse); if (u.K.shell || depthIn(u.outline, _v.x, _v.y) > (o.radius ?? 0) * 0.35) late = u; } continue; } this.pose(u); _v.copy(c.point).applyMatrix4(u.inverse); if (u.K.shell) { const far = _v.length() - u.radius * 0.75; if ((prop || far < 0.2) && -far > score) { score = -far; best = { u, d: 1, far, x: _v.x, y: _v.y, z: _v.z }; } continue; } const d = depthIn(u.outline, _v.x, _v.y); if (!prop && (d < -0.035 || Math.abs(_v.z) > 0.12)) continue; const s = (prop ? 0 : Math.min(d, 0.02)) - Math.abs(_v.z); if (s > score) { score = s; best = { u, d, x: _v.x, y: _v.y, z: _v.z }; }
    }
    if (!best) { if (late) this.passOn(late, o, 0.2, speed); return; } const { u } = best; const force = sev * (best.far > 0.05 ? 0.5 : best.d < 0.012 ? (prop ? 0.75 : 0.55) : 1);                     // near the edge the frame takes a part; so does the shade around a bulb
    // direction of travel of what hit, seen from the pane
    const lv = o.lv ?? r.lv; _w.set(0, 0, 0); if (o.body && o.lv) _w.copy(o.lv); if (r.lv && r.body) _w.sub(r.lv); if (_w.lengthSq() < 1e-4 && lv) _w.copy(lv); _w.transformDirection(u.inverse); const sign = Math.abs(_w.z) > 0.05 ? Math.sign(_w.z) : -Math.sign(best.z || 1);
    if (o.body && o.p1 && o.radius < 0.22) { const m = this.aim(u, o); if (m) { best.x = m.x; best.y = m.y; } }
    const plan = this.judge(u, force, sign); if (!plan.length) { if (u.K.cubes && force > u.limit * 0.4) { u.fresh ??= u.limit; u.limit = Math.max(u.limit * 0.9, u.fresh * 0.5); }      /* tempered glass shows nothing, but every hard hit scratches it */ if (sev > 0.06) this.sound('impact', 'glass', o.mat, 0.25 * Math.sqrt(sev), c.point); return; }
    const all = u.sheets.every((s) => s.state === 2 || plan.some((p) => p.sheet === s && p.mode === 'break')), job = { u, plan, x: clamp(best.x, u.bb.x0, u.bb.x1), y: clamp(best.y, u.bb.y0, u.bb.y1), sign, speed, sev: force, hole: Math.min(0.12, (o.radius ?? 0.05) * 0.6), all, by: o };
    this.todo.push(job); for (const p of plan) p.sheet.state = p.mode === 'break' ? 2 : 1;                                  // decided: a second contact in the same step meets broken glass
    if (all) { u.fell = this.phys.stepCount; if (best.d > (o.radius ?? 0) * 0.35) this.passOn(u, o, plan.length * (u.K.cubes ? 3.5 : u.K.shell ? 0.15 : 1.7), speed); }
  }
  /** It flies on through the hole, slower: the glass took `used` joules. */
  passOn(u, o, used, speed) {
    if (!(u.through || u.ball) || !o.body || !o.lv || o.held) return; const e = 0.5 * o.mass * o.lv.lengthSq(), k = Math.sqrt(clamp(1 - used / Math.max(e, 0.01), 0.14, 0.94)), s = 3 + 2 * Math.random(), r = () => (Math.random() - 0.5) * s; o.body.setLinvel({ x: o.lv.x * k, y: o.lv.y * k, z: o.lv.z * k }, true); o.body.setAngvel({ x: o.wv.x * 0.7 + r(), y: o.wv.y * 0.7 + r(), z: o.wv.z * 0.7 + r() }, true);
    // the glass gives way before a mug does: only a very hard throw breaks both, nor do the splinters it pushes along break it
    if (!o.breakable || speed >= (o.mat !== 'glass' ? 13 : o.mass > 0.4 ? 9 : 5)) return; o.broken = false; this.phys.toBreak = this.phys.toBreak.filter((x) => x.r !== o); const end = this.phys.stepCount + 16, g = this.grace.find((x) => x[0] === o); if (g) { g[2] = end; return; } this.grace.push([o, o.limit ?? this.phys.limitOf(o), end]); o.limit = 1e3;
  }
  /** Where the middle of a flying thing goes through the plane of the pane (its frame), t: seconds until then. Null when it misses. */
  aim(u, o, most = 0.05) {
    _s.copy(o.bc).applyQuaternion(o.q1).add(o.p1).applyMatrix4(u.inverse); const s = o.lv.length(); if (s < 0.5) return null; _k.setFromRotationMatrix(_m.extractRotation(u.inverse)); _u.copy(o.lv).applyQuaternion(_k); if (Math.abs(_u.z) < 0.2 * s) return null; const t = -_s.z / _u.z; if (t > most || t < -0.03) return null;
    const g = o.held ? 0 : -4.905 * t * Math.abs(t), m = u.world.elements, x = _s.x + _u.x * t + g * m[1], y = _s.y + _u.y * t + g * m[5]; return depthIn(u.outline, x, y) < -0.01 ? null : { x, y, t, sign: Math.sign(_u.z) };
  }
  /** What a hit does to each sheet, in the order it meets them. */
  judge(u, sev, sign) {
    const out = [], order = u.sheets.filter((s) => s.state < 2).sort((a, b) => (a.z - b.z) * sign); let left = sev;
    for (const s of order) { const limit = u.limit * (s.state === 1 ? 0.5 : 1) * (out.length ? 0.8 : 1); if (left >= limit) { out.push({ sheet: s, mode: 'break', power: left / limit }); left -= limit * 0.45; continue; } if (s.state === 0 && left >= limit * u.K.crack) out.push({ sheet: s, mode: 'crack', power: 1 }); break; }
    return out;
  }
  /** Breaks or cracks a pane from code, some pictures later: nobody threw anything, so there is time to cut it in slices. at: world point, dir: world direction, severity in units of its limit. */
  strike(target, { at = null, dir = null, severity = 1.6, speed = 7, hole = 0.035 } = {}) {
    const u = target?.sheets ? target : this.of(target)[0]; if (!u) return false; this.pose(u); const p = at ? _v.copy(at).applyMatrix4(u.inverse) : _v.set(0, 0, 0), sign = dir ? Math.sign(_w.copy(dir).transformDirection(u.inverse).z) || 1 : 1, plan = this.judge(u, severity * u.limit, sign); if (!plan.length) return false;
    const job = { u, plan, x: clamp(p.x, u.bb.x0, u.bb.x1), y: clamp(p.y, u.bb.y0, u.bb.y1), sign, speed, sev: severity * u.limit, hole, all: u.sheets.every((s) => s.state === 2 || plan.some((q) => q.sheet === s && q.mode === 'break')), by: null };
    this.prepare(u, { x: job.x, y: job.y, sign, hole, speed, sev: job.sev }); this.waits.push([job, u.plan]); for (const q of plan) q.sheet.state = q.mode === 'break' ? 2 : 1; return true;
  }

  /** Something fast is in the air: where will it go through, and what will the cracks look like? Cut them now, a little per picture. */
  foresee() {
    for (const r of this.phys.active) {
      if (!r.body || !r.mass || r.piece || r.kind !== 'prop') continue; const v2 = r.lv.lengthSq();
      if (v2 > 2 && this.byRec.has(r)) for (const u of this.byRec.get(r)) if (u.K.shell && u.sheets[0].state === 0 && !u.plan) this.prepare(u, { x: 0, y: 0, any: true, sign: 1, hole: 0.02, sev: u.limit * 1.5 });
      if (v2 < (r.held ? 2 : 6)) continue; const e = 0.5 * Math.min(r.mass + (r.held ? ARM : 0), HEAVY) * v2 * this.hardOf(r) ** EXPONENT; if (e < 0.5) continue; let first = r.held ? 0.3 : 0.8, hit = null;
      for (const u of this.units) { if (u.rec === r || e < u.limit * 0.45 || u.centre.distanceToSquared(r.p1) > 120 || !u.sheets.some((s) => s.state < 2)) continue; this.pose(u); const m = this.aim(u, r, first); if (m && m.t > 0) { first = m.t; hit = { u, x: m.x, y: m.y, t: m.t, sign: m.sign, hole: Math.min(0.12, r.radius * 0.6), sev: e, speed: Math.sqrt(v2), by: r }; } }
      if (hit) { const p = hit.u.plan; if (!p || (!p.any && Math.hypot(p.x - hit.x, p.y - hit.y) > 0.04)) this.prepare(hit.u, hit); }
    }
  }
  prepare(u, h) { const modes = this.judge(u, h.sev, h.sign); if (!modes.length) return; const plan = (u.plan = this.plan(u, h, modes)); plan.due = this.phys.stepCount + (h.t ?? 1) * 120; this.work.push({ u, plan }); }
  plan(u, h, modes) { const plan = { x: h.x, y: h.y, sign: h.sign, hole: h.hole, speed: h.speed, sev: h.sev, any: h.any, silent: h.silent, parts: new Map(), modes: modes.map((m) => ({ sheet: m.sheet, mode: m.mode, power: m.power })), at: this.phys.stepCount, done: false }, self = this; plan.gen = (function* () { for (const m of plan.modes) plan.parts.set(m.sheet, yield* self.cutSheet(u, m, plan)); plan.done = true; })(); return plan; }

  /** Everything about one sheet that takes time: cracks, solids, the merged mesh. */
  *cutSheet(u, { sheet, mode, power }, h) {
    if (u.K.cubes) return yield* this.layCubes(u, sheet, h); if (u.K.shell) return yield* this.cutShell(u, sheet);
    const seed = (this.seed = (this.seed * 31 + 17) % 99991), rand = rng(seed + 5), style = mode === 'crack' && u.K.style === 'shatter' ? 'crack' : u.K.style, gen = crackPattern({ outline: u.outline, at: { x: h.x + (rand() - 0.5) * 0.008, y: h.y + (rand() - 0.5) * 0.008 }, power, hole: h.hole, style, seed }); let x; while (!(x = gen.next()).done) yield; const pieces = x.value;
    const lean = u.glass === 'mirror' || u.glass === 'screen' ? 0.02 : mode === 'crack' ? 0.003 : 0.0022, z = sheet.t / 2, size = { face: [0, 0], edge: [0, 0] }; let i = 0; for (const p of pieces) { p.solid = solid(p, -z, z, { nx: (rand() - 0.5) * 2 * lean, ny: (rand() - 0.5) * 2 * lean, bevel: u.glass === 'glass' ? 0.0007 : 0.0005 }); for (const k of ['face', 'edge']) { size[k][0] += p.solid[k].position.length / 3; size[k][1] += p.solid[k].index.length; } if (++i % 5 === 0) yield; }
    this.fate(u, pieces, power, mode, rand); yield; const like = u.mesh, L = this.looks, line = u.glass === 'glass' ? 'pane_edge' : 'pane_line', face = u.glass === 'screen' ? L.of('pane_dead', like) : L.glass(like), edge = L.of(line, like), rest = new Rest(pieces.map((p) => ({ solid: p.solid, at: [p.c.x, p.c.y, sheet.z + (u.glass === 'screen' ? 0.0006 : 0)] })), { face, edge }); yield;
    let loose = null; if (mode === 'break' && pieces.some((p) => p.when < Infinity)) { loose = new Loose(pieces.length, size, { face: L.batched(face), edge: L.batched(edge) }); yield; i = 0; for (const p of pieces) if (p.when < Infinity && p.area >= CHIP) { this.ready(p, sheet, loose); if (++i % 5 === 0) yield; } } return { pieces, rest, loose, looks: { face: L.batched(face), edge: L.batched(edge) }, size };
  }
  *cutShell(u, sheet) {
    const g = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(u.whole.attributes)) if (k === 'position' || k === 'normal' || k === 'uv') g.setAttribute(k, a); const ix = u.whole.index, I = []; for (const i of sheet.tris) for (let k = 0; k < 3; k++) I.push(ix ? ix.getX(i + k) : i + k); g.setIndex(I);
    const m = new THREE.Mesh(g); m.matrixWorld.copy(u.mesh.matrixWorld); this.pose(u); const gen = fracture([m], u.inverse.clone(), { cells: u.kind === 'bulb' ? 9 : 14, seed: (this.seed = (this.seed * 31 + 17) % 99991) }); let x; while (!(x = gen.next()).done) yield; for (const k of Object.keys(g.attributes)) g.deleteAttribute(k);
    const size = { face: [0, 0] }, pieces = (x.value ?? []).map((p) => { const f = p.parts[0].geometry, n = f.attributes.position.count, idx = n > 65535 ? new Uint32Array(n) : new Uint16Array(n); for (let i = 0; i < n; i++) idx[i] = i; f.setIndex(new THREE.BufferAttribute(idx, 1)); size.face[0] += n; size.face[1] += n; const e = f.boundingSphere?.radius ?? 0.02; return { shell: f, points: p.points, c: { x: p.center.x, y: p.center.y }, z: p.center.z, area: 2.2 * e * e, d: Math.hypot(p.center.x, p.center.y, p.center.z), when: 0, mass: Math.max(0.0012, 2500 * 0.0015 * 2.2 * e * e) }; });
    const L = this.looks, face = u.kind === 'bulb' ? L.of('pane_bulb', u.mesh) : L.glass(u.mesh), loose = pieces.length ? new Loose(pieces.length, size, { face: L.batched(face) }) : null; yield; for (const p of pieces) { this.ready(p, sheet, loose); yield; } return { pieces, rest: null, loose };
  }
  /** What a piece needs to fly, made ahead of time: its place in the buffers, its shape for Rapier, its node. */
  ready(p, sheet, loose) {
    const R = this.phys.R, t = Math.max(sheet.t, THICK), rot = { x: 0, y: 0, z: 0, w: 1 }, zero = { x: 0, y: 0, z: 0 }; p.stored = loose.store({ face: p.shell ?? p.solid.face, edge: p.solid?.edge }); p.node = new THREE.Object3D(); p.node.name = 'glass shard';
    if (p.points) { const e = Math.sqrt(p.area) * 0.5; p.box = [[0, 0, 0], [e, e, e]]; p.part = hullPart(R, p.points); return; }
    const c = tightBox(p), cos = Math.abs(Math.cos(c.angle)), sin = Math.abs(Math.sin(c.angle)); p.box = [[c.c[0], c.c[1], 0], [c.half[0] * cos + c.half[1] * sin, c.half[0] * sin + c.half[1] * cos, t / 2]];
    p.part = p.area > SMALL && Math.min(...c.half) > 0.004 ? { shape: new R.ConvexPolyhedron(prism(p, -t / 2, t / 2), null), pos: zero, rot } : { shape: new R.Cuboid(c.half[0], c.half[1], t / 2), pos: { x: c.c[0], y: c.c[1], z: 0 }, rot: { x: 0, y: 0, z: Math.sin(c.angle / 2), w: Math.cos(c.angle / 2) } };
  }
  /** Which piece stays in the frame, which one lets go and when (seconds after the hit). Infinity = stays. */
  fate(u, pieces, power, mode, rand) {
    const violent = clamp(Math.log2(Math.max(1, power)) * 0.12, 0, 0.35), reach = u.radius;
    for (const p of pieces) {
      p.when = Infinity; if (mode === 'crack' || u.glass === 'screen') continue;
      if (u.glass === 'mirror') { const near = Math.exp(-((p.d / (0.07 + 0.05 * power)) ** 2)); if (rand() < near * 0.8 && p.frame < 0.05) p.when = 0.01 + rand() * 0.05; else if (rand() < 0.05 && p.area < 0.012) p.when = 0.3 + 2.2 * rand(); continue; }
      const wave = 0.004 + p.d * 0.045 + rand() * 0.015; if (p.frame > 0.02) {
        let around = 0; for (let i = 0, j = p.poly.length - 1; i < p.poly.length; j = i++) around += Math.hypot(p.poly[i].x - p.poly[j].x, p.poly[i].y - p.poly[j].y); const held = clamp(p.frame / around / 0.28, 0, 1), long = clamp(1.25 - p.area / (0.05 * Math.min(1, u.area)), 0.25, 1), hold = ({ bottom: 0.86, side: 0.62, top: 0.42 }[p.side] ?? 0.5) * held * long * (1 - violent) * clamp(p.d / (0.35 * reach), 0.15, 1);
        if (rand() < hold) continue; p.when = rand() < 0.3 && p.d > 0.2 ? 0.18 + 1.7 * rand() * rand() : wave + rand() * 0.05; continue;
      }
      p.when = wave + (p.d > 0.3 ? rand() * rand() * 0.28 : 0);
    }
  }

  // ================================================================ breaking
  /** After the step: the decided hits change the world. */
  apply(job) {
    const { u } = job; this.pose(u); const plan = u.plan, fits = !!plan && (plan.any || (Math.hypot(plan.x - job.x, plan.y - job.y) < (u.K.cubes ? 0.45 : 0.075) && plan.sign === job.sign)); u.plan = null; this.work = this.work.filter((w) => w.plan !== plan);
    const first = !u.sheets.some((s) => s.was); this.marker(u); job.at = new THREE.Vector3(job.x, job.y, 0).applyMatrix4(u.world); job.dir = new THREE.Vector3(0, 0, job.sign).transformDirection(u.world); let more = fits && !plan.done ? plan : null;
    for (const p of job.plan) {
      const ready = fits ? plan.modes.find((m) => m.sheet === p.sheet && m.mode === p.mode) && plan.parts.get(p.sheet) : null; if (ready) { if (p === job.plan[0]) this.sheet(job, p, ready); else this.next(u, () => this.sheet(job, p, ready)); } else this.late.push([job, p, (more ??= this.plan(u, job, job.plan))]);      // nobody saw it coming: it is cut in the next few steps, that is one to three pictures later
    }
    if (job.all) for (const b of this.breaks) if (b.u === u && b.toothed && !b.teeth && b.rest) { b.toothed = false; b.t = 0; this.running.add(b); }
    if (u.through && job.all && u.cover) { u.cover.holes.set(u, u.hole); this.split(u.cover); this.next(u, () => this.wake(u)); }
    if (u.kind === 'screen') this.kill(u); if (u.kind === 'bulb') this.dim(u, true); if (u.ball?.isValid()) u.ball.setEnabled(false);
    const broke = job.plan.some((p) => p.mode === 'break'), state = broke ? 'broken' : 'cracked'; this.memory.set(u.id, { sheets: u.sheets.map((s) => s.state), x: job.x, y: job.y, sign: job.sign }); if (!job.silent) this.next(u, () => this.noise(u, job, broke, first));
    if (broke && job.all) this.next(u, () => this.open(u, true)); this.next(u, () => this.sys.events?.emit?.('pane', { id: u.id, kind: u.kind, state, node: u.mesh, point: job.at, room: u.room, silent: !!job.silent }));
  }
  /** Not needed in the very step of the hit: one of these per step, that is within one or two pictures. */
  next(u, run) { this.after.push({ u, run }); }
  /** A sheet that was hit before its cracks were ready. */
  follow() {
    const [job, p, plan] = this.late[0]; if (!this.units.has(job.u) || !p.sheet.state) { this.late.shift(); return; }
    const fits = plan.modes.some((m) => m.sheet === p.sheet && m.mode === p.mode); if (fits && !plan.parts.has(p.sheet) && !this.spend(plan) && !plan.parts.has(p.sheet)) return; this.late.shift(); this.sheet(job, p, (fits && plan.parts.get(p.sheet)) || null);
  }
  /** Goes on with a plan, at most 3 ms per picture however many steps that has. True when it is ready. */
  spend(plan) { if (this.phys.stepCount - plan.at > 400) return runFor(plan.gen, 1e9).done; if (this.slack < 0.2) return false; const t = performance.now(), x = runFor(plan.gen, Math.min(1.5, this.slack)); this.slack -= performance.now() - t; return x.done; }
  sheet(job, p, ready = null) { const { u } = job, cut = ready ?? runFor(this.cutSheet(u, p, job), 1e9).value; p.sheet.rest?.kill(); p.sheet.rest = null; this.begin(u, p, cut, job); p.sheet.was = true; this.hide(u); }
  marker(u) { if (u.marker) return u.marker; const m = (u.marker = new THREE.Object3D()); m.name = 'pane_marker'; m.userData.pane = true; m.matrixAutoUpdate = false; m.matrix.copy(u.toMesh); m.matrixWorldNeedsUpdate = true; u.mesh.add(m); m.updateMatrixWorld(true); return m; }
  begin(u, { sheet, mode, power }, cut, job) {
    const at = job.at; if (u.K.cubes) { this.crumble(u, sheet, cut, job); return; } if (!cut) return; const b = { u, sheet, mode, power, job, t: 0, i: 0, pieces: cut.pieces, loose: cut.loose, looks: cut.looks, size: cut.size, rest: cut.rest, left: 0, teeth: null, toothed: false }; cut.loose?.show(this.sys.scene, at);
    if (cut.rest) {
      cut.rest.group.matrixAutoUpdate = false; if (u.glass === 'mirror' && mode === 'break') this.board(u, sheet, cut.rest, job); u.marker.add(cut.rest.group); cut.rest.group.updateMatrixWorld(true); try { this.sys.world?.adopt?.(cut.rest.group); } catch (e) { this.phys.report('panes: adopt', e); }
      sheet.rest = { kill: () => { try { this.sys.world?.release?.(cut.rest.group); } catch { /* optional */ } cut.rest.dispose(); this.untooth(b); this.running.delete(b); if (!b.left) this.close(b); b.rest = null; } };
    }
    if (mode !== 'break') return; if (u.orphan) for (const p of cut.pieces) if (p.when === Infinity) p.when = 0.01 + 0.05 * Math.random(); b.queue = cut.pieces.map((p, i) => [p.when, i]).filter(([w]) => w < Infinity).sort((p, q) => p[0] - q[0]);
    if (job.silent) { for (const [, i] of b.queue) cut.rest?.hide(i); b.i = b.queue.length; }
    this.breaks.add(b); this.running.add(b); this.room();
  }
  board(u, sheet, rest, job) { const s = new THREE.Shape(u.outline.map((p) => new THREE.Vector2(p.x, p.y))), g = new THREE.ShapeGeometry(s), m = new THREE.Mesh(g, this.looks.of('pane_board', u.mesh)), front = this.front(u, job); if (front < 0) { const ix = g.index; for (let i = 0; i < ix.count; i += 3) { const a = ix.getX(i); ix.setX(i, ix.getX(i + 1)); ix.setX(i + 1, a); } const N = g.attributes.normal; for (let i = 0; i < N.count; i++) N.setZ(i, -1); } m.name = 'pane_board'; m.position.z = sheet.z - front * (sheet.t / 2 + 0.0006); rest.group.add(m); rest.meshes.push(m); }
  /** The side a pane without a way through can fall to: where the hit came from, or away from the body it sits in. */
  front(u, job = null) {
    if (u.face) return u.face; const r = u.rec; if (r?.mass && r.body && r.bc) { this.pose(u); _v.copy(r.bc).applyQuaternion(r.q1).add(r.p1).applyMatrix4(u.inverse); if (Math.abs(_v.z) > 1e-4) return (u.face = _v.z > 0 ? -1 : 1); }
    if (job?.by?.mass) return (u.face = -job.sign); if (Math.abs(u.clear[0] - u.clear[1]) > 0.003) return (u.face = u.clear[1] < u.clear[0] ? 1 : -1);
    this.pose(u); const far = [1, -1].map((s) => { const d = new THREE.Vector3(0, 0, s).transformDirection(u.world); return this.phys.raycast(u.centre.clone().addScaledVector(d, 0.03), d, 3, { filter: (x) => x !== r })?.distance ?? 3; }); return (u.face = far[0] >= far[1] ? 1 : -1);
  }

  fixed(h) {
    const t0 = performance.now(); if (this.thaws.length) for (const r of this.thaws.splice(0)) this.thaw(r); if (this.after.length) this.after.shift().run(); if (this.late.length) this.follow();
    if (this.waits.length) this.waits = this.waits.filter(([job, plan]) => { if (plan && !plan.done && this.phys.stepCount - plan.at < 300) return true; this.todo.push(job); return false; });
    if (this.todo.length) for (const job of this.todo.splice(0)) { try { this.apply(job); } catch (e) { this.phys.report('pane breaks', e); } }
    if (this.grace.length) this.grace = this.grace.filter(([o, limit, end]) => { if (this.phys.stepCount < end) return true; o.limit = limit; return false; });
    let quota = RATE; for (const b of this.running) {
      b.t += h; const q = b.queue; let n = Math.ceil(quota / Math.max(1, this.running.size)); while (b.i < q.length && q[b.i][0] <= b.t && n > 0) { n--; this.letGo(b, q[b.i][1]); b.i++; }
      if (b.i >= q.length && b.t > 0.35 && !b.toothed) { b.toothed = true; this.tooth(b); this.running.delete(b); }
    }
    if (this.phys.every(4) && this.pieces.size) for (const j of this.phys.list) if (!j.idle && j.body && j.bh) this.shove(j);
    if (this.phys.every(4) && this.units.size) this.foresee(); this.cost = Math.max(this.cost, performance.now() - t0);
  }
  /** One piece leaves the frame. */
  letGo(b, i, push = null) {
    const p = b.pieces[i]; if (p.gone) return; p.gone = true; b.rest?.hide(i); if (p.area < CHIP && !p.shell) return;
    const { u, sheet, job } = b, phys = this.phys, R = phys.R, r = Math.random; if (phys.shards.size >= MOST && p.area < 0.004) return; this.pose(u); const W = u.world, s = this.sys.scene;
    const out = u.through && u.sheets.every((x) => x.state === 2), sign = out ? job.sign : u.through ? -job.sign : this.front(u, job), z = (p.shell ? p.z : sheet.z) + (out || p.shell ? 0 : sign * (u.clear[sign > 0 ? 1 : 0] + 0.004));
    const pos = new THREE.Vector3(p.c.x, p.c.y, z).applyMatrix4(W), q = new THREE.Quaternion().setFromRotationMatrix(_m.extractRotation(W)), n = _w.set(0, 0, 1).transformDirection(W).clone(), x = new THREE.Vector3((p.c.x - job.x) / (p.d || 1), (p.c.y - job.y) / (p.d || 1), 0).transformDirection(W);
    const near = push ? 0 : Math.exp(-((p.d / (0.13 + job.hole * 1.4)) ** 2)), v0 = Math.min(job.speed, 11) * (out ? 0.56 : 0.3), back = r() < 0.13 ? -0.28 : 1, vn = v0 * near * (0.45 + 0.6 * r()) * back + (r() - 0.42) * 0.42 + (out ? 0 : 0.25), v = n.multiplyScalar(sign * vn).addScaledVector(x, near * v0 * 0.2 * (0.3 + r()) + 0.05 * r()); v.y += (r() - 0.6) * 0.25; if (push) v.add(push); if (u.drift) v.add(u.drift); else if (u.rec?.lv && u.rec.body) v.addScaledVector(u.rec.lv, 0.8);
    const spin = 1.6 + 11 * near, mass = p.mass ?? Math.max(0.0008, p.area * sheet.t * 2500);
    const body = phys.world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(pos.x, pos.y, pos.z).setRotation(q).setLinvel(v.x, v.y, v.z).setAngvel({ x: (r() - 0.5) * spin, y: (r() - 0.5) * spin, z: (r() - 0.5) * spin }).setSoftCcdPrediction(0.04).setLinearDamping(0.08).setAngularDamping(1.1));
    if (!p.stored) { if (!b.loose) b.loose = new Loose(b.pieces.length, b.size, b.looks).show(s, job.at); this.ready(p, sheet, b.loose); } const [bc, bh] = p.box, col = phys.world.createCollider(phys.desc([p.part], 'glass', {}, p.area > SMALL ? GROUPS.shard : LIGHT, Math.max(0.06, mass * 20)).setMass(mass), body), { node } = p; node.position.copy(pos); node.quaternion.copy(q); s.add(node);
    // the body knows its mass by itself: taken from a collider it is zero in the step after thaw(), when the hand asks for it
    body.recomputeMassPropertiesFromColliders(); const I = body.principalInertia(), f = body.principalInertiaLocalFrame(), g = body.localCom(); col.setDensity(0); body.setAdditionalMassProperties(mass, { x: g.x, y: g.y, z: g.z }, { x: I.x, y: I.y, z: I.z }, { x: f.x, y: f.y, z: f.z, w: f.w }, false);
    const rec = { kind: 'shard', node, hs: {}, mat: 'glass', room: null, body, mass, vol: mass / 2500, bc: new THREE.Vector3(...bc), bh: new THREE.Vector3(...bh), radius: Math.hypot(...bh), p0: pos.clone(), q0: q.clone(), p1: pos.clone(), q1: q.clone(), home: { p: pos.clone(), q: q.clone() }, lv: v.clone(), wv: new THREE.Vector3(), at: pos.clone(), turn: q.clone(), quiet: false, moved: true, placed: true, flat: true, par: s };
    rec.piece = { b, part: p.part, ids: b.loose.add(p.stored, _m.compose(pos, q, ONE)), area: p.area, born: ++this.count, calm: 0, frozen: false }; b.left++; body.userData = rec; phys.rec(col, rec); phys.shards.add(rec); phys.active.add(rec); this.pieces.add(rec); this.awake.add(rec);
  }
  /** What stays in a frame is solid and sharp too, and can be knocked out. It waits until what broke the pane is through. */
  tooth(b) {
    const { u, sheet } = b; if (!u.through || !u.cover || !u.sheets.every((s) => s.state === 2)) return; const phys = this.phys, R = phys.R, body = u.cover.body, rec = { kind: 'static', node: u.mesh, mat: 'glass', room: u.room, body: null, teeth: b }; this.pose(u);
    _n.copy(u.world); if (body) _n.premultiply(phys.bodyInv(body)); const pos = new THREE.Vector3(), q = new THREE.Quaternion(); _n.decompose(pos, q, _s);
    for (const p of b.pieces) { if (p.gone || p.area < 1.5e-4) continue; const pts = prism(p, sheet.z - THICK / 2, sheet.z + THICK / 2, 0.0008); for (let i = 0; i < pts.length; i += 3) { pts[i] += p.c.x; pts[i + 1] += p.c.y; } try { const c = phys.world.createCollider(phys.desc([{ shape: new R.ConvexPolyhedron(pts, null), pos, rot: q }], 'glass', {}, TEETH).setDensity(0), body ?? phys.ground); phys.rec(c, rec); p.col = c; } catch { /* a sliver without volume */ } }
    if (rec.colliders) b.teeth = rec;
  }
  dropTooth(b, p) { const c = p.col; if (!c) return; p.col = null; this.phys.recs.delete(c.handle); if (b.teeth) b.teeth.colliders = b.teeth.colliders.filter((x) => x !== c); if (c.isValid()) this.phys.world.removeCollider(c, true); }
  untooth(b) { for (const p of b.pieces) this.dropTooth(b, p); b.teeth = null; }
  /** Something touches the jagged rest. */
  nudge(b, o, c, speed) {
    const { u } = b; if (!o.mass || !o.body || !b.rest) return; const sev = this.severity({ mass: 0 }, o, speed); if (sev < u.limit * 0.12) return; this.pose(u); _v.copy(c.point).applyMatrix4(u.inverse); let best = null, d = 0.06; for (const p of b.pieces) { if (p.gone) continue; const e = -depthIn(hull2(p.poly, 10), _v.x, _v.y); if (e < d) { d = e; best = p; } }
    if (best) this.todoLate ??= [], this.todoLate.push([b, best, o.lv ? o.lv.clone().multiplyScalar(0.4) : null, c.point.clone()]);
  }

  // ================================================================ tempered glass
  /** Lays out the small cubes of a sheet and when each comes down. h: {x, y, sign, speed, hole, silent}. */
  *layCubes(u, sheet, h) {
    const r = rng((this.seed = (this.seed * 31 + 17) % 99991)), bb = u.bb, pitch = Math.max(PITCH, Math.sqrt((u.area * u.sheets.length) / CUBES)), at = [], silent = !!h.silent, still = !u.cover?.body && u.through; let n = 0, row = 0;
    for (let y = bb.y0 + pitch * 0.4; y < bb.y1; y += pitch * 0.9, row++) { for (let x = bb.x0 + pitch * (row & 1 ? 0.3 : 0.75); x < bb.x1; x += pitch) { const px = x + (r() - 0.5) * pitch * 0.35, py = y + (r() - 0.5) * pitch * 0.35, d = depthIn(u.outline, px, py); if (d < 0.002) continue; const stays = still && d < pitch * 1.3 && r() < (py < bb.y0 + pitch * 2 ? 0.45 : 0.16); if (silent && !stays) continue; at.push(px, py, stays ? 1 : 0); n++; } if (row % 8 === 7) yield; } if (!n) return { cubes: null };
    const L = this.looks, W = this.pose(u).world.clone(), e = W.elements, cubes = new Cubes(n, this.crumbs(u.mesh)), { pos, rot, vel, size, axis, spin, when, active } = cubes, q = new THREE.Quaternion().setFromRotationMatrix(_m.extractRotation(W)), open = u.through, sign = open || h.trial ? h.sign : this.front(u, h), v0 = Math.min(h.speed ?? 6, 11), w0 = r() * 6, w1 = r() * 6, w2 = r() * 6, wide = 0.12 + h.hole * 1.5, z = sheet.z + (open ? 0 : sign * (u.clear[sign > 0 ? 1 : 0] + 0.002)); yield;
    for (let i = 0; i < n; i++) {
      const x = at[i * 3], y = at[i * 3 + 1], p = i * 3, k = i * 4, d = Math.hypot(x - h.x, y - h.y), near = Math.exp(-((d / wide) ** 2)), a = r() * 3.1416, sa = Math.sin(a), ca = Math.cos(a), s = pitch * (0.78 + 0.3 * r());
      pos[p] = e[0] * x + e[4] * y + e[8] * z + e[12]; pos[p + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; pos[p + 2] = e[2] * x + e[6] * y + e[10] * z + e[14]; size[p] = s * (0.85 + 0.3 * r()); size[p + 1] = s; size[p + 2] = sheet.t;
      rot[k] = q.x * ca + q.y * sa; rot[k + 1] = q.y * ca - q.x * sa; rot[k + 2] = q.z * ca + q.w * sa; rot[k + 3] = q.w * ca - q.z * sa;                                             // q, then a turn about the normal
      if (!at[p + 2]) {
        const wave = 0.5 + 0.25 * Math.sin(x * 5.1 + w0) + 0.25 * Math.sin(y * 3.7 + w1 + 1.3 * Math.sin(x * 2.3 + w2)); when[i] = near > 0.35 ? 0.012 + 0.02 * r() : 0.07 + 0.22 * d + 0.2 * wave + 0.03 * r();
        const vn = sign * (v0 * near * (0.35 + 0.6 * r()) * (open && r() < 0.15 ? -0.3 : 1) + (open ? (r() - 0.45) * 0.75 : 0.12 + 0.55 * r())), side = (r() - 0.5) * (0.35 + near * v0 * 0.35); vel[p] = e[8] * vn + e[0] * side; vel[p + 1] = (r() - 0.7) * 0.4 + near * v0 * 0.1 * (r() - 0.4); vel[p + 2] = e[10] * vn + e[2] * side;
        const ax = r() - 0.5, ay = r() - 0.5, az = r() - 0.5, l = Math.hypot(ax, ay, az) || 1; axis[p] = ax / l; axis[p + 1] = ay / l; axis[p + 2] = az / l; spin[i] = (r() - 0.3) * 22; active[cubes.count++] = i;
      }
      cubes.write(i); if (i % 160 === 159) yield;
    }
    cubes.matrix.needsUpdate = true; if (silent) return { cubes, W };
    // some of it as real bodies: lumps of cubes that still hang together, to kick and to pick up
    const m = Math.round(clamp(u.area * 60, 10, CLUMPS / u.sheets.length)), pieces = [], total = { face: [0, 0], edge: [0, 0] }; for (let i = 0; i < m; i++) {
      const k = Math.floor(r() * n) * 3, x = at[k], y = at[k + 1], b = 0.009 + 0.013 * r() * r(), c = 5 + Math.floor(r() * 3), poly = []; for (let j = 0; j < c; j++) { const a = ((j + (r() - 0.5) * 0.5) / c) * 6.283, l = b * (0.75 + 0.5 * r()); poly.push({ x: x + Math.cos(a) * l, y: y + Math.sin(a) * l, f: 0 }); }
      const p = { poly, area: areaOf(poly), c: centreOf(poly), frame: 0, d: Math.hypot(x - h.x, y - h.y), when: when[k / 3] || 0.1 }; if (p.area < CHIP) continue; p.solid = solid(p, -sheet.t / 2, sheet.t / 2, { bevel: 0.0012 }); for (const g of ['face', 'edge']) { total[g][0] += p.solid[g].position.length / 3; total[g][1] += p.solid[g].index.length; } pieces.push(p); if (i % 6 === 5) yield;
    }
    let lumps = null; if (pieces.length) { const loose = new Loose(pieces.length, total, { face: L.batched(L.glass(u.mesh)), edge: L.batched(L.of('pane_cube', u.mesh)) }); yield; let i = 0; for (const p of pieces) { this.ready(p, sheet, loose); if (++i % 5 === 0) yield; } lumps = { pieces, rest: null, loose }; } return { cubes, W, lumps };
  }
  crumbs(like) { const L = this.looks, pale = L.instanced(L.of('pane_cube', like)); return { face: L.instanced(L.glass(like)), edge: pale, clear: L.instanced(L.of('pane_crumb', like)), pale }; }
  /** The whole sheet turns into small cubes at once, stands for a moment, then comes down. */
  crumble(u, sheet, cut, job) {
    if (cut?.cubes && cut.W.elements.some((v, i) => Math.abs(v - u.world.elements[i]) > 0.002)) { cut.cubes.dispose(); cut.lumps?.loose.dispose(); cut = runFor(this.layCubes(u, sheet, job), 1e9).value; }                 // a door that swung on since
    if (!cut?.cubes) return; const { cubes, lumps } = cut, W = u.world, heap = { u, sheet, cubes: cubes.show(this.sys.scene, job.at), t: 0, cells: new Map(), side: new THREE.Vector3(0, 0, 1).transformDirection(W), sill: _v.set(0, u.bb.y0, 0).applyMatrix4(W).y, bar: u.through ? Math.max(u.clear[0], u.clear[1]) : 0, o: new THREE.Vector3(0, 0, sheet.z).applyMatrix4(W), rec: u.rec, box: new THREE.Box3().setFromCenterAndSize(job.at, new THREE.Vector3(7, 7, 7)) };
    this.heaps.add(heap); sheet.heap = heap; if (lumps) this.begin({ ...u, K: KINDS.annealed, own: u, glass: 'glass', get world() { return u.world; } }, { sheet, mode: 'break', power: 2 }, lumps, job);
  }
  /** Height a cube comes to rest on at x, z. One ray per 10 cm, asked for when the first cube gets there. */
  landing(heap, i, x, y, z, before = y) {
    const h = heap, off = (x - h.o.x) * h.side.x + (z - h.o.z) * h.side.z; if (h.bar && Math.abs(off) < h.bar) return y < h.sill + 0.03 ? h.sill + 0.003 : -Infinity;           // still inside the frame: it lands on the lower rail
    const k = `${Math.floor(x * 10)},${Math.floor(z * 10)}`; let c = h.cells.get(k); if (!c || before < c.y - 0.05) { const hit = this.phys.raycast(_u.set((Math.floor(x * 10) + 0.5) / 10, before + 0.03, (Math.floor(z * 10) + 0.5) / 10), _w.set(0, -1, 0), 12, { filter: (r) => r !== h.rec && !r.teeth && (r.kind === 'static' || r.kind === 'joint' || (r.kind === 'prop' && r.mass > 0.4)) }); if (!c) h.cells.set(k, (c = { y: -Infinity, n: 0 })); c.y = hit ? hit.point.y : -Infinity; }
    const s = h.cubes.size, v = s[i * 3] * s[i * 3 + 1] * s[i * 3 + 2]; if (y <= c.y + c.n * 0.6) c.n += v / (0.01 * 0.45); return c.y + 0.001 + c.n * Math.random() * 0.9;
  }

  // ================================================================ pieces in the world
  /**
   * A piece that has come to rest on the house itself becomes part of it for Rapier: its body is switched off and a collider of the ground stands in
   * for it. No cost, and nothing can sink through anything. Rapier alone waits two seconds, and must not be sent to sleep by hand (index.js,
   * settle). Whatever touches it makes it loose again.
   */
  freeze() {
    let n = 0; for (const r of this.awake) {
      const p = r.piece; if (!r.body || r.held || p.frozen || !r.awake) continue; if (r.lv.lengthSq() > 0.004 || r.wv.lengthSq() > 0.12) { p.calm = 0; continue; } if (++p.calm < 3) continue;
      _u.copy(r.bc).applyQuaternion(r.q1).add(r.p1); const h = this.phys.raycast(_u.setY(_u.y + 0.004), _w.set(0, -1, 0), 0.03 + r.radius * 0.5, { filter: (x) => x !== r && (!x.piece || x.piece.frozen) }); if (!h || !(h.rec.kind === 'static' || h.rec.piece)) { p.calm = -6; continue; }
      const flat = p.slip || Math.abs(_u.set(0, 0, 1).applyQuaternion(r.q1).y) > 0.97; p.frozen = true; p.low = flat; r.body.setEnabled(false); const { shape, pos, rot } = p.part, c = this.phys.world.createCollider(this.phys.desc([{ shape, pos: _v.set(pos.x, pos.y, pos.z).applyQuaternion(r.q1).add(r.p1).clone(), rot: _q.set(rot.x, rot.y, rot.z, rot.w).premultiply(r.q1).clone() }], 'glass', {}, flat ? FLAT : p.area > SMALL ? GROUPS.shard : LIGHT, 0.1).setDensity(0), this.phys.ground); this.phys.recs.set(c.handle, r); p.twin = c; if (++n >= 10) return;
    }
  }
  /** A door or a sash that moves: what leans against it comes loose and is pushed along. A piece that is wedged between it and the floor would hold it like a doorstop. */
  shove(j) {
    const t = j.body.translation(), q = j.body.rotation(), world = this.phys.world; _k.set(-q.x, -q.y, -q.z, q.w); for (const r of this.pieces) {
      const p = r.piece; if (!r.body || r.held || p.low || p.slip) continue; const e = r.radius * 0.8 + 0.03; _v.copy(r.p1).sub(t).applyQuaternion(_k).sub(j.bc); if (Math.abs(_v.x) > j.bh.x + e || Math.abs(_v.y) > j.bh.y + e || Math.abs(_v.z) > j.bh.z + e) continue; if (p.frozen) { this.thaw(r); continue; }
      let on = false; world.contactPairsWith(r.colliders[0], (c) => { if (this.phys.recs.get(c.handle)?.joint === j) on = true; }); p.pressed = on ? (p.pressed ?? 0) + 1 : 0; if (p.pressed < PRESSED) continue; p.slip = true; r.colliders[0].setCollisionGroups(SLIP); r.body.wakeUp(); this.sound('play', 'glass_slide', { at: r.p1.clone(), gain: 0.12 });
    }
  }
  thaw(r) { const p = r.piece; if (!p?.frozen) return; p.frozen = p.low = false; p.calm = -10; this.untwin(p); if (live(r.body)) { r.body.setEnabled(true); r.body.wakeUp(); this.phys.active.add(r); } }
  untwin(p) { const c = p.twin; if (!c) return; p.twin = null; this.phys.recs.delete(c.handle); if (c.isValid()) this.phys.world.removeCollider(c, true); }
  thawNear(at, reach) { for (const r of this.pieces) if (r.piece.frozen && Math.abs(r.p1.x - at.x) < reach + r.radius && Math.abs(r.p1.z - at.z) < reach + r.radius && Math.abs(r.p1.y - at.y) < reach + r.radius) this.thaw(r); }
  /** Makes place for the pieces that are about to fall: the oldest small ones go first, those that nobody sees before the others. */
  room() {
    let n = 0; for (const b of this.running) for (let i = b.i; i < b.queue.length; i++) { const p = b.pieces[b.queue[i][1]]; if (p.area >= CHIP || p.shell) n++; }
    let over = this.phys.shards.size + n - MOST; if (over <= 0) return; const list = [...this.pieces].filter((r) => !r.held && r.body).sort((a, b) => this.rank(a) - this.rank(b)); for (const r of list) { if (over-- <= 0) return; this.phys.forget(r); }
  }
  rank(r) { return r.piece.born + r.piece.area * 4e3 + (r.awake ? 300 : 0) + (this.seen(r.p1) ? 150 : 0); }
  seen(p) { const c = this.sys.camera; if (!c) return false; _v.copy(p).applyMatrix4(c.matrixWorldInverse); if (_v.z > 0.1) return false; if (_v.z > -1.2) return true; _v.applyMatrix4(c.projectionMatrix); return Math.abs(_v.x) < 1.1 && Math.abs(_v.y) < 1.1; }
  /** Physics dropped a piece (too many, repaired, below the world). */
  lost(r) { const p = r.piece; if (!p || p.lost) return; p.lost = true; this.untwin(p); this.pieces.delete(r); this.awake.delete(r); p.b.loose?.free(p.ids); if (--p.b.left <= 0 && !this.running.has(p.b)) this.close(p.b); }
  close(b) { b.loose?.dispose(); b.loose = null; if (!b.rest) this.breaks.delete(b); }

  update(dt) {
    const t0 = performance.now(); this.frames++; this.slack = 3;
    if (this.todoLate?.length) for (const [b, p, v, at] of this.todoLate.splice(0)) { if (p.gone || !b.rest) continue; this.dropTooth(b, p); if (!b.loose) { if (!b.looks) continue; b.loose = new Loose(b.pieces.length, b.size, b.looks).show(this.sys.scene, at); this.breaks.add(b); for (const q of b.pieces) q.stored = null; } b.job.all = true; this.letGo(b, b.pieces.indexOf(p), v ?? _v.set(0, 0, 0).clone()); this.sound('play', 'glass_piece', { at, gain: 0.3 }); }
    if (this.scans.length) { if (IDLE && this.phys.playing) this.between(); else this.search(1.5); }
    if (this.work.length) { const w = this.work[0], x = runFor(w.plan.gen, clamp(20 / Math.max(1, (w.plan.due - this.phys.stepCount) / 2), 1.6, 4)); if (x.done) this.work.shift(); }                    // what arrives soon gets more time
    for (const r of this.phys.active) if (r.piece && !this.awake.has(r)) this.awake.add(r);
    for (const r of this.awake) { const p = r.piece, n = r.node; if (!r.body || !p.b.loose) { this.awake.delete(r); continue; } if (n.parent === this.sys.scene) _m.compose(n.position, n.quaternion, ONE); else { n.updateWorldMatrix(true, false); _m.copy(n.matrixWorld); } p.b.loose.move(p.ids, _m); if (!this.phys.active.has(r)) this.awake.delete(r); }
    if (this.awake.size && this.frames % 4 === 0) this.freeze();
    for (const h of this.heaps) if (h.cubes.count && dt > 0) { h.t += dt; let left = Math.min(dt, 0.05); while (left > 1e-4) { const s = Math.min(left, 0.017); left -= s; h.cubes.step(s, h.t, (i, x, y, z, before) => this.landing(h, i, x, y, z, before)); } }
    if (this.frames % 40 === 0 && this.phys.shards.size > KEEP) { let over = 6; for (const r of [...this.pieces].filter((q) => !q.awake && !q.held && !this.seen(q.p1)).sort((a, b) => this.rank(a) - this.rank(b))) { if (over-- <= 0 || this.phys.shards.size <= KEEP) break; this.phys.forget(r); } }
    if (this.warmFor && --this.warmFor.n <= 0) { this.warmFor.end(); this.warmFor = null; } if (this.frames % 30 === 0) for (const u of this.units) if (u.orphan && !this.busy(u)) this.dismiss(u);
    if (this.frames % 120 === 0) for (const u of this.units) if (u.plan && this.phys.stepCount - u.plan.at > 360 && !u.plan.any) u.plan = null; this.spent = performance.now() - t0;
  }
  /** Glass under the shoes. */
  step(e) {
    const p = e.position; if (!p) return; let n = 0, m = 0; for (const r of this.pieces) { if (!r.body || r.held) continue; const dx = r.p1.x - p.x, dz = r.p1.z - p.z; if (Math.abs(r.p1.y - p.y) > 0.13 || dx * dx + dz * dz > 0.028 + r.radius * r.radius * 0.25) continue; n++; m += r.mass; this.thaw(r); if (n < 5) r.body.applyImpulse({ x: dx * r.mass * 1.2, y: 0, z: dz * r.mass * 1.2 }, true); }
    for (const h of this.heaps) if (h.box.containsPoint(p)) { const k = h.cubes.kick(p.x, p.y, p.z, 0.13, 0.35); n += Math.min(10, k * 0.25); }
    if (n) { const g = Math.min(0.3, 0.06 + 0.03 * n) * Math.min(1.3, 0.6 + (e.gain ?? 0.6)); this.sound('play', 'glass_crunch', { at: new THREE.Vector3(p.x, p.y + 0.02, p.z), gain: g }); this.sound('impact', 'glass', e.mat ?? 'wood', 0.02 + m * 0.4, new THREE.Vector3(p.x, p.y + 0.01, p.z)); }
  }

  // ================================================================ the house around it
  sound(what, ...a) { try { this.sys.audio?.[what]?.(...a); } catch (e) { this.phys.report(`audio.${what}`, e); } }
  noise(u, job, broke, first) {
    const { at, dir } = job, big = clamp(u.area / 0.6, 0.15, 1); this.sound('impact', 'glass', job.by?.mat ?? 'wood', 0.4 + job.speed * 0.1, at);
    if (!broke) { this.sound('play', u.kind === 'mirror' ? 'mirror_crack' : 'pane_crack', { at, gain: 0.2 }); return; }
    if (u.K.cubes) { this.sound('play', 'tempered_crumble', { at, gain: 0.55 + 0.45 * big }); this.sound('play', 'tempered_rain', { at: u.centre.clone(), gain: 0.5 }); } else this.sound('play', { bulb: 'bulb_pop', screen: 'screen_crack', mirror: 'mirror_break' }[u.kind] ?? 'pane_break', { at, gain: (u.kind === 'bulb' ? 0.35 : u.kind === 'screen' ? 0.3 : 0.45) + 0.5 * big });
    if (u.kind === 'screen') return; const k = u.kind === 'bulb' ? 24 : 40 + 70 * big, v = clamp(job.speed * 0.3, 0.8, 3.2), fx = this.sys.fx, to = u.through && job.all ? dir : _u.copy(dir).multiplyScalar(-1).clone(); try { fx?.glassDust?.({ at: at.clone().addScaledVector(to, 0.02), count: Math.round(k), speed: v, dir: to, spread: 1.1 }); if (first && k > 40) fx?.glassDust?.({ at: at.clone().addScaledVector(to, -0.03), count: Math.round(k * 0.3), speed: v * 0.45, dir: to.clone().multiplyScalar(-1), spread: 1.3 }); } catch (e) { this.phys.report('fx', e); }
  }
  /** Air and the sounds of the garden come in. */
  open(u, yes) {
    let id = null; for (let n = u.mesh; n && !id; n = n.parent) { const s = n.userData?.id ?? n.name ?? ''; if (/^(win|door|sky|garage)_/i.test(s)) id = n; } if (!id || !u.through) return; let top = id; for (let n = id; n; n = n.parent) if (/^(win|door|sky|garage)_/i.test(n.userData?.id ?? '')) top = n; const name = top.userData?.id ?? top.name, outside = !/^door/.test(name) || /patio|front|back|garage/.test(name);
    if (outside) this.sys.events?.emit?.('opening', { id: `${name}:pane:${u.id}`, kind: 'window', node: this.marker(u), open01: yes ? clamp(0.25 + u.area * 0.5, 0.25, 0.9) : 0, broken: yes });
    const space = this.sys.audio?.space; if (!space?.links) return; if (!space.panes) { space.panes = true; const plain = space.open.bind(space); space.open = (l) => Math.max(plain(l), l.p.broken ?? 0); }
    const l = space.links.find((x) => { for (let n = u.mesh; n; n = n.parent) if (n.userData?.id && n.userData.id === (x.p.door ?? x.p.id)) return true; return false; }); if (!l) return; l.p.panes ??= new Map(); if (yes) l.p.panes.set(u.id, u.area); else l.p.panes.delete(u.id); let a = 0; for (const x of l.p.panes.values()) a += x; l.p.broken = clamp(a / l.S, 0, 1);
  }
  /** Loose things that leaned on the pane or lie on its rail. */
  wake(u) { const b = u.bb, h = Math.max(b.x1 - b.x0, b.y1 - b.y0) / 2 + 0.05; for (const r of this.phys.near(u.centre, { x: h, y: h, z: h })) if ((r.kind === 'prop' || r.kind === 'shard') && live(r.body)) r.body.wakeUp(); u.rec?.joint?.wake?.(); }
  /** The collider of a sash is one box: replace it by boxes around the holes. No holes: the box again. */
  split(cov) {
    const phys = this.phys, R = phys.R, rec = cov.rec, hs = rec.joint?.hs ?? {}; for (const c of cov.made) { phys.recs.delete(c.handle); rec.colliders = (rec.colliders ?? []).filter((x) => x !== c); if (c.isValid()) phys.world.removeCollider(c, true); } cov.made = [];
    const holes = [...cov.holes.values()], { i, j, k } = holes[0] ?? { i: 0, j: 1, k: 2 }, H = cov.half, boxes = holes.length ? rectsAround({ x0: -H[i], x1: H[i], y0: -H[j], y1: H[j] }, holes.filter((h) => h.k === k).map((h) => h.rect)) : [{ x0: -H[i], x1: H[i], y0: -H[j], y1: H[j] }];
    for (const b of boxes) { const half = [0, 0, 0], c = [0, 0, 0]; half[k] = H[k]; half[i] = (b.x1 - b.x0) / 2; half[j] = (b.y1 - b.y0) / 2; c[i] = (b.x0 + b.x1) / 2; c[j] = (b.y0 + b.y1) / 2; const pos = new THREE.Vector3(...c).applyQuaternion(cov.rot).add(cov.pos), col = phys.world.createCollider(phys.desc([{ shape: new R.Cuboid(...half), pos, rot: cov.rot }], rec.mat, hs, cov.groups).setDensity(0), cov.body ?? phys.ground); phys.rec(col, rec); cov.made.push(col); }
  }
  /** Takes the triangles of all sheets that are not whole out of the mesh. The attributes stay shared with the other windows of the same kind. */
  hide(u) {
    const mesh = u.mesh, all = [...this.units].filter((x) => x.mesh === mesh), gone = new Set(all.flatMap((x) => x.sheets.filter((s) => s.was).flatMap((s) => s.tris))), whole = u.whole, old = mesh.geometry; if (!all.includes(u)) for (const s of u.sheets) if (s.was) for (const t of s.tris) gone.add(t);
    if (!gone.size) { if (old !== whole) { mesh.geometry = whole; drop(old); } mesh.visible = u.shown ?? mesh.visible; return; }
    const ix = whole.index, n = ix ? ix.count : whole.attributes.position.count, I = []; for (let i = 0; i < n; i += 3) if (!gone.has(i)) for (let k = 0; k < 3; k++) I.push(ix ? ix.getX(i + k) : i + k); if (mesh.hsRec?.batched || (!I.length && u.K.shell)) { u.shown ??= mesh.visible; mesh.visible = false; this.sys.world?.touch?.(mesh); if (u.K.shell) return; }
    const g = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(whole.attributes)) g.setAttribute(k, a); g.setIndex(I.length ? I : [0, 0, 0]); if (!whole.boundingSphere) whole.computeBoundingSphere(); g.boundingSphere = whole.boundingSphere.clone(); g.boundingBox = whole.boundingBox?.clone() ?? null; mesh.geometry = g; if (old !== whole) drop(old);
  }
  /** A broken display: what drew on it stops, and nobody can switch it on. */
  kill(u) {
    u.dead = []; const reg = this.sys.interact?.registry?.byNode; if (!reg) return; for (let n = u.mesh; n; n = n.parent) for (const inst of reg.get(n) ?? []) {
      if (typeof inst.power !== 'function') continue; try { inst.power(false); } catch (e) { this.phys.report('screen off', e); } const keep = ['power', 'interact', 'prompt', 'key'].filter((k) => k in inst).map((k) => [k, Object.getOwnPropertyDescriptor(inst, k)]); inst.power = () => {}; if ('interact' in inst) inst.interact = () => false; if ('prompt' in inst) inst.prompt = () => null; if ('key' in inst) inst.key = () => {}; u.dead.push([inst, keep]);
    }
  }
  /** One bulb less: the light group gets weaker by its share, a single one stays dark. */
  dim(u, dead) {
    let id = null; for (let n = u.mesh; n && !id; n = n.parent) id = hsOf(n).group ?? n.userData?.group ?? null; if (!id) { let root = u.mesh; for (let n = u.mesh; n && !n.isScene; n = n.parent) if (n.userData?.asset) { root = n; break; } root.traverse((n) => { const l = hsOf(n).light; if (!id && l && typeof l === 'object') id = l.group ?? null; }); }
    if (!!u.dark === dead) return; u.dark = dead; const L = id && this.sys.lights?.group?.(id); if (!L) return; if (!L.paneSet) { let all = 0; for (const x of this.units) if (x.kind === 'bulb' && x.room === u.room) { for (let n = x.mesh; n; n = n.parent) if ((hsOf(n).group ?? n.userData?.group) === id) { all++; break; } } L.paneAll = Math.max(1, all); L.paneDead = 0; L.paneWant = L.goal ?? L.level ?? 0; const set = L.set.bind(L); L.paneSet = set; L.set = (level, fade, by) => { L.paneWant = +level || 0; return set(L.paneWant * Math.sqrt(1 - L.paneDead / L.paneAll), fade, by); }; }
    L.paneDead = clamp(L.paneDead + (dead ? 1 : -1), 0, L.paneAll); L.paneSet(L.paneWant * Math.sqrt(1 - L.paneDead / L.paneAll), 0.03, 'pane');
  }

  // ================================================================ whole again
  repair(u) {
    if (!u.sheets.some((s) => s.state)) return false; const broke = u.sheets.every((s) => s.state === 2); for (const s of u.sheets) { s.rest?.kill(); s.rest = null; if (s.heap) { s.heap.cubes.dispose(); this.heaps.delete(s.heap); s.heap = null; } s.state = 0; s.was = false; }
    for (const b of [...this.breaks]) if (b.u === u || b.u.own === u) { this.running.delete(b); this.untooth(b); for (const r of [...this.pieces]) if (r.piece.b === b) { if (r.held) this.sys.grab?.drop?.(); this.phys.forget(r); } b.rest = null; this.close(b); }
    if (u.cover?.holes.delete(u)) { this.split(u.cover); this.wake(u); } if (broke) this.open(u, false); this.hide(u); if (u.kind === 'bulb') this.dim(u, false); if (u.ball?.isValid()) u.ball.setEnabled(true);
    for (const [inst, keep] of u.dead ?? []) for (const [k, d] of keep) { delete inst[k]; if (d) Object.defineProperty(inst, k, d); } u.dead = null; u.plan = null; u.limit = u.fresh ?? u.limit; this.memory.delete(u.id); this.todo = this.todo.filter((j) => j.u !== u); this.waits = this.waits.filter(([j]) => j.u !== u); this.late = this.late.filter(([j]) => j.u !== u); this.after = this.after.filter((x) => x.u !== u); this.sys.events?.emit?.('pane', { id: u.id, kind: u.kind, state: 'repaired', node: u.mesh, point: this.pose(u).centre.clone(), room: u.room }); return true;
  }
  repairAll() { let n = 0; this.memory.clear(); for (const u of [...this.units]) if (this.repair(u)) n++; return n; }
  /** A room that was away comes back: its broken panes are still broken, only what lay on the floor is gone. */
  recall(u, m) { const plan = u.sheets.map((s, i) => ({ sheet: s, mode: m.sheets[i] === 2 ? 'break' : 'crack', power: 2, state: m.sheets[i] })).filter((p) => p.state); for (const p of plan) p.sheet.state = p.state; if (plan.length) this.todo.push({ u, plan, x: m.x, y: m.y, sign: m.sign, speed: 5, sev: u.limit * 2, hole: 0.03, all: u.sheets.every((s) => s.state === 2), by: null, silent: true }); }
  /** Before physics takes a room away. What hangs on a loose thing stays with it, see gone() and rehome(). */
  unload(room) {
    if (room === undefined || room === null) return; for (const g of this.scans) if (g.room === room && g.way) this.rehearsed.delete(g.way); this.scans = this.scans.filter((g) => g.room !== room);
    for (const u of [...this.units]) if (u.room === room && !(u.rec?.kind === 'prop' && u.rec.body)) this.dismiss(u, true);
  }
  /** After it: a picture that was carried to another room belongs there now, with its cracks. */
  rehome(room) { if (room !== undefined && room !== null) for (const u of this.units) if (u.room === room) u.room = u.rec?.room ?? null; }
  /** A loose thing with glass in it leaves the world. Glass that was told to break in this moment (a picture frame that falls apart) still falls. */
  gone(r) {
    const set = [...this.byRec.get(r)]; if (this.leaving === null) for (const u of set) if (this.busy(u)) { u.orphan = true; this.pose(u); u.drift = r.lv.clone(); u.rec = null; }
    this.byRec.delete(r); for (const u of set) if (!u.orphan) this.dismiss(u, this.leaving !== null);
  }
  /** Is it just breaking? */
  busy(u) { return this.after.some((x) => x.u === u) || this.waits.some(([j]) => j.u === u) || this.todo.some((j) => j.u === u) || this.late.some(([j]) => j.u === u) || [...this.running].some((b) => u0(b) === u); }
  /** Forgets a pane. swept: with every piece of it that lies around, except what somebody holds. */
  dismiss(u, swept = false) {
    if (!this.units.delete(u)) return;
    for (const s of u.sheets) { s.rest?.kill(); s.rest = null; if (s.heap && swept) { s.heap.cubes.dispose(); this.heaps.delete(s.heap); s.heap = null; } }
    for (const b of [...this.breaks]) if (u0(b) === u) { this.running.delete(b); if (swept) for (const r of [...this.pieces]) if (r.piece.b === b && !r.held) this.phys.forget(r); if (b.left <= 0) this.close(b); }
    if (u.mesh.geometry !== u.whole) { const g = u.mesh.geometry; u.mesh.geometry = u.whole; drop(g); } if (u.shown !== undefined) u.mesh.visible = u.shown; u.marker?.removeFromParent(); const set = this.byRec.get(u.rec); set?.delete(u); if (set && !set.size) this.byRec.delete(u.rec); if (u.cover) this.covers.delete(u.cover.handle);
    const other = (j) => j.u !== u; this.todo = this.todo.filter(other); this.waits = this.waits.filter(([j]) => other(j)); this.late = this.late.filter(([j]) => other(j)); this.work = this.work.filter(other); this.after = this.after.filter(other);
  }
  /** The shaders of broken glass are built with the first room, behind the loading screen, not with the first broken window. */
  warm(mesh) {
    if (!mesh || !this.sys.renderer) return; this.warmed = true; const L = this.looks, piece = { poly: [{ x: 0, y: 0 }, { x: 0.01, y: 0 }, { x: 0, y: 0.01 }], area: 5e-5, c: { x: 0.003, y: 0.003 } }, s = solid(piece, -0.001, 0.001), at = mesh.getWorldPosition(new THREE.Vector3()), face = L.glass(mesh), edge = L.of('pane_edge', mesh), size = { face: [6, 6], edge: [36, 54] };
    const loose = new Loose(1, size, { face: L.batched(face), edge: L.batched(edge) }), rest = new Rest([{ solid: s, at: [0, 0, 0] }], { face, edge }), cubes = new Cubes(1, this.crumbs(mesh)).show(this.sys.scene, at), tiny = _m.makeScale(1e-4, 1e-4, 1e-4).setPosition(at).clone(); loose.show(this.sys.scene, at); loose.add(loose.store(s), tiny); cubes.pos.set([at.x, at.y, at.z]); cubes.rot.set([0, 0, 0, 1]); cubes.size.fill(1e-5); cubes.write(0); cubes.part(0); cubes.write(0); rest.group.matrix.copy(tiny); this.sys.scene.add(rest.group); rest.group.updateMatrixWorld(true); this.warmFor = { n: 6, end() { loose.dispose(); rest.dispose(); cubes.dispose(); } };
  }
}

const boxOf = (H) => { const b = { x0: Infinity, x1: -Infinity, y0: Infinity, y1: -Infinity }; for (const p of H) { b.x0 = Math.min(b.x0, p.x); b.x1 = Math.max(b.x1, p.x); b.y0 = Math.min(b.y0, p.y); b.y1 = Math.max(b.y1, p.y); } return b; };
/** Do two flat faces lie on top of each other (seen along their normal) and close together? */
function near(u, f) {
  const s = Math.sign(u.n.dot(f.n)), lo = s > 0 ? f.lo : -f.hi, hi = s > 0 ? f.hi : -f.lo; let gap = Infinity; for (const q of u.faces) gap = Math.min(gap, Math.max(lo - q.hi, q.lo - hi)); if (gap > 0.045) return false;
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity; for (const p of f.H) { _v.copy(f.x).multiplyScalar(p.x).addScaledVector(f.y, p.y); const x = _v.dot(u.x), y = _v.dot(u.y); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  const w = Math.min(x1, u.bb.x1) - Math.max(x0, u.bb.x0), h = Math.min(y1, u.bb.y1) - Math.max(y0, u.bb.y0); return w > 0 && h > 0 && w * h > 0.6 * Math.min((x1 - x0) * (y1 - y0), (u.bb.x1 - u.bb.x0) * (u.bb.y1 - u.bb.y0));
}
/** The pane a break belongs to: the lumps of tempered glass have a stand-in. */
const u0 = (b) => b.u.own ?? b.u;
const pathOf = (n) => { const out = []; for (let o = n; o && !o.isScene && !o.userData?.room; o = o.parent) out.unshift(o.name || o.parent?.children.indexOf(o)); return out.join('/'); };
/** Frees the index of a re-indexed geometry, never the attributes it shares. */
function drop(g) { for (const k of Object.keys(g.attributes)) g.deleteAttribute(k); g.dispose(); }
