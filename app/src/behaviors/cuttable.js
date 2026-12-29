// Food that a knife can cut (pack blender/assets/food, hs from produce_build.py). The cut itself is done by cutter.js and food_cut.js; this one puts the right
// picture on the new faces: a star of segments when a lemon is cut across, core and pips when an apple is cut through the stem, crumb with a rim of crust in bread.
//   "cut": {"axis", "frame", "inside", "section", "how", ...  see food_cut.js,
//           "pic": {"across": [u, v, rx, ry], "along": [u, v, rx, ry], "pole": [x, y, z]}          round pictures: middle and half size in the atlas (v from the top), pole = towards the stem, three axes
//               or {"patch": [u, v, du, dv, hw, hh], "rim": [u0, u1, v_crust, v_crumb, along, wide]}   real size: uv per metre, half size of the patch in metres; strip along the outline
//   }
// Only the fresh face is painted: the knife keeps older faces of a piece in the same mesh, behind the new triangles.
// A left click with a knife in the hand cuts too.
import * as THREE from 'three';
import { having, matName } from './use_common.js';
import { toast, toasted } from './appliance_util.js';

const out = new THREE.Vector3(), up = new THREE.Vector3(), right = new THREE.Vector3(), pole = new THREE.Vector3(), q = new THREE.Quaternion(), a = new THREE.Vector3();
const parse = (node) => { const h = node?.userData?.hs; try { return typeof h === 'string' ? JSON.parse(h) : h ?? {}; } catch { return {}; } };
const reach = (h, d) => Math.max(Math.abs(d.x) * h[0] + Math.abs(d.y) * h[1] + Math.abs(d.z) * h[2], 1e-4);
const spot = (P, i) => `${Math.round(P.getX(i) * 1e6)},${Math.round(P.getY(i) * 1e6)},${Math.round(P.getZ(i) * 1e6)}`;
/** The two directions of the picture in the frame of the food: the same rule as in food_cut.js. */
function axesOf(normal) { up.set(0, 1, 0); if (Math.abs(normal.y) > 0.8) up.set(0, 0, -1); up.addScaledVector(normal, -up.dot(normal)).normalize(); right.crossVectors(up, normal).normalize(); }

