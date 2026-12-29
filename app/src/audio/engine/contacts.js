// What physics does, made audible: hits, sliding and rolling of loose things. Hits arrive through sys.audio.impact; sliding is read
// from the contacts of the bodies that move near the listener.
import { hit, frictionClass, SIZES, SOUND, TAUS, soundOf } from '../dsp/impact.js';
import { levelGain } from './voices.js';
import { clamp } from '../dsp/core.js';
import { landingOf, thingOf } from './things.js';

const REACH = 9, MAX_BODIES = 8, KIN = [[0, 0], [0, -1], [0, 1], [1, 0], [-1, 0], [1, 1], [-1, -1], [1, -1], [-1, 1], [0, 2], [0, -2]];          // KIN: steps of size and of length, nearest first

export class Contacts {
  constructor(sys, mix, bank, api) { this.sys = sys; this.mix = mix; this.bank = bank; this.api = api; const V = sys.THREE.Vector3; this.a = new V(); this.b = new V(); this.c = new V(); this.n = new V(); this.slides = new Map(); this.recent = []; this.budget = 0; this.turn = 0; this.hits = 0; this.takes = new Map(); this.said = new WeakMap(); }

  /** The moving thing of material `mat` that is nearest to a point: gives mass and size, and lets a thing have its own sound. */
  who(mat, p, not) {
    const act = this.sys.physics?.active; if (!act || typeof act[Symbol.iterator] !== 'function') return null; let best = null, d0 = Infinity;
    for (const r of act) { if (r === not || r.mat !== mat || !r.p1) continue; const d = r.p1.distanceTo(p) - (r.radius ?? 0.05); if (d < d0) { d0 = d; best = r; } } return d0 < 0.12 ? best : null;
  }
  /**
   * A hit that is made already, for one whose own sound is not: another piece of the same size, then a little shorter or longer, then a size smaller or larger. [key, size] or null.
   * What comes later than an eighth of a second is not played at all, so in the first minutes most first hits were silent (28 Dec).
   */
  kin({ mat, s, t }, v) {
    for (const [ds, dt] of KIN) { const S = s + ds, T = t + dt; if (S < 0 || T < 0 || S >= SIZES.length || T >= TAUS.length) continue; for (let i = 0; i < 3; i++) { const k = `impact/${mat}/${S}/${T}/${(v + i) % 3}`; if (this.bank.has(k)) return [k, S]; } } return null;
  }
  /** info (optional): {a, b} physics records, {speed}. */
  impact(matA, matB, impulse, position, info = null) {
    if (!(impulse > 0) || this.budget > 26) return; const p = this.mix.locate(position, this.a), dist = p.distanceTo(this.mix.ear); if (dist > 45) return;
    const ra = info?.a ?? this.who(matA, p, null), rb = info?.b !== undefined ? info.b : this.who(matB, p, ra), side = (r, mat) => ({ mat: soundOf(mat), mass: r ? (r.mass ?? 1) : Infinity, size: r?.radius ? clamp(r.radius * 0.8, 0.015, 0.6) : undefined }), A = side(ra, matA), B = side(rb, matB);
    if (A.mass === Infinity && B.mass === Infinity) { A.mass = SOUND[A.mat].m * 4; A.size = 0.35; }                          // a door against its frame, a drawer against its stop
    const list = hit(A, B, impulse); if (list[0].db < 24) return;
    // things that land together: one hit per place and moment is enough
    const now = this.sys.time; for (const q of this.recent) if (now - q.t < 0.03 && q.p.distanceToSquared(p) < 0.0036 && q.db > list[0].db - 4) return;
    let slot = this.recent.length < 16 ? null : this.recent.reduce((m, q) => (q.t < m.t ? q : m)); if (!slot) this.recent.push((slot = { p: p.clone(), t: 0, db: 0 })); slot.p.copy(p); slot.t = now; slot.db = list[0].db; this.hits++;
    // metadata first ({"sound": name}), then what the thing is (things.js): its own sound instead of, or on top of, the bare material
    const own = ra?.hs?.sound ?? rb?.hs?.sound, thing = own && this.api.known(own) ? { to: own } : landingOf(ra, rb, A.mat, B.mat), db = list[0].db; let less = 0;
    if (thing) {
      // `once`: a plate that settles or a bike that falls over is one sound; what physics reports until it lies still is only the bare material. `over`: put down gently it is a plate on a table and nothing else
      const r = thingOf(ra) === thing ? ra : rb, again = !!(thing.once && r && now - (this.said.get(r) ?? -9) < thing.once);
      if (again) less = thing.with ?? -5; else if (db >= (thing.over ?? 0)) { if (thing.once && r) this.said.set(r, now); this.budget++; this.api.play(thing.to, { at: p, db: Math.min(thing.top ?? 120, db + (thing.add ?? 0)), rate: thing.rate ?? 1 }); if (thing.then && db > 45 && Math.random() < thing.then[2]) this.api.play(thing.then[0], { at: p, db: db + thing.then[1], delay: thing.then[3] * (0.8 + 0.5 * Math.random()) }); if (thing.with === undefined) return; less = thing.with; }
    }
    list.forEach((h, i) => {
      if (h.db < 24 || h.db < list[0].db - 14) return; this.budget++; const rec = h.mat === A.mat ? ra : rb, v = (rec?.id ?? 0) % 3, key = `impact/${h.mat}/${h.s}/${h.t}/${v}`, real = rec?.radius ? rec.radius * 0.8 : null;
      // the same thing is never hit twice in the same place: two takes in turn, the second one is made when it is needed for the first time
      const id = `${key}|${rec?.id ?? 0}`, take = this.takes.get(id) ? 0 : 1, job = { k: 'impact', mat: h.mat, s: h.s, t: h.t, v }, second = take && this.bank.get(key + '/b', { ...job, take: 1 }, 0.9); this.takes.set(id, second ? 1 : 0); if (this.takes.size > 200) this.takes.clear();
      const other = second || this.bank.has(key) ? null : this.kin(h, v); if (other) this.bank.get(key, job, 0.5);
      const rate = (real ? clamp((SIZES[other ? other[1] : h.s] / clamp(real, 0.015, 0.6)) ** 0.7, 0.78, 1.28) : 1) * (0.985 + 0.03 * Math.random()), gain = levelGain(h.db + less + (Math.random() - 0.5) * 1.5, 0), at = p.clone(), t0 = this.mix.ctx.currentTime;
      this.bank.when(other ? other[0] : second ? key + '/b' : key, job, (b) => { if (this.mix.ctx.currentTime - t0 < 0.12) this.mix.playOnce(b, { at, gain: gain * 10 ** (-b.laf / 20), rate, cut: clamp(2.6 / h.tau, 900, 20000) }); }, i ? 0 : -1);
    });
  }

