// The interface. It should not be noticed: a dot, one line at the thing one looks at, a few words in the first minute, and sheets that are only there when they are asked for.
//   sys.ui.note(text, seconds)     a quiet line at the bottom, for behaviours. English, it is translated here
//   sys.ui.open('menu' | 'settings' | 'help' | 'back'), sys.ui.close(), sys.ui.sheet
//   sys.ui.photo.enter()           the photo mode
// What can be done with a thing: actions.js, words of tools: verbs.js, keys of the device in use: keys.js, all texts: lang/. How a behaviour adds words: src/interact/README.md.
import './style.css';
import { Actions } from './actions.js';
import { cycle, fill, h } from './dom.js';
import { Edge } from './edge.js';
import { First } from './first.js';
import { Hear } from './hear.js';
import { Ideas } from './ideas.js';
import { EYES, Keys, PALMS, WALK } from './keys.js';
import { Line } from './line.js';
import { language, t, tr } from './lang/index.js';
import { MorningLamps, installMorning } from './morning.js';
import { Pad } from './pad.js';
import { Photo } from './photo.js';
import { KEEP, Settings, TEXT } from './settings.js';
import { backSheet, changes, helpSheet, menuSheet, readout, settingsSheet } from './sheets.js';
import { Touch } from './touch.js';

/** The words for what is in the hand are shown the first few times that kind of thing is taken, this many seconds long. */
const TEACH = 3, TEACH_FOR = 5.5;
/** The second action of a thing ("Pull it yourself") leaves the line after it was shown this often. It stays in the long list. */
const KNOWN = 8;
/** Looking around with the keyboard, pixels of mouse per second. */
const EYE_X = 620, EYE_Y = 430;
/** Keys that can stay down after one press (setting `latch`). */
const LATCH = new Set(['KeyC', 'ShiftLeft', 'Tab']);
/** Words for a sound stay this long, seconds. A throw with less wind-up than this counts as a short one. */
const HEAR_FOR = 3.4, SHORT = 0.25;
const NAMES = new Set(['menu', 'settings', 'help', 'back']), NONE = [];

export function createUi(sys) {
  installMorning(sys);
  if (sys.shot || !sys.uiRoot) { const lamps = sys.events ? new MorningLamps(sys) : null; return { note() {}, open() {}, close() {}, sheet: null, update() { lamps?.sweep(); } }; }
  return new Ui(sys);
}

