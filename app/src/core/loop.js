// The frame: input, 0..2 physics steps, one update, one image. The order is documented in README.md of this folder.
// A step is 1/60 s. When the pictures come so slowly that two of them are not enough it gets longer, up to 1/40 s, as long as hardly anything moves: so a thing that falls takes as long as it should down to
// 20 pictures a second (with steps of one length it took 0.95 instead of 0.62 s from the table to the floor, like under water). While a crowd moves, or below 20 pictures a second, the world runs slower than the clock:
// a slow picture never makes more work. The person keeps his pace (pace) in any case.
import { guard } from './errors.js';

/** Seconds of one physics step as a rule. The only place: everybody else gets h as an argument of fixed(h), and it is not always the same. */
export const H = 1 / 60;
/** Steps in one picture at most, and how much longer a step the person may get. */
const MOST = 2, PACE = 2;
/** So many times longer a step may get, and while not more than so many things are awake. */
const LONGER = 1.5, FEW = 16;

/** modules: ordered [{name, mod}]; world is separate because it runs between update and late. */
export function createLoop(sys, { input, world, override }) {
  const hooks = { fixed: [], update: [], late: [] }, spent = new Map(), SLOW = 50, KEPT = 24; let from = 0;      // spent: part of the picture -> ms. Of pictures that took longer than SLOW ms the KEPT longest are in loop.long
  const part = (name) => { const n = performance.now(); spent.set(name, (spent.get(name) ?? 0) + n - from); from = n; };
  let renderHook = null, raf = 0;
  // ?no=steps60: as it was until 26 Dec, 1/120 s and up to 8 of them, for comparing
  const old = (sys.params?.get('no') ?? '').split(',').includes('steps60'), step = old ? 1 / 120 : H, most = old ? 8 : MOST, spare = old ? 0 : 0.98 * step, longest = old || (sys.params?.get('no') ?? '').split(',').includes('stretch') ? step : LONGER * step; sys.fixedDt = step;      // spare: seconds that may still wait for a step after a picture, what is more is lost. ?no=stretch: every step 1/60 s
  // numbers that change in every step live in an array of doubles: a variable that functions share gets a new number object with every new value
  const t = new Float64Array([0, 0, 0, step]), ACC = 0, LAST = 1, SIM = 2, LEN = 3;       // seconds waiting for a step; clock of the last frame in ms; seconds simulated; how long the last step was
  const loop = {
    alpha: 0, fps: 0, ms: 0, cpu: { fixed: 0, update: 0, late: 0, render: 0 }, steps: 0, frames: 0,
    /** The longest pictures: [when, ms, {part: ms}], parts above 2 ms only. Longest first. */
    long: [],
    /** How many times longer the person moves in a step than the world does: 1, or more while the pictures come too slowly for the steps. lost: seconds the world has fallen behind the clock so far. */
    pace: 1, lost: 0, due: 1,      // due: steps of the picture that is being made
    /** Called once per module, in the order of the frame. fixed runs interact, physics, fx, audio; update runs physics first. */
    add(name, mod) {
      for (const k of ['fixed', 'update', 'late']) { const g = guard(sys.report, name, mod, k); if (g) hooks[k].push({ name, run: g, say: `${name}.${k}` }); }
      if (name === 'render') renderHook = guard(sys.report, 'render', mod, 'render');
      const rank = { fixed: ['interact', 'physics', 'fx', 'audio', 'render', 'ui'], update: ['physics', 'interact', 'fx', 'audio', 'ui', 'render'], late: ['physics', 'interact', 'fx', 'audio', 'ui', 'render'] };
      for (const k of Object.keys(hooks)) hooks[k].sort((a, b) => rank[k].indexOf(a.name) - rank[k].indexOf(b.name));
    },
    simulate, draw, advance,
    start() { if (!raf) { t[LAST] = performance.now(); raf = requestAnimationFrame(tick); } },
    stop() { cancelAnimationFrame(raf); raf = 0; },
  };
  const worldLate = guard(sys.report, 'world', world, 'late');
  /** Running average of a clock: from is performance.now() at the start of the part. */
  const cpu = loop.cpu, ema = (was, from, to) => was + (to - from - was) * 0.08;

  /** Physics steps and updates for dt seconds. draws nothing. */
  function simulate(dt) {
    const t0 = performance.now();
    from = t0; sys.dt = dt; input.begin(dt);
    const all = t[ACC] + dt, s = all > most * step + spare && !((sys.physics?.awake ?? 0) > FEW) ? Math.min(longest, (all - spare) / most) : step;
    const over = Math.max(0, all - most * s - spare); t[ACC] = all - over; loop.lost += over; loop.pace = over > 0 && !old ? Math.min(PACE, 1 + over / (most * s)) : 1; let n = 0;
    loop.due = Math.min(most, Math.floor((t[ACC] + 1e-9) / s));
    while (n < loop.due) {
      sys.time = t[SIM];
      for (const h of hooks.fixed) { h.run(s); part(h.say); }
      t[SIM] += s; t[ACC] -= s; n++;
    }
    // what is seen is always one step of 1/60 s behind the clock, also between two states that lie further apart: so a walk stays even when the length of the steps changes
    if (n) t[LEN] = s; t[ACC] = Math.max(0, t[ACC]); loop.steps = n; loop.alpha = Math.max(0, 1 - (step - t[ACC]) / t[LEN]); sys.time = t[SIM] + t[ACC];
    const t1 = performance.now();
    for (const h of hooks.update) { h.run(dt, loop.alpha); part(h.say); }
    const t2 = performance.now();
    override();
    sys.scene.updateMatrixWorld(); sys.camera.updateMatrixWorld(); part('matrices');
    worldLate?.(dt, loop.alpha); part('world.late');
    for (const h of hooks.late) { h.run(dt, loop.alpha); part(h.say); }
    const t3 = performance.now(); input.end();
    cpu.fixed = ema(cpu.fixed, t0, t1); cpu.update = ema(cpu.update, t1, t2); cpu.late = ema(cpu.late, t2, t3);
  }

  /** One image of the current state. */
  function draw(dt = 0) {
    const t0 = performance.now();
    if (sys.renderer) sys.renderer.info.reset();
    from = t0; renderHook?.(dt, loop.alpha); part('render');
    sys.frame++; loop.frames++;
    cpu.render = ema(cpu.render, t0, performance.now());
  }

  function advance(dt) { simulate(dt); draw(dt); }

  function tick(now) {
    raf = requestAnimationFrame(tick);
    const real = (now - t[LAST]) / 1000; t[LAST] = now;
    if (sys.paused) return;
    // a long stall (tab switch, shader build) must not fast-forward the house
    const dt = Math.min(Math.max(real, 0), 0.1), t0 = performance.now();
    spent.clear(); advance(dt); const all = performance.now() - t0; if (all > SLOW && !(loop.long.length === KEPT && all < loop.long[KEPT - 1][1])) { loop.long.push([Math.round(t0), Math.round(all), Object.fromEntries([...spent].filter((x) => x[1] > 2).map(([k, v]) => [k, Math.round(v)]))]); loop.long.sort((a, b) => b[1] - a[1]); loop.long.length = Math.min(loop.long.length, KEPT); }
    if (real > 0 && real < 1) { loop.fps += (1 / real - loop.fps) * (loop.fps ? 0.05 : 1); loop.ms += (performance.now() - t0 - loop.ms) * (loop.ms ? 0.05 : 1); }
  }
  return loop;
}
