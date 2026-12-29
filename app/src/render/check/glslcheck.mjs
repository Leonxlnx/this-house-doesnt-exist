// Puts every shader of the render module together exactly as three.js does it (its own WebGLPrograms, with a stand-in for WebGL that only writes down
// the text) and reads it with glsl_types.mjs. No browser, no graphics card, about five seconds, one process:
//   node app/src/render/check/glslcheck.mjs [--level low|medium|best|still] [--no cloth,brushed] [--dump name] [--broken]
// Looks at: names and types, order of declarations, brackets, varyings of both stages, uniforms without a value, more than 16 textures. Not at: the limits of a driver.
// --short looks at the short shader alone (quick.js), a second. --json file writes all texts of both stages. --dump writes the final text of the materials whose name contains the word to app/src/render/check/dump/. --broken makes sure that mistakes are found.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { rolldown } from 'rolldown';
import * as THREE from 'three';
import { WebGLPrograms } from '../../../node_modules/three/src/renderers/webgl/WebGLPrograms.js';
import { ShaderChunk } from '../../../node_modules/three/src/renderers/shaders/ShaderChunk.js';
import { check } from './glsl_types.mjs';
import { levelOf } from '../../core/quality.js';

const HERE = path.dirname(fileURLToPath(import.meta.url)), arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i < 0 ? d : process.argv[i + 1]; };
const LEVEL = levelOf(arg('level', 'best')) ?? 'best', NO = arg('no', ''), DUMP = arg('dump', null), JSON_ = arg('json', null);

