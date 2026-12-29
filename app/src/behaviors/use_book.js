// Magazines, notebooks, novels and the newspaper open too. {"behavior": "use_book"}. The way it works in the hand is the one of book.js (study): right button or E opens it and turns the
// page, the wheel leafs, holding the button closes. Here only the measures come from the drawing: size, the picture of the cover, what is printed inside.
// "inside": "text" | "magazine" | "lined" | "news" (default: by the name).
import * as THREE from 'three';
import book from './book.js';
import { boxOf, meshesOf, smooth, sound, toNode, v3 } from './use_common.js';
import { pagesOf } from './use_pages.js';

const KIND = (n) => (/magazine|catalog/.test(n) ? 'magazine' : /newspaper|courier/.test(n) ? 'news' : /notebook|journal|pad|sketch|log/.test(n) ? 'lined' : 'text');
const _a = v3(), _b = v3(), _c = v3();
const use = Object.create(book);
/** Affine map from a flat face of the drawing (two own axes) to its picture: solved from the triangles that look that way. Null when there is none. */
export function pictureOn(node, axis, sign, iu, iv) {
  let S = null, mat = null, best = 0; for (const m of meshesOf(node)) { const M = toNode(node, m), P = m.geometry.attributes.position, T = m.geometry.attributes.uv, ix = m.geometry.index, n = ix ? ix.count : P.count; if (!T) continue; let area = 0; const s = new Float64Array(12); for (let i = 0; i + 2 < n; i += 3) { const k = [0, 1, 2].map((j) => (ix ? ix.getX(i + j) : i + j)); _a.fromBufferAttribute(P, k[0]).applyMatrix4(M); _b.fromBufferAttribute(P, k[1]).applyMatrix4(M); _c.fromBufferAttribute(P, k[2]).applyMatrix4(M); const e = _b.clone().sub(_a).cross(_c.clone().sub(_a)), l = e.length(); if (l < 1e-10 || (e.getComponent(axis) * sign) / l < 0.92) continue; area += l; for (const [q, j] of [[_a, 0], [_b, 1], [_c, 2]]) { const x = q.getComponent(iu), y = q.getComponent(iv), u = T.getX(k[j]), v = T.getY(k[j]); s[0] += l; s[1] += l * x; s[2] += l * y; s[3] += l * x * x; s[4] += l * x * y; s[5] += l * y * y; s[6] += l * u; s[7] += l * u * x; s[8] += l * u * y; s[9] += l * v; s[10] += l * v * x; s[11] += l * v * y; } } if (area > best) { best = area; S = s; mat = m.material; } }
  if (!S) return null; const M = new THREE.Matrix3().set(S[0], S[1], S[2], S[1], S[3], S[4], S[2], S[4], S[5]); if (Math.abs(M.determinant()) < 1e-22) return null; M.invert(); const u = v3(S[6], S[7], S[8]).applyMatrix3(M), v = v3(S[9], S[10], S[11]).applyMatrix3(M); return { mat, at: (x, y) => [u.x + u.y * x + u.z * y, v.x + v.y * x + v.z * y] };
}
Object.defineProperties(use, Object.getOwnPropertyDescriptors({
  name: 'use_book',
  setup(node, hs, sys) { this.own = hs; this.ready = false; book.setup.call(this, node, { ...hs, w: 1, h: 1, t: 1, pose: undefined }, sys); this.spread = false; this.inside = hs.inside ?? KIND(String(hs.name ?? '').toLowerCase()); },
  /** Size and pose, once. The front cover looks up when it lies, and to -x when it stands with the spine to the reader (as in living/book.py). */
  measure() {
    const b = boxOf(this.node, this.body.filter((m) => !/^col_/.test(m.name))), s = b.getSize(v3()), c = b.getCenter(v3()), flat = s.y <= s.x && s.y <= s.z, news = this.inside === 'news'; this.box = b; this.center = c; this.flat = flat; const t = flat ? s.y : s.x; this.hs = { ...this.own, pose: flat ? 'flat' : 'stand', w: flat ? s.x : s.z, h: (flat ? s.z : s.y) * (news ? 2 : 1), t: Math.min(t, news ? 0.006 : 0.06), soft: this.own.soft === true || this.inside === 'magazine' || news || (this.inside === 'lined' && t < 0.014), cell: this.own.cell ?? 0 }; this.ready = true;
    this.cover = flat ? pictureOn(this.node, 1, 1, 0, 2) : pictureOn(this.node, 0, 1, 2, 1) ?? pictureOn(this.node, 0, -1, 2, 1); this.under = flat ? pictureOn(this.node, 1, -1, 0, 2) : null;
  },
  make() {
    if (this.show) return true; if (!this.ready) this.measure(); if (!book.make.call(this)) return false; const { show, sys, hs, home, box } = this, world = sys.world; try { world?.release?.(show); } catch { /* not there */ }
    // the drawing need not lie at the origin: the closed book of book.js takes the place of the real one
    if (this.flat) home.p.set(box.min.x, box.min.y, (box.min.z + box.max.z) / 2); else home.p.set((box.min.x + box.max.x) / 2 - hs.t / 2, (box.min.y + box.max.y) / 2, box.max.z);
    const page = pagesOf(this.inside), plainOf = (this.cover?.mat ?? this.body[0].material); show.traverse((m) => { if (!m.isMesh) return; if (/^(page_|leaf_)/.test(m.name)) m.material = page; else if (/^pages_/.test(m.name)) m.material = page; else m.material = plainOf; });
    // sheets of the boards in the order of book.make: right (back cover), left (front cover), spine; three each
    const S = this.sheets, [x0, x1, z0, z1] = this.flat ? [box.min.x, box.max.x, box.min.z, box.max.z] : [box.max.z, box.min.z, box.max.y, box.min.y], on = (pic) => (u, v, a, k) => { const q = pic ? pic.at(x0 + (x1 - x0) * (0.01 + 0.98 * u), z0 + (z1 - z0) * (0.01 + 0.98 * v)) : [0.5, 0.5]; a[k] = q[0]; a[k + 1] = q[1]; }, edge = this.cover?.at(x0 + (x1 - x0) * 0.02, (z0 + z1) / 2) ?? [0.5, 0.5], flat = (u, v, a, k) => { a[k] = edge[0]; a[k + 1] = edge[1]; }; S[0].map(on(this.under ?? this.cover)); S[3].map(on(this.cover)); for (const i of [1, 2, 4, 5, 6, 7, 8]) S[i]?.map(flat); for (let i = 9; i < S.length; i++) if (![9, 13].includes(i)) S[i].map((u, v, a, k) => { a[k] = 0.004; a[k + 1] = 0.02 + 0.9 * v; }); this.print();
    try { world?.adopt?.(show); } catch { /* optional */ } return true;
  },
  /** Four printed pages lie side by side in one picture. */
  face(sheet, p) { const spread = ((Math.floor(p / 2) % 2) + 2) % 2, left = p % 2 === 0, c = spread * 2 + (left ? 0 : 1); sheet.map((u, v, a, k) => { const x = left ? 1 - u : u; a[k] = (c + 0.006 + 0.988 * x) / 4; a[k + 1] = 0.006 + 0.988 * v; }); },
  /** One that already lies open, is folded wide or is rolled up stays as it is: only the shut ones have leaves. */
  get dead() { if (!this.ready) this.measure(); const h = this.hs, news = this.inside === 'news'; return h.t > (news ? 0.03 : 0.045) && this.inside !== 'text' || (!news && h.w > h.h * 1.35) || h.w < 0.07; },
  interact(kind, ev) { return this.dead ? false : book.interact.call(this, kind, ev); },
  prompt(ev) { return book.prompt && !this.dead ? book.prompt.call(this, ev) : null; },
  place() { book.place.call(this); if (this.inside === 'news' && this.show) this.show.scale.z = 0.5 + 0.5 * smooth(this.rise); },
  start() { const was = this.want, ok = book.start.call(this); if (ok && !was && this.inside === 'news') sound(this.sys, 'news', this.node); return ok; },
}));
export default use;
