// Photo mode: time stands still, the camera flies free. Lens, soft background, what is sharp, brightness, tilt; the picture is saved as a file.
//
// The loop of the house is paused (sys.paused) and this file draws the pictures itself: loop.simulate(0) moves nothing but lets every module look at the new camera, loop.draw() draws.
// A soft background needs many pictures (lens.js). As soon as the camera rests they are added up over the picture on the screen; the real photo takes more of them in full size.
import * as THREE from 'three';
import { fill, h } from './dom.js';
import { t } from './lang/index.js';
import { FAR, Film, LENS, NEAR, SHAPES, aperture, crop, fileName, fovToMm, lensAt, lensPlace, lensPoint, metresAt, metresPlace, mmToFov, shear } from './lens.js';
import { choices, slider } from './sheets.js';

/** Walking pace of the camera, m/s, with Shift, and how fast it gets there. */
const SPEED = 1.1, FAST = 4, SOFT = 9;
/** The camera stops this far in front of walls and furniture, metres. */
const GAP = 0.13;
/** Radians per pixel at 76 degrees; a long lens turns slower. */
const TURN = 0.0032;
/** Pictures through the lens: on the screen, in the photo; drawings per picture, because the renderer needs a few to settle. */
const LOOK = 24, FINAL = 72, DRAWS = 2, FINAL_DRAWS = 3;
/** Seconds the camera rests before the soft background is worked out. */
const REST = 0.3;
const MOVES = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyE', 'KeyQ', 'ShiftLeft', 'ShiftRight', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']);

const _e = new THREE.Euler(0, 0, 0, 'YXZ'), _d = new THREE.Vector3(), _v = new THREE.Vector3(), _n = new THREE.Vector3(), _r = new THREE.Vector3(), _u = new THREE.Vector3(), _f = new THREE.Vector3(), _p = { x: 0, y: 0 };
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const solid = (r) => r.kind === 'static' || r.kind === 'joint';
const frame = () => new Promise((r) => requestAnimationFrame(r));

export class Photo {
  constructor(ui) {
    this.ui = ui; this.sys = ui.sys; this.active = false; this.busy = false; this.pos = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.yaw = 0; this.pitch = 0; this.roll = 0;
    this.mm = 24; this.blur = 0; this.ev = 0; this.focus = 2; this.auto = true; this.keys = new Set(); this.fingers = new Map(); this.rest = 0; this.film = null; this.taken = 0; this.dirty = true; this.last = 0; this.raf = 0; this.bare = false; this.run = 0; this.shape = 'whole'; this.stop = false;
    this.shown = h('canvas', { class: 'u-film', hidden: true }); this.mark = h('div', { class: 'u-focus' }); this.cut = h('div', { class: 'u-crop', hidden: true }); this.panel = h('section', { class: 'u-photo', hidden: true, 'aria-label': t('photo.title') });
    this.panel.addEventListener('input', (e) => this.change(e.target)); this.panel.addEventListener('click', (e) => { const go = e.target.closest?.('[data-do]')?.dataset.do; if (go) this.act(go); });
    this.tick = (now) => { if (!this.active) return; this.raf = requestAnimationFrame(this.tick); const dt = Math.min(0.05, Math.max(0, (now - this.last) / 1000)); this.last = now; try { this.step(dt); } catch (e) { this.sys.report('photo', e); this.leave(); } };
  }
  get possible() { const l = this.sys.loop; return !!(l?.simulate && l.draw && this.sys.renderer && this.sys.canvas); }

