// The first second. One small script without three.js: it opens a canvas of its own over the one of the engine, draws the finished small house of world/instant.js into it and lets somebody walk in it with
// the real keys, mouse and pad. The engine (src/main.js) is put together behind it and takes over one thing after the other: the person as soon as the physics is there (from then on this file only
// draws, with the camera of the engine), the picture when everything in it is complete. Then this canvas fades out over the same view and is gone.
// In the page before main.js (server: app/start.mjs, own small file). With ?no=one it is loaded by main.js. window.__first is what both share.
import HOUSE from '../../../spec/house.json';
import { createInput } from '../core/input.js';
import { Phone } from '../physics/player_phone.js';
import { createGround } from './ground.js';
import { createHands } from './hands.js';

const INSTANT = import.meta.glob('../world/instant.js', { eager: true });       // empty while there is none: then there is no first house and main.js starts as ever
const EYE = 1.68, WALK = 1.4, FAST = 2.6, FOV = 76, NEAR = 0.03, FAR = 900, FADE = 320;     // as in physics/player.js and main.js
const SPAWN = { position: [5.8, 1.2, 0], yaw: 0, room: 'f1_foyer' };          // of the manifest, which is not there yet
const STAIRS = [7.05, -4.6, 9.4, -0.1];       // of the foyer: nobody climbs them before the physics is there
/** What three.js asks the engine's canvas for at its start: every question waits for the card process, and right now that one has nothing else to do. */
const AHEAD = ['EXT_color_buffer_float', 'WEBGL_clip_cull_distance', 'OES_texture_float_linear', 'EXT_color_buffer_half_float', 'WEBGL_multisampled_render_to_texture', 'WEBGL_render_shared_exponent', 'KHR_parallel_shader_compile', 'EXT_texture_filter_anisotropic', 'WEBGL_compressed_texture_s3tc', 'WEBGL_compressed_texture_s3tc_srgb', 'EXT_texture_compression_bptc', 'EXT_texture_compression_rgtc', 'EXT_disjoint_timer_query_webgl2', 'WEBGL_multi_draw', 'WEBGL_provoking_vertex'];
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x), mark = (n) => { try { performance.mark(`house:${n}`); } catch { /* only a name for the tools */ } };

/** Camera of the engine as two matrices, three axes, columns one after the other. */
function project(out, fov, aspect) {
  const t = Math.tan((fov * Math.PI) / 360), tan = aspect >= 1 ? t / aspect : t, f = 1 / tan; out.fill(0);        // fov: angle of the longer side, degrees
  out[0] = f / aspect; out[5] = f; out[10] = (FAR + NEAR) / (NEAR - FAR); out[11] = -1; out[14] = (2 * FAR * NEAR) / (NEAR - FAR); return out;
}
/** Inverse of a rigid placement given by a quaternion and a place. */
function viewOf(out, q, p) {
  const { x, y, z, w } = q, r = [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)];
  for (let c = 0; c < 3; c++) { out[c * 4] = r[c]; out[c * 4 + 1] = r[3 + c]; out[c * 4 + 2] = r[6 + c]; out[c * 4 + 3] = 0; }
  for (let k = 0; k < 3; k++) out[12 + k] = -(r[k * 3] * p.x + r[k * 3 + 1] * p.y + r[k * 3 + 2] * p.z); out[15] = 1; return out;
}
/** Euler YXZ to a quaternion, as three.js does it. */
function turn(q, pitch, yaw, roll) {
  const c1 = Math.cos(pitch / 2), s1 = Math.sin(pitch / 2), c2 = Math.cos(yaw / 2), s2 = Math.sin(yaw / 2), c3 = Math.cos(roll / 2), s3 = Math.sin(roll / 2);
  q.x = s1 * c2 * c3 + c1 * s2 * s3; q.y = c1 * s2 * c3 - s1 * c2 * s3; q.z = c1 * c2 * s3 - s1 * s2 * c3; q.w = c1 * c2 * c3 + s1 * s2 * s3; return q;
}

