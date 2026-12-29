// Sitting and lying: which places there are, how a body gets there and out again, and what it can do there.
//   seats of the house    nodes with {"seat": true} (origin on the seat, local -Y in Blender = where one looks, hs.eye = eye height above it);
//                         {"lie": true} next to it = origin at the back of the head, -Y towards the feet
//   furniture without     beds, benches, toilets, tubs ... get such nodes by their shape when their room is loaded
//   anything else         spotAt(): the edge of whatever is there, a stair, a wall, the floor
import * as THREE from 'three';
import { wayTo } from './player_way.js';

const UP = new THREE.Vector3(0, 1, 0), TAU = Math.PI * 2;
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x), ease = (t) => t * t * (3 - 2 * t), smooth = (a, b, t) => ease(clamp((t - a) / (b - a))), bell = (t) => Math.sin(Math.PI * clamp(t)) ** 2;
const turnTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));
/** Eye heights above the seat when the metadata say nothing. */
const EYE_SEAT = 0.74, EYE_LIE = 0.17;
/** Seconds: sitting down, getting up, sliding to the next place, lying down, sitting up. */
const SIT = 0.92, OUT = 0.86, SHIFT = 0.72, LIE = 1.15, RISE = 0.85;
/** Nobody turns around faster than this while sitting down, rad/s. */
const TURN = 2.7;
/** Upright enough to sit on: cosine of 18 degrees. */
const UPRIGHT = 0.95;
/** Hold a direction this long on a chair that slides: the person gets up instead. */
const HOLD = 0.55;
const RADII = [0.42, 0.52, 0.64, 0.8, 1, 1.25, 1.55, 1.9];
const FURNITURE = /(^|[_/])(bed|bunk|daybed|futon|bench|stool|ottoman|pouf|hassock|footstool|settee|chair|armchair|recliner|sofa|couch|loveseat|sectional|chaise|lounger|toilet|tub|bathtub|bean_?bag|window_seat|hearth)([_0-9]|$)/, NOT = /bedding|bedside|(table|lamp|skirt|frame|rail|cover|cushion|pillow|throw|filler|faucet|mat|paper|brush)([_0-9]|$)|(garden|flower|plant|planting|raised|g)_?bed/;
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _q = new THREE.Quaternion(), _m = new THREE.Matrix4(), _box = new THREE.Box3(), _one = new THREE.Box3();
const firm = (r) => r.kind === 'static' || r.kind === 'joint', plain = (r) => r.kind === 'static' || r.kind === 'joint' || (r.kind === 'prop' && r.mass > 6);

export class Seats {
  /** me: what player.js lends: {p, phys, sys, soft, eyeTall, tall, low, fits(x, y, z, height, skip), floorAt(x, z, from, depth, skip), meets(x, y, z, low, own), put(x, y, z), steps(metres), foot(gain), shove(h), climbing(), pushing()} */
  constructor(me) {
    this.me = me; this.now = null; this.queue = []; this.seg = null; this.fallen = []; this.todo = []; this.bow = 0; this.forward = 0; this.sinkX = this.sinkV = 0; this.heldFor = 0; this.scoot = 0; this.slide = null; this.after = null; this.want = null; this.dir = new THREE.Vector3(); this.from = new THREE.Vector3(); this.goal = new THREE.Vector3(); this.tick = this.looks = 0;
    this.loose = [];                                          // nodes of places that are no seats of the house, see lay()
  }
  get active() { return !!this.now; }
  /** Sitting still, nothing of the movement left. */
  get settled() { return !!this.now && !this.seg; }

  // ================================================================ places
  /** Everything about a seat now, or null when nobody can sit there: it lies on its side, somebody carries it, it still moves. */
  resolve(node) {
    const { phys } = this.me, hs = phys.hs(node); node.updateWorldMatrix(true, false); const s = { node, hs, lie: !!hs.lie, eye: hs.eye ?? (hs.lie ? EYE_LIE : EYE_SEAT), pos: new THREE.Vector3(), fwd: new THREE.Vector3(), rec: null, joint: null, soft: null, rolls: false, flat: !!hs.flat, low: 0, back: null };
    node.getWorldQuaternion(_q); if (_a.copy(UP).applyQuaternion(_q).y < UPRIGHT) return null;
    for (let n = node; n; n = n.parent) { const r = phys.byNode.get(n); if (r?.kind === 'prop') { s.rec = r; break; } if (r?.kind === 'joint') { s.joint ??= r.joint; } }
    if (s.rec && (s.rec.held || !s.rec.body || (s.rec.awake && s.rec.lv.length() > 0.5))) return null;
    if (s.rec) { const h = s.rec.hs; s.rolls = !!(h.casters || h.rolls === 'casters'); }
    this.track(s, true); if (!s.rec && !s.joint && !s.lie) { const f = this.me.floorAt(s.pos.x, s.pos.z, s.pos.y + 0.12, 0.45); if (f && f.y < s.pos.y - 0.06) { s.low = s.pos.y - f.y; s.pos.y = f.y; } }      // the cushion was taken away: one sits on the frame
    s.soft = this.me.softAt(s.pos); return s;
  }
  /** Where the seat is now: a chair may slide or roll. A swing hangs from a joint: its own behaviour moves the view, here it stays at rest. */
  track(s, first = false) {
    if (s.joint && !s.rec && !first) return; const m = s.node.updateWorldMatrix(true, false) ?? s.node.matrixWorld, e = s.node.matrixWorld.elements; void m; s.pos.set(e[12], e[13] - s.low, e[14]);
    s.fwd.set(0, 0, 1).transformDirection(s.node.matrixWorld);
    if (first && s.joint && !s.rec && Math.abs(s.joint.value ?? 0) > 0.3 && s.joint.kind === 'hinge' && s.joint.updateFrame) { const j = s.joint; j.updateFrame(); const o = j.node.getWorldPosition(_b), a = (j.home ?? 0) - j.q; s.pos.sub(o).applyAxisAngle(j.A, a).add(o); s.fwd.applyAxisAngle(j.A, a); }
    s.fwd.y = 0; if (s.fwd.lengthSq() < 1e-6) s.fwd.set(0, 0, 1); s.fwd.normalize();
  }
  yawOf(s) { return Math.atan2(-s.fwd.x, -s.fwd.z); }
  /** Eye point on a seat for the way the head is turned: the eyes sit in front of the neck, and a person can lean forward. */
  eyeOf(s, yaw, out) {
    out.copy(s.pos); out.y += s.eye; if (s.lie) return out.addScaledVector(s.fwd, 0.02); const x = -Math.sin(yaw), z = -Math.cos(yaw), f = 0.08 + 0.30 * this.forward;
    out.addScaledVector(s.fwd, -0.02); out.x += x * f; out.z += z * f; out.y -= 0.075 * this.forward; return out;
  }

