// The finished physics (app/rest.mjs, src/physics/image.js): one small room is made into a block, a page without a browser takes it in, and everything lies where it lay, asleep. A block of another room is not taken.
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { pathToFileURL } from 'node:url'; import { spawnSync } from 'node:child_process';
const ROOT = path.resolve(import.meta.dirname, '../..'), DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'rest-')), ROOM = 'f1_powder'; let failed = 0;
const run = (file, args, env = {}) => { const r = spawnSync(process.execPath, [file, ...args], { cwd: ROOT, encoding: 'utf8', windowsHide: true, timeout: 200000, env: { ...process.env, ...env } }); return (r.stdout ?? '') + (r.stderr ?? ''); };
const ok = (name, good, more) => { console.log(`${good ? 'ok   ' : 'FAIL '} ${name}`); if (!good) { failed++; console.log(`      ${String(more).slice(0, 1200)}`); } };
try {
  if (!fs.existsSync(path.join(ROOT, 'build/manifest.json'))) { console.log('ok    no rooms here, nothing to try'); process.exit(0); }
  const made = run('app/rest.mjs', ['--rooms', ROOM, '--out', DIR]), list = path.join(DIR, 'house.json'); ok('the tool makes a block', fs.existsSync(list) && fs.existsSync(path.join(DIR, 'house.bin.gz')), made);
  const env = { DIR, ROOMS: ROOM, Q: 'try=image' }, page = run('app/test/image.kit.mjs', [], env);
  ok('the page takes it in', /image true/.test(page), page); ok('everything in it is asleep', /awake in the block 0\b/.test(page), page); ok('nothing has to settle', /settle .*steps 0\b/.test(page), page); ok('nothing moves when the room comes', /more than 2 mm: 0 of [1-9]/.test(page), page); ok('no complaints', /problems 0\b/.test(page), page);
  // away and here again: the block has it only once
  const again = path.join(DIR, 'again.mjs'); fs.writeFileSync(again, `const { phys, rooms, say, step } = globalThis.K, r = rooms.get('${ROOM}'), n = phys.props.size, s = phys.stands('${ROOM}'); phys.removeRoom('${ROOM}'); const gone = phys.props.size, it = phys.roomLoaded(r); while (!it.next().done); for (let i = 0; i < 120; i++) step(); say('again', n > 0 && gone === 0 && phys.props.size === n && !s ? 'good' : 'bad', n, gone, phys.props.size, s);`);
  const twice = run('app/test/image.kit.mjs', [], { ...env, THEN: pathToFileURL(again).href }); ok('a room that goes and comes again is built from its nodes', /again good/.test(twice) && !/Error/.test(twice), twice);
  const l = JSON.parse(fs.readFileSync(list, 'utf8')); l.rooms[ROOM].of = 'other'; fs.writeFileSync(list, JSON.stringify(l)); const old = run('app/test/image.kit.mjs', [], env); ok('a block of other rooms is left alone and the house is built the old way', /image false/.test(old) && /problems 0\b/.test(old), old);
} finally { fs.rmSync(DIR, { recursive: true, force: true }); }
console.log(failed ? `${failed} failed` : 'all passed'); process.exit(failed ? 1 : 0);
