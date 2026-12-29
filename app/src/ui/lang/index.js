// Words. Two kinds:
//   t('menu.title')            texts of the interface, one file per language with the same keys (en.js is the reference)
//   tr('Open top drawer')      texts that come out of the house in English: prompts and notes of the behaviours, names of things
// A new language: copy en.js to xx.js, translate the values, add it to LANGUAGES. `house` may stay empty, prompts are English then.
import en from './en.js';
import de from './de.js';

export const LANGUAGES = { en, de };
let now = en;
const subs = new Set();

export const language = () => now.id;
export function setLanguage(id) { const next = LANGUAGES[id] ?? en; if (next === now) return false; now = next; known.clear(); for (const fn of subs) fn(now.id); return true; }
/** fn(id) after the language changed. Returns the unsubscribe function. */
export function onLanguage(fn) { subs.add(fn); return () => subs.delete(fn); }

/** Text of a key. {name} in the text is replaced from vars. A key that is missing in a language falls back to English, then to the key itself. */
export function t(key, vars = null) {
  let s = now.text[key] ?? en.text[key] ?? key; if (vars) s = s.replace(/\{(\w+)\}/g, (m, k) => vars[k] ?? m); return s;
}

const known = new Map();
/** Names start with a small letter inside a sentence, also "TV", which is an abbreviation. */
const mend = (s) => s.replace(/\btV\b/g, 'TV').replace(/\s+/g, ' ').trim();
/** Words of the house in the language of the person. What the language does not know stays English. */
export function tr(text) {
  if (!text) return ''; let s = known.get(text); if (s !== undefined) return s;
  const clean = mend(String(text)); s = now.house?.(clean) ?? clean; if (known.size > 500) known.clear(); known.set(text, s); return s;
}
