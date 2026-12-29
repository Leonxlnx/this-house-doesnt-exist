// Thousands of things rest in the house, and three.js would compose and multiply every matrix of theirs in every frame. Here a node
// is only computed again when its pose, its parent or a node above it changed. The meshes this concerns, and those of a node that was
// hidden or shown, are noted in `moved`.
// Nothing changes for other code: write position, quaternion or scale as usual. node.hsTick goes up whenever matrixWorld was computed again.
import { Object3D } from 'three';

const base = Object3D.prototype;
/** Records (records.js) that moved, disappeared or came back since records.update() last looked. */
export const moved = new (class extends Set { add(r) { if (r.mesh) stirred.add(r.mesh); return super.add(r); } })();
/** Things that other modules hang below a node of the house without telling the world (steam on a mug). visibility.js draws them as they are. */
export const strangers = new Set();
/** Meshes whose matrix was computed again, or that somebody touched (records.touch), since the renderer last looked (render/sceneindex.js). */
export const stirred = new Set();
/** Nodes that were shown or hidden since then. */
export const flipped = new Set();

/** Local matrix, only when position, quaternion or scale are not what they were. */
function pose(n) {
  const l = n.hsPose, p = n.position, q = n.quaternion, s = n.scale;
  if (p.x === l[0] && p.y === l[1] && p.z === l[2] && q.x === l[3] && q.y === l[4] && q.z === l[5] && q.w === l[6] && s.x === l[7] && s.y === l[8] && s.z === l[9]) return;
  l[0] = p.x; l[1] = p.y; l[2] = p.z; l[3] = q.x; l[4] = q.y; l[5] = q.z; l[6] = q.w; l[7] = s.x; l[8] = s.y; l[9] = s.z; n.updateMatrix();
}
let computed = 0;           // matrices made so far
function compute(n) {
  computed++;
  if (n.matrixWorldAutoUpdate) { if (n.parent) n.matrixWorld.multiplyMatrices(n.parent.matrixWorld, n.matrix); else n.matrixWorld.copy(n.matrix); }
  n.hsTick++; n.matrixWorldNeedsUpdate = false; n.hsParent = n.parent; if (n.hsRec) moved.add(n.hsRec); if (n.geometry !== undefined) stirred.add(n);
}
const note = (n) => { if (n.hsRec) moved.add(n.hsRec); };
/** Colliders, almost half of all nodes: never drawn, never moved by themselves. They are only visited when something above them moved. */
export function bolt(node) { node.hsBolted = true; }
/** The children to visit while this node rests. The list is made again when children came or went (new ones are always the last). */
function lively(n) {
  const c = n.children, k = c.length, last = k ? c[k - 1] : null;
  if (n.hsCount !== k || n.hsLast !== last) { n.hsCount = k; n.hsLast = last; n.hsKids = c.some((o) => o.hsBolted) ? c.filter((o) => !o.hsBolted) : null; }
  return n.hsKids ?? c;
}
function updateMatrixWorld(force) {
  if (this.visible !== this.hsShown) { this.hsShown = this.visible; flipped.add(this); this.traverse(note); }
  if (this.matrixAutoUpdate) pose(this);
  if (force || this.matrixWorldNeedsUpdate || this.hsStale || this.parent !== this.hsParent) { compute(this); this.hsStale = false; force = true; }
  const c = force ? this.children : lively(this); for (let i = 0, n = c.length; i < n; i++) { const o = c[i]; if (o.hsPose === undefined) { foreign = true; if (!strangers.has(o)) strangers.add(o); } o.updateMatrixWorld(force); }
}
let foreign = false;        // the last walk met something that is not registered here: it may move by itself, nobody counts that
/**
 * The root of a room: nothing below it is looked at in this frame while the room sleeps, except guests (nodes that are somewhere else now,
 * the mug somebody carried to the kitchen). sleeps() -> boolean, guests: Set of nodes.
 * hsHot: the children that moved lately, looked at in every picture. hsSome: those with a behaviour that may move them without a word, in every 16th. hsRest: all others (the physics
 * and the behaviours say what they move, see hint), in every 40th. Thousands of things lie still, and asking each of them cost more than all the physics.
 */
