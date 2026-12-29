// Tests of the WebGL stand-in: draws that a real driver refuses have to be reported, good ones not. node app/test/join/gl.test.mjs
import { fakeGL } from './gl.mjs';
let bad = 0; const V = '#version 300 es\nin vec3 position;\nvoid main() { gl_Position = vec4(position, 1.0); }';
function run(name, expect, fragment, act) {
  const notes = [], gl = fakeGL({ width: 4, height: 4 }, (where, text) => notes.push(`${where}: ${text}`)), p = gl.createProgram();
  for (const [t, s] of [[gl.VERTEX_SHADER, V], [gl.FRAGMENT_SHADER, `#version 300 es\nprecision highp float;\n${fragment}`]]) { const x = gl.createShader(t); gl.shaderSource(x, s); gl.attachShader(p, x); }
  gl.linkProgram(p); gl.useProgram(p); const tex = (unit, target, format, compare) => { const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(target, x); gl.texStorage2D(target, 1, format, 4, 4); if (compare) gl.texParameteri(target, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); return x; };
  const targets = (list, draw = list.map((_, i) => gl.COLOR_ATTACHMENT0 + i)) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); list.forEach((x, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, x, 0)); gl.drawBuffers(draw); };
  act({ gl, tex, targets, set: (n, u) => gl.uniform1i(gl.getUniformLocation(p, n), u) }); gl.drawArrays(gl.TRIANGLES, 0, 3); const ok = expect ? notes.some((n) => expect.test(n)) : !notes.length; if (!ok) bad++; console.log(ok ? 'ok  ' : 'FAIL', name, ok ? '' : JSON.stringify(notes));
}
const ONE = 'layout(location = 0) out vec4 c;', read = (type, call) => `uniform highp ${type} a; ${ONE}\nvoid main() { c = vec4(${call}); }`;
const plain = read('sampler2D', 'texture(a, vec2(0.0))'), whole = read('usampler2D', 'texelFetch(a, ivec2(0), 0)'), shadow = read('sampler2DShadow', 'texture(a, vec3(0.0))');
run('a colour texture', null, plain, ({ gl, tex, set }) => { tex(3, gl.TEXTURE_2D, gl.RGBA8); set('a', 3); });
run('whole numbers for usampler2D', null, whole, ({ gl, tex }) => tex(0, gl.TEXTURE_2D, gl.R32UI));
run('depth with comparison', null, shadow, ({ gl, tex }) => tex(0, gl.TEXTURE_2D, gl.DEPTH_COMPONENT24, true));
run('depth read as a number', null, plain, ({ gl, tex }) => tex(0, gl.TEXTURE_2D, gl.DEPTH_COMPONENT24));
run('a colour for usampler2D', /wants whole/, whole, ({ gl, tex }) => tex(0, gl.TEXTURE_2D, gl.RGBA8));
run('whole numbers for sampler2D', /wants numbers/, plain, ({ gl, tex }) => tex(0, gl.TEXTURE_2D, gl.RGBA16UI));
run('depth without comparison for a shadow sampler', /wants depth/, shadow, ({ gl, tex }) => tex(0, gl.TEXTURE_2D, gl.DEPTH_COMPONENT24));
run('depth with comparison for sampler2D', /gives depth/, plain, ({ gl, tex }) => tex(0, gl.TEXTURE_2D, gl.DEPTH_COMPONENT24, true));
run('two kinds of samplers on one unit', /different kinds/, `uniform sampler2D a; uniform samplerCube b; ${ONE}\nvoid main() { c = texture(a, vec2(0.0)) + texture(b, vec3(0.0)); }`, () => {});
run('reads its own target', /colour target 0 of this draw/, plain, ({ gl, tex, targets }) => { const x = tex(0, gl.TEXTURE_2D, gl.RGBA8); targets([x]); });
run('reads another target', null, plain, ({ gl, tex, targets }) => { const y = tex(1, gl.TEXTURE_2D, gl.RGBA8); tex(0, gl.TEXTURE_2D, gl.RGBA8); targets([y]); });
run('an active target that is not written', /target 1 is active/, plain, ({ gl, tex, targets }) => { const l = [1, 2].map((u) => tex(u, gl.TEXTURE_2D, gl.RGBA8)); tex(0, gl.TEXTURE_2D, gl.RGBA8); targets(l); });
run('the same with the target switched off', null, plain, ({ gl, tex, targets }) => { const l = [1, 2].map((u) => tex(u, gl.TEXTURE_2D, gl.RGBA8)); tex(0, gl.TEXTURE_2D, gl.RGBA8); targets(l, [gl.COLOR_ATTACHMENT0, gl.NONE]); });
run('both targets written', null, `layout(location = 0) out vec4 c; layout(location = 1) out vec4 d;\nvoid main() { c = vec4(1.0); d = vec4(0.0); }`, ({ gl, tex, targets }) => targets([1, 2].map((u) => tex(u, gl.TEXTURE_2D, gl.RGBA8))));
console.log(bad ? `${bad} FAILED` : 'all passed'); process.exit(bad ? 1 : 0);
