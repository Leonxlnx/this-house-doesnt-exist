// How flat glass cracks. Everything here is flat geometry in the frame of a pane (metres, x to the right, y up, z = the face that points along +n);
// no three.js scene, no physics. Written as generators, so a pattern can be cut in small slices while the thing that will break it is in the air.
import { rng } from './fracture.js';

const TAU = Math.PI * 2;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));

export function areaOf(P) { let s = 0; for (let i = 0, j = P.length - 1; i < P.length; j = i++) s += P[j].x * P[i].y - P[i].x * P[j].y; return s / 2; }
export function centreOf(P) {
  let s = 0, x = 0, y = 0; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const c = P[j].x * P[i].y - P[i].x * P[j].y; s += c; x += (P[j].x + P[i].x) * c; y += (P[j].y + P[i].y) * c; }
  if (Math.abs(s) < 1e-12) { x = y = 0; for (const p of P) { x += p.x / P.length; y += p.y / P.length; } return { x, y }; } return { x: x / (3 * s), y: y / (3 * s) };
}
/** Distance from a point to the outline, positive inside. The outline is convex and runs counter-clockwise. */
export function depthIn(P, x, y) { let d = Infinity; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const a = P[j], b = P[i], ex = b.x - a.x, ey = b.y - a.y, l = Math.hypot(ex, ey); if (l < 1e-9) continue; d = Math.min(d, (ex * (y - a.y) - ey * (x - a.x)) / l); } return d; }

/** Convex outline of a point set, counter-clockwise, corners that hardly stick out are dropped until `max` are left. */
export function hull2(pts, max = 12, tol = 2e-4) {
  const p = [...pts].sort((a, b) => a.x - b.x || a.y - b.y), half = (list) => { const h = []; for (const q of list) { while (h.length > 1) { const a = h[h.length - 2], b = h[h.length - 1]; if ((b.x - a.x) * (q.y - a.y) - (b.y - a.y) * (q.x - a.x) <= 1e-10) h.pop(); else break; } h.push(q); } h.pop(); return h; };
  const H = [...half(p), ...half([...p].reverse())].map((q) => ({ x: q.x, y: q.y })); return thin(H, max, tol);
}
/** Takes away the corners that change the outline least. */
export function thin(H, max, tol = 0) {
  const P = [...H]; for (;;) {
    if (P.length <= 3) return P; let best = -1, least = Infinity;
    for (let i = 0; i < P.length; i++) { const a = P[(i + P.length - 1) % P.length], b = P[i], c = P[(i + 1) % P.length], l = Math.hypot(c.x - a.x, c.y - a.y) || 1e-9, h = Math.abs((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)) / l; if (P.length > max ? h * l < least : h < least) { least = P.length > max ? h * l : h; best = i; } }
    if (P.length <= max && least > tol) return P; P.splice(best, 1);
  }
}

/** Cuts a convex polygon at nx x + ny y = d. Returns [the part below, the part above]; corners carry f = 1 when the edge that starts there lies on the frame. */
export function cut(P, nx, ny, d) {
  const A = [], B = [], n = P.length; let q = P[0], dq = nx * q.x + ny * q.y - d; if (dq === 0) dq = 1e-12;
  for (let i = 0; i < n; i++) {
    const p = q, dp = dq; q = P[(i + 1) % n]; dq = nx * q.x + ny * q.y - d; if (dq === 0) dq = 1e-12; if (dp < 0) A.push(p); else B.push(p);
    if (dp < 0 !== dq < 0) { const t = dp / (dp - dq), x = p.x + (q.x - p.x) * t, y = p.y + (q.y - p.y) * t; if (dp < 0) { A.push({ x, y, f: 0 }); B.push({ x, y, f: p.f }); } else { B.push({ x, y, f: 0 }); A.push({ x, y, f: p.f }); } }
  }
  return [A.length > 2 ? A : null, B.length > 2 ? B : null];
}

