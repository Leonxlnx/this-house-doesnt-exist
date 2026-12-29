// A new room must not stop the picture when it is seen for the first time. Its shaders are built one after the other while the old
// rooms are drawn, then everything of it is drawn once into a single pixel: that sends the geometry to the card and makes the driver
// finish the shaders. All of it in portions (work.js).
// With the short shader (render/quick.js) nobody waits here for the long ones: a room is drawn once with the short one, the long ones come while it is looked at.
import * as THREE from 'three';
import { without } from '../render/config.js';

const always = () => true, MESHES = 5, VERTICES = 30000;       // per portion of first draws
const LARGE = 262144;            // bytes of a buffer from which on it goes to the card in rows. A batch of the kitchen has 10 MB: in one go that is a picture of 30 ms

export function createWarmup(sys, visibility) {
  let small = null; const all = !!sys.shot || without(sys).has('later'), cut = !without(sys).has('budget'), lights = [], whole = new THREE.OrthographicCamera(-150, 150, 150, -150, 0.1, 400), lamp = (o) => o.isLight && o.visible;
  whole.position.set(10, 200, 0); whole.lookAt(10, 0, 0); whole.updateMatrixWorld();
  const seen = new WeakMap();      // material -> kinds of meshes it was built for
  const sent = new WeakSet();      // arrays that are on the card already, or on their way
  const quick = () => { const q = sys.render?.parts?.quick; return q?.on ? q : null; };

  /**
   * Stands in for a mesh in these passes: same geometry and material, no children, never culled. A flat copy, never Object.create(mesh): the
   * browser stores an object that is the prototype of another one in a way that makes everything that reads or writes it up to 50 times slower.
   */
  function standIn(mesh) { const p = Object.assign(Object.create(Object.getPrototypeOf(mesh)), mesh); p.children = []; p.parent = null; p.visible = true; p.frustumCulled = false; p.intersectsFrustum = always; Object.defineProperties(p, { modelViewMatrix: { value: new THREE.Matrix4() }, normalMatrix: { value: new THREE.Matrix3() } }); return p; }
  /**
   * Runs fn while the scene consists of its lights and the given objects only. It has to be the real scene: three.js ties a material to the
   * lights of the scene it was built for and would look its shader up again otherwise.
   */
  function only(objects, fn) {
    const s = sys.scene, all = s.children, r = sys.renderer, old = r.getRenderTarget(), shadows = r.shadowMap.autoUpdate; lights.length = 0; for (const o of all) if (lamp(o)) lights.push(o);
    s.children = [...lights, ...objects]; r.shadowMap.autoUpdate = false; visibility.direct = true;
    try { return fn(s, r); } finally { visibility.direct = false; s.children = all; r.shadowMap.autoUpdate = shadows; r.setRenderTarget(old); }
  }
  const smallTarget = () => (small ??= new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }));
  const mainTarget = () => (sys.render && 'compileTarget' in sys.render ? sys.render.compileTarget : smallTarget());

  /** Every mesh of the room that is drawn by itself, and the batches. Members of a batch send their own geometry when somebody picks them up. */
  function drawn(group) { const out = []; group.traverse((o) => { if (o.isMesh && o.material && !/^col_/.test(o.userData.name ?? o.name) && !o.hsRec?.batched) out.push(o); }); return out; }
  const kind = (o) => (o.isBatchedMesh ? 1 : o.isInstancedMesh ? 2 : o.isSkinnedMesh ? 4 : 8);

  /** Orders the shader of one mesh and notes the promise. */
  function order(o, waiting) {
    const list = [].concat(o.material), k = kind(o); if (list.every((m) => (seen.get(m) ?? 0) & k)) return false; for (const m of list) seen.set(m, (seen.get(m) ?? 0) | k);
    try { waiting.push(only([], (scene, r) => { r.setRenderTarget(mainTarget()); return r.compileAsync(standIn(o), sys.camera, scene); }).catch((e) => sys.report('compile', e))); } catch (e) { sys.report('compile', e); } return true;
  }
  /** What the room is drawn with. later: things that lie in a batch and need a shader of their own only when somebody picks them up; about as many shaders again. */
  function* build(group, waiting, later) {
    const all = []; group.traverse((o) => { if (o.isMesh && o.material && !/^col_/.test(o.userData.name ?? o.name)) (later && o.hsRec?.batched ? later : all).push(o); }); yield;
    for (const o of all) if (order(o, waiting)) yield;
  }
  /** Those shaders, one after the other while nothing else is to be done: the first picture does not wait for them. */
  function* rest(group, later) {
    let open = 0, shown = false; for (const o of later) {
      while (open > 1) yield 'wait'; if (group.parent) shown = true; else if (shown) return; if (!o.parent) continue;      // the room has gone in the meantime
      const w = []; if (!order(o, w)) continue; for (const p of w) { open++; p.finally(() => { open--; }); } yield;
    }
  }
  function* draw(group) {
    const solid = [], clear = []; for (const o of drawn(group)) ([].concat(o.material).some((m) => m.transparent) ? clear : solid).push(o); yield; const id = group.userData?.room ?? null;
    for (const [list, target] of [[solid, mainTarget], [clear, smallTarget]]) for (let i = 0; i < list.length;) {
      const part = []; let n = 0; while (i < list.length && part.length < MESHES && n < VERTICES) { const o = list[i++]; n += o.geometry.attributes.position?.count ?? 0; part.push(o); }
      const kept = stage(part, id); if (kept) yield* sys.budget.waitFor(kept.sent); pixel(part, target, kept); yield;
    }
  }
  /** Draws these things into one pixel. kept: contents that are on the card already (stage). */
  function pixel(part, target, kept = null) {
    only(part.map(standIn), (scene, r) => {
      const t = target(), full = t?.viewport.clone(), back = handOver(r, kept); if (t) t.viewport.set(0, 0, 1, 1);
      try { r.setRenderTarget(t); r.render(scene, whole); } catch (e) { sys.report('first draw', e); } finally { t?.viewport.copy(full); back(); }
    });
  }
  /**
   * The large buffers of these things go to the card in rows over the next pictures, into buffers of our own that nobody draws from (budget.js, fill). three.js has not heard of them yet: whoever draws one of
   * these things in the meantime (a shadow map, 27 Dec) sends all of it himself as ever, and never sees half of it. Returns null when there is nothing large, or {map: array -> buffer, sent}. '?no=budget': everything in one go.
   */
  function stage(part, room) {
    const B = sys.budget, r = sys.renderer, gl = r?.getContext?.(); if (!cut || sys.shot || !B?.fill || !gl?.copyBufferSubData) return null; const map = new Map(), all = [], rank = room ? () => B.near(room) - 0.5 : null;
    const put = (at, index) => { const a = at?.data ?? at, data = a?.array;
      if (!ArrayBuffer.isView(data) || data.byteLength <= LARGE || sent.has(data)) return; sent.add(data); const b = gl.createBuffer(), kind = index ? gl.ELEMENT_ARRAY_BUFFER : gl.ARRAY_BUFFER, vao = gl.getParameter(gl.VERTEX_ARRAY_BINDING);
      gl.bindVertexArray(null); const was = index ? null : gl.getParameter(gl.ARRAY_BUFFER_BINDING);          // nobody draws without a list of attributes, and the index that hung there may be one that is gone already (a small room, instant.js: "attempt to use a deleted object", 28 Dec)
      gl.bindBuffer(kind, b); gl.bufferData(kind, data.byteLength, gl.STATIC_DRAW); gl.bindBuffer(kind, was); gl.bindVertexArray(vao);      // bound as what it is first: WebGL never copies an index into anything else
      map.set(data, { b, a, version: a.version }); all.push(B.fill(b, data, { rank }));
    };
    for (const o of part) { const g = o.geometry; put(g.index, true); for (const k in g.attributes) put(g.attributes[k], false); }
    return map.size ? { map, sent: Promise.all(all).catch((e) => { for (const x of map.values()) gl.deleteBuffer(x.b); map.clear(); throw e; }) } : null;
  }
  /** While a portion is drawn for the first time three.js makes its buffers: what is on the card already is copied there, by the card. Returns what puts bufferData back. */
  function handOver(r, kept) {
    const B = sys.budget, gl = r.getContext?.(); if (!cut || !B?.room || sys.shot || !gl?.bufferData) return () => {}; const own = gl.bufferData;
    gl.bufferData = function (target, data, usage, ...more) {
      const x = more.length ? undefined : kept?.map.get(data), b = x?.a.version === x?.version ? x?.b : undefined; if (!b) { if (data?.byteLength) B.room(data.byteLength); return own.call(this, target, data, usage, ...more); }
      own.call(this, target, data.byteLength, usage); gl.bindBuffer(gl.COPY_READ_BUFFER, b); gl.copyBufferSubData(gl.COPY_READ_BUFFER, target, 0, 0, data.byteLength); gl.bindBuffer(gl.COPY_READ_BUFFER, null); gl.deleteBuffer(b); kept.map.delete(data); return undefined;
    };
    return () => { delete gl.bufferData; if (gl.bufferData !== own) gl.bufferData = own; if (kept) { for (const x of kept.map.values()) gl.deleteBuffer(x.b); kept.map.clear(); } };          // left over: somebody else was faster and three.js has its own already, or its contents have changed since (version)
  }

  return {
    /** One more mesh that is not of a room (distant.js): its shader, and its geometry goes to the card in rows. Resolves when it can be drawn without a stop. */
    async one(o) {
      const q = quick(); if (q) await q.first; else { const w = []; order(o, w); await Promise.all(w); } const W = sys.world?.work; if (!cut || !W || !sys.budget?.fill || sys.shot || !o.geometry) return;
      const kept = stage([o], o.userData?.room ?? null); if (kept) await kept.sent; await W.run((function* () { pixel([o], [].concat(o.material).some((m) => m.transparent) ? smallTarget : mainTarget, kept); yield; })(), null, null, 'stand-in');
    },
    /** Builds the shaders of a room and draws it once. Resolves when it can be shown without a stop. seen: see work.js. */
    async shaders(group, work, seen = null, note = null) {
      if (!sys.renderer?.compileAsync) return; const q = quick(); if (q) { await q.first; await work.run(draw(group), seen, note ?? undefined, 'room first draw'); return; } const waiting = [], later = all ? null : []; let most = 0; const max = (ms) => { most = Math.max(most, ms); note?.(most); }; await work.run(build(group, waiting, later), seen, max);
      await Promise.race([Promise.all(waiting), new Promise((ok) => setTimeout(ok, 30000))]); await work.run(draw(group), seen, max);
      if (later?.length) work.idle(rest(group, later)).catch((e) => sys.report('compile', e));
    },
  };
}
