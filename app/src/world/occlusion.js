// Skips groups of small things that are completely hidden: plates in a closed cupboard, food in the fridge, the shelf behind the sofa.
// Neighbouring things form a cluster; after the opaque pass the box of a cluster is drawn invisibly inside a GPU occlusion query.
// The answer arrives a few frames later, so clusters start visible; while hidden they are tested in every second frame when the camera moves and in every eighth when it stands. Everything is shown again
// when the camera jumps, and what is near a door or drawer as soon as that moves; older answers do not count then.
// Off for stills (?shot=1) and with ?noocc.
import * as THREE from 'three';

const CELL = [0.7, 0.42, 0.7], GROW = 0.012, SLOTS = 48, RETEST = 24, WORTH = 4000, ALONE = 2500, LOST = 14;      // WORTH: triangles from which a question pays (one question is a draw call with three matrices and two more calls); ALONE: what a thing counts more that no batch draws; LOST: pictures without an answer after which a hidden thing is drawn again
//  GROW: a cupboard leaves only a centimetre or two around its plates
const _b = new THREE.Box3(), _v = new THREE.Vector3(), _d = new THREE.Vector3(), _f = new THREE.Frustum(), _m = new THREE.Matrix4();

// Asked for every cluster in every picture. They answer yes or no: a distance handed from one function to the next would be a new object each time.
const _p = new Float64Array(24);
/** Remembers the six planes of a view. */
function look(f) { for (let i = 0; i < 6; i++) { const p = f.planes[i]; _p[i * 4] = p.normal.x; _p[i * 4 + 1] = p.normal.y; _p[i * 4 + 2] = p.normal.z; _p[i * 4 + 3] = p.constant; } }
/** Is a part of the box in the view of look()? The same test as Frustum.intersectsBox. */
function inView(box) {
  const a = box.min, b = box.max; for (let i = 0; i < 24; i += 4) { const x = _p[i], y = _p[i + 1], z = _p[i + 2]; if (x * (x > 0 ? b.x : a.x) + y * (y > 0 ? b.y : a.y) + z * (z > 0 ? b.z : a.z) + _p[i + 3] < 0) return false; } return true;
}
/** Hidden groups take turns: one asks every "again" pictures, its neighbour in the list one picture later. All together they were up to 40 draw calls in one picture and none in the next seven. late: pictures since the last question. */
const waits = (late, turn, again) => late < 2 || (turn % again !== 0 && late < again + 4);
/** Is the point less than d away from the box? */
function near(box, p, d) {
  const a = box.min, b = box.max, x = p.x < a.x ? a.x - p.x : p.x > b.x ? p.x - b.x : 0, y = p.y < a.y ? a.y - p.y : p.y > b.y ? p.y - b.y : 0, z = p.z < a.z ? a.z - p.z : p.z > b.z ? p.z - b.z : 0; return x * x + y * y + z * z < d * d;
}