  /** A place to stand next to a seat: the nearest free floor, `prefer` first. skip: the chair itself does not count as an obstacle. */
  exit(s, prefer, skip = null) {
    const { me } = this, base = Math.atan2(prefer.z, prefer.x), y = s.pos.y - (s.lie ? 0.1 : 0); let best = null;
    if (s.flat) for (const q of [0, 0.12, 0.24, 0.36]) { const x = s.pos.x + s.fwd.x * q, z = s.pos.z + s.fwd.z * q, f = me.floorAt(x, z, y + 0.2, 0.7, skip); if (f && f.y < y + 0.06 && me.fits(x, f.y, z, me.tall, skip)) return { x, y: f.y, z, low: false, score: 0, r: 0 }; }     // from the floor one gets up where one sits
    for (const r of RADII) {
      if (best && best.score < r) break;
      for (let i = 0; i < 16; i++) {
        const off = ((i + 1) >> 1) * (i & 1 ? 1 : -1) * (TAU / 16), a = base + off, score = r + 0.5 * (Math.abs(off) / Math.PI); if (best && score >= best.score) continue;
        const x = s.pos.x + Math.cos(a) * r, z = s.pos.z + Math.sin(a) * r, f = me.floorAt(x, z, y + (s.flat ? 0.5 : 0.25), 1.7, skip); if (!f || f.y > y + (s.flat ? 0.45 : -0.1)) continue; const fy = f.y, c = me.floorAt(x, z, fy + 0.1, 0.16, skip, true); if (!c) continue; f.y = fy;        // the foot has to stand, not to hang on an edge
       
        let low = false; if (!me.fits(x, f.y, z, me.tall, skip)) { if (!me.fits(x, f.y, z, me.low, skip)) continue; low = true; } if (low && best) continue;
        if (this.wall(s, x, z, r, skip)) continue; best = { x, y: f.y, z, low, score: score + (low ? 0.8 : 0), r };
      }
    }
    return best;
  }
  /** Is something solid between the seat and that place, at the height of the thighs or the chest? */
  wall(s, x, z, r, skip) {
    for (const up of [0.27, 0.62]) { _a.set(s.pos.x, s.pos.y + up, s.pos.z); _b.set((x - s.pos.x) / r, 0, (z - s.pos.z) / r); if (this.me.sweep(_a, _b, r, 0.1, skip)) return true; }
    return false;
  }
  /** A chair that stands too close to a table: how far it has to go back so that somebody can stand in front of it. */
  slideBack(s) {
    if (!s.rec || s.rec.held) return null; const { me } = this, f = me.floorAt(s.pos.x, s.pos.z, s.pos.y - 0.02, 1.2, s.rec); if (!f) return null;
    for (let q = 0; q < 0.45; q += 0.07) {
      const x = s.pos.x - s.fwd.x * q, z = s.pos.z - s.fwd.z * q; if (!me.fits(x, f.y, z, me.tall, s.rec)) continue; const d = q + 0.43;
      _a.set(s.pos.x, s.pos.y + 0.1, s.pos.z); _b.copy(s.fwd).negate(); if (me.sweep(_a, _b, d + 0.12, 0.16, s.rec)) return null; return { x, y: f.y, z, low: false, slide: d };
    }
    return null;
  }
  /** Where the person stands before sitting down or after getting up. */
  wayOut(s, prefer) {
    const near = this.exit(s, prefer, null); if (near && near.score < 0.8) return near;
    const pulled = s.lie ? null : this.slideBack(s); if (pulled) return pulled; if (near) return near;
    const b = s.back; return b && this.me.fits(b.x, b.y, b.z, this.me.tall, null) ? { x: b.x, y: b.y, z: b.z, low: false } : null;
  }

