// No behaviour may ask for a sound that does not exist. Reads the source of the app (nothing is started) and collects every name that is
// handed to the sound: audio.play / loop, the helpers around them (play, say, sound, Hum, Loop, Voice), `sound:` and `springs:` in tables,
// the table SOUND of use_common.js, and "sound" in the metadata of the assets. node app/test/audio2_names.test.mjs [-v]
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { CATALOG, lookup } from '../src/audio/catalog.js';
import { RECASTS, RUBS, rubName } from '../src/audio/engine/recast.js';
import { SOUND as MATS } from '../src/audio/dsp/impact.js';

const here = path.dirname(fileURLToPath(import.meta.url)), src = path.join(here, '../src'), root = path.join(here, '../..'), loud = process.argv.includes('-v');
let good = 0; const bad = []; const ok = (name, v, info = '') => { if (v) good++; else { bad.push(name); console.log('FAIL', name, info); } };

/** Strings, names and signs of a JavaScript file; comments and regular expressions fall out. */
function tokens(s) {
  const out = []; let i = 0; const n = s.length, before = () => out.at(-1);
  while (i < n) {
    const c = s[i];
    if (c === '/' && s[i + 1] === '/') { while (i < n && s[i] !== '\n') i++; continue; } if (c === '/' && s[i + 1] === '*') { i = s.indexOf('*/', i + 2); if (i < 0) break; i += 2; continue; }
    if (/\s/.test(c)) { i++; continue; }
    if (c === "'" || c === '"') { let v = '', j = i + 1; while (j < n && s[j] !== c) { if (s[j] === '\\') j++; v += s[j++]; } out.push({ t: 's', v, at: i }); i = j + 1; continue; }
    if (c === '`') { let j = i + 1, d = 0, plain = true; while (j < n && (s[j] !== '`' || d)) { if (s[j] === '\\') j++; else if (s[j] === '$' && s[j + 1] === '{') { d++; plain = false; j++; } else if (s[j] === '}' && d) d--; j++; } out.push(plain ? { t: 's', v: s.slice(i + 1, j), at: i } : { t: 'x', v: '`', at: i }); i = j + 1; continue; }
    if (/[A-Za-z_$]/.test(c)) { let j = i; while (j < n && /[\w$]/.test(s[j])) j++; out.push({ t: 'i', v: s.slice(i, j), at: i }); i = j; continue; }
    if (/[0-9]/.test(c)) { let j = i; while (j < n && /[\w.]/.test(s[j])) j++; out.push({ t: 'n', v: s.slice(i, j), at: i }); i = j; continue; }
    if (c === '/') { const b = before(), value = b && (b.t === 'n' || b.t === 's' || (b.t === 'i' && !/^(return|typeof|case|in|of)$/.test(b.v)) || b.v === ')' || b.v === ']'); if (!value) { let j = i + 1, set = false; while (j < n && (s[j] !== '/' || set)) { if (s[j] === '\\') j++; else if (s[j] === '[') set = true; else if (s[j] === ']') set = false; j++; } i = j + 1; while (/[a-z]/.test(s[i] ?? '')) i++; out.push({ t: 'x', v: '/re/', at: i }); continue; } }
    const two = s.slice(i, i + 3); if (two === '===' || two === '!==') { out.push({ t: 'p', v: two, at: i }); i += 3; continue; } if (two.startsWith('?.')) { out.push({ t: 'p', v: '?.', at: i }); i += 2; continue; }
    out.push({ t: 'p', v: c, at: i }); i++;
  }
  return out;
}
/** Tokens from i (behind an opening bracket or a colon) up to the end of this value: [[tokens of argument 0], [argument 1], ...]. */
function values(T, i, all) { const out = [[]]; let d = 0; for (; i < T.length; i++) { const v = T[i].t === 'p' ? T[i].v : null; if (v === '(' || v === '[' || v === '{') d++; else if (v === ')' || v === ']' || v === '}') { if (!d) break; d--; } else if (!d && (v === ',' || v === ';')) { if (!all) break; out.push([]); continue; } out.at(-1).push(T[i]); } return out; }
const strings = (list) => (list ?? []).filter((t, k) => t.t === 's' && !/^[!=]==?$/.test(list[k - 1]?.v ?? '') && !/^[!=]==$/.test(list[k + 1]?.v ?? '')).map((t) => t.v);

const files = []; const walk = (d) => { for (const f of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, f.name); if (f.isDirectory()) { if (p !== path.join(src, 'audio')) walk(p); } else if (/\.js$/.test(f.name)) files.push(p); } }; walk(src);
const asked = new Map(), wishes = new Map(), keysUsed = new Map(), hits = new Set(), where = (f, s, at) => `${path.relative(src, f).replaceAll('\\', '/')}:${s.slice(0, at).split('\n').length}`;
const note = (m, name, w) => { if (/^[a-z][a-z0-9_]*$/.test(name)) (m.get(name) ?? m.set(name, []).get(name)).push(w); };
/** One place that asks: a list is an order of preference (one of them has to exist), everything else has to exist. */
const ask = (list, w, names = strings(list)) => { const array = list[0]?.v === '[' || list.some((t, k) => t.v === '[' && list[k + 1]?.t === 's'); if (array) { if (!names.length) return; if (!names.some((n) => lookup(n))) note(asked, names[0], w); else for (const n of names) if (!lookup(n)) note(wishes, n, w); else note(asked, n, w); } else for (const n of names) note(asked, n, w); };

