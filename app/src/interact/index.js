// What the hands do: aim, use, pull, carry, throw, press, play. The rules for behaviours are in README.md of this folder.
import * as THREE from 'three';
import { loadBehaviors, Registry } from './registry.js';
import { Aim } from './aim.js';
import { Hand } from './hand.js';
import { Pull, metresPerPixel } from './pull.js';
import { Play } from './play.js';
import { Switches } from './switches.js';
import { promptFor } from './prompts.js';
import { carryStuck } from '../behaviors/use_common.js';

/** A press shorter than this (seconds) that moved less than this (pixels) is a click. */
const CLICK_TIME = 0.24, CLICK_MOVE = 10;
/** Things that can also be used: hold this long to pick them up instead. */
const HOLD_TIME = 0.19;
const CHARGE_TIME = 0.75;
/** A surface at least this level is good for putting something down. */
const LEVEL = 0.6;
/** While the button does one of these, what is in front of the person does not matter. */
const BLIND = new Set(['pull', 'behavior', 'carry']);
const DOWN = new THREE.Vector3(0, -1, 0);
const _dir = new THREE.Vector3(), _right = new THREE.Vector3(), _up = new THREE.Vector3(), _v = new THREE.Vector3();

export async function createInteract(sys) { return new Interact(sys, await loadBehaviors(sys.report)); }

export class Interact {
  constructor(sys, behaviors = new Map()) {
    this.sys = sys; this.registry = new Registry(sys, behaviors); this.aim = new Aim(sys, this.registry); this.hand = new Hand(sys); this.pull = new Pull(sys); this.switches = new Switches(sys);
    this.registry.always = () => carryStuck(sys);            // notes, darts and tape move with what they stick to, also while their own behaviours rest
    this.play = new Play(sys, this.aim, (byClick) => { if (byClick) sys.input.lock?.(); });
    this.act = null;                                          // what the left button or E is doing: { T, src, mode, t, moved, owner }
    this.tool = null;                                         // what the right button is doing with the thing in the hand
    this.timers = []; this.swallow = false; this.force = false;   // force: tests act without pointer lock
    this.prompt = ''; this.hover = false; this.busy = false; this.torch = null;
    this.byBehavior = (name) => this.registry.named(name); sys.byBehavior = this.byBehavior;
    this.grab = sys.grab = this.grabApi(); sys.play = this.play;
    sys.events?.on('lock', (on) => { this.swallow = on; if (!on) this.cancel(); });
    sys.events?.on('break', (e) => { if (e?.node) this.registry.removeTree(e.node); });
    this.watchPhysics();
  }

  /** sys.grab: the thing in the hand. */
  grabApi() {
    const it = this, { hand, aim } = this;
    return {
      /** Node in the hand, or null. */
      get held() { return hand.node; },
      /** What the person points at: see aim.js. */
      get target() { return aim.target; },
      /** Point and normal of the surface in the middle of the picture. */
      get surface() { return aim.surface; },
      take(node) { const r = sysRec(it.sys, node); if (!r?.body || (r.kind !== 'prop' && r.kind !== 'shard')) return false; if (hand.active) hand.drop(); return hand.take(r); },
      drop() { return hand.drop(); },
      putDown(point, normal = new THREE.Vector3(0, 1, 0)) { return hand.putDown(point, normal); },
      toss(power = 0.5) { return hand.toss(power, it.farPoint()); },
      /** Leans the held thing to the left (+) or right (-), degrees: pouring. It stays so until the next call. */
      tilt(degrees) { hand.tiltTo = THREE.MathUtils.degToRad(degrees); },
      /** Orientation in the hand, degrees around the Blender axes. */
      turn(dx, dy, roll = 0) { hand.rotate(dx, dy, roll); },
    };
  }

  /** Behaviours of things that appear or vanish at runtime (sys.physics.spawn, adopt, remove). */
  watchPhysics() {
    const p = this.sys.physics, reg = this.registry; if (!p?.adopt || !p.byNode) return; const adopt = p.adopt, remove = p.remove;
    p.adopt = (node, ...a) => { const r = adopt.call(p, node, ...a); if (r) reg.addTree(node, null); return r; };
    p.remove = (node, ...a) => { if (this.hand.node === node) this.hand.drop(); reg.removeTree(node); return remove.call(p, node, ...a); };
  }

