// The sounds of the person who lives here: which floor is under the shoe and what lies on it, the boards that creak, soles, jumping off, landing,
// sitting down, the clothes, what the hand carries. Listens to the events of physics/player.js (footstep, jump, land, climb), player_seat.js
// (seat, stand) and interact/hand.js (grab, catch, drop).
import { floorOf, STEP_DB } from '../catalog.js';
import { clamp } from '../dsp/core.js';
import { thingOf } from './things.js';

const nameOf = (n) => `${n?.name ?? ''} ${n?.userData?.id ?? ''} ${n?.userData?.name ?? ''} ${n?.userData?.asset ?? ''} ${n?.parent?.name ?? ''} ${n?.parent?.userData?.id ?? ''}`;
const WET = /bath|powder|laundry|shower|mud/;
/** floorOf() of the catalogue knows seven grounds; names and rooms tell five more apart. */
export function groundOf(mat, name, outdoors, room = '') {
  const f = floorOf(mat, name, outdoors), n = name.toLowerCase();
  if (f === 'wood') return /stair|(^|[^a-z])(step|tread|riser)s?([^a-z]|$)/.test(n) && !/step_?stool/.test(n) ? 'stair' : outdoors && /deck|porch|board|bridge/.test(n) ? 'deck' : 'wood';
  if (f === 'carpet') return /rug|runner|mat([^a-z]|$)|doormat/.test(n) ? 'rug' : 'carpet';
  if (f === 'stone') return /tile/.test(n) || WET.test(n) || WET.test(room ?? '') ? 'tile' : 'stone';
  if (f === 'grass') return /soil|(garden|flower|planting|raised|veg)_?bed|dirt/.test(n) ? 'soil' : 'grass';
  return f;
}
/** dB(A) at 1 m of a landing. A step is 1.6 m/s of the lower leg with a tenth of the weight; two legs, the whole body and 6 dB per doubling of the speed. */
export const landingDb = (floor, v) => (STEP_DB[floor] ?? 50) + 11 + clamp(20 * Math.log10(Math.max(0.5, v) / 1.6), -6, 11);

/** Supply registers in the floor of the ground floor, plan metres [x, y, turned]: blender/shell/interior.py REGISTERS and foyer(). The cover is 35 x 14 cm. */
export const REGISTERS = [[4.98, 1.35, 1], [2.30, 0.36, 0], [0.36, 2.40, 1], [5.98, 11.42, 0], [11.90, 11.42, 0], [14.00, 11.42, 0], [15.62, 10.60, 1], [14.60, 2.92, 0], [10.50, 0.36, 0], [13.80, 0.40, 0]];
export const onRegister = (p) => Math.abs(p.y) < 0.12 && REGISTERS.some(([x, y, t]) => Math.abs(p.x - x) < (t ? 0.10 : 0.21) && Math.abs(-p.z - y) < (t ? 0.21 : 0.10));
/** 0..1, always the same for the same place. */
export const place = (x, y, z) => { let h = Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791); h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d); h = Math.imul(h ^ (h >>> 12), 0x297a2d39); return ((h ^ (h >>> 15)) >>> 0) / 4294967296; };
/**
 * The boards that creak in this house, and they always do: a board has come loose or it has not. Cells of 40 cm; one in thirty on the ground floor,
 * one in seventeen upstairs, where the joists are long, and a good quarter of the treads. Returns {sound, rate, soft} or null; the rate is the voice of that board.
 */
export function creakAt(floor, p) {
  if (floor === 'stair') { const n = Math.round(p.y / 0.185), a = place(n, Math.round(p.x / 3), Math.round(p.z / 3) + 7); return a < 0.27 ? { sound: 'stair_creak', rate: 0.86 + 1.15 * a, soft: 0 } : null; }
  if (!/^(wood|rug|carpet)$/.test(floor)) return null; const up = Math.round(p.y / 3), share = up > 0 ? 0.06 : 0.034, a = place(Math.floor(p.x / 0.4), up, Math.floor(p.z / 0.4)); return a < share ? { sound: 'board_creak', rate: 0.8 + 0.45 * (a / share), soft: floor === 'wood' ? 0 : 4 } : null;
}
const HARD = /^(wood|metal|metal_thin|glass|ceramic|plastic|stone|liquid_full)$/, SEAT = /chair|stool|bench/, PADDED = /lounge|arm_?chair|sofa|recliner|swing|cushion|bean/;
const labelOf = (r) => `${r?.hs?.name ?? ''} ${r?.node?.name ?? ''} ${r?.node?.userData?.id ?? ''} ${r?.node?.userData?.asset ?? ''}`.toLowerCase();

