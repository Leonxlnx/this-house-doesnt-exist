// How long the start takes, as the browser of a visitor has it: one table for a first visit (nothing kept, every shader new to the driver) and a second one.
//
//   node tools/start_time.mjs                          both, about a minute and a half (less the faster the start is)
//   node tools/start_time.mjs --only second            one of them (first | second)
//   node tools/start_time.mjs --params "try=quick"     added to the address. Several to compare, one after the other in one browser: --params "no=quick;try=quick"
//   node tools/start_time.mjs --after 30               seconds that are watched once somebody can walk (30 at the second visit, 12 at the first)
//   node tools/start_time.mjs --shot build/t/me/a      pictures of the first moment of walking and of the end: a_second_0.jpg, a_second_1.jpg
//   node tools/start_time.mjs --newest                 the program of the sources as they are this second (single modules when the finished one is older), as other tests get it. Without it: the finished program, as every visitor gets it
//   node tools/start_time.mjs --walk                   somebody walks and looks round meanwhile (W and the mouse), without it he stands
//
// It goes through the queue of tools/shot.mjs. No list of requests and no profiler are switched on: both cost more than what is measured. Requests and bytes come from the page's own list.
// "first picture out of: small files" = node app/first.mjs has not been run since node app/instant.mjs (it does it by itself).
// The wall clock lies while others work: "arithmetic" is a fixed piece of work, 5.7 to 6 ms on the free machine. Compare page thread, requests, bytes, programs; compare times only within one run.
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const SELF = fileURLToPath(import.meta.url), ROOT = path.resolve(path.dirname(SELF), '..'), BASE = 'http://localhost:5190';

