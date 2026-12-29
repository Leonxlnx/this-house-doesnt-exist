// The text of a shader with three outputs as one with one (render/onepicture.js), and the list of what the present picture waits for (render/latershaders.js). node app/test/onepicture.test.mjs
import assert from 'node:assert/strict';
import { onePicture, install } from '../src/render/onepicture.js';
const OUT = 'layout(location = 0) out highp vec4 pc_fragColor;\n', MORE = 'layout(location = 1) out highp vec4 hlOut1;\nlayout(location = 2) out highp vec4 hlOut2;\n', body = 'void main() { pc_fragColor = hlOut1 = hlOut2 = vec4( 1.0 ); }';
const one = onePicture(OUT + MORE + body);
assert.ok(one.includes('out highp uvec4 hlPacked') && (one.match(/\bout highp/g) ?? []).length === 1, 'one output is left');
assert.ok((one.match(/void main\s*\(/g) ?? []).length === 1 && one.includes('void hlSolid() {'), 'the old main is called by the new one');
assert.equal(onePicture(one), one, 'the second time nothing happens');
for (const t of [OUT + body.replace(/ = hlOut1 = hlOut2/, ''), `#define HL_GLASS\n${OUT}${MORE}${body}`, `#define HL_BLEND\n${OUT}${MORE}${body}`, OUT + MORE.replace('hlOut2', 'other') + body, null]) assert.equal(onePicture(t), t, 'what writes one picture or is not known stays as it is');
{ const sent = [], gl = { shaderSource(s, t) { sent.push(t); }, attachShader() {} }; install(gl); const f = gl.shaderSource; install(gl); assert.equal(gl.shaderSource, f, 'once per context'); gl.shaderSource({}, OUT + MORE + body); assert.equal(sent[0], one); }
// the packing of two colours in numbers: 11 bits each and a common power of two, as in PACK and UNPACK
{ const F = new Float32Array(1), I = new Uint32Array(F.buffer), pack = (c) => { F[0] = Math.max(...c); const e = Math.max((I[0] >>> 23) - 127, -31), u = c.map((x) => Math.min(Math.floor(x * 2 ** (10 - e) + 0.5), 2047)); return [(u[0] | u[1] << 11 | u[2] << 22) >>> 0, u[2] >>> 10 | (e + 31) << 1]; }, un = (x, y) => { const k = 2 ** ((y >>> 1 & 63) - 41); return [(x & 2047) * k, (x >>> 11 & 2047) * k, (x >>> 22 | (y & 1) << 10) * k]; };
  let worst = 0, s = 1; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647; for (let i = 0; i < 20000; i++) { const g = 2 ** (rnd() * 26 - 12), c = [rnd() * g, rnd() * g, rnd() * g], m = Math.max(...c), d = un(...pack(c)); for (let k = 0; k < 3; k++) worst = Math.max(worst, Math.abs(c[k] - d[k]) / m); } assert.ok(worst < 0.0006, `colour kept to 0.06 % of its brightest part, was ${worst}`); assert.deepEqual(un(...pack([0, 0, 0])), [0, 0, 0]); }
console.log('onepicture: ok');
