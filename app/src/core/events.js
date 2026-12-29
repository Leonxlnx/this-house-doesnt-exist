// Tiny event bus. A throwing listener never stops the others.
export function createEvents(report) {
  const map = new Map();
  return {
    /** Listen. Returns the unsubscribe function. */
    on(name, fn) {
      let s = map.get(name); if (!s) map.set(name, (s = new Set()));
      s.add(fn);
      return () => s.delete(fn);
    },
    once(name, fn) { const off = this.on(name, (d) => { off(); fn(d); }); return off; },
    off(name, fn) { map.get(name)?.delete(fn); },
    emit(name, data) {
      const s = map.get(name); if (!s) return;
      for (const fn of s) { try { fn(data); } catch (e) { report?.(`event ${name}`, e); } }
    },
    /** Resolves with the data of the next event of that name. */
    next(name) { return new Promise((r) => this.once(name, r)); },
  };
}
