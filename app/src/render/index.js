// The renderer. One frame: sun shadows, room reflections and mirror (only what changed) -> opaque picture into three targets ->
// ambient occlusion on the indirect light -> transparent things -> temporal resolve -> exposure, local tone mapping, canvas.
// API and rules for other modules: README.md in this folder.
import * as THREE from 'three';
import { QUALITY, PRESETS, LEVELS, BORROW, LITE, levelOf, sunDir, without } from './config.js';
import { Pace } from './pace.js';
import { Fullscreen, fsMaterial, target, passes } from './fullscreen.js';
import { blueNoiseTexture } from './noise.js';
import { GpuTimer } from './gputimer.js';
import { SunShadows, proxyOf, followMesh } from './shadows.js';
import { SceneIndex } from './sceneindex.js';
import { MaterialPatch } from './patch.js';
import { Probes } from './probes.js';
import { Mirrors } from './mirrors.js';
import { Sky } from './sky.js';
import { LightField } from './lightfield.js';
import { GroundShade } from './groundshade.js';
import { Outside } from './outside.js';
import { AmbientOcclusion } from './ao.js';
import { Reflections } from './ssr.js';
import { Temporal, RECTS } from './taa.js';
import { Post } from './post.js';
import { Waiting } from './waiting.js';
import { Guard } from './guard.js';
import { LaterShaders } from './latershaders.js';
import { Quick } from './quick.js';
import { Straight } from './straight.js';
import { wanted, install, packed, Apart } from './onepicture.js';

const smooth = (t) => t * t * (3 - 2 * t);
const pause = () => new Promise((r) => setTimeout(r, 0));

// Order of the opaque things: by shader, then by material (three.js: by material alone), but walls, floors and ceilings after everything that stands in front of them.
// Their pixels are the expensive ones (light maps, sun, reflections), and what is hidden is not shaded. Measured on S05: 15.6 -> 11.9 ms.
const SHELL = 2.5;                                 // metres of radius from which a mesh counts as part of the shell
const isShell = (o) => (o.hsRec !== undefined && !o.isBatchedMesh && o.hsRec.radius > SHELL ? 1 : 0);
const progOf = (x) => { const p = x.material.hsProg ?? 0; return p !== 1 ? p : x.object.isBatchedMesh ? 2 : 1; };       // 1: the short shader, which is another one for batches (quick.js)
const shellLast = (a, b) => a.groupOrder - b.groupOrder || a.renderOrder - b.renderOrder || isShell(a.object) - isShell(b.object) || progOf(a) - progOf(b) || a.material.id - b.material.id || (a.z < b.z ? -1 : a.z > b.z ? 1 : a.id - b.id);      // z by comparison: a returned difference is a new number object per call

