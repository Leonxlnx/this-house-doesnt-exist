// Exhaust fan in the ceiling of a bathroom or the laundry: hums, pulls the steam up and dries the air. Its humidity sensor starts it when a hot shower
// has filled the room with steam and stops it when the air is dry again; a click on the grille runs it for ten minutes, the next one stops it.
import { Hum, THREE, clamp, ease, play } from './kitchen_util.js';
import { airOf } from './bath_util.js';

const START = 0.30, END = 0.07, TIMER = 600, LEAST = 25, DOWN = new THREE.Vector3(0, -1, 0);

export default {
  name: 'exhaust_fan',
  setup(node, hs, sys) { this.sys = sys; this.air = airOf(sys, this.room?.id ?? this.room); this.hum = new Hum(sys, 'bath_fan', node); this.k = 0; this.left = 0; this.auto = false; this.ran = 0; this.draft = null; this.quiet = false; this.at = node.getWorldPosition(new THREE.Vector3()).addScaledVector(DOWN, 0.25); this.tone = hs.rate ?? 0.97 + 0.06 * (Math.abs(Math.sin(this.at.x * 12.9 + this.at.z * 78.2)) % 1); },
  get on() { return this.left > 0 || this.auto; },
  /** Runs it (seconds), or stops it with 0. */
  run(seconds = TIMER) { this.left = seconds; if (seconds > 0) this.quiet = false; else { this.auto = false; this.quiet = true; } },
  update(dt) {
    const wet = this.air.wet; if (wet < END) this.quiet = false; if (!this.auto && !this.quiet && wet > START) { this.auto = true; this.ran = 0; } if (this.auto) { this.ran += dt; if (wet < END && this.ran > LEAST) this.auto = false; } if (this.left > 0) this.left -= dt;
    const on = this.on; if (on !== this.was) { this.was = on; if (on || this.k > 0.1) play(this.sys, 'relay', this.node, 0.12); } if (!on && this.k === 0) return; this.k = ease(this.k, on ? 1 : 0, dt, on ? 0.9 : 1.6); if (!on && this.k < 0.01) this.k = 0; this.air.dry(); this.air.fan = this.k;
    if (this.k > 0) this.draft ??= this.sys.fx?.draft?.({ at: this.at, dir: new THREE.Vector3(0, 1, 0), speed: 0.55, radius: 0.9, level: 0 }) ?? null; if (this.draft) this.draft.level = this.k; this.hum.set(0.62 * clamp(this.k * this.k), this.tone * (0.45 + 0.55 * this.k));
  },
  interact(kind, ev) { if (kind !== 'use' || ev.held) return false; play(this.sys, 'button_down', this.node, 0.3); this.run(this.on ? 0 : TIMER); return true; },
  prompt() { return this.on ? 'Turn off the fan' : 'Turn on the fan'; },
  dispose() { this.hum.stop(); this.draft?.dispose?.(); this.air.dry(); this.air.fan = 0; },
};
