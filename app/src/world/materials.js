// Materials by NAME from build/materials.json. One name can need several GPU materials (variants): another room means other
// lightmaps, a lamp means its own emission. Variants of a name share textures and, whenever possible, the shader program.
import * as THREE from 'three';
import { vertex, fragment, MAX_GROUPS } from './shader.js';
import { without } from '../render/config.js';
import { share } from './uniforms.js';

const TYPES = new Set(['standard', 'fabric', 'glass', 'mirror', 'emissive', 'screen', 'water', 'foliage', 'decal']);
const list3 = (c, def) => (Array.isArray(c) ? c : typeof c === 'number' ? [c, c, c] : def);
const srgb = (c, out = new THREE.Color()) => out.setRGB(c[0], c[1], c[2], THREE.SRGBColorSpace);
const hidden = (o, k, v) => Object.defineProperty(o, k, { value: v, enumerable: false, configurable: true, writable: true });

/** glTF texture coordinates (metres, v flipped by the exporter) to texture space, exactly as Blender's mapping node sees them. */
function uvMatrix(def) {
  const s = Array.isArray(def.size) ? def.size : [def.size ?? 1, def.size ?? 1], a = THREE.MathUtils.degToRad(def.rotate ?? 0), c = Math.cos(a), n = Math.sin(a), sx = s[0] || 1, sy = s[1] || 1;
  return new THREE.Matrix3().set(c / sx, n / sx, -n / sx, -n / sy, c / sy, 1 - c / sy, 0, 0, 1);
}

/**
 * Share of the light that goes through a cloth, for type 'fabric' only: "translucency" of the definition. Where it says nothing, the name
 * decides: curtains with a lining 0.30, lamp shades 0.35 (measured linen: 0.25 to 0.45), everything else (seats, towels, carpets) none.
 * Above 0.6 it would no longer be cloth.
 */
export function clothOf(name, d, type = d.type) {
  if (type !== 'fabric') return 0;
  const k = typeof d.translucency === 'number' ? d.translucency : /curtain|drape|sheer|voile/i.test(name) ? 0.3 : /shade/i.test(name) ? 0.35 : 0;
  return Math.min(Math.max(k, 0), 0.6);
}
/**
 * Lamp shades with an even "emissive" and no painted picture of their light: [middle of the bulb above the lower rim, how far its light spreads], metres;
 * null = shines evenly. "glow": [a, b] of the definition or false, else the name decides. 0.085 lies between the table lamp (0.07), the pendant (0.05) and
 * the floor lamp (0.13). Needs V in metres from the lower rim up, as hl.lathe makes it.
 */
export function glowOf(name, d, type = d.type) {
  if (type !== 'fabric' || !d.emissive || d.emit || d.rotate || d.glow === false) return null;
  const g = Array.isArray(d.glow) ? d.glow : /shade/i.test(name) ? [0.085, 0.17] : null;
  return g && g[0] >= 0 && g[1] > 0.01 ? g : null;
}
/** Brushed metal: "anisotropy" 0..1 as in Blender, lines along V of the normal map. Only metals, only when the definition says so. */
export const anisoOf = (d, type = d.type ?? 'standard') => (type === 'standard' && d.anisotropy > 0 && (d.metal > 0.5 || d.metalMap) ? Math.min(d.anisotropy, 1) : 0);

/**
 * What two definitions must have in common so that things of both can be drawn in ONE call: everything except colour, roughness and metal, which every
 * member of a batch brings along (shader.js, HS_KIN). Pictures count: two plastics without any are the same thing in another colour, two boards with the
 * same grain and another stain too. null: it glows, one sees through it, or it is a mirror: only with itself.
 */
