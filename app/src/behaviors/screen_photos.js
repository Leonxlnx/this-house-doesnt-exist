// Real photographs on the television (tv.js) and on the cloth of the projector (projector_films.js). They are fetched when a screen asks for the first time, never at the start of the page.
// Titles, authors and rights: assets-src/CREDITS_FILM.md.
const FILES = {
  coast: () => new URL('./tv/coast.jpg', import.meta.url).href, earth: () => new URL('./tv/earth.jpg', import.meta.url).href, cooking: () => new URL('./tv/cooking.jpg', import.meta.url).href,
  weather: () => new URL('./tv/weather.jpg', import.meta.url).href, earthset: () => new URL('./tv/earthset.jpg', import.meta.url).href,
};
const kept = new Map(), ease = (x) => { const t = x < 0 ? 0 : x > 1 ? 1 : x; return t * t * (3 - 2 * t); };

/** {image, state: 'wait', 'here' or 'gone'}: gone means it cannot come (no network, no Image), then the caller paints. */
export function photo(name) {
  let p = kept.get(name); if (p) return p; kept.set(name, (p = { image: null, state: 'gone' })); if (typeof Image === 'undefined') return p;
  p.state = 'wait'; const im = (p.image = new Image()); im.decoding = 'async'; im.onload = () => { p.state = 'here'; }; im.onerror = () => { p.state = 'gone'; }; im.src = FILES[name](); return p;
}
/** One photograph over the rectangle, cut to its shape. z: size, 1 = just fills it. x, y: which part, 0..1. */
export function lay(c, image, w, h, z = 1, x = 0.5, y = 0.5, left = 0, top = 0) {
  const s = Math.max(w / image.naturalWidth, h / image.naturalHeight) * z, sw = w / s, sh = h / s; c.imageSmoothingQuality = 'high'; c.drawImage(image, (image.naturalWidth - sw) * x, (image.naturalHeight - sh) * y, sw, sh, left, top, w, h);
}
/** A calm film out of photographs: every shot [name, from [z, x, y], to [z, x, y]] runs for `hold` seconds and melts into the next one. Returns the state: 'here' (drawn), 'wait' (black so far) or 'gone' (nothing drawn). */
export function calm(c, w, h, shots, t, hold = 26, melt = 2.4) {
  const all = shots.map(([n]) => photo(n).state); if (all.includes('gone')) return 'gone'; const k = Math.floor(t / hold), at = t - k * hold;
  if (all.includes('wait')) { c.fillStyle = '#050506'; c.fillRect(0, 0, w, h); return 'wait'; }
  const draw = (i, s, a) => { if (a <= 0) return; const [n, p, q] = shots[((i % shots.length) + shots.length) % shots.length], e = Math.min(1, s / (hold + melt)); c.globalAlpha = a; lay(c, photo(n).image, w, h, ...p.map((v, j) => v + (q[j] - v) * e)); c.globalAlpha = 1; };
  if (k > 0 && at < melt) draw(k - 1, hold + at, 1); draw(k, at, k > 0 ? ease(at / melt) : 1); return 'here';
}
/** A channel of photographs. painted: the painted channel of the same name, made only when the photographs cannot come. over(c, t): what stands above them. */
export function filmed(w, h, { name, sound, light, shots, hold, over }, painted) {
  let p = null; const state = () => { const l = shots.map(([n]) => photo(n).state); return l.includes('gone') ? 'gone' : l.includes('wait') ? 'wait' : 'here'; };
  return { name, sound, light, whole: () => state() !== 'wait', draw(c, t, dt) { const s = calm(c, w, h, shots, t, hold); if (s === 'gone') (p ??= painted()).draw(c, t, dt); else if (s === 'here') over?.(c, t); } };
}
