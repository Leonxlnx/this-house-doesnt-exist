// The view through a window. Outdoors is about six stops brighter than a room, and a phone holds it back with a second, shorter exposure.
// Tone mapping of the finished picture cannot do that well: it does not know a white wall in the sun patch from a patio. Here it is known:
// what a pixel shows either lies in the boxes of the rooms or outside. The composite pass (ao.js) darkens the outside, pixel by pixel and
// before the temporal pass, so window frames keep smooth edges. Only while the camera is indoors, and fading when it walks through a door.
// In the same place the air between the eye and the houses behind the fence, indoors and outdoors: what is far away gets a little of the light of the horizon (?no=haze).
// And the colours of lawn and leaves, see RETOUCH below (?no=retouch), and light for the dark side of crowns and hedges, see lifted() (?no=lift).
import * as THREE from 'three';
import { FS_CONES } from './fullscreen.js';
import { LOOK, without } from './config.js';
import { isExterior } from '../world/plan.js';
import { boxToThree } from '../core/axes.js';

const BOXES = 24;                               // rooms that are looked at, the nearest ones
/** Corners of rooms that lie in no box of the plan: [room, x0, y0, z0, x1, y1, z1], Blender axes. What is missing here is held back by day like a garden: the dormer of the loft was grey with a hard edge, and a
 * black band 5 cm high and 2.3 m long ran across the slope over the loft stairs, between the box of the stairs (up to z 7.59) and that of the loft (from y 1.90). app/test/floors.test.mjs finds such places. */
export const ALSO = [['f3_loft', 11.21, 1.25, 7.25, 12.99, 2.0, 8.67], ['f1_foyer', 7.0, 1.7, 7.4, 9.4, 2.0, 7.65]];
const GROW = 0.1;                               // metres: window frames and sills stand out of the wall a little
const SMALLEST = 0.004;                         // a rest that nobody sees
const OPEN = 0.001;                             // outdoors uIndoors stays this much above 0, so that ao.js asks heldBack() for the haze. Everything else in there is 1 then

const AIR = 1 / 1100, CLEAR = 22;              // haze: share per metre (1.6 % at 40 m, 3.4 % at 60 m, 7 % at 100 m), metres in front of the eye that have none. It is ten times brighter than leaves in the shade: with 1/420 from 12 m on the trees at the fence stood in fog

/**
 * Lawn and leaves as a phone sees them in the afternoon sun (26 Dec: neon lawn, plastic leaves). {name: {field: [value in materials/*.json, value here]}}. A material is only changed while ALL its
 * old values are still those of the first column: whoever writes better ones into materials/*.json wins by himself, and this table can go. Lawn: a quarter less light (measured in the garden,
 * standard level: L 79 C 56 h 106, photos R04, R01, R03: 63/61/113, 57/40/92, 48/49/118) and a little less yellow. Leaves: rougher, because a flat card of leaves shines all at once like foil; more light from behind;
 * and less of the painted shade (aoStrength): leaves inside a crown were darkened four times over, by a darker picture, the shade map (0.17), dark probes and the shade of the finished picture, and ended black.
 */
