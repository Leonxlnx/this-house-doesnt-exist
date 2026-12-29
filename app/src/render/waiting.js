// The rooms in view that are not there yet. The first picture waits for them (the loading picture stays until then, and nobody can walk before
// it is gone), and whoever is faster than the loading later on sees a plain empty room through the doorway and not the open sky.
// Better: the room itself, the small finished one of world/instant.js (build/instant), which goes away once the real one is complete. The rule since 28 Dec, '?no=instant' = the plain boxes only.
// world/index.js loads the first room, its neighbours and the outdoors; from the foyer one looks farther than that: through the dining room into the
// kitchen, up the stairs. '?no=wait' leaves all of this out, stills (sys.shot) choose their rooms themselves.
import * as THREE from 'three';
import { without } from './config.js';

const TURNS = 8;                       // directions that are looked into from the start position
const ROUNDS = 4;                       // looks round: foyer, dining room, kitchen, and one to be sure
const LONGEST = 10000;                 // ms: a room that does not come (a broken file, a very slow line) may not lock anybody out
const SMALLEST = 0.0015;               // share of the picture: a crack of a doorway three rooms away is not worth a second of waiting
const MARGIN = 0.004, BELOW = 0.3;     // metres: the box ends inside the walls; boxes of the plan begin this far under the floor (world/plan.js)
// reflectance of a plain room: oak floor, white ceiling, white walls. Two of the walls a little darker, so that its corners can be seen
// The roof over the rooms, as in world/plan.js (windows in the roof): the boxes of the plan are as high as the loft right up to the outer walls, and from the street a black box stood out above the roof
const EAVES = 6.05, PITCH = 0.8333, BACK = 11.8, ATTIC = 9.09, roofAt = (z) => Math.min(EAVES + PITCH * Math.min(-z, BACK + z), ATTIC);
const LAMPS = 2.5;                    // weight of the small rooms per light of the room one stands in, in the evening and at night
const USUAL = 0.1;                     // light in a room by day (irradiance / pi) as long as nobody has been in one
const FLOOR = [0.36, 0.25, 0.16], CEILING = [0.8, 0.8, 0.78], WALLS = [[0.74, 0.73, 0.7], [0.68, 0.67, 0.64]];

const VERT = /* glsl */`
varying vec3 vC; varying vec3 vV;
void main() { vC = color; vec4 p = viewMatrix * vec4( position, 1.0 ); vV = p.xyz; gl_Position = projectionMatrix * p; }
`;
const FRAG = /* glsl */`
layout(location = 1) out highp vec4 hlOut1;
layout(location = 2) out highp vec4 hlOut2;
uniform float uLight;
varying vec3 vC; varying vec3 vV;
void main() {
  vec3 n = normalize( cross( dFdx( vV ), dFdy( vV ) ) ); if ( dot( n, vV ) > 0.0 ) n = -n;
  n /= abs( n.x ) + abs( n.y ) + abs( n.z );
  vec2 e = n.z >= 0.0 ? n.xy : ( 1.0 - abs( n.yx ) ) * vec2( n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0 );
  gl_FragColor = vec4( 0.0 );                                   // everything is soft room light, so that corners get their shade from ao.js
  hlOut1 = vec4( vC * uLight, - vV.z );
  hlOut2 = vec4( e * 0.5 + 0.5, 0.9, 128.0 / 255.0 );         // not baked, mirrors nothing
}
`;

