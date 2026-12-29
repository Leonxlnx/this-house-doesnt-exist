// Numbers of the render module: quality levels, camera look, time presets.
// Lengths in metres, light in Blender units (sun = irradiance on a facing surface, lightmaps = irradiance / pi).

export { LEVELS, levelOf } from '../core/quality.js';      // low, medium, best, and 'still' for pictures that may take their time

/**
 * Parts of the picture that can be left out by address, '?no=cloth,brushed':
 *   wear         dust, prints and scratches (wear.js)
 *   cloth        light through curtains and lamp shades, with their threads
 *   glow         lamp shades brighter where the bulb is
 *   brushed      long highlights of brushed metal
 *   flatmirror   mirrors with the normal of their plane (without: with the bent corner normals)
 *   screenglass  switched off screens with one clean look into the room probe (without: with rays, as everything else), darker from the side when on
 *   panes        window panes slightly bowed, so that reflections bend
 *   mirrorout    the garden seen in a mirror held back like the garden in the window
 *   outcurve     the garden through the window with softer highlights
 *   contact      short rays towards the light under small things
 *   wait         the loading picture stays until the rooms in view are there
 *   slices       sun shadows drawn in portions over several pictures (without: a whole map at once whenever something has changed)
 *   runs         members of a batch that lie side by side drawn with one call (world/batches.js)
 *   later        shaders that nothing in the first picture needs are built afterwards (world/warmup.js)
 *   quick        one short shader stands in for all long ones until they are built, and for good on low and medium (quick.js)
 *   far          what stands farther away drawn in a few calls for all materials (world/distant.js)
 *   pace         the size of the picture follows the card and the page (pace.js); without: always the start value of the level
 * sys.params may be missing (tests).
 */
export function without(sys) {
  const s = sys?.params?.get?.('no');
  return new Set(typeof s === 'string' ? s.split(',').map((x) => x.trim()).filter(Boolean) : []);
}

/**
 * outPixels     limit for the canvas (temporal upsampling resolves to this size)
 * scale         start value of the render resolution per axis, relative to the canvas; pace.js goes up (on a strong card to top) and down from there
 * soft          down to here to reach 60 pictures a second; from here to minScale only when 30 are not held
 * minScale      never below this: print on packages and spines of books is unreadable then
 * near/far      shadow map sizes; nearSize/farSize = metres covered
 * shBlock/shFilter   PCSS taps (rotated every frame, resolved over time)
 * ao            [slices, steps] at half resolution
 * ssr           screen-space reflections always; ssrStill = only while the camera rests (stills always have them)
 * short         the short shader for good (quick.js): 1 where nobody sees a difference, 2 for everything solid, nothing = until the long one is there; shortStill = the same for stills (shot=1)
 * brushed       looks into the room probe per pixel of brushed metal, side by side across the lines
 * contact       steps of the short ray towards the light that darkens the counter under a mug, 0 = none
 * lod           sizes of a picture that are sharper than the render resolution asks for: the jitter of the temporal pass brings the detail of the canvas out of it (quickglsl.js)
 */