  // ================================================================ sitting down
  /** Walks to a seat, turns around and sits down. False when that is not possible now. same: a place on the furniture one already sits on. */
  sit(node, same = false) {
    const { me } = this, { p, sys } = me; if (!node || this.seg || (!this.now && (!p.grounded || me.climbing()))) return false; if (this.now?.node === node) return false;
    const s = this.resolve(node); if (!s || this.taken(s)) return false; const was = this.now, target = this.yawOf(s), look = s.hs.look !== false; let turn = look ? turnTo(p.yaw, target) : 0;
    this.queue.length = 0; this.after = null; const pitchTo = look ? (s.lie ? 0.42 : -0.05) : null;
    if (was) {                                                             // to the next place, or lie down where one sits
      if (!same && this.rootOf(node) !== this.rootOf(was.node)) { const up = this.stand(_c.copy(s.pos).sub(was.pos).setY(0).normalize().clone()); if (up) this.want = node; return up; }      // another chair: get up, go there, sit down
      if (_a.copy(s.pos).sub(was.pos).length() > 1.7) return false; s.back = was.back; s.via = s.lie ? { pos: was.pos.clone(), fwd: was.fwd.clone(), eye: was.eye } : null; const T = s.lie ? LIE : SHIFT;
      this.queue.push({ kind: s.lie ? 'lie' : 'shift', T: Math.max(T, Math.abs(turn) / TURN), turn, pitch: pitchTo }); this.sound(was, 0.35);
    } else {
      s.back = p.position.clone(); const a = this.wayOut(s, s.lie ? _c.set(p.position.x - s.pos.x, 0, p.position.z - s.pos.z).normalize().clone() : s.fwd); if (!a) return false;
      const d = Math.hypot(a.x - p.position.x, a.z - p.position.z); if (d > 2.8 || (d > 0.3 && me.phys.raycast(_a.set(p.position.x, p.position.y + 1.2, p.position.z), _b.set(a.x - p.position.x, 0, a.z - p.position.z), d, { filter: firm }))) return false;       // a wall in between: that is another room
      const way = d > 0.06 ? wayTo(me, p.position, a, { low: a.low, own: a.slide ? s.rec : null, rim: s.flat }) : null; if (d > 0.3 && !way) return false;       // nobody goes through a table
      const wait = Math.max(0, Math.abs(turn) / TURN - SIT), walk = Math.max(d > 0.06 ? clamp((way?.long ?? d) / 1.35, 0.22, 3.2) : 0, wait, a.slide ? 0.55 : 0), first = walk > 0 ? turn * (walk / (walk + SIT)) : 0;
      if (walk > 0) this.queue.push({ kind: 'walk', T: walk, turn: first, to: new THREE.Vector3(a.x, a.y, a.z), way, start: p.position.clone(), d: way?.long ?? d, pitch: null, held: true });
      if (a.slide) { this.pull(s, -a.slide, 0.5); this.after = { d: a.slide * 0.86, T: 0.65 }; }
      if (s.lie) { s.via = { pos: new THREE.Vector3(a.x, s.pos.y, a.z).lerp(s.pos, 0.42), fwd: new THREE.Vector3(a.x - s.pos.x, 0, a.z - s.pos.z).normalize(), eye: EYE_SEAT }; this.queue.push({ kind: 'sit', T: SIT, turn: (turn - first) * 0.3, via: true, pitch: -0.05 }, { kind: 'lie', T: LIE, turn: (turn - first) * 0.7, pitch: pitchTo }); }
      else this.queue.push({ kind: 'sit', T: Math.max(SIT, Math.abs(turn - first) / TURN), turn: turn - first, pitch: pitchTo });
    }
    this.weigh(was, 0); this.now = s; p.seated = node; p.velocity.set(0, 0, 0); this.heldFor = 0; this.told = false; this.forward = was ? this.forward : 0; this.tidy(); this.next(); return true;
  }
  /** Something that is no cushion stands or lies where the body would be: a crate, a pot, a bag. */
  taken(s) {
    for (const r of this.me.phys.near(_a.set(s.pos.x, s.pos.y + 0.3, s.pos.z), { x: 0.16, y: 0.22, z: 0.16 })) if (r.kind === 'prop' && r !== s.rec && !r.held && r.mass > 1.8 && r.mat !== 'fabric' && r.mat !== 'foam' && Math.hypot(r.p1.x - s.pos.x, r.p1.z - s.pos.z) < 0.24 && this.me.floorAt(r.p1.x, r.p1.z, r.p1.y, 0.6, r)?.y > s.pos.y - 0.1) return true;
    return false;
  }
  /** Lies down from the seat, when the furniture is long enough. */
  lieDown() {
    const s = this.now; if (!s || s.lie || this.seg) return false; const { phys } = this.me; let best = null, d = 1.5;
    for (const x of phys.seats) if (x.hs.lie && this.rootOf(x.node) === this.rootOf(s.node)) { const l = x.node.getWorldPosition(_a).distanceTo(s.pos); if (l < d) { d = l; best = x.node; } }
    if (best) return this.sit(best, true); const spot = this.lieHere(s); return spot ? this.sit(spot, true) : false;
  }
  /** Room to lie on both sides of a seat (sofa, bench, hammock): the head goes to the shorter side. At the end of a lounger one leans straight back. */
  lieHere(s) {
    const { me } = this, side = _c.set(s.fwd.z, 0, -s.fwd.x), free = [0, 0]; if (s.rec && s.rec.radius < 0.75) return null;
    const along = (d) => { for (const i of [0, 1]) { const k = i ? 1 : -1; free[i] = 0; for (let r = 0.12; r < 1.9; r += 0.12) { const f = me.floorAt(s.pos.x + d.x * r * k, s.pos.z + d.z * r * k, s.pos.y + 0.35, 0.5, null); if (!f || Math.abs(f.y - s.pos.y) > 0.1) break; free[i] = r; } } return free[0] + free[1] >= 1.35; };
    if (!along(side)) { if (!along(s.fwd)) return null; const back = clamp(1.65 - free[1], 0, free[0] - 0.12); return this.lay(s.pos.x - s.fwd.x * back, s.pos.y + 0.07, s.pos.z - s.fwd.z * back, s.fwd.clone(), { seat: true, lie: true, eye: EYE_LIE + 0.02 }); }
    const k = free[0] < free[1] ? -1 : 1, head = Math.min(free[k < 0 ? 0 : 1], 1.05) - 0.12, dir = side.clone().multiplyScalar(-k);
    return this.lay(s.pos.x + side.x * k * head, s.pos.y + 0.07, s.pos.z + side.z * k * head, dir, { seat: true, lie: true, eye: EYE_LIE + 0.02 });
  }
  /** A node for a place that belongs to no furniture. It lives as long as somebody is there. */
  lay(x, y, z, fwd, hs) { const n = new THREE.Object3D(); n.name = 'seat_free'; n.userData = { hs }; n.position.set(x, y, z); n.quaternion.setFromAxisAngle(UP, Math.atan2(fwd.x, fwd.z)); this.me.sys.scene.add(n); n.updateMatrix(); n.updateMatrixWorld(true); this.loose.push(n); return n; }
  tidy() { for (const n of this.loose) if (n !== this.now?.node) n.removeFromParent(); this.loose = this.loose.filter((n) => n.parent); }
  rootOf(node) { let r = node; for (let n = node; n && !n.isScene; n = n.parent) if (n.userData?.asset || n.userData?.id) { r = n; if (n.userData.asset) break; } return r; }

