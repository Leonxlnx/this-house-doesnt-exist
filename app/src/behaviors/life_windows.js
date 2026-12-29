// Lights in the windows of the neighbours. Their lit rooms are one mesh per house (`<house>_rooms`, light group street_homes, topic homes), so all of
// them would come on in the same second. Here every window of such a mesh gets a switch of its own: at dusk one after the other goes on, late in the
// evening they go out again, hardly ever two at once. A window that is still dark is drawn in black instead of not at all, otherwise one would look
// through the house. By day nothing is changed and nothing extra is drawn.
//
// No two rooms have the same light: a lamp, the ceiling, a white kitchen, a television that flickers, a child's room behind a coloured curtain. So the lit
// windows get a plain material with a colour per corner in the evening. Now and then somebody walks past the lamp: the window dims for a second.
import { THREE, hsOf, irregular, isDay, lifeOf, rng } from './life_common.js';

const GROUP = 'street_homes';
const SHARE = { evening: 0.42, night: 0.62 };                // of the lit rooms when somebody looks for the first time: 20:24 in July is still dusk, at 22:38 many are at home, soon in bed
const GOAL = { evening: 0.9, night: 0.2 };                   // where it goes from there
const DARK = new THREE.MeshBasicMaterial({ name: 'life_dark_window', color: 0x020203 });
const LIT = new THREE.MeshBasicMaterial({ name: 'life_lit_window', vertexColors: true }), STRENGTH = 1.6;      // as strong as homes_glow in materials.json
/** Up to this share of the windows, colour (linear, homes_glow is 1, 0.72, 0.44), darkest and brightest. */
const TINTS = [[0.45, [1, 0.72, 0.44], 0.55, 1.1], [0.70, [1, 0.8, 0.58], 0.9, 1.5], [0.84, [1, 0.92, 0.8], 1.1, 1.7], [0.94, [0.45, 0.62, 1], 0.3, 0.95, true], [1.01, [1, 0.5, 0.32], 0.35, 0.65]];