  /** A thing leaves its place in a hand: its last edge taps what it stood on. db = level at 1 m. */
  tap(r, db, on = 'wood') {
    if (!r?.p1 || !(r.mass > 0)) return; const side = { mat: soundOf(r.mat), mass: r.mass, size: r.radius ? clamp(r.radius * 0.8, 0.015, 0.6) : undefined }, m = Math.min(r.mass, 80), v0 = 0.05, L = hit(side, { mat: soundOf(on), mass: Infinity }, m * v0)[0].db; this.impact(r.mat, on, m * clamp(v0 * 10 ** ((db - L) / 20), 0.002, 0.5), r.p1, { a: r, b: null });
  }
  /** Relative speed of the surfaces where two bodies touch. */
  slip(r, o, point, out) {
    out.copy(this.b.subVectors(point, r.p1)); out.crossVectors(r.wv, out).add(r.lv); if (o?.body && o.lv) { this.b.subVectors(point, o.p1); this.c.crossVectors(o.wv, this.b).add(o.lv); out.sub(this.c); } else if (o?.joint?.body && o.joint.body.linvel) { const l = o.joint.body.linvel(); out.x -= l.x; out.y -= l.y; out.z -= l.z; } return out;
  }
  update(dt) {
    this.budget = Math.max(0, this.budget - dt * 160); const phys = this.sys.physics, act = phys?.active, w = phys?.world; if (++this.turn & 1) return; for (const s of this.slides.values()) s.seen = false;
    if (act && w?.contactPairsWith && typeof act[Symbol.iterator] === 'function') {
      let n = 0; for (const r of act) {
        if (n >= MAX_BODIES) break; if (!r.awake || !r.body || !r.lv || r.p1.distanceTo(this.mix.ear) > REACH) continue; const speed = r.lv.length(), spin = r.wv.length() * (r.radius ?? 0.05); if (speed < 0.035 && spin < 0.05) continue; n++;
        let found = null; for (const c of r.colliders ?? []) { if (found) break; w.contactPairsWith(c, (o) => { if (found) return; const rec = phys.recs?.get(o.handle); if (!rec || rec === r) return; w.contactPair(c, o, (m) => { if (found || !m.numSolverContacts()) return; const p = m.solverContactPoint(0); if (!p) return; let N = 0; for (let i = 0; i < m.numContacts(); i++) N += m.contactImpulse(i); found = { rec, N, x: p.x, y: p.y, z: p.z }; }); }); }
        if (!found) continue; this.a.set(found.x, found.y, found.z); const v = this.slip(r, found.rec, this.a, this.n).length(), force = clamp(found.N * 120, 0.02, 200), rolls = v < 0.35 * speed && spin > 0.4 * speed && speed > 0.06, f = rolls ? speed : v; if (f < 0.04) continue;
        const pair = frictionClass(r.mat, found.rec.mat), own = pair === 'fabric' ? null : thingOf(r), name = rolls && own?.roll ? own.roll : !rolls && own?.drag ? own.drag : rolls ? (pair === 'fabric' ? null : pair === 'wood' || pair === 'rubber' || pair === 'paper' ? 'roll_wood' : 'roll_hard') : 'slide_' + pair; if (!name) continue;
        let s = this.slides.get(r); if (s && s.name !== name) { s.h.stop(0.08); s = null; } if (!s) { s = { name, h: this.api.loop(name, { at: r.p1, gain: 0, rate: 1 }), quiet: 0, seen: true, g: 0 }; this.slides.set(r, s); }
        // level grows with speed (about 9 dB per doubling at first) and with the square root of the load
        const g = clamp(0.5 * (f / 0.3) ** 1.2 * Math.sqrt(force / 5) * (rolls ? 0.8 : 1), 0, 1.6); s.g += (g - s.g) * 0.5; s.h.gain = s.g; s.h.rate = clamp(0.62 + 0.75 * Math.sqrt(f), 0.6, 1.9); s.seen = true; s.quiet = 0;
      }
    }
    for (const [r, s] of this.slides) if (!s.seen) { s.quiet += dt * 2; s.h.gain = s.g *= 0.4; if (s.quiet > 0.2) { s.h.stop(0.08); this.slides.delete(r); } }
  }
}