  // ================================================================ rooms
  /** A generator: the world runs it a little per picture. */
  *roomLoaded(room) { if (!room?.group) return; if (yield* this.registry.addSteps(room.group, room.id)) yield* this.switches.addSteps(room.id); }
  roomUnloaded(room) {
    const { hand, pull, registry } = this, r = hand.rec; if (pull.joint?.room === room.id) this.cancel(); if (pull.flick?.joint.room === room.id) pull.flick = null;
    if (r?.room === room.id) { r.room = null; this.sys.physics.toScene?.(r); }                                                       // what the person carries stays
    // physics was told first and has decided which things stay (carried, or left in another room): their behaviours stay with them
    for (const b of registry.list) if (b.room === room.id) { const own = this.sys.physics?.recOf?.(b.node); if (own && own.room !== room.id) b.room = own.room; }
    registry.removeRoom(room.id); this.switches.removeRoom(room.id);
  }

  // ================================================================ loop
  fixed(h) {
    this.hand.fixed(h); this.registry.fixed(h);
    for (let i = this.timers.length - 1; i >= 0; i--) { const t = this.timers[i]; if ((t.wait -= h) <= 0) { this.timers.splice(i, 1); try { t.fn(); } catch (e) { this.sys.report('interact timer', e); } } }
  }
  after(seconds, fn) { this.timers.push({ wait: seconds, fn }); }

  /** Hands work while the mouse belongs to the house (or with touch, gamepad, tests). */
  get engaged() { const i = this.sys.input; return !!i && i.enabled !== false && (this.force || i.locked || i.touch || (!!i.pad && this.sys.ui?.walking !== false)); }          // a gamepad is there from the start: only once somebody has walked in

  update(dt) {
    const { sys, hand, pull, play } = this, inp = sys.input, pl = sys.player;
    play.update(dt);
    if (this.engaged && !play.active) { this.look(); this.buttons(dt, inp); } else { if (this.act || this.tool) this.cancel(); this.aim.target = null; }
    if (pull.active || pull.flick) pull.update(dt, inp.dx, inp.dy, inp.wheel);
    hand.update(dt); if (hand.node) this.registry.stir(hand.node); if (pl && !hand.active) pl.handling = pull.active ? 0.8 : 0;
    this.torchlight(); this.registry.update(dt); this.say(dt);
  }

  /** Finds what is in front of the hand, unless the hand is busy. */
  look() {
    const cam = this.sys.camera, q = cam.quaternion; _dir.set(0, 0, -1).applyQuaternion(q); _right.set(1, 0, 0).applyQuaternion(q); _up.set(0, 1, 0).applyQuaternion(q);
    if (this.act && BLIND.has(this.act.mode)) return;
    this.aim.find(cam.position, _dir, _right, _up, this.hand.rec);
  }
  farPoint() { const s = this.aim.surface, cam = this.sys.camera; if (s.rec && s.distance < 9 && s.distance > 1) return s.point.clone(); return new THREE.Vector3(0, 0, -6).applyQuaternion(cam.quaternion).add(cam.position); }

  buttons(dt, inp) {
    const { hand } = this;
    if (this.swallow) { if (!inp.down('Mouse0')) this.swallow = false; }
    else if (inp.pressed('Mouse0') && !this.act) this.down('Mouse0');
    if (inp.pressed('KeyE') && !this.act) this.down('KeyE');
    if (this.act) this.during(dt, inp);
    if (inp.pressed('Mouse2') && !this.tool && hand.active && hand.mode === 'hold') this.toolDown();
    if (this.tool) this.toolDuring(dt, inp);

    // the thing in the hand: turn it, look at it closely, nearer and farther
    const turning = hand.active && (inp.down('KeyR') || hand.close); if (inp.pressed('KeyQ') && hand.active) hand.look(!hand.close);
    if (turning) hand.rotate(inp.dx, inp.dy, inp.wheel); else if (inp.wheel && !this.pull.active) { if (hand.active) hand.reach(inp.wheel); else this.notch(inp.wheel); }
    if (inp.pressed('KeyF')) this.toggleTorch();
    if (this.sys.player) this.sys.player.lookLocked = turning || hand.close || this.pull.active || !!(this.act?.mode === 'behavior' || this.tool?.owner);
  }

