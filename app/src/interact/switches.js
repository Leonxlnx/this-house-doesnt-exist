// Light switches: a toggle, button or dimmer with "light": "<group>" in its hs metadata drives that light group.
// Two switches for one group work like in a real hallway: either one changes the light.
export class Switches {
  constructor(sys) {
    this.sys = sys; this.groups = new Map(); this.rooms = new Map(); this.quiet = false;
    sys.events?.on('light', ({ id, level }) => this.follow(id, level));
  }
  /** In small pieces: a generator. */
  *addSteps(room) {
    const list = this.sys.physics?.list; if (!list) return;
    const mine = list.filter((j) => j.room === room && typeof j.hs.light === 'string'), offs = []; this.rooms.set(room, offs);
    for (const j of mine) { offs.push(this.wire(j, j.hs.light)); yield; if (this.rooms.get(room) !== offs) return; }
    for (const j of mine) { const g = this.sys.lights.group(j.hs.light); this.follow(j.hs.light, g.on === true ? g.goal ?? g.level ?? 1 : 0); yield; if (this.rooms.get(room) !== offs) return; }
  }
  removeRoom(room) { for (const off of this.rooms.get(room) ?? []) off(); this.rooms.delete(room); }

  wire(j, id) {
    const g = this.sys.lights.group(id), offs = []; let all = this.groups.get(id); if (!all) this.groups.set(id, (all = new Set())); all.add(j);
    const run = (fn) => () => { if (this.quiet) return; this.quiet = true; try { fn(); } finally { this.quiet = false; } };
    const flip = (on) => run(() => { if (all.size > 1) g.toggle(); else g.set(on ? 1 : 0); });
    if (j.kind === 'press') offs.push(j.on('press', run(() => g.toggle())));
    else if (j.kind === 'toggle') offs.push(j.on('open', flip(true)), j.on('close', flip(false)));
    else offs.push(j.on('change', run(() => g.set(j.turned, 0.05))));
    return () => { for (const f of offs) f(); all.delete(j); };
  }

  /** The light was changed by something else: a single switch or dimmer shows the truth. */
  follow(id, level) {
    const all = this.groups.get(id); if (this.quiet || all?.size !== 1) return;
    const [j] = all, home = j.home / j.unit; if (j.kind === 'press' || (j.kind === 'toggle' && (j.goal === j.hi) === level > 0)) return;
    this.quiet = true; try { j.set(j.kind !== 'toggle' ? home + (j.farValue - home) * level : (level > 0 ? j.hi : j.lo) / j.unit); } finally { this.quiet = false; }
  }
}
