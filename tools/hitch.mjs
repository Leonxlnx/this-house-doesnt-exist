// Walks through the house from the first picture on, as somebody does who has just opened it, and prints every picture that came too late with what the page was doing.
//
//   node tools/hitch.mjs                      second visit (cache and shaders are there), about 90 s of walking
//   node tools/hitch.mjs --query "no=budget"  something added to the address; two addresses, one after the other in one browser: --query "no=budget;a=1"
//   node tools/hitch.mjs --cold 1             first visit: nothing in the cache, shaders no driver has seen
//   node tools/hitch.mjs --legs foyer,living  only these pieces of the way (foyer living kitchen stairs bedroom down garden)
//   node tools/hitch.mjs --late 60            begins to walk 60 s after the first picture: the house is complete then
//   --start 30  from the first step on (with ?try=quick: in the small house), for so many seconds, without a walk      --still build/t/x.jpg   the picture at the end
//   --cpu 0   without the processor time (a trace of the browser)      --by wall | cpu   order of the long pictures; without it: cpu when others were at work
//   --over 33   ms from which a picture is listed      --lines 25   so many of them      --save build/t/x.json   everything as a file      --res 1920x1080      --profile 0   without the profiler      --heap 1   who makes garbage: KB per picture and function (also what was collected in the meantime)
//
// How to read it: "arithmetic" is a fixed piece of work, 5.7 to 6 ms on the free machine: with 8 or more others were at work and only the counts can be trusted.
// PROCESSOR TIME is what counts on a full machine: ms that the page thread and the thread of the card (CrGpuMain) really worked for a picture; waiting for other programs is not in it. A free machine cannot be faster than the larger of the two
// (what the chip itself needs is not in it). Others still make the processor slower (its clock, shared cores, shared memory): twice a second a small fixed piece of arithmetic is done in the page and its processor time measured,
// "AS ON THE FREE MACHINE" is divided by how much slower that was. Memory that others keep busy is not in it, so the truth is a little better. The profiler costs too: --profile 0 for the numbers, with it for the reasons.
// Per picture: ms since the picture before; idle = the page had nothing to do and waited for the card, the browser or a processor; native = work of the browser itself (drawing calls, waiting inside WebGL);
// gc = garbage collection; card = bytes sent and calls that made programs; then the way down to the function that took the time (inclusive ms).
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), MINI = 'build/t/fast_start/mini.html';
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (process.argv.includes('--help')) { console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\nimport')[0].replace(/^\/\/ ?/gm, '')); process.exit(0); }
  if (!fs.existsSync(path.join(ROOT, MINI))) throw new Error(`${MINI} is missing: a page with window.__house = { ready: Promise.resolve(), ... }`);
  const a = process.argv.slice(2), has = (k) => a.includes(`--${k}`); if (!has('res')) a.push('--res', '1920x1080'); if (!has('timeout')) a.push('--timeout', '240');
  const c = spawn(process.execPath, [path.join(ROOT, 'tools/shot.mjs'), '--page', `/${MINI}`, '--script', fileURLToPath(import.meta.url), '--ui', ...a], { stdio: 'inherit', windowsHide: true }); c.on('exit', (x) => process.exit(x ?? 1));
}

// ---------------------------------------------------------------- the way (Blender axes, metres). [x, y] walks there, turn: degrees at degrees per second, look: a point, use: an id, key: a key held for ms, wait: ms
const LEGS = {
  foyer: [{ wait: 300 }, { turn: 70, rate: 220 }, { turn: -140, rate: 260 }, { turn: 70, rate: 220 }, [6.2, 4.0], [6.6, 5.6]],
  living: [[8.8, 6.1], [11.2, 6.1], { turn: 360, rate: 170 }, { wait: 500 }],
  kitchen: [[9.6, 6.0], [5.4, 5.9], [4.9, 6.9], { look: [2.2, 5.2, 1.1] }, { use: 'fridge', part: 'door_l' }, { wait: 700 }, { use: 'fridge', part: 'door_r' }, { wait: 900 }, { turn: 160, rate: 200 }, [4.8, 8.6], { take: 1 }, { wait: 700 }, { turn: 120, rate: 200 }, { key: 'KeyO', ms: 350 }, { wait: 900 }],
  stairs: [[5.0, 6.2], [6.6, 5.7], [7.58, 5.3], [7.58, 4.4], [7.58, 1.5], [8.75, 1.45], [8.8, 4.0], [8.7, 5.6], { turn: 200, rate: 180 }],
  bedroom: [[6.6, 5.65], { use: 'door_primary_leaf' }, [5.2, 5.6], { wait: 600 }, [5.13, 7.2], [4.4, 7.4], { turn: 360, rate: 170 }, { wait: 400 }],
  down: [[5.13, 7.2], [5.15, 5.7], [8.6, 5.6], [8.8, 4.3], [8.75, 1.5], [7.58, 1.45], [7.58, 4.5], [7.4, 5.7]],
  garden: [[6.1, 6.6], [6.0, 10.6], [7.3, 11.1], { use: 'door_patio_leaf' }, { wait: 900 }, [7.7, 12.6], [6.8, 15.5], { turn: 360, rate: 150 }, [4.0, 18.0], { turn: 180, rate: 200 }, { wait: 400 }],
};