export function createRender(sys) {
  const renderer = new THREE.WebGLRenderer({
    canvas: sys.canvas, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!sys.shot,
  });
  renderer.autoClear = false;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.shadowMap.enabled = false;
  renderer.setClearColor(0x000000, 0);
  renderer.setOpaqueSort(shellLast);
  // three.js holds the pictures of both stages against the limit of the fragment stage alone (16). A batch has up to three in the vertex stage, so 14 + 3 made it write a warning into the
  // console for every such draw, thirty times a picture. The card allows 16 per stage and at least 32 together (WebGL 2). Only that warning reads the number.
  { const gl = renderer.getContext(), both = gl.getParameter(gl.MAX_COMBINED_TEXTURE_IMAGE_UNITS); if (both > renderer.capabilities.maxTextures) renderer.capabilities.maxTextures = both; }
  // Numbers that are the same all over a triangle ("flat": colour, row in a table) are read from its last corner in OpenGL and from its first in Direct3D. For that alone the browser (ANGLE) sent every triangle of the house
  // through a geometry shader of its own, built at the first draw of each program. Ours are the same at all three corners, so the first one will do: opaque pass on the card 40.9 -> 31.5 ms (S05), 24.0 -> 17.8 (S09), thrown
  // by lot in one page, 27 Dec 22:43. '?no=firstcorner' is the old way
  { const gl = renderer.getContext(), first = () => { if (without(sys).has('firstcorner')) return; const x = gl.getExtension('WEBGL_provoking_vertex'); x?.provokingVertexWEBGL(x.FIRST_VERTEX_CONVENTION_WEBGL); }; first(); sys.canvas.addEventListener?.('webglcontextrestored', first); }
  sys.renderer = renderer;
  // everything solid is written into ONE picture of whole numbers and taken apart by a small pass: Direct3D builds a shader with three outputs twice, the second time inside the picture (onepicture.js)
  const single = wanted(sys); if (single) install(renderer.getContext());

  const tries = new Set((sys.params?.get?.('try') ?? '').split(','));          // what is not switched on for everybody yet
  const known = (name) => levelOf(name, sys.shot) ?? (sys.shot ? 'still' : 'best'); let level = known(sys.quality), q = QUALITY[level];
  let W = 1, H = 1, w = 1, h = 1, scale = 1, frame = 0, main = null, solid = null, lit = null, sceneCopy = null;
  let lightHash = 0, lightBusy = 0, converging = false, snap = 3, probeWait = 0, quiet = 0, rays = 0, bias = 0, behind = 0, crisp = 1;
  const view = { w: 1, h: 1, dpr: 1 };
  let stale = false;                                                          // what is averaged is a still, see render()

  const fs = new Fullscreen(renderer), apart = single ? new Apart(fs) : null, blue = blueNoiseTexture(), timer = new GpuTimer(renderer);
  const shared = {
    hlMode: { value: 0 }, hlRes: { value: new THREE.Vector4(1, 1, 1, 1) }, hlFrame: { value: new THREE.Vector4(0, 0, 0, 1) },
    hlSunDir: { value: new THREE.Vector3(0, 1, 0) }, hlSunColor: { value: new THREE.Vector3() }, hlDaylight: { value: new THREE.Vector3(1, 1, 1) }, hlSceneTex: { value: null }, hlLamps: { value: new Int32Array(2) }, hlTaps: { value: new Int32Array([8, 8, 7, 0]) },
  };
  const sky = new Sky(renderer, fs, shared), probes = new Probes(renderer, sys, fs, sky, shared);
  Object.assign(shared, probes.uniforms);
  let index = null;
  const shadows = new SunShadows(renderer, sys, { get entries() { return index.entries; }, get dynamics() { return index.dynamics; }, get byMesh() { return index.byMesh; }, get moved() { return index.moved; }, get changed() { return index.changed; }, get staticVersion() { return index.staticVersion; }, get dynamicVersion() { return index.dynamicVersion; }, sphere: (e) => index.sphere(e) });
  Object.assign(shared, shadows.uniforms);
  const patches = new MaterialPatch(sys, shared);
  // dust, smudges and scratches (lane D): one more material patch, '?no=wear' leaves it out. Loaded apart, so that a mistake in it costs only the dust
  if (!patches.off.has('wear')) import('./wear.js').then((m) => m.createWear(sys)).catch((e) => sys.report?.('wear', e));
  index = new SceneIndex(sys, (m) => patches.patch(m));
  const outside = new Outside(sys), mirrors = new Mirrors(renderer, sys, shared, probes.uniforms, outside), field = new LightField(sys), ground = new GroundShade(renderer, fs, sys, field), ao = new AmbientOcclusion(fs, blue, field, ground, outside), ssr = new Reflections(fs, blue, probes.uniforms, outside), temporal = new Temporal(fs, renderer), post = new Post(fs, renderer, blue);
  const own = { plain: false, off: patches.off.has('pace'), depth: patches.off.has('depthfirst') ? 'never' : tries.has('depthfirst') ? 'always' : 'auto', crisp: !patches.off.has('crisp') };         // off: the size stays as it is, plain: a photo with the numbers of the level (tests), depth: when the depth comes before the picture (pace.js, tight)
  if (patches.off.has('direct')) fs.direct = false;
  const pace = new Pace(q), waiting = new Waiting(sys, renderer), guard = new Guard(sys, renderer, patches, mirrors);
  const later = new LaterShaders(sys, renderer, () => index.entries, () => solid, (m) => { if (m.userData.hs) sys.world.materials.redefine(m); });
  ao.noContact = patches.off.has('contact');
  const glassScene = new THREE.Scene(), quick = patches.off.has('quick') ? null : new Quick(sys, renderer, shared, () => solid, () => index.lights, glassScene); index.quick = quick; if (quick) { quick.depth = own.depth === 'always' || sys.shot; quick.panes = !patches.off.has('quickglass'); quick.meet = (m) => index.patchOne(m); quick.stray = (o) => { const e = index.byMesh.get(o); if (e) { index.raws[e.at] = o.material; index.dress(e); } else index.again(o); }; }
  // what has the short shader is drawn without three.js in between (straight.js, '?no=straight': as before). Not for stills: there it saves nothing
  if (quick && !sys.shot && !patches.off.has('straight')) { quick.straight = new Straight(sys, renderer, quick, () => fs.textures, [shared, quick.lamps]); quick.straight.start(); }
  const eye = { vp: temporal.thisVP, inverse: temporal.inverse, z: 1, every: 2 }; post.half = !patches.off.has('halfpost');
  if (patches.off.has('outcurve')) post.meter.uniforms.uShadeOut.value = 0;
  const copy = fsMaterial('copy', 'uniform sampler2D uSrc; void main() { o0 = vec4( textureLod( uSrc, vUv, 0.0 ).rgb, 1.0 ); }', { uSrc: { value: null } });
  sys.scene.add(sky.mesh);

  // ------------------------------------------------------------------ time of day
  const daylight = { daylight: 1, tint: new THREE.Color(1, 1, 1) };           // read by src/world/light.js every frame
  const time = { from: 'afternoon', to: 'afternoon', t: 1, seconds: 0, dirs: {}, sh: {}, ready: false, settled: false, name: 'afternoon' };
  let skyJob = Promise.resolve(), skyTerms = null;

  function prepareSky() {
    if (time.ready || !sys.world.manifest) return;
    time.ready = true;
    const s = sys.world.manifest.sky || {}, p = PRESETS.afternoon;
    if (s.sunColor) p.sun = [0, 1, 2].map((i) => (s.sunColor[i] ?? 1) * (s.sunIntensity ?? 4));
    for (const [name, preset] of Object.entries(PRESETS)) time.dirs[name] = sunDir(preset.azimuth, preset.altitude, new THREE.Vector3()).normalize();
    if (sys.world.toSun) time.dirs.afternoon.copy(sys.world.toSun).normalize();
    if (s.hdr) {
      const url = /^(\/|https?:)/.test(s.hdr) ? s.hdr : `/build/${s.hdr}`;
      skyJob = sky.load(url, s.gain ?? s.skyIntensity ?? 1, THREE.MathUtils.degToRad(s.turn ?? s.rotation ?? 0)).then(() => { time.sh = {}; placeSky(); newSky(); }).catch((e) => sys.report('sky photo', e));
    }
  }
  function placeSky() {
    sky.setSlot('A', time.from, PRESETS[time.from], time.dirs[time.from]);
    sky.setSlot('B', time.to, PRESETS[time.to], time.dirs[time.to]);
    for (const [name, mix] of [[time.from, 0], [time.to, 1]]) if (!time.sh[name]) { sky.uniforms.uMix.value = mix; time.sh[name] = sky.irradiance(); }
  }
  /** The sky looks different now: reflections outdoors and in all rooms follow. */
  function newSky() { time.settled = false; applyTime(0); probes.captureSky(); probes.invalidate(); forget(true); temporal.reset(); snap = 3; }
  /**
   * The pictures of the rooms are from another time of day: a bright garden stood in the windows of the night for 8 to 20 seconds. They count as not taken (glass and floors then show the light that
   * falls on them, as in a room that has just come in), and those in sight are taken first, a view in every other picture instead of every tenth. again: take them now, not only forget them.
   */
  function forget(again) { if (sys.shot || converging) return; for (const p of [...probes.list, ...probes.exterior]) { p.again = false; p.waitUntil = 0; if (again) p.state = 0; } probes.uniforms.hlPrExt.value.x = probes.uniforms.hlPrExt.value.y = 0; if (again) { probes.job = null; probes.rest = 0; } }

  function setTime(name, seconds = 2) {
    if (!PRESETS[name]) return;
    prepareSky();
    if (!time.ready) { time.name = time.from = time.to = name; return; }
    time.from = time.t < 0.5 ? time.from : time.to; time.to = name; time.name = name; time.t = seconds > 0 ? 0 : 1; time.seconds = seconds; time.settled = false;
    placeSky();
    if (time.t === 1) newSky(); else applyTime(0);
  }

  function applyTime(dt) {
    if (!time.ready) { prepareSky(); if (!time.ready) return false; placeSky(); newSky(); }
    if (time.settled) return false;
    const was = time.t;
    if (time.t < 1) time.t = Math.min(1, time.t + dt / Math.max(time.seconds, 0.01));
    const k = smooth(time.t), a = PRESETS[time.from], b = PRESETS[time.to];
    // the sun fades out where it was and comes up where it will be: its shadows never sweep through the rooms
    const second = time.t >= 0.5; if (second && was < 0.5 && time.from !== time.to) forget(false);
    const p = second ? b : a, power = time.from === time.to ? 1 : smooth(Math.abs(1 - 2 * time.t));
    shared.hlSunDir.value.copy(time.dirs[second ? time.to : time.from]);
    shared.hlSunColor.value.set(p.sun[0] * power, p.sun[1] * power, p.sun[2] * power);
    sky.uniforms.uMix.value = k;
    sky.uniforms.uStars.value = a.stars + (b.stars - a.stars) * k;
    daylight.daylight = a.daylight * (b.daylight / a.daylight) ** k;
    daylight.tint.setRGB(...[0, 1, 2].map((i) => a.tint[i] + (b.tint[i] - a.tint[i]) * k));
    shared.hlDaylight.value.set(daylight.tint.r, daylight.tint.g, daylight.tint.b).multiplyScalar(daylight.daylight);
    post.presetEv = a.ev + (b.ev - a.ev) * k;
    post.dim = 1 - Math.min(1, Math.max(0, (daylight.daylight - 0.15) / 0.85));
    const A = time.sh[time.from], B = time.sh[time.to];
    if (A && B) { skyTerms = A.map((v, i) => v + (B[i] - v) * k); sys.world.materials.setSky(skyTerms); }
    if (was < 1 && time.t === 1) { probes.captureSky(); probes.invalidate(); forget(true); }
    time.settled = time.t === 1 && !!skyTerms;
    return was < 1;
  }

  // ------------------------------------------------------------------ sizes and quality
  function resize(cw = innerWidth, ch = innerHeight, dpr = Math.min(devicePixelRatio || 1, sys.settings.dpr)) {
    view.w = cw; view.h = ch; view.dpr = dpr;
    const px = cw * ch * dpr * dpr, r = !sys.shot && px > q.outPixels ? dpr * Math.sqrt(q.outPixels / px) : dpr;
    renderer.setPixelRatio(r); renderer.setSize(cw, ch, false);
    W = renderer.domElement.width; H = renderer.domElement.height;
    post.resize(W, H);
    buffers();
  }
  function buffers() {
    const s = converging || sys.shot ? 1 : scale; bias = Math.max(0, Math.round((q.lod - Math.log2(s)) * 32)); shared.hlTaps.value[3] = bias; post.sharp = 1 + 1.2 * (1 / s - 1);
    w = Math.max(8, Math.round(W * s)); h = Math.max(8, Math.round(H * s));
    if (lit) { lit.depthTexture = null; lit.dispose(); }
    if (main) { main.depthTexture.dispose(); main.dispose(); if (solid !== main) { solid.depthTexture = null; solid.dispose(); } }
    if (sceneCopy) { sceneCopy.dispose(); sceneCopy = null; }
    const depth = new THREE.DepthTexture(w, h, THREE.UnsignedIntType);
    depth.minFilter = depth.magFilter = THREE.NearestFilter; depth.name = 'depth';
    main = target(w, h, { count: 3, filter: THREE.NearestFilter, name: 'main' });
    if (single) { solid = packed(w, h, depth); const m = main; main = { textures: m.textures, texture: m.texture, depthTexture: depth, apart: m, dispose: () => m.dispose() }; } else { solid = main; main.depthBuffer = true; main.depthTexture = depth; }
    main.textures[2].type = THREE.UnsignedByteType;
    lit = target(w, h, { filter: THREE.LinearFilter, name: 'lit' });
    lit.depthBuffer = true; lit.depthTexture = depth;
    renderer.initRenderTarget(solid); if (single) renderer.initRenderTarget(main.apart); renderer.initRenderTarget(lit);
    ao.resize(w, h); ssr.resize(w, h); temporal.resize(w, h, W, H); mirrors.resize(w, h);
    shared.hlRes.value.set(w, h, 1 / w, 1 / h);
    api.compileTarget = solid;
  }
  function setQuality(name) {
    level = known(name); q = QUALITY[level]; pace.start(q); scale = pace.rung.scale; numbers();
    patches.configure(q); shadows.configure(q); probes.configure(q); mirrors.configure(q); quick?.configure(q);
    if (main) resize(view.w, view.h, Math.min(devicePixelRatio || 1, sys.settings.dpr));
    probes.invalidate(); temporal.reset();
  }
  /** The numbers in use: those of the level, without what pace.js leaves out at the smallest size, or with what a photo borrows from the stills. Nothing is built or made again for them. */
  function numbers() {
    const photo = converging && !sys.shot && level !== 'still' && !own.plain; q = { ...QUALITY[level], ...(pace.rung.lite && !converging ? LITE : null) }; if (photo) for (const k of BORROW) q[k] = QUALITY.still[k];
    shared.hlTaps.value.set([q.shBlock, q.shFilter, q.brushed, bias]); ao.configure(q); post.configure(q); if (sceneCopy) { sceneCopy.dispose(); sceneCopy = null; }
  }

  // The size of the picture follows the card (pace.js): the time of a whole picture on the card now and then, beside what the page needs for one. New sizes are new buffers, no shader and no
  // room picture; what has been averaged stays, because it has the size of the canvas.
  timer.onFrame = (ms) => {
    if (sys.shot || converging) return; const c = sys.loop?.cpu, page = c ? c.fixed + c.update + c.late + c.render : 0, lite = pace.rung.lite; if (quick && own.depth === 'auto') quick.depth = pace.tight(ms, page); if (own.off || !pace.look(ms, page, c ? c.render : 0)) return;
    if (pace.rung.lite !== lite) numbers(); if (pace.rung.scale !== scale) { scale = pace.rung.scale; buffers(); }
  };

  // ------------------------------------------------------------------ light changes
  /** True while lamps, daylight or small lights change: the picture may not be averaged then. */
  function lightsChanged() {
    let s = daylight.daylight * 7.3 + daylight.tint.r + shared.hlSunColor.value.y * 3.1, k = 0;
    if (sys.lights && sys.lights.groups) for (const g of sys.lights.groups.values()) { k++; if (g.carried !== false) s += g.level * (1 + k * 0.37); }      // the signal lamp of a dishwasher lights nothing but itself: its screen area is enough
    for (const l of index.lights) { if (!(l.intensity > 0)) continue; const e = l.matrixWorld.elements; s += l.intensity * (l.color.r + 1.7 * l.color.g + 2.3 * l.color.b) * (1 + e[12] * 0.31 + e[13] * 0.77 + e[14] * 0.53); }
    const changed = Math.abs(s - lightHash) > 1e-6 * (1 + Math.abs(s));
    lightHash = s;
    return changed;
  }
  /** How many of the small lamps a shader has to look at: up to the last one that shines. The loop in glsl.js ends there, by day at once. A lamp that hangs below something else may have another number in three's list: then all. */
  function countLamps() {
    let p = 0, s = 0, np = 0, ns = 0, all = false;
    for (const l of index.lights) { if (l.parent !== sys.scene) all = true; if (l.isSpotLight) { ns++; if (l.intensity > 0) s = ns; } else if (l.isPointLight) { np++; if (l.intensity > 0) p = np; } }
    const n = shared.hlLamps.value; n[0] = all ? 99 : p; n[1] = all ? 99 : s;
  }
  const relit = new Set();
  sys.events.on('light', ({ id }) => {
    // rooms whose baked light contains this group get new reflections once the fade is over
    if (sys.lights && sys.lights.rooms) for (const [room, c] of sys.lights.rooms) if ((c.groups && c.groups.includes(id)) || (c.volume && c.volume.groups && c.volume.groups.has(id))) relit.add(room);
    probeWait = 40;
  });

  // ------------------------------------------------------------------ passes
  const hidden = [], HIDE = new THREE.MeshBasicMaterial({ visible: false }), frustum = new THREE.Frustum(), vp = new THREE.Matrix4(), saved = new THREE.Matrix4(), savedInverse = new THREE.Matrix4();
  glassScene.matrixWorldAutoUpdate = false; HIDE.userData.hlOutputs = true;

  function opaquePass(camera) {
    hidden.length = 0;
    for (const m of index.transparent) if (m.visible) { m.visible = false; hidden.push(m); }
    renderer.setRenderTarget(solid);
    renderer.clear(true, true, false);
    if (quick) quick.solids = quick.fresh = true;
    try { renderer.render(sys.scene, camera); } finally { if (quick) quick.solids = quick.fresh = false; for (const m of hidden) m.visible = true; }
    waiting.draw(camera); if (single) apart.run(solid, solid.depthTexture, main.apart, camera);
  }

  /** The records of the cup a liquid is in (fx/liquid.js). */
  function vesselOf(o) {
    for (const r of sys.fx?.receivers ?? []) if (r.mesh === o) { const l = []; r.node?.traverse?.((n) => { if (n.hsRec) l.push(n.hsRec); }); return l; }
    return null;
  }
  /** Behind the wall, in the cupboard, too small: then what is in it is not seen either. What a batch of glass draws keeps its own answer in `out` (world/batches.js). */
  const unseen = (r) => (r.batched && r.mesh.material?.transparent ? r.out : r.culled);
  /** Effects (the milk in a glass, drops) do not belong to a room: is the room they are in seen, and are they larger than what else is left out? */
  function inSight(e, s, camera) {
    const V = sys.world?.visibility; if (!V?.cameraRoom && !V?.visibleRooms.size) return true;
    if (s.radius * W * 0.64 < 2.5 * sys.settings.minPixels * s.center.distanceTo(camera.position)) return false;      // points of its radius: the milk in a glass eight metres away
    if (e.vessel === undefined || (e.asked = (e.asked ?? 0) + 1) > 300) { e.vessel = vesselOf(e.mesh); e.asked = 0; } if (e.vessel?.length && e.vessel.every(unseen)) return false;
    const at = (e.spot ??= { x: NaN, y: 0, z: 0, room: null }); if (Math.abs(at.x - s.center.x) + Math.abs(at.y - s.center.y) + Math.abs(at.z - s.center.z) > 0.05 || at.x !== at.x) { at.x = s.center.x; at.y = s.center.y; at.z = s.center.z; at.room = sys.world.roomAt(s.center); }
    return at.room === null ? V.visibleOutside : V.visibleRooms.has(at.room);
  }

  /** Glass, water, decals, smoke: drawn over the lit picture with the same depth buffer, from a flat list. */
  function transparentPass(camera) {
    const list = glassScene.children; list.length = 0;
    let refracts = false;
    for (const e of index.clear()) {
      const o = e.mesh; if (!isShown(o)) continue;
      const s = index.sphere(e); if (o.frustumCulled && !frustum.intersectsSphere(s)) continue;
      if (!o.hsRec && s.radius < 1 && !inSight(e, s, camera)) continue;
      const p = e.clear ? followMesh(e.clear, o, true) : (e.clear = proxyOf(o, o.material, true));
      p.material = Array.isArray(o.material) ? o.material.map((m) => (m.transparent ? m : HIDE)) : o.material;
      p.renderOrder = o.renderOrder;
      if (e.refract) refracts = true;
      list.push(p);
    }
    if (!list.length) return;
    for (const l of index.lights) list.push(l);
    if (refracts) {
      // what a tumbler bends is made anew in every second picture, while nothing moves in every eighth: the copy and its sizes cost the card as much as all of the local tone mapping
      const s = q.refractScale, fresh = !sceneCopy; sceneCopy = sceneCopy || target(w * s, h * s, { mips: true, name: 'behind glass' });
      if (fresh || converging || sys.shot || ++behind >= (quiet > 30 ? 8 : 2)) { behind = 0; copy.uniforms.uSrc.value = lit.texture; fs.render(copy, sceneCopy); }
      shared.hlSceneTex.value = sceneCopy.texture;
    }
    renderer.setRenderTarget(lit);
    renderer.render(glassScene, camera);
    list.length = 0;
  }
  /** In the scene and not hidden. The list of index is up to two seconds old: what was taken out since then may be thrown away already (a BatchedMesh without its tables: GL_INVALID_OPERATION, texture format against sampler type). */
  const isShown = (o) => { for (let p = o; p; p = p.parent) { if (!p.visible) return false; if (p === sys.scene) return true; } return false; };
  const rects = Array.from({ length: RECTS }, () => new THREE.Vector4());

  /**
   * How far the picture has moved since the last one, in points of the drawn picture, for something four metres away: in the middle and towards a corner.
   * What runs past is not read sharper than its size asks for: nobody sees it, and every step sharper costs the card (by lot, standing, 28 Dec: everything solid 20.6 -> 19.3 ms in S05, 17.6 -> 15.4 in S09).
   * Half a second after the last movement everything is as sharp as before. '?no=crisp' leaves it always sharp.
   */
  function drift() {
    if (!temporal.moved) return 0; const e = temporal.u.uReproject.value.elements; let far = 0;
    for (let k = 0; k < 2; k++) { const c = k * 0.6, i = 1 / (e[3] * c + e[7] * c + e[11] * eye.z + e[15]), x = (e[0] * c + e[4] * c + e[8] * eye.z + e[12]) * i - c, y = (e[1] * c + e[5] * c + e[9] * eye.z + e[13]) * i - c; far = Math.max(far, Math.abs(x) * w * 0.5, Math.abs(y) * h * 0.5); }
    return far === far ? far : 1e9;
  }

  function render(dt = 0) {
    if (!main) resize();
    const camera = sys.camera;
    frame++;
    timer.beginFrame(!sys.shot && !converging && frame % 6 === 0);
    // the house runs on after a still: that one had the long rays, the running picture may not, and what is left of one in the other is dots along dark lines (cook/lanes/E/glass_floor.md).
    // Not before: a picture without time (dt 0) after converge() is the photo that is being taken (ui/photo.js), and it is to show the whole average
    if (stale && dt > 0 && !converging) { stale = false; temporal.reset(); }
    if (applyTime(dt)) lightBusy = 2;
    index.update(); guard.look();
    if (lightsChanged()) lightBusy = 2; countLamps(); quick?.step(converging ? 10 : undefined);
    if (waiting.update(field.level)) lightBusy = Math.max(lightBusy, 2);

    // things that are drawn from other places first
    const sunny = shared.hlSunColor.value.y > 1e-4;
    if (sunny) shadows.setSun(shared.hlSunDir.value);
    if (shadows.update(camera, sunny, dt, converging || sys.shot) && !converging) lightBusy = Math.max(lightBusy, 2);
    timer.mark('probes');
    if (probeWait > 0 && --probeWait === 0 && relit.size) { probes.invalidate([...relit]); relit.clear(); }
    const captured = probes.shown;
    if (!converging) probes.update(camera, 1, quiet); else probes.update(camera, 0);
    if (probes.shown !== captured) lightBusy = Math.max(lightBusy, 2);

    // sub-pixel offset of this frame
    temporal.begin(camera);
    timer.mark('mirror');
    vp.copy(temporal.thisVP); frustum.setFromProjectionMatrix(vp); index.see(camera, frustum, h * 0.5 / Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2));
    const f = shared.hlFrame.value; f.set((frame * 0.8191725134) % 1, (frame * 0.6710436067) % 1, (frame * 0.5497004779) % 1, 1);
    // nothing has moved and no light has changed for so many pictures: what repeats itself may rest
    if (temporal.moved || lightBusy > 0 || index.stirring) quiet = 0; else quiet++;
    if (!own.crisp) crisp = 1; else if (converging || sys.shot) crisp = 1; else { const p = drift(); crisp = p > 1 ? Math.max(0, crisp - 0.25) : p < 0.5 ? Math.min(1, crisp + 0.1) : crisp; }
    shared.hlTaps.value[3] = Math.round(bias * crisp);
    mirrors.update(camera, temporal.jitter, converging || sys.shot ? -1 : quiet);
    saved.copy(camera.projectionMatrix); savedInverse.copy(camera.projectionMatrixInverse);
    camera.projectionMatrix.elements[8] -= temporal.jitterNdc.x; camera.projectionMatrix.elements[9] -= temporal.jitterNdc.y;
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();

    try {
      timer.mark('opaque'); opaquePass(camera);
      timer.mark('ao'); temporal.drawVelocity(index.seen, camera, main.depthTexture);
      ground.update(camera, field.update(camera, skyTerms, converging), converging); ao.glasses(index.glass, camera, isShown);
      ao.render(main, camera, temporal.jitterNdc, f, frame);
      if (outside.update(camera, field.level, skyTerms, shared.hlSunColor.value, shared.hlSunDir.value, post.white, dt, snap > 0 || converging) && !converging) lightBusy = Math.max(lightBusy, 2);
      // while one stands the long rays come in slowly: few of them are noise, and every small change of the light (a clock, a cat) would switch them off and on again
      if (q.ssr || converging) rays = 1; else if (!q.ssrStill || temporal.moved) rays = 0; else rays += Math.max(-0.06, Math.min(0.03, Math.min(Math.max((temporal.still - 8) / 40, 0), 1) - rays));
      const trace = ao.on && temporal.valid && rays > 0.001;
      const found = trace ? ssr.render(main, ao.z.texture, temporal.texture, temporal.prevVP, camera, temporal.jitterNdc, f, q.ssr || converging ? 1 : 2, frame) : null;
      ao.combine(main, lit, camera, temporal.jitterNdc, f, found, ssr.pick, rays);
      timer.mark('glass'); transparentPass(camera);
    } finally { camera.projectionMatrix.copy(saved); camera.projectionMatrixInverse.copy(savedInverse); }

    timer.mark('temporal');
    let count = 0;
    if (index.seen.length || index.changed.length) {
      if (mirrors.owner) { const e = index.byMesh.get(mirrors.owner.mesh); if (e) index.changed.push(e); }     // it may show what moved
      count = index.rects(camera, vp, frustum, rects, sunny ? shared.hlSunDir.value : null);
    }
    const history = temporal.render({ color: lit.texture, depth: main.depthTexture, lightChanged: lightBusy > 0, rects, rectCount: count, exposure: post.exposure });
    if (lightBusy > 0) lightBusy--;
    timer.mark('post');
    post.light.value.copy(field.light);
    eye.every = quiet > 30 ? 4 : 2; { const e = saved.elements; eye.z = (e[10] * -4 + e[14]) / 4; }      // four metres away
    post.render(sys.lens ? sys.lens(history, main.depthTexture, camera, W, H, frame) : history, W, H, dt, dt <= 0 || snap > 0, frame, converging || sys.shot ? null : eye);
    if (snap > 0) snap--;
    timer.endFrame();
  }

  /** Accumulates n frames of the frozen scene: clean shadows, occlusion and edges. */
  async function converge(n = 96) {
    await skyJob;
    converging = true;
    try {
      if (!sys.shot) { numbers(); buffers(); }
      await quick?.complete(() => render(0));                                  // a still shows every material with its own shader
      index.invalidate(); applyTime(0); index.update();
      const sunny = shared.hlSunColor.value.y > 1e-4;
      if (sunny) shadows.setSun(shared.hlSunDir.value);
      shadows.flush(); shadows.update(sys.camera, sunny, 0, true);
      probes.flush(sys.camera);
      if (relit.size) { probes.invalidate([...relit]); relit.clear(); probeWait = 0; probes.flush(sys.camera); }
      for (let i = 0; i < 6; i++) render(0);                                   // exposure settles
      temporal.reset(); lightBusy = 0;
      for (let i = 0; i < n; i++) { render(0); if (i % 4 === 3) { await settle(); await pause(); } }
    } finally { converging = false; if (!sys.shot) { numbers(); buffers(); stale = true; } }
  }
  /** Waits until the GPU has caught up, so that a long still never blocks the machine. */
  async function settle() {
    const gl = renderer.getContext(), sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush();
    for (let i = 0; i < 400; i++) { const s = gl.clientWaitSync(sync, 0, 0); if (s === gl.ALREADY_SIGNALED || s === gl.CONDITION_SATISFIED || s === gl.WAIT_FAILED) break; await new Promise((r) => setTimeout(r, 2)); }
    gl.deleteSync(sync);
  }

  const api = {
    renderer, compileTarget: null,
    render, resize, converge, setTime, time: setTime,
    sky: daylight,
    /** ev in stops; null or 0 = automatic; {value} fixed multiplier; {lock: true|false}; {ev}. */
    setExposure(x) {
      const s = post.settings;
      if (x === null || x === undefined) Object.assign(s, { ev: 0, value: 0, locked: false });
      else if (typeof x === 'number') { s.ev = x; s.value = 0; }
      else { if (x.ev !== undefined) s.ev = x.ev; if (x.value !== undefined) s.value = x.value || 0; if (x.lock !== undefined) s.locked = !!x.lock; }
    },
    addMirror: (node) => mirrors.add(node),
    addReflectionProbe: (room, opts) => probes.add(room, opts),
    patchMaterial: (material, opts) => patches.patch(material, opts),
    invalidate() { index.invalidate(); shadows.flush(); probes.invalidate(); temporal.reset(); },
    /** At once: a level changes sizes and numbers (hlTaps), no material shader is built for it. Old names lead to a level of today. */
    quality(name) { setQuality(name); },
    /** The list of index hears of a room by itself (add, remove) and meets that room alone. Until 28 Dec 10:30 every room that came or went had the whole house walked through in one picture: 97 ms on the full machine, one room 6 (25,900 things). */
    roomLoaded(room) { probes.add(room); if (room.group) mirrors.add(room.group, room.aabb); ground.invalidate(); },
    /** Rooms in view that are not loaded yet (a plain empty room stands there meanwhile). Also as event 'waiting' {rooms}. */
    get missing() { return waiting.missing; },
    roomUnloaded(room) { probes.remove(room.id); if (room.group) mirrors.removeBelow(room.group); ground.invalidate(); },
    /** Fixed render scale for measurements (0.5 = half of the canvas per axis), null = by itself again. */
    debugScale(x) { own.off = x !== null && x !== undefined; pace.start(QUALITY[level]); scale = x ?? pace.rung.scale; numbers(); buffers(); },
    /** Points of the drawn picture per point of the canvas, one axis: how sharp it can be (visibility.js). */
    sharpness: () => (sys.shot || converging ? 1 : scale),
    /** GPU milliseconds per pass in stats() (a small cost, off by default). */
    profile(on = true) { timer.profile = on; timer.ms = {}; timer.low = {}; timer.cpu = {}; timer.hist = {}; },
    stats() {
      const out = { width: w, height: h, canvas: `${W}x${H}`, scale, samples: temporal.samples, gpu: +timer.frameMs.toFixed(2), shadows: shadows.count, probes: probes.captures, mirrors: mirrors.rendered, sceneEntries: index.entries.length, ...post.read() };
      for (const [k, v] of Object.entries(timer.ms)) out[`gpu_${k}`] = +v.toFixed(2);
      for (const [k, v] of Object.entries(timer.cpu)) out[`cpu_${k}`] = +v.toFixed(2);
      return out;
    },
    parts: { sky, probes, shadows, index, mirrors, field, ground, outside, ao, ssr, temporal, post, patches, waiting, guard, timer, later, quick, shared, pace, own, presets: PRESETS },        // for tests
  };
  setQuality(level);
  // the shaders of all passes now, while the files of the house are read; those of the other levels when it stands
  try { for (const m of passes) if ((m.name !== 'gtao' || m === ao.gtao) && (m.name !== 'reflections' || q.ssr || q.ssrStill || sys.shot)) fs.prepare(m); } catch (e) { sys.report('render.prepare', e); }
  sys.events.on('ready', () => { if (!sys.shot) setTimeout(() => { try { for (const x of [...LEVELS.map((l) => QUALITY[l]), LITE, QUALITY.still]) fs.prepare(ao.kind(x)); for (const m of passes) if (m.name === 'reflections') fs.prepare(m); } catch (e) { sys.report('render.prepare', e); } }, 8000); });
  return api;
}
export default createRender;