  // ================================================================ left button and E
  down(src) {
    const { aim, hand, registry } = this, T = aim.target ? snap(aim.target) : null, act = (this.act = { T, src, mode: 'done', t: 0, moved: 0, owner: null }); if (hand.close) { hand.look(false); return; }
    if (src === 'KeyE') { if (T?.kind === 'press') { if (!registry.ask(T.chain, 'use', this.event(T)) && !this.play.enter(T.node)) this.touchDown(T.joint); } else if (T && this.useTarget(T)) return; else if (hand.active) this.useHeld(); return; }
    if (!T) { act.mode = hand.active ? 'put' : 'done'; return; }
    const ev = this.event(T), shelf = this.shelf(T); act.owner = registry.ask(T.chain, 'press', ev); if (act.owner) { act.mode = 'behavior'; act.ev = ev; return; }
    switch (T.kind) {
      case 'press': this.touchDown(T.joint); break;
      case 'toggle': if (T.joint.locked) this.rattle(T.joint); else if (!registry.ask(T.chain, 'use', ev)) T.joint.flip(); break;
      case 'knob': case 'turn': case 'lever': case 'pull': if (shelf && T.joint.locked) act.mode = 'put'; else if (T.joint.locked) { if (!registry.ask(T.chain, 'use', ev)) this.rattle(T.joint); } else if (this.pull.start(T)) { act.mode = 'pull'; act.shelf = shelf; } break;
      case 'prop': case 'shard': if (hand.active) act.mode = 'put'; else if (T.seat || T.chain.some((b) => b.interact)) act.mode = 'wait'; else if (hand.take(T.rec, T.point)) act.mode = 'carry'; break;
      default: act.mode = hand.active && !this.hover ? 'put' : 'wait';
    }
  }
  touchDown(joint) { if (joint.locked) { this.rattle(joint); return; } this.act.mode = 'finger'; this.act.joint = joint; joint.finger(true, 0.62); }

  during(dt, inp) {
    const a = this.act; a.t += dt; a.moved += Math.abs(inp.dx) + Math.abs(inp.dy); const held = inp.down(a.src);
    if (!held) { this.act = null; this.up(a); return; }
    if (a.mode === 'behavior') this.drag(a, inp);
    else if (a.mode === 'finger') {                                       // sliding over the keys of a keyboard
      const t = this.aim.target; if (t?.kind === 'press' && t.joint !== a.joint && !t.joint.locked && this.aim.rootOf(t.node) === this.aim.rootOf(a.joint.node)) { a.joint.finger(false); a.joint = t.joint; a.joint.finger(true, 0.55); }
    } else if (a.mode === 'wait' && (a.t > HOLD_TIME || a.moved > CLICK_MOVE) && (a.T.kind === 'prop' || a.T.kind === 'shard') && !this.hand.active) a.mode = this.hand.take(a.T.rec, a.T.point) ? 'carry' : 'done';
  }
  drag(a, inp) {
    if (!inp.dx && !inp.dy && !inp.wheel) return; const T = a.T ?? a, s = metresPerPixel(this.sys.camera, T.distance || 1, this.sys), ev = a.ev; ev.dx = inp.dx * s; ev.dy = -inp.dy * s; ev.wheel = inp.wheel; ev.time = a.t;
    this.registry.touch(a.owner); const q = this.sys.camera.quaternion; ev.delta.set(ev.dx, ev.dy, 0).applyQuaternion(q); ev.hand.add(ev.delta);
    try { a.owner.interact('drag', ev); } catch (e) { this.sys.report(`behaviour ${a.owner.behavior}.interact(drag)`, e); }
  }