export function kinOf(name, d, type = TYPES.has(d.type) ? d.type : 'standard') {
  if ((type !== 'standard' && type !== 'fabric') || d.emissive || d.emit) return null;
  const pictures = d.col || d.nrm || d.orm, sheen = d.sheen ?? (type === 'fabric' ? 0.25 : 0), clear = d.clearcoat ?? 0, odd = d.ior && Math.abs(d.ior - 1.5) > 0.02 ? d.ior : 0;
  return JSON.stringify([type, d.col ?? 0, d.nrm ?? 0, d.orm ?? 0, pictures ? [d.size ?? 1, d.rotate ?? 0] : 0, d.nrm ? d.normal ?? 1 : 0, d.orm ? [d.metalMap ? 1 : 0, d.aoStrength ?? 1] : 0, clear, clear > 0 ? d.clearcoatRough ?? 0.05 : 0, sheen, sheen > 0 ? [d.sheenRough ?? 0.5, d.sheenTint ?? 1] : 0, odd,
    d.double ? 1 : 0, d.alpha ? d.alphaTest ?? 0.5 : 0, clothOf(name, d, type), anisoOf(d, type)]);
}
/** Uniforms that come from the place (light, probes) or that every member brings along: not a difference between two materials. */
const PLACE = /^u(Hs|Sky|Lm|Sh)/;

