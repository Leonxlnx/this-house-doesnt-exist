// The morning. The renderer knows afternoon, evening and night; this adds the fourth time of day from outside, before the first picture is drawn,
// and steps aside as soon as src/render/config.js has a preset with that name.
//
// Numbers: Ashby Falls, Ohio (41 degrees north, 81 west), July 11, 8:24 in the morning, summer time. True solar time is 6:53, hour angle -76.8 degrees,
// declination +22: the sun stands at azimuth 81 and altitude 24 degrees. Air mass 2.45 instead of 1.62 (afternoon, 38 degrees); with the extinction that
// src/render/sky.js uses (0.055, 0.13, 0.30 per air mass) the light of the afternoon [4.1, 3.75, 3.25] becomes [3.92, 3.37, 2.53].
// day: 0 = the computed sky, because the photo of the sky has its sun in the west.

export const MORNING = { azimuth: 81, altitude: 24, sun: [3.92, 3.37, 2.53], daylight: 0.72, tint: [0.99, 1, 1.03], day: 0, stars: 0, skyScale: 1, ev: 0 };

const presetsOf = (sys) => { const p = sys.render?.parts?.presets; return p && typeof p === 'object' && p.afternoon ? p : null; };

/** Called first of all by createUi, also for stills. Later than the first picture it does nothing: the renderer has worked out its sun directions by then. */
export function installMorning(sys) {
  const p = presetsOf(sys); if (!p) return false;
  if (!p.morning) { if (sys.frame > 0) return false; p.morning = { ...MORNING, sun: [...MORNING.sun], tint: [...MORNING.tint] }; }
  return true;
}
export const hasMorning = (sys) => !!presetsOf(sys)?.morning;

/**
 * Lamps nobody has touched are off by day. src/world/light.js only knows the afternoon as day and would switch them on in the morning: every group is put out once
 * when it is seen for the first time in this morning. Does nothing when light.js knows better one day.
 */
export class MorningLamps {
  constructor(sys) { this.sys = sys; this.done = new WeakSet(); this.wait = 0; sys.events.on('time', ({ preset, seconds }) => { if (preset === 'morning') { this.done = new WeakSet(); this.sweep(seconds ?? 0); } }); }
  sweep(seconds = 0) {
    const groups = this.sys.lights?.groups; if (this.sys.lights?.morning || this.sys.timeOfDay !== 'morning' || typeof groups?.values !== 'function') return;
    for (const g of groups.values()) { if (this.done.has(g)) continue; this.done.add(g); if (!g.manual && g.goal > 0) g.set(0, seconds, 'time'); }
  }
  update(dt) { if ((this.wait -= dt) > 0) return; this.wait = 0.5; this.sweep(); }
}