  up(a) {
    const click = a.t < CLICK_TIME && a.moved < CLICK_MOVE, { hand } = this;
    switch (a.mode) {
      case 'behavior': a.ev.time = a.t; a.ev.click = click; this.registry.touch(a.owner); try { a.owner.interact('release', a.ev); } catch (e) { this.sys.report(`behaviour ${a.owner.behavior}.interact(release)`, e); } break;
      case 'finger': a.joint.finger(false); break;
      case 'pull': this.pull.end(); if (click) { if (!a.shelf) this.useTarget(a.T); else if (!this.registry.ask(a.T.chain, 'use', this.event(a.T))) this.put(); } break;
      case 'wait': if ((click || a.t < 0.6) && !this.useTarget(a.T)) this.put(); break;
      case 'carry': if (!click) hand.drop(); break;                         // a click keeps it in the hand
      case 'put': if (!a.T || !this.registry.ask(a.T.chain, 'use', this.event(a.T))) this.put(); break;     // a rack or a lock may want what is in the hand
    }
  }
  /** Everything lets go: the mouse was taken away, the room is gone. */
  cancel() {
    const a = this.act, t = this.tool; this.act = this.tool = null; this.pull.end(); this.hand.charge = 0; this.hand.look(false);
    if (a?.mode === 'finger') a.joint.finger(false);
    for (const x of [a, t]) if (x?.owner) { this.registry.touch(x.owner); try { x.owner.interact('release', x.ev); } catch (e) { this.sys.report('interact release', e); } }
    if (this.sys.player) this.sys.player.lookLocked = false;
  }

  /**
   * A level place on a part that moves: an open drawer, a closed lid, a desk that goes up and down. With something in the hand a click puts it down there, holding and moving still
   * pulls the part. A handle or the upper edge of a front is too narrow: three of four rays 28 mm around must meet the same part at the same height.
   */
  shelf(T) {
    const { aim, hand } = this, s = aim.surface; if (!hand.active || T?.kind !== 'pull' || T.lever || !s.rec || s.rec !== T.rec || !(s.normal.y > LEVEL) || !(s.distance < 2.4)) return false;
    let n = 0; for (let i = 0; i < 4; i++) { _v.copy(s.point); _v.x += [0.028, -0.028, 0, 0][i]; _v.z += [0, 0, 0.028, -0.028][i]; _v.y += 0.05; if (aim.cast(_v, DOWN, 0.075) && aim.recHit === s.rec && Math.abs(aim.tHit - 0.05) < 0.02) n++; } return n > 2;
  }
  /** Puts the held thing where the person looks, or just opens the hand. */
  put() {
    const { hand, aim } = this, s = aim.surface; if (!hand.active) return;
    const level = !!s.rec && s.normal.y > LEVEL && s.distance < 2.4;
    // In a full drawer or an egg carton the view ends on a neighbour: then it goes back to where it was taken from, instead of falling out of the hand from up here
    if (s.rec && s.distance < 2.4 && (!level || s.rec.kind !== 'static') && hand.putBack(s.point, level ? 0 : 0.15)) return;
    if (level) hand.putDown(s.point, s.normal); else hand.drop();
  }

