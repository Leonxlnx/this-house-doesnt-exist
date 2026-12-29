// Where sounds are, and what the house does to them: which rooms form one space, how much gets through doors, windows and walls, and the
// reverberation of the space the listener is in. Everything is energy: a room is filled by the power of the source and by what comes in
// through openings, an opening radiates again into the next room.
import { acoustics, BARRIER, OUTDOOR, SOFTNESS } from '../dsp/rooms.js';

export const OUT = 'outside';
const BIG = 5;                                             // openings larger than this (m2) make two rooms one space
const LEAF = /^(door_int|door_front|door_slider|window_sash|garage_door|generic)$/;

export class Space {
  constructor(sys) { this.sys = sys; this.THREE = sys.THREE; this.zones = new Map(); this.zoneOf = new Map(); this.links = []; this.paths = new Map(); this.zone = OUT; this.plan = null; this.linkedAt = -1; this.solvedAt = -1; this._p = new sys.THREE.Vector3(); this._q = new sys.THREE.Vector3(); this.version = 0; this.zones.set(OUT, { id: OUT, rooms: [], ac: OUTDOOR, open: true, size: null, soft: 0 }); }

  /** Builds zones and links from the plan of the house (src/world/plan.js). */
  build(plan) {
    this.plan = plan; const parent = new Map(), find = (a) => { while (parent.get(a) !== a) a = parent.get(a); return a; }; for (const id of plan.rooms.keys()) parent.set(id, id);
    const area = (p) => { const [a, b, c, d] = p.points, u = this._p.subVectors(b, a), v = this._q.subVectors(d ?? c, a); return u.cross(v).length() * (d ? 1 : 0.5); };
    for (const p of plan.portals) if (p.open && p.a !== OUT && p.b !== OUT && parent.has(p.a) && parent.has(p.b) && area(p) >= BIG) parent.set(find(p.a), find(p.b));
    const out = this.zones.get(OUT); this.zones = new Map([[OUT, out]]); this.zoneOf.clear(); const groups = new Map(); for (const id of plan.rooms.keys()) { const z = find(id); if (!groups.has(z)) groups.set(z, []); groups.get(z).push(id); }
    for (const [z, rooms] of groups) {
      let V = 0, soft = 0, floor = 0, hi = 0; const s = new this.THREE.Vector3(), box = new this.THREE.Box3();
      for (const id of rooms) { let v = 0; for (const b of plan.rooms.get(id).boxes) { b.getSize(s); const y = Math.max(1.5, s.y - 0.4); v += s.x * s.z * y; hi = Math.max(hi, y); box.union(b); } V += v; soft += v * (SOFTNESS[id] ?? 0.3); floor += v / 2.7; this.zoneOf.set(id, z); }
      box.getSize(s); const h = Math.min(Math.max(2.4, hi), 5.5), k = Math.sqrt(V / h / Math.max(1, s.x * s.z)), size = [Math.max(1.2, s.x * k), h, Math.max(1.2, s.z * k)]; this.zones.set(z, { id: z, rooms, size, soft: soft / V, ac: acoustics(size, soft / V), open: false });
    }
    this.links = []; for (const p of plan.portals) {
      const a = p.a === OUT ? OUT : this.zoneOf.get(p.a), b = p.b === OUT ? OUT : this.zoneOf.get(p.b); if (!a || !b || a === b) continue;
      const outer = a === OUT || b === OUT, free = p.open || /^open_/.test(p.id), kind = free ? 'open' : p.id === 'door_front' ? 'door_front' : /garage_big|garage_door/.test(p.id) ? 'garage_door' : p.door ? (outer && !p.solid ? 'glass' : 'door') : 'glass';
      this.links.push({ p, a, b, S: Math.max(0.3, area(p)), barrier: BARRIER[kind], leaves: [], free, openness: free ? 1 : 0, pass: 0, cut: 0 });
    }
    this.linkedAt = -1; this.solvedAt = -1; this.version++;
  }

  /** Finds the moving leaves (doors, sashes) of every opening. Cheap enough to repeat when rooms have been loaded. */
  attach() {
    const joints = this.sys.joints?.all; for (const l of this.links) l.leaves.length = 0; if (!joints || typeof joints[Symbol.iterator] !== 'function') return;
    const byId = new Map(this.links.map((l) => [l.p.door ?? l.p.id, l])); for (const j of joints) { if ((j.kind ?? j.hs?.joint) === 'rotary' || !LEAF.test(j.feel?.name ?? '')) continue; for (let n = j.node; n; n = n.parent) { const l = byId.get(n.userData?.id); if (l) { l.leaves.push(j); break; } } }
  }
  /** Share of an opening that is really open, 0..1. */
  open(l) { if (l.free) return 1; let s = 0; for (const j of l.leaves) { const x = j.open01 ?? 0; s += (j.hs?.joint === 'slide' ? x * 0.5 : Math.sin(Math.min(1, x) * 1.45)) / l.leaves.length; } return l.leaves.length ? Math.min(1, s) : l.p.door && l.p.closed === false && l.p.solid ? 0.8 : 0; }

