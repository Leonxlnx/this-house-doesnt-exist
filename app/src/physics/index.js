// Physics of the house: Rapier at 60 Hz (core/loop.js decides), colliders from the hs metadata, joints, props, breakage, water, the player.
// API for behaviours: app/README.md (sys.physics, sys.joints, sys.player). Details and extras: README.md in this folder.
import * as THREE from 'three';
import { applyMaterial, material, swallowsBounce } from './materials.js';
import { Joint, opensBackwards } from './joints.js';
import { SMALL_JOINT, bounds, colSteps, colsSteps, descOf, hsOf, hullPart, isCol, jointSteps, ownCols, ownMeshes, pickSteps, poseOf, propSteps } from './shapes.js';
import { drain } from './steps.js';
import { learn } from './store.js';
import { axis as axisOf } from '../core/axes.js';
import { fracture, rng, runFor } from './fracture.js';
import { createPlayer } from './player.js';
import { GROUPS } from './groups.js';
import { countChanges, useMetres } from './units.js';
import { bringImage, stampOf } from './image.js';
import { Rides } from './ride.js';
import { Near } from './near.js';
import { STANDARD } from '../world/tidy.js';

const MAX_SHARDS = 260;
const ARRIVE = 24;                   // so many things may be awake before the next group of a new room joins
// Fast things: contacts are found this far ahead (m). Hard CCD only above CCD_ON m/s, because it also stops a spoon that merely slides in a moving drawer.
const SOFT_CCD = 0.14, CCD_ON = 8, CCD_OFF = 5;                  // 0.14: as far as something with 8 m/s gets in a step of 1/60 s
const ITERATIONS = 720, FINE = 1 / 120, CROWD = 32, SLOW_CROWD = 20, MANY = 40, LIVELY = 0.4;      // LIVELY: m/s, see stepWorld
// Solver iterations per second: 6 in a world step of 1/120 s, 12 in one of 1/60 s. With 6 in 1/60 s a stack of plates that hopped 3 cm sank 7 mm into its table and never slept (test/physics.load.test.mjs).
// FINE: Rapier takes its time in pieces of this length, whatever the step of the house is: of 171 things thrown about at random 18 still trembled after 5 s with pieces of 1/60 s, none with these, and the solver (nine tenths of the cost) works as hard in both. Only while a crowd is in full motion (more than CROWD awake, SLOW_CROWD when the pictures
// come slowly, and one of them faster than LIVELY in the last quarter of a second) it is one piece per step, half as dear (2.1 instead of 3.5 ms). As soon as they settle it is two again. Not from 12 things on: after 12 heaps of 19 things
// 59 of 228 lay more than 4 mm deep in another (39 with two pieces), plates above all, and 10 still trembled after 5 s (none). With more than MANY the one piece has 8 iterations instead of 12
// Iterations on top for everybody. Rapier also has them per body (setAdditionalSolverIterations: four for things of several shapes, two for doors, until 27 Dec), but as soon as ONE body has some it goes through all contacts of the house twice in every step to find
// out who touches whom: 2 to 10 ms with the kitchen switched on, more than everything else together (Rapier 0.21, substep_groups.rs). Never use it
const EXTRA = +(globalThis.process?.env?.EXTRA ?? 4);
const CALM = 4;                                                  // while everything sleeps no step is computed at all: Rapier needs time for every collider, awake or not. Only when a collider was moved by hand (a knob, a button) every fourth one, so that rays find it at its new place
const TICK = 120;                                                // stepCount counts in 1/120 s, whatever the step is: two for a step of 1/60 s. Everybody who waits so many of them waits the same time at every rate
const STILL = 0.005, LONG = 0.28, FEW = 20;     // m/s: slower than this is the trembling of a contact and not a movement. Seconds: two of them are longer than the half second that Rapier waits (sitOut). So many bodies cost nothing worth a trick: they fall asleep in ordinary steps
const ZERO = { x: 0, y: 0, z: 0 };
const OTHERS = 60;                  // hush: so many things that are under way may wait for it
const QUIET_MOVE = 0.0015 ** 2, QUIET_TURN = 1 - 0.005 ** 2 / 8;   // a resting thing is only redrawn after 1.5 mm or 0.3 degrees: it stays in its batch, although the small gaps under a stack close when it settles
const CONTROL_FEEL = new Set(['lever_handle', 'faucet_lever', 'knob', 'knob_click', 'button', 'switch']);
const _m = new THREE.Matrix4(), _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), _c = new THREE.Vector3();
// Rapier writes into these when it is asked something in every step: body.translation(_t) makes no new object
const _t = { x: 0, y: 0, z: 0 }, _r = { x: 0, y: 0, z: 0, w: 1 }, _l = { x: 0, y: 0, z: 0 };
const live = (b) => { try { return !!b && b.isValid(); } catch { return false; } };

export async function createPhysics(sys) {
  const made = (sys.params?.get('no') ?? '').split(',').includes('image') || !sys.world?.rooms || sys.world.synthetic ? null : madeOf(sys), image = !made ? null : await bringImage(sys, { stamps: made }).catch((e) => { sys.report?.('physics: image', e); return null; });      // the finished house. Before useMetres and the first object of the engine
  const missing = useMetres(sys.RAPIER); if (missing.length) sys.report?.('physics: units', new Error('Rapier changed, not converted: ' + missing.join(', ')));
  const phys = new Physics(sys, image); if (image) { let n = 0; for (const _ of image.open(phys)) if (++n % 2 === 0) await sys.breath?.(); phys.stamps = await made; } const player = createPlayer(phys, sys);
  phys.player = player; sys.physics = phys; sys.player = player;
  sys.joints = phys.joints;
  phys.addTree = phys.addTree.bind(phys);
  phys.roomLoaded = (room) => { if (!room?.group) return undefined; const steps = phys.build(room.group, room.id); phys.builds.set(room.id, { steps, things: [] }); return steps; };      // a generator: the world runs it a little per picture
  phys.roomUnloaded = (room) => phys.removeRoom(room?.id);
  await import('./panes.js').then((m) => m.createPanes(sys, phys)).catch((e) => sys.report?.('panes', e));      // HOOK glassbreak: every pane in the house can break
  if (!(sys.params?.get('no') ?? '').split(',').includes('damage')) await import('./damage.js').then((m) => m.createDamage(sys, phys)).catch((e) => sys.report?.('damage', e));      // HOOK damage: things break, bend and spill
  return phys;
}

/** What the rooms of the page are made of (image.js, stampOf): room -> stamp. */
async function madeOf(sys) {
  const file = (n) => fetch('/build/' + n, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null), off = (sys.params?.get('no') ?? '').split(','), [tidy, moves] = await Promise.all([off.includes('tidy') ? null : file('tidy.json'), off.includes('moves') ? null : file('moves.json')]);
  return new Map([...sys.world.rooms.values()].map((r) => [r.id, stampOf(r.id, r.info?.v, tidy, moves, sys.world.tidy?.level ?? STANDARD)]));
}

export class Physics {
  constructor(sys, image = null) {
    const R = (this.R = sys.RAPIER); this.sys = sys; this.scene = sys.scene;
    this.image = image; this.stamps = null; this.met = new Set(); const w = (this.world = image?.world ?? new R.World({ x: 0, y: -9.81, z: 0 })); w.timestep = 1 / 120; w.numSolverIterations = 6; w.integrationParameters.normalizedAllowedLinearError = 0.0004; w.integrationParameters.normalizedPredictionDistance = 0.004;     // less than that, and a glass that is set down sinks in at first touch, because corners are missing
    w.integrationParameters.contact_natural_frequency = 240;     // Rapier's default of 30 lets a stack of ten plates sink into itself by 3 cm
    // After every step the wrapper asks for each collider and body whether it is new or gone, for those Rapier makes by itself (soft bodies). There are none
    // here, everything comes and goes through World.create... and remove...: with 2000 colliders at rest this was nine tenths of a step.
    w.mapNewSoftBodies = () => {};
    this.queue = image?.queue ?? new R.EventQueue(true); this.ground = null; if (!image) { this.ground = w.createRigidBody(R.RigidBodyDesc.fixed()); this.ground.userData = null; }
    this.nextId = 1; this.recs = new Map();                  // collider handle -> record
    this.byNode = new Map();                                 // node -> joint record or prop record
    this.list = []; this.props = new Set(); this.shards = new Set(); this.active = new Set(); this.pairs = new Map(); this.watch = new WeakMap(); this.water = new Set(); this.seats = []; this.templates = new Map();
    this.jobs = []; this.toBreak = []; this.weights = []; this.fractures = new Map(); this.stepCount = 0; this.ticks = 0; this.grew = 1; this.loops = new Map();
    this.joints = { of: (node) => this.jointOf(node), all: this.list, byName: (n) => this.list.find((j) => j.name === n || j.node.userData?.id === n) ?? null };
    this.h = 1 / 60; this.heard = (e) => { try { this.onForce(e, this.h); } catch (err) { this.report('contact', err); } }; this.counted = (b) => { this.awake++; const r = b.userData; if (!r) this.firm.strange(b); else if (!r.joint) this.moving.push(r); };      // made once, not in every step
    this.stepped = []; this.moving = []; this.awake = 0; this.changes = countChanges(R); this.seen = -1; this.seenMoved = -1; this.skipped = 0;
    this.unsettled = new Set(); this.builds = new Map(); this.arriving = []; this.rides = new Rides(this); this.firm = new Near(this);      // builds: room -> {steps, things}, rooms that are not finished
    this.lively = -99; this.full = 12; this.fine = (this.sys.params?.get('no') ?? '').split(',').includes('coarse');      // ?no=coarse: always two pieces per step
    this.lastArrival = -99; this.playing = !!sys.first && !sys.shot;      // sys.first: somebody walks already while the house is put together (start/first.js): then rooms arrive as they do later, and nothing settles in one piece (27 Dec: the picture stood still for 1.2 s)
    this.sys.events?.on?.('ready', () => { this.settle(); this.playing = !this.sys.shot; });
  }
  report(where, e) { if (this.sys.report) this.sys.report('physics: ' + where, e); else console.error('physics: ' + where, e); }
  hs(node) { return this.sys.hs?.(node) ?? hsOf(node); }

