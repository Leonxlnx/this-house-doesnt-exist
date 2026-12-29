// Small repairs of single things on the way from the room file into the picture, for what only a new assembly could put right in the file itself. Each of them looks first whether the fault
// is there: a file that is right is left alone, so nothing has to be taken out here after the next assembly. Runs once per room, before its first picture. ?no=mends switches it off.
//   inwards   cloth whose faces look inwards (band() of blender/assets/bedroom/bed_made.py): one saw the inner side of its lower layer, without light, and the duvet came through it
//   round     the rings of the foyer lamp: 64 straight pieces become round ones. Only for the film (?shot=1): it costs the start some tenths of a second and shows only in a large still picture
//   lit       the burnt-out candle of the foyer lamp burns like the eleven others
//   lower     a layer that comes through the one above it: the grout of the shower floor goes 2 mm down, it stood above the little tiles in patches
//   gone      a part of a merged thing without its owner: the hook of the scarf and of the key, when the tidy level has taken scarf and key away
import * as THREE from 'three';
import { without } from '../render/config.js';

const MENDS = {
  f2_primary: [['inwards', /^bed_(turned|blanket)/], ['gone', /^s_dt_atlas$/, { owner: 'sm_primary_scarf', x: [1.15, 1.21], y: [4.97, 5.09], z: [-11.71, -11.61] }]],
  f2_primary_bath: [['lower', /^s_bath_fixtures_grout$/, { by: 0.002, above: 3.405 }]],
  f2_guest: [['inwards', /^bed_(turned|blanket)/]],
  f2_kid: [['inwards', /^sheet_turned/], ['gone', /^s_dt_atlas$/, { owner: 'sm_kid_key', x: [11.22, 11.28], y: [4.41, 4.51], z: [-6.5, -6.45] }]],
  f1_foyer: [['round', /^s_metal_black$/, { x: 5.83, z: -2.35, y0: 4.1, y1: 5.0, r0: 0.25, r1: 0.5, step: 0.03 }], ['lit', /^s_out_bulb_dead$/, { like: /^s_light_bulb_warm$/ }]],
};
const named = (n) => n.userData.name ?? n.name;

/** Room for the volume a closed skin holds: below zero when its faces look inwards. */
function volume(g) {
  const p = g.attributes.position, ix = g.index.array, x0 = p.getX(ix[0]), y0 = p.getY(ix[0]), z0 = p.getZ(ix[0]); let v = 0;
  for (let i = 0; i < ix.length; i += 3) {
    const a = ix[i], b = ix[i + 1], c = ix[i + 2], ax = p.getX(a) - x0, ay = p.getY(a) - y0, az = p.getZ(a) - z0, bx = p.getX(b) - x0, by = p.getY(b) - y0, bz = p.getZ(b) - z0, cx = p.getX(c) - x0, cy = p.getY(c) - y0, cz = p.getZ(c) - z0;
    v += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx);
  } return v;
}
/** The same shape under another number, so that a batch lets go of it (records.js, check). */
function same(g) { const n = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(g.attributes)) n.setAttribute(k, a); n.boundingBox = g.boundingBox; n.boundingSphere = g.boundingSphere; return n; }

