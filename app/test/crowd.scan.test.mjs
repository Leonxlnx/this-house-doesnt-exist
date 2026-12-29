// What the finished rooms hold: props, materials, layouts, triangles. Reads only the headers of build/rooms/*.glb. Run: node app/test/crowd.scan.test.mjs
import { openSync, readSync, closeSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const dir = fileURLToPath(new URL('../../build/rooms/', import.meta.url)), T = { 5120: 'i8', 5121: 'u8', 5122: 'i16', 5123: 'u16', 5125: 'u32', 5126: 'f32' };
const all = { props: 0, prims: 0, tris: 0, mats: 0, keys: 0, canon: 0, geos: 0, inst: 0 };
for (const f of readdirSync(dir).filter((x) => x.endsWith('.glb')).sort()) {
  const fd = openSync(dir + f), h = Buffer.alloc(20); readSync(fd, h, 0, 20, 0); const n = h.readUInt32LE(12), b = Buffer.alloc(n); readSync(fd, b, 0, n, 20); closeSync(fd); const g = JSON.parse(b);
  const meshUse = new Map(); let props = 0, prims = 0, tris = 0, clear = 0; const mats = new Set(), keys = new Map(), canon = new Map(), layouts = new Map(), sizes = [];
  const visit = (i, prop) => {
    const x = g.nodes[i]; let hs = x.extras?.hs; if (typeof hs === 'string') { try { hs = JSON.parse(hs); } catch { hs = null; } } if (/^col_/.test(x.name ?? '')) return; if (hs?.prop && !prop) { prop = true; props++; }
    if (prop && x.mesh !== undefined) for (const [k, p] of g.meshes[x.mesh].primitives.entries()) {
      prims++; const m = g.materials[p.material]?.name ?? '?', t = g.accessors[p.indices].count / 3; tris += t; mats.add(m); sizes.push(t); const id = `${x.mesh}/${k}`; meshUse.set(id, (meshUse.get(id) ?? 0) + 1);
      const l = Object.entries(p.attributes).map(([a, c]) => `${a}:${T[g.accessors[c].componentType]}${g.accessors[c].normalized ? 'n' : ''}`).sort().join(' '); layouts.set(l, (layouts.get(l) ?? 0) + 1);
      const key = m + '|' + l; keys.set(key, (keys.get(key) ?? 0) + 1); canon.set(m, (canon.get(m) ?? 0) + 1); if (/glass|clear/i.test(m)) clear++;
    }
    for (const c of x.children ?? []) visit(c, prop);
  };
  for (const r of g.scenes[g.scene ?? 0].nodes) visit(r, false); sizes.sort((a, b) => a - b); const calls = (m) => [...m.values()].reduce((s, c) => s + (c >= 3 ? 1 : c), 0), calls2 = (m) => [...m.values()].reduce((s, c) => s + (c >= 2 ? 1 : c), 0);
  console.log(`${f.padEnd(22)} props ${props}, meshes ${prims} (glass ${clear}), shapes ${meshUse.size}, materials ${mats.size}, triangles ${Math.round(tris / 1000)}k, median ${sizes[sizes.length >> 1] ?? 0}, largest ${sizes.at(-1) ?? 0}; calls: old batches ${calls(keys)}, one layout ${calls2(canon)}`);
  if (process.argv.includes('-v')) for (const [l, c] of layouts) console.log('    ', c, l);
  all.props += props; all.prims += prims; all.tris += tris; all.mats += mats.size; all.keys += calls(keys); all.canon += calls2(canon); all.geos += meshUse.size;
}
console.log('all rooms', JSON.stringify(all));
