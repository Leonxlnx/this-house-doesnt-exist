// Tape measure. {"behavior": "use_measure"}. In the hand: right button on a point hooks the end of the blade there, then the case goes to the point one looks at and the reading stands at the
// bottom of the picture (feet, inches, eighths). Right button again: the reading stays, the blade snaps back. E pulls out two feet of blade, it stays (lock) until E lets it snap back.
// Longer than 16 ft (4.88 m) the hook lets go.
import * as THREE from 'three';
import { Steer, adopt, alive, boxOf, clamp, isHeld, mesh, note, orient, plain, release, sound, tapped, touch, v3 } from './use_common.js';

const MAX = 4.88, FREE = 0.61, WIDE = 0.019, N = 28, SNAP = 5.2, FOOT = 0.3048;
const _a = v3(), _b = v3(), _m = v3(), _d = v3(), _u = v3(), _s = v3(), _q = new THREE.Quaternion();
/** 1.03 m is 3 ft 4 1/2 in. */
export function feet(m) { let e = Math.round((m / 0.0254) * 8); const f = Math.floor(e / 96); e -= f * 96; const i = Math.floor(e / 8); let n = e % 8, d = 8; while (n && !(n % 2)) { n /= 2; d /= 2; } return [f ? `${f} ft` : '', i || n || !f ? `${i || !n ? i : ''}${i && n ? ' ' : ''}${n ? `${n}/${d}` : ''} in` : ''].filter(Boolean).join(' '); }
let blade = null;
/** The print of one foot: a tick every sixteenth, figures 1 to 12, the foot in red. */
function look() {
  if (blade) return blade; let map = null; try { const c = document.createElement('canvas'); c.width = 1024; c.height = 64; const g = c.getContext('2d'); g.fillStyle = '#e9c63c'; g.fillRect(0, 0, 1024, 64); g.fillStyle = '#1c1a14'; for (let i = 0; i < 192; i++) { const x = (i * 1024) / 192, h = i % 16 === 0 ? 64 : i % 8 === 0 ? 26 : i % 4 === 0 ? 20 : i % 2 === 0 ? 14 : 9; g.fillRect(x, 0, i % 16 ? 1.2 : 2, h); if (i % 16) g.fillRect(x, 64 - h * 0.7, 1.2, h * 0.7); } g.font = 'bold 30px Arial, sans-serif'; g.textAlign = 'right'; for (let i = 1; i <= 12; i++) { g.fillStyle = i === 12 ? '#b3261e' : '#1c1a14'; g.fillText(String(i), (i * 1024) / 12 - 5, 46); } map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.wrapS = THREE.RepeatWrapping; map.anisotropy = 8; } catch { map = null; /* no canvas: plain yellow */ }
  return (blade = plain('blade', map ? '#ffffff' : '#e9c63c', 0.35, { map, side: THREE.DoubleSide }));
}
export default {
  name: 'use_measure',
  setup(node, hs, sys) { this.sys = sys; this.steer = new Steer(sys); this.state = 'in'; this.L = 0; this.want = 0; this.lock = false; this.hook = v3(); this.end = v3(); this.g = null; this.said = 0; this.value = 0; this.tick = 0; this.hold = 0; this.off = sys.events?.on?.('drop', (e) => { if (e.node === node && this.state !== 'in' && !this.lock) this.back(); }); },
  dispose() { this.off?.(); if (this.steer.on) this.steer.stop(); this.wipe(); },
  /** Where the blade leaves the case: low on the -X end (blender/assets/small/hand_tools.py tape_measure, half the case is 37 mm). One that lies there with some blade out has its box further left. */
  mouth(out) { if (!this.m) { const b = boxOf(this.node); this.m = v3(clamp(b.min.x + 0.006, -0.040, -0.02), b.min.y + 0.0062, (b.min.z + b.max.z) / 2); } this.node.updateWorldMatrix(true, false); return out.copy(this.m).applyMatrix4(this.node.matrixWorld); },
  build() {
    if (this.g) return; const g = new THREE.BufferGeometry(), n = (N + 1) * 3, ix = []; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2)); for (let i = 0; i < N; i++) for (let j = 0; j < 2; j++) { const a = i * 3 + j; ix.push(a, a + 3, a + 1, a + 1, a + 3, a + 4); } g.setIndex(ix);
    this.g = new THREE.Group(); this.g.name = 'measure_blade'; this.strip = alive(mesh(g, look(), null, 'blade')); this.strip.frustumCulled = false; this.tab = mesh(new THREE.BoxGeometry(0.0009, 0.0125, 0.0185).translate(0, -0.0035, 0), plain('steel', '#c3c6c8', 0.32, { metalness: 1 }), null, 'blade_hook'); this.g.add(this.strip, this.tab); this.sys.scene.add(this.g); adopt(this.sys, this.g);
  },
  wipe() { if (!this.g) return; release(this.sys, this.g); this.g.removeFromParent(); this.strip.geometry.dispose(); this.tab.geometry.dispose(); this.g = null; },
  can(ev) { return this.state === 'in' && ev.distance < 1.9 ? 'Hook tape measure' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (!isHeld(sys, node) || !ev.tool) return false; if (kind === 'drag') return true;
    if (kind === 'use') { if (sys.input?.down?.('Mouse2')) return false; if (this.state === 'in') { this.lock = true; this.want = FREE; this.go('free'); } else if (!this.lock) { this.lock = true; sound(sys, 'lock', node); } else this.back(); return true; }
    if (kind === 'press') { if (this.state === 'in' && !(ev.distance < 1.9)) return false; this.at = ev.point?.clone() ?? null; return true; }
    if (kind === 'release') { if (!tapped(ev)) return true; if (this.state === 'in' && this.at) { this.hook.copy(this.at); this.go('hooked'); sound(sys, 'slip', this.at, 0.4); } else if (this.state !== 'in') { if (this.state === 'hooked') { note(sys, feet(this.value), 6); sys.events?.emit?.('measure', { node, metres: this.value, from: this.hook.clone(), to: this.to?.clone() }); this.hold = 0.8; } else this.back(); } return true; } return false;
  },
  go(state) { this.state = state; this.build(); this.L = state === 'free' ? 0.02 : this.mouth(_m).distanceTo(this.hook); this.value = this.L; sound(this.sys, 'tape_out', this.node); },
  back() { if (this.state === 'in' || this.state === 'back') return; this.mouth(_m); this.L = Math.max(0.02, this.end.distanceTo(_m)); this.state = 'back'; this.lock = false; this.hold = 0; if (this.steer.on) this.steer.stop(); },
  fixed(h) {
    const { sys, node, steer } = this; if (this.state === 'in') return; const held = isHeld(sys, node); if (this.state === 'back') { this.L -= SNAP * h; if ((this.tick += SNAP * h) > 0.35) { this.tick = 0; sound(sys, 'tape_out', node, 0.8, 1.3); } if (this.L <= 0.01) { this.state = 'in'; this.wipe(); sound(sys, 'tape_snap', node); } return; }
    if (this.state === 'free') { const was = this.L; this.L = Math.min(this.want, this.L + 1.1 * h); if (this.L > was && (this.tick += this.L - was) > 0.12) { this.tick = 0; sound(sys, 'tape_out', node); } return; }
    if (this.hold > 0 && (this.hold -= h) <= 0) { this.back(); return; }
    // the case follows the eyes along the surface as long as an arm reaches there
    const s = held ? sys.grab?.surface : null, ok = s?.point && s.distance < 1.75 && s.point.distanceTo(this.hook) > 0.05 && s.rec?.node !== node && !this.lock; if (ok && this.hold <= 0) { this.to = (this.to ?? v3()).copy(s.point); this.n = (this.n ?? v3()).copy(s.normal); if (!steer.on) steer.start(node, (this.mouth(_m), this.m), { speed: 3.2 }); }
    if (steer.on && !ok && this.hold <= 0) { steer.stop(); this.to = null; } if (steer.on) { _d.copy(this.hook).sub(this.to).normalize(); orient(_a.set(-1, 0, 0), _d, _b.set(0, 1, 0), Math.abs(_d.dot(this.n)) > 0.9 ? _u.set(0, 1, 0) : this.n, _q); steer.aim(_u.copy(this.to).addScaledVector(this.n, 0.007), _q); steer.fixed(h); }
    const L = this.mouth(_m).distanceTo(this.hook), v = this.to && steer.on ? this.to.distanceTo(this.hook) : L; this.tick += Math.abs(L - this.L); if (this.tick > 0.10) { this.tick = 0; sound(sys, 'tape_out', node, clamp(Math.abs(L - this.L) / h / 1.5, 0.3, 1)); } this.L = L; if (L > MAX) { note(sys, 'The tape is only 16 ft long'); this.back(); return; }
    if (this.hold <= 0) { this.value = v; if (held && (this.said -= h) <= 0) { this.said = 0.2; note(sys, feet(v), 1.2); } }
  },
  update() {
    if (!this.g) return; const M = this.mouth(_m); _u.set(0, 1, 0).applyQuaternion(this.node.getWorldQuaternion(_q)); if (this.state === 'hooked') this.end.copy(this.hook).addScaledVector(this.n && this.steer.on ? this.n : _u, 0.003); else { _d.set(-1, 0, 0).applyQuaternion(_q); if (this.state === 'back') _d.copy(this.end).sub(M).normalize(); this.end.copy(M).addScaledVector(_d, this.L); }
    const L = this.end.distanceTo(M), sag = this.state === 'free' ? 0.10 * L * L : Math.min(0.03, 0.006 * L * L), P = this.strip.geometry.attributes.position, W = this.strip.geometry.attributes.normal, U = this.strip.geometry.attributes.uv; _d.subVectors(this.end, M).normalize(); _s.crossVectors(_d, _u).normalize(); _b.crossVectors(_s, _d).normalize();
    for (let i = 0, k = 0; i <= N; i++) { const t = i / N, y = this.state === 'free' ? -sag * t * t : -sag * 4 * t * (1 - t); for (let j = -1; j <= 1; j++, k++) { P.setXYZ(k, M.x + (this.end.x - M.x) * t + _s.x * j * WIDE * 0.5 + _b.x * 0.0017 * j * j, M.y + (this.end.y - M.y) * t + y + _s.y * j * WIDE * 0.5 + _b.y * 0.0017 * j * j, M.z + (this.end.z - M.z) * t + _s.z * j * WIDE * 0.5 + _b.z * 0.0017 * j * j); W.setXYZ(k, _b.x - _s.x * j * 0.35, _b.y - _s.y * j * 0.35, _b.z - _s.z * j * 0.35); U.setXY(k, ((1 - t) * L) / FOOT, 0.5 - j * 0.5); } }
    P.needsUpdate = W.needsUpdate = U.needsUpdate = true; this.strip.geometry.computeBoundingSphere(); this.tab.position.copy(this.end); if (this.state === 'free') this.tab.position.y -= sag; this.tab.quaternion.copy(orient(_a.set(-1, 0, 0), _d, v3(0, 1, 0), _b)); touch(this.sys, this.g);
  },
};