export const QUALITY = {
  low: {
    outPixels: 1.45e6, scale: 0.67, soft: 0.6, minScale: 0.5, near: 2048, far: 1024, nearSize: 16, farSize: 110, shBlock: 5, shFilter: 5,
    ao: [1, 3], ssr: false, ssrStill: false, bloom: false, fusion: true, mirror: 0.5, mirrorEvery: 2, probeSize: 256, refractScale: 0.5, brushed: 3, contact: 0, short: 2, lod: 0,
  },
  medium: {
    outPixels: 2.1e6, scale: 0.6, soft: 0.6, minScale: 0.55, near: 3072, far: 2048, nearSize: 17, farSize: 120, shBlock: 5, shFilter: 5,
    ao: [1, 3], ssr: false, ssrStill: false, bloom: true, fusion: true, mirror: 0.6, mirrorEvery: 1, probeSize: 256, refractScale: 0.5, brushed: 4, contact: 3, short: 1, lod: 0.3,
  },
  best: {
    outPixels: 2.1e6, scale: 0.67, soft: 0.6, minScale: 0.55, near: 3072, far: 2048, nearSize: 17, farSize: 120, shBlock: 6, shFilter: 6,
    ao: [1, 4], ssr: false, ssrStill: false, bloom: true, fusion: true, mirror: 0.6, mirrorEvery: 1, probeSize: 512, refractScale: 0.67, brushed: 5, contact: 4, short: 1, lod: 0.4,
  },
  /** Stills (?shot=1) and photo mode: what "high" was until 26 Dec 2026. Time does not matter. */
  still: {
    outPixels: 2.4e6, scale: 1, soft: 1, minScale: 1, near: 4096, far: 4096, nearSize: 18, farSize: 130, shBlock: 8, shFilter: 8,
    ao: [2, 4], ssr: false, ssrStill: true, bloom: true, fusion: true, mirror: 0.67, mirrorEvery: 1, probeSize: 512, refractScale: 1, brushed: 7, contact: 6, short: 1, shortStill: 0, lod: 0.4,
  },
};
/** Names of levels that are gone (core/quality.js). */
for (const old of ['high', 'ultra']) Object.defineProperty(QUALITY, old, { value: QUALITY.best });
/** What a running page may borrow from the stills while it averages a photo: numbers only, no map or room picture is made again for it. */
export const BORROW = ['shBlock', 'shFilter', 'ao', 'brushed', 'contact', 'ssrStill', 'refractScale'];
/** What is left out when the smallest picture still does not hold 30 a second (pace.js). */
export const LITE = { ao: [1, 3], contact: 0, shBlock: 4, shFilter: 4, brushed: 3, ssrStill: false, bloom: false, refractScale: 0.5, touch: 0 };

/**
 * Look of the picture. All of this is what a phone does, none of it is a filter. Exposure, curve and white balance are tuned on Cycles stills
 * of the shots S05, S06 and S11 (right light, no lightmap in between) against the measured photos in cook/SHOTS.md.
 */