/**
 * Splits a pane into the pieces of a hit. outline: convex, counter-clockwise [{x, y}]; at: the point of the hit; power: energy over what the pane
 * can take (1 = just broken); hole: half size of the thing (m); style 'shatter' (long sharp pieces, a few rings), 'crack' (a few long legs that
 * stay), 'web' (mirrors and screens: many legs, closer rings).
 * Return value: [{poly: [{x, y, f}], area, c: {x, y}, d: distance from the hit, frame: length on the frame, side: 'top'|'bottom'|'side'|''}].
 */
export function* crackPattern({ outline, at, power = 1, hole = 0.03, style = 'shatter', seed = 1 }) {
  const rand = rng(seed), out = [], box = { x0: Infinity, x1: -Infinity, y0: Infinity, y1: -Infinity }; for (const p of outline) { box.x0 = Math.min(box.x0, p.x); box.x1 = Math.max(box.x1, p.x); box.y0 = Math.min(box.y0, p.y); box.y1 = Math.max(box.y1, p.y); }
  const W = box.x1 - box.x0, H = box.y1 - box.y0, size = Math.sqrt(W * H), mid = centreOf(outline), h = { x: at.x, y: at.y };
  for (let i = 0; i < 20 && depthIn(outline, h.x, h.y) < Math.min(0.012, size * 0.08); i++) { h.x += (mid.x - h.x) * 0.12; h.y += (mid.y - h.y) * 0.12; }      // a hit on the very edge starts a little inside
  const pane = outline.map((p) => ({ x: p.x, y: p.y, f: 1 })), small = clamp(size / 0.6, 0.35, 1), crack = style === 'crack', web = style === 'web';
  const legs = crack ? 5 + Math.floor(rand() * 2.4) : Math.round(clamp((web ? 9 : 10) + 2.6 * Math.log2(Math.max(1, power)) + (rand() - 0.5) * 3, 8, 19)), r0 = clamp(hole * (0.55 + 0.4 * rand()), 0.012, 0.07) * (crack ? 0.45 : 1) * Math.sqrt(small);
  const fork = (web ? 0.1 : 0.17) * small, chance = crack ? [0.55, 0.12, 0, 0] : web ? [1, 0.85, 0.65, 0.5, 0.4, 0.3] : [1, 0.62, 0.5, 0.42, 0.35, 0.3], grow = web ? 1.75 : 2.15;
  const dirs = []; { const base = rand() * TAU; for (let i = 0; i < legs; i++) dirs.push(base + ((i + (rand() - 0.5) * (crack ? 0.55 : 0.72)) / legs) * TAU); }
  const far = (P) => { let m = 0; for (const p of P) m = Math.max(m, Math.hypot(p.x - h.x, p.y - h.y)); return m; };
  const parts = [];
  const wedge = (P, a, w, k, r) => {                              // a: middle direction, w: its angle, k: number of the ring, r: where this piece begins
    const R = far(P), next = r * grow * (0.75 + 0.55 * rand());
    if (!crack && w * r > fork * (0.8 + 0.5 * rand()) && R - r > 0.09 * small) {              // too wide: the crack forks
      const g = a + (rand() - 0.5) * w * 0.3, nx = -Math.sin(g), ny = Math.cos(g), tilt = (rand() - 0.5) * 0.35, m = { x: h.x + Math.cos(g) * r, y: h.y + Math.sin(g) * r }, cx = nx * Math.cos(tilt) - ny * Math.sin(tilt), cy = nx * Math.sin(tilt) + ny * Math.cos(tilt);
      const [lo, hi] = cut(P, cx, cy, cx * m.x + cy * m.y); if (lo && hi) { wedge(lo, (a - w / 2 + g) / 2, w / 2, k, r); wedge(hi, (a + w / 2 + g) / 2, w / 2, k, r); return; }
    }
    if (k < chance.length && next < R * 0.8) {
      if (rand() < chance[k]) { const g = a + (rand() - 0.5) * 0.7, nx = Math.cos(g), ny = Math.sin(g), [lo, hi] = cut(P, nx, ny, nx * h.x + ny * h.y + next * Math.cos(w / 2)); if (lo && hi) { parts.push(lo); wedge(hi, a, w, k + 1, next); return; } }
      wedge(P, a, w, k + 1, next); return;
    }
    parts.push(P);
  };
  for (let i = 0; i < legs; i++) {
    const a = dirs[i], b = i + 1 < legs ? dirs[i + 1] : dirs[0] + TAU, w = b - a; let P = cut(pane, -Math.sin(a), Math.cos(a), -Math.sin(a) * h.x + Math.cos(a) * h.y)[1]; if (P) P = cut(P, -Math.sin(b), Math.cos(b), -Math.sin(b) * h.x + Math.cos(b) * h.y)[0]; if (!P) continue;
    const g = (a + b) / 2 + (rand() - 0.5) * 0.4, nx = Math.cos(g), ny = Math.sin(g), [core, rest] = cut(P, nx, ny, nx * h.x + ny * h.y + r0 * (0.6 + 0.7 * rand())); if (core && rest && !(crack && rand() < 0.5)) { parts.push(core); wedge(rest, (a + b) / 2, w, 0, r0); } else wedge(P, (a + b) / 2, w, 0, r0);
    yield;
  }
  // cracks are never quite straight: one smooth field bends all corners the same way, the frame stays where it is
  const kx = [rand() * TAU, rand() * TAU, rand() * TAU, rand() * TAU], f1 = 7 + 5 * rand(), f2 = 9 + 6 * rand(), amp = 0.011 * small;
  const bend = (p) => { const e = depthIn(outline, p.x, p.y), k = amp * clamp(e / (0.09 * small), 0, 1) * clamp((Math.hypot(p.x - h.x, p.y - h.y) - 0.02) / 0.15, 0, 1); return { x: p.x + k * (Math.sin(p.y * f1 + kx[0]) + 0.5 * Math.sin(p.x * f2 + kx[1])), y: p.y + k * (Math.sin(p.x * f1 + kx[2]) + 0.5 * Math.sin(p.y * f2 + kx[3])), f: p.f }; };
  const STEP = 0.075 * Math.max(0.6, small);
  let n = 0; for (const P0 of parts) {
    const list = []; const a0 = areaOf(P0);
    if (!crack && P0.length === 4 && a0 > 0.0012 * small && rand() < 0.22) { const c = rand() < 0.5 ? 0 : 1, a = P0[c], b = P0[c + 2], nx = -(b.y - a.y), ny = b.x - a.x, [lo, hi] = cut(P0, nx, ny, nx * a.x + ny * a.y + 1e-9); if (lo && hi && Math.min(areaOf(lo), areaOf(hi)) > a0 * 0.15) list.push(lo, hi); else list.push(P0); } else list.push(P0);
    for (const P of list) {
      const Q = []; for (let i = 0; i < P.length; i++) { const p = P[i], q = P[(i + 1) % P.length], l = Math.hypot(q.x - p.x, q.y - p.y); if (l < 2e-4) continue; Q.push(bend(p)); if (!p.f) for (let s = Math.min(8, Math.floor(l / STEP)), j = 1; j <= s; j++) Q.push(bend({ x: p.x + ((q.x - p.x) * j) / (s + 1), y: p.y + ((q.y - p.y) * j) / (s + 1), f: 0 })); }
      if (Q.length < 3) continue; const area = areaOf(Q); if (area < 1e-6) continue; const c = centreOf(Q); let frame = 0, fx = 0, fy = 0;
      for (let i = 0; i < Q.length; i++) if (Q[i].f) { const p = Q[i], q = Q[(i + 1) % Q.length], l = Math.hypot(q.x - p.x, q.y - p.y); frame += l; fx += (l * (p.x + q.x)) / 2; fy += (l * (p.y + q.y)) / 2; }
      let side = ''; if (frame > 0.004) { fx /= frame; fy /= frame; const dt = box.y1 - fy, db = fy - box.y0, ds = Math.min(fx - box.x0, box.x1 - fx); side = db <= dt && db <= ds ? 'bottom' : dt <= ds ? 'top' : 'side'; }
      out.push({ poly: Q, area, c, d: Math.hypot(c.x - h.x, c.y - h.y), frame, side });
    }
    if (++n % 6 === 0) yield;
  }
  out.sort((a, b) => a.d - b.d); return out;
}