// ================================================================ in the page
/** Before anything of the page runs: counts what goes to the card and writes down when every picture began. */
function watch(cold, start) {
  const N = 20000, F = (window.__hitch = { n: 0, at: new Float64Array(N), up: new Float32Array(N), upms: new Float32Array(N), made: new Uint16Array(N), madems: new Float32Array(N), ask: new Float32Array(N), draws: new Uint16Array(N), leg: new Int8Array(N).fill(-1), slow: [], legs: [], on: false, stuck: [], from: {} });
  /** Who sent it: the functions above the call, without those of three.js and of this tool. */
  const who = () => { const l = (new Error().stack ?? '').split('\n').slice(3).map((x) => /at (?:async )?(?:Object\.|new )?([\w.$<>* ]+?) (?:\[as \w+\] )?\((.*)\)/.exec(x)).filter((m) => m && !/three\.(module|core)/.test(m[2])).map((m) => m[1]).filter((n) => !/^(P\.|gl\.bufferData)/.test(n)); return l.slice(0, 5).join(' < '); }; Error.stackTraceLimit = 40;
  try { Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true }); } catch { /* then the shaders are read as in a test: getProgramInfoLog */ }      // the page as a visitor has it: a driven browser reads the log of every shader, 300 ms each
  const P = WebGL2RenderingContext.prototype, now = () => performance.now();
  /** A part of a large field (sendMarks of wear.js) is handed over as the whole array: what counts is its width, height and depth. */
  const CH = { 6408: 4, 6407: 3, 33319: 2, 6403: 1 }, BY = { 5121: 1, 5131: 2, 5126: 4 }, most = (k, a) => (k === 'texSubImage3D' && a.length > 10 ? a[5] * a[6] * a[7] * CH[a[8]] * BY[a[9]] : k === 'texSubImage2D' && a.length > 8 ? a[4] * a[5] * CH[a[6]] * BY[a[7]] : 0) || Infinity;
  const size = (a) => { let n = 0; for (let i = a.length - 1; i >= 0; i--) { const x = a[i]; if (x && x.byteLength !== undefined) { n = x.byteLength; const len = a[i + 2]; if (ArrayBuffer.isView(x) && typeof len === 'number' && len > 0 && a.length - i === 3) n = len * x.BYTES_PER_ELEMENT; break; } if (x && x.width && x.height) { n = x.width * x.height * 4; break; } } return n; };
  /** The thing this geometry belongs to: the scene is gone through once whenever an unknown large one comes. */
  const known = new WeakMap(); let walked = -1e9; const owner = (x) => {
    if (!x) return ''; const o = known.get(x.buffer); if (o) return o; const s = window.__house?.sys?.scene; if (s && now() - walked > 8000) { walked = now(); s.traverse((m) => { const g = m.geometry; if (!g || g.hitchSeen) return; g.hitchSeen = true; const n = `${m.isBatchedMesh ? 'batch ' : ''}${(m.name || m.userData?.name || m.type).replace(/[|{].*$/, '').slice(0, 24)}`; for (const q of [g.index, ...Object.values(g.attributes)]) { const d = q?.data ?? q; if (d?.array) known.set(d.array.buffer, n); } }); } return known.get(x.buffer) ?? '?';
  };
  const wrap = (names, book) => { for (const k of names) { const old = P[k]; if (!old) continue; P[k] = function (...a) { const t = now(), r = old.apply(this, a), d = now() - t; book(F.n, d, k, a); return r; }; } };
  const note = (k, d, more) => { if (F.on && d > 2.5 && F.slow.length < 4000) F.slow.push([F.n, k, +d.toFixed(1), more]); };
  wrap(['texImage2D', 'texSubImage2D', 'texImage3D', 'texSubImage3D', 'compressedTexImage2D', 'compressedTexSubImage2D', 'compressedTexImage3D', 'compressedTexSubImage3D', 'bufferData', 'bufferSubData', 'texStorage2D', 'texStorage3D', 'generateMipmap', 'deleteTexture', 'deleteBuffer'], (i, d, k, a) => { const n = /^(tex(Sub)?Image|compressed|buffer)/.test(k) ? Math.min(size(a), most(k, a)) : 0; F.up[i] += n; F.upms[i] += d; note(k, d, `${(n / 1024).toFixed(0)} KB`); if (F.on && n > 65536) { const x = a.find((v) => ArrayBuffer.isView(v)), w = `${/Tex|tex/.test(k) ? `texture${n > 200000 ? ` ${a.filter((v) => typeof v === 'number').slice(2, 8).join(' ')}` : ''}` : `buffer ${n > 262144 ? owner(x) : ''}`}: ${who()}`, o = (F.from[w] ??= [0, 0, 0, 0]); o[0]++; o[1] += n; o[2] += d; o[3] = Math.max(o[3], n); } });
  wrap(['compileShader', 'linkProgram'], (i, d, k) => { if (k === 'linkProgram') F.made[i]++; F.madems[i] += d; note(k, d, ''); });
  wrap(['getProgramParameter', 'getShaderParameter', 'getProgramInfoLog', 'getShaderInfoLog', 'getActiveUniform', 'getActiveAttrib', 'getUniformLocation', 'getAttribLocation', 'readPixels', 'getBufferSubData', 'clientWaitSync', 'finish', 'getError', 'getUniformBlockIndex', 'checkFramebufferStatus', 'flush', 'fenceSync', 'getSyncParameter', 'copyBufferSubData'], (i, d, k) => { F.ask[i] += d; note(k, d, ''); });
  for (const k of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced']) { const old = P[k]; P[k] = function (a, b, c, d, e) { F.draws[F.n]++; return old.call(this, a, b, c, d, e); }; }
  if (cold) { const S = P.shaderSource; P.shaderSource = function (s, t) { return S.call(this, s, t.replace(/(#version[^\n]*\n)?/, (x) => `${x}#define SALT_${cold} 1\n`) + `\nfloat salt_${cold}(float x) { return x * ${Math.random()}; }\n`); }; }
  if (start) { F.on = true; F.legs.push('start'); }
  const beat = () => { requestAnimationFrame(beat); if (F.n < N - 1) { F.n++; F.at[F.n] = now(); F.leg[F.n] = F.on ? F.legs.length - 1 : -1; } F.drive?.(); }; requestAnimationFrame(beat);
}
/** A visible piece of work at a known moment: ties the clock of the profiler to the clock of the page. */
function __clockmark() { const t = performance.now(); performance.mark('hitch-zero'); let a = 1; while (performance.now() - t < 6) a = Math.sqrt(a + 1.1); window.__clockless = a; const sum = (n) => { let b = 1.1; for (let i = 0; i < n; i++) b = b * 1.0000001 + 1e-9; window.__clockless = b; }; for (let i = 0; i < 3; i++) sum(2e6); clearInterval(window.__sums); window.__sums = setInterval(() => { performance.mark('hitch-a'); sum(3e5); performance.mark('hitch-b'); }, 500); return t; }
/** The walk. Resolves at the end of the way. */
function walk({ legs, names, limit }) {
  const F = window.__hitch, house = window.__house, sys = house.sys, p = sys.player, T = sys.THREE, D = 180 / Math.PI, key = (code, on) => window.dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code, key: code, bubbles: true })), all = names.flatMap((n) => [{ leg: n }, ...legs[n]]);
  let i = 0, step = null, begun = 0, held = false, best = 1e9, bestAt = 0, last = performance.now(), turned = 0, used = null; const t0 = last; F.on = true;
  const w = (on) => { if (on !== held) { held = on; key('KeyW', on); } }, wrapA = (a) => Math.atan2(Math.sin(a), Math.cos(a)), aim = (x, z, dt, rate) => { const d = wrapA(Math.atan2(-(x - p.position.x), -(z - p.position.z)) - p.yaw), m = (rate / D) * dt; p.yaw += Math.max(-m, Math.min(m, d)); return Math.abs(d); };
  /** A thing by its id, or a part of it by the letters its name has in it. */
  const node = (q, part) => { const n = sys.find(q) ?? sys.world.find?.(q) ?? null; if (!n || !part) return n; let out = null; n.traverse((c) => { if (!out && `${c.userData.name ?? c.name}`.includes(part) && (sys.physics?.jointOf?.(c) ?? sys.hs(c)?.joint)) out = c; }); return out; };
  return new Promise((ok) => {
    const end = () => { w(false); F.drive = null; F.on = false; ok({ seconds: +((performance.now() - t0) / 1000).toFixed(1), legs: F.legs, stuck: F.stuck, taken: used }); };
    F.drive = () => {
      const now = performance.now(), dt = Math.min(0.1, (now - last) / 1000); last = now; if (now - t0 > limit) { F.stuck.push('time was up'); return end(); }
      if (!step) { if (i >= all.length) return end(); step = all[i++]; begun = now; best = 1e9; bestAt = now; turned = 0; if (step.leg) { F.legs.push(step.leg); step = null; return undefined; } }
      if (Array.isArray(step)) {
        const x = step[0], z = -step[1], d = Math.hypot(x - p.position.x, z - p.position.z), off = aim(x, z, dt, 260); w(off < 0.9); if (d < best - 0.05) { best = d; bestAt = now; }
        if (d < 0.35) { const n = all[i]; if (!Array.isArray(n)) w(false); step = null; } else if (now - bestAt > 1600) { F.stuck.push(`${F.legs.at(-1)} ${step} from ${p.position.x.toFixed(1)},${(-p.position.z).toFixed(1)},${p.position.y.toFixed(1)}`); const y = p.position.y > 2.4 || F.legs.at(-1) === 'bedroom' ? 3.42 : step[1] > 12 ? 0.1 : 0.02; p.teleport(new T.Vector3(x, y, z), p.yaw, p.pitch); step = null; }
      } else if (step.turn) { w(false); const m = Math.min(Math.abs(step.turn) - turned, step.rate * dt); turned += m; p.yaw += Math.sign(step.turn) * m / D; if (turned >= Math.abs(step.turn) - 1e-3) step = null; }
      else if (step.look) { w(false); if (aim(step.look[0], -step.look[1], dt, 200) < 0.05 || now - begun > 1500) step = null; }
      else if (step.use) { w(false); const n = node(step.use, step.part); if (!n && now - begun < 5000) return undefined; if (now - begun > 300) F.stuck.push(`${step.use} came ${((now - begun) / 1000).toFixed(1)} s after one stood before it`); try { if (!n) F.stuck.push(`${step.use}${step.part ? `/${step.part}` : ''} is not there`); else house.use(step.part ? n : step.use)?.catch?.((e) => F.stuck.push(`${step?.use}: ${e.message}`)); } catch (e) { F.stuck.push(`${step.use}: ${e.message}`); } step = null; }
      else if (step.take) { let b = null, bd = 2.2; for (const r of sys.world.rooms.values()) if (r.loaded) for (const e of r.entities) if (e.hs?.prop && e.hs.mass < 1.2 && e.node.visible) { const v = e.node.getWorldPosition(new T.Vector3()), d = v.distanceTo(p.eye); if (v.y > 0.7 && d < bd) { b = e; bd = d; } } if (b) { used = b.id; p.look(b.node.getWorldPosition(new T.Vector3())); house.use(b.id)?.catch?.(() => {}); } else F.stuck.push('nothing to take'); step = null; }
      else if (step.key) { if (!step.down) { step.down = true; key(step.key, true); } if (now - begun > step.ms) { key(step.key, false); step = null; } }
      else if (now - begun > (step.wait ?? 0)) step = null;
      return undefined;
    };
  });
}

// ================================================================ in node
const at = (a, k) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.min(s.length - 1, Math.floor(s.length * k))] : 0; }, f1 = (x) => (+x).toFixed(1);