export class Ui {
  constructor(sys) {
    this.sys = sys; this.state = 'start'; this.sheet = null; this.from = ''; this.ready = false; this.playing = false; this.walking = false; this.noteLeft = 0; this.hinting = false; this.long = false; this.teach = 0; this.teachAt = false; this.taught = null;
    this.settings = new Settings(sys); this.settings.start(); this.keys = new Keys(); if (sys.input?.touch || globalThis.matchMedia?.('(hover: none) and (pointer: coarse)')?.matches) this.keys.use('touch'); this.keys.onchange = () => this.retext(); this.actions = new Actions(sys); this.line = new Line(); this.hints = { ...(sys.state.get('ui.hints') ?? {}) }; this.memo = { list: null, flag: '', out: NONE };
    this.first = new First(sys.state.get('ui.first'), (x) => sys.state.set('ui.first', x)); this.firstDrawn = ''; this.ideas = new Ideas(sys, sys.state.get('ui.tried'), (x) => sys.state.set('ui.tried', x)); this.edge = new Edge(sys); this.latched = new Set(); this.palms = new Set(); this.charge = 0; this.heardLeft = 0; this.at = null; this.nudge = { x: 0, y: 0 }; this.lamps = new MorningLamps(sys); this.pad = new Pad(this);

    this.dot = h('div', { class: 'u-dot' }); this.say = h('div', { class: 'u-line' }); this.more = h('div', { class: 'u-more' }); this.firstEl = h('div', { class: 'u-first' }); this.noteEl = h('div', { class: 'u-note', role: 'status' }); this.heardEl = h('div', { class: 'u-hear', role: 'status' });
    this.walkBtn = h('button', { type: 'button', class: 'u-walk', onclick: () => this.walkIn() }); this.menuBtn = h('button', { type: 'button', class: 'u-gear', onclick: () => this.open('menu') }); this.start = h('div', { class: 'u-start' }, this.walkBtn, this.menuBtn);
    this.panel = h('section', { class: 'u-sheet', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'u-title', hidden: true }); this.root = h('div', { class: 'u' }); this.photo = new Photo(this); this.touch = new Touch(this);
    this.root.append(this.photo.shown, this.photo.cut, this.photo.mark, this.dot, this.say, this.more, this.firstEl, this.start, this.noteEl, this.heardEl, this.touch.el, this.panel, this.photo.panel); sys.uiRoot.append(this.root);
    this.panel.addEventListener('click', (e) => { const go = e.target.closest?.('[data-go]')?.dataset.go; if (go) this.go(go); }); this.panel.addEventListener('input', (e) => this.change(e.target));
    this.settings.onchange = (name) => this.changed(name); this.hear = new Hear(sys, () => this.settings.v.hear, (key, side) => this.heard(key, side));

    addEventListener('keydown', (e) => this.key(e)); addEventListener('keyup', (e) => { if (this.photo.active) this.photo.key(e, false); if (this.latched.has(e.code)) sys.input.fake?.(e.code, true); }); const c = sys.canvas;
    // core/input.js notices fingers on the picture only: the first tap of a visit lands on the button "Tap to walk in". And a mouse after a finger is a mouse again.
    addEventListener('pointerdown', (e) => { if (e.isTrusted === false || !e.pointerType) return; const touch = e.pointerType === 'touch'; sys.input.touch = touch; this.device(touch ? 'touch' : 'desk'); }, true);
    c?.addEventListener('pointerdown', (e) => { if (e.isTrusted === false) return; if (this.photo.active) this.photo.down(e); else this.clicked(); });
    addEventListener('pointermove', (e) => { if (this.photo.active) this.photo.move(e); }); for (const n of ['pointerup', 'pointercancel']) addEventListener(n, (e) => { if (this.photo.active) this.photo.up(e); });
    c?.addEventListener('wheel', (e) => { if (this.photo.active) this.photo.wheel(-Math.sign(e.deltaY)); }, { passive: true });

    const on = sys.events.on.bind(sys.events);
    on('ready', () => { this.ready = true; this.draw(); if (!sys.input.touch) this.walkBtn.focus?.({ preventScroll: true, focusVisible: false }); });
    on('lock', (locked) => this.locked(locked)); on('grab', () => { this.first.grab(); this.teach = TEACH_FOR; this.teachAt = false; this.taught = null; }); on('drop', (e) => { this.first.drop(!!e?.thrown); this.teach = 0; this.teachAt = false; if (e?.thrown) this.threw(); });
    on('climb', () => { this.learned('climb'); this.ideas.mark('climb'); });
    on('seat', () => { this.unlatch(); if (this.once('seat')) this.show([{ input: 'jump', say: 'do.up' }, { input: 'crouch', say: 'do.lie' }], 4.5); }); on('stand', () => { if (this.hinting) this.quiet(); });
    on('play', ({ on: playing, notes }) => { this.playing = playing; if (playing) { const k = this.keys; this.note(notes ? t('play.notes', { a: k.code('KeyA'), l: k.code('KeyL'), z: k.code('KeyZ'), x: k.code('KeyX') }) : t('play.keys'), 6); } this.draw(); });
    on('time', ({ preset }) => { this.settings.v.time = preset; for (const r of this.sheet === 'menu' ? this.panel.querySelectorAll('input') : NONE) if (r.name === 'time') r.checked = r.dataset.value === preset; });
    on('quality', ({ level }) => { this.settings.v.quality = level; }); on('resize', () => { if (this.photo.active) { this.photo.changed(); this.photo.frame(); } });
    this.look(); this.retext();
  }

