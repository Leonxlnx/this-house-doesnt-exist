// Rapier computes in decimetres, everybody else keeps using metres.
//
// Rapier's distance code (GJK and EPA in single precision) has fixed tolerances made for things about a metre in size. With cutlery, plates
// and glasses measured in metres it reports false contacts, several millimetres deep and pointing the wrong way, for about one pose in
// fifty: stacks explode, forks jump. Ten times larger numbers remove every one of them. So the methods of the JavaScript wrapper convert on
// their way in and out, once, here. All code, also behaviours that use sys.RAPIER and sys.physics.world directly, stays in SI units.
//
// Mass, time, angles and ray parameters (`timeOfImpact`) do not change. Lengths, speeds, forces and impulses are ten times larger inside,
// torques and moments of inertia a hundred times, densities a thousand times smaller.
const S = 10;

const FACTOR = { 1: S, 2: S * S, 3: 1 / (S * S * S) };
const isVec = (v) => typeof v === 'object' && v !== null;
const DONE = Symbol.for('house.rapier.decimetres');

/** Arguments are converted into a few reused objects: Rapier copies them before it does anything else. */
const temp = Array.from({ length: 12 }, () => ({ x: 0, y: 0, z: 0 }));
const rayTemp = { origin: { x: 0, y: 0, z: 0 }, dir: { x: 0, y: 0, z: 0 } };
const setScaled = (out, v, f) => { out.x = v.x * f; out.y = v.y * f; out.z = v.z * f; return out; };
function convertIn(value, code, slot) {
  if (!code || value === undefined || value === null) return value;
  if (code === 'r') { setScaled(rayTemp.origin, value.origin, S); setScaled(rayTemp.dir, value.dir, S); return rayTemp; }   // a longer direction keeps the ray parameter as it is
  return isVec(value) ? setScaled(temp[slot], value, FACTOR[code]) : value * FACTOR[code];
}
function convertOut(value, code) {
  if (!code || value === undefined || value === null) return value;
  if (Array.isArray(code)) { for (const field of code) value[field] = convertOut(value[field], 1); return value; }          // lengths inside a result object
  if (value instanceof Float32Array) return value.map((x) => x / S);
  return isVec(value) ? setScaled(value, value, 1 / FACTOR[code]) : value / FACTOR[code];
}

