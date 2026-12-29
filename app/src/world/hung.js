// Pictures of their own for single frames. The files of the rooms hang one work in several places (the sloop three times, the kayaks seven times), because a picture is a place on a shared sheet. Here a frame
// gets another place on the same sheet, or another material: only the UV of its picture changes, no shape and no light. The new places are filled by cook/film/art/compose.mjs, titles and rights stand in
// assets-src/CREDITS_FILM.md. What does not hang there any more after an assembly, or holds another picture by then, is left alone. ?no=hung: as in the files.
import * as THREE from 'three';
import { without } from '../render/config.js';

/** Places on the sheets in pixels, from the top left: [x, y, w, h], turned: the picture lies on its side (its top is on the right). */
const SHEETS = {
  shm_print: { size: 4096, photo0: [8, 8, 600, 800], photo1: [1240, 8, 800, 600], photo2: [624, 8, 600, 800], photo3: [2056, 8, 800, 600],
    waterloo: [8, 3344, 640, 480], lone_canoe: [656, 3344, 640, 480, 'turned'], jeep: [1304, 3344, 640, 480], sanderling: [1952, 3344, 640, 480], paddle: [2600, 3344, 360, 480], red_sail: [2968, 3344, 360, 480, 'turned'], sailboat: [3336, 3344, 360, 480],
    dog_days: [3704, 3344, 360, 480, 'turned'], clouds: [8, 3832, 340, 255], bay: [356, 3832, 340, 255], farm_dog: [704, 3832, 340, 255], lake_dog: [1052, 3832, 340, 255], retriever: [1400, 3832, 340, 255, 'turned'], pier: [1748, 3832, 340, 255, 'turned'],
    flowers: [2096, 3832, 340, 255, 'turned'], swiftcurrent: [2444, 3832, 340, 255, 'turned'] },
  decor_art: { size: 2048, boats: [456, 1100, 448, 336], cape_horn: [968, 4, 480, 640, 'turned'], coast: [1364, 648, 336, 448, 'turned'] },
};
/** room: {thing: [material, place]}. Without a place the picture is the whole of the material. */
const HUNG = {
  f1_study: { study_photo_2: ['shm_print', 'swiftcurrent'], study_photo_3: ['shm_print', 'flowers'], piano_photo: ['shm_print', 'retriever'], oak_photo: ['shm_print', 'pier'] },
  f2_primary: { art_bed: ['liv_art_bed'], sm_primary_photo_1: ['shm_print', 'waterloo'], sm_primary_photo_2: ['shm_print', 'sailboat'], sm_primary_photo_3: ['shm_print', 'clouds'] },
  f1_living: { ls_frame_0: ['shm_print', 'bay'], ls_frame_1: ['shm_print', 'dog_days'] }, f2_guest: { sm_guest_photo: ['shm_print', 'red_sail'] }, f2_hallbath: { sm_hallbath_photo: ['shm_print', 'paddle'] },
  f2_hall: { art_hall_boats: ['decor_art', 'cape_horn'], photo_hall_fall: ['decor_art', 'coast'] },
  f2_kid: { photo_dresser_kid: ['shm_print', 'farm_dog'] }, f2_office: { office_photo_shelf: ['shm_print', 'lake_dog'], sm_office_photo_1: ['shm_print', 'jeep'] }, f3_loft: { sm_loft_photo_1: ['shm_print', 'lone_canoe'], sm_loft_photo_2: ['shm_print', 'sanderling'] },
};
/** Pictures that hang without their pane, like behind museum glass: along the hall one sees them at a flat angle, and there each pane mirrored the window at the end of it, sky and red chimney, brighter than the picture. */
const BARE = { f2_hall: /^(art|photo|map)_hall/, f1_study: /^print_lake$/ };
const ALONE = new Set(['liv_photo_1', 'liv_photo_2', 'liv_art_abstract']), named = (n) => n.userData.name ?? n.name;      // ALONE: one picture fills the material