export const LOOK = {
  key: 0.4,             // scene average (log) lands here, linear. White rooms average bright, so it is above 0.18
  adaptRef: 0.03,       // average radiance of a room by day, which gets exactly the key
  adaptPower: 0.95,     // for darker scenes. 1 = every scene gets equally bright, lower = dark scenes stay darker. 27 Dec: 0.80 and the limits 55 and 48 left walls at L* 56 where photo R09 has 72
  adaptBright: 1.14,    // for brighter scenes. Above 1: grass and sky come out darker than a white room
  minExposure: 0.12,
  maxExposure: 240,     // evening and night
  maxExposureDay: 400,  // by day: a room far from its windows (living room 130 to 190, kitchen 80, primary bedroom 40, outdoors 3 to 5). The child's room with its door open wants more than 200
  adaptUp: 1.6,         // speed into the dark, 1/s
  adaptDown: 3,         // speed into the light, 1/s
  roomFade: 2.4,        // speed from the values of the garden to those of a room and back, 1/s (post.js, outside.js). At 1.6 the garden in the patio door was pale for a second after one had come in
  shadows: 0,           // local tone mapping in a room by day: stops of lift. More makes the picture flat (it was 1.0, 0.3)
  highlights: 1.55,     // local tone mapping: stops of recovery (windows, sun on the floor). 27 Dec 13:00: 2.3 was still the look of HDR
  fusionSigma: 5.0,
  fusionTarget: 0.66,   // square root of the output brightness that counts as well exposed. 0.5 turns white walls grey
  knee: [0.82, 0.96],   // the same measure: brighter than the first is squeezed softly to the second
  holdBack: 0.7,        // view through a window: share of the difference to the light of the room that is taken away (stops)
  holdFrom: 3.1,        // difference in stops that needs nothing
  holdMost: 2.2,        // stops. The garden stays 1.5 to 2.5 stops brighter than the room
  outSoft: 0.45,        // out there the brightest things come down further: share of the stops above outFrom that is taken away. A phone's second
                        // exposure does the same: lawn in the sun L* 75, patio 88 instead of 97 (offline, render/check/outcurve.mjs)
  outFrom: 0.04,        // where that starts: share of the light on a level surface, about grass in the shade
  shadeOut: 1,          // outdoors in the shade of a porch the white balance follows the shade and not the blue sky beside it (0 = as before)
  contrast: 1.62,       // 27 Dec 13:00: black 4 to 6 and 5 % at L* 11 to 20 in the rooms, photos R05 to R12 0 to 8 and 5 to 19. At 1.4 they stood at 9 to 23 and 18 to 38
  shoulder: 0.40,       // linear output value where the highlight roll-off starts
  white: 9.0,           // input value that reaches display white
  vibrance: 0.15,       // more colour than there is, most where there is little
  shadeBlue: 0.55,      // white paint in open shade: share of its blue that is taken out
  whiteWarm: 0.8,       // automatic white balance: share of warm light that is taken out beyond whiteKeep
  whiteWarmOut: 0.12,   // the same outdoors by day, where no lamp shines: right before the oak front door the balance took the wood for lamp light, the oak went grey and the black frame steel blue
  whiteCool: 0.9,       // the same for blue shade
  whiteCoolNight: 0.25, // the same at night (set by lightfield.js): with 0.9 street and sky were grey, C* 0. The eye and a phone leave moonlight blue
  whiteKeep: 0.11,      // warmth (stops along the line from blue sky to candle) that stays in daylight: white walls end at C* 2 to 7
  whiteKeepDim: 0.33,   // the same in the evening and at night, when lamps are on: walls C* 24 to 20, photos 17 to 21
  whiteGoal: 0.10,      // blue light (shade, a hall that faces north) is brought up towards this warmth
  whitePink: 0.022,     // stops: white walls in phone photos have hue 55 to 90, a neutral balance leaves ours at 85 to 100
  whiteTint: 1.0,       // share of a green or magenta cast (light from the lawn) that is taken out
  // Colour in the last pass (post.js), found on the photos of cook/refs/target.
  paint: 0.5,           // share of a cast (light from the lawn) that nearly white paint loses: ceiling C* 9 to 5, photos 1 to 4
  leaf: 0.25,           // looking out from a room: share of the colour that leaves and lawn lose, C* 38 to 20, photos 9 to 18
  fresh: 0.15,          // outdoors: share of colour that lawn and sky gain. Lawn C* 41 to 53, photos 43 and 61; 0.3 was neon
  wood: 0.2,            // colour that wood and leather gain
  grain: 1.5,           // noise of a small sensor in the darker half of the picture, about 1 of 255
  outEv: -0.25,         // stops: outdoors the exposure is this much lower (outside_light asked for half a stop; with contrastOut a quarter is enough: lawn L* 51, photo R01 56)
  contrastOut: 1.35,    // ...Out: outdoors by day (hard sun and deep shade), ...Dim: evening and night. Without them the value of the room counts
  shadowsOut: 0.8,      // stops of lift under trees and on the porch
  highlightsOut: 2,     // sky and clouds
  contrastDim: 1.5,     // 27 Dec 21:40, with lamp maps in the rooms: 1.28 was flat. Median L* 75 to 56, photo of a lit room 42
  shadowsDim: 0.9,      // stops. 1.3 when lamps had no light on the walls, then 0.5: with it and nightIn 0.0006 the study without a lamp was black at 30 of 100 points, now 10; rooms with lamps look the same (28 Dec 03:58)
  highlightsDim: 3.3,   // lamps, television
  colour: 1,            // of everything, 1 = as it is
  colourDim: 0.62,      // in the evening and at night: lamp light on ceiling and floor had C* 38 to 45, orange as in a cartoon
  leafHue: 0.2,         // leaves and lawn turn this share of the way to yellow: hue 119 to 113, photos 93 to 113. 0.38 made the lawn look like a lime
  warmHueDim: 0.12,     // oak, leather and lamp light in the evening turn this share of the way from salmon to yellow. 0: walls hue 73, 0.3: 84 to 93, photos of lit rooms 74 to 80
  lampFill: 0.4,        // lamps without a light map (television, range hood, whole rooms): share of what walls and ceiling give back of them by arithmetic. Cycles has about half of it (render/lightfield.js)
  nightIn: 0.0009,      // light (irradiance / pi) that a room without a lamp has at night, for an eye that is used to the dark; beside lamps less. 0.0001: the study was black at 83 of 100 points, 0.0006: 30. A room with one lamp has 0.0006 to 0.001
  dayIn: 0.0015,        // a room that is darker by day is shown brighter, up to about this: mudroom hall 0.0001, hall bath 0.0002, powder room 0.0005 (their doors were shut when the light was computed). Living room 0.004
  shade: 0.09,          // lamp shades, share of the strength in the materials: they were 7 stops brighter than the wall and burnt out
  bloom: 0.010,
  sharpen: 0.16,
  aoRadius: 0.42,       // metres
  aoPower: 1.15,
  touch: 0.3,           // metres: what stands this near on a surface shows in its reflection, in motion too
  aoGlass: 0.85,        // share of the light a drinking glass holds back
  contact: 0.7,         // small things on a counter: share of the light from the brightest side (a window, a lamp) that their contact shadow takes away.
                        // Below 1, because the wide occlusion above has already taken a part of it
  contactReach: 0.16,   // metres: a mug is 0.10 high, and light from a window comes down at 25 to 45 degrees
  aoStatic: 0.3,        // strength of baked-on-baked occlusion (already in the lightmap, only finer than its texels)
};

