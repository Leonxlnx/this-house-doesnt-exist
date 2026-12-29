// Fingers. core/input.js does: left part of the picture = walk, right part = look, a short tap = click. Here is the rest:
//   a finger that rests on the picture is the left button held down: doors, drawers and knobs follow it, things are carried as long as it stays
//   the left thumb far out walks faster
//   buttons at the lower right, only for what makes sense now, with the words of the thing: throw, pour, turn it, jump, crouch; 'More' opens a second column with the rest: look closely, nearer, break, flashlight, lean
// A finger on a button can move on: the picture turns with it, so a thing is turned or poured with one thumb.
import { fill, h } from './dom.js';
import { t, tr } from './lang/index.js';
import { wheel } from './pad.js';

/** Milliseconds a finger rests before it counts as holding. core/input.js takes everything under 260 ms as a tap. */
const REST = 290, STILL = 12;
/** The picture right of this share is for looking, the same border as in core/input.js. */
const SPLIT = 0.4;
/** Pixels: core/input.js walks at full pace from 55 on. A thumb that is this far from where it came down wants to go faster; back under the second number it walks again. */
const FAST = 105, SLOW = 82;
/** Seconds between two notches while 'Nearer' is held. */
const ROLL = 0.12;

export class Touch {
  constructor(ui) {
    this.ui = ui; this.sys = ui.sys; this.extra = h('div', { class: 'u-thumbs', hidden: true }); this.main = h('div', { class: 'u-thumbs' }); this.el = h('div', { class: 'u-touch', hidden: true }, this.extra, this.main);
    this.list = null; this.low = false; this.finger = null; this.leg = null; this.open = false; this.rolling = null; this.mode = ''; this.held = new Map();
    const c = this.sys.canvas; if (!c?.addEventListener) return;
    c.addEventListener('pointerdown', (e) => this.down(e)); addEventListener('pointermove', (e) => this.move(e)); addEventListener('pointerup', (e) => this.up(e)); addEventListener('pointercancel', (e) => this.up(e));
  }
  get walking() { return this.sys.input.touch && this.ui.walking; }

  // ---------------------------------------------------------------- the picture
  down(e) {
    if (e.pointerType !== 'touch' || !e.isTrusted || !this.walking) return; if (e.clientX < innerWidth * SPLIT) { this.leg ??= { id: e.pointerId, x: e.clientX, y: e.clientY, fast: false }; return; } if (this.finger) return; const f = (this.finger = { id: e.pointerId, x: e.clientX, y: e.clientY, on: false, timer: 0 });
    f.timer = setTimeout(() => { if (this.finger !== f || !this.walking) return; f.on = true; this.sys.input.fake?.('Mouse0', true); globalThis.navigator?.vibrate?.(8); }, REST);
  }
  move(e) {
    const l = this.leg; if (l?.id === e.pointerId) { const out = Math.hypot(e.clientX - l.x, e.clientY - l.y); if (l.fast ? out < SLOW : out > FAST) this.run(!l.fast); return; } const f = this.finger; if (f && f.id === e.pointerId && !f.on && Math.hypot(e.clientX - f.x, e.clientY - f.y) > STILL) { clearTimeout(f.timer); this.finger = null; }
  }
  run(on) { if (!this.leg || this.leg.fast === on) return; this.leg.fast = on; this.sys.input.fake?.('ShiftLeft', on); }
  up(e) { if (this.leg?.id === e.pointerId) { this.run(false); this.leg = null; return; } const f = this.finger; if (!f || f.id !== e.pointerId) return; clearTimeout(f.timer); if (f.on) this.sys.input.fake?.('Mouse0', false); this.finger = null; }