const RETOUCH = {
  site_lawn: { tint: [[1, 0.96, 0.85], [0.845, 0.858, 0.80]] }, site_lawn_b: { tint: [[1.05, 0.98, 0.85], [0.884, 0.876, 0.80]] },
  site_lawn_far: { tint: [[1, 0.96, 0.85], [0.845, 0.858, 0.80]] }, site_lawn_far_b: { tint: [[1.07, 0.98, 0.82], [0.900, 0.876, 0.775]] }, site_lawn_far_c: { tint: [[0.93, 0.925, 0.78], [0.785, 0.827, 0.735]] },
  site_tone_dry: { tint: [[0.425, 0.4, 0.235], [0.350, 0.335, 0.205]] },
  green_maple_leaf: { tint: [null, [0.93, 0.90, 0.96]], rough: [0.62, 0.74], translucency: [0.42, 0.48], aoStrength: [null, 0.4] }, green_oak_leaf: { tint: [null, [0.93, 0.91, 0.97]], rough: [0.6, 0.74], translucency: [0.38, 0.45], aoStrength: [null, 0.4] },
  green_oak_leaf_dark: { tint: [[0.86, 0.9, 0.86], [0.81, 0.83, 0.84]], rough: [0.6, 0.74], translucency: [0.38, 0.45], aoStrength: [null, 0.4] }, green_crepe_leaf: { tint: [null, [0.94, 0.92, 0.97]], rough: [0.58, 0.72], translucency: [0.4, 0.46], aoStrength: [null, 0.4] },
  green_dogwood_leaf: { tint: [null, [0.95, 0.93, 0.98]], rough: [0.63, 0.74], translucency: [0.4, 0.46], aoStrength: [null, 0.4] }, green_pine_needles: { rough: [0.56, 0.72], translucency: [0.24, 0.42], aoStrength: [null, 0.4] },
  green_laurel_leaf: { rough: [0.36, 0.56], translucency: [0.31, 0.36], aoStrength: [null, 0.4] }, green_boxwood_leaf: { rough: [0.48, 0.66], translucency: [0.3, 0.36], aoStrength: [null, 0.4] }, green_yew_leaf: { rough: [0.5, 0.68], translucency: [0.3, 0.34], aoStrength: [null, 0.4] },
  green_hydrangea_leaf: { tint: [null, [0.95, 0.94, 0.98]], rough: [0.6, 0.74], translucency: [0.38, 0.44], aoStrength: [null, 0.4] },
  // 27 Dec: dark hardwood mulch as a garden service brings it (it was orange in the sun: 213 157 120), and flower heads that are pale inside too, not a ball of soot with petals on it
  green_mulch: { tint: [null, [0.52, 0.60, 0.68]] }, green_mulch_chip: { tint: [null, [0.54, 0.61, 0.68]] }, green_hydrangea_core: { color: [[0.26, 0.29, 0.24], [0.50, 0.55, 0.44]] },
  green_piece_laurel: { rough: [0.3, 0.5], aoStrength: [null, 0.4] }, green_piece_hydrangea: { aoStrength: [null, 0.4] }, green_piece_petal: { aoStrength: [null, 0.5] }, green_boxwood_dry: { aoStrength: [null, 0.4] },
};
const same = (a, b) => (b === null ? a === undefined || a === null : JSON.stringify(a) === JSON.stringify(b));
/** One table of definitions with the colours of RETOUCH. What it does not know goes through as it is. */
export function retouched(table) {
  let out = table; for (const [name, fields] of Object.entries(RETOUCH)) { const d = table?.[name]; if (!d || !Object.entries(fields).every(([f, [old]]) => same(d[f], old))) continue; if (out === table) out = { ...table }; out[name] = { ...d, ...Object.fromEntries(Object.entries(fields).map(([f, [, v]]) => [f, v])) }; }
  return out;
}

const lum = (r, g, b) => r * 0.2126 + g * 0.7152 + b * 0.0722;

const PALE = 0.20;                             // through a window the garden loses this share of its colour: a phone overexposes it a little, and bright green goes pale first. With all of its colour a hedge behind the pane was neon
const FLOOR = 0.15, HIGH = 0.42;               // share of the light in the open that a dark place outdoors gets at least; the same in the highest layer of the grid: it is 3 m up and stands for everything above it, crowns and roofs in the open air
/**
 * Leaves that look away from the sun were pitch black: the probes in crowns and hedges are nearly dark, because the leaves were baked as closed cards. In a real crown light goes through several
 * leaves and comes back from all sides; no photo of a garden by day has a black leaf. So a dark probe outdoors gets even, slightly green light until it has about FLOOR of what the open has.
 * volume: ProbeVolume (world/light.js), before it is mixed. Only its daylight; lamps stay as they are. Returns how many were lifted.
 */