  // ================================================================ settings
  get values() { return this.settings.v; }
  /** From a control in a sheet. */
  change(el) {
    const { name } = el; if (!name) return; const v = el.type === 'checkbox' ? el.checked : el.type === 'range' ? +el.value : el.dataset.value ?? el.value; this.settings.set(name, v);
    if (el.type === 'range') { this.fillSlider(el); const s = readout(name, v), o = el.parentNode?.querySelector('output'); if (o) o.textContent = s; el.setAttribute('aria-valuetext', s); }
  }
  changed(name) { if (name === 'text' || name === 'calm') this.look(); if (name === 'lang') this.retext(); if (name === 'tips') { this.line.clear(); this.memo.list = null; this.drawLine(); } if (name === 'latch') this.unlatch(); if (name === 'hear') this.heardLeft = 0.01; }
  /** Size of all texts: the setting, times what the person chose as normal size in the browser. */
  look() {
    let own = 1; try { const p = h('span', { style: 'position:absolute;visibility:hidden;font-size:medium' }); document.body.append(p); own = parseFloat(getComputedStyle(p).fontSize) / 16; p.remove(); } catch { /* 16 px */ }
    this.root.style.setProperty('--k', String(TEXT[this.settings.v.text] * (own > 0.5 && own < 4 ? own : 1))); this.root.classList.toggle('calm', this.settings.v.calm);
  }
  /** All words again: another language, another device, or the letters of the keyboard became known. */
  retext() {
    if (!this.root) return; this.root.lang = language(); this.menuBtn.textContent = t('start.menu'); this.line.clear(); this.memo.list = null; this.drawLine(); this.longList = null; this.firstDrawn = null; this.touch.list = null; if (this.photo.active) this.photo.draw(); this.draw(); if (this.sheet) this.refresh();
  }
  /** The person took the mouse, the gamepad or used a finger. */
  device(kind, id = '') { if (this.keys.use(kind, id)) { if (kind === 'touch') this.first.quiet.add('more'); this.retext(); } }
  fillSlider(el) { el.style.setProperty('--at', `${((el.value - el.min) / (el.max - el.min)) * 100}%`); }
  fillSliders(root) { for (const r of root.querySelectorAll('input')) if (r.type === 'range') this.fillSlider(r); }