// Direction TO the sun in three.js axes from compass azimuth (0 = north, 90 = east) and altitude, degrees.
export function sunDir(azimuth, altitude, target) {
  const a = azimuth * Math.PI / 180, h = altitude * Math.PI / 180, c = Math.cos(h);
  // Blender: x = east = sin(az), y = north = cos(az); three: (x, z, -y)
  target.x = Math.sin(a) * c; target.y = Math.sin(h); target.z = -Math.cos(a) * c;
  return target;
}

/**
 * Time presets. `sun` is linear colour times irradiance. 'afternoon' is overwritten by build/manifest.json (sky.*).
 * daylight/tint: weight of the baked sky lightmap. `day` = share of the HDR photo sky (rest is the analytic sky).
 */
export const PRESETS = {
  afternoon: {
    azimuth: 245, altitude: 38, sun: [4.1, 3.75, 3.25], daylight: 1, tint: [1, 1, 1], day: 1, stars: 0, skyScale: 1, ev: 0,
  },
  morning: {
    // Ashby Falls, Ohio, July 11, 8:24 summer time: azimuth 81, altitude 24, air mass 2.45 instead of 1.62; with the extinction of sky.js the light of the afternoon becomes this.
    // day 0: the computed sky, because the photo has its sun in the west
    azimuth: 81, altitude: 24, sun: [3.92, 3.37, 2.53], daylight: 0.72, tint: [0.99, 1, 1.03], day: 0, stars: 0, skyScale: 1, ev: 0,
  },
  evening: {
    azimuth: 288, altitude: 5.5, sun: [1.15, 0.62, 0.16], daylight: 0.145, tint: [1.12, 1, 0.82], day: 0, stars: 0, skyScale: 1, ev: -0.75,      // tint: with 0.97 of blue the oak in the shade of the sofa was lilac beside the lamps (hue 1). sun: with 0.27 of blue sky.js worked out a sun of 2.0, 2.5, 6.0 above the air, so the sky and its mirror picture on the oak were violet; now 2.0, 2.4, 3.6
  },
  night: {
    // moonlight; about 6 stops above the real thing, as a phone's night mode would show it. Half of what it was until 27 Dec, because the exposure at night went up by 2 stops for the rooms
    azimuth: 150, altitude: 42, sun: [0.0022, 0.0036, 0.0070], daylight: 0.0009, tint: [0.55, 0.75, 1.25], day: 0, stars: 1, skyScale: 0.55, ev: -0.6,      // skyScale 1: the sky in a window stood at L* 57 without colour, photo of the blue hour 44 to 52
  },
};

export const SUN_TAN = Math.tan(0.2665 * Math.PI / 180);   // angular radius of the sun