  // ---------------------------------------------------------------- in and out
  enter() {
    if (this.active) return false; if (!this.possible) { this.ui.note(t('photo.no'), 3); return false; } const { sys } = this, cam = sys.camera, pl = sys.player;
    this.was = { paused: sys.paused, enabled: sys.input.enabled, frozen: !!pl?.frozen, player: pl?.enabled, fov: sys.view.fov }; this.active = true; this.busy = this.stop = false; this.run++; sys.paused = true; sys.input.enabled = false; if (pl) { pl.frozen = true; pl.enabled = false; }
    sys.input.unlock?.(); this.pos.copy(cam.position); _e.setFromQuaternion(cam.quaternion, 'YXZ'); this.yaw = _e.y; this.pitch = _e.x; this.roll = 0; this.vel.set(0, 0, 0); this.mm = clamp(fovToMm(sys.view.fov), LENS.min, LENS.max); this.blur = 0; this.ev = 0; this.auto = true; this.keys.clear(); this.fingers.clear(); this.bare = false; this.changed();
    this.draw(); this.frame(); this.panel.hidden = false; this.ui.root.classList.add('photo'); this.last = performance.now(); this.raf = requestAnimationFrame(this.tick); sys.events.emit('photo', { on: true }); return true;
  }
  leave() {
    if (!this.active) return; const { sys } = this, w = this.was, pl = sys.player; this.active = false; this.run++; cancelAnimationFrame(this.raf); this.hideFilm(); this.cut.hidden = true; this.film = null; this.shown.width = this.shown.height = 1; this.panel.hidden = true; this.ui.root.classList.remove('photo', 'bare');
    sys.render?.setExposure?.(null); sys.setFov(w.fov); this.ui.flush(); sys.paused = w.paused; sys.input.enabled = w.enabled; if (pl) { pl.frozen = w.frozen; pl.enabled = w.player; } sys.events.emit('photo', { on: false }); this.ui.left();
  }

