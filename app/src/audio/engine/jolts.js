// A jolt travels. The bottles in the door of the fridge clink when it shuts, forks slide in their drawer, plates in a cupboard dance for a moment
// after a slam, a pane buzzes, hangers tick. Nobody asks for these sounds: the engine looks what really stands near the thing that was moved
// (physics.near) and lets the two largest groups answer. An empty drawer stays silent, a full one does not.
import { clamp } from '../dsp/core.js';

/** What starts a jolt: half size of the box that is searched (m, height in the middle), and how far below its own level a full shelf answers, dB. */
export const JOLTS = {
  fridge_close: { box: [0.5, 0.85, 0.5], less: 12 }, fridge_open: { box: [0.5, 0.85, 0.5], less: 9 },
  drawer_close: { box: [0.32, 0.12, 0.32], less: 5 }, drawer_open: { box: [0.32, 0.12, 0.32], less: 3 }, drawer_knock: { box: [0.35, 0.15, 0.35], less: 12 },
  cabinet_close: { box: [0.38, 0.45, 0.38], less: 13 }, latch_appliance: { box: [0.45, 0.5, 0.45], less: 14 }, lid_close: { box: [0.35, 0.25, 0.35], less: 14, only: 'stuff' },
  latch_door: { box: [1, 1, 1], less: 26, least: 66 }, door_slam: { box: [2.6, 1.4, 2.6], less: 38, panes: true }, door_slam_heavy: { box: [3, 1.4, 3], less: 37, panes: true }, latch_slider: { box: [1.2, 1.2, 1.2], less: 30, least: 66 },
  floor: { box: [2.2, 1.3, 2.2], less: 29 },                                      // somebody lands hard on boards (engine/body.js)
};
/** Which group a record belongs to: [sound, material, lightest, heaviest kg, how many it takes, dB against the others]. First match. */
const GROUPS = [
  ['cutlery_shift', /^metal$|metal_thin/, 0.015, 0.25, 4, 4], ['bottles_clink', /^glass$|liquid_full/, 0.2, 3, 2, 0], ['dishes_rattle', /glass|ceramic/, 0.03, 4, 2, 0],
  ['tins_knock', /metal/, 0.25, 6, 2, -2], ['clutter_shift', /plastic|wood|cardboard|paper|rubber/, 0.002, 1.5, 5, -1],
];
export const groupOf = (r) => (r.kind !== 'prop' || r.held ? null : /hanger/.test(String(r.hs?.name ?? '')) ? 'hanger_tick' : GROUPS.find(([, mat, lo, hi]) => mat.test(r.mat ?? '') && (r.mass ?? 0.2) >= lo && (r.mass ?? 0.2) <= hi)?.[0] ?? null);
const NEED = { ...Object.fromEntries(GROUPS.map((g) => [g[0], g[4]])), hanger_tick: 2 }, EXTRA = { ...Object.fromEntries(GROUPS.map((g) => [g[0], g[5]])), hanger_tick: 0 };

export class Jolts {
  constructor(sys, api) { this.sys = sys; this.api = api; this.last = new Map(); this.at = new sys.THREE.Vector3(); this.half = { x: 0, y: 0, z: 0 }; }
  /** name: key of JOLTS, p: where, L: dB(A) at 1 m of the sound that shook. Returns the names that answered. */
  from(name, p, L) {
    const J = JOLTS[name], phys = this.sys.physics; if (!J || !phys?.near || L < (J.least ?? 38)) return []; const now = this.sys.time ?? 0, k = name === 'floor' ? 'floor' : `${name}/${Math.round(p.x * 2)}/${Math.round(p.z * 2)}`; if (now - (this.last.get(k) ?? -9) < 0.4) return []; this.last.set(k, now); if (this.last.size > 60) this.last.clear();
    const [x, y, z] = J.box; Object.assign(this.half, { x, y, z }); const groups = new Map(); let seen = 0;
    try { for (const r of phys.near(p, this.half)) { if (++seen > 500) break; const g = groupOf(r); if (!g || !r.p1 || (J.only === 'stuff' && g === 'dishes_rattle')) continue; const e = groups.get(g) ?? groups.set(g, { n: 0, at: new this.sys.THREE.Vector3() }).get(g); e.n++; e.at.add(r.p1); } } catch { return []; }                                                  // the physics world may be in the middle of something
    const said = [], list = [...groups].filter(([g, e]) => e.n >= NEED[g]).sort((a, b) => b[1].n / NEED[b[0]] - a[1].n / NEED[a[0]]).slice(0, 2);
    list.forEach(([g, e], i) => { const db = L - J.less + EXTRA[g] + clamp(3 * Math.log2(e.n / (2 * NEED[g])), -4, 5) - 3 * i + 3 * (Math.random() - 0.5); if (db < 25) return; this.api.play(g, { at: e.at.multiplyScalar(1 / e.n), db: Math.min(db, 64), delay: 0.004 + 0.03 * Math.random() + 0.03 * i }); said.push(g); });
    if (J.panes) { let best = null, d0 = 4.5; for (const u of this.sys.panes?.units ?? []) { const c = u.centre; if (!c || u.sheets?.some?.((s) => s.state === 2) || /mirror|bulb|screen/.test(u.kind ?? '')) continue; const d = Math.hypot(c.x - p.x, c.y - p.y, c.z - p.z); if (d < d0) { d0 = d; best = c; } } if (best && L > 80) { this.api.play('pane_buzz', { at: this.at.copy(best), db: L - 38 - 2 * d0 + 3 * (Math.random() - 0.5), delay: 0.01 + d0 / 343 }); said.push('pane_buzz'); } }
    return said;
  }
}
