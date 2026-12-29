// The person holding the phone. This file has the legs: walking, stairs, crouching and crawling, jumping and landing, soft ground, climbing, and what
// happens to the things in the way. Sitting and lying: player_seat.js. Doorways, narrow places and doors that open: player_pass.js. The hand with the phone: player_phone.js. What is soft: player_ground.js.
import * as THREE from 'three';
import { GROUPS } from './groups.js';
import { material } from './materials.js';
import { Phone } from './player_phone.js';
import { Seats } from './player_seat.js';
import { Soft } from './player_ground.js';
import { Pass } from './player_pass.js';
import { keepShape } from './units.js';

/** Body: radius, the height under which the feet deal with things (never the body), standing, crouched, on all fours; eye heights to match. Metres. */
const RADIUS = 0.23, STEP = 0.26, FOOT = 0.13, TALL = 1.75, LOW = 1.12, FLAT = 0.6, EYE = 1.68, EYE_LOW = 1.0, EYE_FLAT = 0.47, RADIUS_FLAT = 0.2, STEP_FLAT = 0.12;
const WALK = 1.4, FAST = 2.6, SLOW = 0.75, CRAWL = 0.5, TREAD = 0.267, G = 9.81, WEIGHT = 75;
/** The feet of an ordinary healthy adult rise 0.42 m in a jump from standing. */
const JUMP = Math.sqrt(2 * G * 0.42);
/** Jump keys pressed this long (s) before the feet touch the ground still count, and this long after they left it. */
const EARLY = 0.16, LATE = 0.09;
/** Whoever is stuck a little inside something slides out of it with this speed (m/s). Rapier does it in one step, and the picture jumps. */
const OOZE = 0.9;
/** What hangs on a wall or from the ceiling carries no person. */
const HANGS = /shelf|pendant|chandelier|sconce|lamp|mantel|hood|curtain|mirror|(^|[_/])(tv|vent|fan)([_/]|$)/;
/** Feet that come in below the edge of something soft press it down by at most this share of its depth, the legs fold for the rest. Without it a sofa shoots people into the sky. */
const DEEPEST = 1.1;
/** How high somebody pulls himself up, and up to which height a jump is enough. */
const REACH = 1.12, HOP = 0.62;
/** Things heavier than this only give way when somebody really pushes (holds E or the mouse button, or leans against them for a moment). */
const HEAVY = 7.5;
const UP = new THREE.Vector3(0, 1, 0), DOWN = { x: 0, y: -1, z: 0 }, NOROT = { x: 0, y: 0, z: 0, w: 1 }, clamp = (x, a, b) => (x < a ? a : x > b ? b : x), ease = (t) => t * t * (3 - 2 * t);
/** What is left after h seconds of something that keeps the share k of itself in 1/120 s: the same at every step. FINE: springs of the legs are added up in pieces of this length. */
const left = (k, h) => k ** (h * 120), FINE = 1 / 120;
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _d = new THREE.Vector3(), _e = new THREE.Euler(0, 0, 0, 'YXZ'), _o = new THREE.Vector3(), _n = new THREE.Vector3();

