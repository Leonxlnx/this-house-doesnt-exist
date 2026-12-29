// Playing: a piano or a computer keyboard is used with a free pointer. The exact key under every pointer (mouse, pen, up to ten fingers)
// goes down for as long as it is held, sliding plays a glissando, and the keys of the real keyboard work too.
//
// Any asset with at least MANY press joints can be played. Metadata on a key that helps: "note": 60 (MIDI number, piano) or
// "code": "KeyA" (KeyboardEvent.code, computer keyboard).
import * as THREE from 'three';

const MANY = 12;
/** Computer keys to semitones above the C on the left, like on every small synthesizer app: the middle row is white, the row above black. */
const PIANO = { KeyA: 0, KeyW: 1, KeyS: 2, KeyE: 3, KeyD: 4, KeyF: 5, KeyT: 6, KeyG: 7, KeyY: 8, KeyH: 9, KeyU: 10, KeyJ: 11, KeyK: 12, KeyO: 13, KeyL: 14, KeyP: 15, Semicolon: 16, Quote: 17 };
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _p = new THREE.Vector3(), _d = new THREE.Vector3(), _v = new THREE.Vector3();

export class Play {
  /** aim: Aim (exact rays). onExit: called with true when a click ended it, so the pointer may be captured again. */
  constructor(sys, aim, onExit) {
    this.sys = sys; this.aim = aim; this.onExit = onExit; this.root = null; this.keys = null; this.groups = new Map();
    this.fingers = new Map();                                             // pointer id or key code -> joint
    this.octave = 60; this.center = new THREE.Vector3(); this.fov = 0;   // fov: the lens to go back to, 0 = nothing to do
    this.off = [];
  }
  get active() { return !!this.keys; }

  /** The keys of the instrument a node belongs to, or null. */
  keysOf(node) {
    const root = this.aim.rootOf(node), all = this.sys.physics?.list; if (!all) return null; const r = this.sys.physics.byNode?.get(root); if (r?.kind === 'prop' && r.mass < 0.4) return null; let g = this.groups.get(root);      // a remote control is not an instrument
    if (!g || g.total !== all.length) { g = { total: all.length, root, keys: all.filter((j) => j.kind === 'press' && this.aim.rootOf(j.node) === root) }; this.groups.set(root, g); }
    return g.keys.length >= MANY ? g : null;
  }

  /** What the instrument is called: hs.name of the asset, or its id. */
  nameOf(g) { const n = g.root, hs = this.sys.hs?.(n) ?? {}; return hs.name ?? n.userData?.id ?? ''; }

  enter(node) {
    const g = this.keysOf(node); if (!g || this.active) return false; const { sys } = this, c = sys.canvas, pl = sys.player;
    this.root = g.root; this.keys = new Set(g.keys); this.byCode = new Map(); this.byNote = new Map();
    const box = new THREE.Box3(); for (const j of g.keys) { j.node.getWorldPosition(_v); box.expandByPoint(_v); if (j.hs.code) this.byCode.set(j.hs.code, j); const n = j.hs.note ?? j.hs.midi; if (Number.isFinite(n)) this.byNote.set(n, j); }
    box.getCenter(this.center); this.width = box.getSize(_v).length(); if (this.byNote.size) { const notes = [...this.byNote.keys()], lo = Math.min(...notes), hi = Math.max(...notes); this.octave = clamp(60, Math.ceil(lo / 12) * 12, Math.max(Math.floor((hi - 17) / 12) * 12, Math.ceil(lo / 12) * 12)); }
    if (pl) pl.frozen = true; this.fov ||= sys.view?.fov ?? 0; sys.input.enabled = false; sys.input.unlock?.();
    if (c?.addEventListener) {
      const on = (t, n, f) => { t.addEventListener(n, f); this.off.push(() => t.removeEventListener(n, f)); };
      on(c, 'pointerdown', (e) => this.down(e)); on(c, 'pointermove', (e) => this.move(e)); on(window, 'pointerup', (e) => this.up(e.pointerId)); on(window, 'pointercancel', (e) => this.up(e.pointerId)); on(window, 'blur', () => this.release());
    }
    this.off.push(sys.input.capture((e) => this.key(e)));
    sys.events?.emit('play', { on: true, node: g.root, notes: this.byNote.size > 0 }); return true;
  }

  exit(byClick = false) {
    if (!this.active) return; const { sys } = this; this.release(); for (const f of this.off.splice(0)) f(); this.keys = null; const root = this.root; this.root = null;
    if (sys.player) sys.player.frozen = false; sys.input.enabled = true; if (sys.canvas?.style) sys.canvas.style.cursor = '';
    sys.events?.emit('play', { on: false, node: root }); this.onExit?.(byClick);
  }
  release() { for (const id of [...this.fingers.keys()]) this.up(id); }

