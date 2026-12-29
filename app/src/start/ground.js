// The ground for the first moments, until the physics is there: floors, walls and open doorways of spec/house.json as boxes. Nobody walks through a wall, through a shut door or up the stairs with it,
// and it is there with the first line of the program. Three axes, metres.
const BODY = 0.23, EPS = 1e-4;

/** no imports: H is spec/house.json, more: [[x0, z0, x1, z1]] further boxes nobody walks through (furniture) on the ground floor. */
export function createGround(H, more = []) {
  const levels = {}; const boxes = {};
  for (const [id, l] of Object.entries(H.levels)) { levels[id] = l.floor; boxes[id] = []; }
  for (const w of H.walls) {
    const x = Math.abs(w.a[0] - w.b[0]) < 1e-6, at = x ? w.a[0] : w.a[1], lo = Math.min(x ? w.a[1] : w.a[0], x ? w.b[1] : w.b[0]), hi = Math.max(x ? w.a[1] : w.a[0], x ? w.b[1] : w.b[0]), t = (H.thickness[w.kind] ?? 0.12) / 2, floor = levels[w.level]; if (!boxes[w.level]) continue;
    // where one can walk through: openings that begin at the floor and are no shut door
    const free = H.openings.filter((o) => o.wall === w.id && Math.abs((o.sill ?? 0) - floor) < 0.1 && !/door|window/.test(o.type)).map((o) => [o.from, o.to]).sort((a, b) => a[0] - b[0]); let from = lo;
    const put = (a, b) => { if (b - a > EPS) boxes[w.level].push(x ? [at - t, -b, at + t, -a] : [a, -at - t, b, -at + t]); }; for (const [a, b] of free) { put(from, a); from = Math.max(from, b); } put(from, hi);
  }
  boxes.f1?.push(...more);
  const levelAt = (y) => { let best = null, d = 1; for (const [id, f] of Object.entries(levels)) if (Math.abs(f - y) < d) { d = Math.abs(f - y); best = id; } return best; };
  return {
    /** Moves the feet p by dx, dz, slides along what is in the way. Changes p. */
    move(p, dx, dz) {
      const list = boxes[levelAt(p.y)]; if (!list) return p; const n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / 0.1));
      for (let i = 0; i < n; i++) {
        p.x += dx / n; p.z += dz / n;
        for (let k = 0; k < 2; k++) for (const b of list) {
          const x = Math.max(b[0], Math.min(b[2], p.x)), z = Math.max(b[1], Math.min(b[3], p.z)), ex = p.x - x, ez = p.z - z, d = Math.hypot(ex, ez); if (d >= BODY) continue;
          if (d > EPS) { p.x = x + (ex / d) * BODY; p.z = z + (ez / d) * BODY; continue; }
          const s = [p.x - b[0], b[2] - p.x, p.z - b[1], b[3] - p.z], m = s.indexOf(Math.min(...s)); if (m === 0) p.x = b[0] - BODY; else if (m === 1) p.x = b[2] + BODY; else if (m === 2) p.z = b[1] - BODY; else p.z = b[3] + BODY;
        }
      }
      return p;
    },
    boxes, levels,
  };
}
