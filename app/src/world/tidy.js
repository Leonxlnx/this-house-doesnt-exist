// How tidy the house is. Every loose thing has a number from 0 to 5: from this untidiness on it is there (spec/tidy/README.md). What has a higher number than
// the chosen level is taken out of the room file before anything is made of it: no object, no geometry, no body, no behaviour, no light. The numbers come from
// build/tidy.json (cook/tools/tidy.mjs), which also knows what stands on what; without that file, and with ?no=tidy, everything stays.
//   level: ?mess=0..5, else the setting (sys.state 'ui.mess'), else 2. It holds for as long as the page is open: another level means a new start of the page
//   (again()), which puts the person back where they stood.
import * as THREE from 'three';
import { without } from '../render/config.js';

export const MOST = 5, STANDARD = 2, KEY = 'ui.mess';
const BACK = 'house.back';                   // sessionStorage: where the person stood
const NEAR = 0.0015;                         // metres: packing moves a corner by less than this
const CORD = /yarn|cord|cable/;              // materials of the cord of a lamp, as behaviors/tumble.js knows it

/** A whole number from 0 to 5, or null. */
export const level = (v) => { const n = v === null || v === undefined || v === '' ? NaN : Math.round(+v); return n >= 0 && n <= MOST ? n : null; };

export function createTidy(sys) {
  const off = without(sys).has('tidy'), now = off ? MOST : level(sys.params?.get?.('mess')) ?? level(sys.state?.get?.(KEY)) ?? STANDARD; let rooms = {};
  const S = { level: now, off, gone: 0, parts: 0, triangles: 0, cords: 0, skins: 0, old: [] };      // old: rooms whose cuts belong to another assembly

  /** From which level on this thing is there. key: its id, or <id of what it is part of>/<name>. */
  function numberOf(r, key) {
    const own = r.things?.[key]; if (own !== undefined) return own; if (!r.raw) return 0;         // the usual case: the tool has worked out every single thing
    const base = key.split('/')[0], b = base !== key ? r.things?.[base] : undefined; if (b !== undefined) return b;
    for (const [p, n] of r.groups ?? []) if (key.startsWith(p)) return n; return r.rest ?? 0;
  }
  const loose = (hs) => (typeof hs === 'string' ? /"prop":\s*true/.test(hs) : !!hs?.prop);
  /** extras: of a node, base: id of the nearest thing above it with one. named: things that are part of the house may only go when the file names them. */
  function goes(r, extras, name, base) {
    const id = extras?.id; if (loose(extras?.hs)) return numberOf(r, id ?? (base ? `${base}/${name}` : name)) > now;
    return !!id && (r.fixed?.[id] ?? 0) > now;
  }
  /** The numbers that belong to the assembly this room file is from (v). Between the assembly and the pack step the file has two: the new ones and, as `before`, those of the room the app still has. */
  const chosen = new Map(), fit = (id, v) => { const r = rooms[id]; if (!r || !v || !r.v || r.v === v) return r; return r.before?.v === v ? r.before : { ...r, cuts: undefined, old: true }; };
  const busy = (id, v) => { if (v) chosen.set(id, fit(id, v)); const r = off || now >= MOST ? null : chosen.get(id) ?? rooms[id]; return r && (r.rest || r.groups?.length || Object.keys(r.things ?? {}).length || r.fixed || r.cords || r.skins) ? r : null; };
  /** Takes the meshes of one thing away whose material `is` says yes to; not those of things that stand in it. */
  function strip(n, is) { const l = [], look = (m) => { if (m.isMesh && !m.children.length && is(m.material?.name ?? '')) l.push(m); for (const c of m.children) if (!c.userData.id) look(c); }; look(n); for (const m of l) m.removeFromParent(); return l.length; }

  /** The unpacked file of a room (packed.js) without what is not there. A generator like buildRoom, which gets the result. */
  function* thin(id, p, v) {
    const r = busy(id, v); if (!r) return p; const defs = [], from = [], lists = [];
    for (const t of p.nodes) { const l = JSON.parse(t); for (const d of l) { from.push(lists.length); defs.push(d); } lists.push(l); yield; }
    const scene = JSON.parse(p.scene), changed = new Set(); let n = 0;
    const keep = (list, base) => list.filter((i) => { const d = defs[i]; if (goes(r, d.extras, d.name, base)) { S.gone++; return false; } if (d.children) { const c = keep(d.children, d.extras?.id ?? base); if (c.length !== d.children.length) { d.children = c; changed.add(from[i]); if (!c.length) delete d.children; } } return true; });
    const nodes = []; for (const i of scene.nodes) { nodes.push(...keep([i], '')); if (++n % 200 === 0) yield; }
    if (nodes.length === scene.nodes.length && !changed.size) return p; yield;
    const texts = [...p.nodes]; for (const k of changed) { texts[k] = JSON.stringify(lists[k]); yield; } return { ...p, nodes: texts, scene: JSON.stringify({ ...scene, nodes }) };
  }
  /**
   * The finished objects of a room: whatever thin() has not seen (files that GLTFLoader reads), and the triangles of things that were melted into the room when
   * it was assembled (a cable, a leaflet): cuts of build/tidy.json, {name of the mesh: [[level, [x0, y0, z0, x1, y1, z1, ... the next box]], ... the next thing]}, world, three axes.
   * v: which assembly the room file is from. The boxes hold for the one they were measured in: in another one they would cut holes into whatever lies there now.
   * cords: {id of a lamp: level}: below it the lamp stands there without the cord that would run over the open floor (tumble.js lays none when the lamp brings none).
   * skins: {id: {material: level}}: below it this material of the thing is not there (the notes and finger marks on the front of the fridge).
   */
  function* clear(id, group, v) {
    const r = busy(id, v); if (!r) return; const out = [], look = (n, base) => { const u = n.userData; if (goes(r, u, u.name ?? n.name, base)) { out.push(n); return; } for (const c of n.children) look(c, u.id ?? base); };
    for (const c of group.children) look(c, ''); for (const n of out) { n.removeFromParent(); S.gone++; } yield;
    if (r.cords || r.skins) { const l = []; group.traverse((n) => { const k = n.userData.id; if (k && ((r.cords?.[k] ?? 0) > now || r.skins?.[k])) l.push([n, k]); }); for (const [n, k] of l) { if ((r.cords?.[k] ?? 0) > now) S.cords += strip(n, (m) => CORD.test(m)); const s = r.skins?.[k]; if (s) S.skins += strip(n, (m) => (s[m] ?? 0) > now); } }
    if (r.old) { S.old.push(id); console.info(`[tidy] ${id} was assembled anew: node cook/tools/tidy.mjs --new`); } if (!r.cuts) return; const list = []; group.traverse((n) => { const c = n.isMesh && r.cuts[n.userData.name ?? n.name]?.filter(([l]) => l > now); if (c?.length) list.push([n, c.map(([, b]) => b)]); });
    for (const [n, things] of list) { cut(n, things); yield; }
  }
  /** Takes the triangles out whose corners all lie in the boxes of one thing. The geometry keeps its corners, only the list of triangles gets shorter. things: [boxes, ...] */
  function cut(mesh, things) {
    const g = mesh.geometry, p = g.attributes.position, ix = g.index; if (!ix || !p) return; mesh.updateWorldMatrix(true, false); const m = mesh.matrixWorld, v = new THREE.Vector3(); let list = ix.array;
    for (const boxes of things) {
      const known = new Int8Array(p.count).fill(-1), next = new list.constructor(list.length); let k = 0;
      const inside = (i) => { if (known[i] >= 0) return known[i]; v.fromBufferAttribute(p, i).applyMatrix4(m); let hit = 0; for (let o = 0; o < boxes.length && !hit; o += 6) if (v.x > boxes[o] - NEAR && v.y > boxes[o + 1] - NEAR && v.z > boxes[o + 2] - NEAR && v.x < boxes[o + 3] + NEAR && v.y < boxes[o + 4] + NEAR && v.z < boxes[o + 5] + NEAR) hit = 1; return (known[i] = hit); };
      for (let i = 0; i < list.length; i += 3) { if (inside(list[i]) && inside(list[i + 1]) && inside(list[i + 2])) { S.triangles++; continue; } next[k++] = list[i]; next[k++] = list[i + 1]; next[k++] = list[i + 2]; } list = next.slice(0, k);
    }
    if (list.length === ix.array.length) return; S.parts++; if (!list.length) { mesh.removeFromParent(); return; } const { groups } = g; g.setIndex(new THREE.BufferAttribute(list, 1)); for (const q of groups) q.count = Math.min(q.count, Math.max(0, list.length - q.start));
  }

  return {
    level: now, stats: S, thin, clear,
    /** file: build/tidy.json as it was read, or null. */
    use(file) { rooms = file?.rooms ?? {}; },
    /** Is this thing, by its id, left out at the chosen level? For whoever wants to know why it is not there. */
    missing: (room, key) => { const r = busy(room); return !!r && (numberOf(r, key) > now || (r.fixed?.[key] ?? 0) > now); },
    /** The page once more with another level; the person comes back to where they are. */
    again(n) {
      const c = sys.camera, feet = sys.player?.position; try { if (c && feet) sessionStorage.setItem(BACK, JSON.stringify({ at: [feet.x, feet.y, feet.z], yaw: c.rotation.y, pitch: c.rotation.x })); } catch { /* no memory: the visit begins at the door */ }
      sys.state?.set?.(KEY, n); sys.state?.flush?.(); const u = new URL(globalThis.location.href); if (u.searchParams.has('mess')) { u.searchParams.set('mess', n); globalThis.location.replace(u.href); } else globalThis.location.reload();
    },
    /** Where the person stood before again(), once: {position, yaw, pitch} or null. */
    back() {
      try { const t = sessionStorage.getItem(BACK); if (!t) return null; sessionStorage.removeItem(BACK); const b = JSON.parse(t); if (![...b.at, b.yaw, b.pitch].every(Number.isFinite)) return null; return { position: new THREE.Vector3().fromArray(b.at), yaw: b.yaw, pitch: b.pitch }; } catch { return null; }
    },
  };
}
