// Something to try: three short lines in the help sheet, only things that are in the house right now and that this person has not done yet. Done ones do not come back. No page elements in here.

/**
 * id (text key 'try.' + id): need = groups of behaviours that have to be in the house, one of each group.
 * How one sees that it was done: hand = E or the right button with such a thing in the hand; there = a press on such a thing; both = a press on it with something in the hand (a match at a candle).
 * Without these an event of the house tells it (index.js: climb, lie, night).
 */
const IDEAS = {
  piano: { need: [['piano']], there: 'piano' }, candle: { need: [['candle'], ['use_match', 'use_lighter']], both: 'candle' }, record: { need: [['record_player']], there: 'record_player' }, climb: { need: [] }, toast: { need: [['toaster']], there: 'toaster' }, cards: { need: [['use_deck']], hand: 'use_deck' }, lie: { need: [] },
  draw: { need: [['use_write']], hand: 'use_write' }, water: { need: [['use_watering']], hand: 'use_watering' }, night: { need: [] }, bell: { need: [['doorbell']], there: 'doorbell' }, bricks: { need: [['use_brick']], both: 'use_brick' }, coffee: { need: [['coffee_machine']], there: 'coffee_machine' }, picture: { need: [['use_picture'], ['use_hammer']], hand: 'use_hammer' },
  book: { need: [['book', 'use_book']], hand: 'book|use_book' }, measure: { need: [['use_measure']], hand: 'use_measure' }, garage: { need: [['garage_remote']], hand: 'garage_remote' }, tv: { need: [['remote']], hand: 'remote' }, letter: { need: [['use_envelope']], hand: 'use_envelope' }, dishes: { need: [['dishwasher']], there: 'dishwasher' }, wipe: { need: [['use_wipe']], hand: 'use_wipe' }, globe: { need: [['globe']], there: 'globe' },
};
const any = (chain, names) => !!names && !!chain?.length && chain.some((b) => names.split('|').includes(b.behavior));
export const IDS = Object.keys(IDEAS);

export class Ideas {
  /** saved: {piano: 1, ...}. save(object): called when something new was done. */
  constructor(sys, saved, save = () => {}) { this.sys = sys; this.done = {}; for (const k of IDS) if (saved?.[k]) this.done[k] = 1; this.save = save; this.from = 0; }
  mark(id) { if (!IDEAS[id] || this.done[id]) return; this.done[id] = 1; this.save({ ...this.done }); }
  /** A button was pressed. held: behaviours of the thing in the hand when E or the right button was it, at: behaviours of the thing in front, full: something is in the hand. */
  used(held, at, full = false) { for (const id of IDS) { const i = IDEAS[id]; if (!this.done[id] && (any(held, i.hand) || any(at, i.there) || (full && any(at, i.both)))) this.mark(id); } }
  here(id) { return IDEAS[id].need.every((group) => group.some((name) => (this.sys.byBehavior?.(name)?.length ?? 0) > 0)); }
  /** The next n of them. Every opening of the sheet goes on where the last one stopped. */
  next(n = 3) {
    const l = IDS.filter((id) => !this.done[id] && this.here(id)); if (l.length <= n) return l; const at = this.from % l.length; this.from += n; return Array.from({ length: n }, (_, i) => l[(at + i) % l.length]);
  }
}