  // ================================================================ sheets
  /** What is in the open sheet. */
  build() {
    const s = this.settings, from = this.from, nodes = this.sheet === 'menu' ? menuSheet(s, this.keys, this.walked || this.state === 'rest') : this.sheet === 'settings' ? settingsSheet(s, from) : this.sheet === 'help' ? helpSheet(this.keys, from, this.tries) : backSheet((this.count ??= changes(this.sys)), from);
    fill(this.panel, nodes); this.panel.classList.toggle('wide', this.sheet === 'help' && this.keys.device !== 'touch'); this.fillSliders(this.panel);
  }
  /** The same sheet again, the focus stays where it was. */
  refresh() {
    const a = document.activeElement, inside = this.panel.contains(a), name = a?.name, id = a?.dataset?.value, go = a?.dataset?.go, top = this.panel.scrollTop; this.build(); this.panel.scrollTop = top; if (!inside) return;
    const to = [...this.panel.querySelectorAll('input, button')].find((x) => (name ? x.name === name && x.dataset.value === id : go && x.dataset.go === go)); (to ?? this.panel.querySelector('.u-main'))?.focus({ preventScroll: true });
  }
  open(name, from = '') {
    if (this.playing || this.photo.active || !NAMES.has(name)) return; this.stopTyping(); if (name === 'help') this.tries = this.ideas.next(); const { sys, panel } = this, fresh = !this.sheet; if (fresh) { this.focusBack = document.activeElement; this.walked ||= this.state === 'walk'; }
    this.sheet = name; this.from = from; this.count = null; this.quiet(); this.build(); panel.hidden = false; void panel.offsetWidth; panel.classList.add('on'); panel.scrollTop = 0;
    // the first thing in the menu is the way back; before something is undone the harmless answer has the focus
    (name === 'back' ? panel.querySelector('.u-plain') : panel.querySelector('.u-main'))?.focus({ preventScroll: true });
    if (fresh) { this.was = { enabled: sys.input.enabled, frozen: !!sys.player?.frozen }; sys.input.enabled = false; if (sys.player) sys.player.frozen = true; sys.input.unlock?.(); } this.draw();
  }
  /** walk: go on walking when the person was walking before. The Esc key does not count as a click for the browser, so after it the mouse has to be given once more. */
  close(walk = true) {
    if (!this.sheet) return; const { sys, panel } = this, walked = this.walked; this.sheet = null; this.from = ''; this.walked = false; panel.classList.remove('on'); setTimeout(() => { if (!this.sheet) { panel.hidden = true; fill(panel); } }, 200);
    this.flush(); sys.input.enabled = this.was.enabled; if (sys.player) sys.player.frozen = this.was.frozen; this.focusBack?.focus?.({ preventScroll: true }); if (walk && (walked || this.state === 'start')) this.walkIn(); this.draw();
  }
  /** One step back: from a page to the menu, from the menu to the house. */
  back(byKey = false) { if (this.from) this.open(this.from); else this.close(!byKey); }
  go(what) { if (what === 'close') this.close(); else if (what === 'reset') this.reset(); else if (what === 'photo') this.takePhoto(); else if (what === 'door') this.toDoor(); else this.open(what, this.sheet === 'menu' ? 'menu' : ''); }
  /** The house as it was at the first visit: lights, locks, everything that was moved. The settings stay, and what the person has learned. */
  reset() {
    const { state } = this.sys, kept = KEEP.filter((k) => state.has(k)).map((k) => [k, state.get(k)]); state.clear(); for (const [k, v] of kept) state.set(k, v);
    // until the page is really gone the house runs on for some pictures, and whoever writes now would be remembered: a lamp, a lock
    this.sys.paused = true; state.set = () => {}; state.flush(); location.reload();
  }
  /** Stuck behind the sofa, or far out in the meadow: back to where the visit began. What is in the hand stays here. */
  toDoor() { const { sys } = this; this.close(false); try { if (sys.grab?.held) sys.grab.drop?.(); sys.player?.spawn?.(); } catch (e) { sys.report?.('ui door', e); } this.walkIn(); }
  /** Keys that were pressed for a sheet must not also be pressed in the house: the edges that core/input.js has collected are read away. */
  flush() { const i = this.sys.input; i.begin?.(0); i.begin?.(0); }

  // ================================================================ photo
  takePhoto() { if (this.playing) return; this.resume = this.state === 'walk' || (!!this.sheet && this.walked); if (this.sheet) this.close(false); if (this.photo.enter()) { this.quiet(); if (this.once('still', 2)) this.note(t('photo.still'), 3.5); } this.draw(); }
  /** Photo mode has ended. */
  left() { this.quiet(); this.draw(); if (this.resume) this.walkIn(); }

  // ================================================================ in and out of the house
  /** The mouse belongs to the house now. Fingers and gamepad need no mouse. */
  walkIn() {
    const { sys } = this, { input } = sys; if (!this.ready || this.sheet || this.playing || this.photo.active) return; sys.canvas?.focus?.({ preventScroll: true });
    if (input.touch || this.keys.device === 'pad') { this.state = 'walk'; this.draw(); return; } input.lock?.(); this.retry();
  }
  clicked() { if (this.sheet) this.close(); else this.retry(); }
  /** Browsers refuse for about a second after Esc: ask again, the click still counts. */
  retry() {
    const { input } = this.sys, free = () => !input.locked && !input.touch && input.enabled && !this.sheet && !this.playing && !this.photo.active && this.state !== 'walk';
    clearTimeout(this.again); this.again = setTimeout(() => { if (!free()) return; input.lock?.(); this.again = setTimeout(() => { if (free()) this.note(this.held ? t('start.again') : t('start.nolock'), 4); }, 700); }, 1300);
  }
  /** The browser gave the mouse to the house, or took it away (Esc, another window). Esc means: menu. */
  locked(on) {
    if (on) { this.state = 'walk'; this.held = true; this.draw(); return; } if (this.state !== 'walk' || this.sys.input.touch) return; this.state = 'rest'; if (this.stopTyping()) { this.draw(); return; }                      // Esc at the laptop means: enough typed. Not the menu
    if (this.ready && !this.sheet && !this.playing && !this.photo.active) { this.walked = true; this.open('menu'); } else this.draw();
  }

