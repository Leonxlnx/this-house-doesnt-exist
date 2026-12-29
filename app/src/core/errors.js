// Collects every runtime problem in one list (window.__house.errors) without stopping the app.
const MAX = 200;

export function createErrors() {
  const list = [], seen = new Map();
  /** where: short place name, e.g. 'physics.update'. The same problem is listed once and counted. */
  function report(where, error) {
    const msg = error instanceof Error ? error.message : String(error), key = `${where}|${msg}`;
    const old = seen.get(key);
    if (old) { old.count++; return old; }
    const row = { where, message: msg, stack: error instanceof Error ? String(error.stack || '').split('\n').slice(0, 6).join('\n') : '', count: 1, at: Math.round(performance.now()) / 1000 };
    if (list.length < MAX) { list.push(row); seen.set(key, row); }
    console.error(`[${where}]`, error);
    return row;
  }
  // errors from before this module was loaded, and everything nobody catches
  for (const e of window.__bootErrors ?? []) report('window', e);
  window.__bootErrors = { push: (e) => report('window', e) };
  return { list, report };
}

/**
 * Wraps the optional hooks of a module so that a throwing hook costs one frame of that module, not the app.
 * A hook that fails 240 times in a row is switched off (it would only burn time).
 * Three parameters and not ...args: this runs for every module in every physics step, and a list per call is rubbish for the browser. resize( w, h, dpr ) is the longest one.
 */
export function guard(report, name, target, hook) {
  const fn = target?.[hook]; if (typeof fn !== 'function') return null;
  let bad = 0, off = false;
  return (a, b, c) => {
    if (off) return undefined;
    try { const r = target[hook](a, b, c); bad = 0; if (r && typeof r.catch === 'function') r.catch((e) => report(`${name}.${hook}`, e)); return r; }
    catch (e) {
      report(`${name}.${hook}`, e);
      if (++bad === 240) { off = true; report(`${name}.${hook}`, new Error('switched off after 240 failures in a row')); }
      return undefined;
    }
  };
}
