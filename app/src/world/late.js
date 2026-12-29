// What visibility.js remembers of the things of a room from one picture to the next, as plain numbers beside the list of records.js. Of five thousand things two hundred change in a picture: for the others it is
// enough to look at a few numbers that lie side by side, instead of at six objects each that lie all over the memory.
//   by      who drew it in the picture before. Written down in the record (culled, far) only when it is another answer now
//   until   a thing in one piece that a sheet draws (distant.js) is asked again when the eye has gone far enough for another answer, every 16th picture in any case. mem, piece: that answer (mirrors have others: `by`)
//   clus    hidden behind something (occlusion.js): the number of its group, one look per group. shut: in a closed drawer (crowd.js), said by visibility.stir(record)
// Nothing has to be told when a list changes: every place compares whose numbers it holds.   ?no=late or visibility.plain = true asks everything in every picture as before.
/** Who draws a thing: it does so itself (or its batch or flock), a sheet of the far or the near tier, a sheet of stains; it is out of the picture; nobody knows. */
export const SELF = 0, STAIN = 3, OUT = 9, UNKNOWN = 255;
const HOME = 4e-6;      // metres squared a thing may be from where its group was made (occlusion.js, hides)

export class Sight {
  constructor(recs) { this.recs = recs; this.n = 0; this.era = 0; this.clusters = []; this.nrs = new Map(); this.hid = new Uint8Array(64); this.grow(Math.max(64, recs.length)); }
  grow(n) {
    this.cap = n; this.n = 0; this.rec = new Array(n).fill(null); this.piece = new Array(n).fill(null); this.by = new Uint8Array(n).fill(UNKNOWN); this.side = new Int8Array(n); this.level = new Float64Array(n); this.shut = new Uint8Array(n); this.clus = new Int32Array(n).fill(-1);
    this.home = new Float64Array(n * 3); this.until = new Float64Array(n).fill(-1); this.mem = new Uint8Array(n); this.age = new Float64Array(n); this.kept = null;
  }
  /** As many places as the list has now. era: goes up when somebody else (a mirror, a cube picture) has written into the records. */
  fit(many, era) {
    if (many > this.cap) this.grow(Math.ceil(many * 1.4)); if (many < this.n) for (let i = many; i < this.n; i++) this.rec[i] = this.piece[i] = null; this.n = many; if (era !== this.era) { this.era = era; this.by.fill(UNKNOWN, 0, many); }
    if (this.clusters.length > many + 64) { this.clusters.length = 0; this.nrs.clear(); this.rec.fill(null); }      // groups of things that are gone long since
  }
  /** Another thing stands at this place of the list. */
  load(i) { const r = this.recs[i]; this.rec[i] = r; this.by[i] = UNKNOWN; this.until[i] = -1; this.piece[i] = null; this.facts(i, r); }
  /** What seldom changes: from which side it shows nothing (records.js, blindSide), its group, whether it is shut away. */
  facts(i, r) {
    const b = r.blind, k = r.cluster ?? null; this.side[i] = b ? (b.side > 0 ? 1 : b.side < 0 ? -1 : 2) : 0; this.level[i] = b ? b.y : 0; this.shut[i] = r.card !== undefined && r.card !== null && r.card.shut ? 1 : 0; if (k === null) { this.clus[i] = -1; return; }
    let nr = this.nrs.get(k); if (nr === undefined) { nr = this.clusters.length; this.clusters.push(k); this.nrs.set(k, nr); if (nr >= this.hid.length) { const h = new Uint8Array(this.hid.length * 2); h.set(this.hid); this.hid = h; } this.hid[nr] = k.hidden ? 1 : 0; } this.clus[i] = nr; const h = r.home ?? r.center; this.home[i * 3] = h.x; this.home[i * 3 + 1] = h.y; this.home[i * 3 + 2] = h.z;
  }
  /** Which groups are hidden now? false: another one than before. */
  look() { const { clusters, hid } = this; let same = true; for (let k = 0; k < clusters.length; k++) { const h = clusters[k].hidden ? 1 : 0; if (h !== hid[k]) { hid[k] = h; same = false; } } return same; }
  /** Hidden by its group, or shut away? A thing that was taken out counts as seen (occlusion.js, hides). */
  hides(i, x, y, z) { if (this.shut[i] !== 0) return true; const k = this.clus[i]; if (k < 0 || this.hid[k] === 0) return false; const h = this.home, q = i * 3; return (x - h[q]) ** 2 + (y - h[q + 1]) ** 2 + (z - h[q + 2]) ** 2 < HOME; }
  /** Notes where everything stands (same(), while the eye rests). */
  keep() { const { ball } = this.recs, m = this.n * 4; if (!ball) return; if (this.kept === null) this.kept = new Float64Array(this.cap * 4); this.kept.set(ball.subarray(0, m)); }
  /** The same things at the same places, no other group hidden, no floor with a hole in it (another shape: nobody says so)? */
  same() {
    const { recs, rec, kept, n, side } = this, { ball } = recs; if (recs.length !== n || !ball || kept === null) return false; for (let i = 0, m = n * 4; i < m; i++) if (ball[i] !== kept[i]) return false;
    for (let i = 0; i < n; i++) { if (rec[i] !== recs[i]) return false; if (side[i] !== 0 && rec[i].blind.geo !== rec[i].mesh.geometry) return false; } return this.look();
  }
}

/**
 * The list a batch hands to the card is the same in every pass of a picture, and in the next picture too when nothing changed. The stand-ins of a batch (render/shadows.js, proxyOf) share its arrays and this note:
 * whoever writes another list into them calls spoil().
 */
export class Note {
  constructor() { this.at = -1; this.n = 0; this.starts = null; }
  /** Does the list of this answer (visibility.version) still lie in the arrays? */
  holds(v, o) { return v !== undefined && v.plain !== true && v.loose === false && v.version > 0 && this.at === v.version && this.starts === o._multiDrawStarts; }
  take(v, o) { this.at = v?.version ?? -1; this.n = o._multiDrawCount; this.starts = o._multiDrawStarts; }
  spoil() { this.at = -1; }
}