/** Can this start be used at all? Stills, tests of the empty house and people who come back to another place take the old way. */
export function wanted(params = new URLSearchParams(location.search)) {
  const off = (params.get('no') ?? '').split(','); let back = null; try { back = sessionStorage.getItem('house.back'); } catch { /* none */ }
  return !!Object.values(INSTANT)[0]?.createInstant && !off.includes('quick') && params.get('shot') !== '1' && !params.has('synthetic') && !params.has('room') && !params.has('rooms') && !back && (params.get('time') ?? 'afternoon') === 'afternoon';      // whoever left in the evening begins in the afternoon, and the evening comes as soon as the real house is there (main.js)
}
const kept = () => { try { return JSON.parse(localStorage.getItem('house.v1')) || {}; } catch { return {}; } };

export function openFirst() {
  const hands = (new URLSearchParams(location.search).get('no') ?? '').split(',').includes('hold') ? null : createHands(globalThis.__instantIndex ??= fetch('/build/instant/index.json', { cache: 'no-cache' }).then((r) => { if (!r.ok) throw new Error(`index.json: ${r.status}`); return r.json(); }), () => new Worker(new URL('../world/instant_worker.js', import.meta.url), { type: 'module' }));      // before everything else: the way of its files is what the first picture waits for
  const view = document.getElementById('view'), canvas = document.createElement('canvas'), bus = { shot: false, events: { emit() {} } }, make = Object.values(INSTANT)[0].createInstant;
  canvas.id = 'first'; canvas.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;display:block;pointer-events:none;z-index:1'; view.after(canvas);
  const wide = () => Math.max(1, Math.round(innerWidth * Math.min(devicePixelRatio || 1, 1))), high = () => Math.max(1, Math.round(innerHeight * Math.min(devicePixelRatio || 1, 1)));
  canvas.width = wide(); canvas.height = high();       // before the context: a canvas that gets its size afterwards has its memory made anew twice, and the page waits for it (0.4 s in the first picture on the full machine)
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: true, depth: true, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); if (!gl) { canvas.remove(); hands?.terminate(); return null; }
  try { const x = gl.getExtension('WEBGL_provoking_vertex'); x?.provokingVertexWEBGL(x.FIRST_VERTEX_CONVENTION_WEBGL); } catch { /* as it was */ }      // Direct3D takes flat values from the first corner; asked for the last one the browser sends every triangle through a shader of its own (speed_lead: a quarter of the card's time for corners)
  const input = createInput(bus, view), instant = make({ gl, worker: hands }), ground = createGround(HOUSE, [STAIRS]), phone = new Phone();
  const pose = { x: SPAWN.position[0], y: SPAWN.position[2], z: -SPAWN.position[1], yaw: (SPAWN.yaw * Math.PI) / 180, pitch: 0 }, velocity = { x: 0, y: 0, z: 0 }, q = { x: 0, y: 0, z: 0, w: 1 }, eye = { x: 0, y: 0, z: 0 }, V = new Float32Array(16), P = new Float32Array(16), at = [0, 0, 0], o = { view: V, proj: P, eye: at, mode: 'screen' };
  let raf = 0, last = 0, phase = 0, fov = FOV, sized = `${canvas.width}x${canvas.height}`, ownPicture = true, frames = 0, gone = false, ready = false, sensitivity = 1; const slip = { x: 0, y: 0, z: 0, yaw: 0, pitch: 0, k: 0 };
  { const s = kept()['ui.sensitivity'] ?? kept().sensitivity; if (s > 0.1 && s < 5) sensitivity = +s; }

  const first = {
    input, bus, pose, velocity, instant, ground, canvas, gl, hands, frames: 0, quiet() {}, get ready() { return ready; }, get gone() { return gone; }, get fov() { return fov; }, set fov(v) { fov = v; },
    /** One picture with a camera of three.js. After the person was handed over what is left of the difference between both views goes away in a third of a second. */
    draw(camera, dt = 0) { if (gone) return; if (slip.k > 0) slip.k = Math.max(0, slip.k - dt / 0.35); const k = slip.k * slip.k * (3 - 2 * slip.k), p = camera.position; eye.x = p.x + slip.x * k; eye.y = p.y + slip.y * k; eye.z = p.z + slip.z * k; show(camera.quaternion); },
    /** The person walks on in the loop of the engine (its physics is not there yet), the camera of the engine goes where he looks. */
    walk(dt, camera) { step(dt, false); camera.position.set(eye.x, eye.y, eye.z); camera.quaternion.set(q.x, q.y, q.z, q.w); camera.updateMatrix(); },
    /** The loop of the engine has the clock now. */
    follow() { ownPicture = false; cancelAnimationFrame(raf); },
    /** The engine drives the person from now on: this file stops its own clock. camera: where the engine has him in this very moment. */
    handOver(camera) { first.follow(); if (camera) { slip.x = eye.x - camera.position.x; slip.y = eye.y - camera.position.y; slip.z = eye.z - camera.position.z; slip.k = Math.hypot(slip.x, slip.y, slip.z) < 0.5 ? 1 : 0; } },
    /** The picture of the engine is complete and lies beneath: away with this one. */
    leave(ms = FADE) {
      if (gone) return Promise.resolve(); canvas.style.transition = `opacity ${ms}ms linear`; canvas.style.opacity = '0';
      return new Promise((ok) => setTimeout(() => { gone = true; cancelAnimationFrame(raf); canvas.remove(); try { instant.dispose?.(); hands?.terminate(); gl.getExtension('WEBGL_lose_context')?.loseContext(); } catch { /* it is gone all the same */ } globalThis.__first = null; ok(); }, ms + 40));
    },
  };

  function size() {
    const w = wide(), h = high(), s = `${w}x${h}`; if (s === sized) return; sized = s; canvas.width = w; canvas.height = h;
  }
  /** Draws what is there. Returns the number of rooms: 0 while the program or the first room is on its way. */
  function show(quaternion) {
    size(); viewOf(V, quaternion, eye); project(P, fov, canvas.width / canvas.height); gl.viewport(0, 0, canvas.width, canvas.height);
    at[0] = eye.x; at[1] = eye.y; at[2] = eye.z; const n = instant.draw(o); if (n) first.frames = ++frames; return n;
  }
  /** One step of the person. own: this file has the clock (later the loop of the engine has it and asks the keys itself). */
  function step(dt, own = true) {
    if (own) input.begin(dt); const k = 0.0021 * sensitivity; pose.yaw -= input.dx * k; pose.pitch = clamp(pose.pitch - input.dy * k, -1.5, 1.5);
    const m = input.move, sn = Math.sin(pose.yaw), cs = Math.cos(pose.yaw), top = (input.down('ShiftLeft') ? FAST : WALK) * (m.y < 0 ? 0.75 : 1), wx = (-sn * m.y + cs * m.x) * top, wz = (-cs * m.y - sn * m.x) * top, a = 1 - Math.exp(-dt * (m.x || m.y ? 9 : 12));
    velocity.x += (wx - velocity.x) * a; velocity.z += (wz - velocity.z) * a; if (Math.hypot(velocity.x, velocity.z) < 0.01) velocity.x = velocity.z = 0;
    const x0 = pose.x, z0 = pose.z; ground.move(pose, velocity.x * dt, velocity.z * dt); const v = Math.hypot(pose.x - x0, pose.z - z0) / Math.max(dt, 1e-4); phase += (v * dt) / 0.72;
    const h = phone.update(dt, { yaw: pose.yaw, pitch: pose.pitch, amount: 1, speed: clamp(v / WALK, 0, 1.7), phase, moving: v > 0.05 || !!input.dx || !!input.dy, sway: 0, lean: 0, bow: 0, effort: 0, seated: false });
    turn(q, h.pitch, h.yaw, h.roll); eye.x = pose.x + cs * h.side - sn * h.fwd; eye.y = pose.y + EYE + h.up; eye.z = pose.z - sn * h.side - cs * h.fwd; if (own) input.end();
  }
  function tick(t) { if (!ownPicture || gone) return; raf = requestAnimationFrame(tick); const dt = clamp((t - (last || t)) / 1000, 0, 0.1); last = t; if (!first.shown && !(ready && instant.ready(SPAWN.room))) { if (!prepared && instant.built('screen')) try { prepare(); } catch { /* three.js makes it then */ } return; } step(dt); if (show(q) && !first.shown) { first.shown = true; afterPicture(); } open(); }
  // The one word on the picture of the first seconds, where the interface has it later (src/ui, 'start.in'), until that is there: gone as soon as the mouse belongs to the house
  function say() {
    let touch = false; try { touch = matchMedia('(hover: none) and (pointer: coarse)').matches; } catch { /* a mouse then */ } if (touch) return; const el = document.createElement('div'), show = () => { el.style.opacity = document.pointerLockElement ? '0' : '1'; };
    el.textContent = document.documentElement.lang === 'de' ? 'Klick, um hineinzugehen' : 'Click to walk in'; el.style.cssText = 'position:fixed;left:50%;bottom:36px;transform:translateX(-50%);z-index:2;pointer-events:none;padding:10px 18px 11px;border-radius:12px;background:rgba(26,26,24,.68);color:#fff;font:16px/1.45 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;white-space:nowrap;opacity:0;transition:opacity .3s';
    document.body.append(el); void el.offsetWidth; show(); document.addEventListener('pointerlockchange', show); first.quiet = () => { document.removeEventListener('pointerlockchange', show); el.remove(); first.quiet = () => {}; };
  }
  /** The first picture has been handed over (or waits for its shader only): what the engine needs may come now (index.html, __held). */
  let opened = false; const open = () => { if (opened) return; opened = true; globalThis.__open?.(); };
  /** The place where the engine draws is made while the files of the first picture are on their way, as soon as the card process has built the shader of the small house and has nothing to do (behind the first picture it
   *  was a standstill of 0.3 to 0.5 s, table.log 28 Dec 06:05); behind the first picture when that shader was the last to come: made later it was a standstill in front of somebody who walks (0.7 s on the full machine). Same words as in render/index.js. */
  let prepared = false; function prepare() {
    if (prepared || gone) return; prepared = true; view.width = wide(); view.height = high();
    const g = view.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); if (!g) return;
    for (const n of AHEAD) g.getExtension(n);
    // two numbers three.js asks for at its start; each question waited 0.15 s for the card process, once 17 s (stream_smooth, trace of 28 Dec 01:36). Asked here, answered from memory once: how many samples a picture has depends on what is bound
    const known = new Map([g.SAMPLES, 0x84ff].map((n) => [n, g.getParameter(n)])), own = g.getParameter; g.getParameter = function (n) { if (!known.has(n)) return own.call(this, n); const v = known.get(n); known.delete(n); if (!known.size) delete g.getParameter; return v; };
  }
  function afterPicture() { mark('first'); mark('walking'); say(); const l = document.getElementById('load'); if (l) { l.style.transition = 'opacity .25s linear'; l.classList.add('done'); setTimeout(() => l.remove(), 400); } setTimeout(() => { try { prepare(); } catch { /* three.js makes it then */ } done(first); }, 0); }
  let done; phone.reset(pose.yaw, pose.pitch);
  /** Resolves with the first picture, or with null when there is none: then main.js starts as ever. */
  first.walking = new Promise((ok) => { done = ok; });
  // the rooms of the finished file (app/first.mjs) stand in the first picture, the others follow by themselves
  const begin = async () => { const j = hands ? await globalThis.__instantIndex : null, l = j?.first?.rooms; return l?.length ? instant.start(l, { rest: j.next ?? [] }) : instant.start(); };
  raf = requestAnimationFrame(tick); begin().then(() => { if (!instant.ready(SPAWN.room)) throw new Error('no small house yet'); ready = true; mark('instant'); if (document.hidden) open(); }).catch((e) => { console.warn(`[first] ${e?.message ?? e}`); gone = true; canvas.remove(); hands?.terminate(); globalThis.__first = null; open(); done(null); });
  (hands?.arrived ?? new Promise((ok) => setTimeout(ok, 0))).then((whole) => { mark('files'); if (!whole) prepare(); }).catch(() => { /* three.js makes it then */ }); return first;
}

/** The finished program (app/start.mjs, program) imports the engine after __start.ready: that waits too. */
const engine = () => { const S = globalThis.__start; if (S?.ready && globalThis.__held) S.ready = Promise.all([S.ready, globalThis.__held]).then(([t]) => t); };
if (!globalThis.__first && wanted()) { mark('script'); engine(); try { globalThis.__first = openFirst(); } finally { if (!globalThis.__first) globalThis.__open?.(); } } else if (!globalThis.__first) globalThis.__open?.();