  /** Sits down on whatever is at that point: the edge of a stair or a low wall, or the floor itself. */
  sitAt(point) {
    if (this.now) return false; const spot = this.spotAt(point); if (!spot) return false;
    const ok = this.sit(this.lay(spot.x, spot.y, spot.z, spot.fwd, { seat: true, eye: spot.floor ? 0.72 : 0.75, flat: spot.floor || spot.drop < 0.3 })); if (!ok) this.tidy(); return ok;
  }
  /** What a body would do with a surface: {x, y, z, fwd, floor, drop}. person: false = only the shape counts (finding the seats of a sofa). */
  spotAt(point, person = true) {
    const { me } = this, { p } = me, f = me.floorAt(point.x, point.z, point.y + 0.12, 0.4, null); if (!f) return null; const y = f.y, N = 16, edge = new Float32Array(N).fill(9), drop = new Float32Array(N), back = new Float32Array(N);
    if (me.over(point.x, y, point.z, 0.5, 0.86)) return null;
    for (let i = 0; i < N; i++) { const a = (i / N) * TAU, cx = Math.cos(a), cz = Math.sin(a); for (let r = 0.09; r < 0.62; r += 0.08) { const x = point.x + cx * r, z = point.z + cz * r, g = me.floorAt(x, z, y + 0.34, 1.6, null, true), l = g ? g.y : me.inside(x, y + 0.34, z) ? y + 1 : y - 1.3; if (l > y + 0.16) { back[i] = 1 - r; break; } if (l < y - 0.12) { edge[i] = r; drop[i] = y - l; break; } } }
    let best = -1, score = 0; const tx = p.position.x - point.x, tz = p.position.z - point.z, tl = Math.hypot(tx, tz) || 1;
    for (let i = 0; i < N; i++) {
      if (edge[i] > 1) continue; const a = (i / N) * TAU, l = (i + N - 1) % N, r = (i + 1) % N, o = (i + N / 2) % N; let v = 1.2 - edge[i] * 1.1 + (edge[l] < 1 ? 0.3 - Math.max(0, edge[l] - edge[i]) : 0) + (edge[r] < 1 ? 0.3 - Math.max(0, edge[r] - edge[i]) : 0) + 0.5 * back[o] + 0.25 * (back[(o + 1) % N] + back[(o + N - 1) % N]); if (drop[i] > 1.2) v -= 1; if (person) v += 0.55 * ((Math.cos(a) * tx + Math.sin(a) * tz) / tl);
      if (v > score) { score = v; best = i; }
    }
    if (best >= 0) { const a = (best / N) * TAU, fwd = new THREE.Vector3(Math.cos(a), 0, Math.sin(a)), at = Math.max(edge[best] - 0.04 - 0.2, -0.12); return { x: point.x + fwd.x * at, y, z: point.z + fwd.z * at, fwd, floor: false, drop: drop[best] }; }
    if (Math.abs(y - p.position.y) > 0.1) return null; const fwd = p.forward(new THREE.Vector3()).setY(0).normalize(); return { x: p.position.x, y: p.position.y, z: p.position.z, fwd, floor: true, drop: 0 };
  }

  // ================================================================ getting up
  /** Gets up, towards `dir` when there is room. force: something happened to the seat. */
  stand(dir = null, force = false) {
    const s = this.now, { me } = this, { p, sys } = me; if (!s || (this.seg && !force)) return false;
    const prefer = _c.copy(dir && dir.lengthSq() > 0.01 ? dir : s.lie && s.via ? s.via.fwd : s.fwd).clone(), a = this.wayOut(s, prefer) ?? (force ? { x: s.back.x, y: s.back.y, z: s.back.z, low: false } : null); if (!a) return false;
    this.queue.length = 0; this.seg = null; this.weigh(s, 0); if (a.slide) this.pull(s, -a.slide, 0.5); if (s.lie) this.queue.push({ kind: 'rise', T: RISE, turn: 0, pitch: Math.min(p.pitch, 0) });
    this.queue.push({ kind: 'out', T: a.slide ? OUT + 0.14 : OUT, turn: 0, pitch: null, to: new THREE.Vector3(a.x, a.y, a.z), low: a.low, wait: a.slide ? 0.2 : 0 }); this.sound(s, 0.3, true); this.sigh(0.4);
    sys.events?.emit('stand', { node: s.node }); p.seated = null; if (s.soft) me.dent(s.pos, 0); this.next(); return true;
  }
  /** Changes one's mind on the way to the seat: stands where the feet are. */
  halt() { const { me } = this, { x, y, z } = me.p.position, low = !me.fits(x, y, z, me.tall, null) && me.over(x, y, z, me.low, me.tall); this.drop(); me.put(x, y, z, low); }
  /** The seat is not there any more: its room was unloaded, or what one sat on without a seat of its own is gone. */
  lost(s) {
    let n = s.node; while (n.parent) n = n.parent; if (n !== this.me.sys.scene) return true;
    return !s.rec && (this.looks = (this.looks + 1) % 12) === 0 && this.loose.includes(s.node) && !this.me.floorAt(s.pos.x, s.pos.z, s.pos.y + 0.1, 0.35);
  }
  /** Moves the chair by d metres along where it looks, in T seconds, as legs do. */
  pull(s, d, T) { if (s.rec?.body) this.slide = { s, v: d / T, t: T }; }
  drop() { this.weigh(this.now, 0); if (this.now?.soft && this.me.p.seated) this.me.dent(this.now.pos, 0); this.now = null; this.seg = null; this.queue.length = 0; this.slide = this.after = this.want = null; this.me.p.seated = null; this.bow = 0; this.forward = 0; this.sinkX = this.sinkV = 0; this.tidy(); }

