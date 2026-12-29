// What a driver refuses at a draw call although every shader is fine: a texture whose kind does not fit the sampler (numbers, whole numbers, depth
// with comparison), two kinds of samplers on one unit, a texture read while it is drawn into, an active target the shader never writes.
// Used by gl.mjs: `stateOf(note, constant, nameOf)` gives the functions of the context that change this state, and check(program) for every draw.
const SHADOW = /Shadow$/, TARGET = { '2D': 'TEXTURE_2D', '3D': 'TEXTURE_3D', Cube: 'TEXTURE_CUBE_MAP', '2DArray': 'TEXTURE_2D_ARRAY' };
/** What a sampler wants: {kind: 'f' numbers, 'i', 'u', 'd' depth with comparison, target}. */
export function wants(type) { const m = /^([iu]?)sampler(2DArray|2D|3D|Cube)(Shadow)?$/.exec(type); return m && { kind: SHADOW.test(type) ? 'd' : m[1] || 'f', target: TARGET[m[2]] }; }
/** Targets a fragment shader writes: Set of locations. */
export function outputs(code) { const out = new Set(); let plain = 0; for (const [, at, name, n] of code.matchAll(/(?:layout\s*\(\s*location\s*=\s*(\d+)\s*\)\s*)?\bout\s+(?:(?:highp|mediump|lowp)\s+)?[iu]?(?:vec[234]|float|int|uint)\s+(\w+)\s*(?:\[\s*(\d+)\s*\])?\s*;/g)) { const first = at === undefined ? plain++ : +at; if (code.split(new RegExp(`\\b${name}\\b`)).length > 2) for (let i = 0; i < +(n ?? 1); i++) out.add(first + i); } return out; }

