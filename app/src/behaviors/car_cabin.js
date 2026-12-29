// The new inside of the family car, for as long as the car in the rooms is the older one (its hs has no "cabin": 2): build/car/suv.json + suv.bin hold the whole car as blender/assets/outside/car_suv.py builds it now
// (written by app/car.py), and the copy that is drawn while one drives (car_drive.js, class Copy) is made out of these pieces instead of those of the room. After the next assembly nothing of this is fetched any more.
// ?no=cabin leaves it out. 1.6 MB, fetched when somebody comes within 9 m of the car.
export const EDITION = 2;
const NAMES = { cars_cabin: { type: 'standard', color: [0.3, 0.3, 0.3], size: [1, 1], rough: [0, 1], normal: 1, col: 'car/cabin_col.ktx2', nrm: 'car/cabin_nrm.ktx2', orm: 'car/cabin_orm.ktx2', metalMap: true, aoStrength: 0 }, cars_frit: { type: 'decal', color: [0.04, 0.04, 0.04], size: [0.013, 0.026], rough: 0.3, col: 'car/frit.ktx2' } };
const S = { state: 'none', plan: null, data: null, job: null };
export const state = S;

/** Has the car of the room what is drawn here itself already? */
export const fresh = (sys, root) => (sys.hs?.(root)?.cabin ?? 0) >= EDITION;
/** Fetches it once. Never throws: without the files the copy looks as before. */
export function load(sys, root, get = globalThis.fetch) {
  if (S.job) return S.job; if (fresh(sys, root) || (sys.params?.get?.('no') ?? '').split(',').includes('cabin') || !get || typeof DecompressionStream === 'undefined') { S.state = 'off'; return (S.job = Promise.resolve(null)); } S.state = 'loading';
  const file = async (n) => { const r = await get(`/build/car/${n}`); if (!r.ok) throw new Error(`${n}: ${r.status}`); return r; };
  return (S.job = (async () => {
    try {
      const [plan, raw] = await Promise.all([file('suv.json').then((r) => r.json()), file('suv.bin').then((r) => r.arrayBuffer())]), u = new Uint8Array(raw), data = u[0] === 31 && u[1] === 139 ? await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : raw;
      const M = sys.world?.materials; if (M?.define) for (const [k, d] of Object.entries(NAMES)) if (!M.has(k)) { M.define({ [k]: d }); M.ready?.(k)?.catch?.(() => {}); } S.plan = plan; S.data = data; S.state = 'ready'; return S;
    } catch (e) { S.state = 'off'; sys.report?.('car: inside', e); return null; }
  })());
}
/** What the copy needs, or null: not there (yet). */
export const pieces = () => (S.state === 'ready' ? S.plan.parts : null);
/** Nobody has to wait for it any longer. */
export const settled = () => S.state === 'ready' || S.state === 'off';
/** Positions, normals, texture places (v from above, as in a glTF file) and corners of one piece. */
export function unpack(p) {
  const b = S.data, [a, n, u, i] = p.at, q = new Uint16Array(b, a, p.n * 3), m = new Int8Array(b, n, p.n * 4), t = new Uint16Array(b, u, p.n * 2), P = new Float32Array(p.n * 3), N = new Float32Array(p.n * 3), U = new Float32Array(p.n * 2), k = 1 / 65535;
  for (let j = 0; j < p.n; j++) { for (let c = 0; c < 3; c++) { P[j * 3 + c] = p.lo[c] + q[j * 3 + c] * k * p.s[c]; N[j * 3 + c] = m[j * 4 + c] / 127; } U[j * 2] = p.ul[0] + t[j * 2] * k * p.us[0]; U[j * 2 + 1] = 1 - (p.ul[1] + t[j * 2 + 1] * k * p.us[1]); }
  return { P, N, U, I: p.wide ? new Uint32Array(b, i, p.i) : new Uint16Array(b, i, p.i) };
}
