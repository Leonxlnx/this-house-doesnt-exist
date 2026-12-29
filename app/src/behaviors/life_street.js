// A car passes on Larkspur Lane: engine and tyres come nearer, pass and go, in the dark its headlights throw the shape of the front windows onto the
// ceilings and walls of the rooms, where it wanders the other way round. The light is computed as it is: from each lamp through the glass of each
// window onto the inside of the room (one box per room, only while a car passes and only when it is dark). It brakes for somebody on the road.
// Seen from outside: a car of the house pack if one is loaded somewhere, at night else a dark shape with lamps. In daylight without such a car it only
// passes while nobody can see the street.
import { THREE, Voice, between, clamp, ease, hide, isDay, isNight, lifeOf, matte, outside, say, show, things, tone, undo } from './life_common.js';
import { createTown } from '../world/town.js';
import { Parked, Traffic } from '../world/town_traffic.js';

const MID = -19.1, BEND = 140, S0 = -52, S1 = 62;           // the street as in blender/assets/outside/site_common.py: middle, radius of the bends, straight part (Blender metres)
const ROAD = -0.82, OURS = 19.6 - S0;                        // height of the asphalt; metres from the west end of the straight part to our driveway, where the round begins to count (one drives on the right: Parked.lane)
const FROM = -118, TO = 128, SPEED = [9.4, 12.6];            // stations where it comes and goes, m/s: 21 to 28 mph in a 25 mph street
const LAMP = { x: 2.05, y: 0.66, z: 0.68 };                  // headlamps in the frame of the car: ahead, up, to each side
const BEAM = 5200, STRAY = 420, SEE = 3;                     // candela on the axis and above the cut-off. SEE: a phone lifts a dark room, the eye does the same within minutes
const _p = new THREE.Vector3(), _q = new THREE.Vector3(), _b = new THREE.Box3(), TURN = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 2);           // assets look to -y in Blender, +z here; this car drives to its +x
const MAXW = 4, MAXH = 5, PARKED = (e) => /^cars\//.test(e.asset ?? '') && !/interior|bike|door|wheel|trailer/.test(e.asset);
const HOUSE = { x: [0, 16], z: [-11.8, 0] }, face = (at, ends) => (Math.abs(at - ends[0]) < 0.05 || Math.abs(at - ends[1]) < 0.05 ? 0.10 : 0.06) + 0.006;        // plaster lies 10 cm inside of the line of an outer wall, 6 cm of an inner one

