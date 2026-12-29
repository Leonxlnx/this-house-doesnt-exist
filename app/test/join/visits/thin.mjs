// Leaves out the loose things of a room that lie further away than a story reaches, before the app reads the file: the kitchen has 1290 of them, loading and settling them all takes longer than a whole visit may.
// near: { room: [[x, y, r], ...] } in the axes of the plans. Everything fixed, all doors and drawers and every loose thing inside one of the circles stays. The story says how many are missing; --all brings them back.
import { gunzipSync } from 'node:zlib';

const hsOf = (n) => { const h = n.extras?.hs; return typeof h === 'string' ? JSON.parse(h) : h ?? {}; };
/** Turns v by the quaternion q. */
const spin = ([x, y, z, w], [a, b, c]) => { const u = 2 * (y * c - z * b), v = 2 * (z * a - x * c), t = 2 * (x * b - y * a); return [a + w * u + y * t - z * v, b + w * v + z * u - x * t, c + w * t + x * v - y * u]; };

export function thin(buffer, near) {
  let b = Buffer.from(buffer); if (b[0] === 31 && b[1] === 139) b = gunzipSync(b); const len = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + len).toString()), up = new Map(), gone = new Set(); let all = 0, left = 0; j.nodes.forEach((n, i) => (n.children ?? []).forEach((c) => up.set(c, i)));
  const at = (i) => { let p = [0, 0, 0]; for (let k = i; k !== undefined; k = up.get(k)) { const n = j.nodes[k], s = n.scale ?? [1, 1, 1], t = n.translation ?? [0, 0, 0]; if (n.matrix) return null; p = spin(n.rotation ?? [0, 0, 0, 1], [p[0] * s[0], p[1] * s[1], p[2] * s[2]]).map((x, a) => x + t[a]); } return p; };
  const box = new Set(); j.nodes.forEach((n, i) => { if (!hsOf(n).prop) return; for (let k = up.get(i); k !== undefined; k = up.get(k)) if (hsOf(j.nodes[k]).prop) return; all++; const p = at(i); if (!p || near.some(([x, y, r]) => Math.hypot(p[0] - x, -p[2] - y) < r)) { box.add(i); return; } gone.add(i); left++; });
  if (!gone.size) return { bytes: b, all, left }; const keep = [], put = new Map(), visit = (i) => { if (gone.has(i)) return; put.set(i, keep.length); keep.push(i); (j.nodes[i].children ?? []).forEach(visit); }; for (const s of j.scenes ?? []) s.nodes.forEach(visit);
  const meshes = [], mesh = new Map(), nodes = keep.map((i) => { const n = { ...j.nodes[i] }; if (n.children) { n.children = n.children.filter((c) => put.has(c)).map((c) => put.get(c)); if (!n.children.length) delete n.children; } if (n.mesh !== undefined) { if (!mesh.has(n.mesh)) { mesh.set(n.mesh, meshes.length); meshes.push(j.meshes[n.mesh]); } n.mesh = mesh.get(n.mesh); } return n; });
  j.scenes = (j.scenes ?? []).map((s) => ({ ...s, nodes: s.nodes.filter((i) => put.has(i)).map((i) => put.get(i)) })); j.nodes = nodes; j.meshes = meshes; let t = Buffer.from(JSON.stringify(j)); if (t.length % 4) t = Buffer.concat([t, Buffer.alloc(4 - (t.length % 4), 32)]);
  const rest = b.subarray(20 + len), h = Buffer.alloc(20); b.copy(h, 0, 0, 20); h.writeUInt32LE(20 + t.length + rest.length, 8); h.writeUInt32LE(t.length, 12); return { bytes: Buffer.concat([h, t, rest]), all, left };
}
/** Puts itself before fetch. say gets a line per room. */
export function thinRooms(near, say) {
  const get = globalThis.fetch; globalThis.fetch = async (u, o) => { const r = await get(u, o), m = /\/build\/rooms\/(\w+)\.glb(\.gz)?(\?|$)/.exec(String(u.url ?? u)); if (!m || !near[m[1]] || !r.ok) return r; const x = thin(await r.arrayBuffer(), near[m[1]]); say(`${m[1]}: ${x.left} of ${x.all} loose things left out, they lie further away than this story reaches`); return new Response(x.bytes, { status: 200 }); };
}
