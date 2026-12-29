// The dust, the prints and the marks of the whole house, finished (render/wear_field.js says what they are). One piece per room, so that a room which has changed since only leaves its own place empty and is computed by the page.
//   lists of the file: c<i> the cells of a room (four numbers each), k<i> which of them the room fills, marks: ten numbers for every mark, in the order in which they were laid
// Nothing imported that needs three.js: it runs beside the page.
import { MARKS, layMark, volume } from '../render/wear_marks.js';

const MARK = 10;
/** Copies the cells of one room into the field. */
function lay(f, [i0, j0, k0, i1, j1, k1], cells, filled) {
  const nx = i1 - i0, G = f.n, to = new Uint32Array(f.data.buffer, f.data.byteOffset, f.data.byteLength >> 2), from = new Uint32Array(cells.buffer, cells.byteOffset, cells.byteLength >> 2); let c = 0;
  for (let j = j0; j < j1; j++) for (let k = k0; k < k1; k++) { const o = (k * G[1] + j) * G[0] + i0; for (let i = 0; i < nx; i++, c++) if (filled[c]) to[o + i] = from[c]; }
}
const markOf = (t, i) => { const o = i * MARK; return { kind: MARKS[t[o]], variant: t[o + 1], code: t[o + 2], x: t[o + 3], y: t[o + 4], z: t[o + 5], a: t[o + 6], hu: t[o + 7], hv: t[o + 8], s: t[o + 9] }; };
/** One room of the file into a field: true when it fits. */
export function layRoom(f, { info, lists }, i) { const r = info.rooms[i]; lay(f, r.box, lists[`c${i}`], lists[`k${i}`]); for (let q = r.from; q < r.to; q++) layMark(f, markOf(lists.marks, q)); return r; }

/** The cells of one room out of the field, right after it was written there: the next room writes over its edge. known: of roomField(). -> {cells, filled} */
export function pieceOf(f, [i0, j0, k0, i1, j1, k1], known) {
  const nx = i1 - i0, n = nx * (j1 - j0) * (k1 - k0), filled = new Uint8Array(n), cells = new Uint32Array(n), D = new Uint32Array(f.data.buffer, f.data.byteOffset, f.data.byteLength >> 2); let c = 0;
  for (let j = j0; j < j1; j++) for (let k = k0; k < k1; k++) { const o = (k * f.n[1] + j) * f.n[0] + i0; for (let i = 0; i < nx; i++, c++) if (known[c] === 1 || known[c] === 2) { filled[c] = 1; cells[c] = D[o + i]; } } return { cells: new Uint8Array(cells.buffer), filled };
}
/** What app/made.mjs writes down: rooms = [{id, key, box, piece: {cells, filled}, list: the marks that found a place, marks: {count, missed}}], f: the field they were written into. */
export function packWear(rooms, f, level) {
  const lists = {}, info = { level, n: f.n, lo: f.lo, rooms: [] }, table = []; let from = 0;
  rooms.forEach((r, i) => {
    lists[`c${i}`] = r.piece.cells; lists[`k${i}`] = r.piece.filled; for (const m of r.list) table.push(MARKS.indexOf(m.kind), m.variant, m.code, m.x, m.y, m.z, m.a, m.hu, m.hv, m.s);
    info.rooms.push({ id: r.id, key: r.key, box: r.box, from, to: (from += r.list.length), marks: r.marks });
  });
  lists.marks = Float64Array.from(table); return { info, lists };
}
export const marksOf = ({ info, lists }, i) => { const l = [], r = info.rooms[i]; for (let q = r.from; q < r.to; q++) l.push(markOf(lists.marks, q)); return l; };

/** For the page: the whole field out of the rooms that are still the same. want: {rooms: {id: key}, level, lo, n} -> {info: {rooms: [ids], marks: {id: {count, missed}}}, lists: {data}}, or null when nothing of it fits. */
export function putTogether(file, { rooms, level, lo, n }) {
  const { info } = file; if (info.level !== level || info.lo.some((v, i) => v !== lo[i]) || info.n.some((v, i) => v !== n[i])) return null; const vol = volume(n), f = { lo, n, vol, data: new Uint8Array(n[0] * n[1] * vol.depth * 4), touched: null }, there = [], marks = {};
  info.rooms.forEach((r, i) => { if (rooms[r.id] !== r.key) return; layRoom(f, file, i); there.push(r.id); marks[r.id] = r.marks; }); return there.length ? { info: { rooms: there, marks }, lists: { data: f.data } } : null;
}