  // ================================================================ movement
  next() {
    const q = this.queue.shift() ?? null; this.seg = q; if (!q) { if (this.after && this.now) { this.pull(this.now, this.after.d, this.after.T); this.after = null; } return; }
    q.t = 0; q.hit = false; const eye = this.me.p.eye, cam = this.me.sys.camera?.position; this.from.copy(this.now?.joint && cam && cam.distanceTo(eye) < 0.6 ? cam : eye);   // a swing moves the view beyond the eye: go on from there
  }
  /** Eye and head during a movement. All curves: the weight goes forward first, then down (or up), the head nods with it. */
  move(dt, eye) {
    const { me } = this, { p } = me, s = this.now, g = this.seg, t0 = g.t; g.t = Math.min(1, g.t + dt / g.T); const t = g.t, E0 = this.from, E1 = this.goal;
    const k = ease(t), k0 = ease(t0); if (g.turn) p.yaw += g.turn * (k - k0); if (g.pitch !== null && k0 < 1) p.pitch += (g.pitch - p.pitch) * clamp((k - k0) / (1 - k0));
    if (g.kind === 'walk') {
      const v = (g.d * (k - k0)) / Math.max(dt, 1e-4), was = _c.copy(p.position); p.speed += (v - p.speed) * (1 - 0.75 ** (dt * 120)); me.steps(g.d * (k - k0)); if (g.way) g.way.at(k, p.position); else p.position.lerpVectors(g.start, g.to, k); p.velocity.subVectors(p.position, was).multiplyScalar(1 / Math.max(dt, 1e-3)).setY(0);
      eye.copy(E0).sub(g.start); eye.y -= me.eyeTall; eye.multiplyScalar(1 - k).add(p.position); eye.y += me.eyeTall; this.bow = 0;
    }
    else if (g.kind === 'sit' || g.kind === 'shift') {
      if (g.via) { E1.copy(s.via.pos); E1.y += s.via.eye; } else this.eyeOf(s, p.yaw, E1); const shift = g.kind === 'shift', b = bell(t / 0.92), f = g.via ? s.via.fwd : s.fwd;
      const flat = smooth(0.16, 0.95, t), down = smooth(0.09, 0.9, t); eye.set(E0.x + (E1.x - E0.x) * flat, E0.y + (E1.y - E0.y) * (shift ? k : down) + (shift ? 0.07 * bell(t) : -0.012 * b), E0.z + (E1.z - E0.z) * flat).addScaledVector(f, (shift ? 0.10 : 0.15) * b); this.bow = (shift ? 0.09 : 0.19) * b;
      if (!g.hit && t > 0.84) { g.hit = true; this.land(s, shift ? 0.6 : 1); }
    } else if (g.kind === 'lie') { this.eyeOf(s, p.yaw, E1); const flat = smooth(0, 0.92, t), down = smooth(0.12, 0.97, t); eye.set(E0.x + (E1.x - E0.x) * flat, E0.y + (E1.y - E0.y) * down, E0.z + (E1.z - E0.z) * flat); this.bow = -0.05 * bell(t); if (!g.hit && t > 0.8) { g.hit = true; this.land(s, 0.6); } }
    else if (g.kind === 'rise') { E1.copy(s.via?.pos ?? s.pos); E1.y += s.via?.eye ?? EYE_SEAT; const flat = smooth(0.1, 1, t), up = smooth(0, 0.86, t); eye.set(E0.x + (E1.x - E0.x) * flat, E0.y + (E1.y - E0.y) * up, E0.z + (E1.z - E0.z) * flat); this.bow = 0.12 * bell(t); }
    else if (g.kind === 'out') {
      E1.copy(g.to); E1.y += g.low ? me.eyeLow : me.eyeTall; _b.set(E1.x - E0.x, 0, E1.z - E0.z); const l = _b.length(); if (l > 1e-3) _b.multiplyScalar(0.45 / l); _b.addScaledVector(s.fwd, 0.55); const w = g.wait ?? 0, b = bell((t - w * 0.5) / 0.68), flat = smooth(0.12 + w, 0.94, t), up = smooth(0.2 + w * 0.8, 0.95, t);
      eye.set(E0.x + (E1.x - E0.x) * flat, E0.y + (E1.y - E0.y) * up - 0.03 * bell(t / 0.34), E0.z + (E1.z - E0.z) * flat).addScaledVector(_b, 0.2 * b * (s.lie ? 0.4 : 1)); this.bow = 0.17 * b;
    }
    if (t < 1) return; if (g.kind === 'out') { this.finish(g); return; } if (g.kind === 'walk') { p.speed = 0; p.velocity.set(0, 0, 0); } this.next();
  }
  /** A chair with somebody on it weighs as much as both: a door or a ball does not push it away. Things with a balance of their own keep it. */
  weigh(s, kg) { if (s?.rec?.body && !s.rec.hs.com && s.rec.mass < 40) s.rec.body.setAdditionalMass(kg, false); }
  /** The seat takes the weight. */
  land(s, k) {
    const { me } = this, row = s.soft; this.weigh(s, 62); this.sinkV += (row ? 0.42 : 0.12) * k; this.sound(s, 0.5 * k + 0.1); if (!this.told) { this.told = true; me.sys.events?.emit('seat', { node: s.node, lie: s.lie }); }
    if (row) { me.dent(s.lie ? _c.copy(s.pos).addScaledVector(s.fwd, 0.72) : s.pos, s.lie ? 0.045 : 0.055, s.lie ? 'lie' : 'seat', s.fwd); me.hop(s.pos, 0.6, 1.1 * k * row.hop, me.floorAt(s.pos.x, s.pos.z, s.pos.y + 0.15, 0.4, null, true)?.rec ?? s.rec); }
  }
  sound(s, gain, up = false) {
    const { audio, report } = this.me.sys, at = s.pos; try { if (up && s.soft?.sound === 'cushion') { audio?.play?.('sofa_rise', { at, gain }); return; } if (s.soft?.springs === 'bed_creak') { audio?.play?.('bed_sit', { at, gain: gain * 0.8 }); return; } const n = s.soft ? s.soft.sound : s.rec ? 'wood_creak' : 'cloth'; audio?.play?.(n, { at, gain: gain * (s.soft ? 1 : 0.8) }); if (s.soft?.springs) audio?.play?.(s.soft.springs, { at, gain: gain * 0.7 }); } catch (e) { report?.('player: sound', e); }
  }
  sigh(gain) { try { this.me.sys.audio?.play?.('cloth', { at: this.me.p.eye, gain }); } catch { /* no sound */ } }
  /** On the feet again. */
  finish(g) { const { me } = this, low = g.low, next = this.want; this.drop(); me.put(g.to.x, g.to.y, g.to.z, low); me.foot(0.35); if (next) this.sit(next); }

