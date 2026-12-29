// Start the dev server on http://localhost:5190, only if nothing answers there. It keeps running after this script ends.
// usage: node tools/serve.mjs [--status]      log: build/dev.log
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { acquire, ROOT } from './slots.mjs';

export const PORT = 5190, URL_BASE = `http://localhost:${PORT}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/** 'up' = our app answers, 'other' = something else is on the port, 'down' = nothing there. */
export async function probe(timeout = 4000) {
  try {
    const r = await fetch(`${URL_BASE}/`, { signal: AbortSignal.timeout(timeout), headers: { Accept: 'text/html' } });
    const t = await r.text();
    return t.includes('/src/main.js') || t.includes('id="view"') ? 'up' : 'other';
  } catch (e) {
    // a refused connection means nobody is there; a timeout means somebody is, only slow
    return e?.cause?.code === 'ECONNREFUSED' || e?.cause?.errors?.every?.((x) => x.code === 'ECONNREFUSED') ? 'down' : 'slow';
  }
}

/** Makes sure the server runs and answers. Returns true when it was started by this call. */
export async function ensure({ wait = 180, quiet = false } = {}) {
  let s = await probe();
  if (s === 'up') return false;
  if (s === 'other') throw new Error(`port ${PORT} is used by another program`);
  const lock = await acquire('serve', 1, 'dev server start');
  try {
    const t0 = Date.now(); let started = false, child = null;
    for (;;) {
      s = await probe(8000);
      if (s === 'up') return started;
      if (s === 'other') throw new Error(`port ${PORT} is used by another program`);
      if (s === 'down' && !started) {
        const app = path.join(ROOT, 'app'), log = path.join(ROOT, 'build', 'dev.log'), vite = path.join(app, 'node_modules/vite/bin/vite.js');
        if (!fs.existsSync(vite)) throw new Error('vite is not installed: run "npm install" in app/');
        fs.mkdirSync(path.dirname(log), { recursive: true });
        fs.appendFileSync(log, `\n--- start ${new Date().toISOString()}\n`);
        const out = fs.openSync(log, 'a');
        child = spawn(process.execPath, [vite, '--port', String(PORT), '--strictPort'], { cwd: app, detached: true, windowsHide: true, stdio: ['ignore', out, out] });
        child.unref(); fs.closeSync(out); started = true;
        fs.writeFileSync(path.join(ROOT, 'build', 'dev.pid'), String(child.pid));
        if (!quiet) console.log(`[serve] starting vite, pid ${child.pid}`);
      }
      if (child && child.exitCode !== null) throw new Error(`vite stopped with code ${child.exitCode}, see build/dev.log`);
      if (Date.now() - t0 > wait * 1000) throw new Error(`no answer on ${URL_BASE} after ${wait} s, see build/dev.log`);
      await sleep(600);
    }
  } finally { lock.release(); }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  if (process.argv.includes('--status')) { console.log(`[serve] ${await probe()}`); process.exit(0); }
  const started = await ensure();
  console.log(`[serve] ${URL_BASE} ${started ? 'started' : 'was already running'}`);
  process.exit(0);
}
