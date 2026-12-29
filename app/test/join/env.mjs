// The browser parts the app needs, as stand-ins, so that src/main.js can start in node: page, canvas, files from disk, WebGL that only counts (gl.mjs).
// Import this file before anything else, then call open({...}) and import('../../src/main.js'). Nothing here draws or makes sound.
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { registerHooks } from 'node:module'; import { fileURLToPath, pathToFileURL } from 'node:url';
import { fakeGL } from './gl.mjs';
import { MockContext } from '../audio.mock.mjs';

export const ROOT = path.resolve(import.meta.dirname, '../../..'), SRC = path.join(ROOT, 'app/src');
os.setPriority(os.constants.priority.PRIORITY_BELOW_NORMAL);   // a long test: other work goes first

// ---------------------------------------------------------------- what vite does to the sources
const DEV = '({ PROD: false, DEV: true, MODE: "development" })', KTX = pathToFileURL(path.join(import.meta.dirname, 'ktx2.mjs')).href;
registerHooks({
  resolve(spec, ctx, next) {
    if (spec.endsWith('.css')) return { url: 'data:text/javascript,export default ""', shortCircuit: true };
    if (/KTX2Loader\.js$/.test(spec)) return { url: KTX, shortCircuit: true };
    const r = next(spec, ctx); return /\.json$/.test(r.url) ? { ...r, importAttributes: { type: 'json' } } : r;
  },
  load(url, ctx, next) {
    if (!url.startsWith('file:') || !url.includes('/app/src/')) return next(url, ctx); const file = fileURLToPath(url); if (!file.endsWith('.js')) return next(url, ctx); let s = fs.readFileSync(file, 'utf8'); const dir = path.dirname(file);
    s = s.replace(/import\.meta\.glob\(\s*(\[[^\]]*\]|'[^']*')\s*(,\s*\{[^}]*\})?\s*\)/g, (_, list, opt = '') => { const names = [...list.matchAll(/'([^']*)'/g)].flatMap(([, p]) => glob(dir, p)); return `({${names.map((n) => `${JSON.stringify(n)}: ${/eager/.test(opt) ? JSON.stringify(n) : `() => import(${JSON.stringify(n)})`}`).join(', ')}})`; });
    return { format: 'module', source: s.replaceAll('import.meta.env', DEV), shortCircuit: true };
  },
});
function glob(dir, p) {
  if (!p.includes('*')) return fs.existsSync(path.join(dir, p)) ? [p] : []; const deep = p.includes('/**/'), base = p.slice(0, p.search(/\/\*/)), ext = path.extname(p), out = [];
  const walk = (d) => { for (const e of fs.readdirSync(path.join(dir, d), { withFileTypes: true })) if (e.isDirectory()) { if (deep) walk(`${d}/${e.name}`); } else if (e.name.endsWith(ext)) out.push(`${d}/${e.name}`); }; if (fs.existsSync(path.join(dir, base))) walk(base); return out;
}

// ---------------------------------------------------------------- page
const nothing = () => {};
class Target { constructor() { this.heard = new Map(); } addEventListener(n, f) { (this.heard.get(n) ?? this.heard.set(n, new Set()).get(n)).add(f); } removeEventListener(n, f) { this.heard.get(n)?.delete(f); } dispatchEvent(e) { for (const f of this.heard.get(e.type) ?? []) (f.handleEvent ?? f).call(f.handleEvent ? f : this, e); return true; } fire(type, more = {}) { this.dispatchEvent({ type, target: this, currentTarget: this, preventDefault: nothing, stopPropagation: nothing, timeStamp: performance.now(), ...more }); } }
/** Counts what is drawn into it; every call of a 2D context exists. Numbers that are not numbers are reported. */
function paper(canvas) {
  const own = { canvas, texts: 0, ops: 0 }, image = (w, h) => ({ width: w, height: h, data: new Uint8ClampedArray(w * h * 4) });
  return new Proxy(own, { set: (o, k, v) => { o[k] = v; return true; }, get: (o, k) => {
    if (k in o) return o[k]; if (typeof k === 'symbol') return undefined;
    if (k === 'measureText') return (t) => ({ width: String(t).length * 8, actualBoundingBoxAscent: 8, actualBoundingBoxDescent: 2 }); if (k === 'getImageData') return (x, y, w, h) => image(w, h); if (k === 'createImageData') return (w, h) => image(w.width ?? w, w.height ?? h); if (/^create/.test(k)) return () => ({ addColorStop: nothing, setTransform: nothing });
    if (k === 'getLineDash') return () => []; if (k === 'getTransform') return () => ({ a: 1, b: 0, c: 0, d: 1, e: 0, f: 0 }); if (k === 'isPointInPath') return () => false;
    return (...a) => { o.ops++; if (/Text$/.test(k)) o.texts++; if (a.some((v) => typeof v === 'number' && Number.isNaN(v))) note('canvas', `${k}(${a.map((v) => (typeof v === 'object' ? 'object' : v)).join(', ')})`); };
  } });
}
class Element extends Target {
  constructor(tag = 'div') { super(); this.tagName = tag.toUpperCase(); this.children = []; this.found = new Map(); this.dataset = {}; this.style = { setProperty: nothing, removeProperty: nothing }; this.width = 300; this.height = 150; this.textContent = ''; this.innerHTML = ''; this.value = '0'; this.min = '0'; this.max = '1'; const names = new Set(); this.classList = { add: (...n) => n.forEach((x) => names.add(x)), remove: (...n) => n.forEach((x) => names.delete(x)), contains: (n) => names.has(n), toggle: (n, on = !names.has(n)) => { if (on) names.add(n); else names.delete(n); return on; } }; }
  append(...c) { this.children.push(...c); } appendChild(c) { this.children.push(c); return c; } remove() {} removeChild() {} setAttribute(k, v) { this[k] = v; } getAttribute(k) { return this[k]; } removeAttribute() {} focus() {} blur() {} click() { this.fire('click'); } closest() { return null; } contains() { return true; } setPointerCapture() {} releasePointerCapture() {}
  querySelector(q) { let e = this.found.get(q); if (!e) this.found.set(q, (e = new Element())); return e; } querySelectorAll() { return []; } getBoundingClientRect() { return { left: 0, top: 0, right: this.clientWidth, bottom: this.clientHeight, width: this.clientWidth, height: this.clientHeight }; } get clientWidth() { return innerWidth; } get clientHeight() { return innerHeight; } get offsetWidth() { return innerWidth; }
  requestPointerLock() { document.pointerLockElement = this; document.fire('pointerlockchange'); return Promise.resolve(); }
  getContext(kind) { if (/^webgl/.test(kind)) return (this.gl ??= fakeGL(this, note)); return (this.ctx ??= paper(this)); } toDataURL() { return 'data:,'; } transferToImageBitmap() { return { width: this.width, height: this.height, close: nothing }; } convertToBlob() { return Promise.resolve(new Blob([])); }
}

