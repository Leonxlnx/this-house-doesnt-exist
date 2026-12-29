// The stand-in for a room that is not loaded yet (app/src/render/waiting.js): never above the roof, closed, never black by day and not bright at night. node app/test/waiting.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { shell, Waiting } from '../src/render/waiting.js';
import { housePlan } from '../src/world/plan.js';

const H = JSON.parse(readFileSync(new URL('../../spec/house.json', import.meta.url), 'utf8')), plan = housePlan(H);
const roof = (z) => 6.05 + 0.8333 * Math.min(-z, 11.8 + z);                       // outside of the roof over the main house
let rooms = 0, corners = 0;
for (const [id, r] of plan.rooms) {
  const g = shell(r.boxes), p = g.attributes.position.array, ix = g.index.array; rooms++;
  for (let i = 0; i < p.length; i += 3) { corners++; assert.ok(p[i + 1] <= Math.max(roof(p[i + 2]), id === 'garage' ? 9 : 0) + 1e-3, `${id}: ${p[i + 1].toFixed(2)} m high at z ${p[i + 2].toFixed(2)}, the roof is at ${roof(p[i + 2]).toFixed(2)}`); assert.ok(p.slice(i, i + 3).every(Number.isFinite), id); }
  // seen from inside: the volume between the faces is negative and as large as the room, so nothing is open and nothing is turned round
  let v = 0; for (let i = 0; i < ix.length; i += 3) { const [a, b, c] = [ix[i] * 3, ix[i + 1] * 3, ix[i + 2] * 3]; v += (p[a] * (p[b + 1] * p[c + 2] - p[b + 2] * p[c + 1]) - p[a + 1] * (p[b] * p[c + 2] - p[b + 2] * p[c]) + p[a + 2] * (p[b] * p[c + 1] - p[b + 1] * p[c])) / 6; }
  const box = r.boxes.reduce((s, b) => s + (b.max.x - b.min.x - 0.008) * (b.max.y - b.min.y - 0.308) * (b.max.z - b.min.z - 0.008), 0);
  assert.ok(v < 0 && -v <= box + 0.01, `${id}: ${v.toFixed(2)} of ${box.toFixed(2)} m3`); if (!['f3_loft', 'f1_foyer'].includes(id) && !/^f2/.test(id)) assert.ok(Math.abs(v + box) < 0.05, `${id}: ${v.toFixed(2)} of ${box.toFixed(2)} m3`);
  // every edge belongs to two faces with opposite directions, or lies where two boxes of the same room touch
  if (r.boxes.length === 1) { const key = (i) => [0, 1, 2].map((k) => Math.round(p[i * 3 + k] * 1000)).join(), edges = new Map(); for (let i = 0; i < ix.length; i += 3) for (const [a, b] of [[0, 1], [1, 2], [2, 0]]) { const A = key(ix[i + a]), B = key(ix[i + b]); edges.set(`${A}|${B}`, (edges.get(`${A}|${B}`) ?? 0) + 1); } for (const [e, n] of edges) assert.equal(edges.get(e.split('|').reverse().join('|')), n, `${id}: open edge ${e}`); }
}

const sky = { level: 1 }, sys = { params: new URLSearchParams(''), world: { lights: { sky }, visibility: null, rooms: new Map() } }, w = new Waiting(sys, {});
assert.ok(w.level(0) > 0.05, 'by day never black, also when nobody has been indoors'); assert.equal(w.level(0.3), 0.3 * 0.8);
w.update(0.3); assert.ok(Math.abs(w.level(0) - 0.24) < 1e-9, 'from outdoors: the light of the last room'); sky.level = 0.01; assert.ok(w.level(0) < 0.01, 'dark at night');
w.update(0.08); assert.ok(Math.abs(w.level(0) - 0.064) < 1e-9, 'a room with lamps stays lit'); sky.level = 1; assert.ok(w.level(0) >= 0.06, 'the morning after');
console.log(`ok: ${rooms} rooms, ${corners} corners, none above the roof`);