  // ================================================================ building
  /** Registers a loaded piece of the scene at once: colliders, joints, props, seats. */
  addTree(root, room = null) { drain(this.build(root, room)); }
  /**
   * The same in small pieces: a generator, between two of its steps the house goes on. First the house itself (what one can stand on and bump into),
   * then doors, drawers and loose things in the order of the tree. Loose things stay out of the simulation until all of them are there,
   * together with everything they stand on, lie in or lean against. removeRoom() ends a room that is not finished (steps.return()).
   */
  *build(root, room = null) {
    this.firm.begin(); if (this.image?.has(room)) { if (this.stamps?.get(room) === this.image.list.rooms[room].of) { const n = yield* this.image.lacks(root, room); if (!n) { yield* this.meet(root, room); return; } console.info(`[physics] ${room} is another room than the finished house has (${n} things are not there)`); } yield* this.image.drop(this, room); }
    learn(root.userData?.shapes); root.updateWorldMatrix(true, false); const statics = [], walls = [], moving = [], loose = [], top = { up: null, node: null, fixed: true, made: { kind: 'static', body: null, node: null } };
    // up: the place above. fixed: colliders in here belong to the house. make: this node becomes a joint or a prop, made: what came out of it
    const visit = (node, up) => {
      let here = up;
      if (isCol(node)) { if (up.fixed) statics.push([node, up]); return; }                                                   // others are taken by their owner
      const hs = hsOf(node); if (hs.seat) this.seats.push({ node, hs, room });
      const make = this.byNode.has(node) ? null : hs.prop ? 'prop' : hs.joint ? 'joint' : null;
      if (make) moving.push((here = { up, node, hs, make, fixed: false })); else if (hs.behavior && !hs.seat) here = { up, node, fixed: up.fixed, aim: true };
      if (hs.behavior && !hs.joint && !hs.prop && !ownCols(node).length && ownMeshes(node).length) moving.push({ up, node, make: 'pick' });
      for (const c of node.children) visit(c, here);
    };
    if (isCol(root) || root.isMesh || hsOf(root) !== hsOf(null)) { root.updateWorldMatrix(false, true); visit(root, top); } else for (const c of [...root.children]) { c.updateWorldMatrix(false, true); visit(c, top); yield; }
    const coming = this.builds.get(room); if (coming) coming.things = moving.filter((x) => x.make === 'prop').map((x) => x.node);
    for (const [node, up] of statics) { try { const r = yield* this.staticSteps(node, this.ownerOf(up), room); if (r) walls.push(r); } catch (e) { this.report(`building ${node.name}`, e); } yield; }
    for (const x of moving) {
      const r = x.make !== 'pick' && this.byNode.get(x.node); if (r) { x.made = { kind: r.kind, body: r.body, node: x.node, joint: r.joint, hsNode: x.node }; continue; }                // somebody was faster: a door kicked off its hinges took its knob along
      try {
        if (x.make === 'pick') x.rec = yield* this.pickSteps(x.node, this.ownerOf(x.up), room);
        else if (x.make === 'joint') { const on = this.ownerOf(x.up); x.made = yield* this.jointSteps(x.node, x.hs, on, room); x.node.updateWorldMatrix(false, true); const own = x.made?.joint?.body; if (own && on.body && live(on.body) && !on.body.isEnabled()) own.setEnabled(false); }     // it may start open: what is inside moved along
        else { x.made = yield* this.propSteps(x.node, x.hs, room, true); if (x.made) loose.push(x.made.prop); }
      } catch (e) { this.report(`building ${x.node.name}`, e); }
      yield;
    }
    for (const p of loose) { this.placeProp(p, root); yield; }
    this.finishBuild(root, room, loose); this.built?.(root, room, walls, moving);      // built: app/rest.mjs writes it down
  }
  /** The nodes of a room meet what lies there already (image.js). Only what more than a body belongs to is made here. */
  *meet(root, room) {
    this.met.add(room); root.updateWorldMatrix(true, false); const left = yield* this.image.attach(this, root, room), loose = []; for (const node of left) { try { const o = yield* this.propSteps(node, hsOf(node), room, true); if (o) loose.push(o.prop); } catch (e) { this.report(`building ${node.name}`, e); } yield; }
    for (const p of loose) this.placeProp(p, root); this.builds.delete(room); if (loose.length) this.arriving.push(...this.groupsOf(loose)); yield* this.tuck(room);      // they join while the house goes on: nothing else has to settle
  }
  /**
   * What is far away or behind closed doors goes to sleep the way crowd.js does it (its come(): switched off). A write to one body makes the next step dear for every pair of things that touch and are switched on, asleep or not:
   * whole house on 22 ms, all off 0.5 ms (27 Dec, node, full machine). All within one step if possible: that costs once.
   */
  *tuck(room) {
    if (this.come === Physics.prototype.come) return; const l = []; for (const p of this.props) if (p.room === room && p.body) l.push(p); yield; let n = 0; for (const g of yield* this.groupSteps(l)) { this.come(g); if ((n += g.length) > 60) { n = 0; yield; } }
  }
  /** Are floors, walls, doors and things of this room solid although its nodes are not there yet? Once they are it is a room like any other (crowd.js asks: what is far away may be switched off there). */
  stands(room) { return !this.met.has(room) && !!this.image?.ready && this.image.has(room) && this.stamps?.get(room) === this.image.list.rooms[room].of; }
  /** What something in this place of the tree belongs to: {kind, body, node, joint?, hsNode?}. */
  ownerOf(x) { if (x.made && !(x.made.body && !live(x.made.body))) return x.made; const o = this.ownerOf(x.up); return x.aim ? { ...o, hsNode: x.node, pick: true } : o; }
  /** A prop that was modelled inside a drawer leaves its node: it is carried by contact. */
  placeProp(p, root) {
    if (p.placed || !p.body) return; p.placed = true;
    if (this.movingAncestor(p.node)) { p.node.updateWorldMatrix(true, false); poseOf(p.node, _m).decompose(_v, _q, _w); if (_v.distanceToSquared(p.home.p) > 1e-6) { p.body.setTranslation(_v, false); p.body.setRotation(_q, false); this.read(p); p.p0.copy(p.p1); p.q0.copy(p.q1); } root.attach(p.node); }     // moved: somebody opened the drawer in the meantime
    this.cacheParent(p);
  }
  /** After a tree is complete: loose things begin to fall, stand and lie. */
  finishBuild(root, room, loose) {
    this.builds.delete(room); if (this.playing) { this.arriving.push(...this.groupsOf(loose)); this.arrive(); return; }
    for (const p of loose) if (p.body) this.join(p.body); this.unsettled.add(room);
  }
  /** Loose things that touch or nearly touch each other, group by group, the nearest to the person first. */
  groupsOf(loose) { return drain(this.groupSteps(loose)); }
  *groupSteps(loose) {
    const l = []; for (const r of loose) if (r.body) { _c.copy(r.bc).applyQuaternion(r.q1).add(r.p1); const e = _m.makeRotationFromQuaternion(r.q1).elements, h = r.bh, half = [0, 1, 2].map((i) => Math.abs(e[i]) * h.x + Math.abs(e[4 + i]) * h.y + Math.abs(e[8 + i]) * h.z + 0.01), c = [_c.x, _c.y, _c.z]; l.push({ r, lo: c.map((v, i) => v - half[i]), hi: c.map((v, i) => v + half[i]), up: null }); }
    const top = (x) => { while (x.up) x = x.up; return x; }; l.sort((a, b) => a.lo[0] - b.lo[0]);
    for (let i = 0; i < l.length; i++) { if (i % 60 === 59) yield; for (let k = i + 1; k < l.length && l[k].lo[0] < l[i].hi[0]; k++) { const a = l[i], b = l[k]; if (a.lo[1] < b.hi[1] && b.lo[1] < a.hi[1] && a.lo[2] < b.hi[2] && b.lo[2] < a.hi[2]) { const x = top(a), y = top(b); if (x !== y) y.up = x; } } }
    const at = this.sys.player?.position ?? _w.set(0, 0, 0), groups = new Map(); for (const x of l) { const t = top(x); let g = groups.get(t); if (!g) groups.set(t, (g = { things: [], far: Infinity })); g.things.push(x); g.far = Math.min(g.far, x.r.p1.distanceTo(at)); }
    return [...groups.values()].sort((a, b) => a.far - b.far).map((g) => g.things);
  }
  /** While somebody walks around, the loose things of a new room join the simulation in turns: two hundred that settle at the same time cost several pictures. */
  arrive() {
    const since = this.stepCount - this.lastArrival; if (since < 5) return; let n = since > 90 ? 0 : this.awake;      // the last ones have to be counted first; something that never rests must not keep the others out
    const T = this.sys.tumble, held = (g) => g.some(({ r }) => r.hs?.hang || r.hs?.strip); let i = 0, some = false; while (n < ARRIVE) { while (!T && i < this.arriving.length && held(this.arriving[i])) i++; const g = this.arriving.splice(i, 1)[0]; if (!g) break; this.lastArrival = this.stepCount; n += this.come(g); some ||= held(g); }
    if (some) T?.look?.(Infinity, true);      // a picture gets its nail in the same moment, and while there is nobody to hit it in (behaviors/tumble.js comes with the interaction) it stays on its wall and waits
  }
  /**
   * Things that lay still when world/crowd.js switched them off are back, and nobody did anything else since: they belong exactly where they are. Awake they would cost half a second of steps (218 at once in the kitchen, 27 Dec) and
   * the round ones would roll on for a millimetre each time. So their contacts are found in one small step, and the time they need to fall asleep passes at once (sitOut). What else moves in the house (a coat that still swings, a ball) stands still for these moments and goes on with
   * the speed it had: until 28 Dec one thing on its way anywhere was enough to wake 250 things in the next room. Not more often than every quarter of a second then. False: they come the ordinary way.
   */
  hush(back) {
    const c = this.changes, w = this.world, doors = this.stepped.filter((j) => live(j.body)); const others = this.moving.filter((r) => r.body && live(r.body) && r.body.isEnabled()); if (this.seen < 0 || others.length > OTHERS || (others.length && this.stepCount - (this.hushAt ?? -1e9) < 0.25 * TICK) || this.toBreak.length || this.weights.length || c.n - this.seen !== c.quiet || back.some((r) => !r.dozes || !live(r.body))) return false;
    // a door that swings open stands still for these moments: held like a closed one, and then it goes on with the speed it had. A drawer takes along what comes back in it, a lever hangs on something that can fall
    if (doors.some((j) => j.rapier || j.owner.body || (!j.angular && (j.v || j.hand || j.motor) && !this.rides.of(j)))) return false; const kept = doors.map((j) => [j, { ...j.body.linvel() }, { ...j.body.angvel() }, j.braced]);
    for (const [j] of kept) { j.brace(true); j.body.setLinvel(ZERO, false); j.body.setAngvel(ZERO, false); }
    const under = others.filter((r) => r.body.effectiveInvMass().x).map((r) => [r.body, { ...r.body.linvel() }, { ...r.body.angvel() }]); for (const [b] of under) { b.setLinvel(ZERO, false); b.setAngvel(ZERO, false); b.lockTranslations(true, false); b.lockRotations(true, false); }
    this.pace(1 / 120); Object.getPrototypeOf(w).step.call(w, this.queue); for (const [b, l, t] of under) { b.lockTranslations(false, false); b.lockRotations(false, false); b.setLinvel(l, true); b.setAngvel(t, true); } this.sitOut(under.map(([b]) => b)); this.queue.clear(); this.hushAt = this.stepCount; let up = 0; w.forEachActiveRigidBody(() => up++);
    for (const [j, l, t, held] of kept) { if (!held) j.brace(false); j.body.setLinvel(l, true); j.body.setAngvel(t, true); } c.quiet = 0; if (!up && !kept.length) { this.seen = c.n; this.seenMoved = c.moved; } this.hushed = (this.hushed ?? 0) + back.length; return up <= under.length;
  }
  come(group) { let n = 0; for (const { r } of group) if (r.body && !r.body.isEnabled()) { this.join(r.body); n++; } return n; }
  /**
   * A loose thing joins the simulation, and in the same moment the parts that move on it (the lever and the crumb tray of the toaster), each at its place. When these
   * were in the simulation before the thing itself, Rapier let go of their joint meanwhile and pressed the overlapping bodies apart as soon as the thing came:
   * toaster and coffee machine flew through the kitchen with 24 m/s (26 Dec, test/physics.arrive.test.mjs).
   */
  join(body) { body.setEnabled(true); for (const j of this.list) if (j.owner.body === body && j.body && !j.body.isEnabled()) { j.writeBody(false); this.join(j.body); } }
  /** Those of them that are in a world box join now: somebody takes away what they stand on, or pulls the drawer they lie in. */
  comeNow(c, half) {
    const inBox = ({ r, lo, hi }) => r.body && lo[0] < c.x + half.x && hi[0] > c.x - half.x && lo[1] < c.y + half.y && hi[1] > c.y - half.y && lo[2] < c.z + half.z && hi[2] > c.z - half.z;
    this.arriving = this.arriving.filter((g) => { if (!g.some(inBox)) return true; this.come(g); return false; });
  }
  /**
   * A door or a drawer begins to move while loose things of its room are still missing. In the files they do not hang on it, they lie in it: they would stay behind
   * in the air. So they join before it moves, and when one of them is not even built, the rest of the room is finished at once. A plain door costs nothing.
   */
  bringContents(act) {
    for (const j of act) {
      if (!j.body || !(j.hand || j.motor || j.v)) continue; const half = this.around(j.body, 0.02), c = _c.clone(), b = this.builds.get(j.room);
      if (b?.things.some((n) => { const e = n.matrixWorld.elements; return Math.abs(e[12] - c.x) < half.x && Math.abs(e[13] - c.y) < half.y && Math.abs(e[14] - c.z) < half.z; })) drain(b.steps);
      this.comeNow(c, half);
    }
  }
  /**
   * Lets the things of all rooms that were just loaded touch what they stand on and fall asleep, behind the loading screen: when the page is
   * ready, or before the next step or ray, whatever comes first. While somebody is already walking around, the normal steps do the same within
   * a second. Bodies must fall asleep by themselves: Rapier 0.21 neither finds nor keeps contacts of bodies that were created asleep
   * (RigidBodyDesc.setSleeping) or sent to sleep (RigidBody.sleep) while a neighbour is awake, and lets them drop through the floor.
   *
   * They fall asleep after half a second without movement (measured: 60 steps). Nearly all of a room lies still after a third of a second, but the few things
   * that roll on or tremble kept their neighbours awake for up to 390 steps, the longest block of the whole start. sitOut() lets the waiting time pass in
   * a few large steps instead, and only what still moves goes on.
   *
   * Doors and drawers are held where they stand: only fixed() keeps them on their rails, here a cupboard door that a plate leans on would swing
   * around freely and sweep the shelf next to it.
   */
  settle() {
    if (!this.unsettled.size) return; const rooms = new Set(this.unsettled); this.unsettled.clear();
    const props = [...this.props].filter((p) => p.body && (rooms.has(p.room) || this.active.has(p))), joints = this.list.filter((j) => j.body && (rooms.has(j.room) || !j.idle));
    const w = this.world, busy = [], held = joints.filter((j) => !j.braced); for (const j of held) { j.brace(true); j.body.setLinvel(ZERO, false); j.body.setAngvel(ZERO, false); } let awake = 1, steps = 0, out = false; this.pace(1 / 120); this.stirred = null;
    for (let i = 0; i < 130 && awake; i++) {
      w.step(this.queue); steps++; if (i < 30 || i % 6) continue; awake = this.stirring(busy); if (awake <= FEW) continue; if (!busy.length) break;
      if (!out && i > 35 && awake > 20 + 3 * busy.length) { out = true; steps += this.sitOut(busy); awake = busy.length; }        // the few that are still on their way go on alone. (Rapier lists them as awake only after the next step)
    }
    if (awake > FEW) { steps += this.sitOut(busy); awake = busy.length; for (let i = 0; i < 12 && awake; i++) { w.step(this.queue); steps++; awake = this.stirring(busy); } }
    this.stirred = null; this.queue.clear(); this.settled = (this.settled ?? 0) + steps;
    for (const j of held) if (!this.leanedOn(j)) j.brace(false); for (const j of joints) j.writeBody(false);                                                      // back on its rail, in case something leaned on it
    for (const p of props) { this.read(p); p.p0.copy(p.p1); p.q0.copy(p.q1); this.active.add(p); p.awake = false; }        // drawn once, if it really moved
  }
  /** A closed door or drawer that loose things lie against stays held, as Joint.pressed() would do it after a moment: until it is used or hit. */
  leanedOn(j) {
    if (!(j.atClosed || j.locked) || j.live || j.hand || j.motor || j.owner.body || j.v !== 0) return false; let yes = false;
    for (let i = 0; i < j.body.numColliders() && !yes; i++) this.world.contactPairsWith(j.body.collider(i), (c) => { yes ||= this.recs.get(c.handle)?.kind === 'prop'; }); return yes;
  }
  /**
   * How many bodies are awake; list gets those that really move: faster than a few millimetres per second, or turning so that their edge does that,
   * now or when it was last asked. What rocks stands still for a moment wherever it turns back.
   */
  stirring(list) {
    const before = this.stirred, now = this.stirred = new Set(); let n = 0; list.length = 0;
    this.world.forEachActiveRigidBody((b) => {
      n++; const l = b.linvel(_l), a = b.angvel(_t), r = b.userData?.radius ?? 0.1, moves = l.x * l.x + l.y * l.y + l.z * l.z > STILL * STILL || (a.x * a.x + a.y * a.y + a.z * a.z) * r * r > STILL * STILL;
      if (moves) now.add(b.handle); if (moves || before?.has(b.handle)) list.push(b);
    }); return n;
  }
  /**
   * More time than a body needs to fall asleep passes, and nothing moves meanwhile: everything that is awake is locked as if it were nailed down, so its contacts stay and its clock
   * runs. (Without the locks a long step pushes thin packets that touch each other off their shelf.) What is under way gets its speed back afterwards
   * and is awake again, with a new clock; everything else sleeps then.
   */
  sitOut(busy) {
    const w = this.world, g = w.gravity, passes = w.numSolverIterations /* everything is nailed down: one pass is enough */, step = Object.getPrototypeOf(w).step, kept = busy.map((b) => [b, { ...b.linvel() }, { ...b.angvel() }]), props = []; let n = 0, awake = 1;       // the step of the class: tumble.js hangs rolling and soft seats on w.step, those are forces of an ordinary step
    w.forEachActiveRigidBody((b) => { if (b.isDynamic() && !b.userData?.joint && b.effectiveInvMass().x) props.push(b); });        // what is locked already (keys on their hook) stays so, and the doors are
    for (const [b] of kept) { b.setLinvel(ZERO, false); b.setAngvel(ZERO, false); }
    for (const b of props) { b.setLinvel(ZERO, false); b.setAngvel(ZERO, false); b.lockTranslations(true, false); b.lockRotations(true, false); }      // locked it still goes on with the speed it has: 9 mm/s were 3 mm in a stack of plates (28 Dec)
    try { w.gravity = ZERO; w.timestep = LONG; w.numSolverIterations = 1; for (; n < 8 && awake; n++) { step.call(w, this.queue); awake = 0; w.forEachActiveRigidBody(() => awake++); } }
    finally { w.gravity = g; w.timestep = 1 / 120; w.numSolverIterations = passes; for (const b of props) { b.lockTranslations(false, false); b.lockRotations(false, false); } }
    for (const [b, l, a] of kept) { b.setLinvel(l, true); b.setAngvel(a, true); } return n;
  }
  movingAncestor(node) { for (let n = node.parent; n; n = n.parent) if (this.byNode.has(n)) return n; return null; }