  // ================================================================ while sitting
  /** Every frame. Returns false when the person stands on its own feet again. */
  update(dt, inp) {
    const s = this.now, { me } = this, { p } = me; if (!s) return false;
    if (this.seg?.kind === 'walk' && this.turnsBack(inp)) { this.halt(); return false; }
    if (s.rec?.held) me.sys.grab?.drop?.();
    if (p.seated && ((s.rec && !s.rec.body) || this.lost(s))) { if (this.seg?.kind === 'walk') { this.halt(); return false; } this.stand(null, true); } if (s.rec && !s.rec.body) s.rec = null;
    if (s.rec && !this.seg) { const q = s.rec.q1; if (1 - 2 * (q.x * q.x + q.z * q.z) < 0.88) this.stand(null, true); }         // the chair tips over
    this.track(s); this.spring(dt, s.soft);
    if (this.seg) this.move(dt, p.eye); else { this.idle(dt, inp, s); if (this.now && !this.seg) { this.eyeOf(s, p.yaw, p.eye); this.bow *= Math.exp(-dt * 9); } }
    if (!this.now) return false; p.eye.y -= this.sinkX; if (this.seg?.kind !== 'walk') p.speed *= Math.exp(-dt * 10); return true;
  }
  /** A direction key pressed on the way to the seat (not the one that was still down when it began), or the space bar. */
  turnsBack(inp) { const m = inp?.move, on = !this.me.p.frozen && Math.hypot(m?.x ?? 0, m?.y ?? 0) > 0.3, g = this.seg; if (!on) g.held = false; return (on && !g.held) || (!this.me.p.frozen && !!inp?.pressed?.('Space')); }
  spring(dt, row) { const w = row ? 13 : 34, z = row ? 0.3 : 0.7; let left = Math.min(dt, 0.1); while (left > 1e-6) { const h = Math.min(left, 1 / 120); left -= h; this.sinkV += (-w * w * this.sinkX - 2 * z * w * this.sinkV) * h; this.sinkX += this.sinkV * h; } if (Math.abs(this.sinkX) < 5e-5 && Math.abs(this.sinkV) < 1e-3) this.sinkX = this.sinkV = 0; }
  idle(dt, inp, s) {
    const { me } = this, { p } = me, m = inp?.move, x = p.frozen ? 0 : m?.x ?? 0, y = p.frozen ? 0 : m?.y ?? 0, l = Math.hypot(x, y);
    // leaning forward: with Shift, and a little by itself when somebody looks down at the table
    let f = s.lie ? 0 : 0.32 * clamp((-p.pitch - 0.45) / 0.7); if (!s.lie && !p.frozen && (inp?.down?.('ShiftLeft') || inp?.down?.('ShiftRight'))) f = 1;
    if (f > 0.01) { _a.copy(s.pos); _a.y += s.eye - 0.1; const h = me.phys.raycast(_a, _b.set(-Math.sin(p.yaw), 0, -Math.cos(p.yaw)), 0.55, { filter: plain }); if (h) f = Math.min(f, Math.max(0, (h.distance - 0.24) / 0.3)); }
    this.forward += (f - this.forward) * (1 - Math.exp(-dt * 5.5)); if (this.forward < 1e-4 && !f) this.forward = 0;
    if (p.frozen) return; if (inp?.pressed?.('Space')) { this.stand(l > 0.3 ? this.wish(x, y) : null); return; }
    if (!s.lie && (inp?.pressed?.('ControlLeft') || inp?.pressed?.('KeyC'))) { this.lieDown(); return; }
    if (l < 0.3) { this.heldFor = 0; this.scoot = 0; return; } this.heldFor += dt; const w = this.wish(x, y); if (!s.rec || (!s.rolls && this.heldFor > HOLD)) { this.stand(w); return; }
    if (s.rolls) return;                                                                                                // fixed() rolls it
    if (this.scoot <= 0 && !this.slide) { this.scoot = 0.3; const along = w.dot(s.fwd); if (Math.abs(along) > 0.5) { if (this.roomFor(s, Math.sign(along))) this.pull(s, Math.sign(along) * 0.085, 0.16); } } else this.scoot -= dt;
  }
  /** Direction of the keys in the world. */
  wish(x, y) { const { yaw } = this.me.p, sn = Math.sin(yaw), cs = Math.cos(yaw); return this.dir.set(x * cs - y * sn, 0, -x * sn - y * cs).normalize(); }
  /** Is there room for the knees and the chest in front, or for the back behind? */
  roomFor(s, sign) { _a.copy(s.pos); _a.y += 0.29; _b.copy(s.fwd).multiplyScalar(sign); return !this.me.sweep(_a, _b, 0.3, 0.09, s.rec); }

