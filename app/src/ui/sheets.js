// The sheets: menu, settings, help, and the question before everything is put back. Native controls, so keyboard, gamepad focus and screen readers work without extra code.
// Every function returns a list of nodes. Buttons say with data-go what they do, controls carry the name of their setting; index.js listens at the panel.
import { h } from './dom.js';
import { t } from './lang/index.js';
import { LANGUAGES } from './lang/index.js';
import { FIELDS } from './settings.js';

const title = (key) => h('h2', { id: 'u-title' }, t(key));
const plain = (go, key) => h('button', { type: 'button', class: 'u-plain', 'data-go': go }, t(key)), main = (go, key) => h('button', { type: 'button', class: 'u-main', 'data-go': go }, t(key));
const foot = (...kids) => h('div', { class: 'u-foot' }, ...kids);
const chips = (list) => list.map((x) => h('kbd', {}, x));

// ---------------------------------------------------------------- controls
export const choices = (name, list, value) => h('div', { class: 'u-seg' }, list.map(([id, words]) => h('label', {}, h('input', { type: 'radio', name, 'data-value': id, checked: id === value }), h('span', {}, words))));
/** A row of choices. list: [[value, words]]. */
export const segment = (name, legend, list, value, hint = null) => h('fieldset', { class: 'u-field' }, h('legend', {}, legend, hint && h('small', {}, hint)),
  choices(name, list, value));
/** What the number behind a slider says. */
export const readout = (name, v) => (name === 'fov' ? t('unit.degrees', { n: Math.round(v) }) : name === 'volume' || name === 'sensitivity' ? t('unit.percent', { n: Math.round(v * 100) }) : '');
export const slider = (name, words, v, { min, max, step }, say = readout) => { const id = `u-${name}`; return h('div', { class: 'u-field u-row' }, h('label', { for: id }, words), h('span', { class: 'u-slide' },
  h('input', { class: 'u-range', id, name, type: 'range', min, max, step, 'aria-valuetext': say(name, v), value: v }), h('output', { for: id }, say(name, v)))); };
export const toggle = (name, words, on, hint = null) => { const id = `u-${name}`; return h('div', { class: 'u-field u-row' }, h('label', { for: id }, words, hint && h('small', {}, hint)), h('input', { class: 'u-switch', id, name, type: 'checkbox', role: 'switch', checked: !!on })); };

const times = (s) => segment('time', t('time.title'), s.times.map((x) => [x, t(`time.${x}`)]), s.v.time);

// ---------------------------------------------------------------- menu
/** s: Settings, keys: Keys, inside: the person has walked in before. */
export function menuSheet(s, keys, inside) {
  const row = (go, key, input) => { const l = input && keys.label(input); return h('button', { type: 'button', class: 'u-item', 'data-go': go }, h('span', {}, t(key)), l && keys.device === 'desk' ? h('kbd', {}, l) : null); };
  return [title('menu.title'), times(s), h('div', { class: 'u-items' }, row('photo', 'menu.photo', 'photo'), row('settings', 'menu.settings'), row('help', 'menu.help', 'help'), inside ? row('door', 'menu.door') : null, row('back', 'menu.back')), foot(h('span'), main('close', inside ? 'menu.go' : 'menu.in'))];
}

// ---------------------------------------------------------------- settings
export function settingsSheet(s, from) {
  const v = s.v, pick = (name, words, prefix, hint) => segment(name, words, FIELDS[name].list.map((x) => [x, t(`${prefix}.${x}`)]), v[name], hint), part = (key) => h('h3', {}, t(key));
  return [title('set.title'),
    part('set.picture'), pick('quality', t('set.quality'), 'quality', t('set.quality.hint')), slider('fov', t('set.fov'), v.fov, FIELDS.fov), pick('handheld', t('set.handheld'), 'handheld', t('set.handheld.hint')), toggle('calm', t('set.calm'), v.calm, t('set.calm.hint')),
    part('set.hands'), slider('sensitivity', t('set.sensitivity'), v.sensitivity, FIELDS.sensitivity), toggle('invert', t('set.invert'), v.invert, t('set.invert.hint')), toggle('latch', t('set.latch'), v.latch, t('set.latch.hint')), pick('tips', t('set.tips'), 'tips'),
    part('set.reading'), slider('volume', t('set.volume'), v.volume, FIELDS.volume), toggle('hear', t('set.hear'), v.hear, t('set.hear.hint')), pick('text', t('set.text'), 'text'), segment('lang', t('set.lang'), FIELDS.lang.list.map((x) => [x, LANGUAGES[x].name]), v.lang),
    foot(from ? plain(from, 'sheet.back') : plain('help', 'menu.help'), main('close', 'sheet.done'))];
}