  desc(parts, mat, hs, group, forceT) {
    const R = this.R, d = applyMaterial(R, descOf(R, parts), mat, hs).setCollisionGroups(group);
    if (forceT !== undefined) d.setActiveEvents(R.ActiveEvents.CONTACT_FORCE_EVENTS).setContactForceEventThreshold(forceT);
    return d;
  }
  rec(collider, r) { r.id ||= this.nextId++; this.recs.set(collider.handle, r); (r.colliders ??= []).push(collider); return r; }

  *staticSteps(node, owner, room) {
    const part = yield* colSteps(this.R, node, new THREE.Matrix4()); if (!part) return;
    const hsNode = this.hsAncestor(node.parent) ?? owner.hsNode, mat = hsOf(node).mat ?? hsOf(hsNode).mat ?? this.guessMat(node);
    const c = this.world.createCollider(this.desc([part], mat, hsOf(node), GROUPS.static).setDensity(0), this.ground); return this.rec(c, { kind: 'static', node: hsNode ?? node.parent ?? node, mat, room, body: null });
  }
  *pickSteps(node, owner, room) {
    const b = owner.body, inv = b ? this.bodyInv(b) : new THREE.Matrix4(), { parts } = yield* pickSteps(this.R, ownMeshes(node), inv);
    const c = this.world.createCollider(descOf(this.R, parts).setSensor(true).setDensity(0).setCollisionGroups(GROUPS.pick), b ?? this.ground); return this.rec(c, { kind: 'pick', node, mat: hsOf(node).mat ?? 'plastic', room, body: b ?? null });
  }
  hsAncestor(node) { for (let n = node; n; n = n.parent) if (n.userData?.hs) return n; return null; }
  /** Static colliders carry no material: read it from the render material names nearby. */
  guessMat(node) {
    const name = (hsOf(node.parent).mat ?? '') + ' ' + (node.parent?.name ?? '') + ' ' + (node.parent?.userData?.asset ?? '');
    if (/rug|carpet|sofa|cushion|mattress|bed|curtain|towel/i.test(name)) return 'fabric'; if (/tile|stone|counter|concrete|slab|driveway|patio|marble|quartz|brick/i.test(name)) return 'stone'; if (/glass|window|mirror/i.test(name)) return 'glass'; if (/steel|metal|fridge|oven|range|sink|washer|dryer/i.test(name)) return 'metal_thin'; if (/grass|lawn|bush|hedge/i.test(name)) return 'food_soft';
    return 'wood';
  }
  bodyInv(b) { const t = b.translation(), r = b.rotation(); return new THREE.Matrix4().compose(new THREE.Vector3(t.x, t.y, t.z), new THREE.Quaternion(r.x, r.y, r.z, r.w), new THREE.Vector3(1, 1, 1)).invert(); }