  /** Every physics step: the chair under the person. */
  fixed(h, inp) {
    const s = this.now, l = this.slide;
    if (l) { const b = l.s.rec?.body; if (!b || (l.t -= h) <= 0) { if (b) b.setLinvel({ x: 0, y: Math.min(b.linvel().y, 0), z: 0 }, true); this.slide = null; } else { b.setLinvel({ x: l.s.fwd.x * l.v, y: Math.min(b.linvel().y, 0), z: l.s.fwd.z * l.v }, true); b.setAngvel({ x: 0, y: 0, z: 0 }, true); } }
    if (this.seg?.kind === 'walk') this.me.shove(h);
    if (!s?.rolls || this.seg || !s.rec?.body) return; const { p } = this.me, b = s.rec.body, m = inp?.move, x = p.frozen ? 0 : m?.x ?? 0, y = p.frozen ? 0 : m?.y ?? 0, k = Math.hypot(x, y) > 0.2;
    const v = b.linvel(), w = k ? this.wish(x, y) : null, gx = w ? w.x * 0.95 : v.x * 0.985, gz = w ? w.z * 0.95 : v.z * 0.985, a = 3.2 * h; b.setLinvel({ x: v.x + clamp(gx - v.x, -a, a), y: v.y, z: v.z + clamp(gz - v.z, -a, a) }, k);
    const off = turnTo(this.yawOf(s), p.yaw), over = Math.abs(off) - 0.45; if (over > 0 || k) { const av = b.angvel(), to = clamp(off * 3.2, -2.6, 2.6) * (over > 0 ? 1 : 0.5); b.setAngvel({ x: av.x * 0.9, y: av.y + clamp(to - av.y, -9 * h, 9 * h), z: av.z * 0.9 }, true); }
  }

