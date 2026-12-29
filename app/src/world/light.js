// Baked light at runtime: probe volumes, the lighting context of each room and doorway, light groups with faders,
// the daylight weight, and the pool of small real lights.
import * as THREE from 'three';
import { toThree, shToThree } from '../core/axes.js';
import { SH_K, MAX_GROUPS } from './shader.js';
import { OUTSIDE, isExterior } from './plan.js';

const half = THREE.DataUtils.toHalfFloat;
const lum = (r, g, b) => r * 0.2126 + g * 0.7152 + b * 0.0722;

// ------------------------------------------------------------------ probes
/** Grid of L2 spherical harmonics for one room. Sky light and every light group are kept apart and mixed on the CPU into one 3D texture. */
export class ProbeVolume {
  /** data: file format of README section "Build files" (Blender axes) or {axes: 'three'} with the grid already in three axes. */
  constructor(data) {
    const st = Array.isArray(data.step) ? data.step : [data.step, data.step, data.step], blender = data.axes !== 'three', c = data.count;
    this.count = blender ? [c[0], c[2], c[1]] : [...c];
    this.step = blender ? new THREE.Vector3(st[0], st[2], st[1]) : new THREE.Vector3(...st);
    this.origin = blender ? toThree([data.origin[0], data.origin[1] + (c[1] - 1) * st[1], data.origin[2]]) : new THREE.Vector3(...data.origin);
    this.total = c[0] * c[1] * c[2];
    const k = SH_K[data.kind] ?? SH_K.radiance, take = (sh) => this.convert(sh, c, blender, k);
    this.sky = take(data.sh); this.groups = new Map(Object.entries(data.groups ?? {}).map(([id, sh]) => [id, take(sh)]));
    this.repair();
    const [nx, ny, nz] = this.count; this.mix = new Float32Array(this.total * 27); this.pixels = new Uint16Array(nx * ny * nz * 7 * 4);
    const t = (this.texture = new THREE.Data3DTexture(this.pixels, nx, ny, nz * 7)); t.format = THREE.RGBAFormat; t.type = THREE.HalfFloatType; t.colorSpace = THREE.NoColorSpace;
    t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping; t.unpackAlignment = 1;
    this.combine(1, [1, 1, 1], () => 0);
  }
  convert(sh, c, blender, k) {
    const flat = Array.isArray(sh[0]) || ArrayBuffer.isView(sh[0]) ? sh.flat(2) : sh, n = this.total, out = new Float32Array(n * 27), tmp = new Float32Array(27), [nx, ny] = this.count;
    if (flat.length !== n * 27) throw new Error(`probe data has ${flat.length} numbers, expected ${n * 27}`);
    let i = 0;
    for (let a = 0; a < c[2]; a++) for (let b = 0; b < c[1]; b++) for (let x = 0; x < c[0]; x++, i++) {
      const j = blender ? x + nx * (a + ny * (c[1] - 1 - b)) : i;                     // file: x, y, z. here: x, up, towards the street
      if (blender) shToThree(flat, i * 27, tmp, 0); else for (let q = 0; q < 27; q++) tmp[q] = flat[i * 27 + q];
      for (let q = 0; q < 9; q++) for (let ch = 0; ch < 3; ch++) out[j * 27 + q * 3 + ch] = tmp[q * 3 + ch] * k[q];
    }
    return out;
  }
  /** Probes inside walls or furniture are black: give them the average of their lit neighbours. */
  repair() {
    const { sky, total } = this, [nx, ny, nz] = this.count, L = new Float32Array(total); for (let i = 0; i < total; i++) L[i] = lum(sky[i * 27], sky[i * 27 + 1], sky[i * 27 + 2]);
    const mid = [...L].sort((a, b) => a - b)[total >> 1], sets = [sky, ...this.groups.values()]; let bad = []; for (let i = 0; i < total; i++) if (!(L[i] > mid * 0.04)) bad.push(i);
    if (!(mid > 0) || bad.length > total * 0.6) return;
    const dead = new Set(bad);
    for (let pass = 0; pass < 4 && bad.length; pass++) {
      const fixed = [];
      for (const i of bad) {
        const x = i % nx, y = ((i / nx) | 0) % ny, z = (i / (nx * ny)) | 0, near = [];
        for (const [a, b, c] of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) { const X = x + a, Y = y + b, Z = z + c; if (X < 0 || Y < 0 || Z < 0 || X >= nx || Y >= ny || Z >= nz) continue; const j = X + nx * (Y + ny * Z); if (!dead.has(j)) near.push(j); }
        if (near.length) { for (const s of sets) for (let q = 0; q < 27; q++) { let v = 0; for (const j of near) v += s[j * 27 + q]; s[i * 27 + q] = v / near.length; } fixed.push(i); }
      }
      for (const i of fixed) dead.delete(i); bad = bad.filter((i) => dead.has(i)); if (!fixed.length) break;
    }
  }
  /** Mix sky and groups into the texture. level(id) -> 0..1. */
  combine(skyLevel, tint, level) {
    const { mix, sky, total, pixels } = this, [nx, ny, nz] = this.count, parts = []; for (const [id, g] of this.groups) { const l = level(id); if (l > 0) parts.push([g, l]); }
    for (let i = 0; i < mix.length; i += 3) { let r = sky[i] * skyLevel * tint[0], g = sky[i + 1] * skyLevel * tint[1], b = sky[i + 2] * skyLevel * tint[2]; for (const [p, l] of parts) { r += p[i] * l; g += p[i + 1] * l; b += p[i + 2] * l; } mix[i] = r; mix[i + 1] = g; mix[i + 2] = b; }
    const N = nx * ny * nz, w = (slab, i, a, b, c, d) => { const o = (slab * N + i) * 4; pixels[o] = half(a); pixels[o + 1] = half(b); pixels[o + 2] = half(c); pixels[o + 3] = half(d); };
    for (let i = 0; i < total; i++) {
      const c = (q, ch) => mix[i * 27 + q * 3 + ch];
      for (let ch = 0; ch < 3; ch++) { w(ch, i, c(3, ch), c(1, ch), c(2, ch), c(0, ch)); w(3 + ch, i, c(4, ch), c(5, ch), c(6, ch), c(7, ch)); }
      w(6, i, c(8, 0), c(8, 1), c(8, 2), 1);
    }
    this.texture.needsUpdate = true;
  }
  /** Irradiance / pi at a point for a direction (trilinear, on the CPU). For fx and gameplay. */
  sample(p, n, out = new THREE.Color()) {
    const [nx, ny, nz] = this.count, g = [(p.x - this.origin.x) / this.step.x, (p.y - this.origin.y) / this.step.y, (p.z - this.origin.z) / this.step.z], N = [nx, ny, nz], a = [0, 0, 0], f = [0, 0, 0];
    for (let i = 0; i < 3; i++) { const v = Math.min(Math.max(g[i], 0), N[i] - 1); a[i] = Math.min(Math.floor(v), Math.max(N[i] - 2, 0)); f[i] = v - a[i]; }
    const b = [1, n.y, n.z, n.x, n.x * n.y, n.y * n.z, 3 * n.z * n.z - 1, n.x * n.z, n.x * n.x - n.y * n.y]; let R = 0, G = 0, B = 0;
    for (let k = 0; k < 8; k++) {
      const x = Math.min(a[0] + (k & 1), nx - 1), y = Math.min(a[1] + ((k >> 1) & 1), ny - 1), z = Math.min(a[2] + (k >> 2), nz - 1), w = (k & 1 ? f[0] : 1 - f[0]) * (k & 2 ? f[1] : 1 - f[1]) * (k & 4 ? f[2] : 1 - f[2]); if (!w) continue;
      const o = (x + nx * (y + ny * z)) * 27; for (let q = 0; q < 9; q++) { R += this.mix[o + q * 3] * b[q] * w; G += this.mix[o + q * 3 + 1] * b[q] * w; B += this.mix[o + q * 3 + 2] * b[q] * w; }
    }
    return out.setRGB(Math.max(R, 0), Math.max(G, 0), Math.max(B, 0));
  }
  /** Uniform values for the shader. */
  uniforms(suffix = '') {
    return { [`uShTex${suffix}`]: { value: this.texture }, [`uShO${suffix}`]: { value: this.origin }, [`uShI${suffix}`]: { value: new THREE.Vector3(1 / this.step.x, 1 / this.step.y, 1 / this.step.z) }, [`uShN${suffix}`]: { value: new THREE.Vector3(...this.count) } };
  }
}