export default {
  name: 'life_windows', house: true, still: true,
  setup(node, hs, sys) { this.sys = sys; this.life = lifeOf(sys); this.homes = []; this.seen = -1; this.wait = 0; this.preset = null; },
  dispose() { for (const h of this.homes) { h.mesh.geometry = h.was; h.mesh.material = h.plain; if (h.mesh.hsRec) h.mesh.hsRec.custom = false; h.dark.removeFromParent(); } this.homes.length = 0; },
  update(dt) {
    if (this.seen !== this.life.rooms) { this.seen = this.life.rooms; this.find(); }
    if (this.preset !== this.sys.timeOfDay) { this.preset = this.sys.timeOfDay; for (const h of this.homes) this.begin(h); }
    if (isDay(this.sys)) return; const level = this.sys.lights?.group?.(GROUP).level ?? 0; LIT.color.setScalar(STRENGTH * level * level); if (this.life.passive) return; for (const h of this.homes) this.move(h, dt); for (let i = 0; i < this.homes.length; i++) { const h = this.homes[i]; if ((h.wait -= dt) > 0) continue; this.flip(h); h.wait = irregular(h.r, 75, 14, 400); }
  },
  /** Houses whose lit rooms are loaded. */
  find() {
    for (let i = this.homes.length - 1; i >= 0; i--) { let n = this.homes[i].mesh; while (n && n !== this.sys.scene) n = n.parent; if (!n) this.homes.splice(i, 1); }
    for (const r of this.sys.world?.rooms?.values?.() ?? []) { if (!r.exterior || !r.group || !(r.loaded ?? true)) continue; r.group.traverse((n) => { if (n.isMesh && /_rooms/.test(n.name) && (n.userData.group ?? hsOf(this.sys, n).group) === GROUP && !this.homes.some((h) => h.mesh === n)) { const h = this.split(n); if (h) this.homes.push(h); } }); }
    if (!this.homes.length && !this.sys.world?.rooms) this.sys.scene?.traverse?.((n) => { if (n.isMesh && /_rooms/.test(n.name) && hsOf(this.sys, n).group === GROUP && !this.homes.some((h) => h.mesh === n)) { const h = this.split(n); if (h) this.homes.push(h); } });
  },
  /** Windows of a mesh: pieces that hang together, and pieces closer than 30 cm to each other (two sashes, a pair of side lights). Two geometries share one index: lit windows first, dark ones after them. */
  split(mesh) {
    const was = mesh.geometry, P = was.attributes?.position; if (!P) return null; const count = was.index ? was.index.count : P.count, idx = new Uint32Array(count); for (let i = 0; i < count; i++) idx[i] = was.index ? was.index.getX(i) : i;
    const up = new Int32Array(P.count).map((_, i) => i), root = (i) => { while (up[i] !== i) { up[i] = up[up[i]]; i = up[i]; } return i; }; for (let i = 0; i < count; i += 3) { const a = root(idx[i]); up[root(idx[i + 1])] = a; up[root(idx[i + 2])] = a; }
    const parts = new Map(), v = new THREE.Vector3(); for (let i = 0; i < count; i += 3) { const k = root(idx[i]); let p = parts.get(k); if (!p) parts.set(k, (p = { box: new THREE.Box3(), tris: [] })); p.tris.push(i); for (let j = 0; j < 3; j++) p.box.expandByPoint(v.fromBufferAttribute(P, idx[i + j])); }
    const units = []; for (const p of parts.values()) { const near = units.find((u) => apart(u.box, p.box) < 0.3); if (near) { near.box.union(p.box); for (const t of p.tris) near.tris.push(t); } else units.push({ box: p.box, tris: p.tris, on: true }); }
    const lit = new THREE.BufferGeometry(), off = new THREE.BufferGeometry(), index = new THREE.BufferAttribute(new Uint32Array(count), 1); for (const g of [lit, off]) { for (const k in was.attributes) g.setAttribute(k, was.attributes[k]); g.setIndex(index); if (!was.boundingSphere) was.computeBoundingSphere(); g.boundingSphere = was.boundingSphere.clone(); }
    const dark = new THREE.Mesh(off, DARK); dark.name = 'life_dark_windows'; dark.userData = { fx: true }; dark.position.copy(mesh.position); dark.quaternion.copy(mesh.quaternion); dark.scale.copy(mesh.scale); dark.visible = false; mesh.parent.add(dark); dark.updateMatrixWorld(true);
    try { this.sys.world?.batches?.forget?.(mesh.hsRec ?? {}); } catch { /* it was not in a batch */ } mesh.geometry = lit; let seed = 7; for (const c of mesh.name) seed = (seed * 31 + c.charCodeAt(0)) >>> 0; const h = { mesh, dark, was, idx, index, units, r: rng(seed), wait: 0, plain: mesh.material, r2: rng(seed + 1), walk: 20, tint: new THREE.BufferAttribute(new Float32Array(P.count * 3), 3) };
    lit.setAttribute('color', h.tint); for (const u of units) { u.at = [...new Set(u.tris.flatMap((t) => [idx[t], idx[t + 1], idx[t + 2]]))]; const p = h.r2(), t = TINTS.find((x) => p < x[0]); u.color = t[1]; u.low = t[2]; u.high = t[3]; u.tv = t[4] === true; u.next = 0; u.light = u.low + (u.high - u.low) * h.r2(); this.paint(h, u, u.light); }
    this.begin(h); return h;
  },
  paint(h, u, k) { const a = h.tint.array; for (const i of u.at) { a[i * 3] = u.color[0] * k; a[i * 3 + 1] = u.color[1] * k; a[i * 3 + 2] = u.color[2] * k; } h.tint.needsUpdate = true; },
  /** The picture of a television cuts every second or so; somebody passes a lamp every few minutes, a second and a half long. */
  move(h, dt) {
    for (const u of h.units) if (u.tv && u.on && (u.next -= dt) <= 0) { u.next = 0.12 + h.r2() ** 2 * 2.4; u.light = u.low + (u.high - u.low) * h.r2(); this.paint(h, u, u.light); }
    if (h.passing) { const u = h.passing; h.t += dt; const over = h.t >= 1.5 || !u.on; this.paint(h, u, over ? u.light : u.light * (1 - 0.45 * Math.sin((Math.PI * h.t) / 1.5) ** 2)); if (over) h.passing = null; return; }
    if ((h.walk -= dt) > 0) return; h.walk = irregular(h.r2, 110, 15, 600); const list = h.units.filter((u) => u.on && !u.tv); if (list.length) { h.passing = list[Math.floor(h.r2() * list.length)]; h.t = 0; }
  },
  begin(h) { const own = !isDay(this.sys), rec = h.mesh.hsRec; if (h.mesh.material !== LIT) h.plain = h.mesh.material; h.mesh.material = own ? LIT : h.plain; if (rec) rec.custom = own; const share = SHARE[this.sys.timeOfDay]; for (const u of h.units) u.on = share === undefined ? true : h.r() < share; h.wait = irregular(h.r, 40, 6, 160); this.sort(h); },
  sort(h) { const a = h.index.array; let n = 0; for (let pass = 0; pass < 2; pass++) { for (const u of h.units) if (u.on === (pass === 0)) for (const t of u.tris) { a[n++] = h.idx[t]; a[n++] = h.idx[t + 1]; a[n++] = h.idx[t + 2]; } if (pass === 0) h.lit = n; } h.index.needsUpdate = true; h.mesh.geometry.setDrawRange(0, h.lit); h.dark.geometry.setDrawRange(h.lit, n - h.lit); h.dark.visible = n > h.lit; },
  /** One person in that house presses one switch: mostly towards the state of the hour, sometimes the other way (somebody goes to the bathroom). */
  flip(h) { const goal = GOAL[this.sys.timeOfDay] ?? 1, lit = h.units.reduce((s, u) => s + (u.on ? 1 : 0), 0) / Math.max(1, h.units.length), want = h.r() < 0.82 ? lit < goal : lit >= goal, list = h.units.filter((u) => u.on !== want); if (!list.length) return; list[Math.floor(h.r() * list.length)].on = want; this.sort(h); },
};
function apart(a, b) { const d = (k) => Math.max(0, a.min[k] - b.max[k], b.min[k] - a.max[k]); return Math.hypot(d('x'), d('y'), d('z')); }
