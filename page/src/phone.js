// The phone in the hand: what a hand, an arm and a pair of legs do to the picture. Small numbers: it should look filmed, never shaken.
// Standing still it calms down and stops completely after a few seconds, so the renderer can finish the picture.
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x), turnTo = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));
/** Seconds without a step or a turn: the arm begins to come to rest, and has come to rest. */
const REST = 2.6, QUIET = 5.4;
/** The hand follows the eyes like a slightly loose spring: rad/s and damping. About 30 ms behind, a hair over the mark after a fast turn. */
const WRIST = 56, WRIST_Z = 0.84;
/** Slow wandering without a visible period: sum of sines whose periods do not fit into each other. */
const wander = (t, a, b, c) => Math.sin(t * a) * 0.5 + Math.sin(t * b + 1.7) * 0.32 + Math.sin(t * c + 4.1) * 0.18;

export class Phone {
  constructor() { this.t = 0; this.gait = 0; this.lagYaw = this.lagPitch = this.vYaw = this.vPitch = 0; this.still = 0; this.roll = 0; this.tilt = 0; this.out = { yaw: 0, pitch: 0, roll: 0, side: 0, up: 0, fwd: 0 }; }
  /** After a jump in place: the hand is where the eyes are. */
  reset(yaw, pitch) { this.lagYaw = yaw; this.lagPitch = pitch; this.vYaw = this.vPitch = this.roll = this.tilt = this.gait = 0; }

  /**
   * me: { yaw, pitch, amount (0 = tripod), speed (0..1.7 of walking), phase (steps), moving, sway (soft ground 0..1), lean, bow (radians the head goes down while the
   * body sits down or climbs), effort (0..1 pushing or climbing), seated }.
   */
  update(dt, me) {
    const o = this.out, H = me.amount; this.t += dt; const T = this.t, PI = Math.PI;
    if (me.moving) this.still = 0; else this.still += dt; const rest = clamp((this.still - REST) / (QUIET - REST), 0, 1), calm = H * (1 - rest * rest * (3 - 2 * rest));
    this.gait += ((me.seated ? 0 : me.speed) - this.gait) * (1 - Math.exp(-dt * 6)); if (this.gait < 1e-4) this.gait = 0; const a = this.gait * H, ph = me.phase * PI;
    // the hand follows the eyes
    if (H > 0) {
      let left = Math.min(dt, 0.1); while (left > 1e-6) { const h = Math.min(left, 1 / 120); left -= h; const k = WRIST * WRIST, d = 2 * WRIST_Z * WRIST; this.vYaw += (turnTo(this.lagYaw, me.yaw) * k - this.vYaw * d) * h; this.vPitch += ((me.pitch - this.lagPitch) * k - this.vPitch * d) * h; this.lagYaw += this.vYaw * h; this.lagPitch += this.vPitch * h; }
      if (Math.abs(turnTo(this.lagYaw, me.yaw)) < 2e-5 && Math.abs(this.vYaw) < 1e-3) { this.lagYaw = me.yaw; this.vYaw = 0; } if (Math.abs(this.lagPitch - me.pitch) < 2e-5 && Math.abs(this.vPitch) < 1e-3) { this.lagPitch = me.pitch; this.vPitch = 0; }
    } else { this.lagYaw = me.yaw; this.lagPitch = me.pitch; this.vYaw = this.vPitch = 0; }
    // steps: up and down twice a stride, from side to side once
    const s1 = Math.sin(ph), c2 = Math.cos(2 * ph), s2 = Math.sin(2 * ph + 0.5), sway = 1 + 1.6 * (me.sway ?? 0);
    o.side = s1 * 0.0105 * a * sway; o.up = c2 * 0.0115 * a; o.fwd = s2 * 0.004 * a;
    // breathing lifts the arm a few millimetres, about fourteen times a minute; the arm wanders, the fingers tremble a hair
    const breath = Math.sin(T * 1.47 + 0.4 * Math.sin(T * 0.31)), busy = calm * (0.5 + 0.5 * Math.min(1, this.gait + 0.3 + (me.effort ?? 0))), fine = calm * 0.00022 * (1 + 2 * (me.effort ?? 0));
    if (calm > 1e-4) { o.up += calm * (0.0021 * breath + 0.0008 * wander(T, 0.9, 1.7, 2.9)); o.side += calm * 0.0016 * wander(T + 4, 0.47, 0.93, 1.61); }
    // once the arm rests ( calm = 0 ) there is nothing to work out any more
    o.yaw = this.lagYaw + Math.sin(ph + 0.9) * 0.0026 * a * sway + (calm > 0 ? 0.0036 * busy * wander(T, 0.41, 0.97, 2.03) + fine * wander(T, 31, 43, 57) : 0);
    o.pitch = this.lagPitch + Math.cos(2 * ph + 0.6) * 0.0028 * a + calm * 0.0008 * breath + (calm > 0 ? 0.0029 * busy * wander(T + 9, 0.53, 1.13, 1.97) + fine * wander(T + 2, 37, 47, 61) : 0);
    // the wrist gives a little in a fast turn; the head goes down with the body when it bends
    const bank = H > 0 ? clamp(-this.vYaw * 0.0032, -0.011, 0.011) : 0; this.roll += (bank - this.roll) * (1 - Math.exp(-dt * 7)); if (Math.abs(this.roll) < 1e-6) this.roll = 0;
    this.tilt += ((me.bow ?? 0) - this.tilt) * (1 - Math.exp(-dt * 14)); if (Math.abs(this.tilt) < 1e-5) this.tilt = 0; o.pitch = clamp(o.pitch - this.tilt, -1.54, 1.54);
    o.roll = s1 * 0.0024 * a * sway + (calm > 0 ? 0.0017 * busy * wander(T + 23, 0.37, 0.83, 1.79) : 0) + this.roll - (me.lean ?? 0) * 0.32;
    return o;
  }
  /** True when the picture stands still and the renderer may refine it. */
  get quiet() { return this.still > QUIET; }
}
