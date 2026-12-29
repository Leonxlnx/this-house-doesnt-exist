// Room files as they come over the wire, the half that needs no three.js: it runs beside the page (files_worker.js), or on it when there is no worker.
// A room of blender/scene/pack.mjs is a GLB whose streams are packed twice (meshopt, then gzip). GLTFLoader needs about 0.9 s of the page for the kitchen
// (6200 streams, each with a promise and a message of its own): somebody who is walking around stands still that long. So the streams are unpacked here in
// one go into a few buffers, and what the page has to read is a table of numbers plus names and extras in small portions. The other half: roomfile.js.
const PIECE = 49152;             // characters of JSON the page reads in one go: about 0.5 ms
const BLOCK = 1 << 20;           // bytes: neighbours in the file share one array buffer of about this size. One for each of the 6000 lists of a kitchen kept the browser busy with tidying up, all of them in one would never let go of a room
const KNOWN = new Set(['EXT_meshopt_compression', 'KHR_mesh_quantization']), ITEMS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }, BYTES = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 };
export const NAMES = { POSITION: 'position', NORMAL: 'normal', TEXCOORD_0: 'uv', TEXCOORD_1: 'uv1' };
/** Numbers per stream in `acc`: place in all of the unpacked bytes, count, numbers per corner, type (glTF code), normalized, bytes from one corner to the next. */
export const ACC = 6;

/** ArrayBuffer without gzip around it. A server that says Content-Encoding: gzip has let the browser do it already, then there is nothing to do. */
export async function inflate(b) {
  const h = new Uint8Array(b, 0, Math.min(2, b.byteLength)); if (h[0] !== 0x1f || h[1] !== 0x8b) return b;
  return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

/** Only what pack.mjs writes. Anything else (pictures, skins, movements, other tools) is for GLTFLoader. */
function ours(j) {
  const only = (o, keys) => Object.keys(o).every((k) => keys.includes(k));
  return [...(j.extensionsUsed ?? []), ...(j.extensionsRequired ?? [])].every((n) => KNOWN.has(n)) && !j.images && !j.textures && !j.skins && !j.animations && !j.cameras && !j.extensions
    && (j.materials ?? []).every((m) => only(m, ['name', 'extras'])) && (j.nodes ?? []).every((n) => only(n, ['name', 'mesh', 'translation', 'rotation', 'scale', 'extras', 'children']) && !n.extras?.pivot)
    && (j.meshes ?? []).every((m) => only(m, ['name', 'primitives', 'extras']) && m.primitives.every((p) => only(p, ['attributes', 'indices', 'material']) && 'POSITION' in p.attributes && Object.keys(p.attributes).every((k) => NAMES[k])))
    && (j.accessors ?? []).every((a) => a.bufferView !== undefined && !a.sparse && ITEMS[a.type] && BYTES[a.componentType] && only(a, ['bufferView', 'byteOffset', 'componentType', 'count', 'type', 'normalized', 'min', 'max']))
    && (j.bufferViews ?? []).every((v) => (v.extensions ? only(v.extensions, ['EXT_meshopt_compression']) && !v.extensions.EXT_meshopt_compression.buffer : v.buffer === 0));
}
/** A list as JSON texts of about PIECE characters, each of them a list again. */
function pieces(list) {
  const out = []; let part = [], n = 0; for (const x of list) { const s = JSON.stringify(x); if (n && n + s.length > PIECE) { out.push(`[${part.join()}]`); part = []; n = 0; } part.push(s); n += s.length; } if (part.length) out.push(`[${part.join()}]`); return out;
}

/**
 * First half: ArrayBuffer of a GLB -> what roomfile.js builds the room from, or null when this file is for GLTFLoader.
 * {nodes, meshes, stored: JSON texts, materials, scene: JSON text, acc, box: numbers per stream, blocks: all streams, unpacked, in buffers of about 1 MB, starts: place of the first byte of each}. D: MeshoptDecoder, ready.
 */
export function unpackRoom(ab, D) {
  const h = new DataView(ab); if (ab.byteLength < 20 || h.getUint32(0, true) !== 0x46546c67 || h.getUint32(16, true) !== 0x4e4f534a) throw new Error('this is not a .glb');
  const n = h.getUint32(12, true), j = JSON.parse(new TextDecoder().decode(new Uint8Array(ab, 20, n))); if (!ours(j)) return null;
  const at = 28 + n, bin = ab.byteLength > at ? new Uint8Array(ab, at, h.getUint32(20 + n, true)) : new Uint8Array(0), views = j.bufferViews ?? [], place = [], round = (v) => Math.ceil(v / 8) * 8; let size = 0;
  for (const v of views) { const e = v.extensions?.EXT_meshopt_compression; place.push(size); size += round(e ? e.count * e.byteStride : v.byteLength); }
  // cut here, beside the page: a block never ends inside of a stream, and nothing is copied once more on the page
  const starts = [], which = place.map((at) => { if (!starts.length || at - starts[starts.length - 1] >= BLOCK) starts.push(at); return starts.length - 1; }), blocks = starts.map((at, k) => new ArrayBuffer((starts[k + 1] ?? size) - at));
  views.forEach((v, i) => {
    const all = new Uint8Array(blocks[which[i]]), to = place[i] - starts[which[i]];
    const e = v.extensions?.EXT_meshopt_compression; if (!e) { all.set(bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength), to); return; }
    D.decodeGltfBuffer(all.subarray(to, to + e.count * e.byteStride), e.count, e.byteStride, bin.subarray(e.byteOffset ?? 0, (e.byteOffset ?? 0) + e.byteLength), e.mode, e.filter);
  });
  const list = j.accessors ?? [], acc = new Float64Array(list.length * ACC), box = new Float64Array(list.length * 6).fill(NaN);
  list.forEach((a, i) => {
    const v = views[a.bufferView], items = ITEMS[a.type], own = items * BYTES[a.componentType]; acc.set([place[a.bufferView] + (a.byteOffset ?? 0), a.count, items, a.componentType, a.normalized ? 1 : 0, v.byteStride ?? own], i * ACC);
    if (a.min && a.max && items === 3) box.set([...a.min, ...a.max], i * 6);
  });
  // collision shapes of the pack step (app/src/physics/store.js): many short texts by name, they may be the largest part
  const scene = j.scenes?.[j.scene ?? 0] ?? { nodes: [] }, shapes = scene.extras?.shapes?.shapes, extras = scene.extras && { ...scene.extras, ...(shapes ? { shapes: { ...scene.extras.shapes, shapes: {} } } : {}) };
  return { nodes: pieces(j.nodes ?? []), meshes: pieces((j.meshes ?? []).map((m) => ({ n: m.name, x: m.extras, p: m.primitives.map((p) => [Object.entries(p.attributes), p.indices ?? -1, p.material ?? -1]) }))), stored: shapes ? pieces(Object.entries(shapes)) : [], materials: JSON.stringify(j.materials ?? []), scene: JSON.stringify({ name: scene.name, nodes: scene.nodes ?? [], extras }), acc, box, blocks, starts: Float64Array.from(starts) };
}
/** What can be handed over without a copy. */
export const handOver = (p) => [...p.blocks, p.starts.buffer, p.acc.buffer, p.box.buffer];