  // ---------------------------------------------------------------- the panel
  say = (name, v) => (name === 'p-lens' ? t('photo.mm', { n: Math.round(lensAt(v)) }) : name === 'p-blur' ? (v > 0 ? t('unit.percent', { n: Math.round(v * 100) }) : t('photo.blur.off')) : name === 'p-focus' ? (this.auto ? t('photo.auto') : t('photo.metres', { n: metresAt(v) < 10 ? metresAt(v).toFixed(metresAt(v) < 1 ? 2 : 1) : Math.round(metresAt(v)) })) : name === 'p-tilt' ? t('unit.degrees', { n: Math.round(v) }) : `${v > 0 ? '+' : ''}${(+v).toFixed(1)}`);
  draw() {
    const { keys, sys } = this.ui, touch = sys.input.touch, s = (name, key, v, r) => slider(name, t(key), v, r, this.say), btn = (go, key, cls) => h('button', { type: 'button', class: cls, 'data-do': go }, t(key));
    this.panel.setAttribute('aria-label', t('photo.title'));
    fill(this.panel, h('div', { class: 'u-dials' }, s('p-lens', 'photo.lens', lensPlace(this.mm), { min: 0, max: 1, step: 0.01 }), s('p-blur', 'photo.blur', this.blur, { min: 0, max: 1, step: 0.05 }), s('p-focus', 'photo.focus', metresPlace(this.focus), { min: 0, max: 1, step: 0.01 }), s('p-light', 'photo.light', this.ev, { min: -2, max: 2, step: 0.1 }), s('p-tilt', 'photo.tilt', this.degrees, { min: -20, max: 20, step: 1 }),
        h('div', { class: 'u-field u-row', role: 'radiogroup', 'aria-label': t('photo.shape') }, h('span', {}, t('photo.shape')), choices('p-shape', Object.keys(SHAPES).sort((a, b) => (a === 'whole' ? -1 : b === 'whole' ? 1 : SHAPES[b] - SHAPES[a])).map((x) => [x, t(`shape.${x}`)]), this.shape))),
      h('p', { class: 'u-soft' }, touch ? t('photo.hint.touch') : keys.device === 'pad' ? t('photo.hint.pad', { less: keys.label('less'), more: keys.label('further') }) : t('photo.hint', { walk: keys.labels('walk').join(' '), down: keys.code('KeyQ'), up: keys.code('KeyE') })),
      h('div', { class: 'u-foot' }, btn('leave', 'photo.leave', 'u-plain'), h('span', {}, btn('bare', 'photo.hide', 'u-plain'), btn('shoot', 'photo.take', 'u-main'))));
    this.ui.fillSliders(this.panel);
  }
  get degrees() { return Math.round((this.roll * 180) / Math.PI); }
  /** Puts a value into its slider without touching the others. */
  put(name, v) { const el = [...this.panel.querySelectorAll('input')].find((x) => x.name === name); if (!el) return; el.value = String(v); this.label(el, v); }
  label(el, v) { const s = this.say(el.name, v), o = el.parentNode?.querySelector('output'); if (o) o.textContent = s; el.setAttribute('aria-valuetext', s); this.ui.fillSlider(el); }
  change(el) {
    if (el.name === 'p-shape') { this.shape = el.dataset.value ?? 'whole'; this.frame(); return; } const v = +el.value; if (!el.name || !Number.isFinite(v) || this.busy) return;
    if (el.name === 'p-lens') this.mm = lensAt(v); else if (el.name === 'p-blur') this.blur = v; else if (el.name === 'p-focus') { this.auto = false; this.focus = metresAt(v); } else if (el.name === 'p-light') { this.ev = v; this.light(); } else if (el.name === 'p-tilt') this.roll = (v * Math.PI) / 180;
    this.label(el, v); this.changed();
  }
  /** The same as a pull at the slider, for the gamepad. */
  dial(name, by) { const el = [...this.panel.querySelectorAll('input')].find((x) => x.name === name); if (el) { el.value = String(+(+el.value + by).toFixed(3)); this.change(el); } }
  /** Shows which part of the picture will be saved. */
  frame() { const w = innerWidth, hh = innerHeight, c = crop(w, hh, this.shape), s = this.cut.style; this.cut.hidden = c.w === w && c.h === hh; s.left = `${c.x}px`; s.top = `${c.y}px`; s.width = `${c.w}px`; s.height = `${c.h}px`; }
  light(lock) { this.sys.render?.setExposure?.(lock === undefined ? { ev: this.ev } : { ev: this.ev, lock }); }
  /** One step back: stops a picture that is being taken, brings the controls back, leaves. */
  back() { if (this.busy) this.stop = true; else if (this.bare) this.hide(false); else this.leave(); }
  act(go) { if (this.busy) return; if (go === 'leave') this.leave(); else if (go === 'shoot') this.shoot(); else if (go === 'bare') this.hide(!this.bare); }
  /** Nothing on the picture at all, until a key or a tap. */
  hide(on) { this.bare = on; this.ui.root.classList.toggle('bare', on); if (on) this.ui.note(this.sys.input.touch ? t('photo.bare.touch') : t('photo.bare', { key: this.ui.keys.code('KeyH') }), 1.8); else this.ui.quiet(); }

