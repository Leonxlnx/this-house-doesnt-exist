// render/straight.js without a browser: a card, a three.js and a quick.js made of a few lines, that note what every draw found. node app/test/straight.test.mjs [another straight.js]
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const file = path.resolve(process.argv[2] ?? new URL('../src/render/straight.js', import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), { Straight } = await import(pathToFileURL(file).href);
let ok = 0, bad = 0; const is = (what, a, b = true) => { if (JSON.stringify(a) === JSON.stringify(b)) ok++; else { bad++; console.log(`WRONG ${what}: ${JSON.stringify(a)}, wanted ${JSON.stringify(b)}`); } };

const F = 0x1406, V4 = 0x8b52, M3 = 0x8b5b, M4 = 0x8b5c, S2 = 0x8b5e, U2 = 0x8dd2;
/** A card that knows its corners, its shader and its pictures, and writes down what a draw saw. */
function world({ throws = false, error = 0 } = {}) {
  const log = [], W = { log, vao: 'none', program: null, bound: new Map(), errors: [] }; let nr = 0;
  const saw = (how, more) => { const p = W.program, seen = {}; for (const u of p.list) seen[u.id] = u.picture ? W.bound.get(u.sent) ?? null : u.sent; log.push({ how, vao: W.vao, program: p.id, seen, ...more }); };
  const gl = {
    VERTEX_ARRAY_BINDING: 1, getParameter: () => W.vao, bindVertexArray: (v) => { W.vao = v; }, getError: () => { W.questions = (W.questions ?? 0) + 1; return W.errors.shift() ?? 0; }, isContextLost: () => false, SYNC_STATUS: 2, SIGNALED: 3, fenceSync: () => ({}), deleteSync: () => {}, getSyncParameter: () => (W.behind ? 4 : 3),
    getExtension: () => ({ multiDrawElementsWEBGL: (m, counts, a, type, starts, b, n) => { if (W.throws) throw new Error('refused'); saw('straight', { batch: true, n: Array.from(counts.subarray(0, n)), type }); } }),
    uniform1i: (addr, v) => { addr.sent = v; }, drawElements: (m, n, type, from) => { if (W.throws) throw new Error('refused'); saw('straight', { n, type, from }); }, drawArrays: (m, from, n) => saw('straight', { n, from, plain: true }),
  };
  const uniform = (id, type, size) => { const u = { id, type, size, cache: [], picture: type === S2 || type === U2, sets: 0 }; u.addr = u; u.setValue = (g, v) => { u.sets++; u.sent = v?.elements ? [...v.elements] : v?.x !== undefined ? [v.x, v.y, v.z, v.w].filter((x) => x !== undefined) : v; }; return u; };
  const program = (names) => { const list = Object.entries(names).map(([k, t]) => uniform(k, t)), map = Object.fromEntries(list.map((u) => [u.id, u])), p = { id: ++nr, program: { id: nr, list }, list, getUniforms: () => ({ seq: list, map }), getAttributes: () => ({ position: {}, normal: {} }), isReady: () => true }; return p; };
  const props = new Map(), T = { setTexture2D: (t, k) => { t.card = `${t.name}${t.edition ?? ''}`; t.sent = t.version; W.bound.set(k, t.card); W.sends = (W.sends ?? 0) + 1; }, setTexture3D: (t, k) => W.bound.set(k, t.name), setTexture2DArray: (t, k) => W.bound.set(k, t.name) };
  const lists = new Map();      // three's own lists of corners
  const three = (camera, scene, geometry, q, object) => {
    if (W.vao !== W.expects) W.errors.push(`three.js found ${W.vao} instead of ${W.expects}`); const p = props.get(q).currentProgram; renderer.state.useProgram(p.program); const k = `${geometry.name}/${p.id}`; if (!lists.has(k)) lists.set(k, k); W.vao = W.expects = lists.get(k); let n = 0;
    for (const u of p.list) { const v = props.get(q).uniforms[u.id]?.value ?? { modelMatrix: object.matrixWorld, modelViewMatrix: object.modelViewMatrix, normalMatrix: object.normalMatrix, projectionMatrix: camera.projectionMatrix, viewMatrix: camera.matrixWorldInverse, batchingTexture: object._matricesTexture, batchingIdTexture: object._indirectTexture }[u.id]; if (u.picture) { u.sent = u.cache[0] = n; if (v) T.setTexture2D(v, n); n++; } else u.setValue(gl, v); }
    saw('three', {});
  };
  const renderer = {
    getContext: () => gl, properties: { get: (q) => (q.isTexture ? { __webglTexture: q.card, __version: q.sent } : props.get(q)) }, info: { drawn: 0, update(n) { this.drawn += n; } },
    state: { bindTexture: (kind, h, at) => { W.bound.set(at - 0x84c0, h); }, useProgram: (p) => { if (W.program === p) return false; W.program = p; return true; }, setMaterial: (m, flip) => { W.side = m.side; W.flip = flip; } },
    render: (scene, camera) => { W.expects = W.vao = 'none'; for (const [g, q, o] of scene.things) quick.paint(camera, scene, g, q, o, null); W.vao = W.expects = 'none'; },
  };
  const quick = { three, paint: three, solids: true }; const sys = { scene: { things: [] }, canvas: null, report: (w, e) => { W.reported = `${w}: ${e.message}`; } };
  const paint = (p, uniforms, side = 0) => { const q = { version: 1, side, name: 'q' }; props.set(q, { currentProgram: p, uniforms, __version: 1 }); return q; };
  return Object.assign(W, { gl, renderer, quick, sys, program: null, makeProgram: program, paint, T, props, throws, card: error });
}
const M = (x, n = 16) => { const e = new Array(n).fill(0); for (let i = 0; i < n; i += n === 16 ? 5 : 4) e[i] = 1; if (n === 16) e[12] = x; else e[0] = 1 + x; return { elements: e, determinantAffine() { const m = this.elements; return m[0] * m[5] * m[10]; } }; };
const thing = (x) => ({ isMesh: true, matrixWorld: M(x), modelViewMatrix: M(x + 100), normalMatrix: M(x, 9) });
const shape = (name, corners = 12, long = false) => { const l = []; return { name, index: { count: corners, array: long ? new Uint32Array(corners) : new Uint16Array(corners) }, attributes: { position: { count: 4 }, normal: {} }, drawRange: { start: 0, count: Infinity }, addEventListener: (k, f) => l.push(f), dispose() { for (const f of l) f({ target: this }); } }; };
const picture = (name) => { const l = []; return { isTexture: true, name, version: 1, addEventListener: (k, f) => l.push(f), dispose() { this.card = undefined; this.sent = undefined; for (const f of l) f({ target: this }); } }; };
const vec = (x, y, z, w) => ({ x, y, z, w }), camera = (x) => ({ projectionMatrix: M(x), matrixWorldInverse: M(x + 1), matrixWorld: M(x + 2) });
const NAMES = { modelMatrix: M4, modelViewMatrix: M4, normalMatrix: M3, projectionMatrix: M4, viewMatrix: M4, qTint: V4, qKin: F, sun: V4, qMap: S2, qNrm: S2 };

function scene(options) {
  const W = world(options), p = W.makeProgram(NAMES), shared = { sun: { value: vec(1, 2, 3, 4) } }; const flat = picture('flat'), q = [0, 1, 2].map((i) => W.paint(p, { ...shared, qTint: { value: vec(i, i, i, 1) }, qKin: { value: i & 1 }, qMap: { value: picture(`map${i}`) }, qNrm: { value: flat } }));
  const g = [0, 1].map((i) => shape(`g${i}`, 12 * (i + 1), i === 1)), things = [[g[0], q[0], thing(0)], [g[1], q[1], thing(1)], [g[0], q[2], thing(2)], [g[1], q[2], thing(3)]]; W.sys.scene.things = things;
  const st = new Straight(W.sys, W.renderer, W.quick, () => W.T, [shared]); return { W, p, shared, q, g, things, st };
}
/** What the draws of a pass saw, without who drew them. */
const pass = (S, cam = camera(5), pictures = 20) => { S.W.log.length = 0; for (let i = 0; i < pictures; i++) S.st.next(); S.W.renderer.render(S.W.sys.scene, cam); return S.W.log.map((l) => ({ ...l })); };
const bare = (l) => l.map(({ seen, program }) => ({ seen, program }));

{ // the same numbers and pictures at every draw, whoever draws
  const S = scene(), old = bare(pass(S)); S.st.start(); const first = pass(S); is('the first draw of a shape is by three.js', first.map((l) => l.how), ['three', 'three', 'straight', 'straight']); is('it sees the same', bare(first), old);
  const second = pass(S); is('then all are straight', second.every((l) => l.how === 'straight')); is('they see the same', bare(second), old); is('every shape its corners', second.map((l) => l.vao), ['g0/1', 'g1/1', 'g0/1', 'g1/1']); is('corners', second.map((l) => l.n), [12, 24, 12, 24]); is('short and long numbers', second.map((l) => l.type), [0x1403, 0x1405, 0x1403, 0x1405]);
  is('the list of corners is put back', S.W.vao, 'none'); is('three.js never found another one', S.W.errors, []);
  const sets = S.p.list.find((u) => u.id === 'sun').sets; pass(S); is('what is the same for all goes out once per pass', S.p.list.find((u) => u.id === 'sun').sets - sets, 1);
  const tint = S.p.list.find((u) => u.id === 'qTint').sets; pass(S); is('a number of the material only when it is another one', S.p.list.find((u) => u.id === 'qTint').sets - tint, 3);
  S.shared.sun.value = vec(9, 9, 9, 9); S.q[1] && (S.W.props.get(S.q[1]).uniforms.qTint.value.x = 77); const c = camera(50), third = pass(S, c); is('the sun has moved', third.every((l) => l.seen.sun[0] === 9)); is('a colour has changed', third[1].seen.qTint[0], 77); is('another eye', third.every((l) => l.seen.projectionMatrix[12] === 50 && l.seen.viewMatrix[12] === 51));
  S.st.stop(); const back = pass(S, c); is('three.js again', back.every((l) => l.how === 'three')); is('and sees the same', bare(back), bare(third)); S.st.start(); is('and back', bare(pass(S, c)), bare(third));
}
{ // in turns with three.js: a new shape in the middle, a shape that was thrown away, one with new arrays
  const S = scene(); S.st.start(); pass(S); const g = shape('new'); S.things.splice(2, 0, [g, S.q[0], thing(9)]); let l = pass(S); is('only the new one by three.js', l.map((x) => x.how), ['straight', 'straight', 'three', 'straight', 'straight']); is('what follows it is right', l[3].seen.qMap, 'map2'); is('and its colour', l[3].seen.qTint, [2, 2, 2, 1]); is('three.js found its own corners', S.W.errors, []);
  S.g[0].dispose(); l = pass(S); is('thrown away: made again', l.map((x) => x.how), ['three', 'straight', 'straight', 'straight', 'straight']); S.g[1].attributes.normal = {}; l = pass(S); is('new arrays: made again', l[1].how, 'three');
  S.things[0][2].matrixWorld.elements[0] = -1; pass(S); is('a mirrored thing', S.W.flip, false); S.things.length = 1; pass(S); is('turned inside out', S.W.flip, true);
}
{ // a batch, and one that shows nothing
  const S = scene(), p = S.W.makeProgram({ modelMatrix: M4, qTint: V4, batchingTexture: S2, batchingIdTexture: U2, qMap: S2 }), q = S.W.paint(p, { qTint: { value: vec(1, 1, 1, 1) }, qMap: { value: picture('wood') } }), b = { ...thing(0), isBatchedMesh: true, _multiDrawCount: 3, _multiDrawCounts: Int32Array.of(6, 0, 9, 5), _multiDrawStarts: new Int32Array(4), _matricesTexture: picture('places'), _indirectTexture: picture('order'), _colorsTexture: null };
  S.things.push([shape('batch'), q, b]); S.st.start(); pass(S); S.W.renderer.info.drawn = 0; const l = pass(S).at(-1); is('a batch', [l.how, l.batch, l.n], ['straight', true, [6, 0, 9]]); is('its tables', [l.seen.batchingTexture, l.seen.batchingIdTexture, l.seen.qMap], ['places', 'order', 'wood']); is('counted', S.W.renderer.info.drawn, 12 + 24 + 12 + 24 + 15);
  b._multiDrawCount = 0; is('nothing of it is seen', pass(S).length, 4); is('and nobody was asked', S.st.failed, null);
}
{ // the tables of a batch never stay away because something between two batches had the empty ones, and what is no batch finds the empty ones
  const S = scene(), p = S.W.makeProgram({ modelMatrix: M4, qTint: V4, batchingTexture: S2, batchingIdTexture: U2, qMap: S2 }), hole = () => ({ batchingTexture: { value: picture('hole') }, batchingIdTexture: { value: picture('no order') } }), one = (k, holes) => S.W.paint(p, { qTint: { value: vec(k, 1, 1, 1) }, qMap: { value: picture('wood' + k) }, ...holes }), h = hole(), b = { ...thing(0), isBatchedMesh: true, _multiDrawCount: 1, _multiDrawCounts: Int32Array.of(6), _multiDrawStarts: new Int32Array(1), _matricesTexture: picture('places'), _indirectTexture: picture('order'), _colorsTexture: null };
  S.things.length = 0; S.things.push([shape('mesh'), one(1, h), thing(1)], [shape('batch'), one(2, h), b], [shape('mesh 2'), one(3, h), thing(2)], [shape('batch 2'), one(4, h), b]); S.st.start(); for (let i = 0; i < 12; i++) pass(S); const l = pass(S);
  is('all straight', l.map((x) => x.how), ['straight', 'straight', 'straight', 'straight']); is('the empty ones for the first', [l[0].seen.batchingTexture, l[0].seen.batchingIdTexture], ['hole', 'no order']); is('both batches have their own', [l[1].seen.batchingTexture, l[1].seen.batchingIdTexture, l[3].seen.batchingTexture, l[3].seen.batchingIdTexture], ['places', 'order', 'places', 'order']);
}
{ // what a material says is taken over: at once while it changes, otherwise some pictures later; a picture that has left the card never stays
  const S = scene(); S.st.start(); for (let i = 0; i < 4; i++) pass(S); const U = S.W.props.get(S.q[2]).uniforms, eye = camera(5); const map = () => pass(S, eye, 1)[2].seen; is('it rests', S.st.knows(S.q[2]) || (S.st.next(), S.st.knows(S.q[2]))); let late = 0; U.qTint.value.x = 0.5; while (map().qTint[0] !== 0.5 && late < 20) late++; is('a new colour is there within 8 pictures', late < 8); U.qTint.value.x = 0.6; is('then at once', map().qTint[0], Math.fround(0.6));
  for (let i = 0; i < 90; i++) map(); is('it rests again', S.st.knows(S.q[2]) || (map(), S.st.knows(S.q[2]))); const t = U.qMap.value; t.edition = 'b'; t.version++; t.dispose(); is('nobody knows it when a picture has gone', S.st.knows(S.q[2]), false); is('the new one at once', map().qMap, 'map2b');
  for (let i = 0; i < 90; i++) map(); const n = S.W.sends; map(); is('nothing is asked of three.js while all rests', S.W.sends - n, 0); U.qMap.value = null; for (let i = 0; i < 9; i++) map(); is('without a picture nobody stops', S.st.failed, null);
}
{ // a fault: three.js draws from the same draw on
  const S = scene(); S.st.start(); pass(S); S.W.throws = true; const l = pass(S); is('all four are there', l.length, 4); is('by three.js', l.every((x) => x.how === 'three')); is('it is told', /straight.*refused/.test(S.W.reported ?? '')); is('for good', S.st.start(), false); is('three.js found its own corners', S.W.errors, []);
  const R = scene(); R.st.start(); R.W.errors.push(1282); for (let i = 0; i < 5; i++) pass(R); is('an error from before is not ours', [R.st.failed, R.st.on, R.W.errors.length], [null, true, 0]);
  const P = scene(); P.st.start(); P.W.behind = true; pass(P); pass(P); is('nobody asks while the card is behind', P.W.questions ?? 0, 0); P.W.behind = false; for (let i = 0; i < 36; i++) pass(P, undefined, 1); is('one question when it follows at once', P.W.questions, 1); for (let i = 0; i < 60; i++) pass(P, undefined, 1); is('and one after 40 pictures, none after that', P.W.questions, 2);
  const L = scene(); let left = 2; L.W.sys.render = { pending: () => left }; L.st.start(); for (let i = 0; i < 120; i++) pass(L, undefined, 1); is('while rooms arrive no question', L.W.questions ?? 0, 0); left = 0; for (let i = 0; i < 90; i++) pass(L, undefined, 1); is('both when they are all there', L.W.questions, 2);
  const Q = scene(); Q.st.start(); const render = Q.W.log; Q.W.sys.scene.things.push([shape('x'), Q.q[0], new Proxy(thing(1), { get(t, k) { if (k === 'isMesh') return true; if (k === 'normalMatrix') Q.W.errors.push(1282); return t[k]; } })]); pass(Q); pass(Q); pass(Q); is('an error of the card: three.js draws', Q.st.on, false); is('and it is told', /refused something \(1282\)/.test(Q.W.reported ?? '')); void render;
}
{ // a lamp goes on: what its material says is there in the same picture, and as long as it gets brighter
  const S = scene({}), heard = []; S.W.sys.events = { on: (n, f) => heard.push([n, f]) }; const st = new Straight(S.W.sys, S.W.renderer, S.W.quick, () => S.W.T, [S.shared]); S.st = st; st.start(); const eye = camera(5); for (let i = 0; i < 40; i++) pass(S, eye, 1); is('it rests', st.knows(S.q[2]) || (st.next(), st.knows(S.q[2]))); heard.find((h) => h[0] === 'light')[1]({ id: 'lamp' }); is('nobody believes the old numbers', st.knows(S.q[2]), false);
  for (let i = 0; i < 3; i++) pass(S, eye, 1); is('and all the way while it gets brighter', [0.25, 0.5, 1].map((v) => { S.W.props.get(S.q[2]).uniforms.qTint.value.x = v; return pass(S, eye, 1)[2].seen.qTint[0]; }), [0.25, 0.5, 1]); for (let i = 0; i < 140; i++) pass(S, eye, 1); is('then it rests again', st.knows(S.q[2]) || (st.next(), st.knows(S.q[2])));
}
console.log(`${ok} ok, ${bad} wrong`); process.exit(bad ? 1 : 0);
