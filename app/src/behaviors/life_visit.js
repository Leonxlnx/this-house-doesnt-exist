// Somebody at the door. Tamarack Parcel: a van comes, stops by the Hendersons, steps on the walk and up to the porch, a parcel is put down, the bell
// rings, the steps go away faster than they came. Whoever opens finds the parcel and nobody. Brindle Post: the mail car stops at the box at the curb,
// the flap falls, the red flag goes down, it drives on. All of it stops when somebody would see that there is no driver: the front door opens early, or one stands outside.
// Parts that may be missing: doorbell (then a knock), mailbox (then it is only heard; deliver(n) of its behaviour is called if it has one),
// a parcel asset (then a plain box).
import { B, THREE, Voice, all, between, clamp, ease, hsOf, isDay, isNight, lifeOf, matte, minutes, outside, say, show, things, undo } from './life_common.js';

const DOOR = [5.8, 0], BOX = [7.55, -14.22, 0.33];           // front door and mailbox (blender/layout/ext_street_parts/site.py: floor of the box 0.975 m over the strip at -0.75), Blender metres
/** The way of the driver: from the van over the sidewalk and the front walk up to the mat. [x, y, z of the ground, floor sound]. */
const WAY = [[13.5, -14.4, -0.75, 'concrete'], [11.2, -11.9, -0.74, 'concrete'], [5.9, -11.2, -0.735, 'concrete'], [5.8, -3.6, -0.45, 'concrete'], [5.8, -2.3, -0.02, 'stone'], [6.0, -1.55, -0.02, 'stone']];
const SPOTS = [[6.20, -1.02, 17], [5.36, -1.10, -12], [6.9, -1.30, 24]];           // where a parcel may stand: beside the mat, clear of the planters
const DECK = -0.02, STRIDE = 0.74;                           // deck of the porch; metres per step of a man in a hurry
const _p = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), HALF = { x: 0.2, y: 0.12, z: 0.2 }, UP = new THREE.Vector3(0, 1, 0);

