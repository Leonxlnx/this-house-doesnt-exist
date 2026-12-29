// How much memory does the running house ask for in every picture, and how long are the pieces of work after the first one? No browser, no graphics card.
// One run writes everything to build/t/quiet/, reading it costs nothing and can be repeated:
//   node --cpu-prof --cpu-prof-dir=build/t/quiet --cpu-prof-name=NAME.cpuprofile app/test/join/boot.mjs "rooms=f1_foyer,f1_kitchen,f1_dining,f1_study,ext_house&room=f1_kitchen" --frames 1 --script app/test/quiet.run.test.mjs --part NAME
//   node app/test/quiet.run.test.mjs build/t/quiet/NAME.rest.json [--rows 60] [--of setValueV3f]        functions that ask for memory; --of: who calls that one
//   node app/test/quiet.run.test.mjs build/t/quiet/NAME.cpuprofile [--under settle]                      time per function, longest pieces
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { fileURLToPath } from 'node:url';

const DIR = path.resolve(import.meta.dirname, '../../build/t/quiet'), arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i < 0 ? d : process.argv[i + 1]; };

/** Which part of the app a file belongs to. null = stand-ins of the test, node itself: does not exist in the browser. */
export const partOf = (url) => (url.includes('/app/src/') ? url.split('/app/src/')[1] : url.includes('/rapier3d') ? 'rapier' : url.includes('/three/') ? `three ${path.basename(url)}` : null);
const nameOf = (f) => { const p = partOf(f.url); return p === null ? null : /^(three|rapier)/.test(p) ? `${p} ${f.functionName || `line ${f.lineNumber + 1}`}` : `${p}:${f.lineNumber + 1} ${f.functionName}`; };

/** The measured part: called by boot.mjs. */
export default async ({ sys, page, picture, breathe, say, part }) => {
  os.setPriority(os.constants.priority.PRIORITY_LOW); fs.mkdirSync(DIR, { recursive: true });
  const { Session } = await import('node:inspector/promises'), se = new Session(); se.connect(); const name = part ?? 'now', turn = async (n, fn) => { for (let i = 0; i < n; i++) { fn?.(i); picture(); if (i % 8 === 7) await breathe(); } };
  // rooms that come while somebody is there already: what one portion of work costs
  const w = sys.world.work, frame = w.frame, portions = []; w.frame = function () { const t = performance.now(); frame.call(this); const ms = performance.now() - t; if (ms > 0.05) portions.push(ms); };
  let loaded = 0; for (; loaded < 1500 && [...sys.world.rooms.values()].some((r) => !r.ready); loaded++) { picture(); await breathe(); }
  portions.sort((a, b) => b - a); say(`rooms that came later: ${loaded} pictures, portions of work ${portions.length}, longest ${portions.slice(0, 12).map((v) => v.toFixed(1)).join(' ')} ms, over 8 ms: ${portions.filter((v) => v > 8).length}`);
  for (const r of sys.world.rooms.values()) say(`   ${r.id}: ${JSON.stringify(r.steps)} longest piece of each module ${JSON.stringify(r.hooks)}`);
  const sample = async (what, n, fn) => {
    await se.post('HeapProfiler.startSampling', { samplingInterval: 512, includeObjectsCollectedByMajorGC: true, includeObjectsCollectedByMinorGC: true }); const t = performance.now(); await turn(n, fn); const ms = (performance.now() - t) / n;
    const { profile } = await se.post('HeapProfiler.stopSampling'); fs.writeFileSync(path.join(DIR, `${name}.${what}.json`), JSON.stringify({ n, head: profile.head })); say(`${what}: ${total(profile.head, n).map(([k, v]) => `${k} ${v.toFixed(1)} kB`).join(', ')} per picture; ${ms.toFixed(1)} ms per picture here`);
  };
  sys.player.enabled = true; await turn(+arg('warm', 420)); await sample('rest', 120);
  // with the mouse held, as somebody who plays: now the hand looks for things in every picture
  page.canvas.fire('pointerdown', { button: 0, pointerType: 'mouse' }); page.window.fire('pointerup', { button: 0 }); await turn(150); say(`mouse held: ${sys.input.locked}`); await sample('hand', 120);
  const s = sys.world.spawnPoint, key = (c, on) => sys.input.fake(c, on), walk = (i) => { if (i % 90 === 0) { key('KeyW', true); key('KeyS', false); } if (i % 90 === 45) { key('KeyW', false); key('KeyS', true); } sys.player.turn?.(i % 120 < 60 ? 5 : -5, 0); };
  sys.player.teleport(s.position.clone(), s.yaw, 0); await turn(180, walk); const from = sys.player.position.clone(); let way = 0; await sample('walk', 180, (i) => { walk(i); way += from.distanceTo(sys.player.position); from.copy(sys.player.position); }); key('KeyW', false); key('KeyS', false); say(`walked ${way.toFixed(1)} m; awake ${sys.physics.awake}`);
};

