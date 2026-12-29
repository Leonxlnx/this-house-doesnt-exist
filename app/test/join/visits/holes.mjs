// Is there a floor everywhere? Rays every 4 cm over whole storeys, then marbles where something is missing. Real rooms only.
import { fmt, xy } from './visit.mjs';
export const spots = (v, [x0, x1, y0, y1], from, floor, step = 0.04) => {
  const down = v.V(0, -1, 0), bad = [], all = (r) => r.kind === 'static'; let n = 0;
  for (let x = x0; x < x1; x += step) for (let y = y0; y < y1; y += step) { n++; const q = v.phys.raycast(v.V(x, from, -y), down, from - floor + 0.06, { filter: all }); if (!q) bad.push([x, y]); }
  // together what lies together
  const seen = new Set(), key = (a) => `${Math.round(a[0] / step)},${Math.round(a[1] / step)}`, by = new Map(bad.map((b) => [key(b), b])), groups = [];
  for (const [k, b] of by) { if (seen.has(k)) continue; const g = [], l = [b]; seen.add(k); while (l.length) { const c = l.pop(); g.push(c); for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]) { const o = `${Math.round(c[0] / step) + dx},${Math.round(c[1] / step) + dy}`; if (by.has(o) && !seen.has(o)) { seen.add(o); l.push(by.get(o)); } } } groups.push({ n: g.length, x: [Math.min(...g.map((a) => a[0])), Math.max(...g.map((a) => a[0]))], y: [Math.min(...g.map((a) => a[1])), Math.max(...g.map((a) => a[1]))], g }); }
  return { n, bad, groups: groups.sort((a, b) => b.n - a.n) };
};
const line = (g) => `x ${g.x.map(fmt).join('..')} y ${g.y.map(fmt).join('..')} (${g.n} places)`;
export const floors = (rooms, room, areas) => ({ rooms, room, async story(v) {
  for (const [name, a, from, z, open] of areas) await v.step(`a floor everywhere: ${name}`, async () => { const s = spots(v, a, from, z), real = s.groups.filter((g) => g.n > 1 && !(open ?? []).some(([x0, x1, y0, y1]) => g.x[0] >= x0 && g.x[1] <= x1 && g.y[0] >= y0 && g.y[1] <= y1)); v.holes = real; v.need(!real.length, `${real.length} holes: ${real.slice(0, 8).map(line).join('; ')}`); return `${s.n} places, all carry`; });
} });
export default floors(['f1_foyer', 'f2_hall', 'f1_study'], 'f1_foyer', [['foyer', [4.7, 9.3, 0.15, 4.7], 0.05, 0], ['study', [0.15, 4.5, 0.15, 4.7], 0.05, 0], ['upper hall', [4.7, 15.8, 4.9, 6.3], 3.45, 3.4], ['upper hall at the stairs', [8.27, 9.3, 4.0, 4.9], 3.45, 3.2], ['edge over the foyer', [4.7, 8.2, 4.62, 4.9], 3.45, 3.4]]);
