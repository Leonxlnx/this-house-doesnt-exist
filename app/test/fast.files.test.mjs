// Files of the build on their way into the page: gzip copies, the reader of room files against GLTFLoader, what happens when something is missing, the two skies.
//   node app/test/fast.files.test.mjs [rooms, default f1_dining,f1_living]          one process, about 5 s, nothing is drawn
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib';
import * as THREE from 'three'; import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'; import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js'; import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { unpackRoom, inflate } from '../src/world/packed.js'; import { buildRoom } from '../src/world/roomfile.js'; import { createFiles } from '../src/world/files.js'; import { decodeBC6H } from '../src/world/bc6h.js';
import { readHdr, writeHdr, halve, skyBlocks } from '../../tools/web_files.mjs';
const ROOT = path.resolve(import.meta.dirname, '../..'), rooms = (process.argv[2] ?? 'f1_dining,f1_living').split(','); let bad = 0;
const ok = (n, v, more = '') => { if (!v) bad++; console.log(`${v ? 'ok  ' : 'FAIL'} ${n}${more ? `  (${more})` : ''}`); };
const buf = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), same = (a, b) => a.length === b.length && a.constructor === b.constructor && a.every((v, i) => v === b[i]); globalThis.self ??= globalThis;

// ---------------------------------------------------------------- the reader against GLTFLoader
await MeshoptDecoder.ready; const strip = (n) => n.replace(/_\d+$/, '');
for (const id of rooms) {
  const raw = buf(fs.readFileSync(path.join(ROOT, 'build/rooms', `${id}.glb`))), t0 = performance.now(), a = (await new GLTFLoader().setMeshoptDecoder({ supported: true, ready: MeshoptDecoder.ready, decodeGltfBuffer: MeshoptDecoder.decodeGltfBuffer }).parseAsync(raw.slice(0), '')).scene, t1 = performance.now();
  const parts = unpackRoom(raw, MeshoptDecoder), t2 = performance.now(), long = []; let r, t3;
  for (let turn = 0; turn < 4; turn++) { const g = buildRoom(parts); for (let k = 0; ; k++) { const t = performance.now(); r = g.next(); const ms = performance.now() - t; long[k] = Math.min(long[k] ?? Infinity, ms); if (r.done) break; } t3 ??= performance.now(); } const b = r.value;          // four times, the best of each portion: other programs keep this machine busy
  const la = [], lb = []; a.traverse((n) => la.push(n)); b.traverse((n) => lb.push(n)); const wrong = new Map(), note = (k, n) => wrong.set(k, [...(wrong.get(k) ?? []), n.name]), geo = new Map(); let geoOk = true;
  if (la.length === lb.length) la.forEach((x, i) => {
    const y = lb[i]; if (x.type !== y.type) note('type', x); if (x.userData.name !== undefined ? x.name !== y.name : strip(x.name) !== strip(y.name)) note('name', x); if (JSON.stringify(x.userData) !== JSON.stringify(y.userData)) note('user data', x);
    if (!same(x.matrixWorld.elements, y.matrixWorld.elements) || !x.position.equals(y.position) || !x.quaternion.equals(y.quaternion) || !x.scale.equals(y.scale)) note('place', x); if (x.children.length !== y.children.length || (x.parent ? la.indexOf(x.parent) !== lb.indexOf(y.parent) : y.parent)) note('children', x);
    if (!x.isMesh) return; if (x.material.name !== y.material.name || x.material.flatShading !== y.material.flatShading) note('material', x); const p = x.geometry, q = y.geometry; if (geo.has(p)) { if (geo.get(p) !== q) geoOk = false; return; } geo.set(p, q);
    if (Object.keys(p.attributes).sort().join() !== Object.keys(q.attributes).sort().join()) { note('attributes', x); return; }
    for (const k in p.attributes) { const u = p.attributes[k], v = q.attributes[k]; if (!!u.isInterleavedBufferAttribute !== !!v.isInterleavedBufferAttribute || u.itemSize !== v.itemSize || u.normalized !== v.normalized || u.count !== v.count || !same(u.data ? u.data.array : u.array, v.data ? v.data.array : v.array)) note(`stream ${k}`, x); }
    if (!same(p.index.array, q.index.array)) note('index', x); if (!p.boundingBox.equals(q.boundingBox) || !p.boundingSphere.equals(q.boundingSphere)) note('bounds', x);
  });
  ok(`${id}: the same ${la.length} objects as GLTFLoader`, la.length === lb.length && !wrong.size, [...wrong].map(([k, v]) => `${k}: ${v.slice(0, 3)}`).join('; ')); ok(`${id}: shared geometries stay shared`, geoOk && new Set(geo.values()).size === geo.size, `${geo.size}`);
  long.sort((x, y) => y - x); ok(`${id}: read in portions, longest under 8 ms`, long[0] < 8, `${long.length} portions, longest ${long.slice(0, 3).map((x) => x.toFixed(1)).join(' ')} ms; unpacking ${(t2 - t1).toFixed(0)} (beside the page), building ${(t3 - t2).toFixed(0)}, GLTFLoader ${(t1 - t0).toFixed(0)} ms`);
}
{
  const j = { asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0], extras: { shapes: { v: 3, shapes: { aa: { s: [1] }, bb: { s: [2] } } }, more: 1 } }], nodes: [{ name: 'a b.c', children: [1, 2], translation: [1, 2, 3] }, { name: 'x', scale: [2, 2, 2] }, { name: 'x' }] };
  const glb = (o) => { let s = Buffer.from(JSON.stringify(o)); s = Buffer.concat([s, Buffer.alloc((4 - (s.length % 4)) % 4, 32)]); const h = Buffer.alloc(20); h.writeUInt32LE(0x46546c67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(20 + s.length, 8); h.writeUInt32LE(s.length, 12); h.writeUInt32LE(0x4e4f534a, 16); return buf(Buffer.concat([h, s])); };
  const run = (g) => { for (;;) { const r = g.next(); if (r.done) return r.value; } }, a = (await new GLTFLoader().parseAsync(glb(j), '')).scene, b = run(buildRoom(unpackRoom(glb(j), MeshoptDecoder)));
  ok('stored collision shapes and other extras of the scene arrive', JSON.stringify(a.userData) === JSON.stringify(b.userData), JSON.stringify(b.userData)); ok('names: cleaned, second one of a kind counted', a.children[0].name === b.children[0].name && a.children[0].children[1].name === b.children[0].children[1].name, b.children[0].children[1].name);
  ok('a file with pictures is left to GLTFLoader', unpackRoom(glb({ ...j, images: [{}] }), MeshoptDecoder) === null && unpackRoom(glb({ ...j, extensionsUsed: ['KHR_lights_punctual'] }), MeshoptDecoder) === null); let threw = false; try { unpackRoom(new Uint8Array(40).buffer, MeshoptDecoder); } catch { threw = true; } ok('something that is no .glb is an error', threw);
}