// ------------------------------------------------------------------ colour of light
/** Black body colour, linear sRGB, luminance 1 (Kim et al. fit of the Planckian locus). */
export function kelvin(T, out = new THREE.Color()) {
  T = Math.min(Math.max(T, 1700), 15000); const t = 1000 / T, t2 = t * t, t3 = t2 * t;
  const x = T < 4000 ? -0.2661239 * t3 - 0.234358 * t2 + 0.8776956 * t + 0.17991 : -3.0258469 * t3 + 2.1070379 * t2 + 0.2226347 * t + 0.24039, x2 = x * x, x3 = x2 * x;
  const y = T < 2222 ? -1.1063814 * x3 - 1.3481102 * x2 + 2.18555832 * x - 0.20219683 : T < 4000 ? -0.9549476 * x3 - 1.37418593 * x2 + 2.09137015 * x - 0.16748867 : 3.081758 * x3 - 5.8733867 * x2 + 3.75112997 * x - 0.37001483;
  const X = x / y, Z = (1 - x - y) / y;
  return out.setRGB(Math.max(0, 3.2404542 * X - 1.5371385 - 0.4985314 * Z), Math.max(0, -0.969266 * X + 1.8760108 + 0.041556 * Z), Math.max(0, 0.0556434 * X - 0.2040259 + 1.0572252 * Z));
}