  /** Somebody types on the laptop of the house (behaviors/gadget_screen.js, it swallows all keys). Ends it; true when it was so. */
  stopTyping() { let was = false; for (const b of this.sys.byBehavior?.('gadget_screen') ?? NONE) if (b.typing && b.stopTyping) { b.stopTyping(); was = true; } return was; }

  /** Setting "Press once instead of holding": the key goes down again as soon as the finger leaves it (keyup listener), until it is pressed a second time. */
  latch(code) { if (this.latched.has(code)) this.latched.delete(code); else this.latched.add(code); }
  unlatch() { for (const c of this.latched) this.sys.input.fake?.(c, false); this.latched.clear(); }

  /** All keys, before the house gets them. While walking the house reads its keys from sys.input, so a computer in use can keep them. */
  key(e) {
    if (!/^(Alt|Control|Meta|OS)/.test(e.code ?? '')) this.device('desk'); if (this.photo.active && this.photo.key(e, true)) { e.preventDefault(); return; } const el = document.activeElement, root = this.photo.active ? this.photo.panel : this.sheet ? this.panel : this.state !== 'walk' && !this.playing && this.ready ? this.start : null;
    if (!root) { if (e.code === 'Escape' && this.walking && !this.sys.input.locked && !e.repeat && !e.defaultPrevented) { e.preventDefault(); this.open('menu'); } else if (this.settings.v.latch && this.walking && !e.repeat && LATCH.has(e.code) && this.sys.input.down(e.code) && !(e.code === 'KeyC' && this.sys.player?.seated)) this.latch(e.code); return; }
    if (e.code === 'Tab') { e.preventDefault(); cycle(root, e.shiftKey); }
    else if (e.code === 'Space' && el?.tagName === 'BUTTON' && root.contains(el)) { e.preventDefault(); if (!e.repeat) { el.click(); this.flush(); } }                     // core/input.js keeps the space bar from the browser
    else if (e.code === 'Enter' && root === this.start && !root.contains(el) && !e.repeat) { e.preventDefault(); this.walkIn(); }
    else if (this.sheet && !e.repeat && (e.code === 'Escape' || (e.code === 'KeyH' && !e.ctrlKey && !e.metaKey))) { e.preventDefault(); if (e.code === 'Escape') this.back(true); else this.close(); }
    else if (this.sheet && (e.code === 'ArrowUp' || e.code === 'ArrowDown') && el?.tagName === 'BUTTON') { e.preventDefault(); cycle(root, e.code === 'ArrowUp'); }
  }

