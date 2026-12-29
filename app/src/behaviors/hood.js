// Range hood: a fan with three speeds that draws steam and smoke up, and two spots over the range.
import { Hum, THREE, Wires, ease, partsOf, tap } from './kitchen_util.js';

const SPEEDS = [0, 0.28, 0.55, 0.95], WORDS = ['off', 'low', 'medium', 'high'];

export default {
  name: 'hood',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); this.level = 0; this.wind = 0; this.air = null; this.group = hs.group ?? 'hood_l'; this.hum = new Hum(sys, 'hood_fan', node);
    const a = hs.air ?? [0, -0.25, 0]; this.at = sys.axes.toThree([a[0], a[1], a[2] - 0.12]);                    // just under the filters, three axes
    this.wires.on(this.parts.get('btn_fan'), 'press', () => { this.level = (this.level + 1) % 4; }); this.wires.on(this.parts.get('btn_light'), 'press', () => sys.lights?.group?.(this.group)?.toggle?.());
  },
  update(dt) {
    this.wires.link(); const goal = SPEEDS[this.level]; if (!goal && this.wind < 0.004) { if (this.wind) { this.wind = 0; this.hum.set(0); if (this.air) this.air.level = 0; } return; }
    this.wind = ease(this.wind, goal, dt, goal > this.wind ? 0.9 : 1.7); const f = this.wind / 0.95; this.hum.set(0.05 + 0.42 * f, 0.62 + 0.42 * f);
    this.air ??= this.sys.fx?.draft?.({ at: this.node.localToWorld(this.at.clone()), dir: new THREE.Vector3(0, 1, 0), speed: 0.75, radius: 0.55, level: 0 }) ?? null; if (this.air) this.air.level = f;
  },
  /** The buttons sit on the underside, 1.75 m up: standing one cannot see them. Whoever clicks on the hood itself feels for the fan under the edge. */
  interact(kind, ev) { return kind === 'use' && !ev.held && !ev.tool && !ev.part && tap(this.sys, this.wires.joint(this.parts.get('btn_fan'))); },
  prompt(ev) {
    if (ev.held) return null; if (!ev.part || ev.part === 'btn_fan') return this.level === 3 ? 'Switch off fan' : this.level ? `Fan to ${WORDS[this.level + 1]}` : 'Switch on fan'; if (ev.part === 'btn_light') return this.sys.lights?.group?.(this.group)?.on ? 'Switch off hood light' : 'Switch on hood light'; return null;
  },
  dispose() { this.wires.dispose(); this.hum.stop(); this.air?.dispose?.(); },
};
