// Table football. {"behavior": "foosball", "foos": {numbers of foosball_table.py}} on the root. Parts: rod_0..7, bead_red_0..4, bead_yel_0..4, cup_l, cup_r. The ball is foosball_ball.js, its way over the field foosball_physics.js.
// A click on the table: the person plays the side he stands on against the house. The mouse is the wrist: forward and back pushes the rod, left and right turns it, a click or space shoots; the rod next to the ball is in the hand,
// keys 1 to 4 pick one. E ends it. A single rod can also be pulled and turned without that: hold its grip. First to five wins.
import * as THREE from 'three';
import { foosBalls } from './foosball_ball.js';
import { Foos, IN, OUT, PLAY, RED, YELLOW } from './foosball_physics.js';
const v3 = () => new THREE.Vector3(), _p = v3(), _v = v3(), _s = v3(), _q = new THREE.Quaternion(), Z = new THREE.Vector3(0, 0, 1), AXES = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2), clamp = (x, a, b) => (x < a ? a : x > b ? b : x), WIN = 5;

export default {
  name: 'foosball',
  setup(node, hs, sys) {
    this.sys = sys; this.f = new Foos(hs.foos ?? {}); this.t = this.f.t; this.t.FZ ??= 0.8; this.parts = {}; node.traverse((n) => { const p = sys.hs(n)?.part; if (p && !this.parts[p]) this.parts[p] = n; }); this.base = this.f.rods.map((r) => { const n = this.parts[`rod_${r.i}`]; return n ? { n, p: n.position.clone(), q: n.quaternion.clone(), s: 9, a: 9 } : null; });
    this.beads = {}; for (const c of ['red', 'yel']) this.beads[c] = [0, 1, 2, 3, 4].map((i) => { const n = this.parts[`bead_${c}_${i}`]; return n ? { n, z0: n.position.z, z: n.position.z, to: n.position.z } : null; }); this.score = { red: 0, yel: 0 }; this.on = false; this.side = RED; this.cur = null; this.e = null; this.pull = null; this.wait = 0; this.off = sys.events?.on?.('grab', (e) => { if (this.e?.rec.node === e.node) this.leaveBall(false, false); });
    this.offLock = sys.events?.on?.('lock', (on) => { if (!on) this.leave(); });
  },
  dispose() { this.leave(); this.off?.(); this.offLock?.(); if (this.e) this.leaveBall(false); },

  frame() { if (this.place) return this.place; const n = this.node; n.updateWorldMatrix(true, false); const q = new THREE.Quaternion(), m = new THREE.Matrix4().makeTranslation(0, this.t.FZ, 0).premultiply(n.matrixWorld); m.decompose(_p, q, _v); q.multiply(AXES); m.compose(_p, q, _s.set(1, 1, 1)); return (this.place = { m, inv: m.clone().invert(), q, qi: q.clone().invert() }); },
  inside(p, out = _v) { return out.copy(p).applyMatrix4(this.frame().inv); }, outside(x, y, z, out = _p) { return out.set(x, y, z).applyMatrix4(this.frame().m); },
  rec(node) { const r = this.sys.physics.byNode.get(node); return r?.body?.isValid?.() ? r : null; },
  part(ev) { let n = ev.node; for (let i = 0; n && i < 6; i++, n = n.parent) { const p = this.sys.hs(n)?.part; if (p) return p; if (n === this.node) break; } return ev.part ?? ''; },
  isBall(node) { return node ? [...foosBalls].find((b) => b.sys === this.sys && b.node === node) ?? null : null; },

  // ================================================================ hands
  prompt(ev) { if (this.on) return ''; if (ev.held) return this.isBall(ev.held) ? 'Throw the ball in' : null; return 'Play table football'; },
  interact(kind, ev) {
    if (ev.tool) return false; const p = this.part(ev);
    if (kind === 'press') { if (ev.held || !p.startsWith('rod_')) return false; const r = this.f.rods[+p.slice(4)]; if (!r) return false; r.held = true; r.rate = 70; const cam = this.inside(this.sys.camera.position, v3()); this.pull = { r, k: cam.y < 0 ? 1 : -1, moved: 0 }; return true; }
    if (kind === 'drag') { const d = this.pull; if (!d) return false; d.moved += Math.abs(ev.dx) + Math.abs(ev.dy); d.r.toSlide = clamp(d.r.toSlide + d.k * ev.dy, -d.r.stroke, d.r.stroke); d.r.toAngle += (d.k * ev.dx) / 0.022; return true; }
    if (kind === 'release') { const d = this.pull; this.pull = null; if (d) { d.r.held = false; if (ev.click && d.moved < 0.008) this.enter(); } return true; }
    if (kind !== 'use') return false; if (ev.held) { const b = this.isBall(ev.held); if (!b) return false; this.sys.grab?.drop?.(); this.takeBall(b); this.f.serve(this.inside(this.sys.camera.position, v3()).y < 0 ? -1 : 1); return true; } this.enter(); return true;
  },

  // ================================================================ the ball
  /** The ball belongs to foosball_physics.js from now on. */
  takeBall(ball) { const r = this.rec(ball.node); if (!r || this.e) return !!this.e; const q = r.body.rotation(); r.body.setBodyType(this.sys.RAPIER.RigidBodyType.KinematicPositionBased, true); this.e = { ball, rec: r, from: new THREE.Quaternion(q.x, q.y, q.z, q.w) }; this.f.ball.spin = [0, 0, 0, 1]; this.rest = 0; return true; },
  leaveBall(speed = true, wake = true) { const e = this.e; this.e = null; this.f.ball.state = OUT; const b = e?.rec.body; if (!b?.isValid?.() || !wake) { if (b?.isValid?.()) b.setBodyType(this.sys.RAPIER.RigidBodyType.Dynamic, true); return; } b.setBodyType(this.sys.RAPIER.RigidBodyType.Dynamic, true); const f = this.f.ball; b.setLinvel(speed ? _v.set(f.vx, f.vy, 0).applyQuaternion(this.frame().q) : { x: 0, y: 0, z: 0 }, true); b.setAngvel({ x: 0, y: 0, z: 0 }, true); },
  /** The nearest ball that belongs here. */
  find() { let best = null, d = 4; for (const b of foosBalls) { const r = b.sys === this.sys ? this.rec(b.node) : null; if (!r || r.held) continue; const l = this.outside(0, 0, 0, _p).distanceTo(_v.copy(r.body.translation())); if (l < d) { d = l; best = b; } } return best; },
  serve() { const b = this.e?.ball ?? this.find(); if (!b) { if (!this.missed) { this.missed = true; this.sys.ui?.note?.('The ball is missing', 3); } return false; } this.missed = false; this.takeBall(b); this.f.serve(this.last ?? -1); this.last = -(this.last ?? -1); return true; },
  goal(side) {                                                                                                         // side +1: red scored
    const c = side > 0 ? 'red' : 'yel', e = this.e; this.score[c]++; try { this.sys.audio?.play?.('pocket_drop', { at: this.outside(side * this.t.FX, 0, 0, v3()), gain: 0.7 }); } catch { /* no sound */ } if (e) { const [cx, cz] = this.t.cup ?? [0.737, 0.673]; this.leaveBall(false); const b = e.rec.body; this.outside(side * cx, 0, cz + this.t.R + 0.006 - this.t.FZ, _p); b.setTranslation(_p, true); }
    this.count(); if (this.score[c] >= WIN) { const { red, yel } = this.score, mine = this.on && (side > 0) === (this.side === RED); this.sys.ui?.note?.(`${side > 0 ? 'Red' : 'Yellow'} wins ${Math.max(red, yel)} to ${Math.min(red, yel)}${this.on ? (mine ? ', well played' : '') : ''}`, 5); this.fresh = 3.5; } this.wait = this.on ? (this.fresh ? 5 : 1.8) : 0;
  },
  count() { for (const c of ['red', 'yel']) this.beads[c].forEach((b, i) => { if (!b) return; const k = 4 - i, over = k < this.score[c]; b.to = over ? b.z0 - (0.1340 - 0.0188 * k - (-0.1340 + 0.0188 * i)) : b.z0; }); },

  // ================================================================ playing
  enter() {
    const { sys } = this; if (this.on || !sys.input?.capture) return; const pl = sys.player; this.side = this.inside(sys.camera.position, v3()).y < 0 ? RED : YELLOW; this.on = true; if (pl) pl.frozen = true; this.fov = sys.view?.fov ?? 0; this.free = sys.input.capture((e) => this.key(e)); this.pick = null; this.shot = 0; this.skip = 2; this.wait = 0.5;
    if (!this.told) { this.told = true; sys.ui?.note?.('The mouse is your wrist: push, pull and turn. A click shoots, 1 to 4 pick a rod, E steps back', 6); } sys.events?.emit?.('play', { on: true, node: this.node, notes: false });
  },
  leave() { if (!this.on) return; const { sys } = this; this.on = false; this.free?.(); this.free = null; if (sys.player) sys.player.frozen = false; this.back = this.fov; for (const r of this.f.rods) { r.held = false; r.rate = 12; r.toAngle = Math.round(r.angle / (2 * Math.PI)) * 2 * Math.PI; } this.cur = null; sys.events?.emit?.('play', { on: false, node: this.node }); },
  key(e) {
    if (e.type === 'keyup') return false; if (['KeyE', 'KeyQ', 'Escape'].includes(e.code)) { this.leave(); return e.code !== 'Escape'; } const n = { Digit1: 0, Digit2: 1, Digit3: 2, Digit4: 3 }[e.code]; if (n !== undefined) { const own = this.f.rods.filter((r) => r.side === this.side).sort((a, b) => (a.x - b.x) * this.side); this.pick = own[n]; this.pickT = 2.5; return true; }
    if (e.code === 'Space') { if (!e.repeat) this.shoot(); return true; } return ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyF', 'KeyC'].includes(e.code);
  },
  shoot() { if (!(this.shot > 0)) this.shot = 0.26; },
  /** The hand of the person on the rod next to the ball. */
  play(dt) {
    const { f, sys } = this, inp = sys.input, k = this.side; if (this.pickT > 0) this.pickT -= dt; else this.pick = null; const want = this.pick ?? (f.ball.state === PLAY ? f.best(k) : this.cur ?? f.best(k)); this.hold = (this.hold ?? 0) - dt;
    if (want && want !== this.cur && (this.hold <= 0 || this.pick) && !(this.shot > 0)) { if (this.cur) { this.cur.held = false; this.cur.toAngle = Math.round(this.cur.angle / (2 * Math.PI)) * 2 * Math.PI; } this.cur = want; want.held = true; want.toSlide = want.slide; want.toAngle = want.angle; this.hold = 0.18; } const r = this.cur; if (!r) return; r.rate = 70;
    if (this.skip > 0) this.skip--; else { r.toSlide = clamp(r.toSlide - k * (inp.dy ?? 0) * 0.00085, -r.stroke, r.stroke); r.toAngle += k * (inp.dx ?? 0) * 0.0075; } if (inp.pressed?.('Mouse0')) this.shoot();
    if (this.shot > 0) { const s = this.shot; this.shot -= dt; const flat = Math.round(r.angle / (2 * Math.PI)) * 2 * Math.PI; r.toAngle = flat + k * (s > 0.18 ? -0.85 : s > 0.06 ? 1.05 : 0); }
  },
  update(dt) {
    const { sys } = this, pl = sys.player; if (this.on) { this.outside(0, -0.06 * this.side, -0.02, _p); _p.sub(pl?.eye ?? sys.camera.position); const k = 1 - Math.exp(-dt * 5), yaw = Math.atan2(-_p.x, -_p.z), pitch = Math.atan2(_p.y, Math.hypot(_p.x, _p.z)); if (pl?.yaw !== undefined) { pl.yaw += Math.atan2(Math.sin(yaw - pl.yaw), Math.cos(yaw - pl.yaw)) * k; pl.pitch += (pitch - pl.pitch) * k; } if (this.fov && sys.setFov) { const now = sys.view.fov, want = Math.min(this.fov, 62); sys.setFov(now + (want - now) * k); } if (_p.length() > 2.6) this.leave(); else this.play(dt); }
    else if (this.back) { const d = this.back - (sys.view?.fov ?? this.back); if (!sys.setFov || Math.abs(d) < 0.1) { sys.setFov?.(this.back); this.back = 0; } else sys.setFov(sys.view.fov + d * (1 - Math.exp(-dt * 7))); } this.show(dt);
  },
  show(dt) {
    const touch = (n) => { if (n.matrixAutoUpdate === false) { n.updateMatrix(); n.matrixWorldNeedsUpdate = true; } this.sys.world?.touch?.(n); };
    this.f.rods.forEach((r, i) => { const b = this.base[i]; if (!b || (Math.abs(b.s - r.slide) < 2e-5 && Math.abs(b.a - r.angle) < 2e-4)) return; b.s = r.slide; b.a = r.angle; b.n.position.set(b.p.x, b.p.y, b.p.z - r.slide); b.n.quaternion.copy(b.q).multiply(_q.setFromAxisAngle(Z, r.angle)); touch(b.n); });
    for (const c of ['red', 'yel']) for (const b of this.beads[c]) if (b && Math.abs(b.z - b.to) > 1e-5) { const d = b.to - b.z; b.z += clamp(d, -0.7 * dt, 0.7 * dt); b.n.position.z = b.z; touch(b.n); if (Math.abs(b.z - b.to) < 1e-5) try { this.sys.audio?.impact?.('wood', 'wood', 0.02, b.n.getWorldPosition(v3())); } catch { /* no sound */ } }
  },
  fixed(h) {
    const { f } = this; if (this.fresh > 0 && (this.fresh -= h) <= 0) { this.fresh = 0; this.score = { red: 0, yel: 0 }; this.count(); } if (this.on) { f.play(-this.side, h); f.play(this.side, h, false); if (f.ball.state !== PLAY && (this.wait -= h) <= 0) { this.wait = 3; this.serve(); } if (f.quiet > 3.5) { f.quiet = 0; f.serve(this.last ?? -1); } }
    if (!this.e) for (const b of foosBalls) { if (b.sys !== this.sys) continue; const r = this.sys.physics.byNode.get(b.node); if (!r?.body || !r.awake || r.held) continue; const l = r.body.linvel(); if (Math.hypot(l.x, l.z) < 0.03 && Math.abs(l.y) < 0.25) continue; const p = this.inside(_p.copy(r.body.translation())), { FX, FY, R } = this.t; if (Math.abs(p.x) < FX - R * 0.8 && Math.abs(p.y) < FY - R * 0.8 && p.z > R - 0.004 && p.z < R + 0.010) { const x = p.x, y = p.y; _v.set(l.x, l.y, l.z).applyQuaternion(this.frame().qi); const vx = _v.x, vy = _v.y; this.takeBall(b); f.drop(x, y, vx, vy); break; } }
    if (!this.e && !this.on && !this.pull && f.rods.every((r) => Math.abs(r.toSlide - r.slide) + Math.abs(r.toAngle - r.angle) < 1e-5)) return; f.step(h); if (f.events.length) this.hear();
    const e = this.e, b = f.ball; if (!e) return; if (b.state === IN) { this.goal(b.goal); return; } if (b.state !== PLAY) return; if (!this.on && f.quiet > 0.4) { this.leaveBall(false); return; }
    const F = this.frame(); this.outside(b.x, b.y, this.t.R, _p); _q.set(...b.spin).premultiply(F.q).multiply(F.qi).multiply(e.from); e.rec.body.setNextKinematicTranslation(_p); e.rec.body.setNextKinematicRotation(_q);
  },
  hear() { const a = this.sys.audio, ev = this.f.events; ev.sort((x, y) => y.v - x.v); let n = 0; for (const e of ev) { if (++n > 3) break; const at = this.outside(e.x, e.y, 0.02, v3()); try { if (e.type === 'foot') a?.impact?.('plastic', 'plastic', e.v * 0.022, at); else if (e.type === 'wall') a?.impact?.('plastic', 'wood', e.v * 0.024, at); else if (e.type === 'post') a?.impact?.('plastic', 'metal', e.v * 0.022, at); else if (e.type === 'stop') a?.impact?.('rubber', 'wood', Math.min(e.v, 3) * 0.05, at); else if (e.type === 'serve') a?.impact?.('plastic', 'wood', 0.03, at); } catch (x) { this.sys.report?.('foosball sound', x); } } ev.length = 0; },
};
