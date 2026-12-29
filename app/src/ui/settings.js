// The settings of a person: what there is, what is allowed, where it is kept (sys.state, in this browser) and who has to be told.
import { LANGUAGES, language, setLanguage } from './lang/index.js';
import { h } from './dom.js';
import { hasMorning } from './morning.js';

/** state: key in sys.state. The old ones (volume, sensitivity, handheld, quality, time) keep their names, the new ones start with "ui.". */
export const FIELDS = {
  quality: { state: 'quality', list: ['low', 'medium', 'best'], def: 'best' },
  time: { state: 'time', list: ['morning', 'afternoon', 'evening', 'night'], def: 'afternoon' },
  handheld: { state: 'handheld', list: [0, 0.45, 1], def: 1 },
  /** Angle of the longer side of the picture, degrees. 76 is a phone (23 mm); below 60 one walks as if through a tube, above 95 the edges stretch. */
  fov: { state: 'ui.fov', min: 60, max: 95, step: 1, def: 76 },
  volume: { state: 'volume', min: 0, max: 1, step: 0.02, def: 0.8 },
  sensitivity: { state: 'sensitivity', min: 0.3, max: 2.5, step: 0.05, def: 1 },
  invert: { state: 'ui.invert', def: false },
  calm: { state: 'ui.calm', def: false },
  text: { state: 'ui.text', list: ['normal', 'large', 'larger'], def: 'normal' },
  /** Keys that are held (crouch, walk faster, the long list) stay down until they are pressed again. */
  latch: { state: 'ui.latch', def: false },
  /** Sounds in words, hear.js. */
  hear: { state: 'ui.hear', def: false },
  tips: { state: 'ui.tips', list: ['full', 'words', 'off'], def: 'full' },
  /** How untidy the house is, world/tidy.js. What is not there was never loaded, so another number holds from the next start of the page on: it starts by itself when the sheet is shut. */
  mess: { state: 'ui.mess', min: 0, max: 5, step: 1, def: 2 },
  lang: { state: 'ui.lang', list: Object.keys(LANGUAGES), def: 'en' },
};
/** What "Put everything back" does not forget: the settings, and what the person has learned already. */
export const KEEP = [...Object.values(FIELDS).map((f) => f.state), 'ui.first', 'ui.hints', 'ui.tried', 'hint:hold'];
const MESS = {
  en: { name: 'Untidiness', hint: 'What lies around. The house is set up again when you close this page', of: (n) => `${n} of 5` },
  de: { name: 'Unordnung', hint: 'Was herumliegt. Beim Schließen dieser Seite wird das Haus neu eingerichtet', of: (n) => `${n} von 5` },
};
/** Text size: factor on the 15 px of the interface. */
export const TEXT = { normal: 1, large: 1.25, larger: 1.55 };

/** A value that is allowed, whatever was found in the browser's memory. */
export function clean(name, v) {
  const f = FIELDS[name];
  if (f.list) { if (name === 'handheld' && typeof v === 'boolean') v = v ? 1 : 0; const hit = f.list.find((x) => x === v || String(x) === String(v)); return hit ?? f.def; }
  if (f.min !== undefined) { const n = typeof v === 'number' || (typeof v === 'string' && v !== '') ? +v : NaN; return Number.isFinite(n) ? Math.min(f.max, Math.max(f.min, n)) : f.def; }
  return typeof v === 'boolean' ? v : f.def;
}

export class Settings {
  constructor(sys) {
    this.sys = sys; this.v = {}; const s = sys.state, still = !!globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches;
    for (const k in FIELDS) this.v[k] = clean(k, s.get(FIELDS[k].state, k === 'calm' ? still : undefined));
    this.v.time = clean('time', sys.timeOfDay); this.v.quality = clean('quality', sys.quality); this.onchange = null; this.wrap();
  }
  /** Times of day this renderer can show. */
  get times() { return FIELDS.time.list.filter((x) => x !== 'morning' || hasMorning(this.sys)); }

  /** Looking up and down can be swapped. The player module has no switch for that, its turn() is the one place where every device ends up. */
  wrap() {
    const p = this.sys.player, me = this; if (typeof p?.turn !== 'function' || !Object.hasOwn(p, 'turn') || p.turn.swaps) return; const turn = p.turn;
    p.turn = (dx, dy, scale) => turn(dx, me.v.invert ? -dy : dy, scale); p.turn.swaps = true;
  }
  /** Sends every setting to where it works. Once at the start; quality and time are already set by then. */
  start() { this.mess(); for (const k in FIELDS) if (k !== 'time' && k !== 'quality') this.apply(k); }

  set(name, value) {
    if (!FIELDS[name]) return; const v = clean(name, value); this.v[name] = v; if (name !== 'time' && name !== 'quality') this.sys.state.set(FIELDS[name].state, v); this.apply(name); this.onchange?.(name, v);
  }
  apply(name) {
    const { sys } = this, v = this.v[name], p = sys.player;
    switch (name) {
      case 'time': sys.setTime(v, this.v.calm ? 0.3 : 2); break;                       // both keep themselves in sys.state
      case 'quality': sys.setQuality(v); break;
      case 'volume': sys.audio?.setVolume?.(v); sys.events.emit('volume', v); break;
      case 'sensitivity': if (p) p.sensitivity = v; break;
      case 'fov': sys.setFov?.(v); break;
      case 'calm': case 'handheld': if (p) p.handheld = this.v.calm ? 0 : this.v.handheld; if (name === 'calm') { sys.calmMotion = v; sys.events.emit('calm', v); } break;
      case 'lang': setLanguage(v); break;
    }
  }

  /** The slider for the untidiness: it takes its place in the settings sheet below the angle of view, unless the sheet has one of its own. When the sheet is shut and the number is another one than the house was loaded with, the page starts again (the person stays where they are). */
  mess() {
    const { sys } = this, tidy = sys.world?.tidy, root = sys.uiRoot; if (!tidy || tidy.stats.off || !root || typeof MutationObserver !== 'function') return; this.v.mess = tidy.level; let panel = null, words = null;
    const say = () => { const o = panel?.querySelector('output[for="u-mess"]'); if (o) o.textContent = words.of(this.v.mess); };
    const look = (list) => {
      if (panel && !panel.childElementCount) { panel = null; if (this.v.mess !== tidy.level) tidy.again(this.v.mess); return; }
      if (!list.some((m) => m.addedNodes.length)) return; const next = root.querySelector('.u-sheet #u-fov')?.closest('.u-field'); if (!next) return; panel = next.parentNode; if (panel.querySelector('[name="mess"]')) return;
      words = MESS[language()] ?? MESS.en; const f = FIELDS.mess, v = this.v.mess, el = h('input', { class: 'u-range', id: 'u-mess', name: 'mess', type: 'range', min: f.min, max: f.max, step: f.step, 'aria-valuetext': words.of(v), value: v }); el.style.setProperty('--at', `${(v / f.max) * 100}%`);
      el.addEventListener('input', () => setTimeout(() => { say(); el.setAttribute('aria-valuetext', words.of(this.v.mess)); }, 0)); next.after(h('div', { class: 'u-field' }, h('div', { class: 'u-row' }, h('label', { for: 'u-mess' }, words.name), h('span', { class: 'u-slide' }, el, h('output', { for: 'u-mess' }, words.of(v)))), h('small', {}, words.hint)));
    };
    new MutationObserver((list) => { try { look(list); } catch (e) { sys.report?.('ui mess', e); } }).observe(root, { childList: true, subtree: true });
  }
}
