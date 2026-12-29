// Films of the house. One page stays open (its shaders and rooms stay warm), everybody sends it shots.
//
//   node tools/film.mjs serve [--port 5291] [--profile film]       the page; runs until it is stopped (node tools/film.mjs stop). Start it hidden
//   node tools/film.mjs sheet  <shots.mjs> <id[,id]> [--n 8] [--w 960] [--soft 10] [--out dir]        contact sheet of the shot: <out>/<id>_sheet.jpg  (--at 0.5,2: those seconds, --single: also every picture alone)
//   node tools/film.mjs preview <shots.mjs> <id[,id]> [--w 960] [--fps 30] [--subs 1] [--out dir]     small moving picture: <out>/<id>.mp4
//   node tools/film.mjs render <shots.mjs> <id[,id]> [--w 3840] [--fps 60] [--subs 4] [--shutter 0.5] [--out dir] [--from n --to n]    the real one: <out>/<id>.mkv, 10 bits, nearly without loss
//   node tools/film.mjs check  <shots.mjs> <id[,id]>      does the camera go through something, how near, how fast
//   node tools/film.mjs eval "js"                          in the page: house, sys, THREE
//   node tools/film.mjs look "js" | file.js                the same at once, beside a running order
//   node tools/film.mjs restart                            opens the page anew (after a change of the app or its files). reload: only tools/film_page.js
//   node tools/film.mjs stats
//
// The picture is 2.35:1 (width / 2.35, even). Shots: cook/film/README.md. One order at a time, the others wait in line.
import http from 'node:http';
import os from 'node:os';
import fs from 'node:fs';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { ROOT } from './slots.mjs';
import { ensure, URL_BASE } from './serve.mjs';

const o = {}, rest = []; { const a = process.argv.slice(2); for (let i = 0; i < a.length; i++) { if (a[i].startsWith('--')) { const k = a[i].slice(2); if (k === 'single' || k === 'full' || k === 'plain') o[k] = true; else o[k] = a[++i]; } else rest.push(a[i]); } }
let PORT = +(o.port ?? 5291), BASE = `http://127.0.0.1:${PORT}`; const cmd = rest[0], need = createRequire(path.join(ROOT, 'app', 'package.json'));
const even = (x) => 2 * Math.round(x / 2), RATIO = +(o.ratio ?? 2.35), say = (...a) => console.log(new Date().toTimeString().slice(0, 8), ...a);

if (cmd === 'serve') await serve();
else if (cmd === 'stop') { try { await fetch(`${BASE}/stop`, { method: 'POST' }); } catch { /* gone */ } console.log('stopped'); }
else if (cmd === 'eval' || cmd === 'look' || cmd === 'reload' || cmd === 'restart' || cmd === 'stats') console.log(JSON.stringify(await order({ kind: cmd, src: rest[1] }), null, 1));
else if (['sheet', 'preview', 'render', 'check', 'cost'].includes(cmd)) {
  const file = path.resolve(rest[1]), mod = await import(`${pathToFileURL(file).href}?t=${Date.now()}`), all = mod.default ?? mod.shots, ids = rest[2] ? rest[2].split(',') : all.map((s) => s.id); let bad = 0;
  // cook/film/scene.mjs: what every shot wants done before and undone after it (--scene none: without it)
  const hall = path.join(ROOT, 'cook', 'film', 'scene.mjs'), scene = o.scene === 'none' || !fs.existsSync(hall) ? {} : await import(`${pathToFileURL(hall).href}?t=${Date.now()}`), dress = (s) => ({ ...s, before: [...(scene.before ?? []), ...[s.before ?? []].flat()], after: [...[s.after ?? []].flat(), ...(scene.after ?? [])] });
  for (const id of ids) {
    const shot = all.find((s) => s.id === id); if (!shot) { console.error(`no shot "${id}" in ${rest[1]}`); bad = 1; continue; }
    const w = even(+(o.w ?? (cmd === 'render' || cmd === 'cost' ? 3840 : 960))), h = even(w / RATIO), out = path.resolve(o.out ?? path.join(ROOT, 'build', 'film', 'look')); fs.mkdirSync(out, { recursive: true });
    const r = await order({ kind: cmd, shot: dress(shot), w, h, out, n: +(o.n ?? 8), soft: +(o.soft ?? 10), at: o.at ? o.at.split(',').map(Number) : null, single: !!o.single, fps: +(o.fps ?? (cmd === 'render' ? 60 : 30)), subs: +(o.subs ?? (cmd === 'render' ? 4 : 1)), shutter: +(o.shutter ?? 0.5), from: +(o.from ?? 0), to: o.to ? +o.to : null });
    console.log(`${id}: ${JSON.stringify(r)}`); if (r.error) bad = 1;
  }
  process.exit(bad);
} else { console.log(fs.readFileSync(new URL(import.meta.url), 'utf8').split('\nimport')[0].replace(/^\/\/ ?/gm, '')); }

