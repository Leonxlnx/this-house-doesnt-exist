// What the house remembers between visits (doors, switches, settings). One JSON object in localStorage, written at most twice a second.
const KEY = 'house.v1';

/** persist = false keeps everything in memory (stills must always start from the same house). */
export function createState({ persist = true } = {}) {
  let data = {}, timer = 0; const subs = new Map();
  if (persist) { try { data = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { data = {}; } }
  const flush = () => {
    timer = 0; if (!persist) return;
    try { localStorage.setItem(KEY, JSON.stringify(data)); } catch { /* storage full or blocked: play on without saving */ }
  };
  const later = () => { if (persist && !timer) timer = setTimeout(flush, 500); };
  if (persist) addEventListener('pagehide', flush);
  return {
    get(key, def) { return Object.hasOwn(data, key) ? data[key] : def; },
    set(key, value) {
      if (value === undefined) delete data[key]; else data[key] = value;
      later(); const s = subs.get(key); if (s) for (const fn of s) fn(value);
      return value;
    },
    has(key) { return Object.hasOwn(data, key); },
    /** fn(value) when a key changes. Returns the unsubscribe function. */
    watch(key, fn) { let s = subs.get(key); if (!s) subs.set(key, (s = new Set())); s.add(fn); return () => s.delete(fn); },
    /** Forget everything, or only the keys with a prefix. */
    clear(prefix = '') { for (const k of Object.keys(data)) if (k.startsWith(prefix)) delete data[k]; later(); },
    flush,
  };
}
