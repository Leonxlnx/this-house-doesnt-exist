// Shaders that nobody waits for (app/src/render/latershaders.js, class Ahead). node app/test/latershaders.test.mjs
import assert from 'node:assert/strict';
import { Ahead } from '../src/render/latershaders.js';
import { installStubs, isMissing } from '../src/core/stubs.js';

/** A card that notes every call and gives its marks back when told to. */
function card() {
  const calls = [], marks = new Set();
  return { calls, marks, TIMEOUT_EXPIRED: 1, CONDITION_SATISFIED: 2, SYNC_GPU_COMMANDS_COMPLETE: 3, hlLarge: new WeakSet(), hlWhole: new WeakSet(),
    bindAttribLocation: (p, i, n) => calls.push(['bind', p.name, i, n]), fenceSync: () => { const f = { back: false }; marks.add(f); calls.push(['fence']); return f; }, flush: () => calls.push(['flush']),
    clientWaitSync: (f, flags, wait) => { assert.equal(wait, 0, 'the page never waits for a mark'); return f.back ? 2 : 1; }, deleteSync: (f) => marks.delete(f) };
}
const program = (gl, name, driver = true) => ({ name, program: { name }, driver, asked: 0, isReady() { return this.driver; }, getUniforms() { this.asked++; gl.calls.push(['ask', name]); return { seq: [] }; }, getAttributes() { return {}; } });
function make(gl, sys = {}) {
  const props = new Map(), renderer = { info: { programs: [] }, getContext: () => gl, properties: { get: (m) => { if (!props.has(m)) props.set(m, {}); return props.get(m); } }, compile(scene) { for (const m of scene.list) renderer.properties.get(m).currentProgram = {}; return new Set(scene.list); } };
  const a = Object.assign(Object.create(Ahead.prototype), { sys: { params: new URLSearchParams(''), report: (w, e) => { throw e; }, ...sys }, renderer, list: [], step: 0, keep: [] }); return { a, renderer };
}

