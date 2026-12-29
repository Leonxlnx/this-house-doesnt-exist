// The gamepad beyond what core/input.js does (there: left stick, right stick, A = E, B = right button, Y = flashlight, LB = crouch, RB and RT = left button, L3 = walk faster).
// Here: X = jump, LT = turn what is in the hand, R3 = look closely, View = everything one can do, Menu = menu, cross up and down = the wheel, left = break (or lean), right = lean.
// While a sheet is open the cross and the left stick move the focus, left and right change a value, A presses, B goes back.
import { stops } from './dom.js';

const GAME = { 2: 'Space', 6: 'KeyR', 8: 'Tab', 11: 'KeyQ', 15: 'KeyX' };
const UP = 12, DOWN = 13, LEFT = 14, RIGHT = 15;
/** Seconds until a held direction repeats, and between two repeats. */
const FIRST = 0.38, NEXT = 0.13, WHEEL = 0.11;

export class Pad {
  constructor(ui) { this.ui = ui; this.was = new Set(); this.keys = new Map(); this.dir = ''; this.dirWait = 0; this.wheelWait = 0; this.skip = false; }

  /** Lets go of everything it holds down. */
  release() { const { input } = this.ui.sys; for (const c of this.keys.values()) input.fake?.(c, false); this.keys.clear(); }

  update(dt) {
    const { ui } = this, { input } = ui.sys, pad = input.pad; if (!pad) { if (this.keys.size) this.release(); this.was.clear(); return; }
    const on = (i) => !!pad.buttons[i]?.pressed, hit = (i) => on(i) && !this.was.has(i), ax = pad.axes ?? []; let active = false;
    for (let i = 0; i < pad.buttons.length; i++) if (on(i)) active = true; for (const v of ax) if (Math.abs(v) > 0.3) active = true;
    if (active) ui.device('pad', pad.id);
    if (hit(9)) ui.sheet ? ui.close() : ui.photo?.active ? ui.photo.back() : ui.open('menu');
    else if (ui.photo?.active) ui.photo.pad(pad, hit, dt);
    else if (ui.sheet) this.menu(dt, on, hit, ax);
    else if (ui.state !== 'walk') { if (hit(0) || hit(7)) ui.walkIn(); }
    else if (!ui.playing) this.game(dt, on, hit);
    if ((ui.sheet || ui.photo?.active) && this.keys.size) this.release();
    this.was.clear(); for (let i = 0; i < pad.buttons.length; i++) if (on(i)) this.was.add(i);
  }

  game(dt, on, hit) {
    const { sys } = this.ui, { input } = sys;
    for (let i = 0; i <= 15; i++) {
      const code = GAME[i] ?? (i === LEFT ? (sys.grab?.held ? 'KeyB' : 'KeyZ') : ''); if (!code) continue;
      if (hit(i)) { input.fake?.(code, true); this.keys.set(i, code); } else if (!on(i) && this.keys.has(i)) { input.fake?.(this.keys.get(i), false); this.keys.delete(i); }       // the same key it pressed, also when the hand is empty by now
    }
    const w = on(UP) ? 1 : on(DOWN) ? -1 : 0; if (!w) this.wheelWait = 0; else if ((this.wheelWait -= dt) <= 0) { this.wheelWait = WHEEL; wheel(sys, w); }
  }

  menu(dt, on, hit, ax) {
    const { ui } = this, x = on(LEFT) ? -1 : on(RIGHT) ? 1 : Math.abs(ax[0] ?? 0) > 0.6 ? Math.sign(ax[0]) : 0, y = on(UP) ? -1 : on(DOWN) ? 1 : Math.abs(ax[1] ?? 0) > 0.6 ? Math.sign(ax[1]) : 0, dir = y ? `y${y}` : x ? `x${x}` : '';
    if (hit(1)) { ui.back(); return; } if (hit(0)) { const el = document.activeElement; if (el && ui.panel.contains(el)) el.click(); return; }
    if (!dir) { this.dir = ''; return; } if (dir === this.dir) { if ((this.dirWait -= dt) > 0) return; this.dirWait = NEXT; } else { this.dir = dir; this.dirWait = FIRST; }
    if (y) step(ui.panel, y); else change(document.activeElement, x, ui.panel);
  }
}

/** One notch of the wheel, sent the way a mouse would send it. */
export function wheel(sys, notches) { const W = globalThis.WheelEvent; if (W && sys.canvas?.dispatchEvent) sys.canvas.dispatchEvent(new W('wheel', { deltaY: -100 * notches, deltaMode: 0, bubbles: true, cancelable: true })); }

/** Focus up or down, without going round at the ends. */
export function step(root, by) { const l = stops(root), i = l.indexOf(document.activeElement); const to = l[i < 0 ? 0 : Math.min(l.length - 1, Math.max(0, i + by))]; to?.focus(); to?.scrollIntoView?.({ block: 'nearest' }); return to; }
/** Left and right on a control: next choice, or a twentieth of the slider. */
export function change(el, by, root) {
  if (!el || el.tagName !== 'INPUT') return false;
  if (el.type === 'range') { const a = +el.min, b = +el.max, s = +el.step || 1, d = Math.max(s, Math.round((b - a) / 20 / s) * s); const v = Math.min(b, Math.max(a, +el.value + by * d)); if (v === +el.value) return false; el.value = String(+v.toFixed(4)); }
  else if (el.type === 'radio') { const l = [...root.querySelectorAll('input')].filter((x) => x.type === 'radio' && x.name === el.name), to = l[l.indexOf(el) + by]; if (!to) return false; to.checked = true; to.focus(); el = to; }
  else return false;
  el.dispatchEvent(new Event('input', { bubbles: true })); return true;
}