  /** Best way from the listener's space to every other one. Called a few times per second. */
  solve(time) {
    if (!this.plan) return; if (this.linkedAt < 0 || time - this.linkedAt > 2.5) { this.attach(); this.linkedAt = time; }
    for (const l of this.links) { l.openness = this.open(l); const shut = 10 ** (-l.barrier.db / 10); l.pass = l.openness + (1 - l.openness) * shut; const share = l.openness / Math.max(1e-6, l.pass); l.cut = l.barrier.cut * (20000 / l.barrier.cut) ** (share * Math.min(1, 0.35 + l.openness)); }
    const best = new Map([[this.zone, { eta: 1, cut: 20000, first: null, last: null, hops: 0 }]]), todo = new Set(this.zones.keys());
    while (todo.size) {                                       // Dijkstra over at most 20 spaces
      let z = null, e = 0; for (const k of todo) { const b = best.get(k); if (b && b.eta > e) { e = b.eta; z = k; } } if (!z) break; todo.delete(z); const from = best.get(z);
      for (const l of this.links) { const o = l.a === z ? l.b : l.b === z ? l.a : null; if (!o || !todo.has(o)) continue; const A = o === OUT ? 450 : this.zones.get(o).ac.A, eta = from.eta * Math.min(0.9, (l.S * l.pass) / A), b = best.get(o); if (!b || eta > b.eta) best.set(o, { eta, rest: from.eta, cut: Math.min(from.cut, l.cut), first: from.first ?? l, last: l, hops: from.hops + 1 }); }
    }
    this.paths = best; this.solvedAt = time;
    // what of the outdoors is heard in here: level of the reverberant field against the free field outside, and from where
    if (this.zone === OUT) this.outdoors = { gain: 1, cut: 20000, at: null }; else { const b = best.get(OUT), A = this.zones.get(this.zone).ac.A; let sum = 0, cut = 0; for (const l of this.links) if ((l.a === OUT && l.b === this.zone) || (l.b === OUT && l.a === this.zone)) { const w = l.S * l.pass; sum += w; cut += w * l.cut; } this.outdoors = sum > 0 ? { gain: Math.sqrt(Math.min(1, (4 * sum) / A)), cut: cut / sum, at: b?.first ?? null } : { gain: b ? Math.sqrt(Math.min(1, b.eta)) * 0.7 : 0.004, cut: b?.cut ?? 300, at: b?.first ?? null }; }
  }

  roomAt(v) { return this.plan ? this.plan.roomAt(v, 0.25) : (this.sys.world?.roomAt?.(v) ?? null); }
  zoneAt(v) { const r = this.roomAt(v); return (r && this.zoneOf.get(r)) || OUT; }
  /** Moves the listener. Returns true when the space changed. */
  listen(pos) { const z = this.zoneAt(pos); if (z === this.zone) return false; this.zone = z; this.solvedAt = -1; return true; }
  get here() { return this.zones.get(this.zone) ?? this.zones.get(OUT); }

  /** Does the straight line go through this open doorway? */
  sees(l, a, b) {
    const n = l.p.normal, c = l.p.center, da = this._p.subVectors(a, c).dot(n), db = this._q.subVectors(b, c).dot(n); if (da * db >= 0) return false; const t = da / (da - db), x = this._p.lerpVectors(a, b, t); return l.p.box.distanceToPoint(x) < 0.12;
  }
  /**
   * How a source at `pos` (in space `z`) arrives at `ear`. Writes into out:
   *   pos      where it seems to come from (Vector3)
   *   direct   amplitude factor on top of the ordinary 1/distance from out.pos
   *   send     amplitude into the reverberation of the listener's space
   *   cut      low-pass in Hz
   */
  route(pos, z, ear, out) {
    const wet = 10 ** (this.here.ac.wet / 20) * (this.here.open ? Math.min(1, 6 / Math.max(6, pos.distanceTo(ear))) : 1); if (z === this.zone || !this.plan) { out.pos.copy(pos); out.direct = 1; out.send = wet; out.cut = 20000; return out; }
    const b = this.paths.get(z), A = z === OUT ? 4000 : (this.zones.get(z)?.ac.A ?? 20), dist = pos.distanceTo(ear);
    const n = Math.max(1, Math.round(dist / 4.5)), wall = Math.min(1, (14 / Math.min(A, 60)) * 10 ** (-(BARRIER.wall.db + 7 * (n - 1)) / 10));
    let eta = 0; if (b?.last) { const d = Math.max(0.5, pos.distanceTo(b.last.p.center)); eta = Math.min(0.9, b.last.S * b.last.pass * (1 / A + 1 / (12.57 * d * d))) * b.rest; }
    if (b?.last && b.hops === 1 && b.last.openness > 0.25 && this.sees(b.last, ear, pos)) { out.pos.copy(pos); out.direct = 1; out.send = wet * Math.sqrt(eta); out.cut = 20000; return out; }
    if (eta >= wall) { const c = b.first.p; out.pos.copy(c.center); const gap = Math.max(0.4, c.box.distanceToPoint(ear)); if (gap < 1) out.pos.lerp(pos, 0.25); out.direct = Math.sqrt(2 * eta); out.send = wet * Math.sqrt(eta); out.cut = b.cut; } else { out.pos.copy(pos); out.direct = Math.sqrt(wall) * 1.4; out.send = wet * Math.sqrt(wall); out.cut = BARRIER.wall.cut; }
    return out;
  }
}