export function lifted(volume, floor = FLOOR, high = HIGH) {
  const { sky, total, count: [nx, ny] } = volume, q = new Float32Array(total); for (let i = 0; i < total; i++) q[i] = lum(sky[i * 27], sky[i * 27 + 1], sky[i * 27 + 2]);
  const open = Float32Array.from(q).sort()[Math.floor(0.9 * total)]; let n = 0; if (!(open > 0)) return 0;
  for (let i = 0; i < total; i++) { const F = open * (ny > 1 && ((i / nx) | 0) % ny === ny - 1 ? high : floor); if (q[i] >= 2 * F) continue; const add = F * (1 + (q[i] / (2 * F)) ** 2) - q[i], o = i * 27; if (add <= 0) continue; n++; sky[o] += add * 0.93; sky[o + 1] += add * 1.03; sky[o + 2] += add * 0.88; }
  return n;
}
const near = (box, p) => box.distanceToPoint(p);

export class Outside {
  constructor(sys) {
    this.sys = sys;
    const none = without(sys); this.soft = none.has('outcurve') ? 0 : LOOK.outSoft; this.haze = none.has('haze') ? 0 : AIR;
    // the definitions come after this (world/index.js reads them with the first room), and every batch copies the colours when it is made: so they are changed on their way in
    const M = sys.world?.materials, define = M?.define; if (define && !none.has('retouch')) M.define = (table) => define.call(M, retouched(table));
    const L = sys.world?.lights, add = L?.addRoom; if (add && !none.has('lift')) L.addRoom = (room, o) => { if (o?.volume && isExterior({ id: room })) lifted(o.volume); return add.call(L, room, o); };
    this.boxes = []; this.count = 0; this.plan = null; this.room = null;
    this.stops = 0; this.share = 0;             // in use: held back by, 0 outdoors .. 1 indoors
    this.level = 0;                             // light indoors, irradiance / pi
    this.day = 1;                               // the same on a level surface outdoors
    this.uniforms = {
      uHeld: { value: 1 },                      // factor for what lies outside
      uOut: { value: new THREE.Vector2(1, 0) }, // radiance out there from which highlights are softer, share of the stops above it that is taken away
      uWhite: { value: null },                  // 1 x 1: gains of the white balance (post.js)
      uIndoors: { value: 0 },                   // 1 = the camera is in a room, between while it fades
      uAir: { value: new THREE.Vector4() },     // light of the haze, share per metre
      uAirFrom: { value: new THREE.Vector3() }, // the eye
      uRoomMin: { value: Array.from({ length: BOXES }, () => new THREE.Vector3()) }, uRoomMax: { value: Array.from({ length: BOXES }, () => new THREE.Vector3()) }, uRooms: { value: 0 },
    };
  }

  /** Rooms of the plan as boxes. A new plan is a new object. */
  read(plan) {
    this.plan = plan; this.room = undefined; this.boxes = [];
    for (const r of plan ? plan.rooms.values() : []) for (const b of r.boxes) if (!b.isEmpty()) this.boxes.push({ box: b.clone().expandByScalar(GROW), id: r.id });
    for (const [id, x0, y0, z0, x1, y1, z1] of ALSO) if (plan?.rooms.has(id)) this.boxes.push({ box: boxToThree([[x0, y0, z0], [x1, y1, z1]]).expandByScalar(GROW), id });
  }

