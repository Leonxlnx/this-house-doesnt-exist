// The family car (blender/assets/outside/car_suv.py): {"behavior":"car"} on its root, everything else by hs.part. The joints move by themselves; here is what a car does with them.
//   doors, tailgate, hood     sounds, reading light while a door is open. The hood opens only after its release under the dashboard was pressed.
//   key ("car keys" in the hand)   click on the car, or E with nothing in front of you within 30 m: locks and unlocks, chirps, flashes, folds the mirrors.
//   without the key           horn, hazard lights, headlights, brake light, windows, gear selector locked. With the key in or beside the car the start button works.
//   driving                   car_drive.js, from the moment somebody sits behind the wheel (?no=drive: the parking brake stays on, as before)
import { THREE, minutes, tone } from './life_common.js';
import { clamp, parts, play } from './garage_util.js';
import { Drive, drives } from './car_drive.js';
import { LOOP, centreAt, metresAt } from '../world/town_ground.js';

const DOORS = ['fl', 'fr', 'rl', 'rr'], LAMPS = ['low', 'drl', 'tail', 'brake', 'rev', 'turn_l', 'turn_r', 'dome'], GEAR = ['P', 'R', 'N', 'D', 'S'], STATION = [['Brook 91.3', 'tv_coast'], ['Ashby AM 1340', 'tv_weather'], ['The Ballpark', 'tv_match']];
const WHEEL = 28 / 300, MIRROR = 75, FAR = 30, NEAR = 2.4, MILES = 61238;                      // front wheels per degree of the steering wheel; reach of the remote and of the key in the cabin, metres; the sticker on the glass says 61,500
const WINDOW = [['win_fl', 'fl'], ['win_fr', 'fr'], ['win_frb', 'fr'], ['win_rl', 'rl'], ['win_rr', 'rr']], WIPE = [0, 0, 4.2, 1.35, 0.85];         // seconds from one sweep to the next
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _p = new THREE.Quaternion(), _q = new THREE.Quaternion();