/** [[ours, kB], [three, kB], [rapier, kB]] per picture. */
function total(head, n) { const sum = new Map([['ours', 0], ['three', 0], ['rapier', 0]]); const go = (x) => { const p = partOf(x.callFrame.url), k = p === null ? null : p === 'rapier' ? 'rapier' : /^three/.test(p) ? 'three' : 'ours'; if (k) sum.set(k, sum.get(k) + x.selfSize / n / 1024); x.children.forEach(go); }; go(head); return [...sum]; }

function readHeap(file) {
  const { n, head } = JSON.parse(fs.readFileSync(file, 'utf8')), by = new Map(), who = new Map(), of = arg('of', null);
  const go = (x, up) => { const k = nameOf(x.callFrame), way = k ? [k, ...up] : up; if (k && x.selfSize) { by.set(k, (by.get(k) ?? 0) + x.selfSize); if (of && k.includes(of)) { const c = way.slice(0, 5).join('  <  '); who.set(c, (who.get(c) ?? 0) + x.selfSize); } } for (const c of x.children) go(c, way); };
  go(head, []); console.log(total(head, n).map(([k, v]) => `${k} ${v.toFixed(1)}`).join(', '), 'kB per picture'); for (const [k, v] of [...(of ? who : by)].sort((a, b) => b[1] - a[1]).slice(0, +arg('rows', 60))) console.log(`   ${(v / n / 1024).toFixed(2)}  ${k}`);
}

function readTime(file) {
  const p = JSON.parse(fs.readFileSync(file, 'utf8')), node = new Map(p.nodes.map((x) => [x.id, x])), up = new Map(); for (const x of p.nodes) for (const c of x.children ?? []) up.set(c, x.id);
  const label = (x) => nameOf(x.callFrame) ?? (x.callFrame.url.includes('/app/test/') ? `(stand-in) ${x.callFrame.functionName}` : x.callFrame.functionName), way = new Map(), wayOf = (id) => { let w = way.get(id); if (!w) { const u = up.get(id); way.set(id, (w = u === undefined ? [] : [...wayOf(u), label(node.get(id))])); } return w; };
  const under = arg('under', null), self = new Map(), all = new Map(); let sum = 0; p.samples.forEach((id, i) => { const ms = p.timeDeltas[i] / 1000, w = wayOf(id); if (under && !w.some((x) => x.includes(under))) return; sum += ms; const s = w.at(-1); self.set(s, (self.get(s) ?? 0) + ms); for (const k of new Set(w)) all.set(k, (all.get(k) ?? 0) + ms); });
  const top = (m) => [...m].sort((a, b) => b[1] - a[1]).slice(0, +arg('rows', 45)).map(([k, v]) => `   ${v.toFixed(0)}  ${k}`).join('\n'); console.log(`${sum.toFixed(0)} ms${under ? ` under ${under}` : ''}\nwith everything below:\n${top(all)}\nby itself:\n${top(self)}`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) { const f = process.argv[2]; if (!f || f.startsWith('--')) console.log('see the head of this file'); else if (f.endsWith('.cpuprofile')) readTime(f); else readHeap(f); }