/** Two pages may be open (5291, 5292): a picture goes where fewer orders wait. What asks or changes the page itself goes to the first one. */
async function shorter() {
  if (o.port) return; const n = await Promise.all([5291, 5292].map(async (p) => { try { const r = await fetch(`http://127.0.0.1:${p}/queue`, { signal: AbortSignal.timeout(1500) }); return r.ok ? +(await r.text()) : 2; } catch { return Infinity; } }));
  PORT = n[1] < n[0] ? 5292 : 5291; BASE = `http://127.0.0.1:${PORT}`;
}
async function order(job) {
  if (['sheet', 'preview', 'check'].includes(job.kind)) await shorter();
  // without the time limits of fetch: a shot in 4K can take an hour
  const body = JSON.stringify(job);
  return new Promise((ok, no) => { const q = http.request(`${BASE}/order`, { method: 'POST', headers: { 'content-type': 'application/json', 'content-length': Buffer.byteLength(body) } }, (r) => { let s = ''; r.on('data', (d) => { s += d; }); r.on('end', () => { try { ok(JSON.parse(s)); } catch { no(new Error(s)); } }); }); q.on('error', (e) => no(new Error(`the film page does not answer on ${PORT} (node tools/film.mjs serve): ${e.message}`))); q.end(body); });
}

