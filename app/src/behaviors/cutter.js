// Knives: {"behavior": "cutter"} on the prop, a child {"part": "blade", "from": [x, y, z], "to": [x, y, z]} from the heel to the tip of the edge (Blender axes).
// Right button with the knife in the hand and the eyes on food: a click cuts there. Held down, the knife waits above the food: the mouse moves the place,
// pulling it down pushes the edge through, letting go finishes the cut, pushing the mouse away lifts the knife without a cut. Click after click goes on cutting.
// Clicks without moving the eyes give slices of the same thickness, one after the other.
// Everything with "cut" in its hs can be cut (food_cut.js), again and again, across its long side or, when it is round, the way one stands.
// The food may take over: cutBy({knife, point, normal, by}) on one of its behaviours returns true when it did the cut itself, wasCut({pieces, from, normal}) hears of it.
// Other behaviours call cutAt(node, point, {auto: true}) on this one, so a left click on the food can do the same.
import { THREE, clamp, hsOf, ownBox, partsOf, play } from './kitchen_util.js';
import { Steer, having, note, orient } from './use_common.js';
import { FoodCut, cornersOf, extentOf } from './food_cut.js';
import { axis, toThree } from '../core/axes.js';

/**
 * How an edge goes through it. sink: m/s downwards. saw, beat: metres forth and back, strokes per second. rock: degrees the tip is ahead of the heel at first.
 * slide: metres the blade moves forward on the way. skin, board: loudness of the first touch and of the edge on the board. crumbs, drops: what is left on the board.
 */
const WAYS = {
  bread: { sink: 0.055, saw: 0.042, beat: 2.3, rock: 0, slide: 0, skin: 0.45, board: 0.12, crumbs: 14, tint: '#c79a5e' },
  crisp: { sink: 0.40, saw: 0, beat: 0, rock: 9, slide: 0.026, skin: 0.35, board: 0.42 },
  firm: { sink: 0.20, saw: 0, beat: 0, rock: 5, slide: 0.022, skin: 0.35, board: 0.32 },
  juicy: { sink: 0.13, saw: 0.018, beat: 2.6, rock: 3, slide: 0.01, skin: 0.25, board: 0.18, drops: 5 },
  soft: { sink: 0.11, saw: 0, beat: 0, rock: 0, slide: 0.008, skin: 0.12, board: 0.15 },
};
const HOW = [[/bread|loaf|baguette|bun|roll|toast|cake|crust/, 'bread'], [/tomato|lemon|lime|orange|clementine|melon/, 'juicy'], [/carrot|onion|pepper|cucumber|lettuce|celery|broccoli|garlic|cabbage|zucchini/, 'crisp'], [/cheese|butter|avocado|banana|ham|meat|sausage/, 'soft']];
const JUICE = [[/orange|clementine/, '#e8a93a'], [/lemon|lime/, '#e9e2a6'], [/tomato/, '#b9502f'], [/melon/, '#d8695a']];
/** Farther from the eye than this nobody cuts anything, metres. */
const REACH = 1.45;
/** The knife waits this far above the food; the edge stops this far above the board. */
const ABOVE = 0.018, BOARD = 0.0006;
const UP = new THREE.Vector3(0, 1, 0), v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), v3 = new THREE.Vector3(), q1 = new THREE.Quaternion(), span = [0, 0];