export function restRoom(group, sleeps, guests) {
  rest(group); group.hsHot = []; group.hsSome = []; group.hsRest = []; group.hsOld = null; group.hsOldCount = -1; group.hsAt = -2; group.updateMatrixWorld = function room(force) {
    if (force || this.hsStale || this.matrixWorldNeedsUpdate || this.parent !== this.hsParent || this.visible !== this.hsShown || turn < 0 || !(clock.dt > 0)) return updateMatrixWorld.call(this, force);
    const again = this.hsAt === turn; this.hsAt = turn;      // asked twice in one picture: it came into view just now (world/index.js, wakeUp), and what moved in there meanwhile has to be seen at once
    if (!sleeps()) { calm(this, again); return; }
    for (const n of guests) if (under(n, this)) n.updateMatrixWorld(false);
  };
}
const SOME = 16, REST = 40, QUIET = 100;      // looked at once in so many pictures; so many looks without a movement and it counts as resting (longer than a second: the second hand of a clock)
/** Once per picture. Without it (tests, stills), and when no time passes (sys.dt = 0: somebody sets the scene for a picture), everything is looked at. */
let turn = -1, clock = { dt: 0 };
export function look(eye, sys) { clock = sys; turn = (turn + 1) & 1023; }
/** Somebody moves this node now (the physics, a joint, a hand): the thing it belongs to is looked at in every picture from now on, not only in its turn. Cheap, call it as often as you like. */
export function hint(node) { for (let o = node, p = o?.parent; p; o = p, p = p.parent) if (p.hsHot !== undefined) { o.hsCalm = 0; if (o.hsWatched !== true) { o.hsWatched = true; p.hsHot.push(o); } return; } }
/** A behaviour runs on this node also when nobody touches it: it may move parts of it by itself. */
export function lives(node) { for (let o = node, p = o?.parent; p; o = p, p = p.parent) if (p.hsHot !== undefined) { if (o.hsLives !== true) { o.hsLives = true; p.hsOldCount = -1; } return; } }
/** One look at a child of a room. True when it moved or may move without telling. */
function step(o) {
  if (o.hsPose === undefined) { if (!strangers.has(o)) strangers.add(o); o.updateMatrixWorld(false); return true; }
  const before = computed; foreign = false; o.updateMatrixWorld(false); if (computed !== before || foreign) { o.hsCalm = 0; return true; } o.hsCalm = (o.hsCalm ?? 0) + 1; return false;
}
/** A room in view. all: look at everything once. */
function calm(room, all) {
  if (room.matrixAutoUpdate) pose(room); if (room.matrixWorldNeedsUpdate) { updateMatrixWorld.call(room, false); return; }
  const c = lively(room), hot = room.hsHot, some = room.hsSome, rest = room.hsRest;
  if (all || room.hsOld !== room.hsLast || room.hsOldCount !== room.hsCount) {      // it came into view, or things came or went
    room.hsOld = room.hsLast; room.hsOldCount = room.hsCount; hot.length = some.length = rest.length = 0;
    for (let i = 0; i < c.length; i++) { const o = c[i]; step(o); if ((o.hsWatched = !(o.hsCalm > QUIET))) hot.push(o); (o.hsLives === true ? some : rest).push(o); } return;
  }
  for (let i = hot.length - 1; i >= 0; i--) { const o = hot[i]; if (o.parent === room) { step(o); if (!(o.hsCalm > QUIET)) continue; } o.hsWatched = false; hot[i] = hot[hot.length - 1]; hot.pop(); }
  for (let i = turn % SOME; i < some.length; i += SOME) { const o = some[i]; if (o.hsWatched !== true && step(o)) { o.hsWatched = true; hot.push(o); } }
  for (let i = turn % REST; i < rest.length; i += REST) { const o = rest[i]; if (o.hsWatched !== true && step(o)) { o.hsWatched = true; hot.push(o); } }
}
const under = (n, root) => { for (let o = n.parent; o; o = o.parent) if (o === root) return true; return false; };
/** Somebody needs this one matrix in between. What hangs below it is then old (hsStale) until the next frame, or until it is asked for too. */
function updateWorldMatrix(parents, children, force = false) {
  if (parents && this.parent?.updateWorldMatrix(true, false)) force = true; if (this.matrixAutoUpdate) pose(this);
  if (force || this.matrixWorldNeedsUpdate || this.parent !== this.hsParent || (children && this.hsStale)) { compute(this); this.hsStale = !children; force = true; if (parents) hint(this); }
  if (children) for (const c of this.children) c.updateWorldMatrix(false, true, force);
  return force || this.hsStale;
}

/** Returns false for objects with a matrix update of their own (skinned meshes, cameras): those stay as they are. */
export function rest(node) {
  if (node.hsPose) return true; if (node.updateMatrixWorld !== base.updateMatrixWorld || node.updateWorldMatrix !== base.updateWorldMatrix) return false;
  node.hsPose = new Float64Array(10).fill(NaN); node.hsTick = 0; node.hsStale = true; node.hsParent = null; node.hsShown = node.visible; node.hsCount = -1; node.hsLast = null; node.hsKids = null; node.updateMatrixWorld = updateMatrixWorld; node.updateWorldMatrix = updateWorldMatrix; return true;
}
export function unrest(node) { strangers.delete(node); stirred.delete(node); flipped.delete(node); if (node.hsPose) for (const k of ['hsPose', 'hsTick', 'hsStale', 'hsParent', 'hsShown', 'hsBolted', 'hsCount', 'hsLast', 'hsKids', 'hsCalm', 'hsWatched', 'hsLives', 'updateMatrixWorld', 'updateWorldMatrix']) delete node[k]; }
