// How jointed things feel. One row per `feel` name of CONTRACT section 3.
//
// All forces are measured in newtons AT THE EDGE of the part (for a hinge: the point farthest from the axis; for a slide:
// anywhere), speeds in m/s at that same point. So one row fits a 40 cm and a 90 cm door. Zones: degrees for hinges, metres for slides.
//
//   mass       kg, or areal kg per m2 of the panel (estimated from the mesh)
//   friction   dry friction; a part at rest stays at rest below it
//   damping    viscous, N per m/s; drag: air, N per (m/s)^2
//   curve      [[position, force], ...] conservative force, + opens, - closes (springs, over-centre, weight already balanced)
//   gravity    true: the real weight of the part acts on the hinge (lids)
//   soft       soft-close damper in the last `deg` or `m`: {deg, m, spring, damping}
//   latch      {type: bolt|magnet|hook, hold, push, deg, m, pull}: hold = force to break it open, push = force to snap it in,
//              pull = attraction inside the zone (magnet)
//   stop       restitution at the end stops
//   hand       largest force the hand uses on it; use: {speed, to}: what a plain click does (speed at the edge in m/s, to = 0..1)
//   spring     return spring to the rest value (N at full travel)
//   detent     {hold, deg}: clicks at hs.detents
//   sound      names for sys.audio.play / loop; missing names are skipped
export const FEEL = {
  door_int:        { areal: 11, friction: 1.1, damping: 1.0, drag: 1.4, latch: { type: 'bolt', hold: 30, push: 5, deg: 1.5 }, stop: 0.12, hand: 70, use: { speed: 1.25, to: 0.86 }, mats: ['wood', 'wood'], sound: { latch: 'latch_door', unlatch: 'unlatch_door', slam: 'door_slam', move: 'hinge_creak' } },
  door_front:      { areal: 30, friction: 2.4, damping: 2.2, drag: 1.6, latch: { type: 'bolt', hold: 45, push: 10, deg: 1.5 }, stop: 0.08, hand: 95, use: { speed: 1.05, to: 0.86 }, mats: ['wood', 'wood'], sound: { latch: 'latch_door_heavy', unlatch: 'unlatch_door_heavy', slam: 'door_slam_heavy', move: null } },
  door_slider:     { mass: 42, friction: 15, damping: 22, latch: { type: 'hook', hold: 22, push: 8, m: 0.006 }, stop: 0.08, hand: 130, use: { speed: 0.75, to: 1 }, mats: ['metal', 'rubber'], sound: { latch: 'latch_slider', unlatch: 'unlatch_slider', move: 'roll_door' } },
  fridge_door:     { areal: 46, friction: 1.6, damping: 3.0, drag: 1.5, curve: [[0, -5], [18, -3.5], [30, 0], [180, 0]], latch: { type: 'magnet', hold: 30, push: 0, deg: 4, pull: 11 }, stop: 0.12, hand: 90, use: { speed: 0.95, to: 0.88 }, mats: ['plastic', 'rubber'], sound: { latch: 'fridge_close', unlatch: 'fridge_open', move: null } },
  freezer_drawer:  { mass: 22, friction: 8, damping: 16, soft: { m: 0.06, spring: 16, damping: 210 }, latch: { type: 'magnet', hold: 42, push: 0, m: 0.012, pull: 18 }, stop: 0.06, hand: 130, use: { speed: 0.6, to: 1 }, mats: ['plastic', 'rubber'], sound: { latch: 'fridge_close', unlatch: 'fridge_open', move: 'drawer_roll' } },
  oven_door:       { areal: 34, friction: 4.5, damping: 17, curve: [[0, -30], [5, -24], [13, 0], [22, 2], [55, 3], [75, 6], [90, 10]], stop: 0.05, hand: 110, use: { speed: 0.7, to: 1 }, mats: ['metal', 'metal_thin'], sound: { latch: 'oven_close', unlatch: 'oven_open', move: null } },
  dishwasher_door: { areal: 24, friction: 5, damping: 15, curve: [[0, 0], [10, 0], [55, 2.5], [90, 9]], latch: { type: 'hook', hold: 40, push: 20, deg: 2.2 }, stop: 0.05, hand: 110, use: { speed: 0.75, to: 1 }, mats: ['metal_thin', 'plastic'], sound: { latch: 'latch_appliance', unlatch: 'unlatch_appliance', move: null } },
  cabinet_soft:    { areal: 12, friction: 0.7, damping: 0.9, drag: 1, soft: { deg: 15, spring: 7, damping: 55 }, stop: 0.1, hand: 45, use: { speed: 0.95, to: 0.95 }, mats: ['wood', 'wood'], sound: { latch: 'cabinet_close', unlatch: 'cabinet_open', move: null } },
  drawer_soft:     { areal: 20, friction: 2.2, damping: 3.6, soft: { m: 0.06, spring: 11, damping: 95 }, stop: 0.06, hand: 75, use: { speed: 0.62, to: 1 }, mats: ['wood', 'wood'], sound: { latch: 'drawer_close', unlatch: 'drawer_open', move: 'drawer_roll' } },
  drawer_old:      { areal: 20, friction: 9, damping: 11, stop: 0.1, hand: 90, use: { speed: 0.5, to: 1 }, mats: ['wood', 'wood'], sound: { latch: 'drawer_knock', unlatch: null, move: 'drawer_scrape' } },
  window_sash:     { mass: 9, friction: 30, damping: 46, stop: 0.08, hand: 150, use: { speed: 0.42, to: 0.8 }, mats: ['wood', 'wood'], sound: { latch: 'sash_close', unlatch: 'sash_open', move: 'sash_slide' } },
  garage_door:     { mass: 68, friction: 55, damping: 140, stop: 0.05, hand: 320, use: { speed: 0.2, to: 1 }, mats: ['metal_thin', 'rubber'], sound: { latch: 'garage_stop', unlatch: 'garage_start', move: 'garage_run' } },
  lid:             { areal: 8, friction: 0.5, damping: 1.2, gravity: true, stop: 0.12, hand: 40, use: { speed: 0.6, to: 1 }, mats: ['plastic', 'plastic'], sound: { latch: 'lid_close', unlatch: 'lid_open', move: null } },
  generic:         { areal: 10, friction: 1.6, damping: 2.4, stop: 0.12, hand: 60, use: { speed: 0.8, to: 1 }, mats: ['wood', 'wood'], sound: {} },

  // small controls: no body of their own, a one-axis simulation on the part they sit on (omega, zeta: spring of buttons and switches)
  lever_handle:    { mass: 0.12, friction: 0.3, damping: 1.6, spring: 9, stop: 0.05, hand: 25, sound: { press: 'lever_down', release: 'lever_up' } },
  knob:            { mass: 0.05, friction: 1.2, damping: 1.1, stop: 0.05, hand: 14, detent: { hold: 2.2, deg: 9 }, sound: { detent: 'knob_tick' } },
  knob_click:      { mass: 0.05, friction: 0.5, damping: 0.8, stop: 0.05, hand: 14, detent: { hold: 4.5, deg: 14 }, sound: { detent: 'knob_click' } },
  button:          { omega: 95, zeta: 0.75, hand: 9, sound: { press: 'button_down', release: 'button_up' } },
  switch:          { omega: 120, zeta: 0.6, hand: 9, sound: { flip: 'switch_flip' } },
  faucet_lever:    { mass: 0.2, friction: 2.6, damping: 4.5, stop: 0.05, hand: 18, use: { speed: 0.35, to: 0.75 }, sound: {} },
};

