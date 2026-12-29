// Roll-out trays behind cupboard doors (pantry_tall): {"behavior":"pantry_trays","edge":0.0455,"rest":0.026,"door":0.02} on the cabinet.
// Jointed parts never touch each other in the physics, so this file does it: a door that closes on a tray pushes it in and follows it home,
// a tray that is pulled out against a half open door pushes the door open.
// Parts: door_l, door_r (hinges, 0 = closed), tray_* (slides, 0 = in).
// edge: from the hinge line to the edge of a tray, rest: from the inside of the closed door back to the tray, door: thickness. Metres.
const IN = 0.004;             // a tray that is less far out counts as in, metres
const PUSH = 0.5;             // trays are pulled out and pushed in with this speed, m/s: faster, and the cans that stand on cans stay behind and fall
const FOLLOW = 85;            // the door goes after them, degrees per second
const AHEAD = 14;             // degrees before the touch at which a swinging door already sends the trays home (the hand that closes it does)
const DEG = 180 / Math.PI;

export default {
  name: 'pantry_trays',
  setup(node, hs, sys) {
    this.edge = hs.edge ?? 0.0455; this.gap = hs.rest ?? 0.026; this.thick = hs.door ?? 0.02;
    this.sys = sys; this.doors = []; this.trays = []; this.shutting = new Set(); this.going = new Set(); this.parts = []; this.tries = 0;
    node.traverse((n) => { const part = sys.hs(n).part; if (/^(door|tray)_/.test(part ?? '')) this.parts.push([n, part.startsWith('door_') ? this.doors : this.trays]); });
  },
  /** The joints may be built after the behaviours: looked up on the first steps. */
  wire() { this.tries++; this.parts = this.parts.filter(([n, list]) => { const j = this.sys.joints.of(n); if (j) list.push(j); return !j; }); },
  /** Smallest angle a door can have while a tray is `out` metres out: its inside just touches the front corner of the tray. */
  touch(out) {
    const y = out - this.gap - this.thick; if (out <= this.gap) return 0;
    return (Math.atan2(y, this.edge) + Math.asin(Math.min(1, this.thick / Math.hypot(this.edge, y)))) * DEG;
  },
  pushIn() { for (const t of this.trays) if (t.value > IN && !t.hand && !this.going.has(t)) { this.going.add(t); t.target(0, { speed: PUSH }); } },
  /** A click on a tray: calmly out, calmly in. */
  interact(kind, ev) {
    if (kind !== 'use' || ev.held || !/^tray_/.test(ev.part ?? '')) return false; const t = this.trays.find((x) => this.sys.hs(x.node).part === ev.part); if (!t || t.locked) return false;
    this.going.delete(t); t.target(t.value > t.max * 0.5 ? 0 : t.max, { speed: PUSH }); return true;
  },
  fixed(dt) {
    if (this.parts.length && this.tries < 240) this.wire();
    let far = 0, pulled = false; const h = dt || 1 / 60;          // both are looked at where they will be at the end of this step: a door moves 12 mm at its edge in one
    for (const t of this.trays) { const v = t.value, on = v + Math.max(0, t.velocity) * h; if (on > far) far = on; if (t.hand || (v > IN && t.velocity > 0.02)) { pulled = true; this.going.delete(t); } else if (v <= IN) this.going.delete(t); }
    if (far <= this.gap) { if (this.shutting.size) { for (const d of this.shutting) d.target(0); this.shutting.clear(); } return; }
    const stop = this.touch(far) + 0.4;
    for (const d of this.doors) {
      if (d.hand || pulled) this.shutting.delete(d);
      const v = d.value, next = v + Math.min(0, d.velocity) * h, max = Math.min(stop, d.max);
      if (!pulled && !this.shutting.has(d) && d.velocity < -4 && v < stop + AHEAD) { this.pushIn(); if (!d.hand && next <= max + 0.5) this.shutting.add(d); }
      if (this.shutting.has(d)) { this.pushIn(); d.set(Math.max(max, v - FOLLOW * h)); }
      else if (next < max) { if (!pulled) this.pushIn(); d.set(max); }
    }
  },
};