/** The same shape with its picture at another place: {geometry} or null when there is no picture of these sheets on it. */
export function moved(g, name, to, cell) {
  const uv = g.attributes.uv, D = SHEETS[to]; if (!uv || (cell && !D?.[cell])) return null; if (!cell) return ALONE.has(name) ? g : null;
  const from = ALONE.has(name) ? [[0, 0, 1, 1]] : name === to ? Object.entries(D).filter(([k]) => /^(photo\d|boats)$/.test(k)).map(([, r]) => r.map((v) => v / D.size)) : [], [X, Y, W, H, turned] = D[cell], e = 0.0006, a = new Float32Array(uv.count * 2); let n = 0;
  for (let i = 0; i < uv.count; i++) {
    const u = uv.getX(i), v = uv.getY(i), r = from.find(([x, y, w, h]) => u > x - e && u < x + w + e && v > y - e && v < y + h + e); a[i * 2] = u; a[i * 2 + 1] = v; if (!r) continue; n++;
    const s = Math.min(1, Math.max(0, (u - r[0]) / r[2])), t = Math.min(1, Math.max(0, (v - r[1]) / r[3])), p = turned ? 1 - t : s, q = turned ? s : t, half = ALONE.has(name) ? 0.5 : 0; a[i * 2] = (X + half + p * (W - 2 * half)) / D.size; a[i * 2 + 1] = (Y + half + q * (H - 2 * half)) / D.size;
  }
  if (!n) return null; const o = new THREE.BufferGeometry(); for (const [k, x] of Object.entries(g.attributes)) o.setAttribute(k, k === 'uv' ? new THREE.BufferAttribute(a, 2) : x); if (g.index) o.setIndex(g.index); o.boundingBox = g.boundingBox; o.boundingSphere = g.boundingSphere; return o;
}

/** W: sys.world. sys.hung.done: [room, thing, place] for whoever wants to know. */
export function createHung(sys, W) {
  const S = (sys.hung = { done: [], off: without(sys).has('hung') }); if (S.off) return S; const swap = (room, thing, r, to, cell) => {
    const m = r.mesh, g = moved(m.geometry, r.name, to, cell); if (!g || g === m.geometry && r.name === to) return; if (g !== m.geometry) { m.geometry = g; W.batches.forget(r); }          // the batch keeps the old shape otherwise
    if (r.name !== to) { r.name = to; r.checked.setScalar(1e9); }          // records.js puts the other material on at its next look
    S.done.push([room.id, thing, cell ?? to]); W.records.touch(m);
  };
  const bare = (room) => {
    const list = BARE[room.id]; if (!list || !room.group) return; room.group.traverse((n) => { const w = n.isMesh && n.parent ? named(n.parent) : null, r = w && list.test(w) && W.records.byMesh.get(n); if (r && /glass/.test(r.name)) { n.visible = false; W.records.touch(n); S.done.push([room.id, w, 'no pane']); } });
  };
  const hang = async (room) => {
    const list = HUNG[room.id]; if (!list || !room.group) return; const todo = [];
    room.group.traverse((n) => { const w = n.isMesh && n.parent ? named(n.parent) : null, what = w && list[w], r = what && W.records.byMesh.get(n); if (r && (ALONE.has(r.name) || SHEETS[r.name])) todo.push([w, r, ...what]); });
    for (const to of new Set(todo.map((x) => x[2]))) if (!W.materials.has(to)) return; else await W.materials.ready(to);          // the picture first: nothing white hangs there
    for (const [w, r, to, cell] of todo) if (room.loaded !== false && W.records.byMesh.get(r.mesh) === r) try { swap(room, w, r, to, cell); } catch (e) { sys.report(`hung ${room.id} ${w}`, e); }
  };
  W.onRoom((room) => { bare(room); hang(room).catch((e) => sys.report(`hung ${room.id}`, e)); }); return S;
}