/** Inside of the boxes of a room (three.js axes) with the colours of a plain room. */
export function shell(boxes) {
  const position = [], color = [], index = [];
  for (const b of boxes) {
    const x = [b.min.x + MARGIN, b.max.x - MARGIN], y = [b.min.y + BELOW + MARGIN, b.max.y - MARGIN], z = [b.min.z + MARGIN, b.max.z - MARGIN];
    const low = (y[0] + 2 * MARGIN - EAVES) / PITCH; if (low > 0) { z[1] = Math.min(z[1], -low); z[0] = Math.max(z[0], low - BACK); }          // and only where the roof is above its floor
    if (x[1] <= x[0] || y[1] <= y[0] || z[1] <= z[0]) continue;
    // cut where the ceiling meets the slope of the roof: [z0, z1] alone for every room below it
    const bend = (Math.min(y[1], ATTIC) + MARGIN - EAVES) / PITCH, cuts = [z[0], ...[bend - BACK, -bend].filter((t) => bend > 0 && t > z[0] + 0.01 && t < z[1] - 0.01).sort((a, b) => a - b), z[1]], top = (t) => Math.max(y[0], Math.min(y[1], roofAt(t) - MARGIN));
    for (let k = 1; k < cuts.length; k++) for (let axis = 0; axis < 3; axis++) for (let side = 0; side < 2; side++) {
      if (axis === 2 && k !== (side ? cuts.length - 1 : 1)) continue;          // no wall where only the ceiling bends
      const at = position.length / 3, c = axis === 1 ? (side ? CEILING : FLOOR) : WALLS[axis === 0 ? 0 : 1], u = (axis + 1) % 3, v = (axis + 2) % 3;
      for (const [i, j] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { const p = [0, 0, 0]; p[axis] = side; p[u] = i; p[v] = j; const t = cuts[k - 1 + p[2]]; position.push(x[p[0]], p[1] ? top(t) : y[0], t); color.push(...c); }
      // seen from inside: u x v points along +axis, so the far side ( +axis ) has to be turned round
      if (side) index.push(at, at + 2, at + 1, at, at + 3, at + 2); else index.push(at, at + 1, at + 2, at, at + 2, at + 3);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(color, 3)); g.setIndex(index);
  return g;
}

export class Waiting {
  constructor(sys, renderer) {
    this.sys = sys; this.renderer = renderer;
    this.on = !sys.shot && !without(sys).has('wait'); this.lends = !without(sys).has('lend') && !without(sys).has('overlap');
    this.missing = [];                 // rooms in view that are not loaded, in this frame
    this.asked = new Set(); this.boxes = new Map(); this.key = '';
    this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = false;
    this.light = { value: USUAL }; this.seen = 0; this.under = 1;       // light of the last room somebody was in, and how much daylight there was
    this.material = null;
    if (!this.on) return;
    sys.events?.on?.('room:unload', (r) => this.asked.delete(r?.id));
    if (!without(sys).has('instant') && !(sys.first && !without(sys).has('real'))) this.openSmall().catch((e) => sys.report?.('render.waiting small rooms', e));
    const W = sys.world, first = W && W.loadStart;
    if (typeof first === 'function') W.loadStart = async (...a) => { const out = await first.apply(W, a); try { await this.start(); } catch (e) { sys.report?.('render.waiting', e); } return out; };
  }

  /** The small rooms of world/instant.js on the context of three.js: whatever is not there yet stands as one of them. They come in the background in pieces of 3 ms and leave the card with their room. */
  async openSmall() {
    if (this.small || this.opening) return; this.opening = true;
    // How pictures are read out of memory: after a reset it is all 0, and three.js has forgotten that. At its next copy of a texture (wear.js, shadows.js) it asked the card, and the page stood still until the card had
    // done everything it was given before: 3649 and 2018 ms in one call of getParameter (28 Dec 08:54, with the front door opened), the stops of 2 and 4 s that the play test saw with the small rooms.
    const { sys, renderer } = this, G = renderer.getContext(), known = () => { for (const n of ['ROW_LENGTH', 'IMAGE_HEIGHT', 'SKIP_PIXELS', 'SKIP_ROWS', 'SKIP_IMAGES']) renderer.state?.pixelStorei?.(G[`UNPACK_${n}`], 0); }; known();
    const { createInstant } = await import('../world/instant.js'), clean = () => { const t = renderer.getRenderTarget(); renderer.resetState(); known(); renderer.setRenderTarget(t); };
    const I = createInstant({ gl: renderer.getContext(), clean, report: (w, e) => sys.report?.(`small room ${w}`, e) }); this.clean = clean; this.standing = new Map();
    const there = (r) => { if (I.rooms.has(r?.id)) { I.under(r.id); this.standing.set(r.id, performance.now()); } }; sys.events?.on?.('room', there);
    await I.start([], { mode: 'targets', rest: true, want: (id) => { const r = sys.world.rooms?.get?.(id); return !!r && !r.loaded; } }); this.small = sys.instant = I;
  }
  /** Weight of the daylight. */
  daylight() { for (const c of this.sys.lights?.rooms?.values?.() ?? []) if (c.lm?.uLmSkyK) { const v = c.lm.uLmSkyK.value; return [v.x, v.y, v.z]; } return [1, 1, 1]; }
  /** What the small rooms are drawn with. They know the light of the afternoon only: in the evening and at night those indoors have it warm and as strong as the room is in which one stands (LAMPS), which has the right walls and furniture and is
   *  only without the pools of its lamps, for the seconds until the real one is there. Before 28 Dec grey boxes stood there. */
  weights() { const day = this.daylight(); if (day[1] > 0.5) return { day, indoors: day }; const k = Math.min(0.5, Math.max(0.03, this.light.value * LAMPS)); return { day, indoors: [Math.max(day[0], k * 1.18), Math.max(day[1], k), Math.max(day[2], k * 0.7)] }; }
  /** Draws the small rooms. Returns true when one was drawn. */
  drawSmall(camera) {
    const I = this.small, W = this.sys.world, now = performance.now(), left = this.sys.render?.pending?.() ?? 0; for (const [id, t] of this.standing) if ((left === 0 && now - t > 250) || now - t > 6000) { this.standing.delete(id); I.fade(id); }
    const { day, indoors } = this.weights(), all = [...I.rooms.keys()].filter((id) => I.ready(id) && (this.standing.has(id) || I.rooms.get(id).to < 1 || this.missing.includes(id) || (W.rooms.get(id)?.exterior && !W.rooms.get(id).loaded))); if (!all.length) return false;
    const e = camera.matrixWorld.elements, draw = (ids, light) => { if (ids.length) I.draw({ view: camera.matrixWorldInverse.elements, proj: camera.projectionMatrix.elements, eye: [e[12], e[13], e[14]], ids, mode: 'targets', day: light, suns: day[1] > 0.95 }); }, out = (id) => !!W.rooms.get(id)?.exterior;
    if (day === indoors) draw(all, day); else { draw(all.filter((id) => !out(id)), indoors); draw(all.filter(out), day); } this.clean(); return true;
  }

  /**
   * A real room that has just come has no photo of itself yet (probes.js takes one in six views, each of them a picture of the whole room), and until it had one its door was pale and its brass glowed; the change to the real
   * house waited up to 2 s for it (28 Dec 09:17). The small house has a photo of every room, from the same place, in the same light: that one is lent to it in the picture it comes in. The own one follows when things are calmer.
   * By day only, the photos know the afternoon. '?no=lend'. Returns true when one was lent.
   */
  lend() {
    const P = this.sys.render?.parts?.probes, I = this.small; if (!this.lends || !I || !P?.array || !(P.skyPhoto?.day > 0)) return false; const d = P.shared?.hlDaylight?.value; if (!d || d.x * 0.2126 + d.y * 0.7152 + d.z * 0.0722 < 0.5) return false; let any = false;      // the photo of the sky was taken: the shader is there
    for (const p of P.list) {
      if (p.again) continue; const c = I.photo(p.id); if (!c) continue; const cube = (this.cube ??= new THREE.CubeTexture()), { properties } = this.renderer, u = P.toOct.uniforms, S = P.array.width, last = u.uCube.value; properties.get(cube).__webglTexture = c.t; u.uCube.value = cube;
      try { for (let l = 0; l <= 5; l++) { u.uLod.value = l * 0.8; u.uSize.value = S >> l; P.array.viewport.set(0, 0, S >> l, S >> l); P.fs.render(P.toOct, P.array, p.layer, l); } } finally { P.array.viewport.set(0, 0, S, S); u.uCube.value = last; }      // five sizes for the six of the array, both by the same rule of roughness
      if (P.job?.probe === p) P.job = P.view = null; p.again = p.soon = true; p.state = 1; p.day = 1; p.waitUntil = (P.tick || 0) + 90; this.lent = (this.lent ?? 0) + 1; any = true;
    }
    return any;
  }
  /** Light in a room that is not there: that of the room the camera is in; from outdoors (0) that of the last one, less with the daylight. It was black there, and so were all windows. */
  level(here) { const day = this.sys.world?.lights?.sky?.level ?? 1; return 0.8 * (here > 0 ? here : Math.max(USUAL * day, this.seen * Math.min(1, day / Math.max(this.under, 1e-4)))); }

  /** Is this a room of the house that is not in the scene? */
  absent(id) { const W = this.sys.world, r = W.rooms?.get?.(id); return !!r && !r.exterior && !r.loaded && !!W.plan?.rooms.has(id); }

  /**
   * Doors as they stand at the start. The world finds out which ones are shut in its first frame only (world/index.js, late()); before that every
   * doorway counts as open, and the first picture would wait for the garage and the bathroom behind shut doors. A door nobody has loaded yet counts
   * as shut when both rooms at it are missing: the next round of start() knows it. Returns the portals this has shut, for undoing it.
   */
  shutDoors() {
    const W = this.sys.world, out = [], leaves = W.records?.joints ? [...W.records.joints.values()].filter((j) => (j.hs?.joint === 'hinge' || j.hs?.joint === 'slide') && j.hs.feel !== 'lever_handle') : [];
    for (const p of W.plan?.portals ?? []) {
      if (!p.solid || !p.door || p.closed) continue;
      if (this.absent(p.a) && this.absent(p.b)) { p.closed = true; out.push(p); continue; }
      const door = W.find?.(p.door), own = door ? leaves.filter((j) => { for (let o = j.node; o; o = o.parent) if (o === door) return true; return false; }) : [];
      if (own.length && own.every((j) => !(j.gap >= 0.006))) { p.closed = true; out.push(p); }
    }
    return out;
  }

  /** Rooms that somebody at the start position sees when he turns round once. */
  around() {
    const { sys } = this, vis = sys.world.visibility, out = new Set(); if (!vis?.apply || !vis.rects) return out;
    const cam = sys.camera.clone(false); cam.rotation.order = 'YXZ'; const yaw = sys.world.spawnPoint?.yaw ?? 0, shut = this.shutDoors();
    try {
      for (let i = 0; i < TURNS; i++) {
        cam.rotation.set(0, yaw + (i / TURNS) * Math.PI * 2, 0); cam.updateMatrixWorld(true); vis.apply(cam);
        for (const [id, r] of vis.rects) if (((r[2] - r[0]) * (r[3] - r[1])) / 4 > SMALLEST && this.absent(id)) out.add(id);
      }
    } finally { for (const p of shut) p.closed = false; vis.apply(sys.camera); }
    return out;
  }

  /** Part of the start: resolves when all of them are there, or after LONGEST. A room that has come shows its own doors, so the look round is repeated. */
  async start() {
    const { sys } = this, all = new Set(); let done = 0, late = false, timer = 0;
    const tell = () => { if (!late) sys.events?.emit?.('load', { loaded: done, total: all.size, label: 'Opening the doors' }); };
    const work = async () => {
      for (let round = 0; round < ROUNDS && !late; round++) {
        const list = [...this.around()].filter((id) => !all.has(id)); if (!list.length) return;
        for (const id of list) all.add(id); tell(); let next = 0;
        await Promise.all(Array.from({ length: Math.min(sys.settings?.parallelLoads || 3, list.length) }, async () => {
          while (next < list.length && !late) { const id = list[next++]; this.asked.add(id); try { await sys.world.loadRoom(id); } catch (e) { sys.report?.(`room ${id}`, e); } done++; tell(); }
        }));
      }
    };
    const limit = new Promise((r) => { timer = setTimeout(() => { late = true; r(); }, LONGEST); });
    try { await Promise.race([work(), limit]); } finally { clearTimeout(timer); }
    if (late) console.warn('[render] started before these rooms were there:', [...all].filter((id) => this.absent(id)).join(', '));
  }

  /** Once per frame, after the visibility of the camera is known. level: light in the room the camera is in (irradiance / pi, 0 = unknown). Returns true when the picture changes. */
  update(level = 0) {
    const { missing } = this; if (!this.on) return false; const lent = this.lend(), vis = this.sys.world?.visibility;
    if (level > 0) { this.seen = level; this.under = this.sys.world?.lights?.sky?.level ?? 1; }
    missing.length = 0; if (vis?.rects) for (const id of vis.rects.keys()) if (this.absent(id)) missing.push(id);
    if (!missing.length && !this.key) return lent;                       // the usual frame
    // asked for now, before the rooms that nobody looks at (loadRest() finds them under way)
    for (const id of missing) if (!this.asked.has(id)) { this.asked.add(id); Promise.resolve(this.sys.world.loadRoom(id)).catch((e) => this.sys.report?.(`room ${id}`, e)); }
    const key = missing.join(); this.light.value = this.level(level);
    if (key === this.key) return lent;
    this.key = key; this.show(); this.sys.events?.emit?.('waiting', { rooms: missing.slice() });
    return true;
  }

  /** Its shader: latershaders.js orders it ahead, or the first missing room is a picture of 60 to 330 ms (28 Dec). */
  plain() {
    return (this.material ??= Object.assign(new THREE.ShaderMaterial({ name: 'room to come', vertexShader: VERT, fragmentShader: FRAG, vertexColors: true, uniforms: { uLight: this.light } }), { userData: { renderInternal: true, hlOutputs: true } }));
  }

  show() {
    const { scene, missing, sys } = this; scene.children.length = 0; this.plain();
    for (const id of missing) {
      let m = this.boxes.get(id); if (!m) { m = new THREE.Mesh(shell(sys.world.plan.rooms.get(id).boxes), this.material); m.frustumCulled = false; m.matrixAutoUpdate = false; this.boxes.set(id, m); }
      scene.children.push(m);
    }
    for (const [id, m] of this.boxes) if (!missing.includes(id) && !this.absent(id)) { m.geometry.dispose(); this.boxes.delete(id); }
    if (!missing.length) this.key = '';
  }

  /** Into the targets of the main pass, behind everything that is there. */
  draw(camera) {
    if (!this.on) return; const I = this.small; if (I?.rooms.size && I.built('targets')) { this.drawSmall(camera); for (const [id, m] of this.boxes) m.visible = !I.ready(id); }
    if (this.scene.children.length) this.renderer.render(this.scene, camera);
  }
}