  // ================================================================ using things
  /** A click or E. Behaviours first, then what the part is made for. Returns true when something happened. */
  useTarget(T, more = null) {
    const ev = this.event(T); if (more) Object.assign(ev, more);
    if (this.registry.ask(T.chain, 'use', ev)) return true; const j = T.joint, { hand } = this;
    if (j?.locked) { this.rattle(j); return true; }
    switch (T.kind) {
      case 'press': j.finger(true, 0.6); this.after(0.12, () => j.finger(false)); return true;
      case 'toggle': j.flip(); return true;
      case 'knob': this.nextStop(j); return true;
      case 'lever': j.target(j.farValue, { hold: true }); this.after(0.32, () => { j.motor = null; j.wake(); }); return true;
      case 'turn': case 'pull': { const open = j.turned > (T.kind === 'turn' ? 0.04 : 0.1), home = j.home / j.unit; j.target(open ? home : home + (j.farValue - home) * (j.feel.use?.to ?? 0.8)); return true; }
      case 'prop': case 'shard': case 'seat': case 'thing':
        if (T.seat && (!hand.active || T.kind === 'seat')) return this.sys.player?.seat?.(T.seat) !== false;
        if (T.kind === 'seat' || T.kind === 'thing' || hand.active || !hand.take(T.rec, T.point)) return false; return true;
      default: return false;
    }
  }
  /** A knob goes to its next click, or on and off when it has none. */
  nextStop(j) {
    if (j.detents?.length > 1) { const order = [...j.detents].sort((a, b) => Math.abs(a - j.home) - Math.abs(b - j.home)), i = order.indexOf(j.detents[j.nearestDetent(j.motor ? j.motor.to : j.q)]), to = order[(i + 1) % order.length]; j.target(to / j.unit); return; }
    const home = j.home / j.unit; j.target(j.turned > 0.04 ? home : home + (j.farValue - home) * (j.feel.use?.to ?? 0.6));
  }
  /** The wheel turns the knob in the middle of the picture. */
  notch(wheel) {
    const T = this.aim.target, j = T?.joint; if (!j || j.locked || (T.kind !== 'knob' && T.kind !== 'turn')) return; const s = Math.sign(wheel), now = j.motor ? j.motor.to : j.q, range = j.endless ? 1 : j.hi - j.lo;     // wheel up: away from closed, also for joints that turn the other way
    if (j.detents?.length > 1) { const l = [...j.detents].sort((a, b) => a - b), e = range * 0.02, to = s > 0 ? l.find((d) => d > now + e) : l.findLast((d) => d < now - e); if (to !== undefined) j.target(to / j.unit); return; }
    j.target((now + (wheel * range) / 16) / j.unit);
  }
  rattle(joint) { this.sys.events?.emit('locked', { joint, node: joint.node, reason: joint.lockReason }); try { this.sys.audio?.play?.('door_locked', { at: joint.node, gain: 0.5 }); } catch (e) { this.sys.report('audio door_locked', e); } }

  // ================================================================ the thing in the hand
  heldChain() { return this.registry.chain(this.hand.node); }
  /** E with nothing else in front: use the tool in the hand, or put it down. */
  useHeld() { const ev = this.event(this.aim.target, { tool: true }); if (!this.registry.ask(this.heldChain(), 'use', ev)) this.put(); }
  toolDown() {
    const T = this.aim.target ? snap(this.aim.target) : null, ev = this.event(T, { tool: true }), chain = this.heldChain(), owner = this.registry.ask(chain, 'press', ev);
    if (!owner && this.registry.ask(chain, 'use', ev)) return; this.tool = { owner, ev, T, t: 0, moved: 0, distance: 0.6 };
  }
  toolDuring(dt, inp) {
    const t = this.tool, { hand } = this; if (!hand.active) { this.tool = null; hand.charge = 0; return; } t.t += dt; t.moved += Math.abs(inp.dx) + Math.abs(inp.dy);
    if (inp.down('Mouse2')) { if (t.owner) this.drag(t, inp); else hand.charge = Math.min(1, Math.max(0, t.t - 0.08) / CHARGE_TIME); return; }
    this.tool = null; if (t.owner) { this.registry.touch(t.owner); t.ev.time = t.t; t.ev.click = t.t < CLICK_TIME && t.moved < CLICK_MOVE; try { t.owner.interact('release', t.ev); } catch (e) { this.sys.report(`behaviour ${t.owner.behavior}.interact(release)`, e); } return; }
    const power = hand.charge; hand.charge = 0; hand.toss(power, this.farPoint());
  }

  /** What behaviours get. dx, dy: metres the hand moved to the right and up since the last event. */
  event(T, more = null) {
    const s = this.aim.surface, p = T?.point ?? s.point;
    return { point: p.clone(), normal: (T?.normal ?? s.normal).clone(), dx: 0, dy: 0, wheel: 0, held: this.hand.node, node: T?.node ?? null, part: T?.part ?? null, joint: T?.joint ?? null, distance: T?.distance ?? s.distance, tool: false, time: 0, click: false, delta: new THREE.Vector3(), hand: p.clone(), ...more };
  }

