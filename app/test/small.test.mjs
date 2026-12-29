// The files with the small sizes (app/small.mjs) against the pictures themselves, and the page's side (src/world/small.js) with pictures.js' own arithmetic.
// node app/test/small.test.mjs
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { createSmall } from '../src/world/small.js'; import { facts, skip, reach } from '../src/world/pictures.js';
const B = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../build'), L = JSON.parse(fs.readFileSync(`${B}/start/small.json`, 'utf8')); let bad = 0, n = 0;
const ok = (c, what) => { n++; if (!c) { bad++; console.log('WRONG', what); } }, names = Object.keys(L.pictures), some = names.filter((_, i) => i % Math.ceil(names.length / 24) === 0);
const asked = []; const get = async (url, o) => { asked.push(url); const p = url.slice(7).replace(/\?.*/, ''), b = fs.readFileSync(path.join(B, p)); if (o?.headers?.Range) { const [, a, z] = /bytes=(\d+)-(\d+)/.exec(o.headers.Range); return new Response(b.subarray(+a, +z + 1), { status: 206, headers: { 'Content-Range': `bytes ${a}-${Math.min(+z, b.length - 1)}/${b.length}` } }); } return new Response(b); };
const now = {}; for (const p of some) { const st = fs.statSync(path.join(B, p)); now[p] = `${st.size.toString(36)}-${Math.floor(st.mtimeMs).toString(36)}`; }
const tags = { ...now }, S = createSmall({ get, tags: () => tags }), range = { headers: { Range: 'bytes=0-65535' } };
for (const p of some) {
  const r = await S.take(`/build/${p}?v=${now[p]}`, range), a = new Uint8Array(await r.arrayBuffer()), f = facts(a), whole = fs.readFileSync(path.join(B, p)), total = +/\/(\d+)$/.exec(r.headers.get('Content-Range'))[1];
  ok(r.status === 206 && total === whole.length, `${p}: length of the whole`); ok(Buffer.from(a).equals(whole.subarray(0, a.length)), `${p}: bytes`); if (f?.cut) ok(reach(f, skip(f, 256)) === a.length, `${p}: ${a.length} and not ${reach(f, skip(f, 256))}`); else ok(a.length === whole.length, `${p}: whole`);
}
ok(S.stats.pictures === some.length && S.stats.alone === 0, `all out of the files: ${JSON.stringify(S.stats)}`); ok(asked.length === 1 + new Set(some.map((p) => L.pictures[p][0])).size, `requests ${asked.length}`);
// another picture under the same name, the rest of a picture, whole pictures, other files: asked for alone
const p = some[3]; tags[p] = 'other-tag'; const r = await S.take(`/build/${p}?v=other-tag`, range); ok(r.headers.get('content-range').startsWith('bytes 0-') && S.stats.alone === 1, 'a changed picture'); ok(asked.at(-1).includes(p), 'is asked for itself');
ok(S.take(`/build/${p}`, { headers: { Range: 'bytes=65536-99999' } }) === null, 'the rest'); ok(S.take(`/build/${p}`) === null, 'the whole'); ok(S.take('/build/rooms/a.glb', range) === null, 'a room'); ok(S.take(new URL('http://x/build/tex/a.ktx2'), range) === null, 'an address object');
// a picture that comes back into sight is asked for in one go, from 0 to its last byte: with the small sizes alone it was black (floors and counters, 27 Dec). And what pictures.js asks for first has to be what is answered here, or the files are never used
ok(S.take(`/build/${some[0]}?v=${now[some[0]]}`, { headers: { Range: `bytes=0-${fs.statSync(path.join(B, some[0])).size - 1}` } }) === null, 'a whole picture as a range from 0'); { const src = fs.readFileSync(new URL('../src/world/pictures.js', import.meta.url), 'utf8'), head = +/const HEAD = (\d+);/.exec(src)?.[1]; ok(range.headers.Range === `bytes=0-${head - 1}`, `the first request of pictures.js: ${head} bytes`); }
const none = createSmall({ get: async (u, o) => (u.includes('small') ? new Response('', { status: 404 }) : get(u, o)), tags: () => now }), q = await none.take(`/build/${some[0]}?v=${now[some[0]]}`, range); ok(q.status === 206 && none.stats.alone === 1, 'no such list');
// what index.html has asked for already goes to the first who asks, once, and a question that failed is asked again
const plain = []; const E = createSmall({ get: async (u) => { plain.push(u); return new Response('{"new":1}'); }, tags: () => ({}), early: { '/build/manifest.json': Promise.resolve(new Response('{"old":1}')), '/build/tidy.json': Promise.resolve(null) } });
ok((await (await E.take('/build/manifest.json', { cache: 'no-cache' })).json()).old === 1 && !plain.length, 'the early answer'); ok(E.take('/build/manifest.json') === null, 'only once'); ok((await (await E.take('/build/tidy.json')).json()).new === 1 && plain.length === 1, 'a failed one is asked again'); ok(E.take('/src/a.js') === null, 'not ours');
const O = createSmall({ get, tags: () => now, bundle: false }); ok(O.take(`/build/${some[0]}?v=${now[some[0]]}`, range) === null && (await O.start()) === null, 'without the files');
console.log(bad ? `${bad} of ${n} wrong` : `ok, ${n} checks, ${names.length} pictures in ${L.files.length} files`); process.exit(bad ? 1 : 0);
