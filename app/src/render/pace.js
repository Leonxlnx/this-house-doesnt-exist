// How large the picture is drawn. The card's time for whole pictures is looked at now and then, and a ladder is climbed step by step: sizes first, then, at the smallest size, without the
// effects of LITE (config.js). It aims at 60 pictures a second and holds 30:
//   the budget is AIM; when the page itself needs longer for a picture, the card may take as long as that: fewer points would not bring a picture more
//   down to `soft` for the sake of 60, further only when not even 30 are held (HOLD)
//   it goes up only when the larger picture, estimated from its number of points, has room to spare. Between "too slow" and "room" lies more than a step is worth, so it cannot swing
//   a step that did not help is taken back and tried again much later; a step up that had to be undone is not tried again for a while, twice as long each time
// No time of day in here, no renderer: check/pace.mjs plays it against made up cards.
export const AIM = 14, HOLD = 30;                      // ms on the card per picture: 60 a second with something in hand, 30 a second
const SIZES = [1, 0.92, 0.84, 0.77, 0.72, 0.67, 0.6, 0.55, 0.5];
const LOOK = 5, REST = 40, LONGEST = 240;              // samples per look; looks without a step up after one that had to be undone, and the most

/** The ladder of a level: [{scale, lite}], best first. */
export function ladder(q) {
  const l = SIZES.filter((s) => s >= q.minScale - 1e-6).map((scale) => ({ scale, lite: false })); if (l.at(-1)?.scale !== q.minScale) l.push({ scale: q.minScale, lite: false });
  if (q.minScale < 1) l.push({ scale: q.minScale, lite: true }); return l;
}
/** Points that this rung costs, compared with the whole canvas. Without the effects about a fifth less. */
const area = (r) => r.scale * r.scale * (r.lite ? 0.8 : 1);

export class Pace {
  constructor(q) { this.card = 0; this.heavy = false; this.start(q); }
  start(q) {
    this.q = q; this.rungs = ladder(q); this.first = nearest(this.rungs, q.scale); this.soft = nearest(this.rungs, q.soft ?? q.minScale); this.at = this.first;
    this.ms = []; this.wait = 1; this.before = null; this.rest = 0; this.pause = REST; this.climbed = 0; this.hold = 0; this.steps = 0; this.slow = 0; this.calm = 0; this.over = 0;
  }
  /**
   * Is the card what the pictures wait for? Then the depth of the large things is drawn before the picture (quick.js, lay): 3 to 6 ms less on a busy card, but a quarter of all draws and 250,000 triangles more for the page and
   * the browser's card process. When the page takes longer than the card (this laptop with nothing else running) it only costs. Slow to change its mind.
   */
  tight(ms, page) { this.card = this.card > 0 ? this.card * 0.85 + Math.min(ms, this.card * 3) * 0.15 : ms; return (this.heavy = this.card > Math.max(AIM, page) * (this.heavy ? 0.9 : 1.15)); }
  get rung() { return this.rungs[this.at]; }
  /** ms: card time of one whole picture; page: ms the page works on a picture, all parts; draws: ms of it in which the draws are given out. True when the rung has changed. */
  look(ms, page = 0, draws = 0) {
    if (this.rungs.length < 2 || !(ms > 0)) return false; const limit = Math.min(Math.max(AIM, page * 0.9), HOLD - 3);
    this.ms.push(ms); const quick = this.ms.length >= 3 && Math.min(...this.ms) > HOLD * 1.4; if (this.ms.length < LOOK && !quick) return false;      // much too slow: three are enough
    const avg = this.ms.sort((a, b) => a - b)[this.ms.length >> 1]; this.ms = [];
    if (this.wait > 0) { this.wait--; return false; }                        // the first pictures of a new size: their buffers are new
    if (this.rest > 0) this.rest--; if (this.hold > 0) this.hold--; if (this.climbed > 0) this.climbed--;
    const { at, rungs, before } = this; this.before = null;
    // did the last step down help? Then the time falls about as the points do. If it hardly moved, the points are not what takes the time: back again
    if (before && before.at < at && before.avg - avg < 0.25 * before.avg * (1 - area(rungs[at]) / area(rungs[before.at]))) { this.hold = REST; return this.go(before.at); }
    const waits = draws > 4 && avg < 1.15 * draws;                                  // the card waits for the page to give out its draws: this time says nothing about points
    const late = avg > limit * 1.08 && !waits && !this.hold; this.slow = late ? this.slow + 1 : 0; this.over = late && avg > HOLD ? this.over + 1 : 0; this.calm++;
    if (late) {
      const low = this.over > 1 ? rungs.length - 1 : this.soft;             // one look above 30 ms may be another program or a shader: the poor sizes only after two
      if (at >= low) return false;
      if (this.slow < 2 && !quick) { this.before = before; return false; }          // a single slow look can be a shader that was built or a room that came in
      if (this.climbed > 0) { this.rest = this.pause; this.pause = Math.min(this.pause * 2, LONGEST); this.climbed = 0; }
      this.before = { avg, at }; return this.go(Math.min(low, at + (avg > limit * 1.7 ? 2 : 1)));
    }
    if (at === 0 || this.rest) return false;
    // below `soft` the picture is poor: after a while it is tried again also when the estimate says no
    const next = avg * area(rungs[at - 1]) / area(rungs[at]), room = at > this.soft ? HOLD * 0.8 : limit * 0.85, again = at > this.soft && avg < HOLD * 0.9 && this.calm > this.pause;
    if (next < room || again || (waits && at > this.first)) { this.climbed = 8; return this.go(at - 1); }
    return false;
  }
  go(i) { if (i === this.at) return false; this.at = i; this.wait = 1; this.slow = 0; this.calm = 0; this.steps++; return true; }
}
const nearest = (rungs, s) => rungs.reduce((b, r, i) => (!r.lite && Math.abs(r.scale - s) < Math.abs(rungs[b].scale - s) ? i : b), 0);