// Per class: method: [codes of the arguments, code of the result]. 1 = length, speed, force, impulse; 2 = inertia, torque; 3 = density; r = ray;
// a list = fields of the result that are lengths.
const HIT = ['witness1', 'witness2'], CONTACT = ['distance', 'point1', 'point2'], POINT = ['point'];
const TABLE = {
  RigidBodyDesc: { setTranslation: [[1, 1, 1]], setLinvel: [[1, 1, 1]], setAdditionalMassProperties: [[0, 1, 2]], setSoftCcdPrediction: [[1]] },
  ColliderDesc: { setTranslation: [[1, 1, 1]], setMassProperties: [[0, 1, 2]], setDensity: [[3]], setContactSkin: [[1]], setContactForceEventThreshold: [[1]] },
  RigidBody: {
    translation: [[], 1], nextTranslation: [[], 1], linvel: [[], 1], localCom: [[], 1], worldCom: [[], 1], velocityAtPoint: [[1], 1], principalInertia: [[], 2], userForce: [[], 1], userTorque: [[], 2],
    setTranslation: [[1]], setNextKinematicTranslation: [[1]], setLinvel: [[1]], applyImpulse: [[1]], addForce: [[1]], applyImpulseAtPoint: [[1, 1]], addForceAtPoint: [[1, 1]], applyTorqueImpulse: [[2]], addTorque: [[2]],
    setAdditionalMassProperties: [[0, 1, 2]], softCcdPrediction: [[], 1], setSoftCcdPrediction: [[1]],
  },
  Collider: {
    translation: [[], 1], translationWrtParent: [[], 1], setTranslation: [[1]], setTranslationWrtParent: [[1]], contactSkin: [[], 1], setContactSkin: [[1]], contactForceEventThreshold: [[], 1], setContactForceEventThreshold: [[1]],
    density: [[], 3], setDensity: [[3]], volume: [[], 0], setMassProperties: [[0, 1, 2]], halfExtents: [[], 1], setHalfExtents: [[1]], radius: [[], 1], setRadius: [[1]], roundRadius: [[], 1], setRoundRadius: [[1]], halfHeight: [[], 1], setHalfHeight: [[1]], vertices: [[], 1],
    containsPoint: [[1]], projectPoint: [[1], POINT], intersectsRay: [['r']], castRay: [['r']], castRayAndGetNormal: [['r']], castShape: [[1, 0, 1, 0, 1, 1], HIT], castCollider: [[1, 0, 1, 1], HIT], intersectsShape: [[0, 1]], contactShape: [[0, 1, 0, 1], CONTACT], contactCollider: [[0, 1], CONTACT],
  },
  Shape: { castShape: [[1, 0, 1, 0, 1, 0, 1, 1], HIT], intersectsShape: [[1, 0, 0, 1]], contactShape: [[1, 0, 0, 1, 0, 1], CONTACT], containsPoint: [[1, 0, 1]], projectPoint: [[1, 0, 1], POINT], intersectsRay: [['r', 1]], castRay: [['r', 1]], castRayAndGetNormal: [['r', 1]] },
  World: {
    castRay: [['r']], castRayAndGetNormal: [['r']], intersectionsWithRay: [['r']], intersectionWithShape: [[1]], intersectionsWithShape: [[1]], intersectionsWithPoint: [[1]], projectPoint: [[1], POINT], projectPointAndGetFeature: [[1], POINT],
    castShape: [[1, 0, 1, 0, 1], HIT], collidersWithAabbIntersectingAabb: [[1, 1]], createCharacterController: [[1]], debugRender: [[], ['vertices']],
  },
  KinematicCharacterController: {
    offset: [[], 1], setOffset: [[1]], enableAutostep: [[1, 1]], autostepMaxHeight: [[], 1], autostepMinWidth: [[], 1], enableSnapToGround: [[1]], snapToGroundDistance: [[], 1], computeColliderMovement: [[0, 1]], computedMovement: [[], 1],
    computedCollision: [[], ['translationDeltaApplied', 'translationDeltaRemaining', 'witness1', 'witness2']],
  },
  ImpulseJoint: { anchor1: [[], 1], anchor2: [[], 1], setAnchor1: [[1]], setAnchor2: [[1]], setLocalFrame1: [[1]], setLocalFrame2: [[1]] },
  TempContactManifold: { localContactPoint1: [[], 1], localContactPoint2: [[], 1], contactDist: [[], 1], contactImpulse: [[], 1], contactTangentImpulseX: [[], 1], contactTangentImpulseY: [[], 1], solverContactPoint: [[], 1], solverContactDist: [[], 1], solverContactTangentVelocity: [[], 1] },
  TempContactForceEvent: { totalForce: [[], 1], totalForceMagnitude: [[], 1], maxForceMagnitude: [[], 1] },
};
const SHAPES = ['Ball', 'Cuboid', 'RoundCuboid', 'Capsule', 'Segment', 'Triangle', 'RoundTriangle', 'Polyline', 'Voxels', 'TriMesh', 'Heightfield', 'ConvexPolyhedron', 'RoundConvexPolyhedron', 'Cylinder', 'RoundCylinder', 'Cone', 'RoundCone', 'Compound'];
const SHAPE_LENGTHS = ['radius', 'halfHeight', 'halfExtents', 'borderRadius', 'vertices', 'a', 'b', 'c', 'scale', 'voxelSize', 'positions'];

const resized = (v, f) => (v instanceof Float32Array ? v.map((x) => x * f) : Array.isArray(v) ? v.map((x) => resized(x, f)) : isVec(v) ? setScaled({ x: 0, y: 0, z: 0 }, v, f) : v * f);
/** Copy of a wrapper object (shape, joint description) with some of its lengths multiplied. */
function scaledCopy(o, fields, f) { const c = Object.assign(Object.create(Object.getPrototypeOf(o)), o); for (const k of fields) if (c[k] !== undefined && c[k] !== null) c[k] = resized(c[k], f); return c; }

/**
 * The converting version of a method. It takes a fixed number of arguments: a function that takes "any number of them" makes a list for every
 * call, and the hot ones run thousands of times per second. Getters take the object that receives the result, `body.linvel(out)` makes nothing new.
 */
function converting(plain, args, result) {
  const [i0, i1, i2, i3, i4, i5] = args;
  if (!args.length && plain.length <= 2) return function (a, b) { return convertOut(plain.call(this, a, b), result); };
  if (args.length <= 2 && plain.length <= 3) return function (a, b, c) { return convertOut(plain.call(this, convertIn(a, i0, 0), convertIn(b, i1, 1), c), result); };
  if (args.length > 6 || plain.length > 12) return function (...a) { for (let i = 0; i < args.length && i < a.length; i++) a[i] = convertIn(a[i], args[i], i); return convertOut(plain.apply(this, a), result); };
  return function (a, b, c, d, e, f, g, h, i, j, k, l) { return convertOut(plain.call(this, convertIn(a, i0, 0), convertIn(b, i1, 1), convertIn(c, i2, 2), convertIn(d, i3, 3), convertIn(e, i4, 4), convertIn(f, i5, 5), g, h, i, j, k, l), result); };
}