  // ================================================================ lines
  /** A quiet line at the bottom. */
  note(text, seconds = 2.5) { this.noteEl.textContent = tr(text); this.noteEl.classList.add('on'); this.noteLeft = seconds; this.hinting = false; }
  /** The same place, with keys. */
  show(list, seconds = 4) { const l = list.map((a) => ({ words: '', ...a })).filter((a) => this.keys.label(a.input)); if (!l.length) return; fill(this.noteEl, this.acts(l)); this.noteEl.classList.add('on'); this.noteLeft = seconds; this.hinting = true; }
  quiet() { this.noteEl.classList.remove('on'); this.noteLeft = 0; this.hinting = false; }
  clock(dt) { if (this.noteLeft > 0 && (this.noteLeft -= dt) <= 0) this.quiet(); if (this.heardLeft > 0 && (this.heardLeft -= dt) <= 0) this.heardEl.classList.remove('on'); }
  /** A sound in words, at the lower left so that it never covers the other lines. */
  heard(key, side) { const what = t(key); this.heardEl.textContent = side ? t(`hear.${side}`, { what }) : what; this.heardEl.classList.add('on'); this.heardLeft = HEAR_FOR; }
  /** True the first few times, over all visits. */
  once(id, times = TEACH) { const n = this.hints[id] ?? 0; if (n >= times) return false; this.hints[id] = n + 1; this.sys.state.set('ui.hints', { ...this.hints }); return true; }

  /** Found out alone: never said again. */
  learned(id) { if ((this.hints[id] ?? 0) >= 9) return; this.hints[id] = 9; this.sys.state.set('ui.hints', { ...this.hints }); if (this.hinting && this.hintId === id) this.quiet(); }
  /** One short line with a key, in the place where it helps, a few times over all visits. Not when another line is there. */
  hint(id, list, times, seconds = 4.5) { if (this.noteLeft > 0 || this.first.now || this.settings.v.tips === 'off' || !this.keys.label(list[0].input) || !this.once(id, times)) return; this.show(list, seconds); this.hintId = id; }
  /** Something was thrown. Who only ever clicks does not know that holding the button winds up. */
  threw() { if (this.charge > SHORT) { this.learned('far'); return; } this.throws = (this.throws ?? 0) + 1; if (this.throws === 2) this.hint('far', [{ input: 'rightHold', say: 'do.throwFar' }], 2); }

  words(a) { return a.say ? t(a.say) : tr(a.words); }
  /** Keys and words as nodes. */
  acts(list) { const full = this.settings.v.tips !== 'words'; return list.map((a) => { const k = full && a.input ? this.keys.label(a.input) : ''; return h('span', { class: 'u-act' }, k ? h('kbd', {}, k) : null, h('span', {}, this.words(a))); }); }

  /** The one or two actions worth a line. Gives back the same list as long as nothing changed. */
  short(list) {
    const { actions, settings } = this, m = this.memo, held = !!actions.held, tips = settings.v.tips;
    if (held && list.length && this.taught !== actions.held) { this.taught = actions.held; const can = this.once(`hold:${actions.words.by || 'plain'}`); if (!can) this.teach = 0; this.teachAt = can; }     // the words of this kind of thing are known by now, or not yet
    const see = tips !== 'off' && (!held || !!actions.text || this.teach > 0 || (actions.words.at && (this.teachAt || !actions.key)) || this.first.now === 'throw'), flag = see ? tips : ''; if (m.list === list && m.flag === flag) return m.out;
    let out = NONE; if (see) { out = list.filter((a) => !a.input || this.keys.label(a.input)).slice(0, tips === 'words' ? 1 : 2); if (!held && out[1]?.say && (this.hints[`do:${out[1].say}`] ?? 0) >= KNOWN) out = out.slice(0, 1); }
    m.list = list; m.flag = flag; m.out = out; return out;
  }
  drawLine() {
    const { line, say } = this; say.classList.toggle('on', line.on); if (!line.on) return; fill(say, this.acts(line.shown)); const b = line.shown[1]; if (b?.say && !this.actions.held) this.once(`do:${b.say}`, KNOWN);
  }
  /** The long list, as long as its key is held. */
  drawLong(list) { this.longList = list; fill(this.more, list.filter((a) => !a.input || this.keys.label(a.input)).map((a) => { const l = a.input ? this.keys.labels(a.input) : NONE; return [h('span', { class: 'u-keycell' }, l.map((x) => h('kbd', {}, x))), h('span', {}, this.words(a))]; })); }
  drawFirst() {
    const now = (this.firstDrawn = this.first.now), k = this.keys, chip = (x) => h('kbd', {}, x), act = (input, key) => h('span', { class: 'u-act' }, k.labels(input).map(chip), h('span', {}, t(key))); const list = now === 'look' ? [act('look', 'first.look')] : now === 'walk' ? [act('walk', 'first.walk')] : now === 'take' ? [act('use', 'first.take')] : now === 'more' ? [act('more', 'first.more'), act('help', 'first.help')] : null;
    this.firstEl.classList.toggle('on', !!list); if (list) fill(this.firstEl, list); this.steps = now === 'walk' && k.device === 'desk' ? [...this.firstEl.querySelectorAll('kbd')] : NONE;
  }

