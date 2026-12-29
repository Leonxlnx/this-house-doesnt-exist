// Three levels: low, medium, best. Best is what everybody gets who has not chosen; it costs what medium cost until 26 Dec 2026 and finds its own size of picture (src/render/pace.js), on a
// strong card up to every point of the screen. Only numbers that belong to the core and the world are here; the render module has its own table (src/render/config.js).
export const LEVELS = ['low', 'medium', 'best'];
/** Names of levels that are gone, in addresses and in what browsers have kept. */
const GONE = { high: 'best', ultra: 'best' };
/**
 * The level behind a name, null when there is none. shot: a page that only makes stills (?shot=1) takes the expensive numbers ('still') unless one of the three is named: time does not matter there.
 */
export function levelOf(name, shot = false) { return LEVELS.includes(name) ? name : name === 'still' || GONE[name] ? (shot || name === 'still' ? 'still' : GONE[name]) : null; }

/**
 * anisotropy     texture filtering for floors and counters seen at a flat angle
 * lmDirectional  bends the baked light with the normal map from the probe volume (3 extra texture reads on baked surfaces).
 *                Off: the render patch does the same with its room probe. Switch on only one of the two.
 * smallLights    real point lights in the pool of sys.lights.small (fixed count, no shader recompiles)
 * smallSpots     the same for spot lights
 * portalDepth    how many doorways deep rooms are drawn
 * minPixels      things smaller than this many pixels across are skipped
 * far            how many pixels one point of a small picture may cover before a thing is drawn with all others that stand far away (src/world/distant.js): standing still, walking
 * occlusion      hides groups of props behind closed doors and walls with occlusion queries
 */
export const SETTINGS = {
  low: { dpr: 1, anisotropy: 2, lmDirectional: false, smallLights: 2, smallSpots: 1, portalDepth: 3, minPixels: 4, far: [3, 4.5], occlusion: true, parallelLoads: 2 },
  medium: { dpr: 1, anisotropy: 4, lmDirectional: false, smallLights: 3, smallSpots: 1, portalDepth: 4, minPixels: 2.5, far: [1.8, 2.8], occlusion: true, parallelLoads: 3 },
  // dpr 2: on a screen that is set to 125 or 150 % the canvas still has the points of the screen, up to the limit of outPixels (render/config.js)
  best: { dpr: 2, anisotropy: 8, lmDirectional: false, smallLights: 3, smallSpots: 1, portalDepth: 4, minPixels: 2.5, far: [1.8, 2.8], occlusion: true, parallelLoads: 3 },
  still: { dpr: 1.25, anisotropy: 8, lmDirectional: false, smallLights: 4, smallSpots: 2, portalDepth: 5, minPixels: 1, far: [1, 1.7], occlusion: true, parallelLoads: 3 },
};
for (const [old, now] of Object.entries(GONE)) Object.defineProperty(SETTINGS, old, { value: SETTINGS[now] });

/** For somebody who has not chosen: best, whatever the card, because the picture fits itself to it. Only a computer without a card gets low. Stills: 'still'. */
function suggest(sys) {
  if (sys.shot || typeof document === 'undefined') return 'still';
  try {
    const gl = document.createElement('canvas').getContext('webgl2'), info = gl?.getExtension('WEBGL_debug_renderer_info'), name = String(gl?.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER) ?? ''); gl?.getExtension('WEBGL_lose_context')?.loseContext(); sys.card = name;
    return /swiftshader|llvmpipe|basic render|software/i.test(name) ? 'low' : 'best';
  } catch { return 'best'; }
}

export function createQuality(sys, params) {
  const wanted = params.get('quality') ?? sys.state.get('quality');
  sys.quality = levelOf(wanted, sys.shot) ?? suggest(sys);
  sys.settings = { ...SETTINGS[sys.quality] };
  /** Switch at runtime. Emits 'quality' {level, settings}. */
  sys.setQuality = (name) => {
    const level = levelOf(name, sys.shot); if (!level || level === sys.quality) return;
    sys.quality = level; Object.assign(sys.settings, SETTINGS[level]);
    sys.state.set('quality', level);
    sys.events.emit('quality', { level, settings: sys.settings });
  };
}
