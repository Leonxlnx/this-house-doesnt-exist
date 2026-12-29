// What a key is called on the device that is in the hand right now: mouse and keyboard, gamepad, or fingers.
// Everything else in this folder speaks of inputs by what they are for ('use', 'right', 'wheel'), only this file knows the words.
import { t } from './lang/index.js';

/** Input -> KeyboardEvent.code, or 't:' + key of a text. */
const DESK = {
  use: 't:k.click', put: 't:k.click', hold: 't:k.hold', right: 't:k.right', rightHold: 't:k.rightHold', wheel: 't:k.wheel', rightWheel: 't:k.rightWheel', look: 't:k.mouse',
  key: 'KeyE', turn: 'KeyR', close: 'KeyQ', break: 'KeyB', jump: 't:k.space', crouch: 'KeyC', fast: 't:k.shift', leanLeft: 'KeyZ', leanRight: 'KeyX', light: 'KeyF',
  more: 't:k.tab', menu: 't:k.esc', help: 'KeyH', time: 'KeyT', photo: 'KeyP', enter: 't:k.enter',
};
/** Buttons of a gamepad by number (standard mapping), and the few that are not one button. */
const PAD = {
  use: 0, key: 0, put: 7, hold: 7, right: 1, rightHold: 1, wheel: 't:k.dpadUpDown', look: 't:k.rightStick', walk: 't:k.leftStick', turn: 6, close: 11, break: 't:k.dpadLeft', jump: 2, crouch: 4, fast: 10,
  leanLeft: 't:k.dpadLeft', leanRight: 't:k.dpadRight', light: 3, more: 8, menu: 9, enter: 0, less: 4, further: 5,
};
/** Fingers: only what can be done on the picture itself. The rest has a button with its own words (touch.js). */
const TOUCH = { use: 't:k.tap', key: 't:k.tap', put: 't:k.tap', hold: 't:k.press', look: 't:k.dragRight', walk: 't:k.dragLeft', enter: 't:k.tap', far: 't:k.dragFar', long: 't:k.long' };

const XBOX = { 0: 'A', 1: 'B', 2: 'X', 3: 'Y', 4: 'LB', 5: 'RB', 6: 'LT', 7: 'RT', 8: 'View', 9: 'Menu', 10: 'L3', 11: 'R3' };
const SONY = { 0: 't:k.cross', 1: 't:k.circle', 2: 't:k.square', 3: 't:k.triangle', 4: 'L1', 5: 'R1', 6: 'L2', 7: 'R2', 8: 'Create', 9: 'Options', 10: 'L3', 11: 'R3' };
/** The first four letters of a keyboard that people walk with. */
export const WALK = ['KeyW', 'KeyA', 'KeyS', 'KeyD'];
/** Looking around without a mouse: up, left, down, right. */
export const EYES = ['KeyI', 'KeyJ', 'KeyK', 'KeyL'];
/** The two mouse buttons for the same hand: left, right. */
export const PALMS = { KeyU: 'Mouse0', KeyO: 'Mouse2' };
/** Letters that sit elsewhere on a German keyboard, for browsers that do not tell their layout (Firefox, Safari). */
const GERMAN = { KeyY: 'Z', KeyZ: 'Y' };

export class Keys {
  constructor() {
    this.device = 'desk'; this.letters = null; this.sony = false; this.onchange = null;
    const nav = globalThis.navigator;
    // which letter is printed on the key: on a German keyboard KeyZ is Y, on a French one KeyW is Z
    if (/^de/i.test(nav?.language ?? '')) this.letters = new Map(Object.entries(GERMAN));
    try { nav?.keyboard?.getLayoutMap?.().then((m) => { this.letters = m; this.onchange?.(); }, () => {}); } catch { /* the English letters stay */ }
  }
  /** 'desk' | 'pad' | 'touch'. Returns true when it changed. */
  use(device, padId = '') {
    const sony = device === 'pad' && /054c|sony|dualsense|dualshock|playstation/i.test(padId); if (device === this.device && sony === this.sony) return false;
    this.device = device; this.sony = sony; return true;
  }
  code(code) { const l = this.letters?.get?.(code); return (l && l.trim() ? l : code.replace(/^(Key|Digit)/, '')).toUpperCase(); }
  /** The word on or for an input, '' when this device has none. */
  label(input) {
    const map = this.device === 'pad' ? PAD : this.device === 'touch' ? TOUCH : DESK, v = map[input]; if (v === undefined) return '';
    const x = typeof v === 'number' ? (this.sony ? SONY : XBOX)[v] : v; return x.startsWith('t:') ? t(x.slice(2)) : /^(Key|Digit)/.test(x) ? this.code(x) : x;
  }
  /** One or more keys to show in a row: the four letters for walking. */
  labels(input) {
    if (input === 'walk' && this.device === 'desk') return WALK.map((c) => this.code(c));
    if (input === 'drive' || input === 'steer') return this.device === 'desk' ? (input === 'drive' ? ['KeyW', 'KeyS'] : ['KeyA', 'KeyD']).map((c) => this.code(c)) : [];
    if (/^Key/.test(input)) return this.device === 'desk' ? [this.code(input)] : [];
    if (input === 'eyes') return this.device === 'desk' ? EYES.map((c) => this.code(c)) : [];
    if (input === 'palms') return this.device === 'desk' ? Object.keys(PALMS).map((c) => this.code(c)) : [];
    if (input === 'lean') return [this.label('leanLeft'), this.label('leanRight')].filter(Boolean); const l = this.label(input); return l ? [l] : [];
  }
}