const NOT = new Set(['life', 'L', 'canvas', 'video', 'el']);                 // things with a play() of their own
for (const f of files) {
  const s = fs.readFileSync(f, 'utf8'); if (!/play|loop|sound|say|Voice|Hum|Loop|impact/.test(s)) continue; const T = tokens(s), own = path.basename(f), W = (at) => where(f, s, at), usesKeys = /^use_/.test(own) || /import\s*\{[^}]*\bsound\b[^}]*\}\s*from\s*'\.\/use_common\.js'/.test(s);       // sound(sys, key, ...) of use_common.js, also outside of use_*
  for (let i = 0; i < T.length; i++) {
    const t = T[i]; if (t.t !== 'i') continue;
    let p = i + 1; if (T[p]?.v === '?.') p++; const call = T[p]?.v === '(', obj = T[i - 1]?.v === '.' || T[i - 1]?.v === '?.' ? T[i - 2]?.v : null, decl = T[i - 1]?.v === 'function';
    if (call && !decl && /^(play|loop|say|sound|Hum|Loop|Voice)$/.test(t.v) && !NOT.has(obj)) {
      const a = values(T, p + 1, true), first = strings(a[0]); if (T.slice(p).length && T[p - 1 + 1]) {
        if (first[0] === 'impact') { for (const m of [...strings(a[1]), ...strings(a[2])]) if (m.length > 2) hits.add(m); continue; }
        if (first[0] === 'play' || first[0] === 'loop') { ask(a[1], W(t.at)); continue; }
        if (t.v === 'sound' && usesKeys) { for (const k of strings(a[1])) note(keysUsed, k, W(t.at)); continue; }
        if (t.v === 'say' && first.length) continue;                       // the display of the microwave says something else
        if (first.length && !/^(Hum|Loop|Voice|say)$/.test(t.v)) ask(a[0], W(t.at)); else if (a[1]) ask(a[1], W(t.at));
      }
    } else if (/^(sound|springs)$/.test(t.v) && T[i + 1]?.v === ':' && T[i - 1]?.v !== '?') ask(values(T, i + 2, false)[0], W(t.at));
    else if (call && t.v === 'impact' && /audio/.test(String(obj))) { const a = values(T, p + 1, true); for (const m of [...strings(a[0]), ...strings(a[1])]) hits.add(m); }
  }
}
// the table of the small things: keys that are used, names in order of preference
const common = fs.readFileSync(path.join(src, 'behaviors/use_common.js'), 'utf8'), block = (name) => { const a = common.indexOf(`export const ${name} = {`), T = tokens(common.slice(a, common.indexOf('\n};', a) + 3)), out = new Map(); let d = 0; for (let i = 0; i < T.length; i++) { const v = T[i].v; if (v === '{') d++; if (v === '}') d--; if (d === 1 && T[i].t === 'i' && T[i + 1]?.v === ':' && T[i + 2]?.v === '{') out.set(v, values(T, i + 3, true)); } return out; };
const table = block('SOUND'); ok('the table SOUND of use_common.js can be read', table.size > 40, table.size);
for (const [key, parts] of table) { const n = parts.find((p) => p[0]?.v === 'n'); if (!n) { ok(`SOUND.${key} has names`, false); continue; } const names = strings(n); ok(`SOUND.${key}: one of its names exists`, names.some((x) => lookup(x)), names); for (const x of names) if (!lookup(x)) note(wishes, x, `use_common SOUND.${key}`); else note(asked, x, `use_common SOUND.${key}`); }
for (const [k, w] of keysUsed) ok(`sound '${k}' is in the table of use_common.js`, table.has(k), w.join(' '));
// filtered noise of the same file: every kind of rubbing has a loop of its own (engine/recast.js knows it by its three numbers)
const rubs = block('RUB'); ok('the table RUB can be read', rubs.size > 8, rubs.size);
for (const [k, parts] of rubs) { const val = (n) => parts.find((p) => p[0]?.v === n)?.[2]?.v, name = rubName({ color: val('color'), cut: +val('cut'), db: +val('db') }); if (name) { good++; note(asked, name, `use_common RUB.${k}`); } else if (loud || true) console.log(`  note: rubbing '${k}' of use_common.js is plain noise, engine/recast.js does not know its numbers`); }
// metadata of the assets
const py = []; const walkPy = (d) => { if (fs.existsSync(d)) for (const f of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, f.name); if (f.isDirectory()) walkPy(p); else if (/\.(py|json)$/.test(f.name)) py.push(p); } }; walkPy(path.join(root, 'blender/assets')); walkPy(path.join(root, 'blender/layout'));
for (const f of py) for (const m of fs.readFileSync(f, 'utf8').matchAll(/["']sound["']\s*:\s*["']([a-z0-9_]+)["']/g)) note(asked, m[1], path.relative(root, f));

let calls = 0; for (const [n, w] of [...asked].sort()) { calls += w.length; ok(`'${n}' exists`, lookup(n) !== null, w.slice(0, 4).join(' ')); if (loud) console.log(`  ${n.padEnd(22)} ${(lookup(n)?.name ?? '-').padEnd(20)} ${w.slice(0, 5).join(' ')}`); }
for (const m of hits) if (!/^(rubber|wood)$/.test(m)) ok(`material '${m}' has a sound`, !!MATS[m] || ['drywall', 'plaster', 'tile', 'food'].includes(m), m);
for (const r of RECASTS) { ok(`recast ${r.from} -> ${r.to}`, !!CATALOG[r.from] && (r.to === null || !!CATALOG[r.to])); } for (const k in RUBS) ok(`rub ${k}`, CATALOG[RUBS[k]]?.kind === 'loop', RUBS[k]);
if (wishes.size) console.log(`  ${wishes.size} names are asked for first but do not exist, the next one of their list plays: ${[...wishes].map(([n, w]) => `${n} (${w[0]})`).join(', ')}`);
console.log(`${files.length} files, ${asked.size} names in ${calls} places; ${good} checks passed, ${bad.length} failed`); process.exit(bad.length ? 1 : 0);