// ---------------------------------------------------------------- over the wire
{
  const text = Buffer.from(JSON.stringify({ hello: 'x'.repeat(5000) })), store = { 'a.json': text, 'a.json.gz': zlib.gzipSync(text), 'b.json': text, 'c.json.gz': zlib.gzipSync(text) }, asked = []; let fail = 0, sys = (no = '') => ({ params: new URLSearchParams(`no=${no}`) });
  const get = async (u) => { const n = u.split('/').pop(); asked.push(n); if (fail > 0) { fail--; throw new TypeError('no net'); } return store[n] ? new Response(store[n]) : new Response('', { status: 404 }); }, none = () => { throw new Error('no workers here'); }, info = console.info; console.info = () => {};
  const f = createFiles(sys(), '/build/', { get, make: none, again: 1 }); f.zip = { 'a.json': 1, 'b.json': 1 }; ok('the packed copy is taken and unpacked', (await f.json('a.json')).hello.length === 5000 && asked.join() === 'a.json.gz', asked.join());
  asked.length = 0; ok('copy missing on the server: the plain file', (await f.json('b.json')).hello.length === 5000 && asked.join() === 'b.json.gz,b.json', asked.join()); asked.length = 0; fail = 2; await f.json('a.json'); ok('net gone for a moment: asked again', asked.length === 3 && f.stats.again === 2);
  let e = null; asked.length = 0; await f.json('nothing.json').catch((x) => { e = x; }); ok('a file that is not there: one question, an error with its name', asked.length === 1 && /nothing\.json: 404/.test(e?.message), e?.message);
  asked.length = 0; const g = createFiles(sys('packed'), '/build/', { get, make: none }); g.zip = { 'a.json': 1 }; await g.json('a.json'); ok('?no=packed takes plain files', asked.join() === 'a.json');
  // a worker that answers, one that never does, one that dies
  const made = [], worker = (how) => () => { const w = { posted: [], terminate() { this.gone = true; }, postMessage(m) { this.posted.push(m); if (how === 'dies') { setTimeout(() => w.onerror({}), 1); return; } const n = m.url.split('/').pop(); setTimeout(async () => { if (store[n]) w.onmessage({ data: { id: m.id, bytes: await inflate(buf(store[n])) } }); else w.onmessage({ data: { id: m.id, error: '404', status: 404 } }); }, 1); } }; made.push(w); if (how !== 'silent') setTimeout(() => w.onmessage?.({ data: { ready: true } }), 5); return w; };
  asked.length = 0; const w1 = createFiles(sys(), '/build/', { get, make: worker('good'), hands: 1 }); w1.zip = { 'a.json': 1, 'b.json': 1 }; const both = await Promise.all([w1.json('a.json'), w1.json('b.json')]); ok('a worker does it beside the page, also the way back to the plain file', both.every((x) => x.hello.length === 5000) && !asked.length && w1.stats.beside === 2 && made[0].posted[0].url === 'http://house/build/a.json.gz', made[0].posted.map((m) => m.url).join(' ')); w1.close();
  const w2 = createFiles(sys(), '/build/', { get, make: worker('silent'), patience: 40, hands: 1 }); const t = performance.now(); await w2.json('b.json'); await w2.json('b.json'); ok('a worker that never starts costs one short wait', w2.stats.page === 2 && performance.now() - t < 600, `${Math.round(performance.now() - t)} ms`);
  const w3 = createFiles(sys(), '/build/', { get, make: worker('dies'), hands: 1 }); await w3.json('b.json'); await w3.json('b.json'); ok('a worker that breaks: the page goes on', w3.stats.page === 2 && made.length === 3);
  // several workers: each has at most two files in hand, all of them work, the order is kept, one is left afterwards, and when one breaks nothing is lost
  made.length = 0; let most = 0; const inHand = (w) => w.posted.length - w.done, slow = () => { const w = { posted: [], done: 0, terminate() { this.gone = true; }, postMessage(m) { w.posted.push(m); most = Math.max(most, inHand(w)); setTimeout(() => { w.done++; w.onmessage({ data: { id: m.id, bytes: buf(text) } }); }, 12); } }; made.push(w); setTimeout(() => w.onmessage({ data: { ready: true } }), 2); return w; };
  const w4 = createFiles(sys(), '/build/', { get, make: slow, hands: 3 }), list = Array.from({ length: 14 }, (_, i) => w4.json(`r${i}.json`)); await Promise.all(list); ok('three workers share the files, two each at a time', made.length === 3 && most === 2 && made.every((w) => w.posted.length >= 3) && w4.stats.beside === 14 && w4.stats.page === 0, `${made.map((w) => w.posted.length).join()} most ${most}`);
  ok('what was asked for first goes out first', made.flatMap((w) => w.posted).sort((a, b) => a.id - b.id).map((m) => m.url.split('/').pop()).join() === Array.from({ length: 14 }, (_, i) => `r${i}.json`).join());
  const before = made.map((w) => w.posted.length); w4.hands = 1; await Promise.all(Array.from({ length: 5 }, (_, i) => w4.json(`s${i}.json`))); ok('one worker is left when somebody walks', made.filter((w, i) => w.posted.length > before[i]).length === 1 && w4.stats.beside === 19); w4.close();
  const w5 = createFiles(sys(), '/build/', { get, make: slow, hands: 2 }), all = Array.from({ length: 8 }, () => w5.json('b.json')); setTimeout(() => made.at(-1).onerror({}), 8); const back = await Promise.all(all); ok('one breaks: the page does the rest, nothing is lost', back.every((x) => x.hello.length === 5000) && w5.stats.page > 0, JSON.stringify(w5.stats)); console.info = info;
}