/** Everything that went wrong or looked wrong: [place, text] -> count. */
export const problems = new Map(); export const files = new Map();
export function note(where, text) { const k = `${where} | ${text}`; problems.set(k, (problems.get(k) ?? 0) + 1); }
export let frames = []; let now = 0, id = 0;
/** Calls what waits for the next picture, dt seconds later. */
export function picture(dt = 1 / 60) { now = now ? now + dt * 1000 : performance.now(); const list = frames; frames = []; for (const f of list) f.fn(now); }
export const breathe = () => new Promise((r) => setImmediate(r));

/** Opens the page. query as after the question mark. */
export function open(query = 'shot=1', { width = 1280, height = 720, dpr = 1 } = {}) {
  const g = globalThis, win = new Target(), doc = new Element('html'), ids = { view: new Element('canvas'), ui: new Element(), load: new Element() };
  Object.assign(doc, { hidden: false, pointerLockElement: null, activeElement: null, documentElement: new Element('html'), body: new Element('body'), getElementById: (n) => ids[n] ?? null, createElement: (t) => new Element(t), createElementNS: (n, t) => new Element(t), exitPointerLock() { doc.pointerLockElement = null; doc.fire('pointerlockchange'); } });
  const set = (k, v) => Object.defineProperty(g, k, { value: v, writable: true, configurable: true }), store = new Map();
  set('window', g); set('self', g); set('document', doc); set('location', { search: `?${query}`, href: `http://house/?${query}`, origin: 'http://house', reload: nothing }); set('innerWidth', width); set('innerHeight', height); set('devicePixelRatio', dpr);
  set('addEventListener', win.addEventListener.bind(win)); set('removeEventListener', win.removeEventListener.bind(win)); set('fire', win.fire.bind(win)); set('navigator', { userAgent: 'node', getGamepads: () => [], hardwareConcurrency: 8, maxTouchPoints: 0 }); set('screen', { width, height, orientation: {} });
  set('getComputedStyle', () => ({ fontSize: '16px', getPropertyValue: () => '' })); set('dispatchEvent', win.dispatchEvent.bind(win));
  set('localStorage', { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) }); set('matchMedia', () => ({ matches: false, addEventListener: nothing }));
  set('requestAnimationFrame', (fn) => { frames.push({ id: ++id, fn }); return id; }); set('cancelAnimationFrame', (n) => { frames = frames.filter((f) => f.id !== n); });
  set('OffscreenCanvas', class extends Element { constructor(w, h) { super('canvas'); this.width = w; this.height = h; } }); set('Image', class extends Element { constructor() { super('img'); } }); set('HTMLCanvasElement', Element); set('ImageBitmap', class {}); set('createImageBitmap', async (b) => ({ width: 64, height: 64, close: nothing, ...(b?.width ? { width: b.width, height: b.height } : {}) }));
  set('ProgressEvent', class { constructor(t, o) { this.type = t; Object.assign(this, o); } }); set('Request', class { constructor(u, o) { this.url = String(u.url ?? u); Object.assign(this, o); } }); set('fetch', load); set('Worker', class extends Target { constructor(u) { super(); this.url = String(u); } postMessage() {} terminate() {} }); set('AudioContext', class extends MockContext { decodeAudioData() { return Promise.resolve(this.createBuffer(1, 4800, 48000)); } });
  return { window: win, document: doc, canvas: ids.view, ui: ids.ui };
}
async function load(u) {
  const url = decodeURIComponent(String(u.url ?? u)).split('?')[0], file = url.startsWith('/build/') ? path.join(ROOT, url) : url.startsWith('file:') ? fileURLToPath(url) : null;
  if (!file || !fs.existsSync(file)) { note('file', `missing: ${url}`); return new Response('not found', { status: 404, statusText: 'not found' }); }
  files.set(url, fs.statSync(file).size); return new Response(fs.readFileSync(file), { status: 200 });
}
for (const k of ['warn', 'error']) { const old = console[k]; console[k] = (...a) => { note(`console.${k}`, a.map((x) => (x instanceof Error ? x.message : String(x))).join(' ').slice(0, 400)); if (process.env.JOIN_LOUD) old(...a); }; }