  // ================================================================ every picture
  /** Which parts are there. Called when the state changes, not every frame. */
  draw() {
    const { input } = this.sys, touch = !!input?.touch; if (touch && this.state !== 'walk') this.state = 'walk'; const quiet = !!this.sheet || this.playing || this.photo.active, free = this.state !== 'walk' && !quiet, d = this.keys.device, how = touch || d === 'touch' ? '.touch' : d === 'pad' ? '.pad' : '';
    this.start.classList.toggle('on', this.ready && (free || (touch && !quiet))); this.start.classList.toggle('touch', touch); this.walkBtn.textContent = t(`${this.state === 'rest' ? 'start.on' : 'start.in'}${how}`, { key: this.keys.label('enter') });
    const walking = this.state === 'walk' && !quiet; this.dot.classList.toggle('on', walking); this.wasBusy = false; if (!walking) { this.dot.classList.remove('hover'); this.wasHover = false; this.line.clear(); this.memo.list = null; this.drawLine(); this.more.classList.remove('on'); this.long = false; this.firstEl.classList.remove('on'); this.firstDrawn = null; this.unlatch(); for (const m of this.palms) this.sys.input.fake?.(m, false); this.palms.clear(); }
    this.walking = walking; this.wasTouch = touch; if (!touch && !this.touch.el.hidden) this.touch.update(NONE);
  }