// ---------------------------------------------------------------- the sky
{
  const w = 64, h = 32, rgbe = new Uint8Array(w * h * 4); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const o = (y * w + x) * 4; rgbe.set([128 + ((x * 90) >> 6), 140 + y, 200 + ((x + y) % 5), y < 16 ? 129 : 126], o); } const pic = { w, h, rgbe };
  const three = (b) => { const l = new HDRLoader(); l.setDataType(THREE.FloatType); return l.parse(buf(b)); }, file = Buffer.from(writeHdr(pic)), back = readHdr(file); ok('written and read again: the same numbers', same(back.rgbe, rgbe), `${file.length} bytes`);
  const full = three(file), small = halve(pic), half = three(Buffer.from(writeHdr(small))); ok('three.js reads both sizes', full.width === 64 && half.width === 32 && half.height === 16);
  const mean = (t) => { let s = 0; for (let i = 0; i < t.data.length; i += 4) s += t.data[i] + t.data[i + 1] + t.data[i + 2]; return s / (t.data.length / 4); }; ok('the small one is as bright as the large one', Math.abs(mean(half) / mean(full) - 1) < 0.003, `${mean(full).toFixed(4)} ${mean(half).toFixed(4)}`);
  const d = decodeBC6H(new Uint8Array(skyBlocks(pic)).subarray(16), w, h); let worst = 0; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) for (let c = 0; c < 3; c++) { const a = THREE.DataUtils.fromHalfFloat(d[(y * w + x) * 4 + c]), b = full.data[((h - 1 - y) * w + x) * 4 + c]; worst = Math.max(worst, Math.abs(a / b - 1)); }
  ok('the blocks hold the same light, bottom row first', worst < 0.03, `worst difference ${(worst * 100).toFixed(2)} %`);
}
console.log(bad ? `${bad} FAILED` : 'all ok'); process.exit(bad ? 1 : 0);