  addJoint(node, hs, owner, room) { return drain(this.jointSteps(node, hs, owner, room)); }
  *jointSteps(node, hs, owner, room) {
    const sign = opensBackwards(hs) ? -1 : 1, axis = axisOf(hs.axis).clone().multiplyScalar(sign), inv = poseOf(node).invert(), meshes = ownMeshes(node), kids = []; node.traverse((n) => { if (n !== node && n.isMesh && !isCol(n)) kids.push(n); });
    const onMoving = !!owner.body, authored = ownCols(node), shape = !meshes.length ? null : hs.joint === 'slide' && !CONTROL_FEEL.has(hs.feel) ? 'tray' : 'hull';
    let { parts, b, far } = yield* jointSteps(this.R, meshes.length ? meshes : kids, inv, axis, authored.length ? null : shape);
    const size = Math.max(...b.h) * 2, along = Math.abs(axis.x) * b.h[0] * 2 + Math.abs(axis.y) * b.h[1] * 2 + Math.abs(axis.z) * b.h[2] * 2;
    const big = !CONTROL_FEEL.has(hs.feel) && size > SMALL_JOINT, panel = hs.joint === 'hinge' || (hs.joint === 'rotary' && far > 0.12 && !hs.detents);
    const mode = big && !onMoving && (panel || hs.joint === 'slide') ? 'body' : big && onMoving && hs.joint === 'slide' ? 'linked' : 'control';
    // face area that decides the mass: a door leaf, or the width times the depth of a drawer
    const extent = hs.joint === 'slide' ? along * Math.max(Math.abs(axis.x) > 0.5 ? 2 * b.h[2] : 2 * b.h[0], 0.05) : far * Math.max(along, 0.02);
    if (authored.length) { parts = yield* colsSteps(this.R, node, authored); if (!parts.length) ({ parts } = yield* jointSteps(this.R, meshes, inv, axis, shape)); }
    const j = new Joint(this, node, { hs, axis, sign, owner: { body: owner.body ?? null, node: owner.node }, arm: far, extent, com: new THREE.Vector3(...b.c), parts, mode });
    j.id = this.nextId++; j.room = room; j.parentJoint = owner.joint ?? null; j.bc = new THREE.Vector3(...b.c); j.bh = new THREE.Vector3(...b.h); j.hsNode = node;
    owner.joint?.children.push(j); this.list.push(j); if (j.parentJoint && j.feel.name === 'lever_handle') j.parentJoint.lever ??= j;
    const mat = hs.mat ?? j.feel.mats?.[0] ?? 'plastic', r = { kind: 'joint', node, joint: j, mat, room, body: null }; j.rec = r; this.byNode.set(node, r);
    if (mode === 'control') {
      j.follow = hs.joint === 'hinge' || hs.joint === 'slide' || size > 0.09;
      const base = j.owner.body ?? this.ground;
      for (const p of parts) { const c = this.world.createCollider(this.desc([{ ...p, pos: { x: 0, y: 0, z: 0 }, rot: { x: 0, y: 0, z: 0, w: 1 } }], mat, hs, GROUPS.control, 0.35).setDensity(0), base); this.rec(c, r); j.colliders.push(c); }
      const f = j.follow; j.follow = true; j.moveColliders(); j.follow = f; r.body = j.owner.body;
      return { ...owner, kind: 'control', hsNode: node, joint: j };
    }
    const body = j.makeBody(this.R, this.world); body.userData = r; r.body = body;
    for (const p of parts) this.rec(this.world.createCollider(this.desc([p], mat, hs, GROUPS.joint).setDensity(0), body), r);
    if (!parts.length) this.report('no shape', new Error(`joint ${node.name} has neither meshes nor col_ children`));
    return { kind: 'joint', body, node, joint: j, hsNode: node };
  }

