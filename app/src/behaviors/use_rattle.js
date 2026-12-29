// What is loose in a box is heard when the box is moved: cereal, rice, puzzle pieces, screws, staples, seeds. {"behavior": "use_rattle"}; "rattle": "dry" | "grain" | "metal" | "wood" | "seeds" (by the name).
import { clamp, isHeld, propOf, sound, v3 } from './use_common.js';

const KIND = [[/cereal|granola|oat rings|crackers|chips|kibble|dog food|treats|cookies|morning moons/, 'dry'], [/rice|beans|lentils|oats|chickpeas|coffee|sugar|popcorn|pasta|spaghetti|bird seed/, 'grain'], [/screws|nails|staples|coins|washers|piggy|tool ?box|hooks|cable ties|marbles/, 'metal'], [/puzzle|board game|pegs|bricks|blocks|dominoes|dice|links/, 'wood'], [/seed packet|vitamin|mints|tic|match/, 'seeds']];
/** How hard it has to be shaken (m/s from one moment to the next), pause between two sounds. */
const FEEL = { dry: [0.16, 0.10], grain: [0.12, 0.09], metal: [0.14, 0.08], wood: [0.18, 0.11], seeds: [0.12, 0.10] };
const _v = v3();
export const kindOf = (name) => KIND.find(([re]) => re.test(name))?.[1] ?? null;
export default {
  name: 'use_rattle',
  setup(node, hs, sys) { this.sys = sys; this.kind = hs.rattle ?? kindOf(String(hs.name ?? '').toLowerCase()) ?? 'dry'; this.last = v3(); this.jerk = 0; this.mute = 0.3; this.full = hs.full ?? 1; },
  fixed(h) {
    const r = propOf(this.sys, this.node); if (!r?.body || !(r.held || r.awake)) return; const l = r.body.linvel(); _v.set(l.x, l.y, l.z); const j = _v.distanceTo(this.last); this.last.copy(_v); this.jerk = Math.max(this.jerk * Math.exp(-h * 26), j); if ((this.mute -= h) > 0) return; const [least, wait] = FEEL[this.kind]; if (this.jerk < least) return;
    sound(this.sys, `rattle_${this.kind}`, r.p1, clamp(this.jerk / 0.7, 0.2, 1.2) * (isHeld(this.sys, this.node) ? 1 : 0.8)); this.mute = wait * (0.8 + 0.5 * Math.random()); this.jerk = 0;
  },
};