const HOW = {
  inwards(m) {
    const g = m.geometry; if (!g.index || !(volume(g) < 0)) return false; const n = same(g), ix = g.index.array.slice(), a = g.attributes.normal, N = new Int16Array(a.count * 4);
    for (let i = 0; i < ix.length; i += 3) { const t = ix[i + 1]; ix[i + 1] = ix[i + 2]; ix[i + 2] = t; }
    for (let i = 0; i < a.count; i++) { N[i * 4] = -a.getX(i) * 32767; N[i * 4 + 1] = -a.getY(i) * 32767; N[i * 4 + 2] = -a.getZ(i) * 32767; }
    n.setIndex(new THREE.BufferAttribute(ix, 1)); n.setAttribute('normal', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(N, 4), 3, 0, true)); m.geometry = n; return true;
  },
  /** Edges that go along a ring are halved until none is longer than `step`, the new corners lie on the circle. An edge is halved for both of its faces, so nothing opens. */
  round(m, { x, z, y0, y1, r0, r1, step }) {
    const g = m.geometry; if (!g.index) return false; const E = m.matrixWorld.elements; if (Math.abs(E[0] - 1) + Math.abs(E[5] - 1) + Math.abs(E[10] - 1) > 1e-6) return false;      // it stands as it was built
    // only the triangles of the ring itself are looked at closely: the mesh holds all black metal of the room
    const at = g.attributes.position, cx = x - E[12], cz = z - E[14], lo = y0 - E[13], hi = y1 - E[13], ring = new Uint8Array(at.count); for (let i = 0; i < at.count; i++) { const y = at.getY(i); if (y <= lo || y >= hi) continue; const r = Math.hypot(at.getX(i) - cx, at.getZ(i) - cz); if (r > r0 && r < r1) ring[i] = 1; }
    const all = g.index.array, rest = []; let list = []; for (let t = 0; t < all.length; t += 3) (ring[all[t]] && ring[all[t + 1]] && ring[all[t + 2]] ? list : rest).push(all[t], all[t + 1], all[t + 2]); if (!list.length) return false;
    const seen = new Map(), keep = []; list = list.map((i) => { let k = seen.get(i); if (k === undefined) { seen.set(i, (k = keep.length)); keep.push(i); } return k; });                 // the corners of the ring under numbers of their own, behind all others
    const names = Object.keys(g.attributes), size = names.map((k) => g.attributes[k].itemSize), out = names.map((k, q) => { const c = g.attributes[k], l = []; for (const i of keep) for (let e = 0; e < size[q]; e++) l.push(c.getComponent(i, e)); return l; }), np = names.indexOf('position'), nn = names.indexOf('normal'), P = out[np];
    const radius = (i) => Math.hypot(P[i * 3] - cx, P[i * 3 + 2] - cz); let cut = 0;
    for (let round = 0; round < 2; round++) {
      const mid = new Map(), next = []; const half = (a, b) => {
        const dx = P[a * 3] - P[b * 3], dz = P[a * 3 + 2] - P[b * 3 + 2]; if (dx * dx + dz * dz < step * step) return -1; const ra = radius(a), rb = radius(b); if (Math.abs(ra - rb) > 0.012 || Math.abs(P[a * 3 + 1] - P[b * 3 + 1]) > 0.04) return -1;      // along the ring, not across to a spoke
        const k = a < b ? a * 1e6 + b : b * 1e6 + a, was = mid.get(k); if (was !== undefined) return was; const i = P.length / 3; mid.set(k, i);
        out.forEach((l, q) => { for (let c = 0; c < size[q]; c++) l.push((l[a * size[q] + c] + l[b * size[q] + c]) / 2); }); const r = Math.hypot(P[i * 3] - cx, P[i * 3 + 2] - cz), s = (ra + rb) / 2 / r; P[i * 3] = cx + (P[i * 3] - cx) * s; P[i * 3 + 2] = cz + (P[i * 3 + 2] - cz) * s;
        if (nn >= 0) { const N = out[nn], l = Math.hypot(N[i * 3], N[i * 3 + 1], N[i * 3 + 2]) || 1; for (let c = 0; c < 3; c++) N[i * 3 + c] /= l; } return i;
      };
      for (let t = 0; t < list.length; t += 3) {
        const [a, b, c] = [list[t], list[t + 1], list[t + 2]], ab = half(a, b), bc = half(b, c), ca = half(c, a), n = (ab >= 0) + (bc >= 0) + (ca >= 0); if (!n) { next.push(a, b, c); continue; } cut++;
        if (n === 3) next.push(a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca);
        else if (n === 1) { if (ab >= 0) next.push(a, ab, c, ab, b, c); else if (bc >= 0) next.push(b, bc, a, bc, c, a); else next.push(c, ca, b, ca, a, b); }
        else { const [p, q, r, pq, qr] = ca < 0 ? [a, b, c, ab, bc] : ab < 0 ? [b, c, a, bc, ca] : [c, a, b, ca, ab]; next.push(p, pq, qr, pq, q, qr, p, qr, r); }          // pq and qr are halved
      } list = next;
    }
    if (!cut) return false; const n = new THREE.BufferGeometry(), old = at.count, count = old + P.length / 3, ix = new (count > 65535 ? Uint32Array : Uint16Array)(rest.length + list.length); ix.set(rest); for (let i = 0; i < list.length; i++) ix[rest.length + i] = list[i] + old;
    names.forEach((k, q) => { const c = g.attributes[k], w = size[q], v = new Float32Array(count * w); for (let i = 0; i < old; i++) { v[i * w] = c.getX(i); if (w > 1) v[i * w + 1] = c.getY(i); if (w > 2) v[i * w + 2] = c.getZ(i); if (w > 3) v[i * w + 3] = c.getW(i); } v.set(out[q], old * w); n.setAttribute(k, new THREE.BufferAttribute(v, w)); });
    n.setIndex(new THREE.BufferAttribute(ix, 1)); n.boundingBox = g.boundingBox; n.boundingSphere = g.boundingSphere; m.geometry = n; return true;
  },
  /** Corners of the lying layer above a height go down by a little. */
  lower(m, { by, above }) {
    const g = m.geometry, a = g.attributes.position, y0 = m.matrixWorld.elements[13], P = new Float32Array(a.count * 3); let any = false; for (let i = 0; i < a.count; i++) { const y = a.getY(i), low = y + y0 > above; if (low) any = true; P[i * 3] = a.getX(i); P[i * 3 + 1] = low ? y - by : y; P[i * 3 + 2] = a.getZ(i); }
    if (!any) return false; const n = same(g); n.setIndex(g.index); n.setAttribute('position', new THREE.BufferAttribute(P, 3)); m.geometry = n; return true;
  },
  /** Triangles that lie wholly in a box (world, metres) are left out. */
  gone(m, { owner, x, y, z }, all, room) {
    for (const e of room.entities) if (e.id === owner) return false; const g = m.geometry; if (!g.index) return false; const a = g.attributes.position, E = m.matrixWorld.elements, inside = new Uint8Array(a.count); let any = false;
    for (let i = 0; i < a.count; i++) { const X = a.getX(i) + E[12]; if (X <= x[0] || X >= x[1]) continue; const Y = a.getY(i) + E[13], Z = a.getZ(i) + E[14]; if (Y > y[0] && Y < y[1] && Z > z[0] && Z < z[1]) { inside[i] = 1; any = true; } } if (!any) return false;
    const ix = g.index.array.slice(); let w = 0; for (let t = 0; t < ix.length; t += 3) if (!(inside[ix[t]] && inside[ix[t + 1]] && inside[ix[t + 2]])) { ix[w++] = ix[t]; ix[w++] = ix[t + 1]; ix[w++] = ix[t + 2]; } const n = same(g); n.setIndex(new THREE.BufferAttribute(ix.slice(0, w), 1)); m.geometry = n; return true;
  },
  lit(m, { like }, all) { const l = all.find((n) => like.test(named(n))); if (!l) return false; m.material = l.material; m.castShadow = l.castShadow; return true; },
};

/** W: sys.world. Returns {done: [room, thing, what]} for whoever wants to know. */
export function createMends(sys, W) {
  const S = (sys.mends = { done: [], off: without(sys).has('mends') }); if (S.off) return S;
  W.onRoom(function* mend(room) {                 // one thing per picture
    const list = MENDS[room.id]; if (!list || !room.group) return; const all = []; room.group.traverse((n) => { if (n.isMesh && !/^col_/.test(named(n))) all.push(n); });
    for (const [how, what, more] of list) for (const m of all) {
      if ((how === 'round' && !sys.shot) || m.geometry.mended?.includes(how) || (!what.test(named(m)) && !(m.parent && what.test(named(m.parent))))) continue; yield; if (!room.loaded) return;
      try { const was = m.geometry.mended ?? []; if (HOW[how](m, more ?? {}, all, room)) { if (how !== 'lit') m.geometry.mended = [...was, how]; S.done.push([room.id, m.name, how]); W.records?.touch?.(m); } } catch (e) { sys.report(`mend ${room.id} ${m.name}`, e); }
    }
  }); return S;
}