/** Default row per joint kind when `feel` is missing or unknown. */
const BY_KIND = { hinge: 'generic', slide: 'generic', rotary: 'knob', press: 'button', toggle: 'switch' };

/** Merged feel for a joint: table row plus overrides in the metadata (mass, friction, damping, spring, soft: false, latch: false, hold). */
export function feelOf(hs) {
  const base = FEEL[hs.feel] ?? FEEL[BY_KIND[hs.joint]] ?? FEEL.generic, f = { ...base };
  for (const k of ['mass', 'friction', 'damping', 'spring', 'hand', 'stop', 'gravity', 'curve']) if (hs[k] !== undefined && !(k === 'spring' && hs[k] === true && f.spring)) f[k] = hs[k];          // spring: true is "it springs back", as strong as the feel says
  if (hs.soft === false) f.soft = null; else if (hs.soft === true && !f.soft) f.soft = FEEL.cabinet_soft.soft;
  if (hs.latch === false) f.latch = null; else if (typeof hs.hold === 'number') f.latch = { type: 'hook', push: 0, deg: 1.5, m: 0.004, ...f.latch, hold: hs.hold };
  f.name = FEEL[hs.feel] ? hs.feel : BY_KIND[hs.joint] ?? 'generic';
  return f;
}

/** Piecewise linear lookup in [[x, y], ...], clamped at both ends. */
export function curveAt(c, x) {
  if (x <= c[0][0]) return c[0][1];
  for (let i = 1; i < c.length; i++) if (x <= c[i][0]) { const a = c[i - 1], b = c[i]; return a[1] + ((b[1] - a[1]) * (x - a[0])) / (b[0] - a[0] || 1); }
  return c[c.length - 1][1];
}