export function createOcclusion(sys, { visibility }) {
  const rooms = new Map(), slots = [], enabled = !sys.shot && !sys.params.has('noocc'), lastPos = new THREE.Vector3(1e9, 0, 0), lastDir = new THREE.Vector3(); let gl = null, frame = 0;
  const material = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide, fog: false, toneMapped: false }); material.userData.renderInternal = true; material.allowOverride = false; material.name = 'occlusion box';
  /** shown: answers to questions asked up to this frame are out of date. */
  const worth = (k) => { let n = 0; for (const r of k.recs) if (!r.far) { n += r.tris; if (!r.batched) n += ALONE; if (n >= WORTH) return true; } return false; };      // what a far batch draws (distant.js) costs next to nothing
  const show = (k, at = frame) => { k.hidden = false; k.shown = at; };
  const O = {
    enabled,
    /** Builds clusters for the resting small things of a room. */
    build(room, recs) {
      if (!enabled) return; const cells = new Map();
      for (const r of recs) {
        if (r.kind === 'static' || r.radius > 0.9) continue; const c = r.center, key = `${r.kind === 'prop' ? 1 : 0}|${Math.floor(c.x / CELL[0])}|${Math.floor(c.y / CELL[1])}|${Math.floor(c.z / CELL[2])}`;
        let k = cells.get(key); if (!k) cells.set(key, (k = { recs: [], box: new THREE.Box3(), hidden: false, busy: false, tested: -1000, shown: 0 })); k.recs.push(r); r.cluster = k; r.home = r.center.clone();
        const g = r.mesh.geometry; r.tris = (g.index ? g.index.count : g.attributes.position?.count ?? 0) / 3; if (!g.boundingBox) g.computeBoundingBox(); k.box.union(_b.copy(g.boundingBox).applyMatrix4(r.mesh.matrixWorld));
      }
      for (const k of cells.values()) k.box.expandByScalar(GROW); rooms.set(room.id, [...cells.values()]); for (const r of recs) if (r.cluster) visibility.stir?.(r);
    },
    remove(room) { rooms.delete(room.id); },
    /** Things that were taken out are drawn, things in a drawer that is shut again are hidden again. */
    hides: (r) => !!r.cluster && r.cluster.hidden && (!r.moved || r.center.distanceToSquared(r.home) < 4e-6),
    showAll(at = frame) { for (const l of rooms.values()) for (const k of l) show(k, at); },
    /** Something moved here (a door, a drawer, a lid): whatever it covered is drawn again at once. */
    wake(center, radius) { for (const l of rooms.values()) for (const k of l) if (near(k.box, center, radius)) show(k); },
    update() {
      if (!enabled || !sys.renderer) return; frame++; gl ??= sys.renderer.getContext(); if (!slots.length) for (let i = 0; i < SLOTS; i++) slots.push(slot());
      const cam = sys.camera; cam.getWorldDirection(_d); if (cam.position.distanceToSquared(lastPos) > 0.2 || _d.dot(lastDir) < 0.94) O.showAll(frame - 1); const again = cam.position.distanceToSquared(lastPos) > 1e-7 || _d.dot(lastDir) < 0.9999999 ? 2 : 8;      // the boxes of this frame are drawn with the new camera already
      lastPos.copy(cam.position); lastDir.copy(_d);
      for (const s of slots) if (s.k && s.asked && gl.getQueryParameter(s.query, gl.QUERY_RESULT_AVAILABLE)) { if (s.age > s.k.shown) s.k.hidden = !gl.getQueryParameter(s.query, gl.QUERY_RESULT); else s.k.tested = -1000; s.k.busy = false; s.k = null; s.asked = false; }
      // a box that was not drawn (outside the view) never gets an answer: free it, and count it as visible
      for (const s of slots) if (s.k && !s.asked && frame - s.age > 2) { s.k.busy = false; s.k.hidden = false; s.k = null; }
      let i = 0;
      for (const s of slots) s.box.visible = false; _f.setFromProjectionMatrix(_m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), cam.coordinateSystem, cam.reversedDepth); look(_f);
      for (let pass = 0; pass < 2; pass++) for (const room of rooms.keys()) {
        if (!visibility.visibleRooms.has(room)) continue; const list = rooms.get(room);
        for (let n = 0; n < list.length; n++) {
          const k = list[n]; if (k.busy || (pass === 0) !== k.hidden || (pass === 0 ? waits(frame - k.tested, frame + n, again) : frame - k.tested < RETEST + (n & 15))) { if (k.hidden && frame - k.tested > LOST) show(k); continue; }
          if (!worth(k)) { k.tested = frame; if (k.hidden) show(k); continue; }
          if (near(k.box, cam.position, 0.12) || !inView(k.box)) { k.hidden = false; continue; }
          while (i < slots.length && slots[i].k) i++; const s = slots[i++]; if (!s) { if (k.hidden && frame - k.tested > LOST) show(k); continue; } s.k = k; k.busy = true; k.tested = frame; s.asked = false; s.age = frame;
          k.box.getCenter(s.box.position); k.box.getSize(_v); s.box.scale.copy(_v); s.box.updateMatrix(); s.box.updateMatrixWorld(true); s.box.visible = true;
        }
      }
    },
    stats() { let n = 0, h = 0; for (const l of rooms.values()) for (const k of l) { n++; if (k.hidden) h++; } return { clusters: n, clustersHidden: h }; },
  };
  O.usual = O.hides;      // as long as nobody has put another question in its place (render/mirrors.js), visibility.js looks at its own numbers (late.js, hides)
  const geometry = new THREE.BoxGeometry(1, 1, 1);
  function slot() {
    const box = new THREE.Mesh(geometry, material), s = { box, query: gl.createQuery(), k: null, asked: false, age: 0, open: false };
    box.name = 'occlusion box'; box.userData.renderInternal = true; box.renderOrder = 1e6; box.visible = false; box.matrixAutoUpdate = false; box.castShadow = false;
    box.intersectsFrustum = function hit(f) { return f === visibility.mainFrustum && THREE.Mesh.prototype.intersectsFrustum.call(this, f); };
    box.onBeforeRender = (r, scene, camera) => { if (camera === sys.camera && s.k && !s.asked) { gl.beginQuery(gl.ANY_SAMPLES_PASSED_CONSERVATIVE, s.query); s.open = true; } };
    box.onAfterRender = () => { if (s.open) { gl.endQuery(gl.ANY_SAMPLES_PASSED_CONSERVATIVE); s.open = false; s.asked = true; } };
    sys.scene.add(box); return s;
  }
  return O;
}