  // ---------------------------------------------------------------- fingers
  /** The key exactly under a point of the picture (-1..1), or null. Leaves the place that was hit in _p. */
  keyAt(x, y) {
    const cam = this.sys.camera; cam.updateMatrixWorld(); _d.set(x, y, 0.5).unproject(cam).sub(cam.position).normalize(); this.aim.exclude = null;
    if (!this.aim.cast(cam.position, _d, 4)) return null; const j = this.aim.recHit?.joint; if (!j || !this.keys.has(j)) return null; _p.copy(cam.position).addScaledVector(_d, this.aim.tHit); return j;
  }
  at(e) { const w = this.sys.canvas?.clientWidth || innerWidth, h = this.sys.canvas?.clientHeight || innerHeight; return this.keyAt((e.clientX / w) * 2 - 1, 1 - (e.clientY / h) * 2); }
  /** Near the front edge a key has more leverage: played there it is louder. Pens and touch screens that feel pressure use it. */
  strength(j, e) {
    if (e?.pointerType !== 'mouse' && e?.pressure > 0 && e.pressure !== 0.5) return clamp(0.2 + e.pressure * 0.8, 0.1, 1); if (!j.bh) return 0.6;
    const k = j.bh.x >= j.bh.y && j.bh.x >= j.bh.z ? 'x' : j.bh.y >= j.bh.z ? 'y' : 'z', cam = _v.copy(this.sys.camera.position); j.node.updateWorldMatrix(true, false); j.node.worldToLocal(cam); const side = Math.sign(cam[k] - j.bc[k]) || 1; j.node.worldToLocal(_p);
    return clamp(0.6 + (0.24 * side * (_p[k] - j.bc[k])) / (j.bh[k] || 1), 0.3, 0.9);
  }
  hold(id, j, velocity) { const was = this.fingers.get(id); if (was === j) return; if (was) this.up(id); if (!j) return; this.fingers.set(id, j); j.finger(true, velocity); }
  up(id) { const j = this.fingers.get(id); if (!j) return; this.fingers.delete(id); for (const o of this.fingers.values()) if (o === j) return; j.finger(false); }

  down(e) {
    const j = this.at(e); if (e.button > 0 || (!j && e.pointerType !== 'touch')) { this.exit(true); return; }
    e.preventDefault(); if (j) this.hold(e.pointerId, j, this.strength(j, e));
  }
  move(e) {
    const j = this.at(e); if (e.pointerType === 'mouse' && this.sys.canvas.style) this.sys.canvas.style.cursor = j ? 'pointer' : 'default';
    if (!e.buttons) return; if (j) this.hold(e.pointerId, j, this.strength(j, e)); else this.up(e.pointerId);
  }
  /** Typed keys. Returns true when the key belongs to the instrument. */
  key(e) {
    if (e.type === 'keyup') { this.up(e.code); return false; }
    if (e.code === 'Escape') { this.exit(false); return true; }
    const typed = this.byCode.get(e.code); if (typed) { this.hold(e.code, typed, 0.6); return true; }
    if (this.byNote.size && !e.ctrlKey && !e.metaKey && !e.altKey) {
      if (e.code === 'KeyZ' || e.code === 'KeyX') { if (!e.repeat) { const next = this.octave + (e.code === 'KeyZ' ? -12 : 12); if (this.byNote.has(next) || this.byNote.has(next + 12)) this.octave = next; } return true; }
      const j = this.byNote.get(this.octave + (PIANO[e.code] ?? NaN)); if (j) { if (!e.repeat) this.hold(e.code, j, e.shiftKey ? 0.85 : 0.58); return true; }
    }
    return false;
  }

  /** The person turns to the keys and the picture gets closer until all of them fit. */
  update(dt) {
    if (!this.active) { this.zoomBack(dt); return; } const pl = this.sys.player, cam = this.sys.camera, k = 1 - Math.exp(-dt * 5); _v.copy(this.center).sub(pl?.eye ?? cam.position); const d = _v.length(), h = Math.hypot(_v.x, _v.z);
    if (pl?.yaw !== undefined) { const yaw = Math.atan2(-_v.x, -_v.z), pitch = Math.atan2(_v.y, h); pl.yaw += Math.atan2(Math.sin(yaw - pl.yaw), Math.cos(yaw - pl.yaw)) * k; pl.pitch += (pitch - pl.pitch) * k; }
    if (this.fov && this.sys.setFov) { const want = clamp(THREE.MathUtils.radToDeg(2 * Math.atan((this.width * 0.62) / Math.max(d, 0.2))), 36, this.fov), now = this.sys.view.fov; if (Math.abs(want - now) > 0.05) this.sys.setFov(now + (want - now) * k); }
  }
  /** After playing: the lens goes back to where it was. */
  zoomBack(dt) {
    if (!this.fov || !this.sys.setFov) return; const now = this.sys.view.fov, d = this.fov - now;
    if (Math.abs(d) < 0.1) { this.sys.setFov(this.fov); this.fov = 0; } else this.sys.setFov(now + d * (1 - Math.exp(-dt * 7)));
  }
}