  /**
   * light: mean brightness of the light in the room (lightfield.js), 0 = unknown; sky: 9 rgb terms (irradiance / pi) or null; sun: colour times
   * irradiance; toSun: direction; white: texture with the gains of the white balance. now: no fade (stills, first pictures). @returns true while the value changes: the picture may not be averaged then.
   */
  update(camera, light, sky, sun, toSun, white, dt, now) {
    const { sys, uniforms: u } = this, plan = sys.world.plan || null, p = camera.position;
    u.uWhite.value = white;
    if (plan !== this.plan) this.read(plan);
    const at = this.boxes.find((b) => b.box.containsPoint(p));
    if (at && at.id !== this.room) {
      // nearest first: most pixels are decided by the first box or two
      this.room = at.id;
      const list = this.boxes.map((b) => [near(b.box, p), b.box]).sort((a, b) => a[0] - b[0]).slice(0, BOXES);
      list.forEach(([, b], i) => { u.uRoomMin.value[i].copy(b.min); u.uRoomMax.value[i].copy(b.max); });
      this.count = list.length;
    }
    if (light > 0) this.level = light;
    // the horizon is about as bright as the mean of the sky and paler than it
    if (sky && this.haze) { const l = lum(sky[0], sky[1], sky[2]) * 1.1; u.uAir.value.set(l + (sky[0] * 1.1 - l) * 0.6, l + (sky[1] * 1.1 - l) * 0.6, l + (sky[2] * 1.1 - l) * 0.6, this.haze); } else u.uAir.value.w = 0;
    u.uAirFrom.value.copy(p);
    let goal = 0;
    if (at && sky && this.level > 0) {
      const day = this.day = lum(sky[0], sky[1], sky[2]) + lum(sky[3], sky[4], sky[5]) + lum(sun.x, sun.y, sun.z) * Math.max(toSun.y, 0) / Math.PI;       // on a level surface
      goal = Math.min(Math.max(LOOK.holdBack * (Math.log2(Math.max(day, 1e-6) / this.level) - LOOK.holdFrom), 0), LOOK.holdMost);
    }
    const { stops, share } = this, step = now ? 1 : 1 - Math.exp(-dt * LOOK.roomFade), ease = (x, to) => (Math.abs(to - x) < SMALLEST ? to : x + (to - x) * step);
    this.stops = ease(stops, goal); this.share = ease(share, at ? 1 : 0);
    u.uHeld.value = 2 ** -this.stops; u.uIndoors.value = Math.max(this.share, u.uAir.value.w > 0 ? OPEN : 0); u.uRooms.value = this.share > 0 ? this.count : 0;       // outdoors no pixel has to look for its room
    u.uOut.value.set(Math.max(LOOK.outFrom * this.day, 1e-6), this.soft * this.share * Math.min(this.stops, 1));     // nothing is held back in the evening: nothing to soften
    return this.stops !== stops || this.share !== share;
  }
}

/**
 * isOutside( world position ): it lies in no room. heldBack( c ): light from there as the picture shows it, darker and with its own colour while the
 * light of the room is balanced, and behind the haze of its distance (only when isOutside was asked for it: the sky has none). letGo( c ): the way back, for reflections that read it from the picture.
 */
export const GLSL_OUTSIDE = /* glsl */`
${FS_CONES}
uniform highp sampler2D uWhite;
uniform float uHeld;
uniform vec2 uOut;
uniform float uIndoors;
uniform vec3 uRoomMin[ ${BOXES} ];
uniform vec3 uRoomMax[ ${BOXES} ];
uniform int uRooms;
uniform vec4 uAir;
uniform vec3 uAirFrom;
#define PALE ${PALE.toFixed(2)}
float hlFar = 0.0;          // metres to the place that isOutside() was asked for
bool isOutside( vec3 w ) {
  hlFar = distance( w, uAirFrom );
  for ( int i = 0; i < uRooms; i ++ ) if ( all( greaterThan( w, uRoomMin[ i ] ) ) && all( lessThan( w, uRoomMax[ i ] ) ) ) return false;
  return true;
}
vec3 ownColour() {
  vec3 g = texelFetch( uWhite, ivec2( 0 ), 0 ).rgb;
  return min( g.r, min( g.g, g.b ) ) > 0.05 ? mix( vec3( 1.0 ), g, 0.9 * uIndoors ) : vec3( 1.0 );
}
vec3 heldBack( vec3 c ) {
  c = mix( c, uAir.rgb, 1.0 - exp( - uAir.w * max( hlFar - ${CLEAR.toFixed(1)}, 0.0 ) ) );
  c = max( UNCONE * ( ( CONE * c ) / ownColour() ), vec3( 0.0 ) );
  c *= uHeld * pow( max( lum( c ) / uOut.x, 1.0 ), -uOut.y ); return mix( c, vec3( lum( c ) ), uIndoors * PALE );
}
vec3 letGo( vec3 c ) {
  float l = lum( c ); c = max( l + ( c - l ) / ( 1.0 - uIndoors * PALE ), vec3( 0.0 ) ) / uHeld;
  c *= pow( max( lum( c ) / uOut.x, 1.0 ), uOut.y / ( 1.0 - uOut.y ) );       // the way back: l' = l^( 1 - g ), measured from uOut.x
  return max( UNCONE * ( ( CONE * c ) * ownColour() ), vec3( 0.0 ) );
}
`;
