// Reading lamp (blender/assets/study/lamp_reading.py): turn switch, height, swing arm and shade are joints that stay where the hand leaves them.
// {"behavior":"lamp_study","group":"<light group>"} on the root. The group carries the soft glow; the pool of light under the shade is a small
// spot on the node "beam", so it moves with the arm. A click on the lamp works the switch, holding the button carries it.
// Its cord (kitchen/appliance_cord on the wall behind the chair) can be pulled out: then the lamp is dark whatever the switch says, and comes back with the plug.
import { powered } from './appliance_util.js';
const KEY_SPEED = 700;                       // degrees per second, a flick of the fingers

export default {
  name: 'lamp_study',
  setup(node, hs, sys) {
    this.sys = sys; this.node = node; this.id = hs.group ?? null; this.parts = {}; this.key = null; this.moving = false; this.off = []; this.spot = null; this.live = true; this.look = 0;
    node.traverse((n) => { const p = n === node ? null : sys.hs(n)?.part; if (p) this.parts[p] = n; });
    const b = this.parts.beam; if (b) this.spot = sys.lights?.small?.(b, { type: 'spot', watts: sys.hs(b).watts ?? 9, kelvin: 2700, angle: 52, blend: 0.75, dir: [0, 0, -1], range: 4, group: this.id }) ?? null;
    if (this.id) this.off.push(sys.events.on('light', (e) => { if (e.id === this.id) this.follow(e.level > 0); }));
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; this.spot?.remove?.(); this.spot = null; },
  get group() { return this.sys.lights.group(this.id); },
  update(dt = 0) {
    if (this.id && (this.look -= dt) <= 0) { this.look = 0.25; const l = powered(this.sys, this.node); if (l !== this.live) { this.live = l; if (this.key) this.group.set(l && this.key.open01 > 0.5 ? 1 : 0); else if (!l) this.group.set(0); } else if (!l && this.group.on === true) this.group.set(0); }
    if (this.key || !this.parts.switch || !this.id) return; const j = this.sys.joints.of(this.parts.switch); if (!j) return;
    this.key = j; this.follow(this.group.on === true);
    this.off.push(j.on('change', () => { if (this.moving || !this.live) return; const on = j.open01 > 0.5; if (on !== (this.group.on === true)) this.group.set(on ? 1 : 0); }));
  },
  /** The light changed elsewhere (wall switch, evening): the key shows it, without switching again. */
  follow(on) { const j = this.key; if (!j || !this.live || j.open01 > 0.5 === on) return; this.moving = true; j.set(on ? j.max : j.min); this.moving = false; },
  interact(kind, ev) {
    const p = ev?.part; if (kind !== 'use' || !this.id || ev.held || p === 'switch' || p === 'arm' || p === 'head' || p === 'riser') return false;
    if (this.key) this.key.target(this.key.open01 > 0.5 ? this.key.min : this.key.max, { speed: KEY_SPEED }); else if (this.live) this.group.toggle(); return true;
  },
  prompt(ev) { if (!this.id || ev?.held) return null; const p = ev?.part; if (p === 'arm') return 'Swing the arm'; if (p === 'head') return 'Tilt the shade'; if (p === 'riser') return 'Raise or lower the lamp'; return (this.live || !this.key ? this.group.on === true : this.key.open01 > 0.5) ? 'Turn off lamp' : 'Turn on lamp'; },
};