const VERT = 'varying vec3 vP; varying vec3 vN; void main() { vec4 w = modelMatrix * vec4( position, 1.0 ); vP = w.xyz; vN = -normalize( mat3( modelMatrix ) * normal ); gl_Position = projectionMatrix * viewMatrix * w; }';
const FRAG = /* glsl */`
#define MAXW ${MAXW}
#define MAXH ${MAXH}
uniform vec3 uLamp[2]; uniform vec3 uAxis; uniform vec4 uWin[MAXW]; uniform float uWinZ[MAXW]; uniform int uWins; uniform vec3 uHoleA[MAXH]; uniform vec3 uHoleB[MAXH]; uniform int uHoles; uniform float uGain;
varying vec3 vP; varying vec3 vN;
float inside( float x, float a, float b, float s ) { return smoothstep( a - s, a + s, x ) * ( 1.0 - smoothstep( b - s, b + s, x ) ); }
void main() {
  for ( int i = 0; i < MAXH; i ++ ) { if ( i >= uHoles ) break; if ( all( greaterThan( vP, uHoleA[ i ] ) ) && all( lessThan( vP, uHoleB[ i ] ) ) ) discard; }   // doorways: there is no wall
  float sum = 0.0;
  for ( int l = 0; l < 2; l ++ ) {
    vec3 d = vP - uLamp[ l ]; float dist = length( d ); vec3 u = d / dist; float face = max( dot( -u, normalize( vN ) ), 0.0 ), along = dot( u, uAxis );
    if ( face <= 0.0 ) continue; float I = ( ${BEAM.toFixed(1)} * exp( - ( 1.0 - max( along, 0.0 ) ) * 24.0 ) * exp( - max( u.y, 0.0 ) * 9.0 ) + ${STRAY.toFixed(1)} ) * smoothstep( -0.15, 0.3, along );
    for ( int w = 0; w < MAXW; w ++ ) {
      if ( w >= uWins ) break; float t = ( uWinZ[ w ] - uLamp[ l ].z ) / d.z; if ( t <= 0.0 || t >= 1.0 ) continue;
      vec2 h = uLamp[ l ].xy + d.xy * t; vec4 r = uWin[ w ]; float s = 0.010 + 0.09 * ( 1.0 - t ) ;                      // a lamp is 18 cm wide: the edge is as soft as the way behind the glass is long
      float m = inside( h.x, r.x, r.y, s ) * inside( h.y, r.z, r.w, s ), my = 0.5 * ( r.z + r.w ), mx = 0.5 * ( r.x + r.y );
      m *= 1.0 - inside( h.y, my - 0.024, my + 0.024, s ) * smoothstep( 0.0, 0.03, 0.035 - s * 0.5 ); if ( r.y - r.x > 1.5 ) m *= 1.0 - 0.8 * inside( h.x, mx - 0.03, mx + 0.03, s );   // meeting rail and mullion
      sum += m * I * face / ( dist * dist );
    }
  }
  if ( sum <= 0.0 ) discard; gl_FragColor = vec4( vec3( 0.97, 1.0, 1.03 ) * sum * uGain, 0.0 );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/** Point of the street at station s, `off` metres to the north of its middle, in three axes. Returns the heading (radians about the vertical axis, 0 = east). */
export function streetAt(s, off, out) {
  if (s > S1) { const a = (s - S1) / BEND, r = BEND - off; out.set(S1 + r * Math.sin(a), ROAD, -(MID + BEND - r * Math.cos(a))); return a; }
  if (s < S0) { const a = (S0 - s) / BEND, r = BEND + off; out.set(S0 - r * Math.sin(a), ROAD, -(MID - BEND + r * Math.cos(a))); return a; }
  out.set(s, ROAD, -(MID + off)); return 0;
}

export default {
  name: 'life_street', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.off = []; this.car = new THREE.Object3D(); this.car.name = 'life_car'; this.car.userData = { fx: true }; this.car.visible = false; node.add(this.car); this.tyres = new Voice(sys, 'street', this.car, 82); this.engine = new Voice(sys, 'car_engine', this.car, 71);
    this.lamps = [new THREE.Vector3(), new THREE.Vector3()]; this.axis = new THREE.Vector3(1, 0, 0); this.boxes = []; this.look = 0; this.body = null; this.shape = null; this.beam = null; this.running = false; this.dark = false; this.town = this.life.town = createTown(sys);
    this.life.act({ id: 'car', family: 'street', loud: 1, every: [80, 260], first: [30, 110], max: 90, when: () => !this.traffic?.on && (isNight(sys) ? this.life.t > (this.not ?? 0) : true) && (this.cars().length > 0 || isNight(sys) || !this.watched()), start: () => this.begin(), update: (dt) => this.drive(dt), stop: () => this.end() });
  },
  /** The made neighbourhood (world/town.js) lives with the street: it is fetched when somebody is outside or in the car. */
  update(dt) {
    const t = this.town; if (!t) return; t.update(dt); if (!t.ready) return; if (this.sys.town !== t) this.sys.town = t;
    if (!this.traffic) { this.mine = []; this.me = { x: 0, z: 0, yaw: 0, half: 2.3, wide: 0.95 }; this.near = new THREE.Object3D(); this.node.add(this.near); this.near.userData = { fx: true }; this.roll = new Voice(this.sys, 'street', this.near, 80); this.hum = new Voice(this.sys, 'car_engine', this.near, 70); this.traffic = new Traffic(t, { more: () => { this.mine.length = 0; if (this.running) { this.me.x = this.car.position.x; this.me.z = this.car.position.z; this.me.yaw = this.car.rotation.y + Math.PI / 2; this.mine.push(this.me); } return this.mine; }, parked: () => this.standing(), horn: (c) => { this.near.position.set(c.x, c.y + 0.7, c.z); this.near.updateMatrixWorld(true); this.beep(this.near); } }); }
    const T = this.traffic; T.update(dt, t.group.visible); if (!T.on) { this.roll.stop(1); this.hum.stop(1); return; }
    let best = null, d = 1e9; const e = this.sys.camera.position; for (const c of T.cars) { const q = Math.hypot(c.x - e.x, c.z - e.z); if (q < d) { d = q; best = c; } } this.near.position.set(best.x, best.y + 0.6, best.z); this.near.updateMatrixWorld(true); const k = clamp(best.v / 9), far = clamp((150 - d) / 60); this.roll.set(0.42 * far * k ** 1.2, 0.8 + 0.3 * k); this.hum.set(0.4 * far * (0.5 + 0.5 * k), 0.75 + 0.4 * k);
  },
  dispose() { this.roll?.stop(); this.hum?.stop(); this.near?.removeFromParent(); if (this.town) { if (this.sys.town === this.town) this.sys.town = null; this.town.dispose(); this.town = null; } this.life.drop('car'); this.end(); undo(this.off); for (const b of this.boxes) { b.mesh.removeFromParent(); b.mesh.geometry.dispose(); b.mesh.material.dispose(); } this.car.removeFromParent(); },

  // ---------------------------------------------------------------- the car
  /** Somebody stands where the street can be seen: outside in front of the house, or within four metres of the front wall. */
  watched() { const e = this.sys.camera?.position; if (!e) return true; const y = -e.z; return outside(this.sys) ? y < 1 : y < 4; },
  /** A parked car of the pack that can be copied for a drive. */
  cars() { const l = things(this.sys, 'cars', PARKED); if (!l.length) this.life.found.delete('cars'); return l; },          // none: asked before the street was there, look again next time
  /** Where they stand. A pickup is wider than the others. */
  standing() { return this.cars().filter((e) => e.node?.parent).map((e) => { e.node.getWorldPosition(_p); _q.set(0, 0, 1).transformDirection(e.node.matrixWorld); return { x: _p.x, z: _p.z, yaw: Math.atan2(_q.x, _q.z), half: /pickup/.test(e.asset) ? 2.8 : 2.35, wide: /pickup/.test(e.asset) ? 1.02 : 0.95 }; }); },
  begin() {
    const r = this.r; this.dir = r() < 0.5 ? 1 : -1; this.s = this.dir > 0 ? FROM : TO; this.want = between(r, ...SPEED); this.v = this.want; this.stood = 0; this.waits = false; this.dark = !isDay(this.sys); this.parks = new Parked(this.standing()); this.running = true; this.dress(); this.car.visible = true; this.place(); this.last = Math.abs(this.range()); this.rate = 1; this.look = 0; return true;
  },
  end() {
    this.running = false; this.car.visible = false; this.tyres.stop(1.2); this.engine.stop(1.2); this.beam?.remove?.(); this.beam = null; for (const b of this.boxes) b.mesh.visible = false; this.not = this.life.t + between(this.r, 60, 260);
    if (this.body) { hide(this.sys, this.body); this.body = null; } this.wheels = null;
  },
  range() { this.car.getWorldPosition(_p); return _p.distanceTo(this.sys.camera?.position ?? _q.set(0, 0, 0)); },
  place() { if (!this.parks.cars.length && this.traffic?.park.cars.length) this.parks = this.traffic.park; const m = this.s - S0 - OURS, side = -this.dir, turn = Math.atan(this.parks.lane(side, m + 0.5) - this.parks.lane(side, m - 0.5)), a = streetAt(this.s, this.parks.lane(side, m), this.car.position) + turn; this.car.rotation.y = this.dir > 0 ? a : Math.PI + a; this.car.updateMatrixWorld(true); if (this.body) { this.body.position.copy(this.car.position); this.body.quaternion.copy(this.car.quaternion).multiply(TURN); } },
  /** The right side of the road, a steady foot on the pedal, slower in the bends; it stops for a person on the road, waits, and after a while sounds its horn. */
  drive(dt) {
    const bend = this.s > S1 - 8 || this.s < S0 + 8, block = (this.waits = this.blocked()); this.v = ease(this.v, block ? 0 : bend ? this.want * 0.82 : this.want, dt, block ? 0.55 : 1.8); if (block) { this.v = Math.max(0, this.v - 3 * dt); this.stood += dt; if (this.stood > 9) { this.stood = 0; this.horn(); } } else this.stood = 0;
    this.s += this.dir * this.v * dt; this.place(); const d = this.range(), closing = clamp((this.last - d) / Math.max(dt, 1e-3), -20, 20); this.last = d; this.rate = ease(this.rate, 1 + closing / 343, dt, 0.12); const end = Math.min(1, Math.min(this.s - FROM, TO - this.s) / 25 + 0.02), k = clamp(this.v / 11);
    this.tyres.set(0.5 * clamp(end) * k ** 1.2, this.rate * (0.85 + 0.35 * k)); this.engine.set(0.5 * clamp(end) * (0.55 + 0.45 * k), this.rate * (0.8 + 0.45 * k)); if (this.wheels) for (let i = 0; i < this.wheels.length; i++) this.wheels[i].rotateX((this.v * dt) / 0.34);
    if (this.dark) this.shine(dt); return this.dir > 0 ? this.s > TO : this.s < FROM;
  },
  blocked() {
    const c = this.sys.car, ahead = (x, z, y, half) => { _q.set(x, y, z); this.car.worldToLocal(_q); const free = _q.x - 2.3 - half; return _q.x > 0.5 && free < (this.waits ? 5 : 3 + (this.v * this.v) / 5) && Math.abs(_q.z) < 2.1 && Math.abs(_q.y) < 4; };
    if (c) { const s = Math.sin(c.yaw), k = Math.cos(c.yaw); for (let i = -1; i < 2; i++) if (ahead(c.x + s * 1.45 * i, c.z + k * 1.45 * i, c.y, 1)) return true; } if (this.traffic?.on) for (const t of this.traffic.cars) if (Math.abs(t.x - this.car.position.x) < 40 && ahead(t.x, t.z, t.y, 2.3)) return true;
    const e = this.sys.camera?.position; if (c?.driving || !e || !outside(this.sys)) return false; _q.copy(e); this.car.worldToLocal(_q); return _q.x > 1.5 && _q.x < (this.waits ? 26 : 7 + this.v * 1.6) && Math.abs(_q.z) < 1.5 && Math.abs(_q.y) < 3; },
  horn() { this.beep(this.car); },
  beep(at) { for (const f of [415, 500]) tone(this.sys, { at, freq: f, partials: [1, 0.8, 0.7, 0.5, 0.4, 0.3, 0.2], db: 84, gain: 0.5, attack: 0.01, hold: 0.28, decay: 0.06 }); },

  /** What one sees: a copy of a parked car, or in the dark a shape with lamps. */
  dress() {
    const cars = this.cars().filter((e) => e.node?.parent); this.wheels = null; if (cars.length) {
      const src = cars[Math.floor(this.r() * cars.length)].node, b = src.clone(true), drop = []; this.wheels = []; b.traverse((n) => { if (/^col_/.test(n.name) || n.isLight) drop.push(n); const h = String(n.userData?.hs ?? ''); if (/"part":\s*"wheel/.test(h) || /^wheel/.test(n.name)) { this.wheels.push(n); n.matrixAutoUpdate = true; } n.userData = n === b ? { id: 'life_car_body', fx: true } : {}; }); for (const n of drop) n.removeFromParent();
      b.visible = true; b.matrixAutoUpdate = true; b.position.copy(this.car.position); this.body = show(this.sys, b);           // in the scene itself, not below this.car: what hangs below a node the world does not know is drawn as it is, and a second time from the list of the world
    }
    if (!this.shape) this.shape = this.build(); this.shape.hull.visible = !this.body; this.shape.lamps.visible = this.dark; if (this.dark) { const u = this.sys.fx?.unit?.value ?? 0.0004; this.shape.white.color.setRGB(1, 1, 1.02).multiplyScalar(Math.min(40, 2.6e5 * u)); this.shape.red.color.setRGB(1, 0.05, 0.02).multiplyScalar(Math.min(6, 2500 * u));
      this.beam ??= this.sys.lights?.small?.(this.shape.eye, { type: 'spot', watts: 26, kelvin: 5600, range: 26, angle: 21, blend: 0.7, dir: [1, 0, -0.07] }) ?? null; }                   // onto the road in front of it; the cone never reaches the house, 17 m to the side
  },
  build() {
    const lamps = new THREE.Group(), hull = new THREE.Group(), eye = new THREE.Object3D(), white = new THREE.MeshBasicMaterial({ name: 'life_headlamp' }), red = new THREE.MeshBasicMaterial({ name: 'life_taillamp' }); eye.position.set(LAMP.x, LAMP.y, 0); lamps.add(eye);
    const disc = new THREE.CircleGeometry(0.075, 14), bar = new THREE.PlaneGeometry(0.30, 0.09); for (const z of [-1, 1]) { const f = new THREE.Mesh(disc, white); f.position.set(LAMP.x + 0.02, LAMP.y, z * LAMP.z); f.rotation.y = Math.PI / 2; const t = new THREE.Mesh(bar, red); t.position.set(-2.28, 0.82, z * 0.66); t.rotation.y = -Math.PI / 2; lamps.add(f, t); }
    // side view of a small sedan, 4.5 m long and 1.45 m high, dark: at night it is only an outline against the neighbours' lamps
    const P = [[-2.25, 0.32], [-2.27, 0.78], [-2.1, 0.98], [-1.45, 1.02], [-0.85, 1.4], [0.35, 1.45], [1.05, 1.02], [1.95, 0.86], [2.2, 0.66], [2.2, 0.3]], s = new THREE.Shape(P.map(([x, y]) => new THREE.Vector2(x, y))), g = new THREE.ExtrudeGeometry(s, { depth: 1.62, bevelEnabled: true, bevelThickness: 0.07, bevelSize: 0.05, bevelSegments: 2, steps: 1 }); g.translate(0, 0, -0.81);
    hull.add(new THREE.Mesh(g, matte('plastic_black', 0x14161a, 0.4))); const w = new THREE.CylinderGeometry(0.33, 0.33, 0.2, 18); w.rotateX(Math.PI / 2); for (const x of [-1.35, 1.38]) for (const z of [-0.78, 0.78]) { const m = new THREE.Mesh(w, matte('rubber_black', 0x0c0c0c, 0.9)); m.position.set(x, 0.33, z); hull.add(m); }
    this.car.add(lamps, hull); return { lamps, hull, eye, white, red };
  },

  // ---------------------------------------------------------------- its light in the rooms
  shine(dt) {
    this.car.updateMatrixWorld(true); this.lamps[0].set(LAMP.x, LAMP.y, -LAMP.z).applyMatrix4(this.car.matrixWorld); this.lamps[1].set(LAMP.x, LAMP.y, LAMP.z).applyMatrix4(this.car.matrixWorld); this.axis.set(1, -0.012, 0).transformDirection(this.car.matrixWorld);
    if ((this.look -= dt) <= 0) { this.look = 0.4; this.rooms(); }
  },
  /** The room with the person and the ones in view that have a window to the street: two at most. */
  rooms() {
    const W = this.sys.world, plan = W?.plan; for (const b of this.boxes) b.keep = false; if (!plan?.links) return; let n = 0; const take = (id) => { if (n >= 2 || !id || this.boxes.some((b) => b.keep && b.id === id)) return; if (this.fit(id)) n++; };
    take(W.current); for (const id of W.visibility?.visibleRooms ?? []) take(id); for (const b of this.boxes) if (!b.keep) { b.mesh.visible = false; b.id = null; }
  },
  fit(id) {
    let b = this.boxes.find((x) => x.id === id); if (b) { b.keep = true; b.mesh.visible = b.wins > 0; return b.wins > 0; }
    const plan = this.sys.world.plan, room = plan.rooms.get(id); if (!room) return false; const wins = [], holes = []; _b.makeEmpty(); for (const x of room.boxes) if (x.max.y - x.min.y > 1.5) _b.union(x);
    for (const p of plan.links.get(id) ?? []) { const out = p.a === 'outside' || p.b === 'outside'; if (out && !p.solid && !p.open && !p.door && Math.abs(p.normal.z) > 0.95 && p.center.z > (_b.min.z + _b.max.z) / 2 && wins.length < MAXW) wins.push(p.box); else if (holes.length < MAXH) holes.push(p.box); } if (!wins.length || room.level === 'f3') return false;
    b = this.boxes.find((x) => !x.keep) ?? null; if (!b) { if (this.boxes.length >= 2) return false; b = this.box(); this.boxes.push(b); } b.id = id; b.keep = true; b.wins = wins.length;
    // the boxes of the plan start 0.3 m under the floor and end inside the slab above: ceilings are at 3.05 and 6.14 m (HOUSE.md). 6 mm off every face, so it lies on the plaster
    const y0 = _b.min.y + 0.3, y1 = _b.max.y > 5 ? 6.14 : 3.05, u = b.u, x0 = _b.min.x + face(_b.min.x, HOUSE.x), x1 = _b.max.x - face(_b.max.x, HOUSE.x), z0 = _b.min.z + face(_b.min.z, HOUSE.z), z1 = _b.max.z - face(_b.max.z, HOUSE.z); b.mesh.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); b.mesh.scale.set(x1 - x0, y1 - y0 - 0.012, z1 - z0); b.mesh.updateMatrixWorld(true); b.mesh.visible = true;
    u.uWins.value = wins.length; wins.forEach((w, i) => { u.uWin.value[i].set(w.min.x + 0.07, w.max.x - 0.07, w.min.y + 0.07, w.max.y - 0.07); u.uWinZ.value[i] = (w.min.z + w.max.z) / 2; }); u.uHoles.value = holes.length; holes.forEach((h, i) => { u.uHoleA.value[i].copy(h.min).subScalar(0.12); u.uHoleB.value[i].copy(h.max).addScalar(0.12); });         // 7 cm of frame and sash on every side
    return true;
  },
  box() {
    const v3 = (n) => Array.from({ length: n }, () => new THREE.Vector3()), u = { uLamp: { value: this.lamps }, uAxis: { value: this.axis }, uWin: { value: Array.from({ length: MAXW }, () => new THREE.Vector4()) }, uWinZ: { value: new Float32Array(MAXW) }, uWins: { value: 0 }, uHoleA: { value: v3(MAXH) }, uHoleB: { value: v3(MAXH) }, uHoles: { value: 0 }, uGain: { value: (0.72 * 0.75 * SEE * (this.sys.fx?.unit?.value ?? 0.0004)) / Math.PI } };       // paint x glass / pi: lux to cd/m2
    const m = new THREE.ShaderMaterial({ name: 'life_headlights', uniforms: u, vertexShader: VERT, fragmentShader: FRAG, side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }), mesh = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), m);
    mesh.name = 'life_headlights'; mesh.userData = { fx: true }; mesh.frustumCulled = false; mesh.renderOrder = 3; this.node.add(mesh); return { mesh, u, id: null, keep: false, wins: 0 };
  },
};