  // ---------------------------------------------------------------- the buttons
  /** code: which key it is. The words are the ones of the line at the crosshair. */
  button(code, words, sticky = false) {
    const b = h('button', { type: 'button', class: `u-thumb${sticky && this.low ? ' on' : ''}`, 'aria-pressed': sticky ? String(this.low) : null }, words), { sys } = this;
    if (sticky) { b.addEventListener('click', () => { this.low = !this.low; sys.input.fake?.(code, this.low); this.list = null; }); return b; }
    b.addEventListener('pointerdown', (e) => {
      e.preventDefault(); if (this.held.has(e.pointerId)) return; this.held.set(e.pointerId, code);
      // the finger also belongs to the picture from now on: core/input.js follows it by its number and turns the view
      const P = globalThis.PointerEvent; if (P) sys.canvas.dispatchEvent(new P('pointerdown', { pointerId: e.pointerId, pointerType: 'touch', clientX: Math.max(e.clientX, innerWidth * SPLIT + 1), clientY: e.clientY }));
      sys.input.fake?.(code, true);
    });
    const end = (e) => {
      if (!this.held.has(e.pointerId)) return; const c = this.held.get(e.pointerId); this.held.delete(e.pointerId); sys.input.fake?.(c, false); e.stopPropagation();
      const P = globalThis.PointerEvent; if (P) dispatchEvent(new P('pointercancel', { pointerId: e.pointerId, pointerType: 'touch' }));     // so that it is not taken for a tap on the picture
    };
    b.addEventListener('pointerup', end); b.addEventListener('pointercancel', end); return b;
  }
  /** A button that does something once. */
  tap(words, fn, open = null) { const b = h('button', { type: 'button', class: `u-thumb${open ? ' on' : ''}`, 'aria-expanded': open === null ? null : String(open) }, words); b.addEventListener('click', fn); return b; }
  /** The wheel of the mouse: one notch at once, more as long as the finger stays. */
  roll(words, way) {
    const b = h('button', { type: 'button', class: 'u-thumb' }, words); b.addEventListener('pointerdown', (e) => { e.preventDefault(); if (!this.rolling) { this.rolling = { id: e.pointerId, way }; this.rollWait = 0; } });
    const end = (e) => { if (this.rolling?.id === e.pointerId) this.rolling = null; }; b.addEventListener('pointerup', end); b.addEventListener('pointercancel', end); return b;
  }
  /** actions: the long list of actions.js. Only drawn again when it says something else. */
  update(actions, dt = 0) {
    const on = !!this.walking, { sys, ui } = this; if (this.el.hidden === on) { this.el.hidden = !on; this.list = null; if (!on) this.letGo(); } if (!on) return;
    if (this.rolling) { if ((this.rollWait -= dt) <= 0) { this.rollWait = ROLL; wheel(sys, this.rolling.way); } return; } if (this.held.size) return;
    const seated = !!sys.player?.seated, mode = sys.grab?.held ? 'hand' : seated ? 'seat' : 'walk'; if (mode !== this.mode) { this.mode = mode; this.open = false; this.list = null; if (seated && this.low) { this.low = false; sys.input.fake?.('KeyC', false); } }     // the key was down for crouching: let go, or 'Lie down' would press what is pressed already
    if (actions === this.list) return; this.list = actions; const words = (a) => (a.say ? t(a.say) : tr(a.words)), has = (i) => actions.find((a) => a.input === i), key = (code, a) => a && this.button(code, words(a)), photo = () => this.tap(t('do.photo'), () => { this.open = false; ui.takePhoto(); });
    let main, more;
    if (mode === 'hand') { main = [key('KeyE', has('key')), this.button('KeyR', t('do.turn')), key('Mouse2', has('right') ?? has('rightHold'))]; more = [key('KeyB', has('break')), key('KeyQ', has('close')), has('wheel')?.say === 'do.wheel' ? this.roll(t('do.away'), 1) : has('wheel') && this.roll(words(has('wheel')), 1), has('wheel')?.say === 'do.wheel' && this.roll(t('do.near'), -1)]; }
    else if (mode === 'seat') { main = [has('crouch') && this.button('KeyC', t('do.lie')), this.button('Space', t('do.up'))]; more = [has('fast') && this.button('ShiftLeft', t('do.forward')), photo()]; }
    else { const down = has('key'); main = [down?.say === 'do.floor' && key('KeyE', down), this.button('KeyC', t('do.crouch'), true), this.button('Space', t('do.jump'))]; more = [photo(), key('KeyF', has('light')), this.button('KeyZ', t('do.leanLeft')), this.button('KeyX', t('do.leanRight'))]; }
    more = more.filter(Boolean); main = main.filter(Boolean); if (more.length) main.unshift(this.tap(t(this.open ? 'do.less' : 'do.more'), () => { this.open = !this.open; this.list = null; }, this.open));
    fill(this.main, main); fill(this.extra, this.open ? more : []); this.extra.hidden = !this.open;
  }
  letGo() { for (const c of this.held.values()) this.sys.input.fake?.(c, false); this.held.clear(); this.run(false); this.leg = null; this.rolling = null; this.open = false; if (this.low) { this.low = false; this.sys.input.fake?.('KeyC', false); } if (this.finger) { clearTimeout(this.finger.timer); if (this.finger.on) this.sys.input.fake?.('Mouse0', false); this.finger = null; } }
}
