// Keeps up to BL_SLOTS warm Blenders for preview jobs. Started by tools/bl.mjs when needed, ends by itself. Never start it by hand.
// Jobs: build/jobs_prev/<time>-<pid>.job -> .run<i> -> .done (+ .log). One pool at a time (lock "pool").
import os from 'node:os';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { acquire, ROOT } from './slots.mjs';
import { stopIfPaused } from './paused.mjs';
stopIfPaused('pool.mjs');

const BLENDER = process.env.BLENDER || 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe';
const dir = path.join(ROOT, 'build', 'jobs_prev'), lock = path.join(ROOT, 'build', 'locks', 'pool.0.lock'), slots = +(process.env.BL_SLOTS || 2), THREADS = 4, IDLE = 900, MOST = 60;
fs.mkdirSync(dir, { recursive: true });
const alive = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
try { if (alive(JSON.parse(fs.readFileSync(lock, 'utf8')).pid)) process.exit(0); } catch {}
const own = await acquire('pool', 1, 'preview pool');
const say = (s) => fs.appendFileSync(path.join(dir, 'pool.txt'), `${new Date().toISOString()} ${s}\n`);
const put = (f, d) => { fs.writeFileSync(f + '.tmp', JSON.stringify(d)); fs.renameSync(f + '.tmp', f); };
const env = { ...process.env, PYTHONPATH: path.join(ROOT, 'blender', 'lib') + path.delimiter + path.join(ROOT, 'blender'), HOUSE_ROOT: ROOT, HOUSE_THREADS: String(THREADS), PYTHONUNBUFFERED: '1' };
const workers = Array(slots).fill(null);

async function start(i) {
  const w = (workers[i] = { child: null, since: Date.now() });
  const slot = await acquire('blender', slots, `warm preview worker ${i}`);
  try { fs.unlinkSync(path.join(dir, `w${i}.ready`)); } catch {}
  const out = fs.openSync(path.join(dir, `w${i}.txt`), 'w');
  w.child = spawn(BLENDER, ['-b', '--factory-startup', '--python-use-system-env', '-noaudio', '-t', String(THREADS), '--python-exit-code', '1', '-P', path.join(ROOT, 'blender', 'scene', 'preview_worker.py'), '--', String(i), String(IDLE), String(MOST)], { cwd: ROOT, env, stdio: ['ignore', out, out], windowsHide: true });
  try { os.setPriority(w.child.pid, os.constants.priority.PRIORITY_BELOW_NORMAL); } catch { /* gone already */ }          // previews give way to the light calculation
  say(`worker ${i} starts, pid ${w.child.pid}`);
  w.child.on('exit', (code) => {
    fs.closeSync(out); slot.release(); say(`worker ${i} left with ${code}`);
    for (const f of fs.readdirSync(dir)) if (f.endsWith(`.run${i}`)) { const run = path.join(dir, f.slice(0, -`.run${i}`.length)); if (!fs.existsSync(run + '.done')) put(run + '.done', { code: w.late ? 124 : 134, lost: !w.late, seconds: 0 }); try { fs.unlinkSync(path.join(dir, f)); } catch {} }
    workers[i] = null;
  });
}

let quiet = Date.now();
for (;;) {
  await new Promise((r) => setTimeout(r, 500));
  let files; try { files = fs.readdirSync(dir); } catch { continue; }
  let waiting = 0;
  for (const f of files) {
    const p = path.join(dir, f);
    if (f.endsWith('.job')) {                                      // nobody waits for it any more: drop it
      try { const d = JSON.parse(fs.readFileSync(p, 'utf8')); if (!alive(d.client)) { fs.unlinkSync(p); continue; } } catch { continue; }
      waiting++;
    }
    const m = /\.run(\d+)$/.exec(f), w = m && workers[+m[1]];
    if (w?.child && w.job !== f) { w.job = f; w.at = Date.now(); try { w.limit = (JSON.parse(fs.readFileSync(p, 'utf8')).timeout || 600) * 1000; } catch { w.limit = 6e5; } }
    else if (w?.child && Date.now() - w.at > w.limit && !w.late) { w.late = true; say(`${f} took too long, worker ${m[1]} is stopped`); w.child.kill(); }
  }
  for (const [i, w] of workers.entries()) if (w?.job && !files.includes(w.job)) { w.job = null; }
  const free = workers.filter((w) => w && !w.job).length;          // also the ones that are still starting
  if (waiting > free) { const i = workers.indexOf(null), room = os.freemem() / 2 ** 30; /* 26 Dec: 1.3 GB were left with two of them beside the bake */ if (i >= 0 && room > (workers.some(Boolean) ? 10 : 3)) start(i).catch((e) => { say(`worker ${i}: ${e.message}`); workers[i] = null; }); }
  if (waiting || workers.some(Boolean)) quiet = Date.now(); else if (Date.now() - quiet > 60000) break;
}
own.release();
say('pool ends');
process.exit(0);