// ---------------------------------------------------------------- help
/** Groups of [text key, inputs]. An input is a name of keys.js, a list means: one after the other or together ('+' between them). Lines whose key a device does not have are left out. */
const HELP = {
  moving: [['help.look', 'look'], ['help.walk', 'walk'], ['do.fast', 'fast'], ['help.jump', 'jump'], ['do.crouch', 'crouch'], ['do.lean', 'lean'], ['help.eyes', 'eyes'], ['help.palms', 'palms']],
  hands: [['help.use', 'use'], ['help.pull', 'hold'], ['help.catch', 'put'], ['help.push', { hold: 'key' }], ['help.more', { hold: 'more' }]],
  holding: [['help.put', 'put'], ['help.throw', 'right'], ['help.far', 'rightHold'], ['do.wheel', 'wheel'], ['do.turn', { hold: 'turn' }], ['do.close', 'close'], ['help.break', { hold: 'break' }]],
  sitting: [['help.sit', 'use'], ['help.floor', ['crouch', 'key']], ['do.lie', 'crouch'], ['do.forward', 'fast'], ['help.up', 'jump']],
  driving: [['help.drive', 'drive'], ['help.steer', 'steer'], ['help.brake', 'jump'], ['help.view', 'crouch'], ['help.horn', 'help'], ['help.lamps', 'KeyL'], ['help.garage', 'KeyG'], ['help.home', 'turn'], ['help.out', 'key']],
  house: [['help.light', 'light'], ['help.time', 'time'], ['help.photo', 'photo'], ['help.menu', 'menu'], ['help.page', 'help']],
};
const TOUCH_HELP = { moving: [['help.look', 'look'], ['help.walk', 'walk'], ['do.fast', 'far']], hands: HELP.hands.slice(0, 2), holding: [['help.put', 'put'], ['help.far', 'long']] };

function helpKeys(keys, x) {
  if (Array.isArray(x)) { const l = x.map((i) => keys.label(i)); return l.every(Boolean) ? l.flatMap((w, i) => (i ? [' + ', h('kbd', {}, w)] : [h('kbd', {}, w)])) : null; }
  if (typeof x === 'object') { const w = keys.label(x.hold); if (!w) return null; const [a, b] = t('help.moreHold').split('{key}'); return [a, h('kbd', {}, w), b]; }
  const l = keys.labels(x); return l.length ? chips(l).flatMap((c, i) => (i ? [' ', c] : [c])) : null;
}
export function helpGroups(keys) {
  const src = keys.device === 'touch' ? TOUCH_HELP : HELP, out = {};
  for (const g in src) { const rows = src[g].map(([key, x]) => [t(key), helpKeys(keys, x)]).filter((r) => r[1]); if (rows.length) out[g] = rows; }
  return out;
}
/** ideas: from ideas.js, ['piano', ...]: three things to try, without keys. */
export function helpSheet(keys, from, ideas = []) {
  const g = helpGroups(keys), group = (k) => (g[k] ? h('div', { class: 'u-group' }, h('h3', {}, t(`help.${k}`)), h('dl', { class: 'u-keys' }, g[k].map(([a, b]) => [h('dt', {}, a), h('dd', {}, b)]))) : null), some = ideas.length ? h('div', { class: 'u-group' }, h('h3', {}, t('help.try')), h('ul', { class: 'u-try' }, ideas.map((id) => h('li', {}, t(`try.${id}`))))) : null;
  return [title('help.title'), h('div', { class: 'u-cols' }, ['moving', 'hands', 'holding', 'sitting', 'driving', 'house'].map(group), some), keys.device === 'touch' ? h('p', { class: 'u-soft' }, t('help.touchButtons')) : null,
    foot(from ? plain(from, 'sheet.back') : plain('settings', 'menu.settings'), main('close', 'sheet.done'))];
}

// ---------------------------------------------------------------- put everything back
/** What is not where it was: {moved, broken}. Counted once when the sheet opens. A thing pushed by less than a hand (10 cm) does not count. */
export function changes(sys) {
  const phys = sys.physics, out = { moved: 0, broken: false }; if (!phys?.props?.[Symbol.iterator]) return out;
  for (const r of phys.props) if (r.home?.p && r.p1?.distanceToSquared && r.p1.distanceToSquared(r.home.p) > 0.01) out.moved++;
  out.broken = (phys.shards?.size ?? 0) > 0; return out;
}
export function backSheet(c, from) {
  const line = c.moved === 0 ? t('back.none') : c.moved === 1 ? t('back.one') : t('back.many', { n: c.moved });
  return [title('back.title'), h('p', {}, t('back.what')), h('p', { class: 'u-soft' }, line, c.broken ? ` ${t('back.broken')}` : null), h('p', { class: 'u-soft' }, t('back.keep')), foot(plain(from || 'close', 'back.no'), main('reset', 'back.yes'))];
}
