// What a person can do right now, most important first: [{ input, words, say }]. input: see keys.js, '' = a statement without a key. words: a line of the house (English, for tr()),
// say: key of a text of the interface (for t()). The line at the crosshair shows the first two, holding the key for more shows all of them.
//
// It reads interact/ (what is aimed at, what is held) and never changes anything there.
import { promptFor } from '../interact/prompts.js';
import { breaks, toolWords } from './verbs.js';

/** The same limits as Interact.put(): a level surface within reach is a place to put something down. */
const LEVEL = 0.6, REACH = 2.4;
/** Prompts that tell how things are. They get no key: "Click  The kettle is empty" would be nonsense. */
const STATEMENT = /^(The|It|That|Too|No|Locked|Pumping|Bag is|Does not)\b|\bfirst$|\b(has no|without a)\b|\bis (on|off|empty|full|missing)$/;
export const isStatement = (text) => STATEMENT.test(text);

/** 'Hold for water' is said by the key: {input: 'hold', words: 'Water'}. 'Hold the bar down' becomes 'Press the bar down' behind the key "Hold". */
function spoken(input, text) {
  if (isStatement(text)) return { input: '', words: text, say: '' }; const m = /^Hold (?:for |to )(.+)$/.exec(text), d = m ? null : /^Hold (the .+ down)$/.exec(text);
  return m ? { input: 'hold', words: m[1].charAt(0).toUpperCase() + m[1].slice(1), say: '' } : d ? { input: 'hold', words: `Press ${d[1]}`, say: '' } : { input, words: text, say: '' };
}
const own = (input, key) => ({ input, words: '', say: key });

/** Nothing in the hand, something in front. */
function atThing(list, sys, it, T, text) {
  const add = (input, key) => list.push(own(input, key)), j = T.joint; if (!text) return;
  if (j?.locked && text === (typeof j.lockReason === 'string' ? j.lockReason : 'Locked')) { list.push({ input: '', words: text, say: '' }); return; }
  if (T.kind === 'press' && it.play?.keysOf?.(T.node)) { list.push(spoken('key', text)); add('use', 'do.oneKey'); return; }
  // a car that is wound up by pulling it back: the button has to stay down for that, a click takes it
  if (T.kind === 'prop' && T.chain?.some((b) => b.behavior === 'use_pullback')) { list.push(spoken('hold', text)); const take = promptFor({ ...T, seat: null }, { sys, held: false, play: it.play }); if (take && take !== text) list.push(spoken('use', take)); return; }
  const first = spoken('use', text); list.push(first); if (!first.input) return;
  switch (T.kind) {
    case 'knob': add('wheel', 'do.turnBit'); break;
    case 'turn': add('hold', 'do.turnHand'); break;
    case 'lever': add('hold', 'do.keepDown'); break;
    case 'pull': add('hold', 'do.pull'); break;
    case 'prop': case 'shard': {
      if (T.seat) { add('hold', 'do.chair'); break; } if (!T.chain?.some((b) => b.interact)) break;
      // a click uses it, holding takes it: only worth a line when the first one says something else
      const take = promptFor({ ...T, seat: null }, { sys, held: false, play: it.play }); if (take && take !== text) list.push({ input: 'hold', words: take, say: '' }); break;
    }
  }
}

/**
 * Something in the hand. words: result of toolWords(). First what a click does here, then what this thing is good for (the line shows two: "Hold right  Pour", "E  Flip it"), then what
 * can be done with everything: throw, nearer, turn, look closely, break.
 */
function holding(list, sys, it, T, text, words) {
  const { hand, aim } = it, s = aim?.surface, level = !!s?.rec && s.normal.y > LEVEL && s.distance < REACH, add = (input, key) => list.push(own(input, key)), house = (input, w) => { if (w && w !== text) list.push({ input, words: w, say: '' }); };
  // a wall for a nail, a floor for the tape measure: nothing one could use by itself, so what the tool does there comes first
  const first = !T && words.at ? words.at : ''; if (first) house(first, words[first]);
  if (text) list.push(spoken('put', text)); else if (words.click) house('put', words.click); else add('put', level ? 'do.put' : 'do.drop');
  // a letter, a list, a photo: it is there to be read, that comes before crumpling or throwing it
  const small = hand.rec && hand.small, read = small && hand.rec.mat === 'paper' && !words.right && !words.key && !words.at; if (read) add('close', 'do.close');
  for (const k of ['right', 'rightHold', 'key', 'wheel', 'rightWheel']) if (k !== first) house(k, words[k]);
  if (!words.right && !words.rightHold) { add('right', 'do.throw'); add('rightHold', 'do.throwFar'); }
  if (!words.wheel) add('wheel', 'do.wheel'); add('turn', 'do.turn'); if (small && !read) add('close', 'do.close');
  house('break', breaks(hand.rec));
}

/** What the body can do. Only in the long list. */
function posture(list, sys, it, T) {
  const p = sys.player, add = (input, key) => list.push(own(input, key)); if (!p) return;
  if (p.seated) { add('jump', 'do.up'); const s = p.seats?.now; if (s && !s.lie) { add('crouch', 'do.lie'); add('fast', 'do.forward'); } return; }
  if (it.hand?.active) return; add('jump', 'do.jump'); add('crouch', 'do.crouch'); if (!T && p.crouch > 0.5) add('key', 'do.floor'); add('lean', 'do.lean'); add('fast', 'do.fast'); add('light', it.torch?.on ? 'do.lightOff' : 'do.lightOn'); add('photo', 'do.photo');
}

const same = (a, b) => a.length === b.length && a.every((x, i) => x.input === b[i].input && x.words === b[i].words && x.say === b[i].say);
const NONE = [], NO_WORDS = { right: '', rightHold: '', key: '', wheel: '', rightWheel: '', click: '', at: '', by: '' };

/** Asks five times a second and whenever something changed. Gives back the same list as long as it says the same. */
export class Actions {
  constructor(sys) { this.sys = sys; this.list = NONE; this.wait = 0; this.text = null; this.key = null; this.held = null; this.words = NO_WORDS; this.all = false; this.seat = null; this.level = false; }
  /** all: the long list. */
  get(dt, all = false) {
    const it = this.sys.interact, T = it?.aim?.target ?? null, text = it?.prompt ?? '', held = it?.hand?.node ?? null, seat = this.sys.player?.seated ?? null, s = it?.aim?.surface, level = !!held && !!s?.rec && s.distance < REACH && s.normal.y > LEVEL;
    this.wait -= dt; if (this.wait > 0 && text === this.text && (T?.key ?? null) === this.key && held === this.held && all === this.all && seat === this.seat && level === this.level) return this.list;
    this.wait = 0.2; this.text = text; this.key = T?.key ?? null; this.held = held; this.all = all; this.seat = seat; this.level = level;
    const next = this.ask(it, T, text, all); if (!same(next, this.list)) this.list = next.length ? next : NONE; return this.list;
  }
  ask(it, T, text, all) {
    const list = [], { sys } = this; if (!it?.hand) return list;
    if (it.hand.active) {
      if (it.hand.mode !== 'hold') return list; const chain = it.heldChain?.() ?? []; let ev = T ? it.lazyEvent(T) : it.surfaceEvent?.() ?? null; if (ev) ev.tool = true;
      this.words = toolWords(sys, chain, T, ev); if (ev) ev.tool = false; holding(list, sys, it, T, text, this.words);
    } else { this.words = NO_WORDS; if (T) atThing(list, sys, it, T, text); }
    if (all) posture(list, sys, it, T);
    return list;
  }
}
