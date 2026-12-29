// Dart board. {"behavior": "dart_board"} on the root, the part "board" has its origin in the middle of the bull, its face looks to +z (three) of the asset. dart.js throws; this file counts: 301, three darts a turn.
// A click with an empty hand takes the dart next to that point.
import * as THREE from 'three';
const ORDER = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5], _v = new THREE.Vector3();
export const boards = new Set();
/** x to the right, y up, metres from the middle of the bull. Gives [points, words]. */
export function score(x, y) {
  const r = Math.hypot(x, y) * 1000; if (r < 6.35) return [50, 'Bull', 2]; if (r < 15.9) return [25, 'Outer bull', 1]; if (r > 170) return [0, 'Outside', 0]; const n = ORDER[((Math.round((Math.atan2(x, y) / Math.PI) * 10) % 20) + 20) % 20]; if (r > 99 && r < 107) return [3 * n, `Treble ${n}`, 3]; if (r > 162) return [2 * n, `Double ${n}`, 2]; return [n, `${n}`, 1];
}
export default {
  name: 'dart_board',
  setup(node, hs, sys) { this.sys = sys; this.board = null; node.traverse((n) => { if (sys.hs(n)?.part === 'board') this.board = n; }); this.darts = new Set(); this.left = 301; this.turn = []; boards.add(this); this.off = sys.events?.on?.('grab', (e) => { if (this.darts.delete(e.node) && !this.darts.size) this.turn.length = 0; }); },
  dispose() { boards.delete(this); this.off?.(); },
  owns(node) { for (let n = node; n; n = n.parent) if (n === this.node) return true; return false; },
  /** Where on the board a point of the world lies, or null. */
  at(point) { if (!this.board) return null; this.board.updateWorldMatrix(true, false); this.board.worldToLocal(_v.copy(point)); return Math.abs(_v.z) < 0.03 && Math.hypot(_v.x, _v.y) < 0.2255 ? [_v.x, _v.y] : null; },
  hit(dart, point) {
    const p = this.at(point); if (!p) return null; this.darts.add(dart); const [n, word] = score(p[0], p[1]); if (this.turn.length >= 3) this.turn.length = 0; if (!this.turn.length) this.before = this.left; this.turn.push(n); let t = n ? `${word}${word === String(n) ? '' : `, ${n}`}` : 'Outside, nothing';
    if (this.left - n < 0) { this.left = this.before; this.turn.length = 3; t += '. Too many, the turn does not count'; } else if (this.left === n && n) { this.left = 301; this.turn.length = 0; t += '. Out! That leg is yours'; } else { this.left -= n; if (this.turn.length === 3) t += `. Turn ${this.turn.reduce((a, b) => a + b, 0)}, ${this.left} left`; } this.sys.ui?.note?.(t, 3.5); return n;
  },
  next(ev) { if (!ev?.point) return null; let best = null, d = 0.12; for (const n of this.darts) { const l = n.getWorldPosition(_v).distanceTo(ev.point); if (l < d) { d = l; best = n; } } return best; },
  prompt(ev) { return ev?.held ? null : this.next(ev) ? 'Take the dart' : null; },
  interact(kind, ev) { if (kind !== 'use' || ev.held || ev.tool) return false; const n = this.next(ev); return n ? this.sys.grab?.take?.(n) === true : false; },
};