// ------------------------------------------------------------------ the lights of the house
/** Weight and tint of the baked daylight per time preset. Used while the render module does not say otherwise (sys.render.sky). */
const DAY = { morning: { level: 0.72, tint: [0.99, 1, 1.03] }, afternoon: { level: 1, tint: [1, 1, 1] }, evening: { level: 0.26, tint: [1.05, 0.95, 0.98] }, night: { level: 0.0035, tint: [0.55, 0.75, 1.25] } };

export function createLights(sys, materials) {
  const groups = new Map(), rooms = new Map(), portals = new Map(), dirty = new Set(), black = new THREE.Vector3();
  const sky = { level: 1, tint: [1, 1, 1] }, goal = { from: { ...DAY.afternoon }, to: DAY.afternoon, t: 1, d: 0 };
  const mixed = new Float64Array(4).fill(NaN);          // daylight (level, tint) the rooms were last mixed for

  // --------------------------------------------------------------- groups
  class Group {
    constructor(id) {
      this.id = id; this.carried = false; /* baked light hangs on it */ this.small = []; this.manual = sys.state.has(`light:${id}`); this.home = 1;
      this.level = this.goal = this.manual ? sys.state.get(`light:${id}`, 0) : Group.auto(id) ?? 0; this.speed = 0;
    }
    /** Nobody touched the switch yet: what the family has on at this hour (sys.lampPlan of behaviors/lamp.js), null = the thing looks after its lamp itself. Without a plan: off in daylight, on after sunset. */
    static auto(id) { if (sys.lampPlan) return sys.lampPlan(id); return sys.timeOfDay === 'afternoon' || sys.timeOfDay === 'morning' ? 0 : 1; }
    /** 1 = the lamp stands where it was baked, 0 = it was carried away and lights with small lights. */
    away(home) { if (home === this.home) return; this.home = home; touch(this.id); }
    get on() { return this.goal > 0; }
    /** level 0..1 (dimmer), fadeSeconds: filament and LED drivers take about 0.1 s. */
    set(level, fadeSeconds = 0.1, by = 'user') {
      level = Math.min(Math.max(+level || 0, 0), 1); if (by === 'user') { this.manual = true; sys.state.set(`light:${this.id}`, level); }
      if (level === this.goal && this.level === level) return; this.goal = level;
      if (fadeSeconds > 0) this.speed = Math.abs(level - this.level) / fadeSeconds; else { this.level = level; touch(this.id); }
      sys.events.emit('light', { id: this.id, level });
    }
    toggle() { this.set(this.on ? 0 : 1); }
  }
  const group = (id) => { let g = groups.get(id); if (!g) groups.set(id, (g = new Group(id))); return g; };
  const levelOf = (id) => groups.get(id)?.level ?? group(id).level;
  materials.powerOf = (id) => power(levelOf(id));
  /** A linear fader feels wrong to the eye: dimmers follow a square law. */
  const power = (l) => l * l;
  /** Share of the baked light of a group: nothing while it is off, nothing where its lamp was carried away (home, set by behaviors/lamp.js). */
  const baked = (id) => { const g = groups.get(id) ?? group(id); return power(g.level) * g.home; };
  function touch(id) { for (const c of rooms.values()) if (c.groups.includes(id) || c.volume?.groups.has(id)) dirty.add(c); for (const m of materials.emitters) if (m.userData.hs.group === id) m.emissiveIntensity = m.userData.hs.strength * power(levelOf(id)); }

  // --------------------------------------------------------------- open air
  /** The sky as a context with probes: the nine terms of materials.setSky, the same everywhere. For doors, which need it next to the light of their room. */
  const still = new ProbeVolume({ axes: 'three', origin: [0, 0, 0], step: 1, count: [1, 1, 1], sh: new Array(27).fill(0) }), borrowed = () => ({ ...still.uniforms(), ...still.uniforms('B'), uShPlane: { value: new THREE.Vector4(0, 0, 0, -1) } });
  const open = { key: 'open_air', room: OUTSIDE, groups: [], volume: still, lm: null, probes: borrowed(), skyScale: 1, scales: [] }, setSky = materials.setSky;
  materials.setSky = (a) => { setSky.call(materials, a); let same = true; for (let i = 0; i < 27; i++) { const v = Math.fround(a[i]); if (still.sky[i] !== v) { still.sky[i] = v; same = false; } } if (!same) still.combine(1, [1, 1, 1], () => 0); };
  materials.addPatch({ id: 'gate', order: 1, defines: (m, i) => (i.mode === 'lm' && i.light?.gate ? { HS_GATE: '' } : null) });
  /** Metres from a point to the grid of a probe volume. */
  const away = (v, p) => { let d = 0; for (const [k, i] of [['x', 0], ['y', 1], ['z', 2]]) { const lo = v.origin[k], hi = lo + (v.count[i] - 1) * v.step[k]; d += Math.max(lo - p[k], p[k] - hi, 0) ** 2; } return Math.sqrt(d); };
  /** What lights a thing outdoors: the nearest baked part of the outdoors that has probes, else the sky (`open`, for which a material needs no probes: mode 'env'). */
  function openAir(p) { let best = open, near = Infinity; for (const [id, c] of rooms) { if (!c.volume || !isExterior({ id })) continue; const d = away(c.volume, p); if (d < near) { near = d; best = c; } } return best; }
  /**
   * A door to the outside (portal of plan.js, from its room to OUTSIDE). What it shows to the room takes the light of the room, what it shows to the street that of
   * the open air, shut or open. shift: the plane where that changes, metres outwards from the middle of the wall. width: half of the blend.
   */
  function gate(p, shift, width) {
    const B = openAir(p.center), key = `${p.a}>${B.key}@${p.id},${shift}`; let c = portals.get(key); if (c) return c; const A = rooms.get(p.a), n = p.normal; if (!A?.probes) return null;
    c = { ...A, key, gate: true, probes: { ...(A.volume ?? still).uniforms(), ...B.volume.uniforms('B'), uShPlane: { value: new THREE.Vector4(n.x / width, n.y / width, n.z / width, -(p.center.dot(n) + shift) / width) } } };
    portals.set(key, c); return c;
  }

  // --------------------------------------------------------------- lighting contexts
  /**
   * What a room gives its materials. lm = {sky: Texture, skyScale, groups: [id], groupTex: array texture, scales: [..]} or null, volume = ProbeVolume or null.
   * The uniform objects are shared by all materials of the room, so faders write one place.
   */
  function addRoom(room, { lm = null, volume = null }) {
    const ids = (lm?.groups ?? []).slice(0, MAX_GROUPS), c = { key: room, room, groups: ids, volume, lm: null, probes: null, skyScale: lm?.skyScale ?? 1, scales: lm?.scales ?? [] };
    if (lm) c.lm = { uLmSky: { value: lm.sky }, uLmSkyK: { value: new THREE.Vector3(1, 1, 1) }, ...(lm.groupTex ? { uLmGrp: { value: lm.groupTex } } : {}), uLmLv: { value: new THREE.Vector4() }, uLmLw: { value: new THREE.Vector4() }, uLmLx: { value: new THREE.Vector4() }, uLmLin: { value: new THREE.Vector2(lm.sky?.userData.linear ? 1 : 0, lm.groupTex?.userData.linear ? 1 : 0) } };
    if (volume) c.probes = { ...volume.uniforms(), ...volume.uniforms('B'), uShPlane: { value: new THREE.Vector4(0, 0, 0, -1) } }; else if (lm) c.probes = borrowed();      // light maps without probes: what moves takes the sky, and no 3D sampler of the shader stays empty
    for (const id of ids) group(id).carried = true; if (volume) for (const id of volume.groups.keys()) group(id).carried = true;
    rooms.set(room, c); refresh(c); return c;
  }
  /** Doorway between two rooms: point on it, normal towards room b, half width of the blend in metres. */
  function portal(a, b, point, normal, width = 0.28) {
    const key = `${a}>${b}@${point.x.toFixed(2)},${point.y.toFixed(2)},${point.z.toFixed(2)}`; let c = portals.get(key); if (c) return c; const A = rooms.get(a), B = rooms.get(b); if (!A?.volume || !B?.volume) return A ?? null;
    c = { ...A, key, room: a, probes: { ...A.volume.uniforms(), ...B.volume.uniforms('B'), uShPlane: { value: new THREE.Vector4(normal.x / width, normal.y / width, normal.z / width, -point.dot(normal) / width) } } };
    portals.set(key, c); return c;
  }
  function removeRoom(room) {
    const c = rooms.get(room); if (!c) return; rooms.delete(room); dirty.delete(c); materials.forget(c); c.volume?.texture.dispose(); for (const u of Object.values(c.lm ?? {})) if (u.value?.isTexture) u.value.dispose();
    for (const [k, p] of portals) if (k.startsWith(`${room}>`) || k.includes(`>${room}@`)) { portals.delete(k); materials.forget(p); }
  }
  /** probes = false: only the lightmap levels, which cost nothing. Mixing the probe volume takes about a millisecond per room. */
  function refresh(c, probes = true) {
    if (c.lm) {
      const k = c.skyScale * sky.level; c.lm.uLmSkyK.value.set(k * sky.tint[0], k * sky.tint[1], k * sky.tint[2]);
      const four = [c.lm.uLmLv, c.lm.uLmLw, c.lm.uLmLx]; for (let i = 0; i < MAX_GROUPS; i++) four[i >> 2].value.setComponent(i & 3, i < c.groups.length ? (c.scales[i] ?? 1) * baked(c.groups[i]) : 0);
    }
    if (probes) c.volume?.combine(sky.level, sky.tint, baked);
  }

  // --------------------------------------------------------------- small real lights
  const POINTS = 4, SPOTS = 2;      // on every level: their number is part of the text of every shader, and another one stops the picture for minutes. A level only says how many of them may shine (smallLights, smallSpots), and dark ones cost nothing (hlLamps)
  const pool = [], wanted = new Set(), wp = new THREE.Vector3(), wd = new THREE.Vector3(), tmpColor = new THREE.Color();
  function buildPool() {
    for (let i = 0; i < POINTS; i++) pool.push({ kind: 'point', light: new THREE.PointLight(0xffffff, 0, 3, 2), user: null, k: 0 });
    for (let i = 0; i < SPOTS; i++) { const l = new THREE.SpotLight(0xffffff, 0, 6, 0.6, 0.5, 2); pool.push({ kind: 'spot', light: l, user: null, k: 0 }); sys.scene.add(l.target); }
    for (const s of pool) { s.light.name = 'small light'; s.light.castShadow = false; sys.scene.add(s.light); }
  }
  /**
   * Small light that moves with a node (fridge, range hood, flashlight). type 'point' | 'rect' | 'spot' (shines along the node's -Y in Blender axes = front, or opt.dir).
   * watts are electrical watts of an LED (100 lm each) like in hs.light, the manifest's lampScale turns them into scene units; range in metres;
   * group: follows a light group. Light empties of the build whose group is not baked have their small light already: calling this for
   * such a node changes that one instead of adding a second.
   */
  function small(node, options = {}) {
    const old = automatic.get(node); if (old) { old.remove(); automatic.delete(node); }
    return create(node, options);
  }
  const automatic = new Map();
  /** Small lights for the light empties of a room that no lightmap contains: fridge, oven, range hood, or everything while a room is not baked. */
  function addEmpties(root, bakedGroups, hsOf) {
    const lamps = []; root.traverse((n) => { const l = hsOf(n).light; if (!l || typeof l !== 'object' || bakedGroups.includes(l.group)) return; const at = n.getWorldPosition(new THREE.Vector3()), near = l.group && l.type !== 'spot' && lamps.find((c) => c.group === l.group && c.parts[0][1].type !== 'spot' && c.at.distanceTo(at) < 0.7); if (near) near.parts.push([n, l, at]); else lamps.push({ group: l.group, at, parts: [[n, l, at]] }); });
    // the pool has four lights: bulb and glow of one shade, or the flames of a chandelier, are one of them, in their middle
    for (const { parts } of lamps) {
      if (parts.length === 1) { automatic.set(parts[0][0], create(parts[0][0], parts[0][1])); continue; }
      const mid = new THREE.Vector3(); let watts = 0, warm = 0; for (const [, l, at] of parts) { const w = (l.watts ?? 5) * (l.type === 'rect' ? 2 : 1); mid.addScaledVector(at, w); watts += w; warm += w * (l.kelvin ?? 3000); } mid.divideScalar(watts);
      const [n, l] = parts.reduce((a, b) => (b[2].distanceTo(mid) < a[2].distanceTo(mid) ? b : a)), one = create(n, { ...l, type: 'point', watts, kelvin: warm / watts }); for (const [m] of parts) automatic.set(m, one);
    }
  }
  function dropEmpties(root) { root.traverse((n) => { automatic.get(n)?.remove(); automatic.delete(n); }); }
  function create(node, { type = 'point', watts = 5, kelvin: K = 3000, color, group: g = null, range, level = 1, angle = 40, blend = 0.5, dir = null } = {}) {
    const s = {
      node, kind: type === 'spot' ? 'spot' : 'point', level, on: true, slot: null, score: 0, group: g ? group(g) : null, angle: THREE.MathUtils.degToRad(angle), blend, dir: dir ? toThree(dir).normalize() : new THREE.Vector3(0, 0, 1),
      // Blender: a point of P watts has intensity P / 4pi, a one-sided panel P / pi along its axis (about half of that on average)
      cd: (sys.world.lampScale * watts) / (type === 'rect' ? 2 * Math.PI : 4 * Math.PI), color: color ? new THREE.Color(...color) : kelvin(K), range: range ?? Math.min(6, 1.6 + Math.sqrt(watts) * 0.45),
    };
    wanted.add(s); s.group?.small.push(s);
    const api = {
      set(l) { s.level = Math.max(0, l); }, get level() { return s.level; }, set level(l) { s.level = Math.max(0, l); }, get light() { return s.slot?.light ?? null; },
      set color(c) { s.color.set(c); }, remove() { if (!wanted.delete(s)) return; if (s.group) s.group.small.splice(s.group.small.indexOf(s), 1); if (s.slot) { s.slot.user = null; s.slot = null; } },
    };
    return api;
  }
  const shown = (n) => { for (let o = n; o; o = o.parent) { if (!o.visible) return false; if (o === sys.scene) return true; } return false; };
  const best = [], brighter = (a, b) => b.score - a.score, free = (kind) => { for (const p of pool) if (p.kind === kind && !p.user) return p; return null; };
  /** The porch behind two walls must not take the four lights away from the lamp beside the sofa: a room nobody looks into counts a tenth, outdoors too for somebody who is inside. */
  function inView(s, at) {
    const P = sys.world.plan ?? sys.world; if (!P.roomAt) return true; if (!(s.look-- > 0)) { s.look = 30; s.room = P.roomAt(at) ?? null; }          // the plan is exact; world.roomAt has 35 cm to spare and would put the porch lanterns into the foyer
    const V = sys.world.visibility, here = V?.cameraRoom ?? null; return s.room === here || (s.room !== null && V?.visibleRooms.has(s.room) === true);
  }
  function updateSmall(dt) {
    const cam = sys.camera.position;
    for (const s of wanted) {
      const l = s.level * (s.group ? power(s.group.level) : 1); s.now = l; if (l <= 0 || !shown(s.node)) { s.score = 0; continue; }
      s.node.getWorldPosition(wp); const d2 = wp.distanceToSquared(cam); s.score = (l * s.cd) / (0.5 + d2) * (s.slot ? 1.35 : 1) * (inView(s, wp) ? 1 : 0.1) * (s.group?.id === 'ext_street_lamps' ? 0.2 : 1);      // four small lights in all: the street lamps took every one of them and the porch was black at night (look_photo, 28 Dec)
    }
    for (const kind of ['point', 'spot']) {
      const slots = Math.min(kind === 'point' ? POINTS : SPOTS, (kind === 'point' ? sys.settings.smallLights : sys.settings.smallSpots) ?? 1);
      best.length = 0; for (const s of wanted) if (s.kind === kind && s.score > 1e-4) best.push(s); if (best.length > 1) best.sort(brighter); if (best.length > slots) best.length = slots;
      for (const p of pool) if (p.kind === kind && p.user && !best.includes(p.user)) { p.k -= dt * 8; if (p.k <= 0) { p.user.slot = null; p.user = null; p.k = 0; } }
      for (const s of best) if (!s.slot) { const p = free(kind); if (p) { p.user = s; s.slot = p; p.k = 0; } }
      for (const p of pool) {
        if (p.kind !== kind) continue; const s = p.user, l = p.light; if (!s) { l.intensity = 0; continue; } if (best.includes(s)) p.k = Math.min(1, p.k + dt * 8);
        s.node.getWorldPosition(l.position); l.color.copy(tmpColor.copy(s.color)); l.distance = s.range; l.intensity = s.cd * s.now * p.k;
        if (kind === 'spot') { l.angle = s.angle; l.penumbra = s.blend; wd.copy(s.dir).transformDirection(s.node.matrixWorld); l.target.position.copy(l.position).add(wd); l.target.updateMatrixWorld(); }
        l.updateMatrixWorld();
      }
    }
  }

  // --------------------------------------------------------------- frame
  function update(dt) {
    for (const g of groups.values()) if (g.level !== g.goal) { const s = g.speed * Math.max(dt, 1e-3); g.level = Math.abs(g.goal - g.level) <= s ? g.goal : g.level + Math.sign(g.goal - g.level) * s; touch(g.id); }
    const r = sys.render?.sky;                               // the render module fades sun, sky and daylight together
    if (r && typeof r.daylight === 'number') { sky.level = r.daylight; const t = r.tint; if (t) { sky.tint[0] = t.r ?? t.x ?? t[0] ?? 1; sky.tint[1] = t.g ?? t.y ?? t[1] ?? 1; sky.tint[2] = t.b ?? t.z ?? t[2] ?? 1; } }
    else if (goal.t < 1) { goal.t = goal.d > 0 ? Math.min(1, goal.t + dt / goal.d) : 1; const k = goal.t * goal.t * (3 - 2 * goal.t); sky.level = goal.from.level * (goal.to.level / goal.from.level) ** k; for (let i = 0; i < 3; i++) sky.tint[i] = goal.from.tint[i] + (goal.to.tint[i] - goal.from.tint[i]) * k; }
    const t = sky.tint; if (!(Math.abs(sky.level - mixed[0]) < 5e-6 * (1 + sky.level) && Math.abs(t[0] - mixed[1]) < 5e-5 && Math.abs(t[1] - mixed[2]) < 5e-5 && Math.abs(t[2] - mixed[3]) < 5e-5)) { mixed[0] = sky.level; mixed[1] = t[0]; mixed[2] = t[1]; mixed[3] = t[2]; for (const c of rooms.values()) dirty.add(c); }
    // while the daylight fades every room changes in every picture: those in view at once, one of the others per picture
    let spare = sys.shot ? Infinity : 1; const seen = sys.world.visibility.visibleRooms;
    for (const c of dirty) { const now = seen.has(c.room) || spare-- > 0; refresh(c, now); if (now) dirty.delete(c); }
    updateSmall(dt);
  }
  sys.events.on('time', ({ preset, seconds }) => {
    goal.from = { level: sky.level, tint: [...sky.tint] }; goal.to = DAY[preset] ?? DAY.afternoon; goal.t = 0; goal.d = seconds;
    for (const g of groups.values()) if (!g.manual) { const l = Group.auto(g.id); if (l !== null) g.set(l, seconds, 'time'); }
  });
  buildPool();

  const api = {
    morning: true,             // lamps know the fourth time of day (src/ui/morning.js asks before it puts them out itself)
    group, small, addEmpties, dropEmpties, sky, groups, rooms, addRoom, removeRoom, portal, open, openAir, gate, update, kelvin,
    /** Irradiance / pi at a point (probes of the room around it, outdoors the sky). */
    at(p, n, out) { const id = sys.world.roomAt(p), c = id ? rooms.get(id) : openAir(p); return c?.volume ? c.volume.sample(p, n, out) : (out ?? new THREE.Color()).setRGB(black.x, black.y, black.z); },
  };
  sys.lights = api; return api;
}
