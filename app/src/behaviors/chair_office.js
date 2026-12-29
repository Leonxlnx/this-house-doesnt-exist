// Desk chair on castors, {"behavior":"chair_office"}: one body that rolls and spins by physics (hs casters, player_seat.js). Here is what one sees of it:
//   star     the five feet stay as they are while the seat turns, and are dragged along only when the chair rolls fast or lies on its side
//   castor   every wheel swings behind the way it rolls, 22 mm of trail, each a little later than its neighbor
//   lever    pulled: the gas spring gives way under a person and comes up without one. Seat, arms and back move with their boxes, 9.5 cm
const TRAIL = 0.022, SINK = 0.085, RISE = 0.11, TAU = Math.PI * 2;
/** Angle around the vertical axis. Euler angles would fold everything beyond a quarter turn. */
const turned = (n) => 2 * Math.atan2(n.quaternion.y, n.quaternion.w);
const near = (a) => Math.atan2(Math.sin(a), Math.cos(a));

export default {
  name: 'chair_office',
  setup(node, hs, sys) {
    this.sys = sys; this.node = node; this.star = this.upper = this.lever = null; this.wheels = []; this.off = []; this.q = new sys.THREE.Quaternion(); this.v = new sys.THREE.Vector3(); this.h = this.v0 = 0; this.boxes = null; this.yaw = null; this.hiss = null;
    node.traverse((n) => { const p = n === node ? null : sys.hs(n)?.part; if (p === 'star') this.star = n; else if (p === 'castor') this.wheels.push(n); else if (p === 'upper') { this.upper = n; const u = sys.hs(n); this.lo = u.min ?? -0.05; this.hi = u.max ?? 0.045; } else if (p === 'lever') this.leverNode = n; });
    this.turn = this.wheels.map((w) => turned(w)); this.own = this.star ? turned(this.star) : 0; this.y0 = this.upper?.position.y ?? 0;
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; this.hiss?.stop?.(0.1); this.hiss = null; },
  get rec() { return this.sys.physics?.recOf?.(this.node) ?? null; },
  /** The person who sits on this very chair. */
  get sitting() { const s = this.sys.player?.seats?.now; return !!s && !!s.rec && s.rec.node === this.node; },
  /** Boxes above the column: they go up and down with the seat. */
  find() { const r = this.rec; if (!r?.colliders?.length) return; this.boxes = []; for (const c of r.colliders) { const t = c.translationWrtParent?.(); if (t && t.y > 0.36) this.boxes.push([c, { x: t.x, y: t.y, z: t.z }]); } },
  /** Height of the seat, metres from the middle position. */
  put(h) { this.h = h; if (this.upper) this.upper.position.y = this.y0 + h; if (this.boxes) for (const [c, t] of this.boxes) c.setTranslationWrtParent({ x: t.x, y: t.y + h, z: t.z }); },
  height(dt) {
    if (!this.lever && this.leverNode) this.lever = this.sys.joints?.of?.(this.leverNode) ?? null; const open = !!this.lever && this.lever.value > 4 && !!this.upper, sit = open && this.sitting, body = this.sys.physics?.body?.(this.node); let want = 0;
    if (open) want = sit ? (this.h > this.lo + 1e-4 ? -SINK : 0) : this.h < this.hi - 1e-4 ? RISE : 0; this.v0 += (want - this.v0) * (1 - Math.exp(-dt * 12)); if (!open) this.v0 = 0;
    if (Math.abs(this.v0) > 1e-3) { if (!this.boxes) this.find(); this.put(Math.min(this.hi, Math.max(this.lo, this.h + this.v0 * dt))); body?.wakeUp?.(); this.hiss ??= this.sys.audio?.loop?.('rub_breath', { at: this.node, gain: 0.2, rate: 0.7 }) ?? null; if (this.hiss) this.hiss.gain = Math.min(0.24, Math.abs(this.v0) * 2.4); }
    else if (this.hiss) { this.hiss.stop?.(0.12); this.hiss = null; this.sys.audio?.play?.('button_up', { at: this.node, gain: 0.12, rate: 1.4 }); }
  },
  update(dt) {
    this.height(dt); const b = this.sys.physics?.body?.(this.node); if (!b || !this.star) return; const w = b.angvel?.(), lv = b.linvel?.(); if (!w || !lv) return; const speed = Math.hypot(lv.x, lv.z), spin = Math.abs(w.y);
    if (this.yaw !== null && speed < 0.004 && spin < 0.004) return;                                                  // it stands still: nothing to do
    this.node.getWorldQuaternion(this.q); this.v.set(0, 1, 0).applyQuaternion(this.q); const up = this.v.y; this.v.set(0, 0, 1).applyQuaternion(this.q); const yaw = Math.atan2(this.v.x, this.v.z); if (this.yaw === null) { this.yaw = yaw; return; } const d = near(yaw - this.yaw); this.yaw = yaw;
    if (up > 0.9) this.own = (this.own - d * (1 - Math.min(1, speed * 0.10))) % TAU; this.star.rotation.set(0, this.own, 0);                                   // the bearing drags a little
    if (speed < 0.01 || up < 0.9) return; const way = Math.atan2(lv.x, lv.z);
    for (let i = 0; i < this.wheels.length; i++) { const e = near(way - yaw - this.own - this.turn[i]), k = 1 - Math.exp((-speed * dt) / (TRAIL * (1 + 0.22 * i))); this.turn[i] += e * k + (Math.abs(e) > 3 ? 0.02 * (i - 2) : 0); this.wheels[i].rotation.set(0, this.turn[i], 0); }        // exactly backwards: something has to tip it over, every wheel to another side
  },
  prompt(ev) { return !ev?.held && ev?.part === 'lever' ? (this.sitting ? 'Lower seat' : 'Raise seat') : null; },
};