/** Samples of the profiler per picture, as a tree of inclusive times. */
function readProfile(prof, clock) {
  const nodes = new Map(prof.nodes.map((n) => [n.id, n])), up = new Map(); for (const n of prof.nodes) for (const c of n.children ?? []) up.set(c, n.id);
  const name = (n) => { const c = n.callFrame, f = c.url.split('?')[0].split('/').slice(-2).join('/').replace(/^(src|deps)\//, ''); return `${c.functionName || '(nameless)'}${c.url ? ` ${f}:${c.lineNumber + 1}` : ''}`; };
  const names = new Map(prof.nodes.map((n) => [n.id, name(n)])), chain = new Map(), chainOf = (id) => { let c = chain.get(id); if (!c) { c = []; for (let k = id; k !== undefined; k = up.get(k)) c.push(k); c.reverse(); chain.set(id, c); } return c; };
  let t = prof.startTime, mark = null; const when = new Float64Array(prof.samples.length); prof.samples.forEach((s, i) => { t += prof.timeDeltas[i]; when[i] = t; if (mark === null && nodes.get(s).callFrame.functionName === '__clockmark') mark = t; });
  const off = mark === null ? null : mark - clock * 1000;      // microseconds of the profiler at zero of the page
  return { off, when, prof, names, chainOf, nodes };
}
/** Modules that the page made out of text have no name (blob:): the file of app/src whose lines hold these functions. */
function realNames(prof) {
  const by = new Map(); for (const n of prof.nodes) { const c = n.callFrame; if (!/[0-9a-f]{8}-[0-9a-f]{4}-/.test(c.url) || !c.functionName) continue; let m = by.get(c.url); if (!m) by.set(c.url, (m = new Set())); m.add(`${c.functionName.split('.').pop()}|${c.lineNumber}`); } if (!by.size) return;
  const all = [], walk = (d) => { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, e.name); if (e.isDirectory()) walk(p); else if (e.name.endsWith('.js')) all.push([path.relative(path.join(ROOT, 'app/src'), p).replace(/\\/g, '/'), fs.readFileSync(p, 'utf8').split('\n')]); } }; walk(path.join(ROOT, 'app/src')); const name = new Map();
  for (const [u, set] of by) { const l = [...set].map((x) => x.split('|')).filter((x) => /^[\w$]+$/.test(x[0])); let best = null, top = 0; for (const [f, lines] of all) { let k = 0; for (const [fn, at] of l) if (lines[+at] === undefined) k -= 2; else if (lines[+at].includes(fn)) k++; if (k > top) { top = k; best = f; } } if (best) name.set(u, `${best}${top < l.length * 0.6 ? '?' : ''}`); }
  for (const n of prof.nodes) { const x = name.get(n.callFrame.url); if (x) n.callFrame.url = x; }
}
function piece(R, a, b, from) {
  const { when, prof, chainOf, names, nodes, off } = R; let i = from; while (i < when.length && (when[i] - off) / 1000 < a) i++; const inc = new Map(), kids = new Map(), root = prof.nodes[0].id; let idle = 0, native = 0, gc = 0; const flat = new Map();
  for (let k = i; k < when.length; k++) {
    const t1 = (when[k] - off) / 1000; if (t1 >= b) break; const d = Math.min(b, k + 1 < when.length ? (when[k + 1] - off) / 1000 : t1) - t1, id = prof.samples[k], fn = nodes.get(id).callFrame.functionName; if (d <= 0) continue;
    if (fn === '(idle)') idle += d; else if (fn === '(program)') native += d; else if (fn === '(garbage collector)') gc += d;
    if (/^\((idle|program|garbage)/.test(fn)) continue; const c = chainOf(id), seen = new Set(); for (let q = 0; q < c.length; q++) { inc.set(c[q], (inc.get(c[q]) ?? 0) + d); if (q) { let s = kids.get(c[q - 1]); if (!s) kids.set(c[q - 1], (s = new Set())); s.add(c[q]); } const n = names.get(c[q]); if (!seen.has(n)) { seen.add(n); flat.set(n, (flat.get(n) ?? 0) + d); } }
  }
  // the way down: as long as one child has most of it, and up to three branches where it divides
  const say = (id, ms, depth, out) => { const l = [...(kids.get(id) ?? [])].map((k) => [k, inc.get(k)]).sort((x, y) => y[1] - x[1]).filter((x) => x[1] >= Math.max(2.5, ms * 0.22)).slice(0, 3); if (!l.length || depth > 14) return out; if (l.length === 1) { const [k, v] = l[0]; out.push([names.get(k), v]); return say(k, v, depth + 1, out); } for (const [k, v] of l) { const o = say(k, v, depth + 1, [[names.get(k), v]]); out.push(o); } return out; };
  const text = (o) => o.map((x) => (Array.isArray(x[0]) ? `[${text(x)}]` : `${x[0].replace(/^(\S+) (\S+)$/, '$1 ($2)')} ${f1(x[1])}`)).reduce((s, x, k, a2) => { const next = s ? `${s} > ${x}` : x; return k > 9 && k < a2.length - 3 ? s : next; }, '');
  return { idle, native, gc, way: text(say(root, b - a, 0, [])), flat, i };
}

const SUM = 0.585;          // ms of the small piece of arithmetic (300,000 rounds) on the free machine
const TRACE = { transferMode: 'ReturnAsStream', traceConfig: { recordMode: 'recordUntilFull', traceBufferSizeInKb: 300000, includedCategories: ['devtools.timeline', 'disabled-by-default-devtools.timeline', 'blink.user_timing'] } };
/** Processor time of the tasks of the page thread and of the thread of the card: {page: [[from, to, ms]], card: [...], gc: [[at, ms, kind]]} on the clock of the page. */
async function readTrace(cdp) {
  const done = new Promise((r) => { cdp.once('Tracing.tracingComplete', r); }); await cdp.send('Tracing.end'); const { stream } = await done; const names = new Map(), tasks = new Map(), gc = []; const sums = []; let zero = null, main = null, from = null, tail = '', n = 0, bad = 0;
  const take = (e) => { n++; const k = `${e.pid}/${e.tid}`; if (e.ph === 'M') { if (e.name === 'thread_name') names.set(k, e.args?.name); return; } if (e.name === 'hitch-zero' && zero === null) { main = k; const d = e.args?.data; zero = d?.startTime === undefined ? null : (d.callTime ?? e.ts) - d.startTime * 1000; return; } if (e.name === 'hitch-a') { from = e.tts; return; } if (e.name === 'hitch-b') { if (from) sums.push((e.tts - from) / 1000); from = null; return; } if (e.ph !== 'X') return; if (e.name === 'RunTask') { if (e.tdur > 40) { let l = tasks.get(k); if (!l) tasks.set(k, (l = [])); l.push(e.ts, e.ts + e.dur, e.tdur / 1000); } } else if (e.name === 'MajorGC' || e.name === 'MinorGC') gc.push([k, e.ts, (e.tdur ?? e.dur) / 1000, e.name, ((e.args?.usedHeapSizeBefore ?? 0) - (e.args?.usedHeapSizeAfter ?? 0)) / 1048576]); };
  for (;;) { const c = await cdp.send('IO.read', { handle: stream, size: 4e6 }); tail += c.base64Encoded ? Buffer.from(c.data, 'base64').toString('utf8') : c.data; const i = c.eof ? tail.length : tail.lastIndexOf('},{"args"') + 1; if (i > 1) { let part = tail.slice(0, i); tail = tail.slice(i + 1); part = part.replace(/^\s*\{"traceEvents":\[/, ''); if (c.eof) part = part.replace(/\](,"metadata"[\s\S]*)?\}\s*$/, ''); try { for (const e of JSON.parse(`[${part.replace(/,\s*$/, '')}]`)) take(e); } catch { bad++; } } if (c.eof) break; }
  if (zero === null) return { n, bad, page: null }; const of = (l = []) => { const o = []; for (let i = 0; i < l.length; i += 3) o.push([(l[i] - zero) / 1000, (l[i + 1] - zero) / 1000, l[i + 2]]); return o.sort((a, b) => a[1] - b[1]); };
  sums.sort((a, b) => a - b); return { n, bad, slower: sums.length > 4 ? Math.max(1, sums[sums.length >> 1] / SUM) : null, sums: sums.length, page: of(tasks.get(main)), card: of([...tasks].filter(([k]) => names.get(k) === 'CrGpuMain').flatMap((x) => x[1])), gc: gc.filter((g) => g[0] === main).map((g) => [(g[1] - zero) / 1000, g[2], g[3], g[4]]) };
}
/** Adds them to the pictures: a task belongs to the last picture that had begun when it ended. */
function share(P, tasks, key) { let i = 0; for (const p of P) p[key] = 0; for (const t of tasks) { while (i + 1 < P.length && P[i + 1].t0 <= t[1]) i++; if (P[i] && t[1] >= P[i].t0 && t[1] < P[i].t0 + P[i].ms + 1) P[i][key] += t[2]; } }

export default async (x) => {
  const { page, log, sleep, args } = x, over = +args.over || 33, most = +args.lines || 25, names = args.legs ? String(args.legs).split(',') : Object.keys(LEGS), queries = String(args.query ?? 'a=1').split(';'), cold = args.cold ? `s${Date.now().toString(36)}` : null, out = [], T0 = Date.now(), left = () => (+args.timeout || 240) * 1000 - (Date.now() - T0);
  await page.unrouteAll({ behavior: 'ignoreErrors' }).catch(() => {}); const cdp = await page.context().newCDPSession(page); await page.addInitScript(`(${watch.toString()})(${JSON.stringify(cold)}, ${!!args.start});\nwindow.__clockmark = ${__clockmark.toString()};`);
  for (const q of queries) {
    await page.goto('http://localhost:5190/build/t/fast_start/none.txt', { waitUntil: 'commit' }).catch(() => {}); await sleep(800);
    const busy = () => page.evaluate(() => { let best = 1e9; for (let r = 0; r < 5; r++) { const t0 = performance.now(); let a = 1.1; for (let i = 0; i < 3e6; i++) a = a * 1.0000001 + 1e-9; window.__a = a; best = Math.min(best, performance.now() - t0); } return +best.toFixed(1); }); const b0 = await busy();
    if (cold) { await page.evaluate(() => localStorage.clear()).catch(() => {}); await cdp.send('Network.clearBrowserCache').catch(() => {}); }
    await page.goto(`http://localhost:5190/?${q}`, { waitUntil: 'commit', timeout: 120000 }); if (args.profile !== '0') { await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 1000 }); }
    let clock = 0, r = null; if (args.start) {          // from the first step in the small house on, whatever of the real one is there
      if (args.profile !== '0') await cdp.send('Profiler.start'); if (args.cpu !== '0') await cdp.send('Tracing.start', TRACE); clock = await page.evaluate(() => window.__clockmark()); await page.waitForFunction(() => performance.getEntriesByName('house:walking').length > 0 || window.__house?.boot?.walking || window.__house?.boot?.picture, null, { polling: 50, timeout: 200000 });
      await page.evaluate((s) => { const F = window.__hitch, k = (on) => window.dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code: 'KeyW', key: 'w', bubbles: true })); return new Promise((ok) => { setTimeout(() => k(true), 1500); setTimeout(() => k(false), 2600); setTimeout(() => { F.on = false; ok(); }, s * 1000); }); }, +args.start || 30);
      r = await page.evaluate(() => { const F = window.__hitch, b = window.__house?.boot ?? {}, at = performance.getEntriesByName('house:walking')[0]?.startTime ?? b.walking ?? b.picture ?? 0; for (let i = 0; i <= F.n; i++) if (F.at[i] < at) F.leg[i] = -1; return { legs: F.legs, stuck: [`walking at ${Math.round(at)} ms`, `marks ${JSON.stringify(Object.fromEntries(Object.entries(b).filter((x) => typeof x[1] === 'number').map(([k, v]) => [k, Math.round(v)])))}`, `slices ${JSON.stringify(window.__house?.sys?.breath?.stats?.long?.slice().sort((x, y) => y[1] - x[1]).slice(0, 14) ?? [])}`] }; });
    } else {
    await page.waitForFunction(() => !!window.__house, null, { polling: 100 }); const t1 = Date.now(), there = await Promise.race([page.evaluate(() => window.__house.ready.then(() => true)), sleep(Math.max(5000, Math.min(110000, left() - (args.cpu !== '0' ? 90000 : 60000)))).then(() => false)]); log(`-- ${there ? 'ready' : 'NOT ready, the walk begins all the same,'} after ${((Date.now() - t1) / 1000).toFixed(0)} s, ${Math.round(left() / 1000)} s left`); if (args.late) await sleep(+args.late * 1000);
    if (args.profile !== '0') await cdp.send('Profiler.start'); if (args.cpu !== '0') await cdp.send('Tracing.start', TRACE); clock = await page.evaluate(() => window.__clockmark()); } const limit = Math.max(10000, Math.min((+args.seconds || 100) * 1000, left() - (args.cpu !== '0' ? 65000 : 35000)));          // the evaluation needs its time too: a walk that is cut short says so (stuck: time was up), a session that is stopped says nothing
    if (args.heap) { await cdp.send('HeapProfiler.enable'); await cdp.send('HeapProfiler.startSampling', { samplingInterval: 16384, includeObjectsCollectedByMajorGC: true, includeObjectsCollectedByMinorGC: true }); }
    r ??= await page.evaluate(walk, { legs: LEGS, names, limit }); const prof = args.profile !== '0' ? (await cdp.send('Profiler.stop')).profile : null, trace = args.cpu !== '0' ? await readTrace(cdp).catch((e) => { log(`no processor time: ${e.message}`); return null; }) : null, b1 = await busy();
    const heap = args.heap ? (await cdp.send('HeapProfiler.stopSampling')).profile : null; if (args.still) await page.screenshot({ path: String(args.still), type: 'jpeg', quality: 90, timeout: 60000, animations: 'allow', caret: 'initial' }).then(() => log(`still ${args.still}`), (e) => log(`no still: ${e.message.slice(0, 120)}`));          // where the walk ended, with the pictures as they are then
    const d = await page.evaluate(() => { const F = window.__hitch, n = F.n, s = window.__house.sys, W = s.world, g = (a) => Array.from(a.subarray(0, n + 1), (v) => +v.toFixed(2)); if (!W?.rooms) return null; return { at: g(F.at), up: g(F.up), upms: g(F.upms), made: g(F.made), madems: g(F.madems), ask: g(F.ask), draws: g(F.draws), leg: Array.from(F.leg.subarray(0, n + 1)), slow: F.slow, from: F.from, list: W.pictures?.list?.() ?? null, boot: window.__house.boot, rooms: [...W.rooms.values()].filter((o) => o.loaded).length, longest: Object.fromEntries([...W.rooms.values()].filter((o) => o.longest).map((o) => [o.id, o.longest])), hooks: Object.fromEntries([...W.rooms.values()].filter((o) => o.hooks?.some((v) => v > 6)).map((o) => [o.id, o.hooks])), pictures: W.pictures ? { ...W.pictures.stats, card: Math.round(W.pictures.stats.card / 1048576), waiting: W.pictures.stats.waiting() } : null, budget: s.budget?.report?.() ?? null, quality: s.quality, errors: (window.__house.errors ?? []).map((e) => `${e.where}: ${e.message}`.slice(0, 160)).slice(0, 8), heap: Math.round((performance.memory?.usedJSHeapSize ?? 0) / 1048576) }; });
    if (!d) { log(`== ?${q}: the world is not there yet; ${r.stuck.join('; ')}`); continue; }
    if (prof) realNames(prof); const R = prof ? readProfile(prof, clock) : null, P = []; let from = 0; const slowSum = new Map(), fastSum = new Map(); let slowN = 0, fastN = 0;
    for (let i = 1; i < d.at.length - 1; i++) { if (d.leg[i] < 0) continue; const a = d.at[i], b = d.at[i + 1], p = { i, t0: a, ms: b - a, t: a - d.at[d.leg.findIndex((v) => v >= 0)], leg: r.legs[d.leg[i]], up: d.up[i], upms: d.upms[i], made: d.made[i], madems: d.madems[i], ask: d.ask[i], draws: d.draws[i] }; if (R?.off !== null && R) { const c = piece(R, a, b, from); from = Math.max(0, c.i - 1); Object.assign(p, { idle: c.idle, native: c.native, gc: c.gc, way: c.way }); const S = p.ms > over ? slowSum : fastSum; if (p.ms > over) slowN++; else fastN++; for (const [k, v] of [...c.flat, ['(idle)', c.idle], ['(native)', c.native], ['(gc)', c.gc]]) S.set(k, (S.get(k) ?? 0) + v); } P.push(p); }
    if (trace?.page) { share(P, trace.page, 'cpu'); share(P, trace.card, 'gcpu'); for (const p of P) p.work = Math.max(p.cpu, p.gcpu); }
    const ms = P.map((p) => p.ms), sum = ms.reduce((s, v) => s + v, 0); log(`\n== ?${q}  quality ${d.quality}, walking after ${d.boot?.picture ?? '?'} ms, ${P.length} pictures in ${f1(sum / 1000)} s = ${f1((P.length / sum) * 1000)} a second; arithmetic ${b0} -> ${b1} ms (free: 5.7 to 6); rooms ${d.rooms}, heap ${d.heap} MB`);
    log(`   ms per picture: half below ${f1(at(ms, 0.5))}, 95 of 100 below ${f1(at(ms, 0.95))}, 99 below ${f1(at(ms, 0.99))}, longest ${f1(Math.max(...ms))}; above 25: ${ms.filter((v) => v > 25).length}, above 33: ${ms.filter((v) => v > 33.5).length}, above 50: ${ms.filter((v) => v > 50).length}, above 100: ${ms.filter((v) => v > 100).length}; to the card ${f1(P.reduce((s, p) => s + p.up, 0) / 1048576)} MB, most in one picture ${f1(Math.max(...P.map((p) => p.up)) / 1048576)} MB; programs ${P.reduce((s, p) => s + p.made, 0)}; gc ${f1(P.reduce((s, p) => s + (p.gc ?? 0), 0))} ms`);
    if (trace?.page) {
      const line = (k) => { const v = P.map((p) => p[k]); return `half ${f1(at(v, 0.5))}, 95 % ${f1(at(v, 0.95))}, 99 % ${f1(at(v, 0.99))}, longest ${f1(Math.max(...v))}, above 25: ${v.filter((y) => y > 25).length}, above 50: ${v.filter((y) => y > 50).length}, in all ${f1(v.reduce((q, y) => q + y, 0) / 1000)} s`; };
      const G = trace.gc.filter((g) => g[0] >= P[0].t0 && g[0] <= P.at(-1).t0 + P.at(-1).ms), g = (n) => { const v = G.filter((q) => q[2] === n); return `${v.length} ${n === 'MajorGC' ? 'large' : 'small'} ones ${f1(v.reduce((q, y) => q + y[1], 0))} ms, longest ${f1(Math.max(0, ...v.map((y) => y[1])))}`; };
      const slow = trace.slower ?? 1; for (const p of P) { p.fpage = p.cpu / slow; p.fcard = p.gcpu / slow; p.free = p.work / slow; }
      log(`   AS ON THE FREE MACHINE (the processor was ${slow.toFixed(2)} times slower, ${trace.sums} looks): page ${line('fpage')}\n                                    card's thread ${line('fcard')}\n                                    the larger of both ${line('free')}`);
      log(`   PROCESSOR TIME per picture (waiting for other programs is not in it): page ${line('cpu')}\n                                    card's thread ${line('gcpu')}\n                                    the larger of both ${line('work')}\n   collecting garbage: ${g('MinorGC')}; ${g('MajorGC')}; ${f1(G.reduce((q, y) => q + Math.max(0, y[3]), 0) / P.length * 1024)} KB per picture collected; ${trace.n} events${trace.bad ? `, ${trace.bad} pieces not read` : ''}`);
    } else if (trace) log(`   no processor time: ${trace.n} events without the mark`);
    for (const l of r.legs) { const m = P.filter((p) => p.leg === l), v = m.map((p) => p.ms), c = m.map((p) => p.cpu ?? 0), q = m.map((p) => p.gcpu ?? 0); if (v.length) log(`   ${l.padEnd(8)} ${String(v.length).padStart(4)} pictures, half ${f1(at(v, 0.5)).padStart(5)}, 95 % ${f1(at(v, 0.95)).padStart(6)}, longest ${f1(Math.max(...v)).padStart(6)}, above 33: ${String(v.filter((y) => y > 33.5).length).padStart(3)}, above 50: ${String(v.filter((y) => y > 50).length).padStart(3)}, draws ${Math.round(at(m.map((p) => p.draws), 0.5))}, ${f1(m.reduce((s, p) => s + p.up, 0) / 1048576)} MB${trace?.page ? ` | processor: page half ${f1(at(c, 0.5))}, 95 % ${f1(at(c, 0.95))}, longest ${f1(Math.max(...c))}; card half ${f1(at(q, 0.5))}, 95 % ${f1(at(q, 0.95))}, longest ${f1(Math.max(...q))}` : ''}`); }
    if (r.stuck.length) log(`   on the way: ${r.stuck.join('; ')}`); if (d.errors.length) log(`   errors: ${d.errors.join(' | ')}`); log(`   pictures ${JSON.stringify(d.pictures)}${d.budget ? `\n   budget ${JSON.stringify(d.budget).slice(0, 1500)}` : ''}`);
    log(`   longest pieces per room: ${Object.entries(d.longest).map(([k, v]) => `${k} ${Object.entries(v).map(([a, b]) => `${a} ${b}`).join(' ')}`).join('; ')}`); if (Object.keys(d.hooks).length) log(`   hooks of other modules above 6 ms: ${JSON.stringify(d.hooks)}`);
    const senders = Object.entries(d.from).sort((a, b) => b[1][1] - a[1][1]).slice(0, 16); if (senders.length) log(`-- who sent more than 64 KB in one call (times, MB, ms, largest KB)`); for (const [k, v] of senders) log(`   ${String(v[0]).padStart(5)} ${f1(v[1] / 1048576).padStart(7)} MB ${f1(v[2]).padStart(8)} ms ${String(Math.round(v[3] / 1024)).padStart(6)} KB  ${k}`);
    if (d.list) { const h = {}; for (const e of d.list) { const k = `${e.w >> e.want}`; h[k] = (h[k] ?? 0) + 1; } log(`   sizes the pictures should have: ${JSON.stringify(h)}; the largest: ${[...d.list].sort((a, b) => b.w * b.h / 4 ** b.want - a.w * a.h / 4 ** a.want).slice(0, 12).map((e) => `${e.name.split('/').at(-1).split('?')[0]} ${e.w >> e.want} (${e.near === null || e.near === undefined ? '?' : e.near.toFixed(1)} m, tile ${e.tile})`).join(', ')}`); }
    const byCpu = !!trace?.page && (args.by ? args.by === 'cpu' : Math.max(b0, b1) > 7), key = byCpu ? 'work' : 'ms', bad = [...P].filter((p) => p[key] > over).sort((a, b) => b[key] - a[key]), gl = new Map(); for (const s of d.slow) { let l = gl.get(s[0]); if (!l) gl.set(s[0], (l = [])); l.push(`${s[1]} ${s[2]}${s[3] ? ` ${s[3]}` : ''}`); }
    log(`-- ${bad.length} pictures above ${over} ms${byCpu ? ' of processor time' : ''}, the longest first`);
    for (const p of bad.slice(0, most)) log(`${p.cpu === undefined ? '' : `page ${f1(p.cpu)} card ${f1(p.gcpu)} | `}${f1(p.ms).padStart(6)} ms at ${f1(p.t / 1000)} s ${p.leg}: idle ${f1(p.idle ?? 0)} native ${f1(p.native ?? 0)} gc ${f1(p.gc ?? 0)} | card ${(p.up / 1048576).toFixed(2)} MB ${f1(p.upms)} ms, ${p.made} programs ${f1(p.madems)} ms, asked ${f1(p.ask)} ms, ${p.draws} draws | ${p.way ?? ''}${gl.has(p.i) ? ` | ${gl.get(p.i).slice(0, 6).join(', ')}` : ''}`);
    if (R) {          // where the page thread was, over all pictures: what a function took with all it called, and what it took itself (calls of the browser too)
      const own = new Map(), all = new Map(); for (const S of [slowSum, fastSum]) for (const [k, v] of S) all.set(k, (all.get(k) ?? 0) + v); const t0 = P[0].t0, t1 = P.at(-1).t0 + P.at(-1).ms, { when, prof: pr, nodes, names: N, off } = R; for (let k = 0; k < when.length - 1; k++) { const t = (when[k] - off) / 1000; if (t < t0 || t >= t1) continue; const n = N.get(pr.samples[k]); own.set(n, (own.get(n) ?? 0) + (when[k + 1] - when[k]) / 1000); }
      const show = (m, n) => [...m].filter((v) => !/^\(root|^\(idle|__clock/.test(v[0])).sort((a, b) => b[1] - a[1]).slice(0, n).map(([k, v]) => `${k.replace(/app\/([a-z_]+)-[\w-]+\.js/, '$1')} ${f1(v / P.length)}`).join(' | '); log(`-- the page thread, ms per picture, with what it called: ${show(all, +args.all || 60)}\n-- itself: ${show(own, 40)}`);
    }
    if (slowN && fastN) { log(`-- what the ${slowN} slow pictures had more than the others (ms per picture, inclusive)`); const l = [...slowSum].map(([k, v]) => [k, v / slowN, (fastSum.get(k) ?? 0) / fastN]).map((v) => [...v, v[1] - v[2]]).filter((v) => !/^\(root\)/.test(v[0])).sort((a, b) => b[3] - a[3]).slice(0, +args.more || 34); for (const v of l) log(`   ${f1(v[3]).padStart(6)}  (${f1(v[1])} against ${f1(v[2])})  ${v[0]}`); }
    if (heap) { const by = new Map(); let all = 0; const go = (n, up) => { const c = n.callFrame, k = `${c.functionName || '(nameless)'}${c.url ? ` :${c.lineNumber + 1}` : ''}`, at = `${k} < ${up.slice(0, 3).join(' < ')}`; if (n.selfSize) { all += n.selfSize; by.set(at, (by.get(at) ?? 0) + n.selfSize); } for (const m of n.children ?? []) go(m, [c.functionName || '(nameless)', ...up]); }; go(heap.head, []); log(`-- garbage and memory: ${f1(all / 1048576)} MB in all, ${f1(all / 1024 / Math.max(1, P.length))} KB per picture; by function`); for (const [k, v] of [...by].sort((a, b) => b[1] - a[1]).slice(0, 30)) log(`   ${f1(v / 1024 / P.length).padStart(7)} KB  ${k}`); }
    out.push({ q, b0, b1, d: { ...d, at: undefined }, P });
  }
  if (args.save) fs.writeFileSync(path.resolve(ROOT, args.save), JSON.stringify(out));
};