export function createPlayer(phys, sys) {
  const R = phys.R, world = phys.world, FLAGS = R.QueryFilterFlags.EXCLUDE_SENSORS, ASK = GROUPS.playerQuery;
  const collider = world.createCollider(R.ColliderDesc.capsule((TALL - STEP) / 2 - RADIUS, RADIUS).setCollisionGroups(GROUPS.ghost)); collider.own = true;      // see countChanges in units.js
  phys.recs.set(collider.handle, { kind: 'player', node: null, mat: 'fabric', body: null, id: 0 });
  const kcc = world.createCharacterController(0.012); kcc.disableAutostep(); kcc.disableSnapToGround(); kcc.setMaxSlopeClimbAngle(0); kcc.setMinSlopeSlideAngle(0); kcc.setApplyImpulsesToDynamicBodies(false);
  const solid = (r) => !!r && r.kind !== 'player' && (r.kind !== 'prop' || (!r.held && r.mass > 1.2 && r.radius > 0.09));
  /** Is the box of a thing (from its pictures) as high as what one bumps into? If not it says nothing about it. */
  const boxed = (r) => (r.boxed ??= !!r.bh && !(r.colliders ?? []).some((c) => (c.translationWrtParent?.()?.y ?? 0) > r.bc.y + r.bh.y + 0.02));
  /** Lies on the floor and ends below the knee: the feet push it along, it never stops anybody. */
  const small = (r) => r.kind === 'prop' && r !== under.rec && r.mass <= HEAVY && boxed(r) && r.p1.y > floorY - 0.1 && r.p1.y + 2 * r.bh.y < floorY + 0.42;
  /** A mat, a newspaper: whoever stands on it holds it down with his weight, it does not slide away under him and nobody kicks it along. */
  const flat = (r) => r.kind === 'prop' && r.bh?.y < 0.025 && boxed(r) && !r.hs?.casters && !r.hs?.rolls;
  /** A coat on its hanger, a towel: one brushes past it, it sways, it neither stops anybody nor comes off its hook for that. */
  const cloth = (r) => r.kind === 'prop' && r.mat === 'fabric' && !!r.hs?.hang && r.mass <= 3;
  const blocks = (c) => { const r = phys.recs.get(c.handle); return solid(r) && !small(r) && !cloth(r); }; let skipped = null, strides = false; const others = (c) => { const r = phys.recs.get(c.handle); return r !== skipped && solid(r) && !(strides && kicked(r)); };
  /** Whoever walks pushes a stool or a basket along with his feet: until 28 Dec he stepped onto it, rode along on it and went up and down by 0.38 m. He stands on it when he comes from above. */
  const kicked = (r) => small(r) && r.p1.y + 2 * r.bh.y > floorY + 0.07;

  const p = {
    enabled: true, position: new THREE.Vector3(5.8, 0, 1.2), velocity: new THREE.Vector3(), yaw: 0, pitch: 0, grounded: true, seated: null, crouch: 0, crawl: 0, lean: 0,
    /** Eye position, updated every frame. */
    eye: new THREE.Vector3(5.8, EYE, 1.2),
    /** Strength of the hand-held camera motion, 0 = off (tripod), 1 = natural. */
    handheld: 1, sensitivity: 1, speed: 0, collider,
    /** While something turns the view or holds the mouse (drag, rotate, sheets), looking around is off. */
    lookLocked: false, frozen: false,
    /** 0..1: hands are busy, walk a little slower (set by interact). */
    handling: 0,
  };
  const prev = new THREE.Vector3().copy(p.position), phone = new Phone(), soft = new Soft(phys);
  let height = TALL, step = STEP, radius = RADIUS;                                     // of the body now
  let floorY = p.position.y, soft1 = floorY, soft2 = floorY, eyeY = floorY, eyePrev = floorY;   // ground under the feet; the same smoothed over stairs; and what the knees make of it
  let vy = 0, rise = 0, phase = 0, lastStep = 0, clock = 0, moveX = 0, moveY = 0, lastYaw = 0, lastPitch = 0, effort = 0, bow = 0;
  const under = { rec: null, x: 0, z: 0 }, wish = new THREE.Vector3(), push = new THREE.Vector3(), capPos = new THREE.Vector3(), touching = [];
  // legs: a spring that lets the eyes sink below their normal height. x metres down, w stiffness, z damping
  const knee = { x: 0, v: 0, w: 14, z: 1 };
  // soft ground: how deep the feet are in it, and how fast they go down
  const give = { row: null, x: 0, v: 0, bottom: 0, pressed: -9, shown: 0 };
  const jump = { wish: -9, dip: 0, off: 0, aim: null, from: 0, air: 0, left: 0, hard: 0, to: null, steady: -9 };
  let climb = null, blocked = 0, lying = 0, leanOn = null, leanT = 0, leanSeen = -99, propped = -99, stuck = -99, sag = 0, seed = 7;
  const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };

  // ================================================================ asking the world
  /** The capsule hangs `step` above the feet; a small flat foot finds the ground. Stairs, thresholds and rugs never touch the capsule. */
  const centre = (o, x = p.position.x, y = floorY, z = p.position.z) => o.set(x, y + (height + step) / 2, z);
  // asked in every step: the shapes are handed to Rapier once, the answers are written into the same two objects
  const foot = keepShape(new R.Cylinder(0.01, FOOT)), toe = keepShape(new R.Cylinder(0.01, 0.09)), head = keepShape(new R.Ball(0.15)), shapes = new Map(), spot = () => ({ x: 0, y: 0, z: 0 });
  const met = { collider: null, time_of_impact: 0, witness1: spot(), witness2: spot(), normal1: spot(), normal2: spot() }, plumb = new R.Ray(_v, DOWN);
  /** Height of what lies under a point, at most `depth` below `from`. thin: a ray instead of a foot. -> {y, rec} (reused) or null */
  function floorAt(x, z, from, depth, skip = null, thin = false, shape = foot) {
    skipped = skip; _v.set(x, from, z); let y = null, c = null;
    if (!thin) { const hit = world.castShape(_v, NOROT, DOWN, shape, 0, depth, true, FLAGS, ASK, undefined, undefined, others, met); if (hit && hit.time_of_impact > 1e-4) { y = from - hit.time_of_impact - 0.01; c = hit.collider; found.x = hit.witness1.x; found.z = hit.witness1.z; } }
    if (y === null) { const hit = world.castRay(plumb, depth, true, FLAGS, ASK, undefined, undefined, others); if (!hit) return null; if (hit.timeOfImpact < 1e-4) return null; y = from - hit.timeOfImpact; c = hit.collider; found.x = x; found.z = z; }
    found.y = y; found.rec = phys.recs.get(c.handle) ?? null; return found;
  }
  const found = { y: 0, rec: null, x: 0, z: 0 };
  function ground() { strides = p.grounded && !!pass; try { return feet(); } finally { strides = false; } }
  function feet() {
    const top = floorY + step + 0.03, f = floorAt(p.position.x, p.position.z, top, 1.2); under.rec = f?.rec ?? null; if (!f) return inside(p.position.x, top, p.position.z) ? floorY : -Infinity;       // the feet are inside something: they stay up until the body has slid out of it, or they would go through the floor
    const y = f.y, x = f.x, z = f.z, mid = floorAt(p.position.x, p.position.z, y + 0.05, 0.07, null, true);
    if (mid) { under.x = p.position.x; under.z = p.position.z; } else { under.x = x; under.z = z; } return Math.abs(y - floorY) < 1e-4 ? floorY : y;                       // the last digits of a cast are noise, and the camera has to stop exactly
  }
  /** Would a body of this height fit there? skip: a record that does not count. */
  function fits(x, y, z, h, skip = null) {
    const flat = h < 0.9, st = flat ? STEP_FLAT : STEP, r = (flat ? RADIUS_FLAT : RADIUS) + 0.01, key = Math.round(h * 100); let s = shapes.get(key); if (!s) shapes.set(key, (s = keepShape(new R.Capsule(Math.max((h - st) / 2 - r, 0.005), r))));
    skipped = skip; return !world.intersectionWithShape(_v.set(x, y + (h + st) / 2, z), NOROT, s, FLAGS, ASK, undefined, undefined, others);
  }
  /** What a walking body (0.34 m wide) meets there, from the knees up: 0 nothing, 1 something light that gives way, 2 something that stays. own: a chair that slides away. over: one leg after the other over a rim. */
  function meets(x, y, z, low, own = null, over = false) {
    const h = (low ? LOW : TALL) - 0.05, from = over ? HOP : STEP, key = low ? (over ? 'slim, low, over' : 'slim, low') : over ? 'slim, over' : 'slim'; let s = shapes.get(key), light = 0; if (!s) shapes.set(key, (s = keepShape(new R.Capsule(Math.max((h - from) / 2 - 0.17, 0.005), 0.17))));
    return world.intersectionWithShape(_v.set(x, y + (h + from) / 2, z), NOROT, s, FLAGS, ASK, undefined, undefined, (c) => { const r = phys.recs.get(c.handle); if (!solid(r)) return false; if (r !== own && (r.kind !== 'prop' || isHeavy(r))) return true; light = 1; return false; }) ? 2 : light;
  }
  /** Is something above the head between two heights over the feet? */
  function over(x, y, z, from, to) { skipped = null; const hit = world.castShape(_v.set(x, y + from - 0.15, z), NOROT, UP, head, 0, Math.max(to - from, 0.01), false, FLAGS, ASK, undefined, undefined, others, met); return !!hit; }
  /** Is there something solid within `d` metres along a direction? */
  function sweep(from, dir, d, r, skip = null) { let s = shapes.get(-r); if (!s) shapes.set(-r, (s = keepShape(new R.Ball(r)))); skipped = skip; return !!world.castShape(from, NOROT, dir, s, 0, d, false, FLAGS, ASK, undefined, undefined, others, met); }
  /** Is that point in the middle of something? */
  const inside = (x, y, z) => { skipped = null; return !!world.intersectionWithShape(_v.set(x, y, z), NOROT, speck, FLAGS, ASK, undefined, undefined, others); }, speck = keepShape(new R.Ball(0.02));
  function softAt(q) { const f = floorAt(q.x, q.z, q.y + 0.15, 0.5, null, true); return f ? soft.of(f.rec, q) : null; }

  const seats = new Seats({
    p, phys, sys, tall: TALL, low: LOW, eyeTall: EYE, eyeLow: EYE_LOW, fits, floorAt, over, sweep, inside, meets, softAt, hop, shove, steps: strideBy, climbing: () => !!climb, foot: (g) => footfall(g),
    pushing: () => leanSeen > phys.stepCount - 24 && (moveX || moveY) !== 0,
    dent: (at, depth, shape, dir) => press(at, depth, shape, dir),
    put(x, y, z, low) { p.position.set(x, y, z); prev.copy(p.position); floorY = soft1 = soft2 = y; vy = 0; p.grounded = true; give.row = null; push.set(0, 0, 0); p.velocity.set(0, 0, 0); calm(); p.crouch = low ? 1 : 0; p.crawl = 0; posture(); { const d = y + eyeHeight() - p.eye.y; knee.x = clamp(d, 0, eyeHeight() - 0.5); knee.w = knee.x > 0.3 ? 7 : 12; if (d < 0) soft1 = soft2 = y + Math.min(-d, 0.4); } knee.v = 0; eyeY = eyePrev = soft2 - knee.x; collider.setTranslation(centre(_v)); },
  });
  // rooms bring their furniture: places to sit are looked for a little later, one piece per step
  const build = phys.build; phys.build = function* (root, room = null) { yield* build.call(this, root, room); try { seats.furnish(root, room); } catch (e) { sys.report?.('player: seats', e); } };

  // ================================================================ narrow places and doors
  const here = { x: 0, y: 0, z: 0, height, step, radius }, pass = (sys.params?.get?.('no') ?? '').split(',').includes('pass') ? null : new Pass({ phys, R, world, flags: FLAGS, groups: ASK, solid, heavy: (r) => isHeavy(r), at() { here.x = p.position.x; here.y = floorY; here.z = p.position.z; here.height = height; here.step = step; here.radius = radius; return here; } });
  let rubs = 0;                                                                        // seconds he has been held up by something, more or less

  // ================================================================ calls from outside
  const eyeHeight = () => (p.crawl > 0 ? EYE_LOW + (EYE_FLAT - EYE_LOW) * ease(p.crawl) : EYE + (EYE_LOW - EYE) * ease(p.crouch));
  /** Puts the feet at pos. yaw: 0 looks along -z (Blender north), positive turns left; pitch up positive; radians. */
  p.teleport = (pos, yaw, pitch) => {
    seats.drop(); if (dent.node) press(p.position, 0); climb = null; give.row = null; give.x = give.v = 0; calm(); knee.x = knee.v = 0;
    p.position.copy(pos); prev.copy(p.position); p.velocity.set(0, 0, 0); push.set(0, 0, 0); vy = 0; p.speed = 0; rise = 0; floorY = soft1 = soft2 = eyeY = eyePrev = p.position.y; if (yaw !== undefined && yaw !== null) p.yaw = yaw; if (pitch !== undefined && pitch !== null) p.pitch = pitch;
    phone.reset(p.yaw, p.pitch); lastYaw = p.yaw; lastPitch = p.pitch; collider.setTranslation(centre(_v)); p.eye.set(p.position.x, p.position.y + eyeHeight(), p.position.z); p.grounded = true;
  };
  p.look = (point) => { _d.copy(point).sub(p.eye); p.yaw = Math.atan2(-_d.x, -_d.z); p.pitch = Math.atan2(_d.y, Math.hypot(_d.x, _d.z)); };
  p.forward = (o = new THREE.Vector3()) => o.set(-Math.sin(p.yaw) * Math.cos(p.pitch), Math.sin(p.pitch), -Math.cos(p.yaw) * Math.cos(p.pitch));
  /** Sits (or lies) down on a node with {"seat": true}, see player_seat.js. False when nobody can sit there now. */
  p.seat = (node) => { if (node && !seats.active && leanOn && leanSeen > phys.stepCount - 24 && moveY > 0.3 && within(node, leanOn.node)) return true; return seats.sit(node); };   // walking against a heavy chair with E held means pushing it
  p.stand = () => seats.stand();
  /** Sits down on whatever is at a point (edge of a stair, low wall, floor). */
  p.sitAt = (point) => seats.sitAt(point);
  p.lieDown = () => seats.lieDown();
  /** Jumps as with the space bar. */
  p.jump = () => { jump.wish = clock; };
  p.seats = seats;
  /** To the start position of the house (also when somebody falls out of the world). */
  const spawn = (p.spawn = () => { const s = sys.world?.spawnPoint; p.teleport(s?.position ?? _w.set(5.8, 0.05, -1.2), s?.yaw ?? 0, s?.pitch ?? 0); });
  sys.events?.on?.('ready', spawn);
  /** Forgets every jump that was begun or wished for. */
  const calm = () => { jump.dip = jump.off = 0; jump.wish = -9; jump.aim = jump.to = null; };
  const within = (node, root) => { for (let n = node; n; n = n.parent) if (n === root) return true; return false; };

  // ================================================================ every step
  p.fixed = (h) => {
    prev.copy(p.position); eyePrev = eyeY; if (!p.enabled) return; seats.prepare(); const inp = sys.input;
    if (seats.active) { seats.fixed(h, inp); return; } if (climb) { climbing(h); return; }
    const m = inp?.move, busy = p.frozen, wantX = busy ? 0 : m?.x ?? 0, wantY = busy ? 0 : m?.y ?? 0, l = Math.hypot(wantX, wantY), sc = l > 1 ? 1 / l : 1; moveX = wantX * sc; moveY = wantY * sc;
    const low = !busy && !!(inp?.down?.('ControlLeft') || inp?.down?.('KeyC')), fast = !busy && !!(inp?.down?.('ShiftLeft') || inp?.down?.('ShiftRight')), row = give.row;
    crouching(low, h, l > 0.01);
    let top = p.crawl > 0.3 ? CRAWL : p.crouch > 0.5 ? SLOW : fast ? FAST : WALK; top *= (1 - 0.18 * p.handling) * (moveY < 0 ? 0.75 : 1); top *= 1 - 0.55 * onStairs(); if (row) top = Math.min(top * row.slow, 1.25); if (clock < jump.steady) top *= 0.3; if (knee.x > 0.12) top *= 1 - Math.min(0.75, (knee.x - 0.12) * 3);
    const sn = Math.sin(p.yaw), cs = Math.cos(p.yaw), ux = moveX * cs - moveY * sn, uz = -moveX * sn - moveY * cs; wish.set(ux * top, 0, uz * top);
    if (p.grounded && under.rec?.body && seats.fallen.some((s) => s.prop === under.rec)) { const c = under.rec.body.translation(), dx = p.position.x - c.x, dz = p.position.z - c.z, d = Math.hypot(dx, dz); if (d > 0.02) wish.set((dx / d) * 1.1, 0, (dz / d) * 1.1); else wish.set(sn * 1.1, 0, cs * 1.1); }      // nobody balances on a chair that has fallen over: down to the nearer side
    if (jump.to) { const dx = jump.to.x - p.position.x, dz = jump.to.z - p.position.z, d = Math.hypot(dx, dz), v = Math.min(1.5, d * 9); if (d < 0.03 || clock > jump.to.end) { jump.to = null; jump.steady = clock + 0.35; } else wish.set((dx / d) * v, 0, (dz / d) * v); }        // the second foot follows onto what was jumped at
    if (pass?.back(wish)) jump.wish = -9;                                                 // a door comes towards him: out of its way
    leaping(h, ux, uz, l);
    if (p.grounded && jump.off <= 0) { const acc = (l > 0.01 ? (row ? 5 : 8.5) : row ? 7 : 11) * h; _d.set(wish.x - p.velocity.x, 0, wish.z - p.velocity.z); const dl = _d.length(); if (dl > acc) _d.multiplyScalar(acc / dl); p.velocity.x += _d.x; p.velocity.z += _d.z; if (under.rec?.kind === 'prop' && !flat(under.rec) && !jump.to && !row && phys.stepCount - propped > 5) react(under.rec, -_d.x, -_d.z, 0.55 * G * h); }
    else if (!jump.aim && l > 0.01 && !p.grounded) {                                  // in the air there is nothing to push against: a little steering, never more speed than the jump had
      const was = Math.max(Math.hypot(p.velocity.x, p.velocity.z), 0.9); p.velocity.x += ux * 1.7 * h; p.velocity.z += uz * 1.7 * h; const now = Math.hypot(p.velocity.x, p.velocity.z); if (now > was) { p.velocity.x *= was / now; p.velocity.z *= was / now; }
    }
    if (pass) { if (pass.before(h, wish, l > 0.3 && p.grounded && !p.crawl && !jump.to && jump.dip <= 0, rubs)) posture(); }
    // what somebody stands on takes him along, and feels the weight
    const base = p.grounded && under.rec?.body && !flat(under.rec) && (under.rec.kind === 'prop' || under.rec.joint?.mode === 'body') && !under.rec.held ? under.rec : null; let bx = 0, bz = 0;
    if (base) { const at = _o.set(under.x, floorY, under.z), v = base.body.velocityAtPoint(at), s = Math.hypot(v.x, v.z); if (s > 0.02) { const k = Math.min(1, 2 / s); bx = v.x * k; bz = v.z * k; } load(base, at); }
    _v.set((p.velocity.x + push.x + bx + (pass?.x ?? 0)) * h, 0, (p.velocity.z + push.z + bz + (pass?.z ?? 0)) * h); push.multiplyScalar(left(0.9, h));
    const quiet = p.grounded && (row ? give.v === 0 && give.x > 0 && (!base || base.body.isSleeping() || base.lv.lengthSq() < 1e-4) : !base) && !jump.to && l < 0.01 && jump.dip <= 0 && clock - jump.wish > EARLY && Math.hypot(p.velocity.x, p.velocity.z) < 1e-3 && push.lengthSq() < 1e-6;
    if (quiet && !phys.every(12) && phys.stepCount - stuck > 13) { p.speed = 0; effort *= left(0.98, h); if (knee.x || knee.v) bend(h); follow(h, false); if (phys.every(6)) shove(h); return; }   // standing: no need to sweep every step
    kcc.computeColliderMovement(collider, _v, FLAGS, ASK, blocks); const mv = kcc.computedMovement(), y0 = p.position.y, far = Math.hypot(mv.x, mv.z), most = Math.hypot(_v.x, _v.z) + OOZE * h, part = far > most ? most / far : 1, mx = mv.x * part, mz = mv.z * part; let hitHeavy = null; if (part < 0.99) stuck = phys.stepCount;
    for (let i = 0; i < kcc.numComputedCollisions(); i++) { const c = kcc.computedCollision(i), r = c?.collider && phys.recs.get(c.collider.handle); if (r?.body && (r.kind === 'prop' || r.kind === 'joint')) { if (isHeavy(r)) hitHeavy = r; if (pass && r.joint) pass.touch(r.joint, c.witness1 ?? c.witness2, _w.copy(c.normal1).negate(), h, wish); shoveBody(r, c.witness1 ?? c.witness2, _w.copy(c.normal1).negate(), h, wish, inp); } }
    leaning(hitHeavy, h, l); p.position.x += mx; p.position.z += mz;
    upDown(h); collider.setTranslation(centre(capPos));
    const real = Math.hypot(mx - bx * h, mz - bz * h) / h, want = Math.hypot(p.velocity.x, p.velocity.z); p.speed += (real - p.speed) * (1 - left(0.85, h)); blocked = l > 0.01 && real < want * 0.4 ? blocked + h : 0; rubs = l > 0.01 && Math.hypot(mx - bx * h, mz - bz * h) < 0.9 * Math.hypot(wish.x, wish.z) * h && far < 0.97 * Math.hypot(_v.x, _v.z) ? rubs + h : 0;
    if (real < want * 0.8 && (p.grounded || !jump.aim || jump.air > 0.6)) { const k = left(0.7 + 0.3 * Math.max(real / (want || 1), 0.1), h); p.velocity.x *= k; p.velocity.z *= k; }          // whoever jumps onto a bed from right beside it keeps his swing until the feet are over its edge
    rise += ((p.grounded && !row ? clamp((p.position.y - y0) / h, -25, 25) : 0) - rise) * (1 - Math.exp(-h * 3)); bend(h); follow(h, !p.grounded || !!row, p.position.y - y0); shove(h); if (p.grounded) strideBy(p.speed * h);
    if (p.position.y < -12) spawn();
  };

  // ---------------------------------------------------------------- up and down
  /** Falls, lands, sinks into soft things and is thrown back by them. */
  function upDown(h) {
    const on = under.rec, y = ground();
    if (!p.grounded) {
      jump.air += h; if (vy > 0 && over(p.position.x, floorY, p.position.z, height, height + vy * h + 0.03)) { knee.v -= vy; vy = 0; sound('impact', p.eye, 0.4); }                 // the head touches the ceiling
      const to = floorY + (vy - (G * h) / 2) * h; vy -= G * h; if (vy > 0.02 || y < to) { floorY = p.position.y = to; return; }
      land(y, -vy); return;
    }
    const drop = floorY - y, gone = drop > 0.03 && !give.row && on?.kind === 'prop' && !!on.body; if (!gone) sag = clamp(drop / h, 0, 1.5);                                              // a chair that tips over goes down faster than anybody falls
    if (gone || drop > 0.3) { fall(give.row ? -give.v : gone ? -sag : 0); floorY = p.position.y += (vy - (G * h) / 2) * h; vy -= G * h; return; }                                                                               // over the edge
    const row = soft.of(under.rec, _o.set(p.position.x, y, p.position.z)); if (row !== give.row) { if (row) { if (!give.row) { give.x = clamp(y - p.position.y, 0, 0.3); give.v = 0; } } else { give.x = give.v = 0; press(p.position, 0); } give.row = row; }
    if (row) sinking(h, y, row); else { floorY = p.position.y = y; }
  }
  function fall(up) { p.grounded = false; vy = up; jump.from = floorY; jump.left = clock; if (jump.off > 0) { jump.off = 0; jump.air = LATE; } else { jump.air = 0; jump.aim = null; } give.row = null; give.x = give.v = 0; press(p.position, 0); }

  /** The feet in something soft: a mass on a damped spring that gets hard at its bottom. */
  function sinking(h, y, row) {
    if (Math.abs(y - floorY) < 0.3) { const x = give.x + y - floorY; give.x = clamp(x, 0, Math.max(give.x, row.deep * DEEPEST)); knee.x += x - give.x; } floorY = y; const was = give.v;
    for (let rest = h; rest > 1e-6; rest -= FINE) { const s = Math.min(rest, FINE), over_ = Math.max(0, give.x - row.deep * 0.7) / row.deep; give.v += (G - row.w * row.w * give.x * (1 + 6 * over_ * over_) - 2 * row.z * row.w * give.v) * s; give.x += give.v * s; } { const calm = G / (row.w * row.w); if (Math.abs(give.v) < 4e-4 && Math.abs(give.x - calm) < 4e-4) { give.x = calm; give.v = 0; } } if (was > 0 && give.v <= 0) give.bottom = clock;
    if (give.x <= 0 && give.v < 0) { if (give.v < -0.42) { const up = -give.v; if (row.springs && up > 0.9) sound(row.springs, p.position, 0.16 * up); p.position.y = floorY - give.x; floorY = p.position.y; fall(up); return; } give.x = 0; give.v = 0; }
    p.position.y = floorY - give.x; const s = give.x; if (Math.abs(s - give.shown) > 0.003) { give.shown = s; press(_o.set(under.x, floorY, under.z), s); }
  }

  function land(y, v) {
    const row = soft.of(under.rec, _o.set(p.position.x, y, p.position.z)), short = y - p.position.y, r = under.rec, aimed = jump.aim; jump.to = aimed && Math.hypot(aimed.x - p.position.x, aimed.z - p.position.z) < 0.6 && Math.abs(aimed.y - y) < 0.1 ? { x: aimed.x, z: aimed.z, end: clock + 0.45 } : null; jump.aim = null; jump.off = 0; p.grounded = true; vy = 0; floorY = y; jump.hard = v;
    if (row) {
      give.row = row; give.x = clamp(short, 0, row.deep * DEEPEST); give.v = v; p.position.y = y - give.x; if (short > give.x) { const lift = short - give.x; soft1 += lift; soft2 += lift; knee.x += lift; } { sound(row.sound, p.position, clamp(v * 0.22, 0.12, 1)); if (row.springs) sound(row.springs, p.position, clamp(v * 0.2, 0.08, 1)); hop(p.position, 0.95, v * row.hop, r); }
      if (v > 0.5) sys.events?.emit('land', { speed: v, mat: r?.mat ?? 'fabric', node: r?.node ?? null, position: p.position, soft: true }); return;
    }
    // the knees take what is left of the speed, and hold the difference when the feet had to be lifted onto something
    p.position.y = y; soft1 += short; soft2 += short; knee.x += short; knee.v += v; knee.w = clamp(13.6 - 1.52 * v, 4.6, 12); knee.z = 1;
    if (v > 0.9) { footfall(clamp(v / 2.1, 0.4, 2.4)); if (v > 2) { footfall(clamp(v / 2.6, 0.4, 2)); lastStep++; } if (v > 3.4 && r?.mat === 'wood') sound('wood_creak', p.position, clamp((v - 2.8) * 0.3, 0, 0.8)); sys.events?.emit('land', { speed: v, mat: r?.mat ?? 'wood', node: r?.node ?? null, position: p.position, soft: false }); }
    if (r && v > 1.4 && (r.kind === 'prop' || floorY > jump.from + 0.2)) hop(p.position, 0.7, 0.09 * v, r);                          // things on the same table jingle
    if (r?.kind === 'prop' && r.body) { react(r, p.velocity.x, p.velocity.z, aimed ? 0.05 : 0.4); if (aimed) p.velocity.multiplyScalar(0.3); r.body.applyImpulseAtPoint(_w.set(0, -Math.min(WEIGHT * 0.3, 2.5 * r.mass) * v, 0), _o.set(under.x, floorY, under.z), true); }
    if (v > 4.4) p.velocity.multiplyScalar(0.45);
  }

  /** Legs. A landing pushes them together, the spring straightens them: after a jump it takes a blink, after a fall from a table longer and deeper. */
  function bend(h) { for (let rest = h; rest > 1e-6; rest -= FINE) { const s = Math.min(rest, FINE); knee.v += (-knee.w * knee.w * knee.x - 2 * knee.z * knee.w * knee.v) * s; knee.x += knee.v * s; } const most = eyeHeight() - 0.5; if (knee.x > most) { knee.x = most; knee.v = Math.min(knee.v, 0); } if (Math.abs(knee.x) < 1e-4 && Math.abs(knee.v) < 1e-3) knee.x = knee.v = 0; }

  /** 0 on a flat floor, 1 in the middle of a flight. Nobody climbs at walking speed: about two treads a second. */
  const onStairs = () => clamp((Math.abs(rise) - 0.06) / 0.28, 0, 1);
  /** Two soft filters after each other turn a staircase into a slope. In the air and on soft ground the eyes go where the feet go. */
  function follow(h, direct, dy = 0) { const k = 1 - Math.exp(-h * (15 - 7 * onStairs())), y = p.position.y; if (direct) { soft1 += dy; soft2 += dy; } soft1 += (y - soft1) * k; soft2 += (soft1 - soft2) * k; soft2 = clamp(soft2, y - 0.4, y + 0.4); eyeY = soft2 - knee.x; }

  // ---------------------------------------------------------------- jumping
  function leaping(h, ux, uz, l) {
    if (jump.off > 0) { if ((jump.off -= h) <= 0) jump.aim = null; return; } const row = give.row, wants = clock - jump.wish < EARLY || (row && jump.wish > jump.left && jump.wish > clock - 1.2);
    if (jump.dip > 0) { jump.dip -= h; if (jump.dip <= 0) launch(ux, uz, l); return; }
    if (!p.grounded) { if (wants && jump.air < LATE && vy <= 0 && jump.left > jump.wish - 1) { launch(ux, uz, l); return; } if (l > 0.3 && !jump.aim && vy < 1.2 && phys.every(4)) { const e = ledge(ux / l, uz / l, REACH - (floorY - jump.from), 0.34, floorY + 0.3); if (e) mantle(e); } return; }
    if (!wants || p.crouch > 0.6) return;
    if (row) {                                                           // swinging: wait for the way up; standing in it: bend the knees first
      if (give.v > 0.25) return; if (give.v > -0.25 && Math.abs(give.x - G / (row.w * row.w)) < 0.05) { const e = l > 0.3 ? ledge(ux / l, uz / l, REACH, 0.75) : null; jump.wish = -9; if (e && e.rise > HOP) { mantle(e); return; } jump.aim = e; jump.dip = 0.1; give.v += 0.55; give.bottom = -9; return; }
      if (give.x > G / (row.w * row.w) + 0.02) return; launch(ux, uz, l); return;
    }
    jump.wish = -9; const e = l > 0.3 ? ledge(ux / l, uz / l, REACH, 0.78 + p.speed * 0.12) : null; if (e && (e.rise > HOP || e.low)) { mantle(e); return; }
    jump.aim = e; jump.dip = p.speed > 1 ? 0.055 : 0.09; knee.w = 14; knee.z = 1; knee.v += p.speed > 1 ? 1.2 : 2;
  }
  /** Off the ground. The eyes keep their speed: first the legs stretch, then the body follows. */
  function launch(ux, uz, l) {
    const row = give.row, strong = 1 - 0.3 * p.handling; let up = JUMP * strong;
    if (row) {                                                           // the ground gives back what it took, the legs add their share: most when they push right at the bottom
      const back = Math.max(0, -give.v), off = give.bottom < 0 ? 0 : Math.abs(jump.wish > 0 ? jump.wish - give.bottom : 0.16), q = back < 0.4 ? 1 : 1 - 0.62 * clamp((off - 0.06) / 0.24, 0, 1); up = Math.min(row.top, Math.hypot(back, row.push * q * strong));
      sound(row.springs ?? row.sound, p.position, 0.3); if (row.hop > 0.3) hop(p.position, 0.8, 0.5, under.rec);
    } else { knee.v += up; knee.w = 14; knee.z = 1; footfall(0.32 + 0.2 * Math.min(p.speed, 2)); }
    const e = jump.aim; jump.wish = -9; jump.off = 0.5; if (row) { give.v = -up; give.bottom = clock; } else fall(up);
    const s = Math.hypot(p.velocity.x, p.velocity.z);
    if (e) { const dx = e.x - p.position.x, dz = e.z - p.position.z, d = Math.hypot(dx, dz), t = up / G + Math.sqrt(Math.max(0, 2 * (((up * up) / (2 * G) - Math.max(0, e.rise - 0.2)) / G))) * 0.55, v = clamp(d / t, 0.6, 2.6); p.velocity.set((dx / d) * v, 0, (dz / d) * v); }
    else if (l > 0.3 && s < 1.1) { const v = 1.1; if (!row && under.rec?.kind === 'prop') react(under.rec, (-ux / l) * (v - s), (-uz / l) * (v - s), 0.9); p.velocity.set((ux / l) * v, 0, (uz / l) * v); } else if (s > 1.2) { const k = Math.min(1.08, 2.9 / s); p.velocity.x *= k; p.velocity.z *= k; }
    sys.events?.emit('jump', { speed: up, position: p.position, soft: !!row });
  }

  // ---------------------------------------------------------------- climbing
  /**
   * The nearest thing in a direction that somebody can step, jump or climb onto: higher than a stair, not higher than `most`, wide enough for a foot, with room for
   * a body on it. lowest: world height it must have at least. -> {x, y, z, rise, low, rec} or null
   */
  function ledge(dx, dz, most, reach, lowest = -Infinity) {
    const y0 = floorY, from = y0 + most + 0.3; if (over(p.position.x, y0, p.position.z, height, Math.min(height + 0.25, TALL + 0.25))) return null;
    for (let d = 0.3; d <= reach + 1e-6; d += 0.09) {
      const f = floorAt(p.position.x + dx * d, p.position.z + dz * d, from, most + 0.3 - STEP, null, false, toe); if (!f) continue; const y = f.y, up = y - y0, rec = f.rec; if (up > most || up < STEP + 0.03 || y < lowest) continue;
      if (rec?.kind === 'joint' || (rec?.kind === 'prop' && rec.mass < 3) || hangs(rec) || !firm(p.position.x + dx * d, y, p.position.z + dz * d)) continue;
      for (const more of [0.2, 0.1, 0]) {
        const x = p.position.x + dx * (d + more), z = p.position.z + dz * (d + more); if (more) { const g = floorAt(x, z, y + 0.12, 0.2); if (!g || Math.abs(g.y - y) > 0.05) continue; }
        const tall = fits(x, y, z, TALL); if (!tall && !fits(x, y, z, LOW)) continue; if (!fits(p.position.x, y - STEP + 0.02, p.position.z, LOW) || !open(dx, dz, y, d + more)) return null; return { x, y, z, rise: up, low: !tall, rec };
      }
    }
    return null;
  }
  /** Nothing between here and there: a wall, a closed window, a cabinet door. */
  const open = (dx, dz, y, d) => { for (const up of [0.32, 0.9]) if (sweep(_o.set(p.position.x, y + up, p.position.z), _n.set(dx, 0, dz), d, 0.1)) return false; return true; };
  const hanging = new WeakMap(), hangs = (r) => { if (!r?.node) return false; let v = hanging.get(r.node); if (v === undefined) { let s = ''; for (let n = r.node; n && !n.isScene; n = n.parent) { s += ` ${String(n.userData?.asset ?? '').split('/').pop()} ${n.userData?.id ?? ''}`; if (n.userData?.asset || n.userData?.room) break; } hanging.set(r.node, (v = s.split(' ').some((x) => HANGS.test(x.toLowerCase())))); } return v; };
  /** A rail or a chair back is no place for a foot. */
  function firm(x, y, z) { let n = 0; for (const [a, b] of [[0, 0], [0.065, 0], [-0.065, 0], [0, 0.065], [0, -0.065]]) { const f = floorAt(x + a, z + b, y + 0.05, 0.1, null, true); if (f) n++; } return n >= 4; }
  /** Hands on the edge, one knee up, and on the feet: 0.6 s for a sofa, 0.95 s for a counter. */
  function mantle(e) {
    const from = new THREE.Vector3(p.position.x, p.position.y, p.position.z); jump.wish = -9; jump.dip = jump.off = 0; jump.aim = null; give.row = null; give.x = give.v = 0; vy = 0; p.grounded = true; climb = { e, t: 0, T: (0.42 + 0.46 * clamp(e.rise, 0.3, 1.15)) * (1 + 0.25 * p.handling), from, x0: knee.x, v0: knee.v };
    p.velocity.set(0, 0, 0); sound('cloth', p.eye, 0.5); footfall(0.3); sys.events?.emit('climb', { rise: e.rise, node: e.rec?.node ?? null, position: p.position });
  }
  function climbing(h) {
    const c = climb, e = c.e, was = c.t; c.t = Math.min(1, c.t + h / c.T); const t = c.t, up = ease(clamp(t / 0.76, 0, 1)), on = ease(clamp((t - 0.3) / 0.7, 0, 1)), x0 = p.position.x, y0 = p.position.y, z0 = p.position.z;
    p.position.set(c.from.x + (e.x - c.from.x) * on, c.from.y + (e.y - c.from.y) * up, c.from.z + (e.z - c.from.z) * on); floorY = p.position.y; p.velocity.set((p.position.x - x0) / h, 0, (p.position.z - z0) / h);
    // the body folds while the leg comes up; the eyes rise evenly instead of shooting up
    const fold = Math.min(0.5, 0.16 + 0.34 * e.rise) * Math.sin(Math.PI * clamp(t * 1.02, 0, 1)) ** 1.3, x = fold + c.x0 * (1 - ease(Math.min(1, t * 3))); knee.v = (x - knee.x) / h; knee.x = x; if (e.low) { p.crouch = Math.max(p.crouch, ease(t)); posture(); }
    bow = 0.16 * Math.sin(Math.PI * t); effort = Math.max(effort, 0.7 * Math.sin(Math.PI * t)); follow(h, true, p.position.y - y0); collider.setTranslation(centre(capPos)); shove(h); if (was < 0.62 && t >= 0.62) { under.rec = e.rec; footfall(0.6); }
    if (t < 1) return; climb = null; jump.steady = clock + 0.3; p.velocity.set(0, 0, 0); knee.v = clamp(knee.v, -1, 1); knee.w = 12; ground(); const row = soft.of(under.rec, _o.copy(p.position)); if (row) { give.row = row; give.x = 0; give.v = 0.6; sound(row.sound, p.position, 0.4); hop(p.position, 0.8, 0.8 * row.hop, under.rec); }
  }

  // ---------------------------------------------------------------- crouching and crawling
  function posture() {
    const c = p.crouch, f = p.crawl; height = TALL + (LOW - TALL) * c + (FLAT - LOW) * f; step = STEP + (STEP_FLAT - STEP) * f; radius = RADIUS + (RADIUS_FLAT - RADIUS) * f; const r = radius - (p.crawl > 0 || !pass ? 0 : 0.065 * pass.slim); collider.setRadius(r); collider.setHalfHeight(Math.max((height - step) / 2 - r, 0.005)); collider.setTranslation(centre(_v));
  }
  function crouching(low, h, moving) {
    const x = p.position.x, y = floorY, z = p.position.z; let want = low ? 1 : 0, flat = lying ? 1 : 0;
    if (p.crouch > 0.9 && moving && !lying && blocked > 0.1) { const l = wish.length() || 1, ax = x + (wish.x / l) * 0.36, az = z + (wish.z / l) * 0.36; if (!fits(ax, y, az, LOW) && fits(ax, y, az, FLAT)) { flat = lying = 1; blocked = 0; } }       // too low even for a crouched body: down on all fours
    else if (lying && phys.every(6) && !over(x, y, z, FLAT, LOW + 0.05)) { const l = wish.length() || 1, ahead = moving && !fits(x + (wish.x / l) * 0.3, y, z + (wish.z / l) * 0.3, LOW) && fits(x + (wish.x / l) * 0.3, y, z + (wish.z / l) * 0.3, FLAT); if (!ahead) flat = lying = 0; }
    if (!want && p.crouch > 0.02 && (lying || p.crawl > 0 || over(x, y, z, LOW, TALL + 0.02))) want = 1;
    const c = p.crouch, f = p.crawl; p.crouch = clamp(p.crouch + clamp(want - p.crouch, -h * 4, h * 4), 0, 1); p.crawl = clamp(p.crawl + clamp(flat - p.crawl, -h * 3.2, h * 3.2), 0, 1); if (p.crouch < 1 && flat && !lying) p.crawl = 0; if (c !== p.crouch || f !== p.crawl) posture();
  }

  // ================================================================ things in the way
  /** Leaning against something heavy: after a moment, or at once with E or the mouse button held, the legs really push. */
  function leaning(r, h, l) {
    if (r && l > 0.3) { if (leanOn !== r) leanT = 0; leanOn = r; leanT += h; leanSeen = phys.stepCount; } else if (phys.stepCount - leanSeen > 24) { leanOn = null; leanT = 0; }
    const on = leanOn && phys.stepCount - leanSeen < 6 && pushes(sys.input) ? 1 : 0; effort += (on - effort) * (1 - Math.exp(-h * 5)); if (effort < 1e-3) effort = 0;
  }
  const isHeavy = (r) => r.kind === 'prop' && r.mass > HEAVY && !r.hs?.casters;
  const pushes = (inp) => leanT > 0.65 || !!(inp?.down?.('KeyE') || inp?.down?.('Mouse0'));
  /** Things in the way give way: a limited push, never an infinite one, so nothing gets squeezed through a wall. */
  function shoveBody(r, point, n, h, want, inp) {
    const b = r.body; if (!b || r.held) return; n.y = 0; if (n.lengthSq() < 1e-4) return; n.normalize(); const pt = point ? _d.set(point.x, point.y, point.z) : _d.copy(b.translation());
    const j = r.joint; let m = r.mass, most = 130, pace = 0.8; if (j) { if (j.latched || j.locked) return; m = j.m; most = 60; j.wake(); } else if (isHeavy(r)) { if (!(leanOn === r && pushes(inp))) return; most = 150 + 14 * m; pace = clamp(7.5 / m, 0.22, 0.6); }
    const v = b.velocityAtPoint(pt), along = v.x * n.x + v.y * n.y + v.z * n.z, target = Math.max(want.dot(n), 0) * pace; if (target <= along) return;
    if (!j) pt.y = b.worldCom().y;                              // push things along, do not tip them
    const J = Math.min((target - along) * m * (1 - left(0.5, h)), most * h); if (r === under.rec && p.grounded) { propped = phys.stepCount; pt.y = floorY + 0.4; b.applyImpulseAtPoint(_n.copy(n).multiplyScalar(-J), _o.set(under.x, floorY, under.z), true); }     // the back of the chair one stands on: the feet push as hard the other way, it can tip but not drive off
    b.applyImpulseAtPoint(_w.copy(n).multiplyScalar(J), pt, true);
  }
  /** Somebody stands on a loose thing: its load, at the place of the foot. At the edge of a chair that is enough to tip it. */
  function load(r, at) { if (r.kind === 'prop') phys.weigh(r.body, _w.set(0, -Math.min(WEIGHT, 12 * r.mass) * G, 0), at); }

  /** Whoever starts, stops or lands on a loose thing pushes it the other way, as far as the shoes hold. most: m/s of the person's weight. */
  function react(r, x, z, most) { const l = Math.hypot(x, z); if (l < 1e-5 || !r.body || r.held) return; const u = r.body.linvel(), room = r.mass * (1.5 - (u.x * x + u.z * z) / l); if (room <= 0) return; const J = Math.min(Math.min(WEIGHT, 12 * r.mass) * Math.min(l, most), room) / l;     // legs are not faster than that
    r.body.applyImpulseAtPoint(_w.set(x * J, 0, z * J), _o.set(under.x, floorY, under.z), true); }

  let shape = keepShape(new R.Capsule((TALL - 0.04) / 2 - RADIUS, RADIUS + 0.02)), shapeH = TALL; const touched = (c) => { touching.push(c); return true; };
  function shove(h) {
    if (!phys.every(2)) return; if (Math.abs(shapeH - height) > 0.02) { shapeH = height; shape = keepShape(new R.Capsule(Math.max((height - 0.04) / 2 - radius, 0.005), radius + 0.02)); }
    capPos.set(p.position.x, p.position.y + height / 2 + 0.03, p.position.z); touching.length = 0; world.intersectionsWithShape(capPos, NOROT, shape, touched, FLAGS, GROUPS.playerShove);
    for (const c of touching) {
      const r = phys.recs.get(c.handle); if (!r?.body || r.held || (seats.active ? r === seats.now.rec || r.mass > 2 : p.grounded && r === under.rec)) continue;            // on the way to a seat one squeezes past the other chairs
      if (r.kind === 'joint') {                                                                       // a door that swings into you: it stops at your body, and you step back a little
        const j = r.joint; if (j.mode === 'control' || j.idle) continue; const pp = c.projectPoint(capPos, false)?.point; if (!pp) continue; const out = _d.set(capPos.x - pp.x, 0, capPos.z - pp.z), l = out.length(); if (l < 1e-4) continue; out.multiplyScalar(1 / l);
        const v = r.body.velocityAtPoint(pp), closing = v.x * out.x + v.z * out.z, back = ((p.position.x - prev.x) * out.x + (p.position.z - prev.z) * out.z) / h;       // back: how fast one really steps back, nothing with a wall behind
        if (closing > 0) {                                                        // as fast as the leaf comes, and out of its circle: it went right through people before (playtest)
          const J = Math.min(Math.max(closing - Math.max(back, 0), 0) * j.m, 240 / 60); if (J > 0) r.body.applyImpulseAtPoint({ x: -out.x * J, y: 0, z: -out.z * J }, pp, true); const need = Math.min(closing, 1.2) * 1.1 - (push.x * out.x + push.z * out.z); if (need > 0) push.addScaledVector(out, need);
          if (j.angular) { const x = capPos.x - j.P.x, z = capPos.z - j.P.z, d = Math.hypot(x, z); if (d > 0.1 && d < j.arm + radius + 0.04) { push.x += (x / d) * 0.12; push.z += (z / d) * 0.12; } }
        }
        push.addScaledVector(out, 0.05 * (1 - Math.min(1, l / (radius + 0.02))) + 0.012); if (push.length() > 1.4) push.setLength(1.4); continue;
      }
      if (isHeavy(r) || flat(r)) continue;                                     // heavy things only move when they are pushed on purpose: shoveBody()
      const t = r.body.translation(), sp = Math.hypot(p.velocity.x, p.velocity.z); if (r.radius < 0.45 && t.y + r.radius * 0.6 < p.position.y) continue;             // it lies below the feet
      _d.set(t.x - p.position.x, 0, t.z - p.position.z); if (_d.lengthSq() < 1e-6) _d.copy(p.velocity); if (_d.lengthSq() < 1e-6) continue; _d.normalize();
      const v = r.body.linvel(), along = v.x * _d.x + v.z * _d.z, ahead = p.velocity.x * _d.x + p.velocity.z * _d.z, round = isBall(r); let target = Math.max(ahead * 1.15, sp > 0.05 ? 0.35 : 0) * (cloth(r) ? 0.2 : 1);
      if (round && ahead > 0.3 && t.y - p.position.y < 0.4) {                                              // a ball at the foot: the swinging leg is faster than the body, and never hits it quite in the middle
        if (r.kicked > sys.time) continue; r.kicked = sys.time + 0.22; target = ahead * 1.75 + 0.35; const side = (rnd() - 0.5) * 0.34, c1 = Math.cos(side), s1 = Math.sin(side), x = _d.x * c1 - _d.z * s1; _d.z = _d.x * s1 + _d.z * c1; _d.x = x; if (along >= target) continue;
        const J = Math.min((target - along) * r.mass, 12); r.body.applyImpulse(_w.set(_d.x * J, J * 0.09, _d.z * J), true); try { sys.audio?.impact?.(r.mat, 'rubber', J, r.p1); } catch (e) { sys.report?.('player: kick', e); } continue;
      }
      if (along >= target - (sp > 0.05 ? 0 : 0.03)) continue;                                            // who stands still only stops what comes at him
      const J = Math.min((target - along) * r.mass, 90 * 2 * h); r.body.applyImpulse({ x: _d.x * J, y: r.mass < 0.6 ? J * 0.12 : 0, z: _d.z * J }, true);
    }
  }
  /** Everything about as long as wide as high that rolls. */
  const isBall = (r) => (r.ball ??= r.hs?.collider === 'sphere' || (!!r.hs?.rolls && r.bh && Math.max(r.bh.x, r.bh.y, r.bh.z) < 1.15 * Math.min(r.bh.x, r.bh.y, r.bh.z)));

  /** Loose things near a landing are thrown up a little: pillows on a bed, cushions, glasses on a table. */
  function hop(at, reach, v, except = null) {
    if (!(v > 0.04)) return; const list = phys.near(_o.set(at.x, at.y + 0.25, at.z), { x: reach, y: 0.45, z: reach });
    for (const r of list) {
      if ((r.kind !== 'prop' && r.kind !== 'shard') || r === except || r.held || !r.body || r.mass > 9) continue; const t = r.body.translation(), d = Math.hypot(t.x - at.x, t.z - at.z); if (d > reach + r.radius || t.y + r.radius < at.y - 0.1) continue;
      const k = (1 - 0.7 * Math.min(1, d / (reach + 0.2))) * (0.7 + 0.6 * rnd()) / (1 + 0.16 * r.mass), up = Math.min(v * k, 2.2) * r.mass; if (up < 0.02 * r.mass) continue; phys.wakeAround(r.body, 0.03);
      const light = r.mass < 2.5, out = d > 0.05 && light ? (0.22 * up) / d : 0, off = light ? r.radius * 0.35 : 0;       // the seat cushions of a sofa stay in their frame
      r.body.applyImpulseAtPoint(_w.set((t.x - at.x) * out, up, (t.z - at.z) * out), { x: t.x + (rnd() - 0.5) * off, y: t.y, z: t.z + (rnd() - 0.5) * off }, true);
    }
  }
  /** Tells soft things how deep somebody stands in them: behaviours show the dent (seat.js, sofa_cushion.js). One object is reused. */
  const dent = { node: null, point: new THREE.Vector3(), depth: 0, shape: 'feet', dir: new THREE.Vector3(0, 0, 1) };
  const tell = (node, d) => { for (const c of sys.byBehavior?.('sofa_cushion') ?? []) if (c.node === node && c.role === 'seat' && c.inPlace !== false) c.goal = d > 0 ? clamp(d / 0.06, 0, 1.6) : 0; };
  function press(at, depth, form = 'feet', dir = null) {
    const r = depth > 0 ? (floorAt(at.x, at.z, at.y + 0.2, 0.6, null, true)?.rec ?? null) : null; if (!r && !dent.node) return; const old = dent.node;
    if (old && old !== r?.node) { dent.depth = 0; sys.events?.emit('dent', dent); if (!seats.active) tell(old, 0); } dent.node = r?.node ?? null; if (!r) return; dent.point.copy(at); dent.depth = depth; dent.shape = form; if (dir) dent.dir.copy(dir); else dent.dir.set(-Math.sin(p.yaw), 0, -Math.cos(p.yaw)); sys.events?.emit('dent', dent); if (!seats.active) tell(r.node, depth);
  }

  // ================================================================ sound of the feet
  function sound(name, at, gain) { try { if (name === 'impact') sys.audio?.impact?.('fabric', 'wood', 2 * gain, at); else sys.audio?.play?.(name, { at, gain }); } catch (e) { sys.report?.('player: sound', e); } }
  /** Metres walked: half strides, two on the stairs per tread. */
  function strideBy(d) {
    const s = p.speed; if (s < 0.12) return; const flat = p.crawl > 0.3 ? 0.34 : p.crouch > 0.5 ? 0.5 : 0.5 + 0.17 * s, len = flat + (TREAD - flat) * onStairs(); phase += d / len;
    if (Math.floor(phase) !== lastStep) { lastStep = Math.floor(phase); const row = give.row; if (row) { give.v += row.wob * Math.min(1, s); if (rnd() < 0.5) sound(row.sound, p.position, 0.12); } else footfall((0.35 + 0.35 * (s / WALK)) * (p.crawl > 0.3 ? 0.4 : 1)); }
  }
  /** Foot down: what is the floor made of? Audio listens to `footstep`. */
  function footfall(gain) { const hit = phys.raycast(_v.copy(p.position).addScaledVector(UP, 0.25), _w.set(0, -1, 0), 0.7, { filter: (r) => r.kind === 'static' || r.kind === 'prop' }), mat = hit?.rec?.mat ?? 'wood'; sys.events?.emit('footstep', { foot: lastStep & 1 ? 'right' : 'left', mat, hard: material(mat).hard, gain, speed: p.speed, position: p.position, node: hit?.node ?? null }); }

  // ================================================================ view
  /** Turns the view by mouse pixels (already used by touch and pad as well). */
  p.turn = (dx, dy, scale = 1) => { const k = 0.0021 * p.sensitivity * scale; p.yaw -= dx * k; p.pitch = clamp(p.pitch - dy * k, -1.5, 1.5); };

  /** E with nothing in front: sit down on what the person looks at, when it is an edge at the height of a seat; crouched also on the floor. */
  function useNothing(inp) {
    const grab = sys.grab; if (!inp?.pressed?.('KeyE') || p.frozen || grab?.held || grab?.target || !grab?.surface) return; const s = grab.surface; if (!s.rec || s.distance > 2.2 || !(s.normal?.y > 0.75)) { if (p.crouch > 0.5) seats.sitAt(p.position); return; }
    if (p.crouch > 0.5) { seats.sitAt(s.point); return; } const up = s.point.y - floorY; if (s.rec.kind === 'prop' && s.rec.mass < 3) return;
    const spot = seats.spotAt(s.point); if (spot && !spot.floor && up > -0.6 && up < 0.72 && spot.drop > 0.14 && (up > 0.14 || spot.drop < 0.6)) seats.sitAt(s.point);
  }

  p.update = (dt, alpha = 1) => {
    if (!p.enabled) return; const inp = sys.input, cam = sys.camera; clock += dt;
    if (inp?.look && !p.lookLocked && !p.frozen) p.turn(inp.look.x, inp.look.y);
    if (!seats.active && !climb) { if (!p.frozen && inp?.pressed?.('Space')) jump.wish = clock; else if (!p.frozen && give.row && inp?.down?.('Space') && give.row.z < 0.1 && give.v < -0.3 && jump.wish < give.bottom) jump.wish = give.bottom + 0.16; useNothing(inp); }
    const lying_ = seats.now?.lie, lw = p.frozen || lying_ || seats.seg || climb ? 0 : (inp?.down?.('KeyX') ? 1 : 0) - (inp?.down?.('KeyZ') ? 1 : 0); let lean = lw * 0.3;
    if (lw) { const side = _w.set(Math.cos(p.yaw) * lw, 0, -Math.sin(p.yaw) * lw), hit = phys.raycast(seats.active ? _v.copy(p.eye) : _v.set(p.position.x, soft2 + EYE - 0.1, p.position.z), side, 0.55, { filter: (r) => r.kind === 'static' || r.kind === 'joint' }); if (hit) lean = lw * Math.max(0, hit.distance - 0.22) * 0.9; }
    p.lean += (lean - p.lean) * (1 - Math.exp(-dt * 9)); if (Math.abs(p.lean) < 1e-4 && !lean) p.lean = 0;

    if (seats.active) { seats.update(dt, inp); if (seats.active) eyeY = eyePrev = p.eye.y - EYE; else p.eye.set(p.position.x, eyeY + eyeHeight(), p.position.z); }
    else { const x = prev.x + (p.position.x - prev.x) * alpha, z = prev.z + (p.position.z - prev.z) * alpha, y = eyePrev + (eyeY - eyePrev) * alpha; p.eye.set(x, y + eyeHeight() - Math.abs(p.lean) * 0.12, z); }
    if (!climb) bow *= Math.exp(-dt * 8); const turned = Math.abs(p.yaw - lastYaw) + Math.abs(p.pitch - lastPitch) > 1e-5; lastYaw = p.yaw; lastPitch = p.pitch; if (!cam) return;

    const moving = turned || !!moveX || !!moveY || p.speed > 0.05 || !!climb || !!seats.seg || !p.grounded || Math.abs(knee.v) > 0.02 || Math.abs(give.v) > 0.02 || Math.abs(seats.sinkV) > 0.01 || p.lean !== 0;
    const o = phone.update(dt, { yaw: p.yaw, pitch: p.pitch, amount: p.handheld, speed: p.grounded ? clamp(p.speed / WALK, 0, 1.7) * (p.crawl > 0.3 ? 1.5 : 1) : 0, phase, moving, sway: give.row ? 0.6 : 0, lean: p.lean, bow: seats.active ? seats.bow : bow + clamp(knee.x, 0, 0.5) * 0.16, effort, seated: seats.active && seats.seg?.kind !== 'walk' });
    cam.quaternion.setFromEuler(_e.set(o.pitch, o.yaw, o.roll)); const side = o.side + p.lean, sn = Math.sin(p.yaw), cs = Math.cos(p.yaw); cam.position.set(p.eye.x + cs * side - sn * o.fwd, p.eye.y + o.up, p.eye.z - sn * side - cs * o.fwd);
    if (!cam.matrixAutoUpdate) cam.updateMatrix();
  };
  /** True when the picture stands still, so the renderer may refine it. */
  Object.defineProperty(p, 'still', { get: () => phone.quiet || (p.handheld === 0 && phone.still > 0) });
  /** For tests and tools: what the legs do. */
  p.pass = pass;
  p.legs = { knee, give, jump, under, get climb() { return climb; }, get floor() { return floorY; }, get pushing() { return effort > 0.5; } };
  p.teleport(p.position, 0, 0);
  return p;
}