export function stateOf(note, constant, nameOf, counts = {}) {
  counts.reads = 0; counts.unbound = 0; counts.manyTargets = 0;       // samplers that were compared, samplers without a texture, draws into more than one target
  const units = Array.from({ length: 32 }, () => new Map()), C = (n) => constant(n), targets = {}; let unit = 0, screen = { colors: new Map(), depth: null, draw: null }, target = screen, mask = true, depthMask = true, depthTest = false;
  for (const t of Object.values(TARGET)) targets[t] = C(t);
  const isFace = (t) => { const d = t - C('TEXTURE_CUBE_MAP_POSITIVE_X'); return d >= 0 && d < 6; }, bound = (t) => units[unit].get(isFace(t) ? targets.TEXTURE_CUBE_MAP : t);
  const format = (t, f) => { const x = bound(t); if (!x) return; const n = nameOf(f); x.kind = /UI$|INTEGER$/.test(n) ? 'u' : /\dI$/.test(n) ? 'i' : /DEPTH/.test(n) ? 'd' : 'f'; x.format = n; };
  const attach = (at, x) => { const slot = at - C('COLOR_ATTACHMENT0'); if (slot >= 0 && slot < 16) { if (x) target.colors.set(slot, x); else target.colors.delete(slot); } else target.depth = x; };
  const base = C('TEXTURE_BASE_LEVEL'), top = C('TEXTURE_MAX_LEVEL'), mode = C('TEXTURE_COMPARE_MODE'), compare = C('COMPARE_REF_TO_TEXTURE'), READ = C('READ_FRAMEBUFFER'), FRONT = C('COLOR_ATTACHMENT0'), NONE = C('NONE');
  const own = {
    activeTexture(t) { unit = t - C('TEXTURE0'); }, bindTexture(t, x) { units[unit].set(t, x); },
    deleteTexture(x) { for (const u of units) for (const [t, y] of u) if (x === y) u.delete(t); },
    texStorage2D: (t, l, f) => format(t, f), texStorage3D: (t, l, f) => format(t, f), texImage2D: (t, l, f) => { if (l === 0) format(t, f); }, texImage3D: (t, l, f) => { if (l === 0) format(t, f); }, compressedTexImage2D: (t, l, f) => { if (l === 0) format(t, f); }, compressedTexImage3D: (t, l, f) => { if (l === 0) format(t, f); },
    texParameteri(t, k, v) { const x = bound(t); if (!x) return; if (k === mode) x.compare = v === compare; else if (k === base) x.base = v; else if (k === top) x.top = v; },
    bindFramebuffer(t, f) { if (t !== READ) target = f ? (f.colors ??= new Map(), f) : screen; },
    framebufferTexture2D(t, at, face, x, level) { attach(at, x ? { texture: x, level } : null); }, framebufferTextureLayer(t, at, x, level) { attach(at, x ? { texture: x, level } : null); }, framebufferRenderbuffer(t, at, k, x) { attach(at, x ? { texture: null, level: 0 } : null); },
    drawBuffers(l) { target.draw = l; }, colorMask(r, g, b, a) { mask = r || g || b || a; }, depthMask(on) { depthMask = on; },
    enable(k) { if (k === C('DEPTH_TEST')) depthTest = true; }, disable(k) { if (k === C('DEPTH_TEST')) depthTest = false; },
  };
  /** Prepares a program after linking: its samplers that are really used, and what it writes. vertex, fragment: sources without comments and unused branches. */
  function learn(p, vertex, fragment) {
    p.units = new Map(); p.samplers = p.uniforms.map((u) => ({ name: u.name, want: wants(u.glsl ?? ''), size: u.size })).filter((s) => s.want); p.writes = outputs(fragment); const both = `${vertex}\n${fragment}`;
    p.samplers = p.samplers.filter((s) => { const short = s.name.split('.').pop().replace(/\[\d+\]$/, ''); return both.split(new RegExp(`\\b${short}\\b`)).length > 2; });
  }
  const inside = (x) => { for (const [slot, a] of target.colors) if (a.texture === x && on(slot) && within(x, a.level)) return `colour target ${slot}`; const d = target.depth; return d && d.texture === x && depthTest && depthMask && within(x, d.level) ? 'depth target' : null; };
  const within = (x, level) => level >= (x.base ?? 0) && level <= (x.top ?? 1000), on = (slot) => mask && (target.draw ? target.draw[slot] !== undefined && target.draw[slot] !== NONE : slot === 0);
  const KIND = { f: 'numbers', i: 'whole numbers', u: 'whole numbers without sign', d: 'depth with comparison' };
  function check(p) {
    if (!p?.samplers) return; const kinds = check.kinds; kinds.fill(null);
    for (const s of p.samplers) for (let i = 0; i < (s.size || 1); i++) {
      const u = p.units.get(s.name)?.[i] ?? 0, had = kinds[u], x = units[u]?.get(targets[s.want.target]); if (had && had.want.target + had.want.kind !== s.want.target + s.want.kind) note('draw', `${p.name}: ${had.name} and ${s.name} read unit ${u} as different kinds`); kinds[u] = s; if (!x || !x.kind) { counts.unbound++; (check.without[`${p.name}: ${s.name}`] ??= 0, check.without[`${p.name}: ${s.name}`]++); continue; } counts.reads++;
      const kind = x.kind === 'd' ? (x.compare ? 'd' : 'f') : x.kind; if (kind !== s.want.kind) note('draw', `${p.name}: ${s.name} wants ${KIND[s.want.kind]}, the texture (${x.format}) gives ${KIND[kind]}`);
      const at = inside(x); if (at) note('draw', `${p.name}: ${s.name} reads the texture (${x.format}) that is the ${at} of this draw`);
    }
    if (target !== screen && target.colors.size > 1) counts.manyTargets++;
    if (target !== screen && mask) for (const slot of target.colors.keys()) if (on(slot) && !p.writes.has(slot)) note('draw', `${p.name}: target ${slot} is active and the shader does not write it (${p.source ?? ''})`);
  }
  check.kinds = new Array(32).fill(null); check.without = {};
  return { own, learn, check, get target() { return target; } };
}