  // ================================================================ the seats of the house
  /** Called for every loaded room: furniture without seat nodes gets its own. */
  furnish(root, room) { const list = []; root.traverse((n) => { if (n.userData?.asset) { const name = `${String(n.userData.asset).split('/').pop()}/${n.userData.id ?? ''}`.toLowerCase(); if (FURNITURE.test(name) && !NOT.test(name)) list.push(n); } }); for (const n of list) this.todo.push({ node: n, room }); }
  /** One piece per call, so that a loaded room does not cost a picture. */
  prepare() {
    if (this.tick++ % 24 === 0) this.watch(); if (!this.todo.length || this.me.phys.unsettled.size) return; const job = this.todo.shift(), { node, room } = job, { phys, sys } = this.me; let top = node; while (top.parent) top = top.parent; if (top !== sys.scene) return;      // its room is gone again
    const body = phys.byNode.get(node)?.body; if (body && !body.isEnabled()) job.since = undefined; else job.since ??= phys.stepCount; if (job.since === undefined || phys.stepCount < job.since + 6) { this.todo.push(job); return; }     // loose furniture arrives in turns, and rays find it one step later
    try { let has = false, up = node; node.traverse((n) => { if (phys.hs(n).seat) has = true; }); while ((up = up.parent)) if (up.userData?.seated) has = true; if (has || !node.parent) return; this.shape(node, room); } catch (e) { sys.report?.(`seats of ${node.userData?.id ?? node.name}`, e); }
  }
  add(root, room, x, y, z, fwd, hs) {
    const n = new THREE.Object3D(); n.name = `seat_${hs.lie ? 'lie' : 'found'}`; n.userData = { hs: { seat: true, found: true, ...hs } }; _m.compose(_a.set(x, y, z), _q.setFromAxisAngle(UP, Math.atan2(fwd.x, fwd.z)), _b.set(1, 1, 1)); root.updateWorldMatrix(true, false);
    root.add(n); _m.premultiply(_c0.copy(root.matrixWorld).invert()).decompose(n.position, n.quaternion, n.scale); n.updateMatrix(); n.updateMatrixWorld(true); this.me.phys.seats.push({ node: n, hs: n.userData.hs, room }); root.userData.seated = true; return n;
  }
  /** Finds the places on a piece of furniture from its colliders. */
  shape(root, room) {
    const { me } = this, { phys } = me, name = `${String(root.userData.asset ?? '').split('/').pop()}/${root.userData.id ?? ''}`.toLowerCase(), cols = []; root.updateWorldMatrix(true, true); root.traverse((n) => { if (n.name.startsWith('col_')) cols.push(n); }); if (!cols.length && !phys.byNode.get(root)) return;
    // box in the frame of the furniture: which way is long, which way is deep
    const inv = new THREE.Matrix4().copy(root.matrixWorld).invert(), box = _box.makeEmpty(); for (const n of cols.length ? cols : [root]) n.traverse((g) => { if (!g.isMesh) return; if (!g.geometry.boundingBox) g.geometry.computeBoundingBox(); box.union(_one.copy(g.geometry.boundingBox).applyMatrix4(_m.multiplyMatrices(inv, g.matrixWorld))); }); if (box.isEmpty()) return;
    const size = box.getSize(new THREE.Vector3()), mid = box.getCenter(new THREE.Vector3()), long = size.x >= size.z ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 0, 1), wide = new THREE.Vector3(long.z, 0, long.x), L = Math.max(size.x, size.z), W = Math.min(size.x, size.z); mid.applyMatrix4(root.matrixWorld); long.transformDirection(root.matrixWorld); wide.transformDirection(root.matrixWorld);
    const label = phys.hs(root).name ?? (/toilet/.test(name) ? 'toilet' : /tub/.test(name) ? 'tub' : /bed|bunk|futon/.test(name) ? 'bed' : 'seat'), base = mid.y - size.y / 2, high = base + size.y + 0.05, at = (u, v) => ({ x: mid.x + long.x * u + wide.x * v, z: mid.z + long.z * u + wide.z * v }), top = (u, v, from = high) => { const q = at(u, v), f = me.floorAt(q.x, q.z, from, from - base + 0.3, null, true); return f && this.owns(root, f.rec) ? f.y : null; };
    if (/(^|[_/])(bath)?tub/.test(name)) {                                    // on the floor of the tub, the back at the end away from the tap
      const y = top(0, 0); if (y === null) return; for (const k of [-1, 1]) { const q = at(k * (L / 2 - 0.5), 0); this.add(root, room, q.x, y, q.z, _tmp.copy(long).multiplyScalar(-k), { eye: 0.7, name: label, flat: true }); } return;
    }
    if (/bed|bunk|futon/.test(name) && L > 1.5 && W > 0.7) {
      const y = top(0, 0, Math.min(high, base + 1.15)); if (y === null || y - base > 1.1) return; const wall = (k) => { _a.set(mid.x + long.x * k * (L / 2 - 0.25), y + 0.3, mid.z + long.z * k * (L / 2 - 0.25)); return phys.raycast(_a, _b.copy(long).multiplyScalar(k), 1.5)?.distance ?? 2; }, h = wall(1) <= wall(-1) ? 1 : -1;
      for (const v of W > 1.25 ? [-W / 4, W / 4] : [0]) { const q = at(h * (L / 2 - 0.32), v); this.add(root, room, q.x, y + 0.1, q.z, _tmp.copy(long).multiplyScalar(-h), { lie: true, eye: EYE_LIE, name: label }); }
      for (const k of [-1, 1]) for (const u of [-0.32, 0.18]) this.edge(root, room, at(u * L * h, k * (W / 2 - 0.22)), y, _tmp.copy(wide).multiplyScalar(k), label); this.edge(root, room, at(-h * (L / 2 - 0.22), 0), y, _tmp.copy(long).multiplyScalar(-h), label); return;
    }
    const n = clamp(Math.floor(L / 0.62), 1, 5), found = []; for (let i = 0; i < n; i++) {
      const u = n === 1 ? 0 : ((i + 0.5) / n - 0.5) * (L - 0.1); let y = null; for (const v of [0, W * 0.15, -W * 0.15]) { y = top(u, v, Math.min(high, base + 1.05)); if (y !== null && y - base > 0.2 && y - base < 0.95) { const q = at(u, v), s = this.spotAt(_c.set(q.x, y, q.z), false); if (s && !s.floor) { if (!found.some((f) => Math.hypot(f.x - s.x, f.z - s.z) < 0.42)) { found.push(s); this.edge(root, room, s, s.y, s.fwd, label); } break; } } }
    }
  }
  owns(root, rec) { for (let n = rec?.node; n; n = n.parent) if (n === root) return true; return false; }
  /** A seat at an edge, unless a wall is right in front of it. */
  edge(root, room, q, y, fwd, name) { _a.set(q.x, y + 0.12, q.z); if (this.me.phys.raycast(_a, _b.copy(fwd), 0.6, { filter: plain })) return; this.add(root, room, q.x, y, q.z, fwd.clone(), { eye: 0.74, name }); }
  /** A chair that lies on its side is no seat until it stands again. */
  watch() {
    const { phys } = this.me; if (phys.props.size !== this.known) { this.known = phys.props.size; for (const r of phys.props) if (r.body && !r.eased && (r.hs.casters || r.hs.rolls === 'casters')) { r.eased = true; for (const c of r.colliders ?? []) { c.setFriction(0.03); c.setFrictionCombineRule(phys.R.CoefficientCombineRule.Min); c.setEnabled(false); c.setEnabled(true); } r.body.setLinearDamping(1.1); r.body.setAngularDamping(1.6); } }       // castors (off and on again: Rapier keeps the friction of a contact it already has)
    const up = (r) => 1 - 2 * (r.q1.x ** 2 + r.q1.z ** 2) > UPRIGHT;
    const of = (s) => { if (s.prop === undefined) { s.prop = null; for (let n = s.node; n; n = n.parent) { const r = phys.byNode.get(n); if (r?.kind === 'prop') { s.prop = r; break; } } } return s.prop; };
    for (let i = phys.seats.length - 1; i >= 0; i--) { const s = phys.seats[i], r = of(s); if (r && (!r.body || !up(r))) { phys.seats.splice(i, 1); if (r.body) this.fallen.push(s); } }
    for (let i = this.fallen.length - 1; i >= 0; i--) { const s = this.fallen[i], r = s.prop; if (!r?.body) this.fallen.splice(i, 1); else if (up(r)) { this.fallen.splice(i, 1); phys.seats.push(s); } }
  }
}
const _c0 = new THREE.Matrix4(), _tmp = new THREE.Vector3();