  update(dt) {
    if (this.photo.active) return; const { sys } = this, inp = sys.input, it = sys.interact; this.lamps.update(dt); this.clock(dt); this.pad.update(dt); if (this.photo.active) return;
    if (!!inp.touch !== this.wasTouch) { this.device(inp.touch ? 'touch' : 'desk'); this.draw(); } if (this.keys.device === 'pad' && this.state !== 'walk' && !this.sheet && this.ready && (inp.move.x || inp.move.y)) { this.state = 'walk'; this.draw(); }
    if (!this.sheet && !this.playing && this.ready) { if (inp.pressed('KeyH')) this.open('help'); else if (inp.pressed('KeyT')) this.nextTime(); else if (inp.pressed('KeyP') && !this.sums()) this.takePhoto(); }
    if (!this.walking) { if (this.touch.el.hidden === false) this.touch.update(NONE); return; }
    if (this.teach > 0) this.teach -= dt; this.eyes(dt); this.hands();
    // the dot answers to a wall too, when what is in the hand has something to do there
    const hover = (!!it?.hover || (!!it?.hand?.active && !!this.actions.words.at && !this.actions.key)) && !it.busy; if (hover !== this.wasHover) { this.wasHover = hover; this.dot.classList.toggle('hover', hover); } if (this.wasBusy !== !!it?.busy) { this.wasBusy = !!it?.busy; this.dot.classList.toggle('on', !this.wasBusy); }
    this.lines(dt, inp, it); this.charge = it?.hand?.charge ?? 0; if (this.edge.update(dt)) this.hint('climb', [{ input: 'jump', say: 'do.climb' }], 3);
  }
  lines(dt, inp, it) {
    const touch = !!inp.touch, long = !touch && inp.down('Tab'), list = this.actions.get(dt, long || touch); if (touch) this.touch.update(list, dt);
    if (long !== this.long) { this.long = long; this.more.classList.toggle('on', long && list.length > 0); this.longList = null; if (long) this.first.more(); } if (long && list !== this.longList) { this.drawLong(list); this.more.classList.toggle('on', list.length > 0); }
    if (this.line.update(dt, long ? null : this.short(list), this.first.now === 'throw' && !!this.actions.held)) this.drawLine();
    // the first minute, and what was tried
    const { first, sys } = this, left = inp.pressed('Mouse0'), key = inp.pressed('KeyE'), right = inp.pressed('Mouse2'), held = this.had && it?.hand?.active ? it.heldChain?.() ?? NONE : null; this.had = !!it?.hand?.active;      // had: a click that takes a thing has not used it yet
    if ((left || key) && first.open('take') && (it?.busy || it?.hover || this.line.on)) first.grab(); if (left || key || (right && held)) this.ideas.used(left ? null : held, it?.aim?.target?.chain, !!held); if (it?.torch?.on && sys.timeOfDay === 'night') this.ideas.mark('night'); if (sys.player?.seated && sys.player.seats?.now?.lie) this.ideas.mark('lie');
    const p = sys.player?.position; let walked = 0; if (p) { if (!this.at) this.at = { x: p.x, z: p.z }; else { walked = Math.hypot(p.x - this.at.x, p.z - this.at.z); if (walked > 1) walked = 0; this.at.x = p.x; this.at.z = p.z; } }
    if (!first.finished) { const s = (this.seen ??= { looked: 0, walked: 0, held: false, plain: false, hover: false, busy: false }); s.looked = Math.abs(inp.dx) + Math.abs(inp.dy); s.walked = walked; s.held = !!this.actions.held; s.plain = s.held && list[1]?.say === 'do.throw' && !touch; s.hover = this.line.on; s.busy = !!it?.busy || long; first.update(dt, s); }
    if (first.now !== this.firstDrawn) this.drawFirst(); if (first.now === 'take') this.firstEl.classList.toggle('on', !this.line.on); for (let i = 0; i < this.steps.length; i++) this.steps[i].classList.toggle('on', inp.down(WALK[i]));
  }
  /** Looking around without a mouse. The movement is handed to core/input.js in fixed(), so that doors and things in the hand follow it like the mouse. */
  eyes(dt) { const i = this.sys.input, d = (c) => (i.down(c) ? 1 : 0), x = d(EYES[3]) - d(EYES[1]), y = d(EYES[2]) - d(EYES[0]); if (x) this.nudge.x += x * EYE_X * dt; if (y) this.nudge.y += y * EYE_Y * dt; }
  /** I looks up for everybody, also for somebody who has swapped the mouse. */
  /** Runs before the updates of the same picture. When a picture has no physics step it waits for the next one. */
  fixed() { const n = this.nudge; if (!n.x && !n.y) return; const i = this.sys.input; if (i.enabled !== false) { i.dx += n.x; i.dy += this.settings.v.invert && !this.sys.player?.lookLocked ? -n.y : n.y; if (i.look) { i.look.x = i.dx; i.look.y = i.dy; } } n.x = n.y = 0; }
  /** The two mouse buttons on the keyboard: U left, O right. Read from the house and not from the event, so a piano or a laptop in use keeps its letters. */
  hands() { const i = this.sys.input; for (const c in PALMS) { const m = PALMS[c], on = i.down(c); if (on === this.palms.has(m)) continue; if (on) this.palms.add(m); else this.palms.delete(m); i.fake?.(m, on); } }
  /** From photo.js, which draws its pictures itself. */
  gamepad(dt) { this.pad.update(dt); }
  /** The pocket calculator uses P for plus. */
  sums() { return !!this.sys.interact?.heldChain?.().some((b) => b.kind === 'calculator'); }

  nextTime() { const l = this.settings.times, id = l[(l.indexOf(this.sys.timeOfDay) + 1) % l.length]; this.settings.set('time', id); this.note(t(`time.${id}`), 1.6); }
}