/** How many corners at the start of the mesh belong to the fresh face: they look along `dir` and lie the farthest out. */
export function freshOf(g, dir) {
  const P = g.attributes.position, N = g.attributes.normal; let far = -Infinity; for (let i = 0; i < P.count; i++) far = Math.max(far, P.getX(i) * dir.x + P.getY(i) * dir.y + P.getZ(i) * dir.z);
  let k = 0; while (k < P.count && N.getX(k) * dir.x + N.getY(k) * dir.y + N.getZ(k) * dir.z > 0.999 && P.getX(k) * dir.x + P.getY(k) * dir.y + P.getZ(k) * dir.z > far - 2e-5) k++; return k - (k % 3);
}
/** Round picture (uv 0..1 over the whole section comes in), turned so that the stem of the picture points to the stem of the fruit. */
export function paintRound(uv, count, pic, normal, h) {
  axesOf(normal); pole.fromArray(pic.pole ?? [0, 1, 0]); const across = Math.abs(pole.dot(normal)) > 0.7, [cu, cv, rx, ry] = (across ? pic.across : pic.along) ?? pic.across, t = across ? 0 : Math.atan2(pole.dot(right) / reach(h, right), pole.dot(up) / reach(h, up)), s = Math.sin(t), k = Math.cos(t);
  for (let i = 0; i < count; i++) { let x = (uv.getX(i) - 0.5) * 2, y = (0.5 - uv.getY(i)) * 2; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } uv.setXY(i, cu + (x * k - y * s) * rx, cv - (x * s + y * k) * ry); }
  uv.needsUpdate = true; return across ? 'across' : 'along';
}
/** Flat stuff in real size (uv in metres comes in): another place of the patch for every cut, smaller when the face is larger than the patch. */
export function paintPatch(uv, from, count, [cu, cv, du, dv, hw, hh], shift = 0) {
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity; for (let i = from; i < count; i++) { const x = uv.getX(i), y = uv.getY(i); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  const w = (x1 - x0) / 2, h = (y1 - y0) / 2, mx = (x0 + x1) / 2, my = (y0 + y1) / 2, k = Math.min(1, hw / Math.max(w, 1e-6), hh / Math.max(h, 1e-6)), ox = (hw - w * k) * Math.sin(shift * 12.9), oy = (hh - h * k) * Math.sin(shift * 7.7 + 1);
  for (let i = from; i < count; i++) uv.setXY(i, cu + ((uv.getX(i) - mx) * k + ox) * du, cv + ((uv.getY(i) - my) * k + oy) * dv); uv.needsUpdate = true;
}

/**
 * The fresh face with a strip of crust along its outline: {pos, uv, strip} for its triangles, the strip first, or null when the face is not surrounded by crust,
 * has a hole or is too narrow. The outline stays where it was, so the piece stays closed. skins: the meshes of the crust. normal: the one food_cut.js worked with.
 */
export function crusted(g, count, [u0, u1, v0, v1, along, wide], dir, skins, normal) {
  const P = g.attributes.position, U = g.attributes.uv, crust = new Set(); let far = P.getX(0) * dir.x + P.getY(0) * dir.y + P.getZ(0) * dir.z;
  for (const s of skins) { const S = s.geometry.attributes.position, on = (i) => Math.abs(S.getX(i) * dir.x + S.getY(i) * dir.y + S.getZ(i) * dir.z - far) < 2e-5; for (let i = 0; i + 2 < S.count; i += 3) for (let j = 0; j < 3; j++) { const x = i + j, y = i + ((j + 1) % 3); if (on(x) && on(y)) crust.add(`${spot(S, y)}|${spot(S, x)}`); } }
  const edges = new Map(); for (let i = 0; i < count; i += 3) for (let j = 0; j < 3; j++) { const kx = spot(P, i + j), ky = spot(P, i + ((j + 1) % 3)); if (kx !== ky && !edges.delete(`${ky}|${kx}`)) edges.set(`${kx}|${ky}`, [i + j, kx, ky]); }
  if (edges.size < 8 || edges.size > 1500) return null; const next = new Map(); let hard = 0; for (const [k, e] of edges) { next.set(e[1], e); if (crust.has(k)) hard++; } if (hard < edges.size * 0.97) return null;                                // cut through an older face: that side has no crust
  const ring = [], [k0] = next.keys(); for (let k = k0; next.has(k);) { const e = next.get(k); next.delete(k); ring.push(e[0]); k = e[2]; } if (next.size || ring.length < 8) return null;
  const m = ring.length, p = ring.map((i) => new THREE.Vector3().fromBufferAttribute(P, i)), len = p.map((x, i) => x.distanceTo(p[(i + 1) % m])), side = a.crossVectors(dir, up.set(dir.y, dir.z, dir.x).addScaledVector(dir, -(dir.y * dir.x + dir.z * dir.y + dir.x * dir.z)).normalize()).clone(), top = new THREE.Vector3().crossVectors(dir, side);
  const flat = p.map((x) => new THREE.Vector2(x.dot(top), -x.dot(side)));                                                        // seen from outside, the outline runs anticlockwise
  const area = (l) => THREE.ShapeUtils.area(l), size = area(flat); if (size < (4 * wide) ** 2) return null;
  // direction inwards from the outline a few millimetres to both sides, or the small corners of the mesh would show; narrower where the outline turns quickly
  const walk = (i, s, d) => { let k = i; for (let g = 0; g < m; g++) { const j = (k + s + m) % m, l = len[s > 0 ? k : j]; if (d <= l) return new THREE.Vector2().lerpVectors(flat[k], flat[j], l > 0 ? d / l : 0); d -= l; k = j; } return flat[i].clone(); };
  const line = (w) => flat.map((f, i) => { const e = walk(i, -1, wide), g = walk(i, 1, wide), d = new THREE.Vector2(e.y - g.y, g.x - e.x).normalize(), bend = Math.abs(new THREE.Vector2().addVectors(e, g).multiplyScalar(0.5).sub(f).dot(d)), r = bend > 1e-6 ? (wide * wide) / (2 * bend) : 1; return f.clone().addScaledVector(d, Math.min(w, 0.7 * r)); });
  let inner = null, faces = null; for (const w of [wide, wide * 0.6, wide * 0.3]) {                                             // where the inner line crosses itself the strip has to be narrower
    const l = line(w), rest = area(l); if (!(rest > size * 0.35 && rest < size)) continue; let t, filled = 0; try { t = THREE.ShapeUtils.triangulateShape(l.slice(), []); } catch { continue; }
    for (const [x, y, z] of t) filled += Math.abs(area([l[x], l[y], l[z]])); if (Math.abs(filled - rest) < Math.max(rest * 2e-4, 2e-7)) { inner = l; faces = t; break; }
  }
  if (!inner) return null;
  // uv in metres are linear on the face: two directions and one corner give them everywhere
  axesOf(normal); const x0 = U.getX(ring[0]) - p[0].dot(right), y0 = U.getY(ring[0]) + p[0].dot(up); const lift = (f, i) => p[i].clone().addScaledVector(top, f.x - flat[i].x).addScaledVector(side, flat[i].y - f.y), Q = inner.map(lift), pos = [], uv = []; let run = 0;
  const put = (v, x, y) => { pos.push(v.x, v.y, v.z); uv.push(x, y); };
  for (let i = 0; i < m; i++) { const j = (i + 1) % m, x = u0 + (u1 - u0) * ((run / along) % 1), z = Math.min(u1, x + ((u1 - u0) * len[i]) / along); run += len[i]; put(p[i], x, v0); put(p[j], z, v0); put(Q[j], z, v1); put(p[i], x, v0); put(Q[j], z, v1); put(Q[i], x, v1); }
  const strip = pos.length / 3; for (const f of faces) { const ccw = area([inner[f[0]], inner[f[1]], inner[f[2]]]) > 0; for (const i of ccw ? f : [f[0], f[2], f[1]]) put(Q[i], Q[i].dot(right) + x0, y0 - Q[i].dot(up)); }
  return { pos, uv, strip };
}
/** The mesh with another fresh face. The older faces behind it stay. */
function swapped(g, count, face, dir) {
  const P = g.attributes.position, N = g.attributes.normal, U = g.attributes.uv, k = face.pos.length / 3, total = k + P.count - count, r = new THREE.BufferGeometry(), p = new Float32Array(total * 3), o = new Float32Array(total * 3), u = new Float32Array(total * 2);
  p.set(face.pos); u.set(face.uv); for (let i = 0; i < k; i++) o.set([dir.x, dir.y, dir.z], i * 3); p.set(P.array.subarray(count * 3), k * 3); o.set(N.array.subarray(count * 3), k * 3); u.set(U.array.subarray(count * 2), k * 2);
  r.setAttribute('position', new THREE.BufferAttribute(p, 3)); r.setAttribute('normal', new THREE.BufferAttribute(o, 3)); r.setAttribute('uv', new THREE.BufferAttribute(u, 2)); r.computeBoundingSphere(); return r;
}

export default {
  name: 'cuttable',
  setup(node, hs, sys) { this.sys = sys; this.node = node; this.cut = typeof hs.cut === 'object' && hs.cut ? hs.cut : {}; this.line = `Cut the ${this.cut.of ?? hs.name ?? 'food'}`; },

  /** Called by the knife when it is through: pieces = the two new loose things, normal = the side the first one was cut at (world). */
  wasCut({ pieces, from, normal }) {
    const brown = toasted(from); pieces.forEach((piece, k) => { this.paint(piece, normal, k ? -1 : 1); if (brown > 0.04) toast(this.sys, piece, brown); });
  },
  paint(piece, normal, sign) {
    const { cut } = this, pic = cut.pic; if (!pic) return; const h = parse(piece).cut?.frame?.h ?? cut.frame?.h ?? [0.04, 0.04, 0.04], side = new THREE.Vector3().copy(normal).applyQuaternion(q.copy(piece.quaternion).invert()).normalize().multiplyScalar(sign);
    const flesh = typeof cut.inside === 'string' ? (x) => x === cut.inside : (x) => x !== 'produce_skin', skins = piece.children.filter((m) => m.name === 'skin');
    for (const m of piece.children) {
      const g = m.geometry; if (m.name !== 'inside' || !g?.attributes?.uv || g.index) continue;
      // a round fruit rolls a few degrees under the knife: the first triangles say how the fresh face really lies in the piece
      const N = g.attributes.normal, dir = new THREE.Vector3(N.getX(0), N.getY(0), N.getZ(0)); if (dir.dot(side) < 0.8) dir.copy(side); const own = dir.clone().multiplyScalar(sign), count = freshOf(g, dir); if (!count) continue; const uv = g.attributes.uv;
      if (!flesh(matName(m))) {                                                                                                  // stem or stone: the plain colour of its own skin
        const s = skins.find((x) => x.userData.body === m.userData.body)?.geometry.attributes.uv; if (s) { const x = s.getX(0), y = s.getY(0); for (let i = 0; i < count; i++) uv.setXY(i, x + (uv.getX(i) - 0.5) * 0.004, y + (uv.getY(i) - 0.5) * 0.004); uv.needsUpdate = true; } continue;
      }
      if (!pic.patch) { paintRound(uv, count, pic, own, h); continue; } const shift = piece.position.x * 31 + piece.position.z * 17;
      const face = pic.rim ? crusted(g, count, pic.rim, dir, skins.filter((x) => x.userData.body === m.userData.body), own) : null; if (!face) { paintPatch(uv, 0, count, pic.patch, shift); continue; }
      m.geometry = swapped(g, count, face, dir); g.dispose(); paintPatch(m.geometry.attributes.uv, face.strip, face.pos.length / 3, pic.patch, shift);
    }
  },

  knife(ev) { return ev.held && ev.held !== this.node ? having(this.sys, ev.held, 'cutAt') : null; },
  interact(kind, ev) { if (kind !== 'use' || ev.tool) return false; const k = this.knife(ev); return !!k && !!ev.point && k.cutAt(this.node, ev.point, { auto: true }); },
  prompt(ev) { return this.knife(ev) ? this.line : null; },
};