export class Body {
  constructor(sys, mix, space, api) {
    this.sys = sys; this.mix = mix; this.space = space; this.api = api; this.last = []; this.lastAt = -1; this.p = new sys.THREE.Vector3(); this.way = [new sys.THREE.Vector3(), new sys.THREE.Vector3()]; this.half = { x: 0.09, y: 0.05, z: 0.13 }; this.turned = -9; this.creaked = null; this.crouch = 0; const on = (e, f) => sys.events.on(e, (x) => { try { f(x ?? {}); } catch (err) { sys.report?.('audio body', err); } });
    on('footstep', (e) => this.step(e)); on('land', (e) => this.land(e)); on('jump', (e) => this.jump(e)); on('climb', (e) => this.climb(e)); on('grab', (e) => this.grab(e)); on('catch', (e) => this.caught(e)); on('drop', (e) => { if (e.thrown) this.api.play('clothes_move', { at: this.mix.ear, db: 35 }); }); on('seat', (e) => this.seat(e)); on('stand', (e) => this.stand(e));
  }
  ground(e) { return groundOf(e.mat, nameOf(e.node), this.space.here.open, this.space.roomAt?.(this.mix.ear) ?? ''); }
  step(e) {
    const h = this.api.step(this.ground(e), { at: e.position, gain: clamp((e.gain ?? 1) * (0.7 + 0.25 * (e.speed ?? 1.2)), 0.2, 2.2) }), t = this.mix.ctx.currentTime; if (t - this.lastAt > 0.03) this.last.length = 0; this.lastAt = t; if (h) this.last.push(h);                    // the clock of the sound card may go on between two calls of one moment
    // trouser legs brush at every other step or so, more when walking fast. 30 dB(A): only there when nothing else is
    const v = e.speed ?? 0; if (v > 0.7 && e.position && Math.random() < 0.55) this.api.play('trousers', { at: this.p.copy(e.position).setY(e.position.y + 0.7), db: 27 + 4 * Math.min(2.5, v), delay: 0.03 + 0.05 * Math.random() });
    if (e.position) this.under(e, v);
  }
  /** What the step finds: a loose board, the cover of a register, a sheet of paper, water or sugar on the sole, a turn on the heel; and what the hand carries moves along. */
  under(e, v) {
    const { api, sys } = this, p = e.position, f = this.ground(e), hard = clamp((e.gain ?? 1) * (0.7 + 0.25 * v), 0.3, 2), lift = 20 * Math.log10(hard) * 0.6, r = Math.random;
    if (!this.space.here.open) {
      const c = creakAt(f, p), key = c && `${c.sound}${c.rate}`; if (c && (key !== this.creaked || r() < 0.4)) api.play(c.sound, { at: p, db: 45 + lift - c.soft + 3 * (r() - 0.5), rate: c.rate, delay: 0.02 + 0.03 * r() }); this.creaked = key;       // standing on the same board it does not creak at every shift of weight
      if (f === 'wood' && onRegister(p)) api.play('vent_step', { at: p, db: 54 + lift });
      if (f === 'concrete' && place(Math.floor(p.x / 0.5), 9, Math.floor(p.z / 0.5)) < 0.16) api.play('step_grit', { at: p, db: 40 + lift });      // a garage floor is never without sand
    }
    const sole = sys.damage?.ground?.feet?.[e.foot === 'right' ? 'right' : 'left']; if (sole?.wet > 0.2) api.play('step_wet', { at: p, db: 41 + 7 * sole.wet + lift }); else if (sole?.kind && !/flour|cocoa/.test(sole.kind)) api.play('step_grit', { at: p, db: 45 + lift });
    // a sheet of paper, a bag, a toy brick. Nobody looks at the floor all the time
    if (sys.physics?.near) try { for (const o of sys.physics.near(this.p.set(p.x, p.y + 0.045, p.z), this.half)) { if (o.kind !== 'prop' || o.held || !(o.mass < 0.6)) continue; const s = thingOf(o)?.step; if (s) { api.play(s[0], { at: p, db: s[1] + lift }); break; } } } catch { /* the world is busy */ }
    const [a, b] = this.way, ax = b.x - a.x, az = b.z - a.z, bx = p.x - b.x, bz = p.z - b.z, la = Math.hypot(ax, az), lb = Math.hypot(bx, bz), now = sys.time ?? 0;
    if (v > 1.1 && la > 0.25 && lb > 0.25 && la < 1.6 && lb < 1.6 && ax * bx + az * bz < 0.6 * la * lb && now - this.turned > 2.5) { this.turned = now; const squeak = /^(tile|stone|wood|stair)$/.test(f) && r() < (sole?.wet > 0.05 ? 0.8 : 0.3); if (squeak || r() < 0.7) api.play(squeak ? 'shoe_squeak' : 'shoe_scuff', { at: p, db: (squeak ? 48 : 43) + lift + 3 * (r() - 0.5) }); } a.copy(b); b.copy(p);
    const held = sys.grab?.held, w = held && thingOf(this.find(held))?.walk; if (w && r() < w[2] * clamp(0.5 + 0.4 * v, 0.6, 1.4)) api.play(w[0], { at: held, db: w[1] + lift + 3 * (r() - 0.5), delay: 0.06 * r() });
  }
  /** Down on something hard. Sofas and beds are soft ground and speak through physics/player_seat.js. */
  seat(e) {
    const r = this.find(e.node); if (!r || e.lie) return; const s = labelOf(r), at = e.node; if (r.hs?.casters || /office_chair|task_chair/.test(s)) { this.api.play('office_sit', { at, db: 53 }); return; }
    if (!SEAT.test(s) || PADDED.test(s) || !/wood|metal|plastic/.test(r.mat ?? '')) return; this.api.play('chair_sit', { at, db: 51 }); if (this.wobbles(r)) this.api.play('chair_wobble', { at, db: 51, delay: 0.35 + 0.3 * Math.random() });
  }
  stand(e) { const r = this.find(e.node), s = labelOf(r); if (!r || !SEAT.test(s) || PADDED.test(s)) return; this.api.play('chair_creak', { at: e.node, db: 43 }); if (this.wobbles(r)) this.api.play('chair_wobble', { at: e.node, db: 48, delay: 0.25 }); }
  /** One chair in six stands on three legs, always the same one. */
  wobbles(r) { let h = 7; for (const c of String(r.node?.userData?.id ?? r.node?.name ?? '')) h = (Math.imul(h, 31) + c.charCodeAt(0)) | 0; return !r.hs?.casters && place(h, 3, 1) < 0.17; }
  /** Getting down and up again: cloth, and now and then a knee. */
  update() {
    const c = this.sys.player?.crouch; if (c === undefined) return; const was = this.crouch; this.crouch = c; if ((was < 0.5) === (c < 0.5)) return; const up = c < 0.5, now = this.sys.time ?? 0; if (now - (this.bent ?? -9) < 0.8) return; this.bent = now;
    this.api.play('clothes_move', { at: this.mix.ear, db: up ? 34 : 31 }); if (Math.random() < (up ? 0.14 : 0.05)) this.api.play('knee_crack', { at: this.p.copy(this.mix.ear).setY(this.mix.ear.y - 0.7), db: 40, delay: 0.08 + 0.12 * Math.random() });
  }
  land(e) {
    if (e.soft) return; const v = e.speed ?? 1.5; if (v < 0.9) return; const f = this.ground(e);
    if (this.mix.ctx.currentTime - this.lastAt < 0.03) { for (const h of this.last) h.stop?.(0.002); this.last.length = 0; }          // player.js calls one or two footsteps in the same moment: they are inside the landing
    this.api.play((v < 3.4 ? 'land_' : 'fall_') + f, { at: e.position, db: landingDb(f, v) + 2 * (Math.random() - 0.5) });
    if (v > 4.4) this.api.play('breath_out', { at: this.mix.ear, db: clamp(44 + 3 * (v - 4.4), 44, 54), delay: 0.05 + 0.04 * Math.random() });
    if (v > 2.6 && /^(wood|stair|rug|carpet)$/.test(f) && !this.space.here.open && e.position) this.api.jolts?.from('floor', e.position, landingDb(f, v));      // the china in the cabinet
  }
  jump(e) { if (e.soft) { this.api.play('clothes_move', { at: this.mix.ear, db: 38 }); return; } this.api.play('jump_off', { at: e.position ?? this.mix.ear, db: 48 + clamp(2 * ((e.speed ?? 3) - 3), -4, 4) }); }
  climb(e) { this.api.play('hand_pat', { at: e.position ?? this.mix.ear, db: 50 }); }
  /** Every thing says a word when it is taken: its own (keys, a box of crackers), or the tap of its last edge on the wood. */
  grab(e) { const r = this.find(e.node), t = thingOf(r); if (t?.hand) { this.api.play(t.hand[0], { at: e.node, db: t.hand[1] + 3 * (Math.random() - 0.5) }); return; } if (r && HARD.test(r.mat ?? '') && r.mass < 6) this.api.contacts?.tap(r, 35 + clamp(2.5 * Math.log2(r.mass / 0.3), -5, 5) + 4 * (Math.random() - 0.5)); }
  /** A stone and a pillow of the same speed do not clap alike: level by the energy. */
  caught(e) { const r = this.find(e.node), E = 0.5 * Math.min(2, r?.mass ?? 0.2) * (e.speed ?? 1) ** 2; if (E > 0.02) this.api.play('hand_catch', { at: e.node, db: clamp(52 + 7 * Math.log10(E), 38, 66) }); }
  /** The record of physics for a node; without physics what its metadata say. */
  find(node) { return !node ? null : this.sys.physics?.recOf?.(node) ?? this.guess(node); }
  /** hs is text in the files of the house and an object in tests. */
  guess(node) { let hs = {}; try { hs = this.sys.hs?.(node) ?? node.userData?.hs ?? {}; if (typeof hs === 'string') hs = JSON.parse(hs); } catch { /* no metadata */ } return { node, mat: hs.mat, hs, mass: hs.mass }; }
}