export function createMaterials(sys, textures) {
  const left = without(sys), plainScreens = left.has('screenglass'), alone = left.has('kin'), byte = (x) => Math.round(Math.min(Math.max(x, 0), 1) * 255);
  const defs = new Map(), sets = new Map(), variants = new Map(), all = new Set(), listeners = new Set(), patches = [], emitters = new Set();
  let revision = 0;
  const skySh = { value: Array.from({ length: 9 }, () => new THREE.Vector3()) };
  const dummyArray = new THREE.DataArrayTexture(new Uint8Array([0, 0, 0, 255]), 1, 1, 1); dummyArray.needsUpdate = true;
  share({ skySh });
  const zero4 = new THREE.Vector4(), zero2 = new THREE.Vector2();

  const M = {
    /** Adds definitions ({name: def}). Later calls win. */
    define(table) { for (const [k, v] of Object.entries(table)) if (!k.startsWith('_')) defs.set(k, v); },
    has: (name) => defs.has(name),
    def(name) {
      let d = defs.get(name); if (d) return d;
      sys.report('material', new Error(`unknown material "${name}"`));
      d = { type: 'standard', color: [0.75, 0.75, 0.74], rough: 0.6, unknown: true }; defs.set(name, d); return d;
    },
    typeOf(name) { const t = M.def(name).type ?? 'standard'; return TYPES.has(t) ? t : 'standard'; },
    names: () => [...defs.keys()],

    /**
     * mode 'lm' (lightmap, needs light.lm), 'probe' (needs light.probes) or 'env' (sky only). light = lighting context of a room
     * or doorway (src/world/light.js). group = light group that switches the emission.
     */
    get(name, { mode = 'env', light = null, group = null } = {}) {
      const key = `${name}|${mode}|${mode === 'env' ? '' : light?.key ?? ''}|${group ?? ''}`; let m = variants.get(key);
      if (!m) { m = build(name, mode, light, group); m.userData.hs.key = key; variants.set(key, m); announce(m); }
      return m;
    },
    /** A private copy of a world material (own uniforms, same program): a moving door leaf, a screen. Give it back with drop(). */
    unique(m, light = m.userData.hs?.light) {
      const i = m.userData.hs; if (!i) return m;
      const n = build(i.name, i.mode, light, i.group); n.userData.hs.unique = true; announce(n); return n;
    },
    /**
     * The same material for a BatchedMesh. three.js keeps one shader per material and looks the other one up again, slowly, whenever batches and
     * single meshes take turns with it.
     */
    batched(m) {
      const i = m.userData.hs, key = `${i.key}|batch`; let n = variants.get(key); if (!n) { n = build(i.name, i.mode, i.light, i.group); n.userData.hs.key = key; variants.set(key, n); announce(n); } return n;
    },
    /**
     * What this material must share with another one so that their things can be one batch (kinOf, the light of the place, and what other modules noted for this
     * name: dust, wear), or null. '?no=kin' leaves it out: then only things of the very same material go together.
     */
    kin(m) {
      const i = m?.userData?.hs; if (!i || i.unique || alone) return null; if (i.kin !== undefined) return i.kin; const t = direct.get(i.name), k = i.name.startsWith('code:') && t && Object.values(t).some(Boolean) ? null : kinOf(i.name, i.def, i.type); if (k === null) return (i.kin = null);
      const more = Object.entries(m.userData.u).filter(([n]) => !PLACE.test(n)).map(([n, u]) => `${n}:${u.value?.toArray ? u.value.toArray().map((x) => +x.toFixed(4)).join() : u.value}`).sort().join(';');
      const all = `${i.mode}|${i.mode === 'env' ? '' : i.light?.key ?? ''}|${k}|${more}`; let id = kins.get(all); if (!id) kins.set(all, (id = `k${kins.size}`)); return (i.kin = id);
    },
    /** The material of a batch whose members bring their own colour (paint()), one for all relatives. For those without relatives the same as batched(). */
    flock(m) {
      const k = M.kin(m); if (!k) return M.batched(m); const key = `${k}|flock`; let n = variants.get(key); if (n) return n; const i = m.userData.hs;
      n = build(i.name, i.mode, i.light, null, true); n.userData.hs.key = key; variants.set(key, n); announce(n); return n;
    },
    /** What a member of such a batch brings along: rgb, and in one number roughness for texture 0 and 1 and metal, 8 bits each (a float holds 24 exactly). White for a batch of one material. */
    paint(m, out) { if (!M.kin(m)) return out.set(1, 1, 1, 1); const o = m.userData.u.uHsOrm.value; return out.set(m.color.r, m.color.g, m.color.b, byte(o.x) * 65536 + byte(o.y) * 256 + byte(m.metalness)); },
    /** Textures of a name with its tile size: {map, normalMap, orm, emissiveMap}, as far as they are there. */
    picturesOf: (name) => direct.get(name) ?? null,
    owns: (m) => all.has(m),
    drop(m) { if (!m?.userData?.hs?.unique) return; all.delete(m); emitters.delete(m); m.dispose(); },
    /** A lighting context is gone (room unloaded): its variants must not be handed out again, their lightmaps are disposed. */
    forget(light) { for (const [k, m] of variants) if (m.userData.hs.light === light) { variants.delete(k); all.delete(m); emitters.delete(m); m.dispose(); } },
    /** Makes a world definition out of a plain three.js material (things built by code). */
    adopt(mat) {
      if (mat.userData.hs) return mat.userData.hs.name;       // already one of ours
      const name = `code:${mat.name || mat.uuid.slice(0, 8)}:${mat.id}`, c = mat.color ?? new THREE.Color(0.8, 0.8, 0.8);
      const s = c.clone().convertLinearToSRGB(), e = mat.emissive?.clone().convertLinearToSRGB();
      defs.set(name, {
        type: mat.transparent ? 'decal' : mat.emissive && mat.emissiveIntensity > 0 && e.r + e.g + e.b > 0 ? 'emissive' : 'standard', color: s.toArray(), tint: s.toArray(), rough: mat.roughness ?? 0.6, metal: mat.metalness ?? 0,
        emissive: e?.toArray(), strength: mat.emissiveIntensity ?? 0, clearcoat: mat.clearcoat ?? 0, sheen: mat.sheen ?? 0, alphaTest: mat.alphaTest || undefined, double: mat.side === THREE.DoubleSide, opacity: mat.opacity,
      });
      sets.set(name, Promise.resolve(null)); direct.set(name, { map: mat.map ?? null, normalMap: mat.normalMap ?? null, emissiveMap: mat.emissiveMap ?? null, orm: mat.roughnessMap ?? null });
      return name;
    },
    /** Textures of a name are loaded and assigned. Await it before a room is shown. */
    ready(name) { return loadSet(name); },

    each(fn) { for (const m of all) fn(m, m.userData.hs); },
    onMaterial(fn) { listeners.add(fn); M.each(fn); return () => listeners.delete(fn); },
    /** uniforms as an object (not a function): the same for all materials, sent once per pass (uniforms.js). A function that hands out common ones calls share() itself. */
    addPatch(p) { if (p.uniforms && typeof p.uniforms === 'object') share(p.uniforms); patches.push(p); patches.sort((a, b) => (a.order ?? 100) - (b.order ?? 100)); if (all.size) M.refresh(); },
    /** Recompiles everything. text: the patches write other text than before (a new patch). Without it only the defines are new (another level), and three.js finds shaders it has built for them before. */
    refresh(text = true) { if (text) revision++; for (const m of all) { applyDefines(m); m.needsUpdate = true; } },
    /** The defines of one material anew, without building anything (render/latershaders.js). */
    redefine(m) { applyDefines(m); },
    redefineAll() { for (const m of all) applyDefines(m); },
    /** 9 x rgb: sky light outdoors as irradiance / pi in the shader's polynomial form. */
    setSky(a) { for (let i = 0; i < 9; i++) skySh.value[i].fromArray(a, i * 3); },
    emitters, patches,
    stats: () => ({ names: sets.size, variants: all.size }),
  };
  const direct = new Map(), kins = new Map();      // kins: long description -> short name
  M.addPatch({ id: 'world', order: 0, vertex, fragment });

  function announce(m) { all.add(m); for (const fn of listeners) { try { fn(m, m.userData.hs); } catch (e) { sys.report('onMaterial', e); } } }

  /** The textures of one name, with this name's tile size, shared by all its variants. */
  function loadSet(name) {
    let p = sets.get(name); if (p) return p;
    const d = M.def(name), mat = uvMatrix(d), out = {};
    const one = async (slot, path, color) => {
      if (!path) return;
      try {
        const base = await textures.load(path, { srgb: color }), t = base.clone(); t.matrixAutoUpdate = false; t.matrix.copy(mat); t.needsUpdate = true; out[slot] = t;
      } catch (e) { sys.report(`texture ${path} (${name})`, e); }
    };
    p = Promise.all([one('map', d.col, true), one('normalMap', d.nrm, false), one('orm', d.orm, false), one('emissiveMap', d.emit, true)]).then(() => {
      direct.set(name, out);
      for (const m of all) if (m.userData.hs.name === name) assign(m, out);
      return out;
    });
    sets.set(name, p); return p;
  }

  function assign(m, t) {
    if (!t) return; const u = m.userData.u, h = m.userData.hs, before = [m.map?.format, m.normalMap?.format, !!m.emissiveMap].join();
    if (t.map) m.map = t.map; if (t.normalMap) m.normalMap = t.normalMap; if (t.orm) { m.roughnessMap = t.orm; u.uHsOrm.value.copy(ormRange(h.def, true)); }
    if (t.emissiveMap && h.type !== 'screen') m.emissiveMap = t.emissiveMap;
    if ([m.map?.format, m.normalMap?.format, !!m.emissiveMap].join() !== before) m.needsUpdate = true;
  }

  /** Same rule as blender/lib/mats.py: a [min, max] pair remaps the texture, a texture without a pair is used as it is. */
  function ormRange(d, hasTexture) {
    const r = d.rough ?? 0.5, pair = Array.isArray(r);
    const lo = hasTexture ? (pair ? r[0] : d.roughMap === false ? r : 0) : pair ? (r[0] + r[1]) / 2 : r, hi = hasTexture ? (pair ? r[1] : d.roughMap === false ? r : 1) : lo;
    // the glass in front of a television is as smooth as a window pane, its "rough" 0.1 stands for the panel behind it: a value above 0.05 would smear
    // the window that is mirrored there over half a metre. Matt displays say 0.25 and more and stay as they are, "matte": true keeps any value.
    const glass = d.type === 'screen' && !pair && !hasTexture && lo <= 0.2 && !d.matte && !plainScreens ? 0.05 : 1;
    return new THREE.Vector4(Math.max(Math.min(lo, glass), 0.02), Math.max(Math.min(hi, glass), 0.02), hasTexture && d.metalMap ? 1 : 0, hasTexture ? d.aoStrength ?? 1 : 0);
  }

  /** flock: the members of the batch bring colour, roughness and metal along. */
  function build(name, mode, light, group, flock = false) {
    const d = M.def(name), type = M.typeOf(name), clear = d.clearcoat ?? 0, sheen = d.sheen ?? (type === 'fabric' ? 0.25 : 0);
    if (mode === 'lm' && !light?.lm) mode = 'probe';
    if (mode === 'probe' && !light?.probes) mode = 'env';
    const physical = clear > 0 || sheen > 0 || (d.ior && Math.abs(d.ior - 1.5) > 0.02 && type !== 'glass' && type !== 'water');
    const m = physical ? new THREE.MeshPhysicalMaterial() : new THREE.MeshStandardMaterial();
    // Every material has the three main textures (1x1 stand-ins otherwise): far fewer different shaders to compile.
    m.name = name; m.map = textures.white; m.normalMap = textures.flat; m.roughnessMap = textures.whiteLinear;
    m.normalScale.set(d.normal ?? 1, -(d.normal ?? 1));       // V runs down the image in glTF, normal maps are Y up
    srgb(list3(d.col ? d.tint : d.color ?? d.tint, [1, 1, 1]), m.color);
    m.roughness = 1; m.metalness = d.metalMap ? 1 : d.metal ?? 0; if (flock) { m.color.setRGB(1, 1, 1); m.metalness = 1; }
    const u = {
      uHsOrm: { value: ormRange(d, false) }, uHsTint: { value: new THREE.Color(1, 1, 1) }, uHsMix: { value: 0 }, uSkySh: skySh,
      uLmSky: { value: textures.black }, uLmSkyK: { value: new THREE.Vector3(1, 1, 1) }, uLmGrp: { value: dummyArray }, uLmLv: { value: zero4 }, uLmLw: { value: zero4 }, uLmLx: { value: zero4 }, uLmLin: { value: zero2 },
      ...(mode === 'lm' ? light.lm : null), ...(mode !== 'env' ? light.probes : null),
    };
    const info = { name, type, mode, room: light?.room ?? null, group, def: d, thin: d.thin !== false, unique: false, flock, kin: undefined, light, cloth: mode === 'lm' && !light.probes ? 0 : clothOf(name, d, type), aniso: anisoOf(d, type), glow: glowOf(name, d, type) };
    if (type === 'foliage') u.hlTranslucency = { value: d.translucency ?? 0.35 };
    if (info.cloth > 0) u.hlCloth = { value: info.cloth }; if (info.aniso > 0) u.hlAniso = { value: info.aniso };       // read by src/render/glsl.js
    if (d.far) { Object.assign(u, d.far); m.color.setRGB(1, 1, 1); m.metalness = 1; }                        // many materials in one, for what stands far away (distant.js): stacks of pictures and a table
    if (info.glow) u.hlGlow = { value: new THREE.Vector3(info.glow[0], info.glow[1], (Array.isArray(d.size) ? d.size[1] : d.size) || 1) };
    hidden(info, 'light', light); hidden(m.userData, 'u', u); m.userData.hs = info;

    if (physical) {
      if (clear > 0) { m.clearcoat = clear; m.clearcoatRoughness = d.clearcoatRough ?? 0.05; }
      if (sheen > 0) { m.sheen = sheen; m.sheenRoughness = d.sheenRough ?? 0.5; srgb(list3(d.sheenTint, [1, 1, 1]), m.sheenColor); }
      if (d.ior) m.ior = d.ior;
    }
    if (type === 'glass' || type === 'water') {
      srgb(list3(d.color, [1, 1, 1]), u.uHsTint.value); m.color.copy(u.uHsTint.value);
      const r = Array.isArray(d.rough) ? d.rough[0] : d.rough ?? 0; u.uHsOrm.value.set(Math.max(r, 0.015), Math.max(r, 0.015), 0, 0);
      m.transparent = true; m.depthWrite = false; m.blending = THREE.CustomBlending; m.blendEquation = THREE.AddEquation; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor;
      m.blendSrcAlpha = THREE.OneFactor; m.blendDstAlpha = THREE.OneMinusSrcAlphaFactor; m.metalness = 0;
    } else if (type === 'mirror') {
      m.color.setRGB(0.9, 0.92, 0.91); m.metalness = 1; u.uHsOrm.value.set(0.02, 0.02, 0, 0);
    } else if (type === 'foliage') {
      m.alphaTest = d.alphaTest ?? 0.45; m.side = THREE.DoubleSide; u.uHsLeaf = { value: Math.min(d.translucency ?? 0.3, 0.5) };
    } else if (type === 'decal') {
      m.transparent = true; m.depthWrite = false; m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -2; m.opacity = d.opacity ?? 1;
    } else if (type === 'screen') {
      if (!d.col) m.color.setRGB(0.012, 0.012, 0.013);
      m.emissiveMap = textures.black; m.emissive.setRGB(1, 1, 1); m.emissiveIntensity = d.strength ?? 1;
    }
    if (type === 'emissive' || (d.emissive && type !== 'screen')) {
      srgb(list3(d.emissive === true ? null : d.emissive, null) ?? list3(d.color, [1, 1, 1]), m.emissive);
      info.strength = d.strength ?? 1; m.emissiveIntensity = info.strength * (group ? M.powerOf?.(group) ?? 0 : 1); emitters.add(m);
    }
    if (d.double) m.side = THREE.DoubleSide;
    if (d.alpha && type !== 'foliage' && type !== 'decal') m.alphaTest = d.alphaTest ?? 0.5;
    // in two passes (far side, near side) three.js looks up the shader anew twice for every such thing and picture; all of these are thin sheets, one pass shows the same
    if (m.transparent && m.side === THREE.DoubleSide) m.forceSinglePass = true;

    m.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, m.userData.u);
      let vs = shader.vertexShader, fs = shader.fragmentShader;
      for (const p of patches) {
        const pu = typeof p.uniforms === 'function' ? p.uniforms(m, info) : p.uniforms; if (pu) Object.assign(shader.uniforms, pu);
        if (p.vertex) vs = p.vertex(vs, m, info) ?? vs; if (p.fragment) fs = p.fragment(fs, m, info) ?? fs;
      }
      shader.vertexShader = vs; shader.fragmentShader = fs;
    };
    m.customProgramCacheKey = () => `hs${revision}|${patches.map((p) => `${p.id}${p.key ? `:${p.key(m, info)}` : ''}`).join()}`;
    // Behaviours may clone a material to change it: the copy keeps the baked light and the changes made so far.
    m.clone = () => {
      const n = M.unique(m); n.color.copy(m.color); n.emissive.copy(m.emissive); n.emissiveIntensity = m.emissiveIntensity; n.emissiveMap = m.emissiveMap;
      n.roughness = m.roughness; n.metalness = m.metalness; n.opacity = m.opacity; n.map = m.map; n.normalMap = m.normalMap; n.roughnessMap = m.roughnessMap; emitters.delete(n); return n;
    };
    applyDefines(m);
    const ready = direct.get(name); if (ready) assign(m, ready); else loadSet(name);
    return m;
  }

  function applyDefines(m) {
    const i = m.userData.hs, d = m.defines ?? (m.defines = {});
    for (const k of Object.keys(d)) if (k.startsWith('HS_') || k.startsWith('HL_')) delete d[k];
    d[i.mode === 'lm' ? 'HS_LM' : i.mode === 'env' ? 'HS_ENV' : 'HS_PROBE'] = '';
    if (i.mode === 'lm' && sys.settings.lmDirectional) d.HS_DIR = ''; if (i.type === 'foliage') d.HS_LEAF = ''; if (i.flock || i.def.far) d.HS_KIN = ''; if (i.def.far) d.HS_FAR = '';
    for (const p of patches) { const x = p.defines?.(m, i); if (x) Object.assign(d, x); }
  }
  return M;
}
export { MAX_GROUPS };