async function serve() {
  await ensure(); const { chromium } = need('playwright-core'), sharp = need('sharp'), dir = path.join(ROOT, 'build', 'browser', o.profile ?? 'film'); fs.mkdirSync(dir, { recursive: true });
  let waiting = 0, page = null, ctx = null, sink = null, busy = Promise.resolve(), pid = 0;
  process.on('exit', () => { if (pid) spawnSync('taskkill', ['/PID', String(pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true }); });
  const open = async () => {
    const t0 = Date.now(); ctx = await chromium.launchPersistentContext(dir, { channel: 'chrome', headless: true, viewport: { width: 960, height: 408 }, deviceScaleFactor: 1, timeout: 120000, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio', '--hide-scrollbars', '--force-color-profile=srgb', '--no-first-run', '--no-default-browser-check', '--autoplay-policy=no-user-gesture-required', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--disable-features=CalculateNativeWinOcclusion', '--gpu-disk-cache-size-kb=1048576'] });
    try { const s = await ctx.browser().newBrowserCDPSession(), { processInfo } = await s.send('SystemInfo.getProcessInfo'); pid = processInfo.find((p) => p.type === 'browser')?.id ?? 0; } catch { /* no number */ }
    page = ctx.pages()[0] ?? await ctx.newPage(); page.setDefaultTimeout(0); page.on('pageerror', (e) => say('[page]', e.message)); page.on('console', (m) => { if (m.type() === 'error') say('[console]', m.text().slice(0, 300)); }); page.on('crash', () => { say('the page crashed'); process.exit(1); });
    await page.goto(`${URL_BASE}/?shot=1${o.params ? `&${o.params}` : ''}`, { waitUntil: 'domcontentloaded', timeout: 300000 }); await page.waitForFunction(() => !!window.__house, null, { timeout: 300000 }); await page.evaluate(() => window.__house.ready.then(() => true));
    await page.addScriptTag({ content: fs.readFileSync(path.join(ROOT, 'tools', 'film_page.js'), 'utf8') }); say(`page ready after ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  };
  await open();
  const rgb = (b, w, h) => { const u = new Uint32Array(b.buffer, b.byteOffset, w * h), p = Buffer.allocUnsafe(w * h * 3); for (let i = 0, j = 0; i < u.length; i++) { const x = u[i]; p[j++] = Math.min(255, ((x & 1023) + 2) >> 2); p[j++] = Math.min(255, ((x >>> 10 & 1023) + 2) >> 2); p[j++] = Math.min(255, ((x >>> 20 & 1023) + 2) >> 2); } return p; };
  async function work(j) {
    if (j.kind === 'restart') { try { await ctx.close(); } catch { /* gone */ } pid = 0; await open(); return { ok: true }; }
    if (j.kind === 'reload') { await page.evaluate(fs.readFileSync(path.join(ROOT, 'tools', 'film_page.js'), 'utf8') + ';0'); return { ok: true }; }
    if (j.kind === 'eval') { if (j.src.endsWith('.js')) j.src = fs.readFileSync(path.resolve(ROOT, j.src), 'utf8'); } if (j.kind === 'eval') return { value: await page.evaluate((s) => window.__film.run(s).then((x) => { try { return JSON.parse(JSON.stringify(x ?? null)); } catch { return String(x); } }), /\breturn\b/.test(j.src) ? j.src : `return (${j.src})`) };
    if (j.kind === 'stats') return page.evaluate(() => window.__film.stats());
    if (j.kind === 'check') return page.evaluate((s) => window.__film.check(s), j.shot);
    // everything on the way is fetched and built in a small picture first: large ones cost ten times as much
    let warmed = null; if (j.kind === 'render' && !j.cold) { await page.setViewportSize({ width: 960, height: even(960 / RATIO) }); await new Promise((r) => setTimeout(r, 300)); warmed = await page.evaluate(([x, p]) => window.__film.warm(x, p), [j.shot, { w: 960, h: even(960 / RATIO) }]); }
    const now = page.viewportSize(); if (now.width !== j.w || now.height !== j.h) { await page.setViewportSize({ width: j.w, height: j.h }); await new Promise((r) => setTimeout(r, 400)); }
    if (j.kind === 'cost') return page.evaluate(([x, p]) => window.__film.cost(x, p), [j.shot, { w: j.w, h: j.h }]);
    const url = `${BASE}/picture?x=1`, id = j.shot.id;
    if (j.kind === 'sheet') {
      const got = []; sink = async (i, b) => { got[i] = await sharp(rgb(b, j.w, j.h), { raw: { width: j.w, height: j.h, channels: 3 } }).png().toBuffer(); };
      const r = await page.evaluate(([s, p]) => window.__film.sheet(s, p), [j.shot, { w: j.w, h: j.h, n: j.n, soft: j.soft, at: j.at, url }]); sink = null;
      if (j.single) for (const [i, g] of got.entries()) await sharp(g).jpeg({ quality: 93 }).toFile(path.join(j.out, `${id}_${String(i).padStart(2, '0')}.jpg`));
      const cols = got.length > 1 ? 2 : 1, rows = Math.ceil(got.length / cols), file = path.join(j.out, `${id}_sheet.jpg`);
      await sharp({ create: { width: cols * j.w + (cols - 1) * 8, height: rows * j.h + (rows - 1) * 8, channels: 3, background: '#111' } }).composite(got.map((input, i) => ({ input, left: (i % cols) * (j.w + 8), top: Math.floor(i / cols) * (j.h + 8) }))).jpeg({ quality: 88 }).toFile(file);
      return { file, ...r };
    }
    const fine = j.kind === 'render', file = path.join(j.out, `${id}.${fine ? 'mkv' : 'mp4'}`), part = file.replace(/\.(\w+)$/, '.part.$1');
    const ff = spawn('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'x2bgr10le', '-s', `${j.w}x${j.h}`, '-r', String(j.fps), '-i', '-', '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
      ...(fine ? ['-c:v', 'libx264', '-preset', 'ultrafast', '-qp', '9', '-pix_fmt', 'yuv444p10le'] : ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart']), part], { windowsHide: true, stdio: ['pipe', 'ignore', 'pipe'] });
    let said = ''; ff.stderr.on('data', (d) => { said += d; }); const done = new Promise((r) => ff.on('close', r)); ff.stdin.on('error', () => {}); try { os.setPriority(ff.pid, os.constants.priority.PRIORITY_BELOW_NORMAL); } catch { /* as it is */ }
    let at = 0; const t0 = Date.now(); sink = async (i, b) => { if (i !== at) throw new Error(`picture ${i} came, ${at} was due`); at++; if (!ff.stdin.write(b)) await new Promise((r) => { ff.stdin.once('drain', r); setTimeout(r, 30000); }); if (at % 60 === 0) say(`${id}: ${at} pictures, ${((Date.now() - t0) / at).toFixed(0)} ms each`); };
    let r; try { r = await page.evaluate(([s, p]) => window.__film.film(s, p), [j.shot, { w: j.w, h: j.h, fps: j.fps, subs: j.subs, shutter: j.shutter, from: j.from, to: j.to, url, warm: warmed === null }]); } finally { sink = null; ff.stdin.end(); } const code = await done; if (code) throw new Error(`ffmpeg ${code}: ${said.slice(-400)}`); fs.renameSync(part, file); return { file, MB: +(fs.statSync(file).size / 1e6).toFixed(1), ...r };
  }
  const server = http.createServer((q, a) => {
    const head = { 'access-control-allow-origin': URL_BASE, 'access-control-allow-headers': 'content-type', 'access-control-allow-private-network': 'true' };
    if (q.method === 'OPTIONS') { a.writeHead(204, head); a.end(); return; } const parts = []; q.on('data', (d) => parts.push(d)); q.on('end', async () => {
      const u = new URL(q.url, BASE), body = Buffer.concat(parts);
      if (u.pathname === '/picture') { try { const b = body.byteOffset % 4 ? Buffer.from(body) : body; await sink(+u.searchParams.get('i'), b); a.writeHead(200, head); a.end('ok'); } catch (e) { say('picture', e.message); a.writeHead(500, head); a.end(e.message); } return; }
      if (u.pathname === '/stop') { a.end('ok'); say('stopped'); await ctx.close().catch(() => {}); pid = 0; process.exit(0); }
      if (u.pathname === '/queue') { a.end(String(waiting)); return; }
      if (u.pathname !== '/order') { a.writeHead(404); a.end(); return; }
      const j = JSON.parse(body), t0 = Date.now(); if (j.kind === 'look') { let r; try { r = await work({ ...j, kind: 'eval' }); } catch (e) { r = { error: e.message }; } a.end(JSON.stringify(r)); return; } waiting++; busy = busy.then(async () => { say(`${j.kind} ${j.shot?.id ?? ''} ${j.w ?? ''}`); let r; try { r = await work(j); } catch (e) { r = { error: String(e.message ?? e).slice(0, 900) }; } r = { ...r, seconds: +((Date.now() - t0) / 1000).toFixed(1) }; say(`${j.kind} ${j.shot?.id ?? ''} ${r.error ? `FAILED ${r.error}` : 'done'} ${r.seconds} s`); waiting--; a.writeHead(200, { 'content-type': 'application/json' }); a.end(JSON.stringify(r)); });
    });
  });
  server.requestTimeout = 0; server.headersTimeout = 0; server.timeout = 0; server.keepAliveTimeout = 0;
  server.listen(PORT, '127.0.0.1', () => say(`waiting for shots on ${PORT}`));
}