/** In the page before anything else: shaders nobody has seen (first visit), long tasks, long pictures with the scripts in them. */
function watch(salt) {
  try { Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true }); } catch { /* then three.js reads the log of every shader as in a test: 1.4 to 1.7 s of the page thread before the change that no visitor has (28 Dec) */ }
  try { performance.setResourceTimingBufferSize(6000); } catch { /* then 250 of them */ }
  const T = (window.__watch = { tasks: [], frames: [], links: 0, gaps: [], last: 0, from: 0 });
  for (const type of ['longtask', 'long-animation-frame']) try { new PerformanceObserver((l) => { for (const e of l.getEntries()) (type === 'longtask' ? T.tasks : T.frames).push(type === 'longtask' ? [Math.round(e.startTime), Math.round(e.duration)] : { at: Math.round(e.startTime), ms: Math.round(e.duration), scripts: (e.scripts ?? []).map((s) => ({ ms: Math.round(s.duration), who: `${s.sourceFunctionName || s.invoker || '?'} ${(s.sourceURL ?? '').split('/').slice(-2).join('/').split('?')[0]}:${s.sourceCharPosition ?? ''}` })).sort((a, b) => b.ms - a.ms).slice(0, 3) }); }).observe({ type, buffered: true }); } catch { /* not in this browser */ }
  const tick = (t) => { if (T.last) T.gaps.push(t, t - T.last); T.last = t; requestAnimationFrame(tick); }; requestAnimationFrame(tick);
  const P = WebGL2RenderingContext.prototype, L = P.linkProgram; P.linkProgram = function (p) { T.links++; return L.call(this, p); };
  if (!/a=cold/.test(location.search)) return; const S = P.shaderSource; P.shaderSource = function (s, t) { return S.call(this, s, t.replace(/(#version[^\n]*\n)?/, (x) => `${x}#define SALT_${salt} 1\n`) + `\nfloat salt_${salt}(float x) { return x * ${Math.random()}; }\n`); };
}
const read = () => {
  const h = window.__house, b = { ...(h?.boot ?? {}) }, R = performance.getEntriesByType('resource'), mark = (n) => performance.getEntriesByName(`house:${n}`)[0]?.startTime, at = b.walking ?? mark('walking') ?? b.picture ?? null; for (const n of ['script', 'files', 'instant', 'first']) if (mark(n) && !b[n]) b[n] = Math.round(mark(n)); b.program = window.__start?.program ? 1 : 0; b.finished = Math.max(window.__finished ?? 0, window.__first?.hands?.log.rooms ?? 0); window.__finished = b.finished;
  const upTo = (t) => { const l = R.filter((r) => r.startTime < t); return { n: l.length, net: l.filter((r) => r.transferSize > 0).length, mb: +(l.reduce((s, r) => s + (r.encodedBodySize || 0), 0) / 1e6).toFixed(1), mbNet: +(l.reduce((s, r) => s + (r.transferSize || 0), 0) / 1e6).toFixed(1) }; };
  return { b, at, load: !!document.getElementById('load') && !document.getElementById('load').classList.contains('done'), before: at ? upTo(at) : null, all: upTo(1e12), programs: h?.sys?.renderer?.info?.programs?.length ?? null, links: window.__watch?.links, rooms: [...(h?.sys?.world?.rooms?.values?.() ?? [])].filter((x) => x.loaded).length, now: Math.round(performance.now()), errors: (h?.errors ?? window.__bootErrors ?? []).map?.((e) => `${e.where ?? ''} ${String(e.message ?? e).slice(0, 160)}`).slice(0, 6) ?? [] };
};

export default async ({ page, log, sleep, args, save }) => {
  await page.unrouteAll({ behavior: 'ignoreErrors' }).catch(() => {});      // a route switches the cache of the browser off
  const ctx = page.context(), cdp = await ctx.newCDPSession(page), top = await ctx.browser().newBrowserCDPSession(); let quiet = false;
  try { const impl = page._connection.toImpl(page), d = impl.delegate ?? impl._delegate; await d._mainFrameSession._client.send('Network.disable'); quiet = true; } catch { /* then with the list of requests */ }
  await cdp.send('Performance.enable', { timeDomain: 'threadTicks' }); await page.addInitScript(watch, Date.now().toString(36)); await page.setViewportSize({ width: 1920, height: 1080 });
  if (!args.newest) await cdp.send('Emulation.setUserAgentOverride', { userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36' });      // the server gives a test browser the pack of modules as soon as somebody has saved (app/start.mjs): four tables of 28 Dec 02:16 measured that and not what a visitor has
  const metrics = async () => Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map((x) => [x.name, x.value])), since = (m, m0, k) => m[k] - (m[k] >= m0[k] ? m0[k] : 0);
  const gpu = async () => (await top.send('SystemInfo.getProcessInfo')).processInfo.filter((p) => /GPU/i.test(p.type)).reduce((s, p) => s + p.cpuTime, 0);
  const busy = () => page.evaluate(() => { let best = 1e9; for (let r = 0; r < 5; r++) { const t0 = performance.now(); let a = 1.1; for (let i = 0; i < 3e6; i++) a = a * 1.0000001 + 1e-9; window.__a = a; best = Math.min(best, performance.now() - t0); } return +best.toFixed(1); });
  const empty = async () => { await page.goto(`${BASE}/build/start/none.txt`, { waitUntil: 'commit' }).catch(() => {}); await sleep(1200); };
  const said = []; page.on('console', (m) => { if (/error|warning/.test(m.type()) && !/Failed to load|X4122|X3595|gradient/.test(m.text())) said.push(m.text().slice(0, 300)); }); page.on('pageerror', (e) => said.push(String(e.stack ?? e).slice(0, 400)));
  const kinds = args.only ? [args.only] : ['first', 'second'], cols = [];
  if (kinds.includes('second') && !kinds.includes('first') && !args.nowarm) { await page.goto(`${BASE}/?${String(args.query ?? '').split(';')[0]}`, { waitUntil: 'commit' }); for (let i = 0; i < 60 && !(await page.evaluate(() => !!(window.__house?.boot?.picture)).catch(() => false)); i++) await sleep(1000); await sleep(3000); }      // somebody has been here before
  for (const q of String(args.query ?? '').split(';')) for (const kind of kinds) {
    await empty(); const a0 = await busy(); if (kind === 'first') { await page.evaluate(() => { try { localStorage.clear(); } catch { /* none */ } }); await cdp.send('Network.clearBrowserCache').catch((e) => log('cache not cleared', e.message)); await cdp.send('Storage.clearDataForOrigin', { origin: BASE, storageTypes: 'cache_storage,service_workers,indexeddb' }).catch(() => {}); }
    said.length = 0; const m0 = await metrics(), g0 = await gpu(), t0 = Date.now(); await page.goto(`${BASE}/?${[q, kind === 'first' ? 'a=cold' : 'a=warm'].filter(Boolean).join('&')}`, { waitUntil: 'commit', timeout: 60000 });
    let r = null; while (Date.now() - t0 < 90000) { r = await page.evaluate(read).catch(() => null); if (r?.at) break; await sleep(150); }
    const wall = Date.now() - t0, m1 = await metrics(), g1 = await gpu(), shot = async (n) => { if (args.pictures) await save(`${args.pictures}_${kind}_${n}.jpg`).catch((e) => log(e.message)); }; await shot(0);
    const after = +(args.after ?? (kind === 'first' ? 12 : 30)) * 1000, from = r?.at ?? 0, stop = Date.now() + after;
    if (args.walk) {          // forwards, back again, looking to both sides: as with the real keys and the caught mouse
      for (let i = 0; Date.now() < stop; i++) { await page.evaluate((i) => { const n = window.__first?.input ?? window.__house?.sys?.input; if (!n) return; n.fake(i % 40 < 20 ? 'KeyW' : 'KeyS', true); n.fake(i % 40 < 20 ? 'KeyS' : 'KeyW', false); const was = n.locked; n.locked = true; for (let k = 0; k < 6; k++) dispatchEvent(new PointerEvent('pointermove', { movementX: 9 * Math.sin(i / 7), movementY: 2 * Math.cos(i / 9) })); n.locked = was; }, i).catch(() => {}); await sleep(100); }
      await page.evaluate(() => { const n = window.__first?.input ?? window.__house?.sys?.input; n?.fake('KeyW', false); n?.fake('KeyS', false); }).catch(() => {});
    } else await sleep(after);
    const m2 = await metrics(), g2 = await gpu(), e = await page.evaluate(read), w = await page.evaluate((from) => { const W = window.__watch, g = []; for (let i = 0; i < W.gaps.length; i += 2) if (W.gaps[i] > from + 50) g.push(W.gaps[i + 1]); g.sort((a, b) => a - b); return { tasks: W.tasks.filter((t) => t[0] + t[1] > from).sort((a, b) => b[1] - a[1]).slice(0, 8), before: W.tasks.filter((t) => t[0] < from).sort((a, b) => b[1] - a[1]).slice(0, 6), frames: W.frames.filter((f) => f.at + f.ms > from).sort((a, b) => b.ms - a.ms).slice(0, 8), n: g.length, mid: g[g.length >> 1], p95: g[Math.floor(g.length * 0.95)], max: g[g.length - 1], over33: g.filter((x) => x > 34).length, over50: g.filter((x) => x > 51).length }; }, from); await shot(1);
    cols.push({ name: `${kind}${q ? ` ${q}` : ''}`, r, e, w, wall, a: `${a0} / ${await busy()}`, cpu: since(m1, m0, 'ThreadTime'), script: since(m1, m0, 'ScriptDuration'), cpu2: m2.ThreadTime - m1.ThreadTime, gpu: g1 - g0, gpu2: g2 - g1, after, said: [...new Set(said)].slice(0, r?.at ? 3 : 8) });
  }
  // ---- the table
  const W = 15, cell = (x) => String(x ?? '-').padStart(W), row = (n, f) => log(n.padEnd(38) + cols.map((c) => { try { return cell(f(c)); } catch { return cell('-'); } }).join('')), keys = []; for (const c of cols) for (const k of Object.keys(c.e.b)) if (!keys.includes(k)) keys.push(k); keys.sort((a, b) => Math.max(...cols.map((c) => c.e.b[a] ?? 0)) - Math.max(...cols.map((c) => c.e.b[b] ?? 0)));
  log(''); row(`requests listed by the driver: ${quiet ? 'no' : 'YES'}`, (c) => c.name.slice(-W + 1)); row('arithmetic before / after, ms', (c) => c.a); row('what the server gave', (c) => (c.e.b.program ? 'program' : 'modules')); row('first picture out of', (c) => (c.e.b.finished ? 'finished file' : 'small files')); log('-- marks, ms since the page was opened'); for (const k of keys) if (k !== 'program' && k !== 'finished') row(k, (c) => c.e.b[k]);
  log('-- until somebody can walk'); row('WALKING', (c) => c.r.at && Math.round(c.r.at)); row('page thread, s', (c) => c.cpu.toFixed(2)); row('  of it script, s', (c) => c.script.toFixed(2)); row('card process, s', (c) => c.gpu.toFixed(1)); row('requests (of them to the server)', (c) => `${c.r.before.n} (${c.r.before.net})`); row('MB (of them from the server)', (c) => `${c.r.before.mb} (${c.r.before.mbNet})`); row('programs linked', (c) => c.r.links); row('rooms', (c) => c.r.rooms);
  log('-- the time after it'); row('seconds watched', (c) => c.after / 1000); row('page thread, s', (c) => c.cpu2.toFixed(2)); row('card process, s', (c) => c.gpu2.toFixed(1)); row('requests, MB', (c) => `${c.e.all.n}, ${c.e.all.mb}`); row('programs linked', (c) => c.e.links); row('rooms', (c) => c.e.rooms); row('pictures', (c) => c.w.n); row('ms per picture: middle, 95 of 100', (c) => `${c.w.mid?.toFixed(0)}, ${c.w.p95?.toFixed(0)}`); row('longest, over 33, over 50 ms', (c) => `${c.w.max?.toFixed(0)}, ${c.w.over33}, ${c.w.over50}`);
  for (const c of cols) { log(`== ${c.name}: longest tasks before walking (at, ms): ${c.w.before.map((t) => t.join(' ')).join(' | ') || 'none above 50'}`); log(`   longest tasks after it: ${c.w.tasks.map((t) => t.join(' ')).join(' | ') || 'none above 50'}`); for (const f of c.w.frames.slice(0, 6)) log(`   ${String(f.at).padStart(7)} ${String(f.ms).padStart(5)} ms  ${f.scripts.map((s) => `${s.who} ${s.ms}`).join(' ; ')}`); if (c.e.errors.length) log(`   ERRORS ${c.e.errors.join(' || ')}`); if (!c.r?.at) log('   NOBODY COULD WALK within 90 s'); for (const x of c.said) log(`   said: ${x.replace(/\s+/g, ' ')}`); }
  await page.goto(`${BASE}/build/start/mini.html`).catch(() => {}); await sleep(300);
};

if (process.argv[1] && pathToFileURL(path.resolve(process.argv[1])).href === import.meta.url) {
  const o = {}; for (let i = 2; i < process.argv.length; i++) { const k = process.argv[i].replace(/^--/, ''); if (k === 'walk' || k === 'nowarm' || k === 'newest') o[k] = '1'; else o[k] = process.argv[++i]; }
  const pass = ['--query', o.params ?? '', ...(o.only ? ['--only', o.only] : []), ...(o.after ? ['--after', o.after] : []), ...(o.walk ? ['--walk', '1'] : []), ...(o.nowarm ? ['--nowarm', '1'] : []), ...(o.newest ? ['--newest', '1'] : []), ...(o.shot ? ['--pictures', o.shot] : [])];
  const r = spawnSync(process.execPath, [path.join(ROOT, 'tools/shot.mjs'), '--page', '/build/start/mini.html', '--script', SELF, '--res', '1920x1080', '--timeout', o.timeout ?? '230', '--no-image', ...pass], { stdio: ['ignore', 'pipe', 'pipe'], encoding: 'utf8', windowsHide: true, maxBuffer: 1 << 26 });
  process.stdout.write((r.stdout + r.stderr).split('\n').filter((l) => !/^\[(stats|script)\]|^\[page\]/.test(l)).join('\n')); process.exitCode = r.status ?? 1;
}
