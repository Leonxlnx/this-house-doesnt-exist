// Remote control of the TV: {"behavior":"remote"} on the root (a prop), every key is a press joint whose hs.part names it (power, mute, home,
// up, down, left, right, ok, vol_up, vol_down, ch_up, ch_down, play, c1..c4). Keys work wherever the remote lies or is held.
// In the hand the right button points it at the TV: on or off, and 1 to 4, + and - on the keyboard are its keys.
const KEYS = { Digit1: 'c1', Digit2: 'c2', Digit3: 'c3', Digit4: 'c4', Equal: 'vol_up', NumpadAdd: 'vol_up', Minus: 'vol_down', NumpadSubtract: 'vol_down', KeyM: 'mute' };
const RANGE = 12;                            // metres an infrared remote reaches in a room

export default {
  name: 'remote',
  setup(node, hs, sys) {
    this.sys = sys; this.keys = []; this.off = []; this.linked = false; this.told = false; this.p = new sys.THREE.Vector3(); this.q = new sys.THREE.Vector3();
    node.traverse((n) => { const h = sys.hs(n); if (h.joint === 'press' && h.part) this.keys.push([h.part, n]); });
    this.off.push(sys.events.on('grab', (e) => {
      if (e.node !== this.node || this.told) return; this.told = true; sys.ui?.note?.('Right button turns the TV on, keys 1 to 4 pick a channel, + and - the volume', 5);
    }));
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; },
  /** The nearest TV it can reach. */
  tv() {
    let best = null, d = RANGE; this.node.getWorldPosition(this.p);
    for (const t of this.sys.byBehavior('tv')) { const l = t.node.getWorldPosition(this.q).distanceTo(this.p); if (l < d) { d = l; best = t; } }
    return best;
  },
  send(part) { const t = this.tv(); if (t) t.key(part); },
  update() {
    const { sys } = this;
    if (!this.linked && this.keys.every(([, n]) => sys.joints.of(n))) { this.linked = true; for (const [part, n] of this.keys) this.off.push(sys.joints.of(n).on('press', () => this.send(part))); }
    if (sys.grab?.held === this.node && sys.input?.pressed) for (const code in KEYS) if (sys.input.pressed(code)) this.push(KEYS[code]);
  },
  /** The thumb presses a key: the joint moves and does the rest. */
  push(part) {
    const k = this.keys.find((x) => x[0] === part), j = k && this.linked ? this.sys.joints.of(k[1]) : null;
    if (!j) return this.send(part); j.finger(true, 0.6); this.letGo ??= []; this.letGo.push(j); if (this.letGo.length === 1) this.release = 0.09;
  },
  fixed(h) { if (this.release > 0 && (this.release -= h) <= 0) { for (const j of this.letGo) j.finger(false); this.letGo.length = 0; } },
  interact(kind, ev) { if (kind !== 'use' || ev.tool !== true || !this.tv()) return false; this.push('power'); return true; },
};
