// One visit in the real house, without a browser: node --max-old-space-size=900 app/test/join/visits/run.mjs <story> [-v] [--only part of a step] [--from part of a step: leaves out what comes before it, for the second half of a long story] [--without regexp: leaves out these steps] [--render]      from the root of the repository
// Stories are the files beside this one that export { rooms, room, story }. One process at a time, each under a minute. The result goes to build/t/playtest/<story>.json.
import fs from 'node:fs'; import path from 'node:path';
import '../env.mjs';
import { boot } from './visit.mjs';

const name = process.argv[2], arg = (n) => { const i = process.argv.indexOf(`--${n}`); return i < 0 ? null : process.argv[i + 1]; }, OUT = path.resolve(import.meta.dirname, '../../../../build/t/playtest');
if (name === 'report') {                        // all results so far as a table: node app/test/join/visits/run.mjs report
  const cut = (t) => String(t ?? '').replace(/\|/g, '/').replace(/\s+/g, ' ').slice(0, 230), sum = {}; for (const f of fs.readdirSync(OUT).filter((f) => f.endsWith('.json')).sort()) { const r = JSON.parse(fs.readFileSync(path.join(OUT, f), 'utf8')); if (!r.rows) continue; console.log(`\n**${r.story}** (${r.seconds} s, ${r.mb} MB, bodies ${r.before.bodies} -> ${r.after.bodies})\n`); for (const x of r.rows) { sum[x.state] = (sum[x.state] ?? 0) + 1; console.log(`| ${r.story} | ${x.name} | ${x.state} | ${cut(x.why || x.line)} |`); } } console.log(JSON.stringify(sum)); process.exit(0);
}
if (name === 'pack' || name === 'test') {       // for the queue, one after the other: run.mjs pack, run.mjs test interact.hand.test.mjs
  const { spawnSync } = await import('node:child_process'), r = spawnSync(process.execPath, ['--max-old-space-size=900', name === 'pack' ? path.join(import.meta.dirname, 'pack.mjs') : path.resolve(import.meta.dirname, '../..', process.argv[3])], { encoding: 'utf8', timeout: 1200000, cwd: path.resolve(import.meta.dirname, '../../../..'), maxBuffer: 5e7 }); console.log(`${process.argv.slice(2).join(' ')}: exit ${r.status ?? r.signal}\n${r.stdout}\n${r.stderr}`.slice(0, 60000)); process.exit(r.status ?? 1);
}
if (fs.existsSync(path.join(OUT, 'STOP'))) { console.log('left out: build/t/playtest/STOP exists'); process.exit(4); }        // empties a queue without killing anything
if (!name || !fs.existsSync(path.join(import.meta.dirname, `${name}.mjs`))) { console.log('stories:', fs.readdirSync(import.meta.dirname).filter((f) => f.endsWith('.mjs') && !['run.mjs', 'visit.mjs', 'stands.mjs', 'pack.mjs', 'thin.mjs', 'results.mjs'].includes(f)).map((f) => f.slice(0, -4)).join(' ')); process.exit(1); }
const hard = setTimeout(() => { console.log('STOPPED after 40 minutes by the clock'); process.exit(3); }, 2400000); hard.unref();       // the limit that counts is processor time (visit.mjs); with the machine full of other programs a minute of it can take half an hour
const def = (await import(`./${name}.mjs`)).default, v = await boot({ ...def, render: process.argv.includes('--render'), verbose: process.argv.includes('-v'), only: arg('only') });
console.log(`${name}: rooms ${def.rooms.join(', ')}, ready after ${v.used.toFixed(1)} s of ${v.limit.toFixed(0)}${v.missing.length ? `, MISSING ${v.missing.join(', ')}` : ''}, ${JSON.stringify(v.base)}, errors at the start ${v.house.errors.length}`); for (const e of v.house.errors) console.log(`   start ${e.count}x ${e.where}: ${e.message} ${e.stack.split('\n')[1]?.trim() ?? ''}`);
if (process.argv.includes('--list')) { fs.mkdirSync(OUT, { recursive: true }); fs.writeFileSync(path.join(OUT, `${name}.list.txt`), v.house.list('').map((l) => l.join(' | ')).join('\n')); process.exit(0); }
try { await def.story(v); } catch (e) { console.log('THE STORY ITSELF BROKE:', e.stack); }
const r = await v.finish(name); r.start = v.house.errors.length; fs.mkdirSync(OUT, { recursive: true }); if (!v.only) fs.writeFileSync(path.join(OUT, `${name}${v.later !== null ? '_2' : ''}${name === 'arrive' || name === 'sweep' ? `_${arg('room') ?? ''}` : ''}${arg('cab') ? `_${arg('cab').replace(/ /g, '_')}` : ''}.json`), JSON.stringify(r, null, 1)); process.exit(0);