{ // held from birth, ready only after the first use, and that in two steps: nothing is asked before the mark is back
  const gl = card(), { a, renderer } = make(gl); a.listen(); const p = program(gl, 'x', false); renderer.info.programs.push(p); assert.equal(renderer.info.programs.length, 1);
  assert.equal(p.isReady(), false); assert.equal(a.touch(), true); assert.equal(gl.calls.length, 0, 'the driver is not through: nothing is sent');
  p.driver = true; assert.equal(p.isReady(), false, 'the driver has it, nobody used it'); a.touch(); assert.deepEqual(gl.calls.map((c) => c[0]), ['bind', 'fence', 'flush']); assert.equal(p.asked, 0);
  a.touch(); assert.equal(p.asked, 0, 'mark not back'); assert.equal(gl.calls.length, 3, 'and nothing sent twice'); for (const f of gl.marks) f.back = true;
  a.touch(); assert.equal(p.asked, 1); assert.equal(p.isReady(), true); assert.equal(gl.marks.size, 0); assert.equal(a.touch(), false);
}
{ // four small ones together, a large one alone
  const gl = card(), { a, renderer } = make(gl); a.listen(); const all = ['a', 'b', 'c', 'd', 'e', 'L'].map((n) => program(gl, n)); gl.hlLarge.add(all[5].program); renderer.info.programs.push(...all); const rounds = [];
  for (let i = 0; i < 9 && a.touch(); i++) { rounds.push(gl.calls.filter((c) => c[0] === 'bind').map((c) => c[1]).join('')); gl.calls.length = 0; for (const f of gl.marks) f.back = true; }
  assert.deepEqual(rounds.filter(Boolean), ['abcd', 'e', 'L']); assert.ok(all.every((p) => p.asked === 1));
}
{ // once somebody walks in the engine: a mark that came back late is not enough, and nobody waits for ever
  const gl = card(), { a, renderer } = make(gl, { first: { gone: true } }); a.listen(); const p = program(gl, 'busy'); renderer.info.programs.push(p); const back = () => { for (const f of gl.marks) f.back = true; };
  a.touch(); a.sent.at -= 400; back(); assert.equal(a.touch(), true); assert.equal(p.asked, 0, 'late mark: not asked'); assert.equal(gl.marks.size, 1, 'another mark, one only'); assert.equal(gl.calls.filter((c) => c[0] === 'bind').length, 1);
  back(); a.touch(); assert.equal(p.asked, 1, 'quick mark: asked');
  const q = program(gl, 'never quick'); renderer.info.programs.push(q); a.touch(); a.sent.at -= 5000; a.sent.from -= 5000; back(); a.touch(); assert.equal(q.asked, 1, 'after three seconds all the same');
}
{ // a shader thrown away between the two steps is not asked any more
  const gl = card(), { a, renderer } = make(gl); a.listen(); const p = program(gl, 'gone'); renderer.info.programs.push(p); a.touch(); p.program = undefined; for (const f of gl.marks) f.back = true; a.touch(); assert.equal(p.asked, 0);
}
{ // the version counts as seen only for those who order for themselves
  const gl = card(), { a, renderer } = make(gl); a.listen(); const own = { version: 3, userData: { renderInternal: true } }, other = { version: 3, userData: {} }; const out = renderer.compile({ list: [own, other] }); assert.equal(out.size, 2);
  assert.equal(renderer.properties.get(own).__version, 3); assert.equal(renderer.properties.get(other).__version, undefined);
}
{ // beside the small house: the queue goes on, water is made once and only by the real module; never after the change
  const gl = card(), q = { there: true, queue: new Map([[1, 1]]), open: new Map(), steps: 0, step() { this.steps++; } }; let warm = 0;
  const bare = {}; installStubs(bare, { Vector3: class {} }); assert.equal(isMissing(bare.fx), true); assert.equal(typeof bare.fx.warm, 'function', 'the stand-in of a module has every method');
  const sys = { first: { gone: false }, render: { parts: { quick: q }, compileTarget: {} }, fx: { warm: () => { warm++; } } }, { a } = make(gl, sys);
  a.early = true; a.step = 2; a.behind(); assert.equal(q.steps, 1); assert.equal(warm, 0, 'one after the other'); q.queue.clear(); a.busy = true; a.behind(); assert.equal(warm, 0); a.busy = false; a.behind(); a.behind(); assert.equal(warm, 1); 
  { let read = 0; const b = make(gl, { ...sys, fx: new Proxy(bare.fx, { get: (t, k) => (k === 'warm' ? () => { read++; } : t[k]) }) }).a; b.early = true; b.step = 2; b.busy = false; b.behind(); assert.equal(read, 0, 'the stand-in is not taken for water'); assert.ok(!b.watered); }
  const late = make(gl, { ...sys, first: { gone: true } }).a; late.early = true; late.step = 2; q.queue.set(1, 1); late.behind(); assert.equal(q.steps, 1); assert.equal(warm, 1);
  // a first visit: three shaders took the driver long, so it builds anew, and the rooms come first
  const gl2 = card(), { a: first, renderer } = make(gl2, sys); first.early = true; first.step = 2; first.listen(); const slow = ['a', 'b', 'c'].map((n) => program(gl2, n, false)); renderer.info.programs.push(...slow); for (const p of slow) p.hlBorn -= 5000; first.touch(); first.behind(); assert.equal(q.steps, 1, 'three are seen unfinished after five seconds');
  assert.equal(first.slow, 3); for (const p of slow) p.driver = true; first.touch(); assert.equal(first.slow, 3);
  { const b = make(card(), sys); b.a.listen(); const p = program(b.renderer.getContext(), 'kept', true); b.renderer.info.programs.push(p); p.hlBorn -= 5000; b.a.touch(); assert.equal(b.a.slow, undefined, 'only the page stood still'); }
  first.behind(); assert.equal(q.steps, 1, 'the driver builds anew: nothing beside the rooms');
  const off = make(gl, sys).a; off.early = false; off.step = 2; off.behind(); assert.equal(q.steps, 1);
}
{ // in the small house the same with a shorter limit; and what fx has ordered ahead does not hold up the change
  const gl = card(), { a, renderer } = make(gl, { first: { gone: false } }); a.listen(); a.step = 2; const p = program(gl, 'fx_basin'), b = program(gl, 'short'); renderer.info.programs.push(p, b); assert.equal(a.pending(), 1);
  a.touch(); a.sent.at -= 400; a.sent.from -= 400; for (const f of gl.marks) f.back = true; a.touch(); assert.equal(b.asked, 0); a.sent.at -= 700; a.sent.from -= 700; for (const f of gl.marks) f.back = true; a.touch(); assert.equal(b.asked, 1); assert.equal(a.pending(), 0);
}
console.log('ok: held from birth, asked after the mark only, large ones alone, versions, beside the small house');
