// The way to a seat on one's own feet: straight when nothing stands there, around the furniture when something does, none when there is no room to pass.
import * as THREE from 'three';

/** Metres: size of a cell, distance between two looks at the ground, highest step up and down between them; what a light thing in the way costs per metre. */
const CELL = 0.15, LOOK = 0.09, UP = 0.21, DOWN = 0.24, SHOVE = 5;
const NEXT = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];

/**
 * me: {floorAt, meets(x, y, z, low, own) -> 0 free | 1 something light | 2 something that stays}. own: the chair one is going to, it slides out of the way when one
 * gets there. rim: the place is inside of something with a rim, a bathtub: the last steps go over it. most: metres. -> {at(t, out) -> point at a share t of the way, long: metres} or null.
 */
export function wayTo(me, from, to, { low = false, own = null, rim = false, most = 5 } = {}) {
  const d0 = Math.hypot(to.x - from.x, to.z - from.z), cells = new Map([['0,0', { x: from.x, y: from.y, z: from.z, light: 0 }]]); if (d0 > most) return null;
  /** The ground at a place for somebody who comes from height y: {x, y, z, light} or null. A ray is cheap, the foot is only asked where the ray finds a gap. */
  const step = (x, z, y) => {
    const left = own || rim ? Math.hypot(to.x - x, to.z - z) : 9, near = left < 0.5 ? own : null, over = rim && left < 0.95, good = (f) => f && f.y <= y + UP && f.y >= y - DOWN; let k = me.meets(x, y, z, low, near, over); if (k === 2) return null;
    let f = me.floorAt(x, z, y + 0.3, 0.3 + DOWN, near, true); if (!good(f)) f = me.floorAt(x, z, y + 0.3, 0.3 + DOWN, near); if (!good(f)) return over ? { x, y, z, light: 0 } : null;
    const h = f.y; if (Math.abs(h - y) > 0.03) k = me.meets(x, h, z, low, near, over); return k === 2 ? null : { x, y: h, z, light: k };
  };
  const cell = (i, j, y) => { const key = `${i},${j}`; let s = cells.get(key); if (s === undefined) cells.set(key, (s = step(from.x + i * CELL, from.z + j * CELL, y))); return s && Math.abs(s.y - y) <= DOWN ? s : null; };
  /** Straight from a to b. -> 0 free, 1 past light things, 2 no. exact: looks at the ground itself, otherwise at the cells. The points of the way go into `out`. */
  const line = (a, b, exact, out = null) => {
    const n = Math.max(1, Math.ceil(Math.hypot(b.x - a.x, b.z - a.z) / LOOK)); let y = a.y, worst = 0;
    for (let q = 1; q <= n; q++) { const x = a.x + ((b.x - a.x) * q) / n, z = a.z + ((b.z - a.z) * q) / n, s = exact ? step(x, z, y) : cell(Math.round((x - from.x) / CELL), Math.round((z - from.z) / CELL), y); if (!s) return 2; y = s.y; worst = Math.max(worst, s.light); out?.push(new THREE.Vector3(x, y, z)); }
    return Math.abs(y - b.y) > UP ? 2 : worst;
  };
  let pts = [new THREE.Vector3(from.x, from.y, from.z)]; const straight = line(from, to, true, pts);
  if (straight) {
    // A*: from cell to cell; a light thing in the way is worth a detour of some steps
    const open = [{ i: 0, j: 0, s: cells.get('0,0'), g: 0, walked: 0, f: d0, up: null }], best = new Map([['0,0', 0]]); let end = null, last = 2;
    while (open.length) {
      let m = 0; for (let q = 1; q < open.length; q++) if (open[q].f < open[m].f) m = q; const c = open[m]; open[m] = open[open.length - 1]; open.pop(); if (c.g > best.get(`${c.i},${c.j}`) + 1e-9) continue;
      if (Math.hypot(c.s.x - to.x, c.s.z - to.z) < CELL * 1.1 && (last = line(c.s, to, true)) < 2) { end = c; break; }
      for (const [di, dj] of NEXT) {
        const i = c.i + di, j = c.j + dj, d = di && dj ? CELL * Math.SQRT2 : CELL, left = Math.hypot(to.x - from.x - i * CELL, to.z - from.z - j * CELL), walked = c.walked + d; if (walked + left > most) continue;
        const key = `${i},${j}`, known = best.get(key) ?? Infinity; if (known <= c.g + d) continue; const s = cell(i, j, c.s.y); if (!s) continue; const g = c.g + d * (s.light ? SHOVE : 1); if (known <= g) continue; best.set(key, g); open.push({ i, j, s, g, walked, f: g + left, up: c });
      }
    }
    if (end) {
      const l = []; for (let c = end; c; c = c.up) l.push(c.s); l.reverse(); const light = l.some((s) => s.light) ? 1 : 0; pts.length = 1;
      for (let i = 0; i < l.length - 1;) { let j = l.length - 1; while (j > i + 1 && line(l[i], l[j], false) > light) j--; if (line(l[i], l[j], false, pts) === 2) pts.push(new THREE.Vector3(l[j].x, l[j].y, l[j].z)); i = j; }      // pulled tight like a string
      if (last < 2) line(l[l.length - 1], to, true, pts);
    } else if (straight === 2) return null;
  }
  pts.push(new THREE.Vector3(to.x, to.y, to.z)); for (let r = 0; r < 5 && pts.length > 2; r++) pts = pts.map((p, i) => { if (!i || i === pts.length - 1) return p; const q = p.clone().multiplyScalar(2).add(pts[i - 1]).add(pts[i + 1]).multiplyScalar(0.25); return straight && !rim && me.meets(q.x, q.y, q.z, low, own) === 2 ? p : q; });   // nobody turns on a corner, and nobody cuts one
  const len = [0]; for (let i = 1; i < pts.length; i++) len.push(len[i - 1] + pts[i].distanceTo(pts[i - 1])); const long = len[len.length - 1]; let k = 1;
  return { long, at(t, out) { const s = Math.min(Math.max(t, 0), 1) * long; if (s < len[k - 1]) k = 1; while (k < len.length - 1 && len[k] < s) k++; return out.lerpVectors(pts[k - 1], pts[k], len[k] > len[k - 1] ? (s - len[k - 1]) / (len[k] - len[k - 1]) : 1); } };
}
