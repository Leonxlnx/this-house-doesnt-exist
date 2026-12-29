// Starts the whole app (src/main.js with every module and the real rooms) in node, without a browser or a graphics card, and reports what does not fit.
//   node app/test/join/boot.mjs ["query of the page"] [--frames 60] [--script file] [--dump] [--api] [--alloc]      from the root of the repository
// query: as in the address, for example "rooms=f1_foyer,f2_hall&room=f1_foyer" (default) or "shot=1&synthetic=1". --dump: shader sources to build/t/join/.
// --api: parts of sys that some source uses and no module provides. --alloc: who asks for memory in every picture (kB per picture and function),
// --warm 400: pictures before that measurement. --script: a file with export default async ({ house, sys, page, frames, say, part, clock }) => {}, seconds in it are processor time.
import fs from 'node:fs'; import path from 'node:path';
import { open, picture, breathe, problems, files, ROOT } from './env.mjs';
import { programs, counts } from './gl.mjs'; import { checkProgram } from './glsl.mjs';

const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i < 0 ? d : process.argv[i + 1]; }, query = process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : 'rooms=f1_foyer,f2_hall,ext_house&room=f1_foyer', say = console.log;
const page = open(query), { MeshoptDecoder } = await import('meshoptimizer/decoder'); MeshoptDecoder.useWorkers = () => {};
if (process.argv.includes('--watch')) (await import('./watch.mjs')).watch(+arg('watch', 15000) || 15000);
const unhandled = []; process.on('unhandledRejection', (e) => unhandled.push(e?.stack ?? String(e))); process.on('uncaughtException', (e) => unhandled.push(e?.stack ?? String(e)));

await import('../../src/main.js'); const house = globalThis.__house, t0 = performance.now(); let done = false; house.ready.then(() => { done = true; });
while (!done && performance.now() - t0 < +arg('wait', 100) * 1000) { picture(); await breathe(); }
const { sys } = house; say(`${query}\nready after ${Math.round(performance.now() - t0)} ms:`, done, JSON.stringify(house.boot), 'rooms', [...sys.world.rooms.values()].filter((r) => r.ready).map((r) => r.id).join(' '));
const cost = []; for (let i = 0; i < +arg('frames', 60); i++) { const t = performance.now(); if (sys.shot) house.frame(); else picture(); cost.push(performance.now() - t); if (i % 4 === 3) await breathe(); } cost.sort((a, b) => a - b);
if (process.argv.includes('--api')) { const { sources, parse, missing } = await import('./static.mjs'), l = new Map(); for (const x of sources().map(parse)) for (const [n, at, silent] of missing(x, sys)) l.set(n + (silent ? ' (silent, ?.)' : ''), [...(l.get(n + (silent ? ' (silent, ?.)' : '')) ?? []), at]); say('parts of sys that do not exist:', l.size); for (const [n, at] of [...l].sort()) say(`   ${n}: ${at.slice(0, 5).join(', ')}${at.length > 5 ? ` and ${at.length - 5} more` : ''}`); }
if (process.argv.includes('--alloc')) {
  const { Session } = await import('node:inspector/promises'), se = new Session(); se.connect(); const N = 120, run = async (n) => { for (let i = 0; i < n; i++) { if (sys.shot) house.frame(); else picture(); } }; await run(+arg('warm', 30)); await se.post('HeapProfiler.startSampling', { samplingInterval: 512, includeObjectsCollectedByMajorGC: true, includeObjectsCollectedByMinorGC: true }); await run(N); const { profile } = await se.post('HeapProfiler.stopSampling'), by = new Map(); let sum = 0;
  const go = (n) => { const u = n.callFrame, own = u.url.includes('/app/src/') ? `${u.url.split('/app/src/')[1]}:${u.lineNumber + 1} ${u.functionName}` : u.url.includes('/three') ? `three ${u.functionName}` : null; if (own && n.selfSize) { by.set(own, (by.get(own) ?? 0) + n.selfSize); sum += n.selfSize; } n.children.forEach(go); }; go(profile.head); say(`memory asked for per picture: ${(sum / N / 1024).toFixed(1)} kB`); for (const [k, v] of [...by].sort((a, b) => b[1] - a[1]).slice(0, 40)) say(`   ${(v / N / 1024).toFixed(2)} kB  ${k}`);
}
const script = arg('script'); if (script) await (await import(new URL(`file:///${path.resolve(script).replace(/\\/g, '/')}`).href)).default({ house, sys, page, picture, breathe, say, part: arg('part', null), clock: () => { const u = process.cpuUsage(); return (u.user + u.system) / 1e6; }, frames: async (n, dt) => { for (let i = 0; i < n; i++) { if (sys.shot) house.frame(dt); else picture(dt); if (i % 4 === 3) await breathe(); } } });
if (!done) say('NOT READY', [...sys.world.rooms.values()].map((r) => `${r.id}: loaded ${r.loaded}, entities ${r.entities.length}, hooks ${r.hooks}`).join('; '), 'work waiting', sys.world.work.waiting); say('pictures: best', cost[0]?.toFixed(1), 'middle', cost[cost.length >> 1]?.toFixed(1), 'worst', cost.at(-1)?.toFixed(1), 'ms (processor only)');

let broken = 0; const seen = new Map(); for (const p of programs) { const k = p.vertex + p.fragment; if (!seen.has(k)) seen.set(k, p); }
for (const p of seen.values()) { const r = checkProgram(p.vertex, p.fragment); p.units = r.units; if (r.errors.length) { broken++; say(`SHADER ${p.name}`); for (const e of r.errors.slice(0, 6)) say(`   ${e}`); if (r.errors.length > 6) say(`   and ${r.errors.length - 6} more`); } if (r.units > 16) say(`SHADER ${p.name} reads ${r.units} textures, the card has 16 units`); }
if (process.argv.includes('--dump')) { const dir = path.join(ROOT, 'build/t/join'); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true }); [...seen.values()].forEach((p, i) => { fs.writeFileSync(path.join(dir, `${String(i).padStart(3, '0')}_${p.name}.vert`), p.vertex); fs.writeFileSync(path.join(dir, `${String(i).padStart(3, '0')}_${p.name}.frag`), p.fragment); }); }
say(`shaders: ${seen.size} different, ${broken} with mistakes, most textures in one: ${Math.max(0, ...[...seen.values()].map((p) => p.units ?? 0))}`);
say('counts', JSON.stringify(counts), 'files', files.size);
say(`\nerrors of the app: ${house.errors.length}`); for (const e of house.errors) say(`  ${e.count}x ${e.where}: ${e.message}\n${e.stack.split('\n').slice(1, 4).join('\n')}`);
for (const u of unhandled) say('UNHANDLED', u.split('\n').slice(0, 4).join('\n')); say(`\nnotes: ${problems.size}`); for (const [k, n] of [...problems].filter(([k]) => !/^console\.error \| \[/.test(k)).slice(0, 60)) say(`  ${n}x ${k.slice(0, 300)}`);
process.exit(0);