const NEEDED = (n) => ({ faceV: 2 * n, faceI: 6 * (n - 2), edgeV: 12 * n, edgeI: 18 * n });
/**
 * Solid of one piece: two faces (glass) and the rim (side wall and a hair of bevel on both faces, that is the line one sees of a crack).
 * z0, z1: the two faces; nx, ny: tiny lean of the faces, so that no two pieces mirror the same thing; o: origin of the numbers.
 */
export function solid(piece, z0, z1, { bevel = 0.0007, nx = 0, ny = 0, o = piece.c } = {}) {
  const P = piece.poly, n = P.length, N = NEEDED(n), face = { position: new Float32Array(N.faceV * 3), normal: new Float32Array(N.faceV * 3), uv: new Float32Array(N.faceV * 2), index: new Uint16Array(N.faceI) }, edge = { position: new Float32Array(N.edgeV * 3), normal: new Float32Array(N.edgeV * 3), uv: new Float32Array(N.edgeV * 2), index: new Uint16Array(N.edgeI) };
  const I = []; bevel = Math.min(bevel, Math.sqrt(piece.area) * 0.12, (z1 - z0) * 0.45);
  for (let i = 0; i < n; i++) {                                    // the face ends a bevel's width inside the rim
    const a = P[(i + n - 1) % n], b = P[i], c = P[(i + 1) % n]; let ux = b.x - a.x, uy = b.y - a.y, vx = c.x - b.x, vy = c.y - b.y; const lu = Math.hypot(ux, uy) || 1, lv = Math.hypot(vx, vy) || 1; ux /= lu; uy /= lu; vx /= lv; vy /= lv;
    let mx = -(uy + vy), my = ux + vx; const l = Math.hypot(mx, my) || 1, k = Math.min(2.5, 1 / Math.max(0.35, (mx * -uy + my * ux) / l)); I.push({ x: b.x + (mx / l) * bevel * k, y: b.y + (my / l) * bevel * k });
  }
  const nl = 1 / Math.hypot(nx, ny, 1), fp = face.position, fn = face.normal, fu = face.uv, fi = face.index, ep = edge.position, en = edge.normal, eu = edge.uv, ei = edge.index, ox = o.x, oy = o.y;
  for (let i = 0; i < n; i++) for (let s = 0; s < 2; s++) { const k = (i + s * n) * 3, m = s ? nl : -nl; fp[k] = I[i].x - ox; fp[k + 1] = I[i].y - oy; fp[k + 2] = s ? z1 : z0; fn[k] = nx * m; fn[k + 1] = ny * m; fn[k + 2] = m; fu[(i + s * n) * 2] = I[i].x; fu[(i + s * n) * 2 + 1] = I[i].y; }
  // pieces are convex up to a slight bend: a fan is enough
  for (let i = 1, k = 0; i + 1 < n; i++) { fi[k++] = n; fi[k++] = n + i; fi[k++] = n + i + 1; fi[k++] = 0; fi[k++] = i + 1; fi[k++] = i; }
  let v = 0, x = 0; const point = (px, py, pz, mx, my, mz) => { const k = v * 3; ep[k] = px - ox; ep[k + 1] = py - oy; ep[k + 2] = pz; en[k] = mx; en[k + 1] = my; en[k + 2] = mz; eu[v * 2] = px; eu[v * 2 + 1] = py; v++; };
  const quad = (a, b, c, d, za, zc, mx, my, mz) => { point(a.x, a.y, za, mx, my, mz); point(b.x, b.y, za, mx, my, mz); point(c.x, c.y, zc, mx, my, mz); point(d.x, d.y, zc, mx, my, mz); ei[x++] = v - 4; ei[x++] = v - 3; ei[x++] = v - 2; ei[x++] = v - 4; ei[x++] = v - 2; ei[x++] = v - 1; };
  const zb0 = z0 + bevel * 0.5, zb1 = z1 - bevel * 0.5;
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n, a = P[i], b = P[j], l = Math.hypot(b.x - a.x, b.y - a.y) || 1, ex = (b.y - a.y) / l, ey = -(b.x - a.x) / l;
    quad(a, b, b, a, zb0, zb1, ex, ey, 0); quad(a, b, I[j], I[i], zb1, z1, ex * 0.45, ey * 0.45, 0.893); quad(I[i], I[j], b, a, z0, zb0, ex * 0.45, ey * 0.45, -0.893);
  }
  return { face, edge };
}