const BEAM = { type: 'spot', watts: 1700, kelvin: 5400, range: 52, angle: 36, blend: 0.85, dir: [0, -1, -0.15], level: 0 };            // on the road: both lamps as one
const REACH = { x: 0.8, y: 0.8, z: 0.8 };          // around a part of the tailgate, metres
export default {
  name: 'car',
  setup(node, hs, sys) {
    this.sys = sys; this.node = node; this.p = parts(sys, node); this.j = null; this.off = []; this.lamp = {}; this.level = {}; this.want = {}; this.locked = false; this.run = false; this.hazard = false; this.stalk = 0; this.beam = 0; this.wiper = 0; this.gear = 0; this.tank = 0.62;
    this.flash = 0; this.phase = 0; this.lit = false; this.domeT = 0; this.domeOn = false; this.open = 0; this.gas = 0; this.rpm = 0; this.engine = null; this.radio = false; this.station = 0; this.voice = null; this.key = null; this.sweep = -1; this.pause = 0; this.horn = false; this.hornT = 0; this.look = 0; this.crank = 0; this.lone = 0; this.brakeT = 0;
    for (const k of LAMPS) { this.lamp[k] = sys.lights?.group?.('car_suv_' + k) ?? null; this.level[k] = -1; this.want[k] = 0; this.lamp[k]?.set?.(0, 0, 'user'); this.level[k] = 0; }               // "user": the evening does not switch them on
    this.blades = ['wiper_l', 'wiper_r'].map((n) => { const x = this.p.get(n), t = x ? sys.hs(x).table : null; return x && t?.length > 1 ? { node: x, q0: x.quaternion.clone(), table: t } : null; }).filter(Boolean);
    this.spot = this.glow = null; this.screen = this.dial = null; this.shown = ''; this.drive = null; if (drives(sys)) try { this.drive = new Drive(this); } catch (e) { sys.report?.('car: drive', e); }
  },
  dispose() { this.drive?.dispose(); this.drive = null; for (const f of this.off) f?.(); this.off.length = 0; this.engine?.stop?.(); this.voice?.stop?.(); this.spot?.remove?.(); this.glow?.remove?.(); this.engine = this.voice = this.spot = this.glow = null; for (const k of LAMPS) this.lamp[k]?.set?.(0, 0, 'user'); },
  at(n) { return this.drive?.anchor(n) ?? this.p.get(n) ?? this.node; },
  /** The car is drawn as one piece now (car_drive.js): lamps and loudspeakers go along with it. */
  again() { this.glow?.remove?.(); this.spot?.remove?.(); this.glow = this.spot = null; if (this.engine) { this.engine.stop?.(0.1); this.engine = null; } this.shown = null; if (this.j) this.tune(); },
  joint(n) { const x = this.p.get(n); return x ? this.sys.joints?.of?.(x) ?? null : null; },

  /** Once, as soon as physics has the joints. */
  link() {
    if (this.j) return true; if (!this.joint('door_fl')) return false; const j = (this.j = {}); for (const n of this.p.keys()) j[n] = this.joint(n); const on = (n, ev, f) => { const o = j[n]?.on(ev, f); if (o) this.off.push(o); }, { sys } = this;
    for (const d of DOORS) {
      on('door_' + d, 'open', () => { play(sys, 'car_door_open', this.at('door_' + d), 0.8); this.count(); }); on('door_' + d, 'close', (e) => { play(sys, 'car_door_close', this.at('door_' + d), clamp(0.45 + (e?.speed ?? 0.5) * 0.35, 0.4, 1), d[0] === 'r' ? 1.06 : 1); this.count(); });
      on('handle_in_' + d, 'change', (v) => { const o = j['door_' + d]; if (v > 18 && o?.locked) { o.unlock(); play(sys, 'car_locks', this.at('door_' + d), 0.6); } });          // from inside a car door always opens
    }
    on('tailgate', 'change', () => this.space(j.tailgate)); on('tailgate', 'open', () => { play(sys, 'car_door_open', this.at('tailgate'), 0.7, 0.86); this.count(); }); on('tailgate', 'close', () => { play(sys, 'car_door_close', this.at('tailgate'), 0.85, 0.82); this.count(); });
    j.hood?.lock('The release is under the dashboard'); on('hood_release', 'press', () => { const h = j.hood; if (!h || !h.locked) return; h.unlock(); play(sys, 'car_locks', this.at('hood'), 0.7, 0.8); h.target(4, { speed: 60, hold: true }); });   // it stands on its safety catch until a hand lifts it
    on('hood', 'close', () => { play(sys, 'car_door_close', this.at('hood'), 0.75, 1.2); j.hood.lock('The release is under the dashboard'); });
    for (const n of ['fuel_door', 'glovebox', 'armrest']) { on(n, 'open', () => play(sys, 'button_up', this.at(n), 0.5, 0.8)); on(n, 'close', () => play(sys, 'button_down', this.at(n), 0.6, 0.7)); }
    on('horn', 'press', () => { this.horn = true; this.hornT = 0; }); on('horn', 'release', () => { this.horn = false; });
    on('hazard', 'press', () => { this.hazard = !this.hazard; this.phase = 0; play(sys, 'relay', this.at('hazard'), 0.35); }); on('start', 'press', () => this.press()); on('remote', 'press', () => this.drive?.remote());
    on('pedal_brake', 'press', () => { this.want.brake = 1; }); on('pedal_brake', 'release', () => { this.want.brake = 0; });
    on('dome', 'press', () => { this.domeOn = !this.domeOn; play(sys, 'button_down', this.at('dome'), 0.3, 1.3); });
    on('turn_signal', 'detent', (e) => { this.stalk = Math.sign(Math.round(e?.value ?? 0)); this.phase = 0; }); on('headlights', 'detent', (e) => { this.beam = Math.round((e?.value ?? 0) / 35); }); on('wiper', 'detent', (e) => { this.wiper = Math.round((e?.value ?? 0) / 7); this.pause = 0; });
    on('shifter', 'detent', (e) => { const g = clamp(Math.round(((e?.value ?? -14) + 14) / 7), 0, 4); if (!this.drive && g !== this.gear && g && this.run) this.note('The parking brake is on'); if (!this.drive?.on) this.gear = g; }); j.shifter?.lock('The selector is locked');
    on('steering_wheel', 'change', (v) => { const a = clamp(v * WHEEL, -33, 33); j.wheel_fl?.set(a); j.wheel_fr?.set(a); });
    for (const [s, g] of WINDOW) { const w = () => j['glass_' + g], hum = (o) => { const t = w(); if (!t) return; t.target(o ? 90 : 0, { speed: 5, force: 60 }); play(sys, 'relay', this.at('glass_' + g), 0.25, 0.7); }; on(s, 'open', () => hum(true)); on(s, 'close', () => hum(false)); }
    this.dial = this.p.get('cluster') ? sys.screen?.(this.p.get('cluster'), 500, 132, (c) => this.cluster(c), { hz: 12, strength: 0.5 }) ?? null : null; this.screen = this.p.get('screen') ? sys.screen?.(this.p.get('screen'), 640, 360, (c) => this.middle(c), { hz: 4, strength: 0.5 }) ?? null : null; this.count(); this.open || (this.domeT = 0); return true;
  },
  note(t) { this.sys.ui?.note?.(t, 2.4); },
  /** What stands behind the car (the closed garage door), or hangs above it: the tailgate stops a hand short of it, as a real one does. On its way down it gets its whole room back. */
  space(g) {
    const top = g.max * g.unit; if (!(g.v > 0)) { g.hi = top; return; } if (g.hi < top || !g.rec) return; const phys = this.sys.physics;
    let hit = null; for (const x of g.rec.colliders) {
      if (hit) break; if (!x.isValid() || x.isSensor()) continue; phys.world.collidersWithAabbIntersectingAabb(x.translation(), REACH, (y) => {
        const o = phys.recs.get(y.handle); if (o?.kind !== 'static' || y.isSensor()) return true; for (let n = o.node; n; n = n.parent) if (n === this.node) return true;
        if (!x.contactCollider(y, 0.06)) return true; hit = o; return false;
      });
    }
    if (!hit) return; g.motor = null; g.v = 0; g.hi = g.q; if (this.sys.hs(hit.node).behavior === 'garage_door') this.note('The garage door is in the way');
  },
  count() { let n = 0; for (const d of DOORS) if ((this.j['door_' + d]?.open01 ?? 0) > 0.01) n++; if ((this.j.tailgate?.open01 ?? 0) > 0.01) n++; if (this.open && !n) this.domeT = this.run ? 1.5 : 9; this.open = n; },

  // ---------------------------------------------------------------- key, locks, start
  isKey(n) { return !!n && String(this.sys.hs?.(n)?.name ?? '').toLowerCase() === 'car keys'; },
  /** The key counts when it is in the hand or lies in the car or beside it. */
  keyNear() {
    const { sys } = this; if (this.isKey(sys.grab?.held)) this.key = sys.grab.held; if (!this.key?.parent) { this.key = null; sys.scene?.traverse?.((n) => { if (!this.key && this.isKey(n)) this.key = n; }); } if (!this.key) return false;
    this.key.getWorldPosition(_a); this.at('eye_dome').getWorldPosition(_b); return _a.distanceTo(_b) < NEAR;
  },
  away() { this.at('eye_dome').getWorldPosition(_a); return _a.distanceTo(this.sys.camera.position); },
  lock(on) {
    const { sys, j } = this; this.locked = on; if (on && this.run) this.stop(); for (const d of DOORS) { const o = j['door_' + d]; if (!o) continue; if (on && o.open01 < 0.01) o.lock('Locked'); else o.unlock(); } for (const n of ['tailgate', 'fuel_door']) { const o = j[n]; if (on && o && o.open01 < 0.01) o.lock('Locked'); else o?.unlock(); }
    play(sys, on ? 'car_lock' : 'car_unlock', this.at('horn_at'), 0.9); this.flash = on ? 1 : 2; this.phase = 0; for (const s of 'lr') j['mirror_' + s]?.target(on ? 0 : MIRROR, { speed: 48, force: 40 }); this.domeT = on ? 0 : 14; if (on) this.domeOn = false;
    if (on && this.open) this.note('A door is still open');
  },
  press() {
    play(this.sys, 'button_down', this.at('start'), 0.5); if (this.run) { this.stop(); return; } if (!this.keyNear()) { this.note('The key is not in the car'); for (const f of [880, 740]) tone(this.sys, { at: this.at('radio_at'), freq: f, partials: [1, 0.2], db: 52, gain: 0.4, attack: 0.004, hold: 0.12, decay: 0.2 }); return; }
    this.j.pedal_brake?.target(1); this.brakeT = 1.3; this.crank = 0.75; play(this.sys, 'relay', this.at('motor_at'), 0.6);                      // the foot goes to the brake first
  },
  start() { this.run = true; this.lone = 0; this.rpm = 1500; this.engine ??= this.sys.audio?.loop?.('car_engine', { at: this.at('motor_at'), gain: 0 }) ?? null; this.j.shifter?.unlock(); for (const s of 'lr') this.j['mirror_' + s]?.target(MIRROR, { speed: 48, force: 40 }); this.tune(); },
  stop() { this.run = false; this.gas = 0; this.crank = 0; this.engine?.stop?.(0.35); this.engine = null; this.gear = 0; this.j.shifter?.target(-14); this.j.shifter?.lock('The selector is locked'); this.domeT = Math.max(this.domeT, 12); this.tune(); },
  /** What the loudspeakers play: only with the engine on. */
  tune() { const s = this.run && this.radio ? STATION[this.station][1] : ''; if (s === this.shown) return; this.shown = s; this.voice?.stop?.(); this.voice = s ? this.sys.audio?.loop?.(s, { at: this.at('radio_at'), gain: 0.35 }) ?? null : null; },

  // ---------------------------------------------------------------- every picture
  update(dt = 0) {
    if (!this.link()) return; const { sys, j, want } = this, inp = sys.input, dome = (this.open > 0 && !this.lockedDark()) || this.domeOn || this.domeT > 0;
    if (inp?.pressed?.('KeyE') && this.isKey(sys.grab?.held) && !sys.interact?.aim?.target && this.away() < FAR) this.lock(!this.locked);          // the key on the ring: it chirps from the kitchen too
    if (this.crank > 0 && (this.crank -= dt) <= 0) this.start(); if (this.brakeT > 0 && (this.brakeT -= dt) <= 0) j.pedal_brake?.target(0);
    this.domeT = Math.max(0, this.domeT - dt); want.dome = dome ? 1 : 0; want.low = this.beam === 2 ? 1 : 0; want.drl = this.run || this.beam ? 1 : 0; want.tail = this.beam ? 1 : 0; want.rev = this.run && this.gear === 1 ? 1 : 0;
    // signals: 90 blinks a minute; a flash of the remote takes 0.3 s
    const wait = this.flash > 0 ? 0.3 : 0.333, busy = this.flash > 0 || this.hazard || (this.run && this.stalk !== 0); if (busy) { this.phase += dt; const k = Math.floor(this.phase / wait), on = k % 2 === 0; if (this.flash > 0 && k >= this.flash * 2) { this.flash = 0; this.phase = 0; } if (on !== this.lit) { this.lit = on; if (!this.flash && this.open >= 0) play(sys, on ? 'knob_tick' : 'button_up', this.at('cluster'), 0.22, on ? 1.25 : 1.1); } } else this.lit = false;
    const all = this.flash > 0 || this.hazard; want.turn_l = busy && this.lit && (all || this.stalk > 0) ? 1 : 0; want.turn_r = busy && this.lit && (all || this.stalk < 0) ? 1 : 0;
    for (const k of LAMPS) if (want[k] !== this.level[k]) { this.level[k] = want[k]; this.lamp[k]?.set?.(want[k], k === 'dome' ? (want[k] ? 0.25 : 1.4) : 0.05, 'user'); }
    if (want.dome && !this.glow) this.glow = this.p.get('eye_dome') ? sys.lights?.small?.(this.at('eye_dome'), { type: 'point', watts: 3.5, kelvin: 4300, range: 2.4, level: 0 }) ?? null : null; this.glow?.set?.(want.dome);
    if (want.low && !this.spot) this.spot = this.p.get('eye_head') ? sys.lights?.small?.(this.at('eye_head'), this.drive?.shown ? BEAM : { type: 'spot', watts: 42, kelvin: 5400, range: 11, angle: 42, blend: 0.75, dir: [0, -1, -0.07], level: 0 }) ?? null : null; this.spot?.set?.(want.low);
    if (this.horn && (this.hornT -= dt) <= 0) { this.hornT = 0.24; for (const f of [415, 500]) tone(sys, { at: this.at('horn_at'), freq: f, partials: [1, 0.8, 0.7, 0.5, 0.4, 0.3, 0.2], db: 84, gain: 0.5, attack: 0.008, hold: 0.24, decay: 0.05 }); }
    if (this.run) this.motor(dt); this.wipe(dt); this.drive?.update(dt);
  },
  /** Locked with a door open it would drain the battery: after a while it goes dark. */
  lockedDark() { return this.locked && this.domeT <= 0; },
  motor(dt) {
    this.engine ??= this.sys.audio?.loop?.('car_engine', { at: this.at('motor_at'), gain: 0 }) ?? null; if (this.drive?.on) this.drive.motor(dt); else { const foot = this.j.pedal_gas?.isPressed ? 1 : 0; this.gas += (foot - this.gas) * Math.min(1, dt * (foot ? 3.2 : 1.6)); const goal = 720 + 3100 * this.gas; this.rpm += (goal - this.rpm) * Math.min(1, dt * 4); }
    if (this.engine) { this.engine.gain = (0.34 + 0.5 * this.gas) * (this.drive?.quiet ?? 1); this.engine.rate = clamp(this.rpm / 760, 0.7, 5.6) ** 0.72; }
    if ((this.look -= dt) > 0) return; this.look = 0.5; if (this.away() > 14) this.lone += 0.5; else this.lone = 0; if (this.lone > 45) this.stop();                                                    // like every car with a start button it stops when nobody comes back
  },
  /** From the foot of the glass up and back in 1.25 s; ends every sweep it began, also when the engine is off by then. */
  wipe(dt) {
    if (!this.blades.length) return; if (this.sweep < 0) { if (!this.run || this.wiper < 1) return; if ((this.pause -= dt) > 0) return; this.sweep = 0; play(this.sys, 'relay', this.blades[0].node, 0.2, 0.8); }
    this.sweep += dt / (this.wiper === 3 ? 0.8 : 1.25); const t = Math.min(1, this.sweep), s = 0.5 - 0.5 * Math.cos(2 * Math.PI * t);
    for (const b of this.blades) { const n = b.table.length - 1, i = Math.min(n - 1, Math.floor(s * n)), f = s * n - i, u = b.table[i], v = b.table[i + 1]; _p.set(u[0], u[1], u[2], u[3]); _q.set(v[0], v[1], v[2], v[3]); _p.slerp(_q, f); b.node.quaternion.copy(b.q0).multiply(_p); }
    if (t >= 1) { this.sweep = -1; this.pause = Math.max(0, WIPE[this.wiper + 1] - 1.25); }
  },

  // ---------------------------------------------------------------- what stands on the screens
  clock() { const m = minutes(this.sys), q = Math.floor(m / 60) % 12 || 12; return `${q}:${String(m % 60).padStart(2, '0')}`; },
  cluster(c) {
    c.fillStyle = '#000'; c.fillRect(0, 0, 500, 132); if (!this.run && !this.hazard && !(this.open > 0 && this.domeT + this.open > 0)) return; c.textBaseline = 'middle'; const T = (s, x, y, f, k, al = 'center') => { c.font = f; c.fillStyle = k; c.textAlign = al; c.fillText(s, x, y); }, d = this.drive, mph = Math.min(140, Math.abs(d?.v?.u ?? 0) * 2.237);
    if (this.run) for (const [x, v, max, big, small, red, unit] of [[92, Math.max(0, this.rpm / 1000), 8, 1, 0.5, 6.3, 'x1000'], [408, mph, 140, 20, 10, 999, 'mph']]) {
      const A = (q) => Math.PI * (0.80 + (1.4 * q) / max), line = (a, r0, r1, w, k) => { c.strokeStyle = k; c.lineWidth = w; c.beginPath(); c.moveTo(x + Math.cos(a) * r0, 74 + Math.sin(a) * r0); c.lineTo(x + Math.cos(a) * r1, 74 + Math.sin(a) * r1); c.stroke(); };
      c.lineWidth = 3; c.strokeStyle = '#141d23'; c.beginPath(); c.arc(x, 74, 52, A(0), A(max)); c.stroke(); c.strokeStyle = '#6fa9c4'; c.beginPath(); c.arc(x, 74, 52, A(0), A(Math.min(v, max))); c.stroke(); if (red < max) { c.strokeStyle = '#b8372a'; c.beginPath(); c.arc(x, 74, 52, A(red), A(max)); c.stroke(); }
      for (let q = 0; q <= max + 1e-6; q += small) { const main = Math.abs(q / big - Math.round(q / big)) < 1e-6; line(A(q), main ? 43 : 46, 49, main ? 1.8 : 1, q >= red ? '#e0604c' : main ? '#dfe7ea' : '#5c6a73'); if (main) T(String(Math.round(q)), x + Math.cos(A(q)) * 33.5, 74 + Math.sin(A(q)) * 33.5, max > 100 ? '9px Arial' : '11px Arial', '#c9d4d9'); }
      const a = A(Math.min(v, max)), sx = Math.cos(a), sy = Math.sin(a); c.fillStyle = '#ff6a3c'; c.beginPath(); c.moveTo(x - sy * 2.2, 74 + sx * 2.2); c.lineTo(x + sx * 47 - sy * 0.6, 74 + sy * 47 + sx * 0.6); c.lineTo(x + sx * 47 + sy * 0.6, 74 + sy * 47 - sx * 0.6); c.lineTo(x + sy * 2.2, 74 - sx * 2.2); c.fill(); c.fillStyle = '#1b2429'; c.beginPath(); c.arc(x, 74, 8, 0, 7); c.fill(); c.strokeStyle = '#4c5b66'; c.lineWidth = 1; c.stroke(); T(unit, x, 104, '9px Arial', '#7f8c94');
    }
    if (this.run) {
      T(String(Math.round(mph)), 250, 46, 'bold 42px Arial', '#f1f5f6'); T('mph', 250, 74, '12px Arial', '#7f8c94'); for (let q = 0; q < 5; q++) T('PRNDS'[q], 214 + q * 18, 96, q === this.gear ? 'bold 17px Arial' : '13px Arial', q === this.gear ? '#f1f5f6' : '#4c5b66');
      const p = d?.on && d.park?.state ? d.park : null; if (p && p.left < 8) T(p.done ? 'Parked' : `Stop in ${Math.max(0, p.left * 3.281).toFixed(0)} ft`, 250, 115, '12px Arial', '#39d15a'); else if (this.gear === 0) T('Oil change due in 262 mi', 250, 115, '12px Arial', '#e0a33a'); else T(`${MILES.toLocaleString('en-US')} mi`, 250, 115, '12px Arial', '#93a5ae');
      c.fillStyle = '#26323a'; c.fillRect(214, 125, 72, 4); c.fillStyle = '#dfe7ea'; c.fillRect(214, 125, 72 * this.tank, 4); if ((d?.lane?.k ?? 0) > 0.5) { c.strokeStyle = '#39d15a'; c.lineWidth = 2; c.beginPath(); c.moveTo(322, 104); c.lineTo(328, 88); c.moveTo(340, 104); c.lineTo(334, 88); c.stroke(); }
      if (this.beam) { const k = this.beam === 2 ? '#39d15a' : '#93a5ae'; c.strokeStyle = k; c.lineWidth = 2; c.beginPath(); c.arc(170, 96, 7, -Math.PI / 2, Math.PI / 2); c.closePath(); for (const y of [90, 96, 102]) { c.moveTo(166, y); c.lineTo(158, y + 2); } c.stroke(); }
    }
    if (this.open > 0) T((this.j.tailgate?.open01 ?? 0) > 0.01 && this.open === 1 ? 'Tailgate open' : 'Door open', 250, 14, '14px Arial', '#ff5a48');
    c.fillStyle = '#39d15a'; if (this.level.turn_l) { c.beginPath(); c.moveTo(168, 18); c.lineTo(184, 8); c.lineTo(184, 28); c.fill(); } if (this.level.turn_r) { c.beginPath(); c.moveTo(332, 18); c.lineTo(316, 8); c.lineTo(316, 28); c.fill(); }
  },
  middle(c) {
    c.fillStyle = '#000'; c.fillRect(0, 0, 640, 360); if (!this.run) return; if (this.gear === 1 && this.drive?.rear) { this.behind(c, this.drive.rear, this.drive.v?.steer ?? 0); return; } const W = (s, x, y, f, k, al = 'left') => { c.font = f; c.fillStyle = k; c.textAlign = al; c.textBaseline = 'middle'; c.fillText(s, x, y); };
    c.fillStyle = '#05080a'; c.fillRect(0, 0, 640, 52); W(this.clock(), 24, 27, 'bold 26px Arial', '#f1f5f6'); W('84\u00b0F', 616, 27, '22px Arial', '#b9c6cc', 'right'); W('Sat, Jul 11', 320, 27, '20px Arial', '#b9c6cc', 'center');
    const s = STATION[this.station]; c.fillStyle = this.radio ? '#0b1c26' : '#070b0d'; c.fillRect(24, 76, 380, 168); W(this.radio ? s[0] : 'Radio off', 48, 126, 'bold 34px Arial', '#f1f5f6'); W(this.radio ? 'Touch: next station' : 'Touch to switch on', 48, 176, '20px Arial', '#93a5ae'); if (this.radio) for (let k = 0; k < 26; k++) { const h = 6 + 16 * Math.abs(Math.sin(this.sys.time * (2.1 + (k % 5) * 0.7) + k)); c.fillStyle = '#5fb0cf'; c.fillRect(48 + k * 13, 232 - h, 8, h); }
     this.map(c, W);
    const l = Math.round(70 + (this.j.temp_l?.value ?? 0) / 13.5), r = Math.round(70 + (this.j.temp_r?.value ?? 0) / 13.5); c.fillStyle = '#05080a'; c.fillRect(0, 284, 640, 76); W(`${l}\u00b0`, 60, 322, 'bold 32px Arial', '#f1f5f6', 'center'); W(`${r}\u00b0`, 580, 322, 'bold 32px Arial', '#f1f5f6', 'center'); W('A/C  Auto', 320, 322, '20px Arial', '#5fb0cf', 'center');
  },

  /** The streets round the house from above, ahead is up; the way home in miles. */
  map(c, W) {
    const v = this.drive?.v, x = v?.x ?? 19.6, y = -(v?.z ?? -4), h = v ? v.yaw : 0, m = metresAt(x, y); c.save(); c.beginPath(); c.rect(424, 76, 192, 168); c.clip(); c.fillStyle = '#070d0a'; c.fillRect(424, 76, 192, 168); c.translate(520, 178); c.scale(0.62, 0.62); c.rotate(h + Math.PI); c.translate(-x, y);
    if (!this.streets) { this.streets = []; for (let q = 0; q < LOOP.length; q += 9) { const p = centreAt(q); this.streets.push(p.x, -p.y); } } const S = this.streets; for (const [w, k] of [[15, '#141d22'], [9, '#46555e']]) { c.lineWidth = w; c.strokeStyle = k; c.lineJoin = 'round'; c.beginPath(); for (let i = 0; i < S.length; i += 2) if (i) c.lineTo(S[i], S[i + 1]); else c.moveTo(S[0], S[1]); c.closePath(); c.stroke(); }
    c.fillStyle = '#e0a33a'; c.beginPath(); c.arc(10, 2, 9, 0, 7); c.fill(); c.restore(); c.fillStyle = '#5fc4ef'; c.beginPath(); c.moveTo(520, 164); c.lineTo(530, 190); c.lineTo(520, 184); c.lineTo(510, 190); c.fill(); c.fillStyle = 'rgba(5,8,10,0.85)'; c.fillRect(424, 214, 192, 30); W(m === null ? 'Home' : `Home ${(Math.min(m, LOOP.length - m) / 1609).toFixed(1)} mi`, 520, 230, '18px Arial', '#dfe7ea', 'center');
  },
  /** Backwards: the car from above, how near the next thing is, and where the wheels will roll. */
  behind(c, rear, steer) {
    c.strokeStyle = '#5fb0cf'; c.lineWidth = 3; for (const x of [-58, 58]) { c.beginPath(); for (let k = 0; k <= 12; k++) { const t = k / 12, y = 150 + 190 * t, dx = -Math.tan(steer) * 230 * t * t; if (k) c.lineTo(320 + x + dx, y); else c.moveTo(320 + x + dx, y); } c.stroke(); }
    c.fillStyle = '#39454d'; c.beginPath(); c.roundRect?.(262, -40, 116, 184, 26); c.fill(); c.fillStyle = '#10181d'; c.fillRect(278, 84, 84, 34); c.fillStyle = '#ff5a48'; c.fillRect(268, 136, 20, 6); c.fillRect(352, 136, 20, 6);
    for (let i = 0; i < 3; i++) for (let k = 0; k < 4; k++) { const from = 0.32 + k * 0.4, near = rear[i] < from + 0.4; c.strokeStyle = near ? (k === 0 ? '#ff4636' : k === 1 ? '#ffb13c' : '#39d15a') : '#1c262c'; c.lineWidth = 12; c.beginPath(); const a = Math.PI * (0.5 + (1 - i) * 0.17); c.arc(320, 96, 78 + k * 30, a - 0.22, a + 0.22); c.stroke(); }
    const d = Math.min(...rear); c.font = 'bold 30px Arial'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = '#f1f5f6'; if (d < 2.4) c.fillText(d < 0.32 ? 'STOP' : `${(d * 3.281).toFixed(1)} ft`, 540, 60); c.font = '18px Arial'; c.fillStyle = '#93a5ae'; c.fillText('Check around you', 540, 330);
  },

  // ---------------------------------------------------------------- the hand
  interact(kind, ev) {
    if (kind !== 'use' || !this.j) return false; if (ev.held) { if (!this.isKey(ev.held)) return false; this.lock(!this.locked); return true; }
    if (ev.part === 'screen') { if (!this.run) { this.note('The screen is off'); return true; } if (!this.radio) this.radio = true; else if (++this.station >= STATION.length) { this.station = 0; this.radio = false; } play(this.sys, 'button_down', this.at('screen'), 0.2, 1.5); this.tune(); return true; }
    return false;
  },
  prompt(ev) {
    if (!this.j) return null; if (ev?.held) return this.isKey(ev.held) ? (this.locked ? 'Unlock the car' : 'Lock the car') : null; const n = ev?.part ?? '';
    if (n === 'start') return this.run ? 'Stop the engine' : 'Start the engine'; if (n === 'screen') return this.run ? (this.radio ? 'Next station' : 'Turn on the radio') : null; if (n === 'hazard') return this.hazard ? 'Turn off the hazard lights' : 'Turn on the hazard lights'; if (n === 'horn') return 'Honk'; if (n === 'remote') return 'Garage door'; if (n === 'hood_release') return this.j.hood?.locked ? 'Release the hood' : null; return null;
  },
};
