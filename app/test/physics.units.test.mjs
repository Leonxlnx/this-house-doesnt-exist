// The metre conversion around Rapier (src/physics/units.js) and the distance bug it works around. Run: node app/test/physics.units.test.mjs [part of a test name]
import * as THREE from 'three';
import { PLATE, TUMBLER, fmt, kit, near, ok, run, say, test } from './physics.lib.mjs';
import { hullPart, trianglesOf } from '../src/physics/shapes.js';
import { vesselParts } from '../src/physics/vessel.js';

test('everything goes in and comes out in metres', async () => {
  const k = await kit(), R = k.RAPIER, w = k.phys.world, IDENT = { x: 0, y: 0, z: 0, w: 1 }; ok(!k.problems.length, k.problems[0]);
  const floor = w.createCollider(R.ColliderDesc.cuboid(2, 0.1, 2).setTranslation(0, -0.1, 0)), b = w.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(0.5, 1, -0.25).setLinvel(0.3, 0, 0)), c = w.createCollider(R.ColliderDesc.ball(0.05).setMass(0.2), b);
  near(b.translation().x, 0.5, 1e-6, 'translation'); near(b.linvel().x, 0.3, 1e-6, 'speed'); near(c.radius(), 0.05, 1e-6, 'radius'); near(c.shape.radius, 0.05, 1e-6, 'shape'); near(floor.halfExtents().x, 2, 1e-6, 'half extents'); near(floor.translation().y, -0.1, 1e-6, 'collider position');
  for (let i = 0; i < 12; i++) w.step(); near(b.linvel().y, -0.981, 0.002, 'free fall for 0.1 s'); near(b.translation().y, 1 - 0.049, 0.006, 'height after 0.1 s'); near(w.gravity.y, -9.81, 1e-9, 'gravity is untouched'); near(b.mass(), 0.2, 1e-6, 'mass'); near(b.principalInertia().x, 0.4 * 0.2 * 0.0025, 1e-6, 'inertia of a ball');
  b.setLinvel({ x: 0, y: 0, z: 0 }, true); b.applyImpulse({ x: 0.1, y: 0, z: 0 }, true); near(b.linvel().x, 0.5, 1e-5, 'impulse'); b.setLinvel({ x: 0, y: 0, z: 0 }, true); b.setAngvel({ x: 0, y: 2, z: 0 }, true); const p = b.translation(); near(Math.abs(b.velocityAtPoint({ x: p.x + 0.1, y: p.y, z: p.z }).z), 0.2, 1e-4, 'speed at a point');
  const hit = w.castRayAndGetNormal(new R.Ray({ x: -1, y: 1, z: -1 }, { x: 0, y: -1, z: 0 }), 5, true); near(hit.timeOfImpact, 1, 1e-4, 'ray length'); ok(!w.castRay(new R.Ray({ x: -1, y: 1, z: -1 }, { x: 0, y: -1, z: 0 }), 0.9, true), 'ray ends in front of the floor');
  const s = w.castShape({ x: -1, y: 1, z: -1 }, IDENT, { x: 0, y: -1, z: 0 }, new R.Ball(0.1), 0, 5, true); near(s.time_of_impact ?? s.timeOfImpact, 0.9, 2e-3, 'shape cast'); near(floor.projectPoint({ x: 0, y: 0.7, z: 0 }, true).point.y, 0, 1e-5, 'projection');
  let n = 0; w.intersectionsWithShape({ x: 1, y: 0.04, z: 1 }, IDENT, new R.Ball(0.05), () => { n++; return true; }); ok(n === 1, 'overlap'); n = 0; w.collidersWithAabbIntersectingAabb({ x: 1, y: 0.3, z: 1 }, { x: 0.1, y: 0.1, z: 0.1 }, () => { n++; return true; }); ok(n === 0, 'box query');
  const j = w.createImpulseJoint(R.JointData.prismatic({ x: 0, y: 0.5, z: 0 }, { x: 0, y: 0, z: 0 }, { x: 1, y: 0, z: 0 }), k.phys.ground, b, true); j.setLimits(0, 0.3); near(j.limitsMax(), 0.3, 1e-6, 'joint limit'); near(j.anchor1().y, 0.5, 1e-6, 'joint anchor'); b.setLinvel({ x: 2, y: 0, z: 0 }, true); for (let i = 0; i < 120; i++) w.step(); near(b.translation().x, 0.3, 0.01, 'stops at the limit of the rail'); near(b.translation().y, 0.5, 0.01, 'hangs on the rail');
});

test('no false contacts between the parts of two plates', async () => {
  const k = await kit(), p = k.lathe('p', PLATE, [0, 0, 0], { prop: true }); p.updateWorldMatrix(true, true); const parts = vesselParts((pts) => hullPart(k.RAPIER, pts), trianglesOf([p], new THREE.Matrix4())); let bad = 0, n = 0;
  for (let t = 0; t < 60; t++) {                                      // the next plate, lifted 1 to 2 mm: nothing touches
    const a = t * 1.31, q = { x: 0, y: Math.sin(a / 2), z: 0, w: Math.cos(a / 2) }, at = { x: 0.001 * Math.sin(t), y: 0.0102 + 0.001 * ((t % 5) / 4), z: 0.001 * Math.cos(t * 1.7) };
    const Q = new THREE.Quaternion(q.x, q.y, q.z, q.w), upper = parts.map((y) => ({ shape: y.shape, pos: new THREE.Vector3().copy(y.pos).applyQuaternion(Q).add(at), rot: new THREE.Quaternion().copy(y.rot).premultiply(Q) }));
    for (const x of parts) for (const y of upper) { const c = x.shape.contactShape(x.pos, x.rot, y.shape, y.pos, y.rot, 0.004); n++; if (c && c.distance < 0) bad++; }
  }
  say(`${bad} of ${n} poses with a false contact, ${parts.length} parts, volume ${fmt(parts.reduce((s, x) => s + x.vol, 0) * 1e6, 0)} cm3`); ok(bad === 0, 'no false contact');
});

test('a dish that stands beside its origin has its wall in the right place', async () => {
  const k = await kit(), g = new THREE.LatheGeometry(TUMBLER.map(([x, y]) => new THREE.Vector2(x, y)), 48).translate(0.3, 0.1, -0.2), tri = g.toNonIndexed().attributes.position.array, parts = vesselParts((pts) => hullPart(k.RAPIER, pts), tri);
  const inside = (x, y, z) => parts.some((p) => p.shape.containsPoint(p.pos, p.rot, { x, y, z })); let wall = 0, air = 0;
  for (let i = 0; i < 24; i++) { const a = (i / 24) * 2 * Math.PI + 0.05, c = Math.cos(a), s = Math.sin(a); if (inside(0.3 + 0.0335 * c, 0.16, -0.2 + 0.0335 * s)) wall++; if (!inside(0.3 + 0.025 * c, 0.16, -0.2 + 0.025 * s) && !inside(0.3 + 0.045 * c, 0.16, -0.2 + 0.045 * s)) air++; }
  say(`wall hit ${wall}/24, free inside and outside ${air}/24, ${parts.length} parts`); ok(wall === 24, 'wall'); ok(air === 24, 'air'); ok(inside(0.3, 0.104, -0.2), 'base');
});

await run();
