// What can the camera see? Rooms are followed through doorways and windows (each one narrows the view), then every mesh is tested
// against the narrowed view of its room, its size on screen and the answers of the occlusion queries.
import * as THREE from 'three';
import { OUTSIDE, isExterior } from './plan.js';
import { strangers } from './pose.js';
import { without } from '../render/config.js';
import { OUT, SELF, STAIN, Sight, UNKNOWN } from './late.js';

const _v = new THREE.Vector3(), _m = new THREE.Matrix4(), _p4 = [0, 1, 2, 3, 4, 5, 6, 7].map(() => new THREE.Vector4());
const SAME = 1e-6, SHAKE = 0.006, REST = 8;      // the eye rests while its matrix differs by less, and the lens while its does (the picture is shifted by parts of a point all the time: the edges of the view are wider by 0.01); pictures of rest after which everything is asked all the same
const STILL = 700;      // ms without a movement of the eye: it stands and looks
const PANES = 6, FULL = Float64Array.of(-1, -1, 1, 1), NEAR = 3;          // NEAR: metres from the slabs in the walls of a room within which somebody may look through a hole at them

export function createVisibility(sys) {
  let plan = null, records = null, batches = null, occlusion = null, distant = null, applied = null, last = null;
  const rects = new Map(), planes = new Map(), stats = { drawn: 0, culled: 0, hidden: 0 };
  const V = {
    mainFrustum: null, visibleRooms: new Set(), visibleOutside: true, stats, rects,
    link(o) { plan = o.plan ?? plan; records = o.records ?? records; batches = o.batches ?? batches; occlusion = o.occlusion ?? occlusion; distant = o.distant ?? distant; V.loose = true; },
    apply, restore() { if (last) apply(last); }, planes, cameraRoom: null,
    /** sys.camera or whoever apply() was last called for with portal culling. */
    camera: () => (applied && !applied.all ? applied.camera : null),
    direct: false,
    /** Somebody has changed since apply() who draws what (a thing left its batch, a new one came): the renderer's list is made from everything once more, not from what apply() has noted. */
    loose: true,
    /** Goes up with every answer that may differ from the one before (late.js, Note), said: how many things said something in between, rested: pictures in which nothing had to be asked. */
    version: 0, said: 0, rested: 0,
    /** Asks everything in every picture, as before 28 Dec (?no=late), to compare in the running page. */
    plain: without(sys).has('late'),
    /** This thing was shut away or comes out (crowd.js), or belongs to another group now (occlusion.js). */
    stir(r) { const S = r.list?.sight; if (S !== undefined && S.rec[r.at] === r) S.facts(r.at, r); V.said++; V.version++; },
  };
  // The renderer has one private Frustum for camera passes; shadow maps use others. Find out which one it is.
  V.learnFrustum = (renderer) => {
    const s = new THREE.Scene(), o = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial()), rt = new THREE.WebGLRenderTarget(1, 1), old = renderer.getRenderTarget();
    o.intersectsFrustum = (f) => { V.mainFrustum = f; return false; }; s.add(o); renderer.setRenderTarget(rt); renderer.render(s, new THREE.PerspectiveCamera()); renderer.setRenderTarget(old); rt.dispose();
  };

  // While the renderer draws the scene it gets a flat list of what this system wants drawn instead of the whole tree of the house: thousands
  // of nodes less to visit per pass. Outside of a pass scene.children is the real thing.
  const flat = [], shut = [], self = []; let tree = null, count = 0, selves = 0;      // shut: closed doors in view whose room is not
  const drawn = (r) => !r.culled && !r.batched && !r.far;
  /** Would the renderer reach this object through the tree, and not already below a mesh of the list? */
  function alone(o, scene) { for (let p = o.parent; p; p = p.parent) { if (!p.visible) return false; if (p === scene) return true; if (p.hsRec && drawn(p.hsRec)) return false; } return false; }
  /** Fits the list into the passes of this scene. V.direct = true: draw the scene as it is (warmup.js). */
  V.install = (scene) => {
    scene.onBeforeRender = (renderer) => {
      V.settle(scene); if (V.direct || !records || !plan || renderer.shadowMap.enabled) return;       // shadow maps of three.js itself need everything
      let n = 0; const all = applied?.all, kids = scene.children;                                      // written over the old list: emptying it first would throw its memory away in every pass
      for (let i = 0; i < kids.length; i++) if (kids[i].hsPose === undefined) flat[n++] = kids[i];      // lights, sky, effects: whatever is not registered here
      if (!all && !V.loose) for (let i = 0; i < selves; i++) { const r = self[i]; if (drawn(r) && r.mesh.visible && alone(r.mesh, scene)) flat[n++] = r.mesh; }          // self: what draws itself, noted by apply()
      else for (const room of records.byRoom.keys()) if (all || V.visibleRooms.has(room)) { const recs = records.byRoom.get(room); for (let i = 0; i < recs.length; i++) { const r = recs[i]; if (drawn(r) && r.mesh.visible && alone(r.mesh, scene)) flat[n++] = r.mesh; } }
      if (!all) for (let i = 0; i < shut.length; i++) { const p = shut[i]; for (let k = 0; k < p.body.length; k++) { const r = p.body[k]; if (!V.visibleRooms.has(r.room) && drawn(r) && r.mesh.visible && alone(r.mesh, scene)) flat[n++] = r.mesh; } }      // a leaf that was used belongs to the room it stands in now (records.js, move): when that one is in view it is in the list already
      for (const b of batches.batches) if (!b.culled && b.parent?.parent) flat[n++] = b;
      if (distant && !all) for (const b of distant.batches) if (!b.culled && b.parent?.parent) flat[n++] = b;
      for (const o of strangers) { if (o.hsPose !== undefined || o.hsRec || !o.parent) strangers.delete(o); else if (alone(o, scene)) flat[n++] = o; }
      flat.length = n; count = n; tree = scene.children; scene.children = flat;
    };
    scene.onAfterRender = () => V.settle(scene);
  };
  /** Puts the tree back (also after a pass that ended with an error), with what was added in the meantime. */
  V.settle = (scene) => { if (!tree) return; for (let i = count; i < flat.length; i++) tree.push(flat[i]); scene.children = tree; tree = null; };

  /** Clips a doorway against the near plane and returns its bounds in NDC, cut to the parent's view, or null. */
  function project(points, vp, near, parent, out) {
    let n = 0; const poly = _p4;
    for (let i = 0; i < points.length; i++) {
      const a = points[i], b = points[(i + 1) % points.length], A = clip(a, vp, tA), B = clip(b, vp, tB), ina = A.w > near, inb = B.w > near;
      if (ina) poly[n++].copy(A); if (ina !== inb) { const t = (near - A.w) / (B.w - A.w); poly[n++].copy(A).lerp(B, t); }
    }
    if (n < 3) return null; let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let i = 0; i < n; i++) { const p = poly[i], x = p.x / p.w, y = p.y / p.w; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    x0 = Math.max(x0 - 0.01, parent[0]); y0 = Math.max(y0 - 0.01, parent[1]); x1 = Math.min(x1 + 0.01, parent[2]); y1 = Math.min(y1 + 0.01, parent[3]);
    if (x1 <= x0 || y1 <= y0) return null; out[0] = x0; out[1] = y0; out[2] = x1; out[3] = y1; return out;
  }
  /** Bounds of everything that shows the space behind a portal, in `out`. */
  function bounds(p, vp, near, parent, out) {
    let any = false; for (const f of p.faces) { const r = project(f, vp, near, parent, any ? face : out); if (!r) continue; if (!any) { any = true; continue; } out[0] = Math.min(out[0], r[0]); out[1] = Math.min(out[1], r[1]); out[2] = Math.max(out[2], r[2]); out[3] = Math.max(out[3], r[3]); }
    return any ? out : null;
  }
  /** Rectangles in use: one per doorway one looks through behind the other, and one per room. */
  const face = new Float64Array(4), ways = [], views = new Map(), way = (depth) => (ways[depth] ??= new Float64Array(4));
  const tA = new THREE.Vector4(), tB = new THREE.Vector4();
  function clip(p, vp, out) { return out.set(p.x, p.y, p.z, 1).applyMatrix4(vp); }

  /** Is the eye standing in this opening (or already a bit past it)? Then everything behind it is in full view. */
  function inside(eye, p, sign) {
    const s = _v.subVectors(eye, p.center).dot(p.normal) * sign; if (s < -0.4 || s > 1.6) return false;
    _v.copy(eye).addScaledVector(p.normal, -s * sign); return p.box.distanceToPoint(_v) < 0.45;
  }

  // From inside one looks out through several windows. All of them together are nearly the whole picture, one by one they show little: a tree has to be in one of them.
  const panes = [], packs = [], area = (r) => (r[2] - r[0]) * (r[3] - r[1]); let looks = 0;
  function pane(rect) {
    for (let i = 0; i < looks; i++) { const q = panes[i], x0 = Math.min(q[0], rect[0]), y0 = Math.min(q[1], rect[1]), x1 = Math.max(q[2], rect[2]), y1 = Math.max(q[3], rect[3]); if ((x1 - x0) * (y1 - y0) > 1.12 * (area(q) + area(rect)) && !(i === PANES - 1 && looks === PANES)) continue; q[0] = x0; q[1] = y0; q[2] = x1; q[3] = y1; return; }
    (panes[looks] ??= new Float64Array(4)).set(rect); looks++;
  }
  function walk(camera) {
    rects.clear(); shut.length = 0; looks = 0; const eye = _eye.setFromMatrixPosition(camera.matrixWorld), vp = _m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), depthMax = sys.settings.portalDepth;
    let start = plan.roomAt(eye, 0.45); if (!start && !plan.rooms.size) start = null; const home = start ?? OUTSIDE; V.cameraRoom = start;
    /** Adds a piece of the picture to the view of a room. false: it had all of it already. */
    const widen = (room, rect) => {
      const old = rects.get(room); if (!old) { let v = views.get(room); if (!v) views.set(room, (v = new Float64Array(4))); v.set(rect); rects.set(room, v); return true; } if (rect[0] >= old[0] && rect[1] >= old[1] && rect[2] <= old[2] && rect[3] <= old[3]) return false;
      old[0] = Math.min(old[0], rect[0]); old[1] = Math.min(old[1], rect[1]); old[2] = Math.max(old[2], rect[2]); old[3] = Math.max(old[3], rect[3]); return true;
    };
    const visit = (room, rect, depth, from) => {
      if (room === OUTSIDE && home !== OUTSIDE) pane(rect); if (!widen(room, rect)) return;
      if (depth >= depthMax || (room === OUTSIDE && home !== OUTSIDE)) return;                    // from inside, do not look back in through other windows
      for (const p of plan.links.get(room) ?? []) {
        if (p === from || (p.closed && !p.body)) continue; const sign = p.a === room ? 1 : -1, next = p.a === room ? p.b : p.a;
        if (!p.closed && inside(eye, p, sign) && (room === home || (rect[0] <= -1 && rect[1] <= -1 && rect[2] >= 1 && rect[3] >= 1))) { visit(next, rect, depth + 1, p); continue; }
        if (_v.subVectors(eye, p.center).dot(p.normal) * sign > 0.05) continue;                   // seen from behind
        const r = bounds(p, vp, camera.near, rect, way(depth)); if (!r) continue;
        if (home === OUTSIDE && (r[2] - r[0]) * (r[3] - r[1]) < 0.0004) continue;                  // a window two streets away
        if (p.closed) { if (!shut.includes(p)) shut.push(p); continue; }                           // a shut door: nothing behind it, but the door itself is in view
        visit(next, r, depth + 1, p);
      }
    };
    visit(home, FULL, 0, null);
    // stairs of the next floor that hang in a room in view: draw their room too, but look no further from there
    for (const h of plan.hanging) { const view = rects.get(h.a), r = view && (h.box.containsPoint(eye) ? view : bounds(h, vp, camera.near, view, way(0))); if (r) widen(h.b, r); }
    let n = 0; for (let i = 0; i < shut.length; i++) if (!rects.has(shut[i].home)) shut[n++] = shut[i]; shut.length = n;      // a door hangs in the room it opens into: when that one is in view it is drawn with it
  }
  const _eye = new THREE.Vector3(), eyes = new Float64Array(17);      // where the eye was in the picture before, and when it moved last

  /** Four side planes (x, y, z, d) of a view that is limited to an NDC rectangle, a little wider than the picture (temporal jitter). */
  function sidePlanes(rect, vp, out, at = 0) { const e = vp.elements; plane(out, at, e, 0, 1, rect[0] - 0.01); plane(out, at + 1, e, 0, -1, rect[2] + 0.01); plane(out, at + 2, e, 1, 1, rect[1] - 0.01); plane(out, at + 3, e, 1, -1, rect[3] + 0.01); return out; }
  /** The same for every window one looks out through, or null when it is one. */
  function windows(vp) { if (looks < 2 || oneView) return null; const out = (packs[looks] ??= new Float32Array(16 * looks)); for (let i = 0; i < looks; i++) sidePlanes(panes[i], vp, out, i * 4); return out; }
  const oneView = without(sys).has('panes_apart');
  const throughNone = (O, x, y, z, rad) => { for (let w = 0; w < O.length; w += 16) { let out = false; for (let k = w; k < w + 16; k += 4) if (O[k] * x + O[k + 1] * y + O[k + 2] * z + O[k + 3] < -rad) { out = true; break; } if (!out) return false; } return true; };
  function plane(out, k, e, i, s, lim) {
    const a = s * (e[i] - lim * e[3]), b = s * (e[4 + i] - lim * e[7]), c = s * (e[8 + i] - lim * e[11]), d = s * (e[12 + i] - lim * e[15]), l = Math.sqrt(a * a + b * b + c * c) || 1;
    out[k * 4] = a / l; out[k * 4 + 1] = b / l; out[k * 4 + 2] = c / l; out[k * 4 + 3] = d / l;
  }

  // What the last answer for the eye of the person was made with. While all of it is the same (somebody stands and looks) nothing is asked.
  const last16 = new Float64Array(33).fill(NaN), shutWas = []; let own = false, restedFor = 0, keptAt = -1, saidAt = -1, era = 0, way_ = 0, wx = 0, wy = 0, wz = 0, ledger = '';
  function doorsSame() { const l = plan.portals ?? []; let same = l.length === shutWas.length; shutWas.length = l.length; for (let i = 0; i < l.length; i++) { const p = l[i], v = (p.closed ? 1 : 0) + (p.body ? 2 : 0); if (shutWas[i] !== v) { shutWas[i] = v; same = false; } } return same; }
  /** Has neither the eye nor the lens moved since the last picture? Notes both. */
  function eyeRests(camera, px, still) {
    const a = camera.matrixWorld.elements, b = camera.projectionMatrix.elements; let d = 0, e = 0; for (let i = 0; i < 16; i++) { d += Math.abs(a[i] - last16[i]); e += Math.abs(b[i] - last16[16 + i]); } const same = d < SAME && e < SHAKE && last16[32] === px + (still ? 0.5 : 0);
    if (!same) { for (let i = 0; i < 16; i++) { last16[i] = a[i]; last16[16 + i] = b[i]; } last16[32] = px + (still ? 0.5 : 0); } return same;
  }
  /** Numbers of the settings the answer depends on. */
  const settingsNow = () => { const s = sys.settings; return `${s.portalDepth}|${s.minPixels}|${s.far}|${sys.quality}|${distant?.on}|${distant?.batches.length}|${records.byRoom.size}|${plan.portals?.length}`; };
  function allSame() { if (saidAt !== V.said || keptAt !== V.version || (distant?.waits ?? false) || ledger !== settingsNow()) return false; for (const room of V.visibleRooms) { const recs = records.byRoom.get(room); if (recs !== undefined && recs.length > 0 && !(recs.sight?.same() ?? false)) return false; } return true; }

  /** all: no portals, no occlusion: shadow passes, mirrors, cube captures. */
  function apply(camera, { all = false } = {}) {
    if (!records) return; applied ??= { camera, all }; const mine = camera === sys.camera && !all;
    if (all || !plan) {
      own = false; era++; V.version++;
      for (const r of records.all()) { r.culled = false; r.far = 0; } for (const recs of records.byRoom.values()) if (recs.was) { recs.was.fill(0); recs.dark = false; } for (const b of batches.batches) b.culled = false; if (distant) for (const b of distant.batches) b.culled = true;
      applied.camera = camera; applied.all = all; if (!plan) { V.visibleRooms = new Set(records.byRoom.keys()); V.visibleOutside = true; if (!all) last = camera; } batches.veil?.(); distant?.veil(); return;
    }
    camera.updateMatrixWorld(); const px = (sys.canvas.height || 900) * 0.5 / Math.tan(THREE.MathUtils.degToRad(camera.fov ?? 50) / 2), minPx = sys.settings.minPixels, plain = V.plain;
    // distant.js: from where one point of a small picture is not larger than a pixel. Coarser while somebody walks: sharp again soon after the last step
    if (mine) { const e = camera.matrixWorld.elements; let d = 0; for (let i = 0; i < 16; i++) { d += Math.abs(e[i] - eyes[i]); eyes[i] = e[i]; } if (d > 0.002) eyes[16] = performance.now(); }
    const far = !!distant?.on, still = performance.now() - eyes[16] > STILL, drawnPx = px * Math.min(sys.render?.sharpness?.() ?? 1, 1);
    let rests = false; if (mine) { const same = eyeRests(camera, px, still), doors = doorsSame(); rests = same && doors && own && !plain && applied.camera === camera && !applied.all && (still || !(Math.abs(drawnPx - (distant?.held ?? drawnPx)) > drawnPx * 0.03)); if (rests && !V.loose && restedFor < REST && allSame()) { restedFor++; V.rested++; return; } } restedFor = 0;
    applied.camera = camera; applied.all = false; last = camera; own = mine; V.version++; saidAt = V.said; if (plain) era++; walk(camera); const vp = _m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), eye = _eye.setFromMatrixPosition(camera.matrixWorld);
    V.visibleRooms.clear(); V.visibleOutside = rects.has(OUTSIDE);
    let drawn = 0, culled = 0, hidden = 0; for (const b of batches.batches) b.culled = true;       // until a member is seen
    if (far) distant.begin(eye, px, drawnPx, still, mine);
    const ex = eye.x, ey = eye.y, ez = eye.z, small = minPx * minPx, big = 4 * px * px; if (mine) { way_ += Math.sqrt((ex - wx) ** 2 + (ey - wy) ** 2 + (ez - wz) ** 2); wx = ex; wy = ey; wz = ez; }      // way_: how far the eye has gone altogether
    const outer = windows(vp), trip = way_, turn = V.version, age = far ? distant.age ?? 0 : 0, memory = mine && far && !plain && distant.age !== undefined, numbers = !plain && !!occlusion && occlusion.usual !== undefined && occlusion.hides === occlusion.usual; selves = 0; V.loose = false;
    for (const room of records.byRoom.keys()) {
      const recs = records.byRoom.get(room), air = isOutside(room), O = air ? outer : null, rect = rects.get(air ? OUTSIDE : room), seen = !!rect || (!isOutside(room) && !plan.rooms.has(room)); if (seen) V.visibleRooms.add(room);
      const { ball, was } = recs.ball ? recs : plainly(recs), many = recs.length;
      if (!seen) { culled += many; if (recs.dark) continue; const S = recs.sight; for (let i = 0; i < many; i++) if (was[i] === 0) { const r = recs[i]; r.culled = true; was[i] = 1; if (S !== undefined && S.rec[i] === r) S.by[i] = OUT; } recs.dark = true; continue; } recs.dark = false;
      const S = (recs.sight ??= new Sight(recs)); S.fit(many, era); S.look(); const { rec, by, side, level, until, age: ages, piece, mem } = S;
      let P = planes.get(room); if (!P) planes.set(room, (P = new Float32Array(16))); const cut = !!rect; if (cut) sidePlanes(rect, vp, P); const view = O ?? (cut ? P : null);
      const a0 = P[0], b0 = P[1], c0 = P[2], d0 = P[3], a1 = P[4], b1 = P[5], c1 = P[6], d1 = P[7], a2 = P[8], b2 = P[9], c2 = P[10], d2_ = P[11], a3 = P[12], b3 = P[13], c3 = P[14], d3 = P[15];
      for (let i = 0, q = 0; i < many; i++, q += 4) {
        if (rec[i] !== recs[i]) S.load(i); const cx = ball[q], cy = ball[q + 1], cz = ball[q + 2], rad = ball[q + 3], w = by[i];
        let cull = cut && (a0 * cx + b0 * cy + c0 * cz + d0 < -rad || a1 * cx + b1 * cy + c1 * cz + d1 < -rad || a2 * cx + b2 * cy + c2 * cz + d2_ < -rad || a3 * cx + b3 * cy + c3 * cz + d3 < -rad), dist = 0;
        if (!cull && O !== null && throughNone(O, cx, cy, cz, rad)) cull = true;
        if (!cull) { const x = cx - ex, y = cy - ey, z = cz - ez, r2 = rad * rad; dist = x * x + y * y + z * z; if (dist > r2 * 4 && r2 * big < small * dist) cull = true; }      // farther than its size, and smaller than minPx on the screen
        if (!cull) {
          const s = side[i]; if (s !== 0 && (s === 1 ? ey < level[i] : s === -1 ? ey > level[i] : dist > (rad + NEAR) * (rad + NEAR)) && recs[i].blind.geo === recs[i].mesh.geometry) cull = true;      // a floor from below, a ceiling from above, the slabs in walls farther off (records.js). A holed one has another shape and is drawn
          else if (numbers ? S.hides(i, cx, cy, cz) : occlusion?.hides(recs[i])) { cull = true; hidden++; }
        }
        if (cull) { culled++; if (w !== OUT) { by[i] = OUT; was[i] = 1; recs[i].culled = true; } continue; }          // most of them end here, and what was out before is not even touched
        drawn++; was[i] = 0;
        if (memory && until[i] > trip && ((i + turn) & 15) !== 0 && (ages[i] === age || ((i + turn) & 3) !== 0)) { const f = piece[i]; if (f.on) { const o = f.batch, to = mem[i]; o.culled = false; if (to === STAIN) f.shown = o.stamp; if (w !== to) { const r = recs[i]; by[i] = to; r.culled = to === STAIN; r.far = to === STAIN ? 0 : to; } continue; } }      // the same as when it was seen last
        const r = recs[i], f = r.fars, to = f !== null && far ? distant.pick(r, f, view) : 0;      // 0: it draws itself (or its batch does), 1 and 2: one of the tiers of distant.js, 3: a batch of stains, then nobody else has to look at it
        by[i] = to; r.culled = to === STAIN; r.far = to === STAIN ? 0 : to; if (to !== 0) { const more = memory ? distant.slack : 0; if (more > 0) { until[i] = trip + more; piece[i] = distant.piece; ages[i] = age; mem[i] = to; } else until[i] = -1; continue; }
        until[i] = -1; if (r.batched) r.batch.culled = false; else self[selves++] = r;
      }
    }
    for (let i = 0; i < shut.length; i++) { const p = shut[i]; for (let k = 0; k < p.body.length; k++) { const r = p.body[k]; if (!r.culled || V.visibleRooms.has(r.room)) continue; r.culled = false; r.far = 0; if (r.list) { r.list.was[r.at] = 0; r.list.dark = false; const S = r.list.sight; if (S !== undefined) S.by[r.at] = UNKNOWN; } culled--; drawn++; if (r.batched) r.batch.culled = false; } }
    stats.drawn = drawn; stats.culled = culled; stats.hidden = hidden; batches.veil?.(); distant?.veil();
    if (rests) { for (const room of V.visibleRooms) records.byRoom.get(room)?.sight?.keep(); ledger = settingsNow(); keptAt = V.version; }      // the second picture from the same place: from the third on it may rest
  }
  /** A list without the numbers beside it (tests): they are made for this one time. */
  const plainly = (recs) => { const ball = new Float64Array(recs.length * 4); recs.forEach((r, i) => ball.set([r.center.x, r.center.y, r.center.z, r.radius], i * 4)); return { ball, was: new Uint8Array(recs.length) }; };
  const isOutside = (room) => room === OUTSIDE || exteriorRooms.has(room) || named(room), names = new Map();
  /** Does the name say that it is outdoors? Asked once per room. */
  const named = (room) => { let v = names.get(room); if (v === undefined) names.set(room, (v = isExterior({ id: room }))); return v; };
  const exteriorRooms = new Set(); V.exteriorRooms = exteriorRooms;
  return V;
}
