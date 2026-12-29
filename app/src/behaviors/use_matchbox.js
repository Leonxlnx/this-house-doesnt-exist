// A box of matches. {"behavior": "use_matchbox"}; "count": how many are in it (default 21). A click with a free hand opens it a little and takes a match out; with a match in the hand
// the left button strikes it on the side. It rattles when it is shaken.
import * as THREE from 'three';
import { alive, boxOf, clamp, give, isHeld, islands, loose, mesh, pile, plain, propOf, sound, split, touch, v3 } from './use_common.js';

const _p = v3(), _n = v3();
let stick = null, head = null;
export default {
  name: 'use_matchbox',
  setup(node, hs, sys) { this.sys = sys; this.left = hs.count ?? 21; this.tray = null; this.out = 0; this.goal = 0; this.speed = v3(); this.heard = 0; },
  dispose() { this.parts?.undo(); this.parts = null; },
  learn() {
    if (this.box) return; const list = islands(this.node), b = boxOf(this.node); this.box = b; const s = b.getSize(v3()); this.long = s.x > s.z ? 'x' : 'z'; const sleeve = list.reduce((a, e) => (e.box.getSize(_p).y > (a?.box.getSize(_n).y ?? 0) + 1e-5 ? e : a), null); this.body = sleeve ? sleeve.box.clone() : b.clone(); const flat = this.body.getSize(v3()), edge = this.body.min[this.long], far = this.body.max[this.long];
    // everything that is lower than the sleeve and not a rim of it is the tray with its matches
    this.parts = split(this.sys, this.node, (e) => { if (e === sleeve) return null; const q = e.box.getSize(_p), c = e.box.getCenter(_n); return q.y < flat.y - 0.0018 || c[this.long] < edge || c[this.long] > far ? 'tray' : null; }, list); this.tray = this.parts.tray ?? null; const tb = this.tray ? boxOf(this.node, this.tray.children) : b; this.side = tb.getCenter(_p)[this.long] >= this.body.getCenter(_n)[this.long] ? 1 : -1;
  },
  /** The striking surface nearest to the person, world: where it begins, along it, outwards. */
  strip() { this.learn(); const { node, body } = this, o = this.long === 'z' ? 'x' : 'z', c = body.getCenter(v3()), s = body.getSize(v3()); node.updateWorldMatrix(true, false); let best = null, d = 1e9; for (const k of [-1, 1]) { const from = c.clone(); from[o] = k > 0 ? body.max[o] : body.min[o]; from[this.long] = c[this.long] - s[this.long] * 0.4; const w = node.localToWorld(from), e = w.distanceTo(this.sys.camera.position); if (e < d) { d = e; best = { from: w, dir: v3(+(this.long === 'x'), 0, +(this.long === 'z')).transformDirection(node.matrixWorld), normal: v3(o === 'x' ? k : 0, 0, o === 'z' ? k : 0).transformDirection(node.matrixWorld), length: s[this.long] * 0.8 }; } } return best; },
  prompt(ev) { return ev?.held || !this.left ? null : 'Take a match'; },
  interact(kind, ev) {
    if (kind !== 'use' || !this.left) return false; const { sys, node } = this; if (ev.tool ? !isHeld(sys, node) : ev.held) return false; if (ev.tool && sys.input?.down?.('Mouse2')) return false; this.learn(); this.goal = 0.02; this.shut = 1.4; sound(sys, 'paper_soft', node);
    if (!stick) { stick = new THREE.BoxGeometry(0.0021, 0.0021, 0.0405).translate(0, 0.00105, 0.0015); head = new THREE.SphereGeometry(0.0017, 8, 6).scale(1, 1, 1.5).translate(0, 0.00105, -0.0193); } const a = alive(mesh(stick, plain('match_wood', '#d9b98a', 0.75))), h = mesh(head, plain('match_head', '#a8322a', 0.8)); const b = this.box, at = v3((b.min.x + b.max.x) / 2, b.max.y + 0.006, (b.min.z + b.max.z) / 2); at[this.long] += this.side * 0.03;
    const r = loose(sys, { name: 'match', mass: 0.0015, mat: 'wood', meshes: [a, h], cols: [{ size: [0.003, 0.003, 0.043], at: [0, 0.0015, 0] }], pos: node.localToWorld(at), quat: node.getWorldQuaternion(new THREE.Quaternion()), hs: { behavior: ['use_match'], grip: { rot: [62, 0, 18], dist: 0.36, right: 0.05, up: -0.08 } } }); if (!r) return false; this.left--; this.last = r; pile(sys, 'match', r.node, 14); if (ev.tool) sys.grab.drop(); give(sys, r, { x: 0, y: 0.3, z: 0 }); if (!this.left) sys.ui?.note?.('That was the last match', 3); return true;
  },
  update(dt) {
    if (this.shut > 0 && (this.shut -= dt) <= 0) this.goal = 0; if (this.tray && this.out !== this.goal) { this.out += clamp(this.goal - this.out, -dt * 0.09, dt * 0.09); this.tray.position[this.long] = this.side * this.out; touch(this.sys, this.tray); }
    const r = propOf(this.sys, this.node); if (!r?.held) return; const jerk = _p.copy(r.lv).sub(this.speed).length(); this.speed.copy(r.lv); this.heard -= dt; if (jerk > 0.5 && this.heard <= 0 && this.left) { this.heard = 0.16; sound(this.sys, 'pills', r.p1, 0.35, 1.3); }
  },
};