const IDENTITY = { x: 0, y: 0, z: 0, w: 1 };
/**
 * For every vector that goes in, the wrapper makes an object in the memory of Rapier and one here, with an entry in the list of things the browser
 * has to clean up. They are taken from a small store instead and given back by the free() that ends every call. The same for "not turned".
 */
function reuseVectors(R) {
  const V = R.VectorOps, Q = R.RotationOps, fresh = V.intoRaw, turned = Q.intoRaw, store = []; let n = 0;
  const giveBack = function () { if (!this.lent) return; this.lent = false; store[n++] = this; };
  V.intoRaw = (v) => {
    if (n === 0) { const r = fresh(v); r.lent = true; r.free = giveBack; return r; }
    const r = store[--n]; r.lent = true; r.x = v.x; r.y = v.y; r.z = v.z; return r;
  };
  const same = turned(IDENTITY); same.free = () => {}; Q.intoRaw = (q) => (q.w === 1 && q.x === 0 && q.y === 0 && q.z === 0 ? same : turned(q));
}

/** A shape that asks the world again and again (feet, head, body of the person): its copy inside Rapier is made once. Do not change such a shape. Returns it. */
export function keepShape(shape) { const raw = shape.intoRaw(); raw.free = () => {}; shape.intoRaw = () => raw; return shape; }

/** Converts the wrapper classes of a RAPIER module once. Returns the names of table rows that this Rapier version does not have. */
export function useMetres(R) {
  const proto = R.RigidBody.prototype, missing = []; if (proto[DONE]) return missing; Object.defineProperty(proto, DONE, { value: S });
  for (const [cls, methods] of Object.entries(TABLE)) {
    const P = R[cls]?.prototype; if (!P) { missing.push(cls); continue; }
    for (const [name, [args, result]] of Object.entries(methods)) {
      const plain = P[name]; if (typeof plain !== 'function') { missing.push(`${cls}.${name}`); continue; }
      P[name] = converting(plain, args, result);
    }
  }
  for (const name of SHAPES) { const P = R[name]?.prototype; if (!P) { missing.push(name); continue; } const plain = P.intoRaw; P.intoRaw = function () { return plain.call(scaledCopy(this, SHAPE_LENGTHS, S)); }; }
  // the shape of a collider, read back from Rapier
  const cache = R.Collider.prototype.ensureShapeIsCached; R.Collider.prototype.ensureShapeIsCached = function () { if (this._shape) return; cache.call(this); if (this._shape) Object.assign(this._shape, scaledCopy(this._shape, SHAPE_LENGTHS, 1 / S)); };
  // joints: limits and motor targets are lengths only on a rail
  const rail = (j) => j instanceof R.PrismaticImpulseJoint, plainJoint = R.JointData.prototype.intoRaw;
  R.JointData.prototype.intoRaw = function () { return plainJoint.call(scaledCopy(this, ['anchor1', 'anchor2', 'length', ...(this.jointType === R.JointType.Prismatic ? ['limits'] : [])], S)); };
  const U = R.UnitImpulseJoint.prototype, onRail = (name, n) => { const plain = U[name]; if (!plain) { missing.push('UnitImpulseJoint.' + name); return; } U[name] = function (...a) { if (rail(this)) for (let i = 0; i < n; i++) a[i] *= S; const r = plain.apply(this, a); return n === 0 && rail(this) ? r / S : r; }; };
  onRail('setLimits', 2); onRail('limitsMin', 0); onRail('limitsMax', 0); onRail('configureMotorPosition', 1); onRail('configureMotorVelocity', 1); onRail('configureMotor', 2); onRail('setMotorMaxForce', 1);
  const step = R.World.prototype.step, pull = { x: 0, y: 0, z: 0 };
  R.World.prototype.step = function (queue, hooks) { const g = this.gravity; if (this.lengthUnit !== S) this.lengthUnit = S; this.gravity = setScaled(pull, g, S); try { return step.call(this, queue, hooks); } finally { this.gravity = g; } };
  // a cast with an object for the result (13th argument), and one closure per filter function instead of one per call
  const W = R.World.prototype, castShape = W.castShape; W.castShape = function (a, b, c, d, e, f, g, h, i, j, k, l, out) {
    if (!out) return castShape.call(this, a, b, c, d, e, f, g, h, i, j, k, l);
    return convertOut(this.broadPhase.castShape(this.narrowPhase, this.bodies, this.colliders, setScaled(temp[0], a, S), b, setScaled(temp[2], c, S), d, e * S, f, g, h, i, j ? j.handle : null, k ? k.handle : null, this.colliders.castClosure(l), out), HIT);
  };
  const C = R.ColliderSet.prototype, cast = C.castClosure, closures = new WeakMap(), none = cast.call(null, undefined);
  C.castClosure = function (fn) { if (!fn) return none; let m = closures.get(this); if (!m) closures.set(this, (m = new WeakMap())); let c = m.get(fn); if (!c) m.set(fn, (c = cast.call(this, fn))); return c; };
  reuseVectors(R); return missing;
}