  /** The record of a loose thing. p, q: where it stands. One place for all, so that all have the same form. */
  propRec({ node, hs, mat, room, body, mass, vol, parts, bc, bh, p, q }) {
    return { kind: 'prop', node, hs, mat, room, body, mass, vol, parts, hollow: parts > 3, breakable: !!hs.breakable, bc, bh, radius: Math.hypot(bh.x, bh.y, bh.z), p0: p.clone(), q0: q.clone(), p1: p.clone(), q1: q.clone(), home: { p: p.clone(), q: q.clone() }, lv: new THREE.Vector3(), wv: new THREE.Vector3(), at: p.clone(), turn: q.clone(), quiet: true, moved: false, placed: false, held: false, children: [], id: 0, colliders: null, groups: null, rested: false, core: null };      // rested: it lies as it did in the finished block, nobody has touched it (image.js)
  }
  /** It lies elsewhere than its node shows. */
  strays(r) { return r.p1.distanceToSquared(r.at) >= QUIET_MOVE || Math.abs(r.q1.dot(r.turn)) <= QUIET_TURN; }
  addProp(node, hs, room = null) { return drain(this.propSteps(node, hs, room)); }
  /** waits (in a build): it is made outside of the simulation, see finishBuild. */
  *propSteps(node, hs, room = null, waits = false) {
    const R = this.R; node.updateWorldMatrix(true, true); const { parts, b: size, apart } = yield* propSteps(R, node, hs, poseOf(node).invert()); if (waits) node.updateWorldMatrix(true, false);
    const pose = poseOf(node), p = new THREE.Vector3(), q = new THREE.Quaternion(); pose.decompose(p, q, _w);
    const vol = parts.reduce((s, x) => s + x.vol, 0), mat = hs.mat ?? 'plastic', mass = Math.max(hs.mass ?? material(mat).density * vol * 0.6, 0.0015), b = size ?? bounds(new Float32Array(parts.flatMap((x) => [x.pos.x - 0.02, x.pos.y - 0.02, x.pos.z - 0.02, x.pos.x + 0.02, x.pos.y + 0.02, x.pos.z + 0.02])));
    // Lifted and tilted by a hair, never the same. Two round things that touch at a distance of exactly zero have no contact in Rapier, and between two
    // exactly parallel faces it may take the middle for the deepest point: then one corner stays without a contact and a stacked plate tips over.
    const rand = rng(this.nextId), dir = rand() * 2 * Math.PI, tilt = 3e-4, bq = _q.set((tilt / 2) * Math.cos(dir), 0, (tilt / 2) * Math.sin(dir), 1).normalize().multiply(q);
    const body = this.world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(p.x, p.y + 1e-4 + 2e-4 * rand(), p.z).setRotation(bq).setSoftCcdPrediction(SOFT_CCD).setLinearDamping(0.02).setAngularDamping(hs.rolls ? 0.12 : 0.25));
    // The parts an author modelled (legs, seat, back) are colliders of their own. Of a compound Rapier keeps the outermost contact points, also those that are
    // still open, and drops touching ones: a chair with raked legs, each back foot on its front edge, rocked on the other edge and walked 7 cm. A dish of
    // thirteen wedges stays one compound, there separate colliders tremble.
    const cols = (apart ? parts.map((x) => [x]) : [parts]).map((l) => this.world.createCollider(this.desc(l, mat, hs, GROUPS.prop, Math.max(0.16, 1.6 * mass * 9.81)).setMass(apart ? (mass * l[0].vol) / vol : mass), body)); body.recomputeMassPropertiesFromColliders?.();
    if (hs.com) { const I = body.principalInertia(), f = body.principalInertiaLocalFrame(); for (const c of cols) c.setDensity(0); body.setAdditionalMassProperties(mass, { x: hs.com[0], y: hs.com[2], z: -hs.com[1] }, { x: I.x, y: I.y, z: I.z }, { x: f.x, y: f.y, z: f.z, w: f.w }, false); }   // known centre of mass (Blender axes)
    const r = this.propRec({ node, hs, mat, room, body, mass, vol, parts: parts.length, bc: new THREE.Vector3(...b.c), bh: new THREE.Vector3(...b.h), p, q });
    if (waits) body.setEnabled(false); body.userData = r; for (const c of cols) this.rec(c, r); this.byNode.set(node, r); this.props.add(r);
    const asset = node.userData?.asset; if (asset && !this.templates.has(asset)) this.templates.set(asset, node);
    return { kind: 'prop', body, node, prop: r, hsNode: node };
  }
  cacheParent(r) { const par = r.node.parent; r.flat = true; if (par) { par.updateWorldMatrix(true, false); const e = par.matrixWorld.elements; r.flat = Math.abs(e[0] - 1) + Math.abs(e[5] - 1) + Math.abs(e[10] - 1) + Math.abs(e[12]) + Math.abs(e[13]) + Math.abs(e[14]) < 1e-6; r.parInv = r.flat ? null : par.matrixWorld.clone().invert(); r.par = par; } }

  removeRoom(room) {
    if (room === undefined || room === null) return; this.builds.get(room)?.steps.return(); this.builds.delete(room); this.firm.leaves = room; this.image?.rooms.delete(room);      // when it comes again it is built from its nodes: what lay in the finished block is gone
    const stays = new Map();                                                                              // body -> room. Somebody holds a thing, or carried it to another room: it belongs there now, with its lid and its buttons
    for (const p of this.props) if (p.room === room) { const now = p.held ? null : p.moved ? this.sys.world?.roomAt?.(p.p1) ?? room : room; if (now !== room) { p.room = now; stays.set(p.body, now); if (p.node.parent !== this.scene) this.toScene(p); } }
    for (const [h, r] of [...this.recs]) if (r.room === room && (r.kind === 'static' || r.kind === 'pick')) { if (stays.has(r.body)) { r.room = stays.get(r.body); continue; } const c = this.world.getCollider(h); if (c) this.world.removeCollider(c, false); this.recs.delete(h); }
    for (const j of [...this.list]) if (j.room === room) { const on = j.owner.body; if (on && stays.has(on)) { j.room = j.rec.room = stays.get(on); if (j.body) stays.set(j.body, j.room); } else this.dropJoint(j); }
    for (const p of [...this.props]) if (p.room === room) { if (p.moved) this.remove(p.node); else this.dropProp(p); }
    this.seats = this.seats.filter((s) => s.room !== room); this.firm.leaves = null;
  }
  /** With everything that hangs on it. */
  dropJoint(j) { const i = this.list.indexOf(j); if (i < 0) return; this.rides.end(j, false, 0); this.firm.gone(j); this.list.splice(i, 1); for (const c of [...j.children]) this.dropJoint(c); const up = j.parentJoint; if (up) { up.children = up.children.filter((c) => c !== j); if (up.lever === j) up.lever = null; } this.byNode.delete(j.node); for (const c of j.rec.colliders ?? []) { this.recs.delete(c.handle); if (j.mode === 'control' && c.isValid()) this.world.removeCollider(c, false); } if (live(j.body)) this.world.removeRigidBody(j.body); j.body = j.rec.body = null; this.stopLoop(j); }      // somebody may still hold the joint: a body that is gone must not be asked again
  dropProp(r) { if (r.riding) this.rides.lose(r); this.firm.lose(r); for (const c of r.colliders ?? []) this.recs.delete(c.handle); for (const j of [...this.list]) if (j.owner.body && j.owner.body === r.body) this.dropJoint(j); if (live(r.body)) this.world.removeRigidBody(r.body); this.byNode.delete(r.node); this.props.delete(r); this.shards.delete(r); this.active.delete(r); r.body = null; }

  // ================================================================ public API
  /** The record of a node or of the nearest part above it: {kind, node, body, joint?, mat, mass?}. */
  recOf(node) { for (let n = node; n; n = n.parent) { const r = this.byNode.get(n); if (r) return r; } return null; }
  jointOf(node) { if (!node) return null; if (typeof node === 'string') return this.joints.byName(node); return this.byNode.get(node)?.joint ?? null; }
  body(node) { const r = this.byNode.get(node) ?? this.recOf(node); return r?.body ?? null; }
  /** Nearest solid thing on a ray. exclude: node, or array of nodes. */
  raycast(origin, dir, max = 10, { exclude, sensors = false, filter } = {}) {
    if (this.unsettled.size) this.settle(); const R = this.R, ex = exclude ? new Set([].concat(exclude).map((n) => this.recOf(n) ?? n)) : null, d = _v.copy(dir).normalize(), ray = new R.Ray({ x: origin.x, y: origin.y, z: origin.z }, { x: d.x, y: d.y, z: d.z });
    const h = this.world.castRayAndGetNormal(ray, max, true, sensors ? undefined : R.QueryFilterFlags.EXCLUDE_SENSORS, GROUPS.ask, undefined, undefined, ex || filter ? (c) => { const r = this.recs.get(c.handle); return !!r && !(ex && (ex.has(r) || ex.has(r.node))) && (!filter || filter(r)); } : undefined);
    if (!h) return null; const r = this.recs.get(h.collider.handle), t = h.timeOfImpact;
    return { node: r?.node ?? null, point: new THREE.Vector3(origin.x + d.x * t, origin.y + d.y * t, origin.z + d.z * t), normal: new THREE.Vector3(h.normal.x, h.normal.y, h.normal.z), distance: t, body: r?.body ?? null, rec: r ?? null, collider: h.collider };
  }
  /** New prop at runtime from an asset that is already in the house. */
  spawn(assetId, position, quaternion = null, parent = null) {
    let node = null; try { node = this.sys.world?.spawn?.(assetId, parent ?? undefined) ?? null; } catch (e) { this.report('spawn ' + assetId, e); }
    if (!(node instanceof THREE.Object3D)) { const t = this.templates.get(assetId); if (!t) return null; node = t.clone(true); node.visible = true; (parent ?? this.scene).add(node); }
    if (!node.parent) (parent ?? this.scene).add(node);
    node.position.copy(position); if (quaternion) node.quaternion.copy(quaternion); if (node.parent !== this.scene) { node.updateWorldMatrix(true, false); }
    return this.adopt(node) ? node : null;
  }
  /** Makes a node built by code a loose thing. Its hs (userData.hs) should have {prop:true, mass, mat, collider}. */
  adopt(node) {
    if (this.byNode.has(node)) return this.byNode.get(node); node.updateWorldMatrix(true, true); const hs = hsOf(node), o = this.addProp(node, hs, null); if (!o) return null;
    for (const c of node.children) this.addUnder(c, o); o.prop.placed = true; this.cacheParent(o.prop); try { this.sys.world?.adopt?.(node); } catch { /* optional */ } return o.prop;
  }
  addUnder(node, owner) { if (isCol(node)) return; const hs = hsOf(node); let next = owner; if (hs.joint && !this.byNode.has(node)) next = this.addJoint(node, hs, owner, null) ?? owner; for (const c of node.children) this.addUnder(c, next); }
  /** Takes a prop out of the world. keepNode: leave the drawing in the scene. */
  remove(node, { keepNode = false } = {}) {
    const r = this.byNode.get(node); if (r?.kind === 'prop') { this.wakeAround(r.body, 0.04); if (r.held) this.sys.grab?.drop?.(); this.dropProp(r); } else if (r?.joint) this.dropJoint(r.joint);
    if (!keepNode) { try { this.sys.world?.release?.(node); } catch { /* optional */ } node.removeFromParent(); }
  }
  /** Moves a prop without speed. */
  place(node, position, quaternion) { const r = this.byNode.get(node); if (!r?.body) return; r.body.setTranslation(position, true); if (quaternion) r.body.setRotation(quaternion, true); r.body.setLinvel({ x: 0, y: 0, z: 0 }, true); r.body.setAngvel({ x: 0, y: 0, z: 0 }, true); this.read(r); r.p0.copy(r.p1); r.q0.copy(r.q1); this.active.add(r); }
  /** fn({other, impulse, point, normal, speed}) for every noticeable hit of this node. Returns an unsubscribe function. */
  contacts(node, fn) { const r = this.byNode.get(node) ?? this.recOf(node) ?? node; let s = this.watch.get(r); if (!s) this.watch.set(r, (s = new Set())); s.add(fn); return () => s.delete(fn); }
  /** Water volume for buoyancy. v: {contains(x, z): boolean, level(): world y, bottom: world y, density = 1000}. Returns remove(). */
  addWater(v) { this.water.add(v); return () => this.water.delete(v); }
  /** Push at a world point, N s. */
  impulse(node, imp, point) { const r = this.byNode.get(node) ?? this.recOf(node); if (!live(r?.body)) return; if (r.joint) r.joint.wake(); if (point) r.body.applyImpulseAtPoint(imp, point, true); else r.body.applyImpulse(imp, true); }
  /** Nodes of props whose centre is in a box in the frame of `node` (drawer contents, things in a basket). */
  inside(center, half, fn) { for (const r of this.near(center, half)) if (r.kind === 'prop') fn(r); }
  /** Records whose colliders touch a world box. Collected first: Rapier must not be changed from inside its own callbacks. */
  near(center, half) { const out = new Set(); this.world.collidersWithAabbIntersectingAabb({ x: center.x, y: center.y, z: center.z }, half, (c) => { const r = this.recs.get(c.handle); if (r) out.add(r); return true; }); return out; }

  /** Wakes everything around a body: things modelled with a hair of clearance have no contact yet and would float. */
  wakeAround(body, margin = 0.03) {
    const r = body?.userData; if (!r || !live(body)) return; const j = r.joint, half = this.around(body, margin); if (!half) { body.wakeUp(); return; } if (this.arriving.length) this.comeNow(_c, half);
    body.wakeUp(); const doors = []; for (const o of this.near(_c, half)) { if ((o.kind === 'prop' || o.kind === 'shard') && o.body && o.body.isSleeping()) o.body.wakeUp(); else if (o.kind === 'joint' && o.joint !== j && o.joint.braced && !o.joint.atClosed) doors.push(o.joint); }
    for (const d of doors) d.wake();          // a door that this thing kept from closing
  }
  /**
   * A door or a drawer begins to move: what touches it or is a hair away from it wakes, and Rapier wakes everything that hangs together with that. wakeAround() took everything within 3 cm of its box:
   * the narrow door of the oils woke 41 plates in the drawers beside it, 40 ms a step instead of 1. Only what has a point of contact counts (closer than 2 mm): Rapier lists every pair whose boxes meet, and a bulb of garlic
   * beside the larder pull-out woke 46 packages that way. What the moving part reaches later is woken by Rapier itself.
   */
  wakeOn(body) {
    if (this.arriving.length) { const half = this.around(body, 0.03); if (half) this.comeNow(_c, half); } const own = body.userData?.joint, l = []; let mine = null, n = 0; const points = (m) => { n += m.numContacts(); }, touches = (c) => { n = 0; this.world.contactPair(mine, c, points); return n > 0; };
    for (let i = 0; i < body.numColliders(); i++) this.world.contactPairsWith((mine = body.collider(i)), (c) => { const o = this.recs.get(c.handle); if (o && o.body !== body && !o.riding && !o.firm && ((o.kind === 'prop' || o.kind === 'shard') || (o.joint && o.joint !== own && o.joint.braced && !o.joint.atClosed)) && touches(c)) l.push(o); });
    body.wakeUp(); for (const o of l) if (o.joint) o.joint.wake(); else if (o.body?.isSleeping()) o.body.wakeUp();
  }
  /** World box around the body of a joint or a loose thing: its middle in _c, gives back half its size. */
  around(body, margin) {
    const r = body.userData, j = r.joint, c = j ? j.bc : r.bc, h = j ? j.bh : r.bh; if (!c) return null;
    const t = body.translation(), q = body.rotation(); _q.set(q.x, q.y, q.z, q.w); _c.copy(c).applyQuaternion(_q).add(t); const half = { x: 0, y: 0, z: 0 };
    for (const [k, a] of [['x', _v.set(h.x, 0, 0)], ['y', _w.set(0, h.y, 0)]]) { a.applyQuaternion(_q); half.x += Math.abs(a.x); half.y += Math.abs(a.y); half.z += Math.abs(a.z); }
    _v.set(0, 0, h.z).applyQuaternion(_q); half.x += Math.abs(_v.x) + margin; half.y += Math.abs(_v.y) + margin + (j ? 0.06 : 0.02); half.z += Math.abs(_v.z) + margin; return half;
  }

  // ================================================================ step
  /** One step of h seconds. pace: how much longer the person moves in it, when the pictures are so slow that the world falls behind (core/loop.js). */
  fixed(h = 1 / 60) {
    if (this.unsettled.size) this.settle(); const w = this.world;
    const act = this.stepped, calm = !this.awake && this.changes.n === this.seen; act.length = 0;       // calm: no body was awake after the last step and nobody touched one since, so there is no need to ask each of them
    for (const j of this.list) if (calm ? !j.live : j.idle) j.slept = true; else { if (j.slept) { j.slept = false; j.stirred(); } j.pre(h); act.push(j); }
    if (this.builds.size || this.arriving.length) this.bringContents(act);
    this.player?.fixed(h * (this.sys.loop?.pace ?? 1));
    if (this.water.size) this.buoyancy(h);
    this.firm.before(h, act); if (this.arriving.length) this.arrive(); const was = this.stepCount, c = this.changes; if (c.back.length) this.hush(c.back.splice(0)); this.ticks += h * TICK; this.grew = Math.max(1, Math.round(this.ticks) - this.stepCount); this.stepCount += this.grew; if (act.length || this.awake || this.weights.length || c.n !== this.seen || (c.moved !== this.seenMoved && ++this.skipped >= CALM)) this.stepWorld(act, h); if (this.rides.size) this.rides.step(h);
    if (this.toBreak.length) { const list = this.toBreak.splice(0); for (const x of list) { try { this.shatter(x.r, x.point, x.impulse); } catch (e) { this.report('break', e); } } }
    if (Math.floor(was / 600) !== Math.floor(this.stepCount / 600)) for (const [k, p] of this.pairs) if (this.stepCount - p.step > 240) this.pairs.delete(k);
  }
  /** Once in n/120 s: a step may be two or three ticks long, so nobody may wait for one certain number (stepCount % n). */
  every(n) { return Math.floor(this.stepCount / n) !== Math.floor((this.stepCount - this.grew) / n); }
  stepWorld(act, h) {
    const w = this.world, most = this.sys.loop?.due > 1 ? SLOW_CROWD : CROWD, n = this.awake > most && this.stepCount - this.lively < 0.25 * TICK && !this.fine ? 1 : Math.max(1, Math.ceil(h / FINE - 0.25)), full = n === 1 && this.awake > MANY ? 8 : 12; this.skipped = 0; this.changes.quiet = 0; this.seen = this.changes.n; this.seenMoved = this.changes.moved; if (full !== this.full || Math.abs(w.timestep - h / n) > 1e-7) { this.full = full; this.pace(h / n); } this.h = h / n;
    // What was heard in the first piece is told at once (the queue only keeps the last one) and the speeds are read again, so that a hit in the second is judged by how the things move by then.
    // The guard of behaviors/tumble.js looks at them as well: things that were pressed into each other fly apart in the first piece, and in the second their speed would break the crockery (test/tumble.stack.test.mjs).
    // When something broke, the second piece waits for the next step: broken glass goes after the step, and what flew through it would bounce off a pane that is no longer there (test/panes.test.mjs).
    this.pieces = 1; if (this.weights.length) this.press(this.h); w.step(this.queue);
    for (let i = 1; i < n; i++) { this.queue.drainContactForceEvents(this.heard); if (this.toBreak.length || this.panes?.todo.length) break; for (const r of this.moving) if (r.body) { if (r.mass && !r.free) this.sys.tumble?.guard?.(r); this.swift(r); } this.pieces++; if (this.weights.length) this.press(this.h); w.step(this.queue); } this.weights.length = 0;
    for (const j of act) j.post(h);
    this.queue.drainContactForceEvents(this.heard);
    for (const r of this.active) r.awake = false;
    const moving = this.moving; moving.length = 0; this.awake = 0; w.forEachActiveRigidBody(this.counted);
    for (const r of moving) if (r.body) this.track(r);
  }
  /** A steady force on a body for the coming step, newtons at a point in the world. As one push at its start a cushion under a person trembled and crept away with him, 1 cm/s (test/body.move.test.mjs). */
  weigh(body, f, at) { this.weights.push({ body, r: body.userData, f: { x: f.x, y: f.y, z: f.z }, at: { x: at.x, y: at.y, z: at.z } }); }
  press(h) { for (const { body, r, f, at } of this.weights) if (r.body === body) body.applyImpulseAtPoint({ x: f.x * h, y: f.y * h, z: f.z * h }, at, true); }
  /** How fast a loose thing moves now. */
  swift(r) { const l = r.body.linvel(_l), a = r.body.angvel(_t); r.lv.set(l.x, l.y, l.z); r.wv.set(a.x, a.y, a.z); }
  /** Nothing moved in the last step and nobody changed anything since: no step is computed. */
  get calm() { return !this.stepped.length && !this.awake && this.changes.n === this.seen; }
  /** Another length of the world step. The solver gets its iterations by the time, so contacts are as hard at every rate. */
  pace(h) { this.world.timestep = h; this.world.numSolverIterations = Math.min(this.full, Math.max(4, Math.round(h * ITERATIONS))) + EXTRA; }
  /** Kept for callers that think of it as one step. */
  step(h) { this.fixed(h); }

  track(r) {
    const b = r.body; r.awake = true; r.rested = false; this.active.add(r);
    r.p0.copy(r.p1); r.q0.copy(r.q1); this.read(r);
    const l = b.linvel(_l), av = b.angvel(_t); r.lv.set(l.x, l.y, l.z); r.wv.set(av.x, av.y, av.z); const s = r.lv.length(); r.speed = s; if (s > LIVELY) this.lively = this.stepCount;
    if (r.ccd ? s < CCD_OFF : s > CCD_ON) b.enableCcd((r.ccd = !r.ccd));
    if (s > 24) b.setLinvel({ x: (l.x * 24) / s, y: (l.y * 24) / s, z: (l.z * 24) / s }, true);
    if (r.breakable && (s > 1.6 || r.held) && !r.job) this.prepare(r);          // its pieces are worked out in portions from the moment somebody has it in the hand: all at once, when it hits the floor, was one step of 330 to 690 ms (28 Dec)
    if (r.p1.y < -8) { if (r.kind === 'shard') { this.forget(r); return; } this.place(r.node, r.home.p, r.home.q); }
  }
  read(r) { const t = r.body.translation(_t), q = r.body.rotation(_r); r.p1.set(t.x, t.y, t.z); r.q1.set(q.x, q.y, q.z, q.w); }
  forget(r) { this.dropProp(r); r.node.removeFromParent(); r.node.traverse((n) => { if (n.isMesh && r.kind === 'shard') n.geometry.dispose(); }); }

  onForce(e, h) {
    const a = this.recs.get(e.collider1()), b = this.recs.get(e.collider2()); if (!a || !b || a === b) return;
    const J = e.totalForceMagnitude() * h, ctl = a.kind === 'joint' && a.joint.mode === 'control' ? a : b.kind === 'joint' && b.joint.mode === 'control' ? b : null;
    if (ctl) { const o = ctl === a ? b : a; e.totalForce(_v); _v.multiplyScalar(ctl === a ? -1 : 1); if (o.body) { const t = o.body.translation(); ctl.joint.touched(_v, _w.set(t.x, t.y, t.z)); } }
    const key = a.id < b.id ? a.id * 1048576 + b.id : b.id * 1048576 + a.id; let p = this.pairs.get(key); if (!p) this.pairs.set(key, (p = { J: 0, step: -99, last: -99 }));
    const gap = this.stepCount - p.step, rest = gap > 6 ? 0 : p.J, spike = J - rest; p.J = gap > 6 ? J : p.J + (J - p.J) * (1 - 0.65 ** (h * TICK)); p.step = this.stepCount;
    const ma = a.mass && a.body ? a.mass : Infinity, mb = b.mass && b.body ? b.mass : Infinity, light = Math.min(ma, mb); if (light === Infinity) return;
    if (spike < light * 0.05 || spike < 0.0004) return;
    const c = this.contactPoint(e, a, b), fastest = Math.max(a.lv?.length() ?? 0, b.lv?.length() ?? 0);
    const speed = Math.max(this.closing(a, b, c), Math.min((0.6 * spike) / light, fastest)); if (speed < 0.03) return;            // the second term: a stack that lands together, the hit runs through it
    if (speed > 0.25) for (const r of [a, b]) if (r.kind === 'joint' && r.joint.braced) r.joint.loosen(0.5);                             // something hit a door that others lean on: it may give way
    // what breaks is decided by how fast the two met, how hard the other thing is, and a little by how much momentum stood behind it
    for (const [r, o, m] of [[a, b, ma], [b, a, mb]]) if (r.breakable && m < Infinity && !r.broken) {
      const weight = Math.min(1.8, Math.max(0.6, (spike / (m * speed * 1.28)) ** 0.35)); if (speed * weight * material(o.mat).hard ** 0.75 > (r.limit ??= this.limitOf(r))) { r.broken = true; this.toBreak.push({ r, point: c.point.clone(), impulse: spike }); }
    }
    if (this.stepCount - p.last < 5 || rest * 1.7 > J) return; p.last = this.stepCount;
    if (swallowsBounce(a.mat, b.mat)) this.soften(a, b, c.normal);
    try { this.sys.audio?.impact?.(a.mat, b.mat, spike, c.point); } catch (err) { this.report('audio.impact', err); }
    this.tell(a, b, spike, c, speed); this.tell(b, a, spike, c, speed);
  }
  /** Speed at which two bodies met, from their motion before this step. */
  closing(a, b, c) {
    let v = 0; for (const [r, s] of [[a, 1], [b, -1]]) {
      if (r.joint && r.body === r.joint.body && r.body) { const j = r.joint, l = j.tangentAt(c.point, _w); v += s * _w.dot(c.normal) * l * j.vBefore; }
      else if (r.lv) { _w.copy(c.point).sub(r.p1); _v.crossVectors(r.wv, _w).add(r.lv); v += s * _v.dot(c.normal); }
    }
    return Math.abs(v);
  }
  tell(r, o, impulse, c, speed) { const s = this.watch.get(r); if (!s?.size) return; const ev = { other: o.node, impulse, point: c.point.clone(), normal: c.normal.clone(), speed }; for (const f of s) { try { f(ev); } catch (e) { this.report('contacts callback', e); } } }
  limitOf(r) { const s = r.hs.strength ?? material(r.mat).strength, k = rng(r.id)(); return s * (0.88 + 0.24 * k); }
  contactPoint(e, a, b) {
    const out = (this._cp ??= { point: new THREE.Vector3(), normal: new THREE.Vector3() }), c1 = this.world.getCollider(e.collider1()), c2 = this.world.getCollider(e.collider2()); let found = false;
    if (c1 && c2) this.world.contactPair(c1, c2, (m) => { if (found || !m.numSolverContacts()) return; const p = m.solverContactPoint(0), n = m.normal(); if (p) { out.point.set(p.x, p.y, p.z); out.normal.set(n.x, n.y, n.z); found = true; } });
    if (!found) { const t = (a.mass ? a : b).body.translation(); out.point.set(t.x, t.y, t.z); out.normal.set(0, 1, 0); }
    return out;
  }
  /** A rubber ball on a carpet or a sofa: take most of the bounce out again. */
  soften(a, b, n) { for (const r of [a, b]) if (r.mass && r.body && material(r.mat).rule === 'max') { const l = r.body.linvel(), vn = l.x * n.x + l.y * n.y + l.z * n.z; r.body.setLinvel({ x: l.x - n.x * vn * 0.62, y: l.y - n.y * vn * 0.62, z: l.z - n.z * vn * 0.62 }, true); } }

  buoyancy(h) {
    for (const v of this.water) {
      const level = v.level(), rho = v.density ?? 1000; if (!(level > (v.bottom ?? -Infinity) + 0.002)) continue;
      for (const r of this.active) {
        if (!r.body || !r.awake || !v.contains(r.p1.x, r.p1.z)) continue;
        _q.copy(r.q1); _c.copy(r.bc).applyQuaternion(_q).add(r.p1); const e = Math.abs(_v.set(r.bh.x, 0, 0).applyQuaternion(_q).y) + Math.abs(_v.set(0, r.bh.y, 0).applyQuaternion(_q).y) + Math.abs(_v.set(0, 0, r.bh.z).applyQuaternion(_q).y);
        const f = Math.min(1, Math.max(0, (level - (_c.y - e)) / (2 * e))); r.wet = f; if (f <= 0 || _c.y + e < (v.bottom ?? -Infinity)) continue;
        const l = r.body.linvel(), w = r.body.angvel(), lift = rho * 9.81 * r.vol * f, area = 4 * Math.max(r.bh.x * r.bh.z, r.bh.x * r.bh.y), s = Math.hypot(l.x, l.y, l.z), k = Math.min(0.5 * rho * area * f * (0.35 * s + 0.25) * h, r.mass * 0.35);   // drag, never more than a third of the speed per step
        _w.set(_c.x, _c.y - e * (1 - f) + e * 0.12, _c.z);                                            // lift acts a little above the middle of the wet part: things right themselves
        r.body.applyImpulseAtPoint({ x: 0, y: lift * h, z: 0 }, _w, true); const slow = (1 - 0.05 * f) ** (h * TICK); r.body.applyImpulse({ x: -l.x * k, y: -l.y * k, z: -l.z * k }, true); r.body.setAngvel({ x: w.x * slow, y: w.y * slow, z: w.z * slow }, true);
      }
    }
  }

  // ================================================================ breaking
  fractureKey(r) { const m = ownMeshes(r.node); return m.map((x) => x.geometry.uuid).join('|') + '|' + r.node.getWorldScale(_v).toArray().map((x) => x.toFixed(3)).join(','); }
  /** Starts cutting the shards while the thing is still falling. */
  prepare(r) {
    const key = this.fractureKey(r); let f = this.fractures.get(key); if (!f) {
      const inv = poseOf(r.node).invert(), meshes = ownMeshes(r.node), size = r.radius * 2, cells = Math.round(Math.min(18, Math.max(7, 7 + size * 38)));
      f = { gen: fracture(meshes, inv, { cells, seed: this.fractures.size + 3 }), pieces: null }; this.fractures.set(key, f); this.jobs.push(f);
    }
    r.job = f; return f;
  }
  /** Breaks a thing now, for behaviours (cracking an egg, dropping a vase from code). */
  breakNode(node, point = null, impulse = 1) { const r = this.byNode.get(node); if (r?.kind === 'prop' && !r.broken) { r.broken = true; this.toBreak.push({ r, point: point ?? r.p1.clone(), impulse }); } }
  shatter(r, point, impulse) {
    if (!r.body) return; const f = r.job ?? this.prepare(r); if (!f.pieces) { const x = runFor(f.gen, 1e9); f.pieces = x.value ?? []; this.jobs = this.jobs.filter((j) => j !== f); }
    if (r.held) this.sys.grab?.drop?.();
    this.wakeAround(r.body, 0.04); const R = this.R, l = r.body.linvel(), w = r.body.angvel(), wv = new THREE.Vector3(w.x, w.y, w.z), t = r.p1.clone(), q = r.q1.clone(), com = new THREE.Vector3().copy(r.body.worldCom()), rand = rng(this.stepCount + r.id);
    const total = f.pieces.reduce((s, p) => s + p.volume, 0) || 1, burst = Math.min(1.5, 0.25 + 0.16 * (impulse / r.mass)), made = [];
    this.dropProp(r); r.node.visible = false;
    for (const p of f.pieces) {
      const mass = Math.max(0.0008, (r.mass * p.volume) / total), g = new THREE.Group(); g.name = 'shard'; for (const x of p.parts) { const m = new THREE.Mesh(x.geometry.clone(), x.material); m.castShadow = m.receiveShadow = true; g.add(m); }
      const pos = p.center.clone().applyQuaternion(q).add(t); g.position.copy(pos); g.quaternion.copy(q); this.scene.add(g); const part = hullPart(R, p.points), b = bounds(p.points);
      const out = pos.clone().sub(point); const d = out.length() || 1; out.multiplyScalar(1 / d).multiplyScalar(burst * (0.4 + 0.9 * rand())); out.y = Math.abs(out.y) * 0.7 + 0.1;
      const v = new THREE.Vector3().crossVectors(wv, _v.copy(pos).sub(com)).add(l).multiplyScalar(0.55).add(out);
      const body = this.world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(pos.x, pos.y, pos.z).setRotation(q).setLinvel(v.x, v.y, v.z).setAngvel({ x: (rand() - 0.5) * 14, y: (rand() - 0.5) * 14, z: (rand() - 0.5) * 14 }).setCcdEnabled(true).setLinearDamping(0.05).setAngularDamping(0.5));
      const col = this.world.createCollider(this.desc([part], r.mat, { restitution: undefined }, GROUPS.shard, Math.max(0.06, mass * 20)).setMass(mass), body);
      const s = { kind: 'shard', node: g, hs: {}, mat: r.mat, room: null, body, mass, vol: mass / material(r.mat).density, bc: new THREE.Vector3(...b.c), bh: new THREE.Vector3(...b.h), radius: Math.hypot(...b.h), p0: pos.clone(), q0: q.clone(), p1: pos.clone(), q1: q.clone(), home: { p: pos.clone(), q: q.clone() }, lv: v.clone(), wv: new THREE.Vector3(), at: pos.clone(), turn: q.clone(), quiet: false, moved: true, placed: true, flat: true, par: this.scene };
      body.userData = s; this.rec(col, s); this.shards.add(s); this.active.add(s); made.push(g); try { this.sys.world?.adopt?.(g); } catch { /* optional */ }
    }
    while (this.shards.size > MAX_SHARDS) { let old = null; for (const s of this.shards) if (!s.awake) { old = s; break; } if (!old) old = this.shards.values().next().value; this.forget(old); }
    const speed = impulse / r.mass, ev = { node: r.node, id: r.node.userData?.id, mat: r.mat, point, impulse, speed, shards: made };
    try { this.sys.audio?.play?.(r.mat === 'glass' ? 'break_glass' : 'break_ceramic', { at: point, gain: Math.min(1, 0.45 + speed * 0.08) }); } catch (e) { this.report('audio', e); }
    try { this.sys.fx?.crumbs?.({ at: point.clone(), count: 14, size: 0.0025, speed: burst, material: f.pieces[0]?.parts[0]?.material, kind: r.mat }); } catch (e) { this.report('crumbs', e); }
    this.sys.events?.emit('break', ev); const s = this.watch.get(r); if (s) for (const fn of s) { try { fn({ broken: true, other: null, impulse, point, normal: new THREE.Vector3(0, 1, 0), shards: made }); } catch (e) { this.report('contacts callback', e); } }
    try { this.sys.world?.release?.(r.node); } catch { /* optional */ } r.node.removeFromParent(); return made;
  }

  // ================================================================ joint sounds
  jointPoint(j) { return _c.copy(j.bc).applyQuaternion(j.node.getWorldQuaternion(_q)).add(j.node.getWorldPosition(_w)).clone(); }
  jointSound(j, what, gain) {
    let name = j.feel.sound?.[what]; if (what === 'opening') { if (j.feel.latch) return; name = j.feel.sound?.unlatch; } if (!name) return;
    try { this.sys.audio?.play?.(name, { at: this.jointPoint(j), gain: Math.min(1, gain) }); } catch (e) { this.report('audio.play ' + name, e); }
  }
  jointClosed(j, speed) {
    const p = this.jointPoint(j), s = j.feel.sound ?? {}, hard = Math.max(0, speed - 0.12);
    try { if (s.latch) this.sys.audio?.play?.(s.latch, { at: p, gain: Math.min(1, 0.22 + hard * 0.35) }); if (s.slam && speed > 0.9) this.sys.audio?.play?.(s.slam, { at: p, gain: Math.min(1, (speed - 0.6) * 0.4) }); if (hard > 0.05) this.sys.audio?.impact?.(j.feel.mats?.[0] ?? 'wood', j.feel.mats?.[1] ?? 'wood', j.m * hard, p); } catch (e) { this.report('audio close', e); }
    if (speed > 1.6) this.shake(j, speed);
  }
  jointStop(j, speed) { try { this.sys.audio?.impact?.(j.feel.mats?.[0] ?? 'plastic', j.feel.mats?.[1] ?? 'plastic', j.m * speed * 0.6, this.jointPoint(j)); } catch (e) { this.report('audio stop', e); } }
  /** A slammed door makes the things right next to it tremble. */
  shake(j, speed) { const p = this.jointPoint(j), h = j.arm + 0.35, rand = rng(this.stepCount); for (const r of this.near(p, { x: h, y: 1.2, z: h })) if (r.kind === 'prop' && r.body && r.mass < 1.5 && !r.held) r.body.applyImpulse({ x: (rand() - 0.5) * r.mass * 0.05 * speed, y: r.mass * 0.05 * speed, z: (rand() - 0.5) * r.mass * 0.05 * speed }, true); }
  stopLoop(j) { const l = this.loops.get(j); if (l) { try { l.h?.stop?.(); } catch { /* gone */ } this.loops.delete(j); } }
  rollSounds(dt) {
    for (const j of this.list) {
      if (j.v === 0 && !this.loops.size) continue; const name = j.feel.sound?.move; if (!name) continue; const s = j.v === 0 || j.idle ? 0 : j.edgeSpeed, l = this.loops.get(j);
      if (s > 0.04) { const g = Math.min(1, s / 1.1) * 0.55; if (!l) { let h = null; try { h = this.sys.audio?.loop?.(name, { at: j.node, gain: g, rate: 0.85 + s * 0.3 }); } catch (e) { this.report('audio.loop ' + name, e); } this.loops.set(j, { h, quiet: 0 }); } else { l.quiet = 0; if (l.h) { l.h.gain = g; l.h.rate = 0.85 + Math.min(s, 1.5) * 0.3; } } }
      else if (l) { l.quiet += dt; if (l.h) l.h.gain = 0; if (l.quiet > 0.15) this.stopLoop(j); }
    }
  }

  // ================================================================ frame
  update(dt, alpha = 1) {
    for (const j of this.list) j.show(alpha);
    for (const r of this.active) {
      if (!r.body) { this.active.delete(r); continue; }
      const go = r.awake || r.riding, a = go ? alpha : 1, n = r.node; _v.lerpVectors(r.p0, r.p1, a); _q.slerpQuaternions(r.q0, r.q1, a);
      if (r.quiet) { if (_v.distanceToSquared(r.at) < QUIET_MOVE && Math.abs(_q.dot(r.turn)) > QUIET_TURN) { if (!go) this.rest(r); continue; } r.quiet = false; }
      if (!r.moved && r.p1.distanceToSquared(r.home.p) > 0.25) { r.moved = true; if (n.parent !== this.scene) this.toScene(r); }
      if (n.parent !== r.par) this.cacheParent(r);
      if (r.flat) { n.position.copy(_v); n.quaternion.copy(_q); } else { _m.compose(_v, _q, _w.set(1, 1, 1)).premultiply(r.parInv); _m.decompose(n.position, n.quaternion, _w); }
      if (!n.matrixAutoUpdate) { n.updateMatrix(); n.matrixWorldNeedsUpdate = true; }
      if (!go) { this.rest(r); r.at.copy(r.p1); r.turn.copy(r.q1); r.quiet = true; }
    }
    if (this.jobs.length) { const j = this.jobs[0], x = runFor(j.gen, 2); if (x.done) { j.pieces = x.value ?? []; this.jobs.shift(); } }
    this.rollSounds(dt); this.player?.update(dt, alpha);
  }
  /** Fell asleep: nothing to do until something touches it. */
  rest(r) { r.lv.set(0, 0, 0); r.wv.set(0, 0, 0); r.p0.copy(r.p1); r.q0.copy(r.q1); this.active.delete(r); this.firm.rests(r); }
  /** A prop that travels is drawn from the scene root, so it does not vanish with the room it came from. */
  toScene(r) { this.scene.attach(r.node); this.cacheParent(r); }

  stats() { return { bodies: this.world.bodies.len(), colliders: this.world.colliders.len(), awake: this.active.size, joints: this.list.length, props: this.props.size, shards: this.shards.size }; }
}