  // ---------------------------------------------------------------- keys, mouse, fingers
  /** From the key listener of index.js. Returns true when the key was for the photo. */
  key(e, down) {
    if (!down) { this.keys.delete(e.code); return false; } if (e.ctrlKey || e.metaKey || e.altKey) return false; const el = document.activeElement, dial = el?.tagName === 'INPUT' && this.panel.contains(el);
    if (e.code === 'Escape' || (e.code === 'KeyP' && !e.repeat)) { this.back(); return true; }
    if (e.code === 'KeyH' && !e.repeat) { this.hide(!this.bare); return true; }
    if (e.code === 'Enter' && el?.tagName !== 'BUTTON') { this.act('shoot'); return true; }
    if (dial && e.code.startsWith('Arrow')) return false;                                          // the slider wants them itself
    if (MOVES.has(e.code)) { this.keys.add(e.code); return true; } return false;
  }
  down(e) {
    if (this.bare) { this.hide(false); this.woke = true; } else this.woke = false; if (this.busy) return; if (e.pointerType !== 'touch' && e.button !== 0 && e.button !== undefined) return;
    this.fingers.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, far: false }); document.activeElement?.blur?.(); if (this.fingers.size === 2) for (const f of this.fingers.values()) f.far = true;
  }
  move(e) {
    const f = this.fingers.get(e.pointerId); if (!f) return; const dx = e.clientX - f.x, dy = e.clientY - f.y; f.x = e.clientX; f.y = e.clientY; if (Math.hypot(f.x - f.x0, f.y - f.y0) > 6) f.far = true; if (!f.far || this.busy) return;
    if (this.fingers.size === 1) { this.turn(dx, dy); return; } if (this.fingers.size !== 2) return;
    // two fingers push the picture, the camera goes the other way by as much as the sharp plane moves; pulling them apart goes forward
    const [a, b] = this.fingers.values(), wide = Math.hypot(a.x - b.x, a.y - b.y), was = f === a ? Math.hypot(a.x - dx - b.x, a.y - dy - b.y) : Math.hypot(b.x - dx - a.x, b.y - dy - a.y), k = (2 * Math.tan((mmToFov(this.mm) * Math.PI) / 360) * clamp(this.focus, 0.3, 6)) / Math.max(innerWidth, innerHeight);
    this.axes(); this.go(_d.copy(_r).multiplyScalar(-dx * k * 0.5).addScaledVector(_u, dy * k * 0.5).addScaledVector(_f, (wide - was) * k * 1.5));
  }
  up(e) { const f = this.fingers.get(e.pointerId); if (!f) return; this.fingers.delete(e.pointerId); if (!f.far && !this.woke && !this.busy && e.type !== 'pointercancel') this.aim(e.clientX, e.clientY); }
  turn(dx, dy) { const k = TURN * (mmToFov(this.mm) / 76), up = this.ui.settings.v.invert ? -1 : 1; this.yaw -= dx * k; this.pitch = clamp(this.pitch - dy * k * up, -1.5, 1.5); this.changed(); }
  wheel(notches) { if (this.busy) return; this.mm = lensAt(clamp(lensPlace(this.mm) + notches * 0.05, 0, 1)); this.put('p-lens', lensPlace(this.mm)); this.changed(); }
  /** Gamepad: sticks as on foot, triggers up and down, cross = lens and brightness, LB and RB = soft background, Y = hide everything, A = picture, B = back. */
  pad(pad, hit, dt) {
    if (hit(1)) { this.back(); return; } if (this.busy) return; const dead = (v = 0) => (Math.abs(v) < 0.16 ? 0 : v), [lx, ly, rx, ry] = [0, 1, 2, 3].map((i) => dead(pad.axes?.[i])), b = (i) => pad.buttons[i]?.value ?? 0;
    this.stick = { x: lx, y: b(7) - b(6), z: ly }; if (rx || ry) this.turn(rx * 620 * dt, ry * 480 * dt); if (hit(0)) this.act('shoot'); else if (hit(3)) this.hide(!this.bare); else if (hit(14)) this.wheel(-1); else if (hit(15)) this.wheel(1); else if (hit(12)) this.dial('p-light', 0.2); else if (hit(13)) this.dial('p-light', -0.2); else if (hit(5)) this.dial('p-blur', 0.1); else if (hit(4)) this.dial('p-blur', -0.1);
  }

  // ---------------------------------------------------------------- the camera
  axes() { _e.set(this.pitch, this.yaw, this.roll, 'YXZ'); const q = this.sys.camera.quaternion.setFromEuler(_e); _r.set(1, 0, 0).applyQuaternion(q); _u.set(0, 1, 0).applyQuaternion(q); _f.set(0, 0, -1).applyQuaternion(q); }
  /** Moves by d (world, changed on the way), along walls instead of through them. */
  go(d) {
    for (let i = 0; i < 3; i++) {
      const l = d.length(); if (l < 1e-6) break; _n.copy(d).divideScalar(l); const hit = this.sys.physics?.raycast?.(this.pos, _n, l + GAP, { filter: solid });
      if (!hit || !(hit.distance < l + GAP)) { this.pos.add(d); break; } const free = Math.max(0, hit.distance - GAP); this.pos.addScaledVector(_n, free); d.addScaledVector(_n, -free);
      if (!hit.normal) break; const into = d.dot(hit.normal); if (into < 0) d.addScaledVector(hit.normal, -into * 1.0001);
    }
    this.changed();
  }
  walk(dt) {
    const k = this.keys, on = (...c) => (c.some((x) => k.has(x)) ? 1 : 0), s = this.stick ?? { x: 0, y: 0, z: 0 }; this.stick = null; this.axes();
    _v.set(0, 0, 0).addScaledVector(_r, on('KeyD', 'ArrowRight') - on('KeyA', 'ArrowLeft') + s.x).addScaledVector(_f, on('KeyW', 'ArrowUp') - on('KeyS', 'ArrowDown') - s.z); _v.y += on('KeyE') - on('KeyQ') + s.y; const l = _v.length(); if (l > 1) _v.divideScalar(l);
    _v.multiplyScalar(on('ShiftLeft', 'ShiftRight') ? FAST : SPEED); this.vel.lerp(_v, 1 - Math.exp(-dt * SOFT)); if (this.vel.lengthSq() < 1e-5) { this.vel.set(0, 0, 0); return; } this.go(_d.copy(this.vel).multiplyScalar(dt));
  }
  /** Something about the picture is different: the finished one on top of it goes away. */
  changed() { this.dirty = true; this.rest = 0; }
  /** The camera of the house as the photo wants it. ox, oy: metres beside the middle of the lens. */
  set(ox = 0, oy = 0) {
    const cam = this.sys.camera, fov = mmToFov(this.mm); if (Math.abs(this.sys.view.fov - fov) > 1e-3) this.sys.setFov(fov); else cam.updateProjectionMatrix();
    this.axes(); cam.position.copy(this.pos).addScaledVector(_r, ox).addScaledVector(_u, oy); if (ox || oy) { shear(cam.projectionMatrix, ox, oy, this.focus); cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); }
    if (!cam.matrixAutoUpdate) cam.updateMatrix(); cam.updateMatrixWorld();
  }
  /** Distance of the plane through what lies under a point of the picture (-1..1), measured straight ahead. */
  depthAt(x, y) {
    this.set(); const e = this.sys.camera.projectionMatrix.elements; _d.set(x / e[0], y / e[5], -1); const l = _d.length(); _d.divideScalar(l).applyQuaternion(this.sys.camera.quaternion);
    const hit = this.sys.physics?.raycast?.(this.pos, _d, FAR * l); return hit ? clamp(hit.distance / l, NEAR, FAR) : FAR;
  }
  /** A click: that is what should be sharp. */
  aim(px, py) {
    this.auto = false; this.focus = this.depthAt((px / innerWidth) * 2 - 1, 1 - (py / innerHeight) * 2); this.put('p-focus', metresPlace(this.focus)); this.changed();
    const m = this.mark; m.style.left = `${px}px`; m.style.top = `${py}px`; m.classList.add('on'); clearTimeout(this.markT); this.markT = setTimeout(() => m.classList.remove('on'), 900);
  }

  // ---------------------------------------------------------------- one picture on the screen
  step(dt) {
    this.ui.clock(dt); this.ui.gamepad(dt); if (!this.active) return; const { loop, input } = this.sys; if (this.busy) { input.begin?.(0); return; } this.walk(dt);              // begin: without it nobody reads the gamepad again while the house rests
    if (this.dirty) { this.dirty = false; this.hideFilm(); this.taken = 0; } else this.rest += dt;
    if (this.blur > 0 && this.rest > REST) { input.begin?.(0); if (this.taken < LOOK) this.develop(); return; }              // finished: nothing more to draw, the machine can rest
    this.set(); loop.simulate(0); this.set(); loop.draw(dt);
    if (this.auto && this.blur > 0) { const f = this.depthAt(0, 0); if (Math.abs(f - this.focus) > 0.002) this.focus = f; }
  }
  /** One more picture through the lens, half size, on top of the screen. */
  develop() {
    const { canvas } = this.sys, w = Math.max(2, canvas.width >> 1), hh = Math.max(2, canvas.height >> 1); if (!this.film || this.film.width !== w || this.film.height !== hh) { this.film = new Film(w, hh); this.shown.width = w; this.shown.height = hh; this.taken = 0; } if (this.taken === 0) this.film.clear();
    this.expose(this.taken, LOOK, DRAWS); const c = this.context(w, hh); c.drawImage(canvas, 0, 0, w, hh); this.film.add(c.getImageData(0, 0, w, hh).data); this.taken++;
    if (this.taken % 3 === 0 || this.taken === LOOK) { const g = this.shown.getContext('2d'), out = g.createImageData(w, hh); this.film.read(out.data); g.putImageData(out, 0, 0); this.shown.hidden = false; }
  }
  /** Draws the house through point i of n of the opening. */
  expose(i, n, draws) { const r = aperture(this.mm, this.blur); lensPoint(i, n, _p); this.set(_p.x * r, _p.y * r); for (let k = 0; k < draws; k++) this.sys.loop.draw(0); }
  context(w, hh) { const c = (this.small ??= document.createElement('canvas')); if (c.width !== w || c.height !== hh) { c.width = w; c.height = hh; } return (this.smallC ??= c.getContext('2d', { willReadFrequently: true })); }
  hideFilm() { if (!this.shown.hidden) this.shown.hidden = true; }

  // ---------------------------------------------------------------- the photo
  async shoot() {
    if (this.busy || !this.active) return; const { sys, ui } = this, { loop, canvas } = sys, run = this.run; this.busy = true; this.stop = false; this.panel.classList.add('busy'); ui.note(t('photo.busy'), 60); let ok = false;
    try {
      await frame(); this.hideFilm(); this.set(); loop.simulate(0); this.set(); const w = canvas.width, hh = canvas.height, out = document.createElement('canvas'); out.width = w; out.height = hh; const g = out.getContext('2d', { willReadFrequently: true });
      if (this.blur <= 0) {
        await sys.render?.converge?.(96); if (run !== this.run || this.stop) return; loop.draw(0); g.drawImage(canvas, 0, 0, w, hh);                                  // the buffer of the canvas is only there until the browser shows it: draw and copy in one go
      } else {
        if (this.auto) { this.focus = this.depthAt(0, 0); this.set(); } this.light(true); const film = new Film(w, hh);
        for (let i = 0; i < FINAL; i++) { this.expose(i, FINAL, FINAL_DRAWS); g.drawImage(canvas, 0, 0, w, hh); film.add(g.getImageData(0, 0, w, hh).data); await frame(); if (run !== this.run || this.stop) return; if (i % 18 === 17 && i < FINAL - 1) ui.note(t('photo.part', { n: Math.round(((i + 1) / FINAL) * 100) }), 60); }
        const d = g.createImageData(w, hh); film.read(d.data); g.putImageData(d, 0, 0);
      }
      const c = crop(w, hh, this.shape); let done = out; if (c.w !== w || c.h !== hh) { done = document.createElement('canvas'); done.width = c.w; done.height = c.h; done.getContext('2d').drawImage(out, c.x, c.y, c.w, c.h, 0, 0, c.w, c.h); }
      const blob = await new Promise((r) => done.toBlob(r, 'image/jpeg', 0.95)); if (!blob) throw new Error('no picture'); this.save(blob); ok = true;
    } catch (e) { sys.report('photo', e); } finally {
      this.busy = false; this.panel.classList.remove('busy'); if (run === this.run) { this.light(false); this.changed(); ui.note(t(ok ? 'photo.saved' : this.stop ? 'photo.stopped' : 'photo.failed'), 3); }
    }
  }
  save(blob) { const url = URL.createObjectURL(blob), a = h('a', { href: url, download: fileName(), hidden: true }); this.ui.root.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 20000); }
}
