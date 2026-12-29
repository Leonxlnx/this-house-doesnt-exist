// Who may rest. A house has about 1700 behaviours and at most a handful of them do something at a time. The registry asks here, a few times a second, for everything that nobody has
// touched for a while (LEFT seconds in registry.js). Touched is: aimed at and used, held, moved by the physics, a joint on it or above it moved, asked by another behaviour (having()).
// A touch wakes it in the same picture, with `fixed` and `update` at full rate. ?no=rests switches all of this off.

/**
 * Small things: without a hand on them their hooks have nothing to do. They only get one `update` every 32 pictures, so nothing that another behaviour starts on them without a word can
 * hang for ever. name -> what still goes on by itself. Every use_* that is not listed here rests as soon as it is left alone, unless it has a job.
 */
const GOES_ON = {
  pour: (b) => b.steer.on || !!b.phase || !!b.capPhase || b.opened || b.warm !== null || (!!b.liquid && b.liquid.lid !== !!b.shut),
  candle: (b) => b.lit, cutter: (b) => !!b.job || b.steer.on, coffee_carafe: (b) => !b.pot, garage_remote: (b) => !b.key, remote: (b) => !b.linked || b.release > 0, dart: (b) => !!b.aim || !!b.sits,
  gadget_stuck: (b) => b.left > 0, knife_sharpener: (b) => !!b.phase || b.steer.on,
  use_match: (b) => b.lit || !!b.job, use_lighter: (b) => b.on || !!b.job, use_phone: (b) => b.timer !== null || b.ring > 0 || b.down, use_headphones: (b) => b.on || b.near > 0.01 || b.w !== 0, use_measure: (b) => b.state !== 'in' || !!b.g,
  use_umbrella: (b) => !!b.show, use_level: (b) => b.still <= 1.6, use_tissue: (b) => b.t >= 0, use_roll: (b) => !!b.show, use_cord: (b) => !!b.line, use_chime: () => true, use_soap: (b) => b.on || b.short > 0, use_watering: (b) => b.on || b.flow > 0,
  use_screwcap: (b) => b.o !== b.want || (b.away > 0 && b.away < 1), use_plane: (b) => b.fly > 0,
};
/** Fixtures: [seconds between two looks while nobody touches them, does it have to run at full rate all the same?]. What they show in between moves by itself (flames, water, screens: fx). */
const PACES = {
  window: [0.15, (b) => !!b.leads && (!!b.unit.next || !!b.unit.noise || !b.unit.ready)], door_lock: [0.15, (b) => b.role === 'leaf' && (!!b.door.key || !!b.door.next || !b.door.joint)], lamp: [0.1, (b) => b.home.carrier === b],
  fridge: [0.08, (b) => !!b.run || b.picked > 0], bar_fridge: [0.15], garage_freezer: [0.15], range: [0.08], wall_oven: [0.1], microwave: [0.1, (b) => b.state === 'running' || !!b.spinning], toaster: [0.1, (b) => b.on || b.still > 0],
  coffee_machine: [0.08, (b) => b.brewing], blender_jug: [0.1, (b) => b.rate > 0.01 || !!b.slip || (!!b.jar && !b.lid)], stand_mixer: [0.1, (b) => b.rate > 0.01], kettle: [0.1, (b) => b.on], dishwasher: [0.1, (b) => b.speed > 0.01],
  sink_basin: [0.1, (b) => (b.basin?.litres ?? 0) > 0.005 || b.grinding > 0 || b.over > 0], faucet: [0.08, (b) => b.flow > 0], hose_bib: [0.1, (b) => b.tap?.flow > 0], soap_pump: [0.1, (b) => b.left > 0], trash_pullout: [0.1, (b) => !!b.job],
  toilet: [0.1, (b) => b.awakeNow()], shower: [0.1, (b) => b.running], tub_filler: [0.1, (b) => b.hand > 0], tub_water: [0.1, (b) => b.runs > 0 || b.pool > 0], washer: [0.1, (b) => b.state === 'running' || !!b.w], dryer: [0.1, (b) => b.state === 'running' || !!b.w],
  water_heater: [0.15], appliance_cord: [0.1, (b) => b.active || b.push > 0], alarm_clock: [0.1, (b) => b.ring > 0], clock: [0.1, (b) => !!b.swing], led_clock: [0.25], gadget_desk: [0.1, (b) => b.release > 0], gadget_screen: [0.1, (b) => b.level !== b.goal || !!b.typing],
  blinds: [0.1], curtain: [0.1, (b) => Math.abs(b.swing) > 4e-4 || Math.abs(b.speed) > 2e-3 || b.air > 0.004 || b.airGoal > 0], drape: [0.1, (b) => Math.abs(b.swing) > 4e-4 || Math.abs(b.speed) > 2e-3 || b.air > 0.004 || b.airGoal > 0], roller_shade: [0.1], projector_screen: [0.1, (b) => b.want !== null], projector: [0.15, (b) => b.on || b.cool > 0],
  porch_swing: [0.1, (b) => !!b.sys.player?.seated], swing: [0.1, (b) => !!b.sys.player?.seated || b.shove > 0], sprinkler: [0.1, (b) => b.share > 0], fireplace: [0.1, (b) => b.on || b.power > 0], exhaust_fan: [0.2, (b) => b.k > 0], paper_towel: [0.1, (b) => !!b.auto || b.out > 0],
  smoke_alarm: [0.15, (b) => b.t >= 0], key_rack: [0.15], use_socket: [0.25, (b) => !!b.job], life_water: [0.1, (b) => b.falling.length > 0], life_air: [0.05], life_kitchen: [0.05], life_rooms: [0.1], life_town: [0.05],
};
/** Their `fixed` runs too at every look: it is a look at the power, not a step of something that moves. */
const LOOKS = new Set(['use_socket', 'window', 'door_lock']);

const job = (b) => !!b.job || b.busy === true || b.busy > 0 || b.lit === true || (!!b.run && typeof b.run !== 'function') || (!!b.cut && typeof b.cut !== 'function');
const small = (name) => (Object.hasOwn(GOES_ON, name) ? GOES_ON[name] : /^use_/.test(name) ? job : null);

/** Notes at a new instance what kind it is. _goes(b): does it go on by itself (small things)? _pace: seconds between two looks (fixtures, 0 = runs in every picture). */
export function kindOf(b, off) {
  const p = !off && Object.hasOwn(PACES, b.behavior) ? PACES[b.behavior] : null; b._pace = p ? p[0] : 0; b._brisk = p?.[1] ?? null; b._looks = !!p && !!b.fixed && LOOKS.has(b.behavior); b._goes = off || p ? null : small(b.behavior);
}
/** One that fails to answer runs at full rate: slower, never wrong. */
export const goesOn = (b) => { try { return !!b._goes(b); } catch { return true; } };
export const brisk = (b) => { if (b._brisk === null) return false; try { return !!b._brisk(b); } catch { return true; } };