// ---------------------------------------------------------------- the module as one file (its JSON imports need the bundler)
const entry = path.join(HERE, '.entry.js'), made = path.join(HERE, '.made.mjs');
const FILES = { glsl: '../glsl.js', patch: '../patch.js', config: '../config.js', wear: '../wear.js', mirrors: '../mirrors.js', waiting: '../waiting.js', ao: '../ao.js', ssr: '../ssr.js', post: '../post.js', taa: '../taa.js', outside: '../outside.js', field: '../lightfield.js', ground: '../groundshade.js', full: '../fullscreen.js', probes: '../probes.js', sky: '../sky.js', quick: '../quick.js', quickglsl: '../quickglsl.js', materials: '../../world/materials.js', batches: '../../world/batches.js' };      // batches.js adds the number of a member to three's text for batches
fs.writeFileSync(entry, Object.entries(FILES).map(([k, f]) => `export * as ${k} from '${f}';`).join('\n'));
let M;
try { const b = await rolldown({ input: entry, external: ['three'], logLevel: 'silent', plugins: [{ name: 'open wear.js', transform: (code, id) => (/[\\/]render[\\/]wear\.js$/.test(id) && /^function mirrorFragment\(/m.test(code) ? { code: `${code}\nexport { mirrorFragment };` } : null) }] }); await b.write({ file: made, format: 'esm', codeSplitting: false }); M = await import(pathToFileURL(made).href); } finally { for (const f of [entry, made]) fs.rmSync(f, { force: true }); }

ShaderChunk.batching_pars_vertex = THREE.ShaderChunk.batching_pars_vertex;      // the programs here come from the sources of three.js, what world/batches.js adds lies in its finished file

// ---------------------------------------------------------------- three without a graphics card
let texts = [];
const gl = new Proxy({ shaderSource: (s, t) => texts.push(t), createShader: () => ({}), createProgram: () => ({}), getExtension: () => null, getShaderParameter: () => true, getProgramParameter: () => true, isContextLost: () => false, getError: () => 0 }, { get: (o, k) => (k in o ? o[k] : /^[A-Z0-9_]+$/.test(String(k)) ? String(k).length : () => null) });
const none = () => {}, rt = { texture: { colorSpace: THREE.NoColorSpace }, isXRRenderTarget: false };
const renderer = { getContext: () => gl, getRenderTarget: () => rt, state: { buffers: { depth: { getReversed: () => false } } }, debug: { checkShaderErrors: false }, shadowMap: { enabled: false, type: 1 }, outputColorSpace: THREE.SRGBColorSpace, toneMapping: 0, xr: {}, info: { programs: [] }, coordinateSystem: 2000, setRenderTarget: none, setClearColor: none, clear: none, render: none, initRenderTarget: none };
const programs = new WebGLPrograms(renderer, { get: () => null }, { has: () => false, get: () => null }, { precision: 'highp', getMaxPrecision: () => 'highp', logarithmicDepthBuffer: false, reversedDepthBuffer: false, isWebGL2: true, vertexTextures: true }, { releaseStatesOfProgram: none }, { numPlanes: 0, numIntersection: 0 });
const many = (n) => Array.from({ length: n }, () => ({})), lights = { sun: [], directional: [], point: many(3), spot: many(2), spotLightMap: [], rectArea: [], hemi: [], sunShadowMap: [], directionalShadowMap: [], pointShadowMap: [], spotShadowMap: [], numSpotLightShadowsWithMaps: 0, numLightProbes: 0 };
const box = new THREE.BoxGeometry(); box.setAttribute('uv1', box.attributes.uv.clone()); const mesh = new THREE.Mesh(box), scene = new THREE.Scene(), batch = new THREE.BatchedMesh(2, 64, 64, new THREE.MeshBasicMaterial());
const GIVEN = new Set('modelMatrix modelViewMatrix projectionMatrix viewMatrix normalMatrix cameraPosition isOrthographic toneMappingExposure receiveShadow batchingTexture batchingIdTexture batchingColorTexture _gl_DrawID'.split(' '));

let count = 0, wrong = 0, most = { units: 0, label: '' }; const seen = new Map();
/** Builds the program of a material as WebGLRenderer does and reads it. */
function look(label, m, o = mesh, given = null) {
  const p = programs.getParameters(m, lights, [], scene, o, []), key = programs.getProgramCacheKey(p); p.uniforms = programs.getUniforms(m); m.onBeforeCompile(p, renderer); texts = []; const own = p.vertexShader + p.fragmentShader; count++;
  if (seen.has(key)) { if (seen.get(key).own !== own) { wrong++; console.log(`BAD  ${label}: another text under the program key of ${seen.get(key).label}`); } return seen.get(key).r; } // three takes the program it has
  programs.acquireProgram(p, key); const [vs, fs_] = texts, V = check(vs, { stage: 'vertex' }), F = check(fs_), errors = [...V.errors.map((e) => ({ ...e, in: 'vertex' })), ...F.errors.map((e) => ({ ...e, in: 'fragment' }))];
  for (const [n, t] of F.ins) if (F.used.has(n) && V.outs.get(n) !== t) errors.push({ in: 'both', line: 0, text: `varying ${t} ${n}: the vertex shader has ${V.outs.get(n) ?? 'none'}` });
  for (const S of [V, F]) for (const [n, t] of S.uniforms) if (S.used.has(n) && !GIVEN.has(n)) { const u = p.uniforms?.[n] ?? given?.[n]; if (!u) { errors.push({ in: 'uniforms', line: 0, text: `${t} ${n} has no value` }); continue; } const a = /^(\w+)\[/.exec(t), v = a ? u.value?.[0] : u.value, want = { vec2: 'Vector2', vec3: 'Vector3|Color', vec4: 'Vector4', mat4: 'Matrix4', mat3: 'Matrix3', float: 'Number', int: 'Number', ivec2: 'Vector2', ivec3: 'Vector3' }[a ? a[1] : t], c = v?.constructor?.name; if (want && v !== null && v !== undefined && !want.split('|').includes(c) && !(Array.isArray(v) || ArrayBuffer.isView(v)) && n !== 'pointLights') errors.push({ in: 'uniforms', line: 0, text: `${t} ${n} is given a ${c}` }); }
  let units = 0; for (const [n, t] of F.uniforms) if (F.used.has(n) && /sampler/i.test(t)) units += Number(/\[(\d+)\]/.exec(t)?.[1] ?? 1);        // WebGL2 promises 16 per fragment shader
  if (units > 16) errors.push({ in: 'fragment', line: 0, text: `${units} textures, 16 are allowed` }); if (units > most.units) most = { units, label };
  if (DUMP && label.includes(DUMP)) { fs.mkdirSync(path.join(HERE, 'dump'), { recursive: true }); fs.writeFileSync(path.join(HERE, 'dump', `${label.replace(/\W+/g, '_')}.frag`), fs_); }
  if (errors.length) { wrong++; console.log(`BAD  ${label}`); for (const e of errors.slice(0, 8)) console.log(`     ${e.in} ${e.line ? `line ${e.line}` : ''}: ${e.text}${e.near ? `   [ ${e.near} ]` : ''}`); }
  const r = { V, F, fs: fs_, vs }; seen.set(key, { own, label, r }); return r;
}

// ---------------------------------------------------------------- the materials of the house
const params = new URLSearchParams(NO ? `no=${NO}` : ''), said = [], sys = { THREE, params, settings: { lmDirectional: false }, quality: LEVEL, report: (w, e) => said.push([w, e]), scene, camera: new THREE.PerspectiveCamera(), events: { on: none, emit: none }, world: { rooms: new Map() }, shot: false };
const tex = (name) => { const t = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); t.name = name; return t; };
const textures = { white: tex('white'), whiteLinear: tex('whiteLinear'), black: tex('black'), flat: tex('flat'), load: async (p) => tex(p) };
const W = M.materials.createMaterials(sys, textures); sys.world.materials = W;
const v3 = () => ({ value: new THREE.Vector3() }), v4 = () => ({ value: new THREE.Vector4() }), many4 = (n) => ({ value: Array.from({ length: n }, () => new THREE.Vector4()) }), t1 = () => ({ value: tex('t') });
const S = M.glsl.PROBE_SLOTS, probeUniforms = { hlProbes: t1(), hlProbeInfo: { value: new THREE.Vector2(512, 6) }, hlPrMin: many4(S), hlPrMax: many4(S), hlPrBMin: many4(S), hlPrBMax: many4(S), hlPrPos: many4(S), hlPrExt: v4(), hlPrN: { value: new Int32Array(2) } };
const shared = { hlMode: { value: 0 }, hlRes: v4(), hlFrame: v4(), hlSunDir: v3(), hlSunColor: v3(), hlDaylight: v3(), hlSceneTex: t1(), hlLamps: { value: new Int32Array(2) }, hlTaps: { value: new Int32Array(4) }, ...probeUniforms, hlShNear: t1(), hlShFar: t1(), hlShNearM: { value: new THREE.Matrix4() }, hlShFarM: { value: new THREE.Matrix4() }, hlShNearP: v4(), hlShFarP: v4(), hlSunR: v3(), hlSunU: v3() };
const patches = new M.patch.MaterialPatch(sys, shared);
// the layer of dust, as wear.js registers it
const src = fs.readdirSync(path.join(HERE, '..')).filter((f) => /^wear.*\.js$/.test(f)).map((f) => fs.readFileSync(path.join(HERE, '..', f), 'utf8')).join('\n'), blank = (t) => (t === 'int' ? 4 : t === 'vec4' ? new THREE.Vector4() : t === 'vec3' ? new THREE.Vector3() : t === 'vec2' ? new THREE.Vector2() : t === 'mat4' ? new THREE.Matrix4() : t === 'float' ? 0 : tex(t));
const WE = Object.fromEntries([...src.matchAll(/uniform\s+(?:highp |mediump )?(\w+)\s+([^;]*uWe[^;]*);/g)].flatMap(([, t, list]) => list.replace(/\$\{[^}]*\}/g, '9').split(',').map((x) => { const [, n, a] = /(\w+)\s*(\[)?/.exec(x); return [n, { value: a ? Array.from({ length: 32 }, () => blank(t)) : blank(t) }]; })));
const KINDS = new Set(['standard', 'fabric', 'glass', 'screen']), worn = (i) => LEVEL !== 'low' && !NO.split(',').includes('wear') && KINDS.has(i.type) && i.mode !== 'env' && !i.def.far;
W.addPatch({ id: 'wear', order: 5, key: (m, i) => (worn(i) ? 1 : 0), defines: (m, i) => (worn(i) ? { HS_WEAR: '' } : null), uniforms: (m, i) => (worn(i) ? WE : null), vertex: (s, m, i) => (worn(i) ? M.wear.wearVertex(s) : s), fragment: (s, m, i) => (worn(i) ? M.wear.wearFragment(s) : s) });
patches.configure(M.config.QUALITY[LEVEL]);
W.define({
  wall: { type: 'standard', color: [0.8, 0.8, 0.8] }, oak: { type: 'standard', col: 'a', nrm: 'b', orm: 'c', clearcoat: 0.3 }, hedge_steel: { type: 'standard', metal: 1, nrm: 'b', orm: 'c', rough: [0.2, 0.3], anisotropy: 0.85 }, steel_coat: { type: 'standard', metal: 1, anisotropy: 0.7, clearcoat: 0.5 },
  sofa: { type: 'fabric', col: 'a' }, living_curtain: { type: 'fabric', col: 'a', double: true }, lamp_shade: { type: 'fabric', emissive: [1, 0.8, 0.5], strength: 2 }, cloth_plain: { type: 'fabric', translucency: 0.3, sheen: 0 }, cloth_cut: { type: 'fabric', translucency: 0.2, alpha: true },
  pane: { type: 'glass' }, tumbler: { type: 'glass', thin: false }, water: { type: 'water' }, leaf: { type: 'foliage', col: 'a', translucency: 0.3 }, tv: { type: 'screen', rough: 0.1 }, tv_on: { type: 'screen', rough: 0.3, emit: 'x' }, sticker: { type: 'decal', col: 'a', opacity: 0.8 }, bulb: { type: 'emissive', emissive: [1, 1, 1], strength: 5 }, glass_mirror: { type: 'mirror' }, gem: { type: 'standard', ior: 1.8 },
  shade_full: { type: 'fabric', col: 'a', nrm: 'b', orm: 'c', emit: 'd', strength: 1, translucency: 0.3, double: true }, shade_wide: { type: 'fabric', emissive: [1, 0.8, 0.5], strength: 1, glow: [0.128, 0.2], size: [0.4, 0.3] }, shade_even: { type: 'fabric', emissive: [1, 0.8, 0.5], strength: 1, glow: false }, steel_full: { type: 'standard', metal: 1, col: 'a', nrm: 'b', orm: 'c', emit: 'd', strength: 1, anisotropy: 0.7, clearcoat: 0.4 },
});
await Promise.all(W.names().map((n) => W.ready(n)));
const grid = () => ({ uShTex: t1(), uShTexB: t1(), uShO: v3(), uShI: v3(), uShN: v3(), uShOB: v3(), uShIB: v3(), uShNB: v3(), uShPlane: v4() }), room = { key: 'r', room: 'r', groups: [], lm: { uLmSky: t1(), uLmSkyK: v3(), uLmGrp: t1(), uLmLv: v4(), uLmLin: { value: new THREE.Vector2() } }, probes: grid() };
const result = {}, QL = (x) => x.quickglsl.QUICK_VERTEX.length + x.quickglsl.QUICK_FRAGMENT.length;
// the short shader, for every kind of thing and material (quick.js)
{
  const Q = M.quick, P = Q.Quick.prototype, crowd = new THREE.BatchedMesh(2, 64, 64, new THREE.MeshBasicMaterial()), many_ = new THREE.InstancedMesh(box, null, 2), vecs = () => many4(6); crowd.setColorAt(crowd.addInstance(crowd.addGeometry(box)), new THREE.Vector4(1, 0, 0, 1));
  const me = { shared, sys: { ...sys, lights: { open: room }, world: { textures } }, lamps: { qLampP: vecs(), qLampC: vecs(), qLampD: vecs() }, raw: P.raw, veil: P.veil, sheet: () => ({ p: { programs: new Map() } }), master: () => ({ p: { programs: new Map() } }), renderer: { properties: { get: () => ({}) } } }, fars = { uHsFarCol: t1(), uHsFarNrm: t1(), uHsFarOrm: t1(), uHsFarTab: t1() };
  const list = [['wall', 0], ['leaf', 0], ['oak', 1], ['leaf', 1], ['oak', 2], ['leaf', 2], ['oak', 3], ['leaf', 3], ['tv', 0]]; W.define({ 'far:short': { color: [1, 1, 1], type: 'standard', metal: 1, far: fars }, 'far:shortleaf': { color: [1, 1, 1], type: 'foliage', metal: 1, far: fars } }); list.push(['far:short', 2], ['far:shortleaf', 2], ['pane', 0], ['pane', 1], ['tumbler', 0], ['tumbler', 2], ['water', 3], ['sticker', 0], ['sticker', 1], ['sticker', 2]);
  for (const [n, k] of list) for (const mode of ['lm', 'env']) {
    const m = W.get(n, { mode, light: mode === 'env' ? null : room }), card = { m, from: m, info: m.userData.hs, short: [], sheer: { glass: 'pane', water: 'pane', decal: 'print' }[m.userData.hs.type] ?? null }, q = P.make.call(me, card, k); P.dress.call(me, card, q);
    const r = look(`short ${n} ${k} ${mode}`, q, k < 3 ? crowd : many_);      // mesh, batch and batch with colours share the program of the last one (qKind)
    if (r.F.used.has('qMap') === n.startsWith('far')) { wrong++; console.log(`BAD  short ${n}: the wrong pictures`); }
  }
  console.log(`short shader: ${QL(M)} characters without its includes`); if (process.argv.includes('--short')) { if (JSON_) fs.writeFileSync(JSON_, JSON.stringify([...seen.values()].map((x) => ({ label: x.label, vs: x.r.vs, fs: x.r.fs })))); console.log(`${count} shaders, ${seen.size} different programs, ${wrong} with problems`); process.exit(wrong ? 1 : 0); }
}
for (const n of W.names().filter((x) => !x.startsWith('far:'))) for (const mode of ['lm', 'probe', 'env']) {      // far: such a material exists only in the batches of world/distant.js, below. A single thing never has it
  const m = W.get(n, { mode, light: mode === 'env' ? null : room }), r = look(`${n} ${mode}`, m); result[`${n} ${mode}`] = r; if (mode !== 'env' && /oak|curtain|steel$/.test(n)) look(`${n} ${mode} batched`, W.batched(m), batch); }
// what stands far away: many materials in one batch (world/distant.js)
{
  const far = { uHsFarCol: t1(), uHsFarNrm: t1(), uHsFarOrm: t1(), uHsFarTab: t1() }, base = { color: [1, 1, 1], tint: [1, 1, 1], rough: 1, metal: 1, far }, crowd = new THREE.BatchedMesh(2, 64, 64, new THREE.MeshBasicMaterial()); crowd.setColorAt(crowd.addInstance(crowd.addGeometry(box)), new THREE.Vector4(1, 0, 0, 1));
  W.define({ 'far:plain': { ...base, type: 'standard' }, 'far:cloth': { ...base, type: 'fabric', sheen: 1, sheenRough: 0.5 }, 'far:leaf': { ...base, type: 'foliage', alphaTest: 0.45 } }); await Promise.all(['plain', 'cloth', 'leaf'].map((n) => W.ready(`far:${n}`)));
  for (const n of ['plain', 'cloth', 'leaf']) for (const mode of ['lm', 'probe', 'env']) { const r = look(`far ${n} ${mode}`, W.get(`far:${n}`, { mode, light: mode === 'env' ? null : room }), crowd), used = r.F.used; for (const x of ['uHsFarCol', 'uHsFarNrm', 'uHsFarOrm']) if (!used.has(x)) { wrong++; console.log(`BAD  far ${n} ${mode}: ${x} is not in use`); } for (const x of ['map', 'normalMap', 'roughnessMap', 'uHsLeaf', 'uHsOrm']) if (used.has(x)) { wrong++; console.log(`BAD  far ${n} ${mode}: ${x} is in use`); } }
}
// materials that other modules bring along
const own = (label, m, opts, o) => { patches.patch(m, opts); look(label, m, o); };
own('own standard', new THREE.MeshStandardMaterial(), null); own('own physical', new THREE.MeshPhysicalMaterial({ clearcoat: 1, sheen: 1 }), { type: 'standard' }); own('own cloth', new THREE.MeshStandardMaterial({ side: THREE.DoubleSide }), { type: 'fabric', translucency: 0.3, uniforms: { probeSH: { value: Array.from({ length: 9 }, () => new THREE.Vector3()) } } });
own('own brushed, no picture', new THREE.MeshStandardMaterial({ metalness: 1 }), { aniso: 0.8 }); own('own basic', new THREE.MeshBasicMaterial(), null); own('own glass', new THREE.MeshPhysicalMaterial({ transparent: true }), { type: 'glass', thin: false });

// ---------------------------------------------------------------- mirrors, the room to come, full-screen passes
const outside = new M.outside.Outside(sys), mirrors = new M.mirrors.Mirrors(renderer, sys, shared, probeUniforms, outside), pane = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshStandardMaterial()); mirrors.add(pane); look('mirror', pane.material);
{ // with the prints of wear.js, and as guard.js leaves it when the garden in it does not build
  const m = pane.material, was = m.fragmentShader, worn_ = M.wear.mirrorFragment?.(was); if (worn_) { m.fragmentShader = worn_; Object.assign(m.uniforms, WE); const r = look('mirror with prints', m); if (outside && !NO.split(',').includes('mirrorout') && /texture2D\( uTex, w/.test(r.fs)) { wrong++; console.log('BAD  mirror with prints: a print shows the garden without holding it back'); } m.fragmentShader = was; } else { wrong++; console.log('BAD  wear.js finds no place for prints in the mirror'); }
  mirrors.leaveOut('mirrorout'); look('mirror, garden left out', m);
}
const waiting = new M.waiting.Waiting({ ...sys, world: { plan: { rooms: new Map([['x', { boxes: [new THREE.Box3(new THREE.Vector3(0, -0.3, 0), new THREE.Vector3(4, 2.9, 5))] }]]) }, rooms: new Map([['x', { loaded: false }]]) } }, renderer);
if (waiting.on) { waiting.missing.push('x'); waiting.show(); look('room to come', waiting.material); }
const FS = new M.full.Fullscreen(renderer), field = new M.field.LightField(sys), ground = new M.ground.GroundShade(renderer, FS, sys, field), blue = tex('blue');
const ao = new M.ao.AmbientOcclusion(FS, blue, field, ground, outside), post = new M.post.Post(FS, renderer, blue), temporal = new M.taa.Temporal(FS, renderer), ssr = new M.ssr.Reflections(FS, blue, probeUniforms, outside);
ao.noContact = NO.split(',').includes('contact'); ao.configure(M.config.QUALITY[LEVEL]);
for (const [k, m] of Object.entries({ 'ao depth': ao.depth, gtao: ao.gtao, 'ao blur': ao.blur, composite: ao.composite, down: post.down, up: post.up, meter: post.meter, split: post.split, fusion: post.blend, guide: post.guide, final: post.final, 'ground add': ground.add, temporal: temporal.resolve, reflections: ssr.material })) if (m) look(k, m);

// ---------------------------------------------------------------- does it find mistakes? is what should be there, there?
if (process.argv.includes('--broken')) {
  const good = result['living_curtain lm'].fs; let miss = 0; const gone = (what, a, b) => { if (!good.includes(a)) { console.log('??   no place for', what); miss++; return; } const n = check(good.replace(a, () => b)).errors.length; if (!n) miss++; console.log(n ? 'found ' : 'MISSED', what); };
  gone('a name nobody declared', 'uniform float hlCloth;', ''); gone('int with float', '( 1.0 - hlCloth )', '( 1 - hlCloth )'); gone('a missing bracket', 'irradiance = mix( irradiance, PI * hlOther', 'irradiance = mix( irradiance, ( PI * hlOther'); gone('vec4 into vec3', 'vec3 hlOther = hsProbe', 'vec4 hlOther = hsProbe'); gone('wrong arguments', 'hsProbe( vHsW, - hsNg )', 'hsProbe( vHsW )'); gone('twice declared', 'float hlVis = hlSunShadow', 'float hlVis = 0.0; float hlVis = hlSunShadow'); gone('a #if that never ends', '#ifdef HL_CLOTH', '#ifdef HL_CLOTH\n#ifdef HL_CLOTH'); if (miss) wrong++;
}
const want = (label, word, on) => { const has = result[label].F.used.has(word); if (has !== on) { wrong++; console.log(`BAD  ${label}: ${word} should ${on ? '' : 'not '}be in use`); } }, off = new Set(NO.split(','));
for (const mode of ['lm', 'probe', 'env']) { want(`living_curtain ${mode}`, 'hlCloth', !off.has('cloth')); want(`sofa ${mode}`, 'hlCloth', false); want(`hedge_steel ${mode}`, 'hlBrushedVD', !off.has('brushed')); want(`wall ${mode}`, 'hlBrT', false); want(`lamp_shade ${mode}`, 'hlGlow', !off.has('glow')); want(`shade_wide ${mode}`, 'hlGlow', !off.has('glow')); want(`shade_even ${mode}`, 'hlGlow', false); want(`shade_full ${mode}`, 'hlGlow', false); want(`living_curtain ${mode}`, 'hlWeave', !off.has('cloth')); want(`pane ${mode}`, 'hlBow', !off.has('panes')); want(`tumbler ${mode}`, 'hlBow', false); }
for (const [w, e] of said) { wrong++; console.log('BAD  reported:', w, e?.message ?? e); }
if (JSON_) fs.writeFileSync(JSON_, JSON.stringify([...seen.values()].map((x) => ({ label: x.label, vs: x.r.vs, fs: x.r.fs }))));      // all texts, for measuring how long the driver needs for them
console.log(`${LEVEL}${NO ? ` without ${NO}` : ''}: ${count} shaders, ${seen.size} different programs, ${wrong} with problems, at most ${most.units} textures (${most.label})`);
process.exitCode = wrong ? 1 : 0;
