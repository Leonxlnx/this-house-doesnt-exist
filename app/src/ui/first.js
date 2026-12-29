// The first minute: look, walk, take, throw. One quiet line at a time, only when the person does not find it alone, gone as soon as it is done. Nothing of it comes twice.
// No page elements in here. index.js feeds it once per picture and draws `now`.

/** look: pixels of mouse; walk: metres. */
const LOOKED = 260, WALKED = 1.1;
/** Seconds without doing it before the line comes. A person who just does it never sees it. */
const WAIT = { look: 1.8, walk: 2.2, take: 9, throw: 0.8, more: 1.2 };
/** Seconds after which a line gives up. It comes again at the next visit, twice at most. */
const GIVE_UP = { look: 14, walk: 16, take: 12, throw: 12, more: 7 };
export const STEPS = ['look', 'walk', 'take', 'throw', 'more'];
const TRIES = 3;

export class First {
  /** saved: {look: 1, ...} from the last visit; numbers below 9 count how often a line gave up, 9 = done. save(object): called when something changed. */
  constructor(saved = {}, save = () => {}) {
    this.saved = {}; for (const k of STEPS) { const v = saved?.[k]; this.saved[k] = Number.isFinite(v) ? v : 0; }
    this.save = save; this.now = ''; this.t = 0; this.shown = 0; this.looked = 0; this.walked = 0; this.quiet = new Set();
  }
  open(k) { return this.saved[k] < TRIES && !this.quiet.has(k); }
  get finished() { return STEPS.every((k) => !this.open(k)); }
  mark(k) { if (this.saved[k] >= 9) return; this.saved[k] = 9; this.save({ ...this.saved }); if (this.now === k) this.end(); }
  end() { this.now = ''; this.t = 0; this.shown = 0; }
  /** Events of the house. */
  grab() { this.mark('take'); }
  drop(thrown) { if (thrown) this.mark('throw'); else if (this.now === 'throw') this.end(); }
  more() { this.mark('more'); }

  /** The next step that makes sense now, '' = none. s: {looked: px, walked: m, held: bool, plain: the held thing can only be thrown, hover: a line is at the crosshair, busy}. */
  next(s) {
    if (this.open('look')) return 'look'; if (this.open('walk')) return 'walk'; if (s.held) return s.plain && this.open('throw') ? 'throw' : '';
    if (this.open('take')) return 'take'; return this.open('more') && this.saved.take >= 9 ? 'more' : '';
  }
  /** Returns true when `now` changed. */
  update(dt, s) {
    const was = this.now; if (this.open('look') && (this.looked += s.looked) > LOOKED) this.mark('look'); if (this.open('walk') && (this.walked += s.walked) > WALKED) this.mark('walk');
    const k = this.next(s);
    if (k !== (this.step ?? '')) { this.step = k; this.end(); } if (!k) { this.end(); return was !== ''; }
    if (s.busy) return was !== this.now;
    if (!this.now) { if ((this.t += dt) > WAIT[k]) { this.now = k; this.shown = 0; } }
    // looking at a thing already shows its own line, two lines at once are one too many: the clock of this one stands still
    else if (!(k === 'take' && s.hover) && (this.shown += dt) > GIVE_UP[k]) { if (k === 'more') this.saved[k] = 9; else this.saved[k]++; this.quiet.add(k); this.save({ ...this.saved }); this.end(); }
    return was !== this.now;
  }
}
