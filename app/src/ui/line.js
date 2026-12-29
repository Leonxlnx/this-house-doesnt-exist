// When the line under the crosshair is seen: after a moment on the same thing, and only as long as it takes to read it. No page elements in here, so it can be tested alone.

/** Seconds on a thing before the line comes; seconds without a thing before it goes (eyes that sweep over a shelf should not make it flicker). */
export const AFTER = 0.09, LEAVE = 0.12;
/** Seconds the line stays while the person keeps looking: one short action, and what every further one adds. */
export const STAYS = 3.2, MORE = 1;

export class Line {
  constructor() { this.clear(); }
  clear() { this.want = null; this.shown = null; this.on = false; this.wait = 0; this.age = 0; this.spent = null; }
  /** list: from Actions.get(), the same object while nothing changed. stay: do not go away by yourself. Returns true when something has to be drawn. */
  update(dt, list, stay = false) {
    const some = !!list?.length;
    if (!some) { this.want = this.spent = null; if (!this.on) { this.wait = 0; return false; } if ((this.wait += dt) < LEAVE) return false; this.on = false; this.wait = 0; return true; }
    if (list !== this.want) { this.want = list; this.wait = 0; this.spent = null; }
    if (list === this.spent && !stay) return false;
    if (!this.on || this.shown !== list) { if ((this.wait += dt) < AFTER) return false; this.shown = list; this.on = true; this.age = 0; this.wait = 0; return true; }
    this.age += dt; if (stay || this.age < STAYS + MORE * (list.length - 1)) return false;
    this.on = false; this.spent = list; return true;
  }
}