  // ================================================================ light in the hand
  /** About 480 candela in the middle, a good pocket light. angle: from the middle of the beam to its edge. */
  toggleTorch() {
    const { sys } = this; if (!this.torch) { const node = new THREE.Object3D(); node.name = 'torch'; sys.scene.add(node); this.torch = { node, on: false, light: sys.lights?.small?.(node, { type: 'spot', watts: 60, kelvin: 5600, angle: 30, blend: 1, dir: [0, 1, 0], range: 12, level: 0 }) }; }
    this.torch.on = !this.torch.on; this.torch.light?.set?.(this.torch.on ? 1 : 0); try { sys.audio?.play?.('switch_flip', { at: sys.camera.position, gain: 0.12, rate: 1.6 }); } catch { /* no sound */ }
  }
  /** It sits just beside the eyes, so there is hardly a shadow to see. */
  torchlight() { const t = this.torch; if (!t?.on) return; const c = this.sys.camera; t.node.quaternion.copy(c.quaternion); t.node.position.copy(_v.set(0.03, 0.02, 0).applyQuaternion(c.quaternion)).add(c.position); }

  // ================================================================ words
  /** Fills prompt (one short line or ''), hover and busy for the interface. */
  say() {
    const T = this.aim.target, { hand } = this; this.busy = !!(this.act && this.act.mode !== 'done') || (hand.active && hand.mode !== 'hold');
    if (!this.engaged || this.play.active || this.pull.active || !T || (this.act && this.act.mode !== 'done')) { this.prompt = ''; this.hover = false; return; }
    let text = null; if (T.chain.length) text = this.registry.prompt(T.chain, this.lazyEvent(T));
    if (text === null && !(hand.active && this.shelf(T))) text = promptFor(T, { sys: this.sys, held: hand.active, play: this.play });
    this.prompt = text ?? ''; this.hover = text !== null;
  }
  /** Prompts are asked every frame: one event object is reused. */
  lazyEvent(T) { const e = (this._ev ??= this.event(T)); e.point.copy(T.point); e.normal.copy(T.normal); e.held = this.hand.node; e.node = T.node; e.part = T.part; e.joint = T.joint; e.distance = T.distance; return e; }

  /** What lies in the middle of the picture although it is nothing one could use (a wall, a floor, a table), for a tool in the hand: the same event toolDown() makes, or null when it is out of reach. */
  surfaceEvent() { const s = this.aim.surface; if (!s.rec || !(s.distance < 2.4)) return null; const e = (this._ev ??= this.event(null)); e.point.copy(s.point); e.normal.copy(s.normal); e.held = this.hand.node; e.node = e.part = e.joint = null; e.distance = s.distance; return e; }

  // ================================================================ calls from tests and stills
  /** Same as a click on a node. ev: {point, normal, held}. */
  use(node, ev = {}) { const T = this.aim.of(node, ev.point?.isVector3 ? ev.point : null, ev.normal?.isVector3 ? ev.normal : null); return this.useTarget(T, ev.held ? { held: ev.held } : null); }
  press(node, seconds = 0.12) {
    let j = this.sys.joints.of(node); if (j?.kind !== 'press') { j = null; node.traverse((n) => { const x = this.sys.joints.of(n); if (x?.kind === 'press') j ??= x; }); }
    if (!j) return this.use(node); j.finger(true, 0.6); this.after(seconds, () => j.finger(false)); return true;
  }

  stats() { return { behaviors: this.registry.list.length, held: this.hand.node?.userData?.id ?? null, target: this.aim.target ? `${this.aim.target.kind} ${this.aim.target.joint?.name ?? this.aim.target.node?.name ?? ''}` : null, missing: [...this.registry.missing].map(([k, n]) => `${k} x${n}`).join(', ') || null }; }
}

const snap = (t) => ({ ...t, point: t.point.clone(), normal: t.normal.clone() });
const sysRec = (sys, node) => sys.physics?.recOf?.(node) ?? null;