/** Eight corners of a simple prism inside a piece, for the collider. Four corners per face are all Rapier looks at. */
export function prism(piece, z0, z1, gap = 0.0012) {
  const c = piece.c, Q = thin(hull2(piece.poly, 12, 0), 4), out = new Float32Array(Q.length * 6);
  for (let i = 0; i < Q.length; i++) { const dx = Q[i].x - c.x, dy = Q[i].y - c.y, l = Math.hypot(dx, dy) || 1, k = Math.max(0.5, 1 - gap / l); out.set([dx * k, dy * k, z0, dx * k, dy * k, z1], i * 6); }
  return out;
}

/** The box around a piece along its longest side: {c: [x, y], half: [a, b], angle}. Small pieces are boxes to Rapier. */
export function tightBox(piece) {
  const Q = thin(hull2(piece.poly, 12, 0), 5), c = piece.c; let best = 0, ux = 1, uy = 0; for (let i = 0, j = Q.length - 1; i < Q.length; j = i++) { const x = Q[i].x - Q[j].x, y = Q[i].y - Q[j].y, l = Math.hypot(x, y); if (l > best) { best = l; ux = x / l; uy = y / l; } }
  let a0 = Infinity, a1 = -Infinity, b0 = Infinity, b1 = -Infinity; for (const p of Q) { const x = p.x - c.x, y = p.y - c.y, a = x * ux + y * uy, b = -x * uy + y * ux; a0 = Math.min(a0, a); a1 = Math.max(a1, a); b0 = Math.min(b0, b); b1 = Math.max(b1, b); }
  const a = (a0 + a1) / 2, b = (b0 + b1) / 2; return { c: [a * ux - b * uy, a * uy + b * ux], half: [Math.max(0.0015, ((a1 - a0) / 2) * 0.86), Math.max(0.0015, ((b1 - b0) / 2) * 0.86)], angle: Math.atan2(uy, ux) };
}