const COUNTED = Symbol('changes');
const MOVED = /^set(Translation|Rotation)/, MOVES = /^(apply|add|setTranslation|setRotation|setLinvel|setAngvel|setNextKinematic|setBodyType)/;
const CHANGES = { RigidBody: /^(set|add|apply|reset|enable|lock|wakeUp|recompute)/, Collider: /^set(?!Translation|Rotation)/, ImpulseJoint: /^set/, UnitImpulseJoint: /^(set|configure)/, World: /^(create|remove)/ };
/**
 * The same for bodies, and what lay still when it was switched off is remembered (`dozes`): when it comes back and nobody did anything else to it, it belongs exactly where it is (hush() in index.js).
 * quiet: how many of the changes were nothing but that, or a door that is told its speed, or a push on something that is under way already (a coaster that rocks was written to in every step, and nothing could come back asleep). back: the things that have come back since somebody asked.
 */
function ofBody(count, name, plain) {
  if (name === 'setEnabled') return function (on) { count.n++; const r = this.userData; if (r?.kind === 'prop') { if (!on) { r.dozes = this.isSleeping(); if (r.dozes) count.quiet++; } else if (r.firm) count.quiet++; else if (r.dozes && !this.isEnabled()) { count.quiet++; count.back.push(r); } } return plain.call(this, on); };
  if (name === 'wakeUp') return function () { if (this.userData?.riding) this.userData.riding.touched(this.userData); count.n++; if (this.userData?.firm) { if (this.userData.dozes) { this.userData.dozes = false; count.quiet++; return; } this.userData.firm.touch(this.userData, false); } if (this.userData?.dozes || this.userData?.awake) count.quiet++; return plain.call(this); };
  const moves = MOVES.test(name), touch = (b) => { const r = b.userData; if (r?.riding) r.riding.touched(r); if (r?.firm) r.firm.touch(r, moves); count.n++; if (r?.joint || r?.awake) count.quiet++; if (r?.dozes && !r.joint) r.dozes = false; }; return plain.length > 6 ? function (...a) { touch(this); return plain.apply(this, a); } : function (a, b, c, d, e, f) { touch(this); return plain.call(this, a, b, c, d, e, f); };
}
/**
 * Counts every call that changes something in the physics world, whoever makes it: `{n, moved, quiet, back}`. While nothing is awake and the number stays the same,
 * a world step has nothing to do. Moving a collider alone counts apart, in `moved`: rays and boxes only find it at its new place after the next step. The
 * capsule of the person (`collider.own`) does not count at all, nobody asks for it that way and it moves all the time.
 */
export function countChanges(R) {
  const World = R.World.prototype; if (World[COUNTED]) return World[COUNTED];
  const count = { n: 0, moved: 0, quiet: 0, back: [] }; Object.defineProperty(World, COUNTED, { value: count });
  for (const [cls, names] of Object.entries(CHANGES)) {
    const P = R[cls]?.prototype; if (!P) continue;
    for (const name of Object.getOwnPropertyNames(P)) {
      const plain = Object.getOwnPropertyDescriptor(P, name).value; if (!names.test(name) || typeof plain !== 'function') continue;
      if (cls === 'RigidBody') { P[name] = ofBody(count, name, plain); continue; }
      P[name] = plain.length > 6 ? function (...a) { count.n++; return plain.apply(this, a); } : function (a, b, c, d, e, f) { count.n++; return plain.call(this, a, b, c, d, e, f); };
    }
  }
  const B = R.RigidBody?.prototype, says = { isSleeping: true, isDynamic: true, isFixed: false, bodyType: 0 }; for (const [k, v] of B ? Object.entries(says) : []) { const plain = B[k]; if (typeof plain === 'function') B[k] = function () { return this.userData?.firm ? v : plain.call(this); }; }      // a firm thing is a sleeping dynamic body for everybody outside
  const C = R.Collider?.prototype; for (const name of C ? Object.getOwnPropertyNames(C) : []) { const plain = Object.getOwnPropertyDescriptor(C, name).value; if (MOVED.test(name) && typeof plain === 'function') C[name] = function (a) { if (!this.own) count.moved++; return plain.call(this, a); }; }
  return count;
}
