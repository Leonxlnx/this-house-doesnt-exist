// The finished program: the server hands out the last good one, makes the next beside, and the page of a stay gets the right loader. Without a port and without a browser. node app/test/program.test.mjs
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { EventEmitter } from 'node:events';
import { fileURLToPath } from 'node:url';
import { createProgram, finished, programText, startPlugin } from '../start.mjs';
import { createBreath } from '../src/core/breath.js';
import { createGround } from '../src/start/ground.js';

const APP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'); let bad = 0; const ok = (name, yes, note = '') => { console.log(`${yes ? 'ok  ' : 'FAIL'} ${name} ${note}`); if (!yes) bad++; }, sleep = (ms) => new Promise((r) => setTimeout(r, ms)), until = async (f) => { for (let i = 0; i < 500 && !f(); i++) await sleep(20); };      // until: a full machine is late with everything
{
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hsprog-')), out = path.join(dir, 'start', 'app'), said = []; fs.mkdirSync(out, { recursive: true }); let made = 0, fail = false;
  const make = () => { const c = Object.assign(new EventEmitter(), { stdout: new EventEmitter(), stderr: new EventEmitter(), pid: 0 }), n = ++made; setTimeout(() => { if (!fs.existsSync(out)) return; if (!fail) { fs.writeFileSync(path.join(out, `main-${n}.js`), ''); fs.writeFileSync(path.join(out, 'index.json'), JSON.stringify({ key: `k${n}`, main: `main-${n}.js`, first: null, soon: [] })); } else c.stderr.emit('data', 'broken file x.js'); c.emit('exit', fail ? 1 : 0); }, 60); return c; };
  const P = createProgram(dir, dir, (m) => said.push(m), { quiet: 20, lazy: 20, make }); ok('nothing there: the page takes the modules', P.list === null); await P.run(); ok('made once', P.list?.key === 'k1' && !P.dirty);
  P.changed(); ok('after a change the old one is handed out at once', (await P.ask()).key === 'k1'); await until(() => !P.dirty); ok('and the new one is made beside', P.list.key === 'k2', `${made} times`);
  P.changed(); ok('a test waits for the newest', (await P.ask(true)).key === 'k3'); fail = true; P.changed(); const l = await P.ask(true, 400); ok('a broken file: the last good one stays, and it is said', l.key === 'k3' && said.some((m) => /broken file/.test(m))); fail = false; await until(() => !P.dirty); const m0 = made; P.changed(); P.changed(); await until(() => !P.dirty); await sleep(100); ok('many saves in a row: made once', made === m0 + 1, `${made - m0}`); P.close(); fs.rmSync(dir, { recursive: true, force: true });
}
ok('who gets it', finished('/') && finished('/?try=quick') && !finished('/?shot=1') && !finished('/?no=one') && !finished('/?no=audio,pack') && finished('/?no=audio'));
{
  const t = programText({ key: 'k', main: 'main-1.js', first: 'first-1.js', soon: ['main-1.js'] }); let fine = true; try { new Function(t); } catch (e) { fine = e.message; } ok('the loader of the page can be read', fine === true, String(fine)); ok('and does not end its own tag', !/<\/script/i.test(t));
  const html = fs.readFileSync(path.join(APP, 'index.html'), 'utf8'), plug = startPlugin({ app: APP, build: '' }); ok('index.html is handed over to the loader', /__start/.test(plug.transformIndexHtml.handler(html)) && !/<script type="module" src="\/src\/main\.js">/.test(plug.transformIndexHtml.handler(html)));
}
{
  let frames = 0; const b = createBreath({ slice: 4, most: 4, frame: (f) => setTimeout(() => { frames++; f(); }, 5) }), burn = (ms) => { const t = performance.now(); while (performance.now() - t < ms); }; const f0 = frames; for (let i = 0; i < 20; i++) { burn(1); await b(); } ok('nobody sees anything yet: no waiting', frames === f0);
  b.on = true; b.name('work'); const seen = []; await Promise.all([0, 1].map(async (k) => { for (let i = 0; i < 20; i++) { burn(1); seen.push(k); await b(); } })); ok('40 pieces of 1 ms go into slices of 4', frames >= 7 && frames <= 40, `${frames} pictures`); burn(12); await b(); ok('a long piece is written down with its name', b.stats.long.some(([n, ms]) => n === 'work' && ms >= 11)); const f1 = frames; await b.idle(); ok('idle lets a picture pass', frames > f1);
}
{
  const H = JSON.parse(fs.readFileSync(path.join(APP, '../spec/house.json'), 'utf8')), g = createGround(H), go = (dx, dz) => { const p = { x: 5.8, y: 0, z: -1.2 }; for (let i = 0; i < 60; i++) g.move(p, dx / 60, dz / 60); return p; };
  ok('nobody walks out through the shut front door', go(0, 4).z < 0 - 0.2); ok('north through the wide opening', go(0, -6).z < -7); ok('not through the wall to the study beside its door', go(-6, 0).x > 4.6); const far = { x: 5.8, y: 0, z: -1.2 }; g.move(far, -30, 0); ok('one very long step neither', far.x > 4.6);
}
console.log(bad ? `${bad} FAILED` : 'all ok'); process.exit(bad ? 1 : 0);