/** Rectangle minus rectangles, as few large rectangles as a simple sweep finds: what is left of a sash collider when panes are gone. */
export function rectsAround(outer, holes) {
  const cutAt = (k0, k1) => [...new Set([outer[k0], outer[k1], ...holes.flatMap((h) => [clamp(h[k0], outer[k0], outer[k1]), clamp(h[k1], outer[k0], outer[k1])])])].sort((a, b) => a - b);
  const X = cutAt('x0', 'x1'), Y = cutAt('y0', 'y1'), free = []; for (let j = 0; j + 1 < Y.length; j++) { const row = []; for (let i = 0; i + 1 < X.length; i++) { const x = (X[i] + X[i + 1]) / 2, y = (Y[j] + Y[j + 1]) / 2; row.push(!holes.some((h) => x > h.x0 && x < h.x1 && y > h.y0 && y < h.y1)); } free.push(row); }
  const out = [];
  for (let j = 0; j < free.length; j++) for (let i = 0; i < free[j].length; i++) {
    if (!free[j][i]) continue; let i1 = i; while (i1 + 1 < free[j].length && free[j][i1 + 1]) i1++; let j1 = j; const full = (r) => { for (let k = i; k <= i1; k++) if (!free[r][k]) return false; return true; }; while (j1 + 1 < free.length && full(j1 + 1)) j1++;
    for (let r = j; r <= j1; r++) for (let k = i; k <= i1; k++) free[r][k] = false; const b = { x0: X[i], x1: X[i1 + 1], y0: Y[j], y1: Y[j1 + 1] }; if (b.x1 - b.x0 > 0.002 && b.y1 - b.y0 > 0.002) out.push(b);
  }
  return out;
}