export default {
  name: 'cutter',
  setup(node, hs, sys) { this.sys = sys; this.parts = partsOf(sys, node); this.steer = new Steer(sys); this.blade = null; this.phase = ''; this.job = null; this.again = false; this.cuts = 0; this.last = null; this.why = ''; },
  dispose() { this.stop(); },

  /** The edge in the frame of the knife: heel, direction to the tip, length, side of the back. Without a blade part the shape tells: tip to +Y, edge to -X, lying on its side. */
  measure() {
    if (this.blade) return this.blade; const { node, sys } = this, part = this.parts.get('blade'), h = part ? hsOf(sys, part) : {}, box = ownBox(node, new THREE.Box3()); if (box.isEmpty()) return null;
    const mid = box.getCenter(new THREE.Vector3()), wide = box.clone().expandByScalar(0.015), heel = new THREE.Vector3(), tip = new THREE.Vector3(); let known = false;
    if (Array.isArray(h.from) && Array.isArray(h.to)) {
      const m = new THREE.Matrix4().copy(node.matrixWorld).invert().multiply(part.matrixWorld);                                       // written in the frame of the empty, or in that of the knife: the one that lies on the knife is right
      for (const own of [true, false]) { toThree(h.from, heel); toThree(h.to, tip); if (own) { heel.applyMatrix4(m); tip.applyMatrix4(m); } if (wide.containsPoint(heel) && wide.containsPoint(tip)) { known = true; break; } }
    }
    if (!known) { const s = box.getSize(v1); if (s.z >= s.x) { heel.set(box.min.x, mid.y, box.max.z - s.z * 0.42); tip.set(box.min.x, mid.y, box.min.z + 0.004); } else { heel.set(box.min.x + s.x * 0.42, mid.y, box.max.z); tip.set(box.max.x - 0.004, mid.y, box.max.z); } }
    const along = tip.clone().sub(heel), length = along.length(); if (length < 0.03) return null; along.divideScalar(length); const back = mid.sub(heel); back.addScaledVector(along, -back.dot(along)); if (back.length() < 0.001) back.set(0, 1, 0).addScaledVector(along, -along.y); back.normalize();
    const b = (this.blade = { heel, along, length, back, curve: null }); this.curveOf(b); return b;
  },
  /** The real edge between heel and tip, read from the mesh: the plane of the blade (it lies on its side, thin and a little oblique), and how far the edge bulges below the straight line. */
  curveOf(b) {
    const P = cornersOf(this.sys, this.node), { heel, along, length: L } = b, e1 = v1.copy(b.back), e2 = v2.crossVectors(along, e1).normalize(), pts = []; for (let i = 0; i < P.length; i += 3) { v3.set(P[i], P[i + 1], P[i + 2]).sub(heel); const u = v3.dot(along); if (u > -0.002 && u < L + 0.004) pts.push([u, v3.dot(e1), v3.dot(e2)]); }
    let l = pts.filter((p) => p[0] > L * 0.06); if (l.length < 12) l = pts; if (l.length < 4) return; let x = 0, y = 0, xx = 0, xy = 0, yy = 0; for (const p of l) { x += p[1]; y += p[2]; } x /= l.length; y /= l.length; for (const p of l) { xx += (p[1] - x) ** 2; xy += (p[1] - x) * (p[2] - y); yy += (p[2] - y) ** 2; }
    const w = 0.5 * Math.atan2(2 * xy, xx - yy); let c = Math.cos(w), s = Math.sin(w); if (x * c + y * s < 0) { c = -c; s = -s; } b.back.copy(e1).multiplyScalar(c).addScaledVector(e2, s).normalize();            // the long direction of the cross section, towards the spine
    // lowest points, then the taut line under them: the board touches the blade there
    const N = 32, low = new Array(N + 1).fill(null); for (const [u, p, q] of l) { const h = -(p * c + q * s), i = clamp(Math.round((u / L) * N), 0, N); if (h < 0.03 && (!low[i] || h > low[i][1])) low[i] = [clamp(u, 0, L), h]; }
    const hull = []; for (const p of low) { if (!p) continue; while (hull.length > 1) { const [a, d] = [hull[hull.length - 2], hull[hull.length - 1]]; if ((d[1] - a[1]) * (p[0] - a[0]) <= (p[1] - a[1]) * (d[0] - a[0])) hull.pop(); else break; } if (hull.length && p[0] - hull[hull.length - 1][0] < 1e-5) continue; hull.push(p); } if (hull.length > 1) b.curve = hull;
  },
  /** Place of the edge at x metres from the heel, and its direction there (own frame). */
  edgeAt(x, at, dir) {
    const { heel, along, back, curve } = this.blade; let h = 0, k = 0; if (curve) { let i = 0; while (i < curve.length - 2 && curve[i + 1][0] < x) i++; const [a, b] = [curve[i], curve[i + 1]]; k = (b[1] - a[1]) / (b[0] - a[0]); h = a[1] + k * (x - a[0]); if (Math.abs(k) > 0.5) { k = 0; h = 0; } }
    at.copy(heel).addScaledVector(along, x).addScaledVector(back, -h); dir.copy(along).addScaledVector(back, -k).normalize(); return at;
  },
  wayOf(hs) { const s = `${hs.cut?.of ?? ''} ${hs.name ?? ''}`.toLowerCase(); return WAYS[hs.cut?.how] ?? WAYS[HOW.find(([re]) => re.test(s))?.[1]] ?? WAYS.firm; },
  /** A loose thing that can be cut now: not held, at rest, near enough. */
  food(node) { const { sys } = this, r = node ? sys.physics?.recOf?.(node) : null; if (r?.kind !== 'prop' || !r.body || r.held || r.node === this.node) return null; const hs = hsOf(sys, r.node); return hs.cut || having(sys, r.node, 'cutBy') ? r : null; },

  /** Begins a cut at a point of a food. auto: goes through by itself. Returns false when there is nothing to cut. */
  cutAt(node, point, { auto = false } = {}) {
    const { sys } = this; this.why = ''; if (sys.grab?.held !== this.node) return false; const rec = this.food(node); if (!rec || point.distanceTo(sys.camera.position) > REACH) return false; if (this.phase) { this.again = true; return true; }
    const blade = this.measure(); if (!blade || (rec.speed ?? 0) > 0.25) return false; const hs = hsOf(sys, rec.node), cut = typeof hs.cut === 'object' && hs.cut ? hs.cut : {}, e = sys.camera.matrixWorld.elements, right = new THREE.Vector3(e[0], 0, e[2]).normalize(), ahead = new THREE.Vector3(right.z, 0, -right.x);
    // across the long side, as long as that side lies flat; round things and flat slices are cut the way one stands
    const f = cut.frame?.h ?? [rec.bh.x, rec.bh.y, rec.bh.z], order = [0, 1, 2].sort((a, b) => f[b] - f[a]), long = cut.axis ? axis(cut.axis) : v2.set(0, 0, 0).setComponent(order[0], 1), size = Math.abs(long.x) * f[0] + Math.abs(long.y) * f[1] + Math.abs(long.z) * f[2], other = Math.max(...[0, 1, 2].filter((i) => Math.abs(long.getComponent(i)) < 0.5).map((i) => f[i]));
    const n = v1.copy(long).applyQuaternion(rec.node.getWorldQuaternion(q1)); n.y = 0; if (size > other * 1.25 && n.length() > 0.7) n.normalize(); else n.copy(right); const normal = n.clone(); if (normal.dot(right) < 0) normal.negate();
    const edge = new THREE.Vector3().crossVectors(UP, normal).normalize(), d = edge.dot(ahead); if (Math.abs(d) < 0.35 ? edge.dot(right) > 0 : d < 0) edge.negate();             // the tip points away, or to the left when the food lies the long way
    rec.node.updateWorldMatrix(true, true); const pts = cornersOf(sys, rec.node), M = rec.node.matrixWorld, min = cut.min ?? 0.003, [n0, n1] = extentOf(pts, M, normal, span), [e0, e1] = extentOf(pts, M, edge, span), [y0, y1] = extentOf(pts, M, UP, span); if (n1 - n0 < 2 * min) { this.why = 'It is too small to cut again'; return false; }
    const half = (e1 - e0) / 2, t = rec.body.translation(), job = (this.job = { rec, normal, edge, min, n0: n0 + min, n1: n1 - min, at: clamp(point.dot(normal), n0 + min, n1 - min), mid: (e0 + e1) / 2, half, y0, y1, y: y1 + ABOVE, push: 0, lift: 0, auto, held: !auto, way: this.wayOf(hs), t: 0, saw: 0, phase: 0, rest: 0, cut: null, home: new THREE.Vector3(t.x, t.y, t.z), touched: false });
    // the part of the edge that stands over the middle of the food: the tip looks out on the far side, if the blade is long enough
    const L = blade.length, near = half + 0.006, last = L - half - 0.014, move = 0.01 + job.way.slide * 0.6 + job.way.saw, lo = Math.max(near <= last ? near : L / 2, L - this.spaceTo(job, 1, L + 0.1) + move), hi = Math.min(near <= last ? last : L / 2, this.spaceTo(job, -1, L + 0.1) - move);
    if (lo > hi + 1e-6) { this.job = null; this.why = 'There is no room for the knife here. Put it on a board'; return false; } job.x = clamp(L * 0.48, lo, hi);
    job.dir = new THREE.Vector3(); if (!this.steer.start(this.node, this.edgeAt(job.x, v3, job.dir), { speed: 1.5 })) { this.job = null; return false; } this.phase = 'hover'; this.pose(); return true;
  },
  /** How far the blade can reach from the middle of the food before a wall, the side of a pot or a bowl is in its way, metres. Other food and light things are not. */
  spaceTo(j, s, far) {
    v1.set(0, 0, 0).addScaledVector(j.normal, j.at).addScaledVector(j.edge, j.mid).addScaledVector(UP, j.y0 + 0.026); v2.copy(j.edge).multiplyScalar(s);
    return this.sys.physics.raycast?.(v1, v2, far, { filter: (r) => r !== j.rec && r.node !== this.node && (r.kind === 'static' || r.kind === 'joint' || (r.kind === 'prop' && r.mass > 0.12 && !hsOf(this.sys, r.node).cut)) })?.distance ?? far;
  },
  /** Food at arm's length that cannot be cut now: nobody throws the knife at it, he hears why instead. */
  refuse(node, point) { if (!this.food(node) || !point || point.distanceTo(this.sys.camera.position) > REACH) return false; if (this.why) note(this.sys, this.why); return true; },
  /** Where the knife has to be now. */
  pose() {
    const j = this.job, b = this.blade, w = j.way, deep = clamp((j.y1 + ABOVE - j.y) / Math.max(j.y1 + ABOVE - j.y0, 0.005)), over = b.length - j.x, rock = Math.min((w.rock * Math.PI) / 180 * (1 - deep), Math.max(j.y - j.y0 - BOARD, 0) / over);      // the tip is never lower than the board
    const s = j.saw + w.slide * (deep - 0.4); v1.copy(j.edge).multiplyScalar(Math.cos(rock)).addScaledVector(UP, -Math.sin(rock)); orient(j.dir, v1, b.back, UP, q1);
    v2.set(0, 0, 0).addScaledVector(j.normal, j.at).addScaledVector(j.edge, j.mid + s).addScaledVector(UP, j.y); this.steer.aim(v2, q1);
  },

  update(dt) {
    const j = this.job; if (!j) return; const { sys, steer } = this; if (!steer.on || sys.grab?.held !== this.node) { this.stop(); return; }
    j.t += dt; const w = j.way, gone = !j.rec.body || !j.rec.node.parent || j.rec.held; if (this.phase !== 'up' && (gone || v1.copy(j.rec.body.translation()).distanceTo(j.home) > 0.012)) this.up();
    if (this.phase === 'hover') {
      j.y = j.y1 + ABOVE; const there = steer.err < 0.02; if (there && (!j.held || j.push > 0.003)) { this.phase = 'down'; j.cut = new FoodCut(sys, j.rec, v1.copy(j.normal).multiplyScalar(j.at), j.normal); } else if (!there && j.t > 1.6) this.up();
    } else if (this.phase === 'down') {
      const inside = j.y < j.y1, sink = inside ? w.sink : 0.35, was = j.y; j.cut?.step(2); if (j.held) j.y = Math.max(j.y - sink * 1.5 * dt, Math.min(j.y1 + ABOVE - j.push, j.y1 + ABOVE)); else j.y -= sink * dt; j.y = Math.max(j.y, j.y0 + BOARD);
      if (inside && !j.touched) { j.touched = true; play(sys, 'slice', this.where(), w.skin, 0.92 + 0.16 * Math.random()); }
      if (w.saw && inside && was - j.y > 1e-6) { const p = j.phase; j.phase += dt * w.beat; j.saw = Math.sin(j.phase * 2 * Math.PI) * w.saw * clamp(j.phase * 2); if (Math.floor(p * 2) !== Math.floor(j.phase * 2)) { play(sys, 'slice', this.where(), w.skin * 0.7, 0.85 + 0.3 * Math.random()); if (w.crumbs) this.crumbs(2); } }
      if (j.y <= j.y0 + BOARD + 1e-5) { j.rest += dt; if (steer.err < 0.0012 || j.rest > 0.25) this.through(); }
    } else if (this.phase === 'up') { j.y += 0.55 * dt; if (j.y > j.y1 + 0.045) { this.stop(true); this.next(); return; } }
    this.pose();
  },
  fixed(h) { if (this.steer.on) this.steer.fixed(h); },
  /** The place of the cut on the board. */
  where() { const j = this.job; return v3.set(0, 0, 0).addScaledVector(j.normal, j.at).addScaledVector(j.edge, j.mid).addScaledVector(UP, j.y).clone(); },
  crumbs(count) { const j = this.job; this.sys.fx?.crumbs?.({ at: this.where().setY(j.y0 + 0.004), count, size: 0.0018, speed: 0.22, area: j.half * 0.8, color: j.way.tint, kind: 'food_soft' }); },
  /** The edge is on the board: now it is two pieces. */
  through() {
    const { sys } = this, j = this.job, { rec, normal, way: w } = j, at = this.where(), label = `${hsOf(sys, rec.node).cut?.of ?? ''} ${hsOf(sys, rec.node).name ?? ''}`.toLowerCase(); this.cuts++;
    play(sys, 'chop', at, w.board * (0.9 + 0.2 * Math.random()), 0.92 + 0.16 * Math.random()); if (w.crumbs) this.crumbs(w.crumbs); if (w.drops) sys.fx?.splash?.({ at: at.clone().setY(j.y0 + 0.003), count: w.drops, speed: 0.3, liquid: sys.fx.liquidOf?.(JUICE.find(([re]) => re.test(label))?.[1] ?? '#e6dcb0') ?? 'water', spread: 1.2 });
    const taker = having(sys, rec.node, 'cutBy'), listener = having(sys, rec.node, 'wasCut'); let own = false; try { own = taker?.cutBy({ knife: this.node, point: at.clone(), normal: normal.clone(), by: this }) === true; } catch (e) { sys.report?.('cutter: cutBy', e); }
    if (own) { j.cut?.drop(); j.cut = null; } else {
      const made = j.cut?.finish(); j.cut = null; if (made) {
        const [p, r] = made.map((g) => sys.physics.byNode?.get(g)), i = (p?.mass ?? 0) <= (r?.mass ?? 0) ? 0 : 1, slice = [p, r][i]; this.last = null;
        if (slice?.thin) { const thick = (i ? j.n1 - j.at : j.at - j.n0) + j.min; this.last = { t: sys.time, slice: made[i], rest: made[1 - i], at: at.clone().addScaledVector(normal, (i ? -1 : 1) * thick) }; }
        made.forEach((g, i) => this.part(g, v1.copy(normal).multiplyScalar(i ? 1 : -1), rec.mass)); try { listener?.wasCut({ pieces: made, from: rec.node, normal: normal.clone() }); } catch (e) { sys.report?.('cutter: wasCut', e); }
        sys.events?.emit('cut', { pieces: made, from: rec.node, normal: normal.clone(), knife: this.node });
      }
    }
    this.up();
  },
  /** What the blade does to the pieces when it is through: a thin slice leans over and falls on its side, halves move apart a little. */
  part(node, out, whole) {
    const r = this.sys.physics.byNode?.get(node), b = r?.body; if (!b) return; const light = clamp(1 - r.mass / Math.max(whole, 1e-4)), half = (d) => [0, 1, 2].reduce((s, i) => s + r.bh.getComponent(i) * Math.abs(v2.setFromMatrixColumn(node.matrixWorld, i).dot(d)), 0); let v = 0.05 * light, w = 0.35 * light;
    // enough to lean a slice over its lower edge, and a little more; what is as thick as it is high stays standing
    if (r.thin) { const H = half(UP), T = half(out), R = Math.hypot(H, T); if (T < 0.5 * H) { w = Math.max(1.2, (1.45 * Math.sqrt(14.7 * (R - H))) / R); v = w * H; } }
    b.setLinvel({ x: out.x * v, y: 0, z: out.z * v }, true); v2.crossVectors(UP, out).multiplyScalar(w); b.setAngvel({ x: v2.x, y: v2.y, z: v2.z }, true);
  },
  up() { this.phase = 'up'; const j = this.job; j.cut?.drop(); j.cut = null; j.saw *= 0.5; },
  stop(back = false) { const j = this.job; j?.cut?.drop(); this.job = null; this.phase = ''; if (this.steer?.on) this.steer.stop(back || this.sys.grab?.held === this.node); if (!back) this.again = false; },
  /** Somebody clicked again meanwhile: the next slice, where the eyes are now. */
  next() { if (!this.again) return; this.again = false; const T = this.sys.grab?.target; this.cutHere(T?.node ?? null, T?.point ?? null, true); },
  /** Cuts where the eyes are. Who clicks again without looking elsewhere gets the next slice, as thick as the last one: the place he looked at has become that slice. */
  cutHere(node, point, auto) {
    const l = this.last; if (l && l.rest.parent && this.sys.time - l.t < 1.6 && node !== l.rest && (!node || node === l.slice || !this.food(node))) { const at = l.at.clone(); if (this.cutAt(l.rest, at, { auto })) return true; } return !!node && this.cutAt(node, point, { auto });
  },

  interact(kind, ev) {
    if (!ev.tool) return false; const j = this.job;
    if (kind === 'press' || kind === 'use') return this.cutHere(ev.node, ev.point, kind === 'use') || (kind === 'press' && this.refuse(ev.node, ev.point));
    if (!j?.held) return kind !== 'press' && !!j; if (kind === 'drag') { if (this.phase === 'hover') j.at = clamp(j.at + ev.delta.dot(j.normal), j.n0, j.n1); j.push = Math.max(0, j.push - ev.dy); j.lift = Math.max(0, j.lift + ev.dy); if (ev.dy < 0) j.lift = 0; return true; }
    if (kind === 'release') { j.held = false; if (j.lift > 0.05 && j.y > j.y1) this.up(); return true; } return false;
  },
};
export { WAYS };