export default {
  name: 'life_visit', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.off = []; this.van = new THREE.Object3D(); node.add(this.van); this.motor = new Voice(sys, 'car_engine', this.van, 80); this.roll = new Voice(sys, 'roll_door', this.van, 70); this.man = new THREE.Vector3(); this.doorOpen = 0; this.came = 0; this.parcel = null; this.mail = 0; const life = this.life, on = (n, f) => { const u = sys.events?.on?.(n, f); if (typeof u === 'function') this.off.push(u); };
    this.len = 0; for (let i = 1; i < WAY.length; i++) this.len += Math.hypot(WAY[i][0] - WAY[i - 1][0], WAY[i][1] - WAY[i - 1][1]);
    on('opening', (e) => { if (e.id !== 'door_front' && !/front/.test(String(e.node?.userData?.id ?? ''))) return; this.doorOpen = e.open01 ?? 0; if (this.doorOpen > 0.02) { life.stop('delivery', 'user'); life.stop('mail', 'user'); } });
    life.act({ id: 'delivery', family: 'street', loud: 2, every: [1500, 2600], first: [140, 420], max: 80, when: () => !isNight(sys) && minutes(sys) < 20 * 60 + 50 && this.came < 2 && this.unseen(), start: () => this.begin(), update: (dt, t) => this.deliver(dt, t), stop: (why) => this.gone(why) });
    life.act({ id: 'mail', family: 'street', loud: 1, every: [3000, 4000], first: [200, 560], max: 60, when: () => isDay(sys) && this.mail === 0 && minutes(sys) > 10 * 60 && minutes(sys) < 17 * 60 + 30 && this.unseen(), start: () => { this.t0 = 0; this.step = 0; this.v = 0; this.a = false; this.van.position.set(66, -0.5, 15.9); this.van.updateMatrixWorld(true); return true; }, update: (dt, t) => this.post(dt, t), stop: (why) => this.gone(why) });
  },
  dispose() { this.life.drop('delivery'); this.life.drop('mail'); this.motor.stop(); this.roll.stop(); undo(this.off); },
  /** The front door is shut and nobody is where the street or the porch can be seen. */
  unseen() { const e = this.sys.camera?.position; if (!e || this.doorOpen > 0.02) return false; if (outside(this.sys)) return e.z < -8; return e.z < -2.2 || (e.x > 8.8 && e.y < 3); },
  gone(why) { this.motor.stop(why === 'done' ? 0.8 : 1.6); this.roll.stop(0.2); this.phase = null; },

  // ---------------------------------------------------------------- the parcel
  begin() { this.phase = 'come'; this.t0 = 0; this.walked = 0; this.foot = 0; this.v = 11; this.rang = false; this.van.position.set(95, -0.3, 17.1); this.van.updateMatrixWorld(true); this.stop = 27 + 5 * this.r(); this.pace = between(this.r, 1.45, 1.7); return true; },
  deliver(dt) {
    this.t0 += dt; const van = this.van.position; switch (this.phase) {
      case 'come': { const left = van.x - this.stop; this.v = Math.min(this.v + 1.5 * dt, Math.sqrt(Math.max(0, 2 * 2.6 * left)) + 0.05); van.x -= this.v * dt; this.hum(dt, this.v); if (left < 0.1) this.next('halt'); break; }
      case 'halt': this.hum(dt, 0); if (this.t0 > 1.2 && !this.a) { this.a = true; say(this.sys, 'car_door_close', this.van, 0.45, 0.85); } this.roll.set(this.t0 > 2.4 && this.t0 < 3.5 ? 0.5 : 0, 1.1); if (this.t0 > 5) this.next('walk'); break;
      case 'walk': if (this.go(dt, 1)) this.next('put'); break;
      case 'put': if (this.t0 > 0.5 && !this.a) { this.a = true; this.put(); } if (this.t0 > 1.5 && !this.rang) { this.rang = true; this.ring(); } if (this.t0 > 2.3) this.next('back'); break;
      case 'back': if (this.go(dt, -1.25)) this.next('in'); break;
      case 'in': if (this.t0 > 0.8 && !this.a) { this.a = true; say(this.sys, 'car_door_close', this.van, 0.5, 0.85); } if (this.t0 > 2.2) { this.v = 0; this.next('leave'); } break;
      case 'leave': this.v = Math.min(12, this.v + 2.2 * dt); van.x -= this.v * dt; this.hum(dt, this.v); return van.x < -75;
      default: return true;
    } this.van.updateMatrixWorld(true); return false;
  },
  next(phase) { this.phase = phase; this.t0 = 0; this.a = false; },
  /** A van with a diesel: it hums low when it stands and climbs with the speed. */
  hum(dt, v) { this.rate = ease(this.rate ?? 0.6, 0.55 + 0.05 * v, dt, 0.4); this.motor.set(0.3 + 0.2 * clamp(v / 10), this.rate); },
  /** Walks along the way, dir 1 there, below 0 back. True at the end. */
  go(dt, dir) {
    this.walked = clamp(this.walked + dir * this.pace * dt, 0, this.len); let d = this.walked, i = 1, l = 0; for (; i < WAY.length; i++) { l = Math.hypot(WAY[i][0] - WAY[i - 1][0], WAY[i][1] - WAY[i - 1][1]); if (d <= l || i === WAY.length - 1) break; d -= l; } B(WAY[i - 1][0], WAY[i - 1][1], WAY[i - 1][2], _a); B(WAY[i][0], WAY[i][1], WAY[i][2], _b); this.man.lerpVectors(_a, _b, clamp(d / l));
    this.foot += Math.abs(dir) * this.pace * dt; if (this.foot > STRIDE) { this.foot -= STRIDE * (0.95 + 0.1 * this.r()); const f = WAY[i][3]; try { this.sys.audio?.step?.(f, { at: this.man, gain: 0.8 + 0.4 * this.r(), db: f === 'stone' ? 60 : 57 }); } catch { /* silent */ } if (this.r() < 0.16) say(this.sys, 'keys_jingle', this.man, 0.12, 1.1); }
    return dir > 0 ? this.walked >= this.len : this.walked <= 0;
  },
  ring() { const b = all(this.sys, 'doorbell').find((x) => x.role === 'button'); if (b?.press) { b.press(); return; } for (let i = 0; i < 3; i++) { const k = () => say(this.sys, 'drawer_knock', B(DOOR[0], -0.05, 1.4, new THREE.Vector3()), 0.6, 0.8); if (i && this.sys.interact?.after) this.sys.interact.after(0.19 * i, k); else if (!i) k(); } },
  /** A real box that stands on the boards: it can be carried in and opened by whoever writes that. */
  put() {
    const P = this.sys.physics, spot = SPOTS.find(([x, y]) => { let free = true; try { P?.inside?.(B(x, y, DECK + 0.16, _p), HALF, () => { free = false; }); } catch { /* unknown */ } return free; }); if (!spot || !P) return; const [x, y, turn] = spot, at = B(x, y, DECK + 0.03, new THREE.Vector3()), q = new THREE.Quaternion().setFromAxisAngle(UP, (turn * Math.PI) / 180); let n = null;
    const e = things(this.sys, 'parcels', (o) => /small\/parcel/.test(o.asset ?? ''))[0]; if (e && P.spawn) { try { n = P.spawn(e.asset, at, q); } catch { n = null; } }
    if (!n) { const g = new THREE.BoxGeometry(0.30, 0.17, 0.22); g.translate(0, 0.085, 0); n = new THREE.Mesh(g, matte('cardboard', 0xb48a5c, 0.85)); n.name = 'life_parcel'; n.userData = { id: `life_parcel_${this.came}`, hs: JSON.stringify({ prop: true, mass: 1.7, mat: 'cardboard', collider: 'box', name: 'parcel' }) }; n.castShadow = n.receiveShadow = true; n.position.copy(at); n.quaternion.copy(q); show(this.sys, n); try { P.adopt?.(n); } catch (x) { this.sys.report?.('life parcel', x); } }
    this.parcel = n; this.came++;
  },

  // ---------------------------------------------------------------- the mail
  post(dt, t) {
    const van = this.van.position, left = van.x - BOX[0]; if (this.step === 0) { this.v = Math.min(9.5, Math.sqrt(Math.max(0, 2 * 1.9 * left)) + 0.05); van.x -= this.v * dt; this.hum(dt, this.v); if (left < 0.1) { this.step = 1; this.t0 = 0; } } else if (this.step === 1) { this.t0 += dt; this.hum(dt, 0); if (this.t0 > 1.3 && !this.a) { this.a = true; say(this.sys, 'gate_latch', B(...BOX, _p), 0.2, 1.4); }
      if (this.t0 > 4.1) { this.step = 2; this.v = 0; this.a = false; say(this.sys, 'mailbox_close', B(...BOX, _p), 0.45); this.mail = this.life.mail = 3 + Math.floor(this.r() * 4); this.tidy(); for (const m of all(this.sys, 'mailbox')) { try { m.deliver?.(this.mail); } catch (e) { this.sys.report?.('life mail', e); } } } } else { this.v = Math.min(9, this.v + 1.7 * dt); van.x -= this.v * dt; this.hum(dt, this.v); }
    this.van.updateMatrixWorld(true); return van.x < -70 || t > 58;
  },
  /** The raised flag asks the carrier to stop. He was there: he pushes it down, and shuts the door if somebody left it hanging (blender/assets/outside/mailbox.py). */
  tidy() {
    for (const e of things(this.sys, 'mailboxes', (o) => /(^|\/)mailbox$/.test(o.asset ?? '') || o.id === 'mailbox')) e.node.traverse((n) => { const name = n.userData?.hs ? hsOf(this.sys, n).name : ''; if (name !== 'mail flag' && name !== 'mailbox door') return; const j = this.sys.joints?.of?.(n); if (j && j.value > j.min + 1) j.target(j.min, { speed: name === 'mail flag' ? 150 : 260 }); });
  },
};
