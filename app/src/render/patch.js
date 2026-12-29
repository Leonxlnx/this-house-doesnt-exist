// Gives every material of the scene the light of this module (sun, room reflections, glass) and the three outputs of the main pass.
// World materials get it through sys.world.materials.addPatch, everything else is wrapped here.
import { patchFragment } from './glsl.js';
import { without } from './config.js';

const MAIN = /void\s+main\s*\(\s*(void)?\s*\)\s*\{/;
const OUTPUTS = 'layout(location = 1) out highp vec4 hlOut1;\nlayout(location = 2) out highp vec4 hlOut2;\n';
const DEFAULTS = '\n  hlOut1 = vec4( 0.0, 0.0, 0.0, 1.0 / gl_FragCoord.w ); hlOut2 = vec4( 0.5, 0.5, 1.0, 0.6 );\n';

export class MaterialPatch {
  /** shared: uniform objects {name: {value}} that every patched shader gets. */
  constructor(sys, shared) {
    this.sys = sys; this.shared = shared;
    this.q = null;
    this.off = without(sys);        // parts left out by address, or by guard.js when the graphics card cannot build them
    this.seen = new WeakSet();
    this.own = new Set();           // patched here: {material, options}
    const self = this;
    sys.world.materials.addPatch({
      id: 'render', order: 10,
      uniforms: shared,
      fragment: (src, m) => patchFragment(src, m.defines),
      defines: (m, info) => self.defines(m, {
        type: info.type, static: info.mode === 'lm', thin: info.thin, translucency: info.def && info.def.translucency, cloth: info.cloth, aniso: info.aniso, glow: !!info.glow, lcd: info.type === 'screen' && !(info.def && info.def.emit), baked: true,
      }),
    });
  }

  /** Another level: numbers only (hlTaps in index.js), the text of the shaders stays the same. */
  configure(q) { this.q = q; }
  /** All shaders anew, after a part was left out. */
  again() {
    for (const e of this.own) { this.apply(e.material, e.options); e.material.needsUpdate = true; }
    this.sys.world.materials.refresh();
  }

  /**
   * cloth: share of the light that goes through a fabric, aniso: 0..1 for brushed metal, glow: a lamp shade with its bulb behind it, lcd: a picture on a
   * flat screen (not the digits of a clock). The values are uniforms (hlCloth, hlAniso, hlGlow), 0 and false cost nothing.
   */
  defines(m, { type = 'standard', static: isStatic = false, thin = true, translucency, cloth = 0, aniso = 0, glow = false, lcd = false, sun = true, probes = true, baked = false, uniforms = null }) {
    const d = {}, off = this.off;
    if (sun) { d.HL_SUN = ''; }
    const glass = type === 'glass' || type === 'water', refract = type === 'water' || (glass && !thin);
    if (glass) d.HL_GLASS = type === 'water' ? '0.02' : '0.04'; else if (probes) d.HL_PROBES = '';
    if (type === 'water') d.HL_WATER = '';
    if (refract) d.HL_REFRACT = ''; else if (glass) { if (!off.has('panes')) d.HL_PANE = ''; if (this.shared.uHeld && !off.has('paneheld')) d.HL_HELD = ''; }       // all thin glass: on a bottle nobody sees it, and no second program is needed
    m.userData.renderRefract = refract; m.userData.renderGlass = type === 'glass';
    if (isStatic) d.HL_STATIC = '';
    if (type === 'foliage') { d.HL_FOLIAGE = ''; }      // how much light comes through is a uniform (hlTranslucency): as a number in the text every plant had a shader of its own
    if (m.transparent && !glass) d.HL_BLEND = '';
    if (cloth > 0 && !off.has('cloth')) d.HL_CLOTH = '';
    if (glow && !off.has('glow')) d.HL_GLOW = '';
    if (lcd && !off.has('screenglass')) { d.HL_LCD = ''; if (this.shared.uHeld && !off.has('paneheld')) d.HL_HELD = ''; }
    // HL_KEEP: the reflection comes from the room probe alone. Rays would find a round lobe instead of a long one, and grain on a dark screen
    if (probes && !glass && !m.transparent) {
      if (aniso > 0 && !off.has('brushed')) { d.HL_BRUSHED = ''; d.HL_KEEP = ''; }
      if (type === 'screen' && !off.has('screenglass')) d.HL_KEEP = '';
    }
    if (!baked) {
      if (uniforms && uniforms.lightMapSky) d.HL_LM = uniforms.lightMapGroups ? 4 : 0;
      else if (uniforms && uniforms.probeSH) d.HL_SH = '';
      else if (probes) d.HL_ENV_DIFFUSE = '';
    }
    return d;
  }

  apply(m, options) {
    const d = m.defines || (m.defines = {});
    for (const k of Object.keys(d)) if (k.startsWith('HL_')) delete d[k];
    Object.assign(d, this.defines(m, options));
  }

  /** Any material that is not made by the world. Safe to call more than once. */
  patch(m, opts = null) {
    if (!m || !m.isMaterial || m.userData.hlOutputs || this.seen.has(m) || this.sys.world.materials.owns(m)) return m;
    this.seen.add(m);
    const before = m.onBeforeCompile, hasKey = Object.prototype.hasOwnProperty.call(m, 'customProgramCacheKey'), key = m.customProgramCacheKey, keyText = hasKey ? null : before.toString();
    if (m.isMeshStandardMaterial) {
      const options = { ...(m.userData.render || null), ...(opts || null) }, e = { material: m, options };
      if (options.type === 'fabric') options.cloth = Math.min(Math.max(options.translucency || 0, 0), 0.6);
      const extra = this.localUniforms(m, options);
      this.own.add(e);
      m.addEventListener('dispose', () => this.own.delete(e));
      this.apply(m, options);
      if (options.uniforms && options.uniforms.lightMapSky) m.lightMap = options.uniforms.lightMapSky.value;
      m.onBeforeCompile = (shader, renderer) => {
        before.call(m, shader, renderer);
        Object.assign(shader.uniforms, this.shared, extra);
        shader.fragmentShader = patchFragment(shader.fragmentShader, m.defines);
      };
    } else {
      m.onBeforeCompile = (shader, renderer) => {
        before.call(m, shader, renderer);
        if (!m.transparent && !shader.fragmentShader.includes('hlOut1')) shader.fragmentShader = shader.fragmentShader.replace(MAIN, (x) => OUTPUTS + x + DEFAULTS);
      };
    }
    m.customProgramCacheKey = () => `hl|${m.transparent ? 1 : 0}|${hasKey ? key.call(m) : keyText}`;
    m.needsUpdate = true;
    return m;
  }

  /** Leaves a part out from now on ('cloth', 'brushed' ...). */
  leaveOut(name) { if (this.off.has(name)) return; this.off.add(name); this.again(); }

  /** Values of options.cloth and options.aniso, and optional baked light for materials outside of the world: {lightMapSky, lightMapGroups, lightMapWeights, lightMapScale, probeSH}. */
  localUniforms(m, options) {
    const u = options.uniforms, out = {};
    if (options.type === 'foliage') out.hlTranslucency = { value: options.translucency ?? 0.35 };
    if (options.cloth > 0) out.hlCloth = { value: options.cloth };
    if (options.aniso > 0) out.hlAniso = { value: Math.min(options.aniso, 1) };
    if (!u) return out;
    for (const k of ['lightMapGroups', 'lightMapWeights', 'lightMapScale', 'probeSH']) if (u[k]) out[k] = u[k];
    return out;
  }
}
