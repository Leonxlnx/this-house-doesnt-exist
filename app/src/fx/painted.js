// Hands out computed pictures (paint.js) without stopping the page: the texture is there at once and empty (nothing to be seen), its contents come a moment later, finished out of build/made or, when that is old, from a
// worker (world/made.js). Stills and tests without a worker get them at once. '?no=made' or '?no=beside' computes them in the page as before.
import { PAINT } from './paint.js';
import { ahead as fetchAhead, take } from '../world/made.js';

const here = typeof location !== 'undefined' && (new URLSearchParams(location.search).get('no') ?? '').split(',').includes('beside'), done = new Map(), waiting = new Map();
/** Orders pictures before anybody needs them. */
export function ahead(...names) { if (!here) fetchAhead(...names.filter((n) => !done.has(n) && !waiting.has(n))); }
/** Fills a texture with the picture of this name. */
export function paint(texture, name) {
  let gone = false; const fill = (data) => { if (gone) return; texture.image.data = data; texture.needsUpdate = true; }, make = () => ({ info: {}, lists: { data: PAINT[name]() } });
  if (done.has(name)) { fill(done.get(name)); return texture; } texture.addEventListener('dispose', () => { gone = true; }); const l = waiting.get(name); if (l) { l.push(fill); return texture; } const all = [fill]; waiting.set(name, all);
  const come = ({ lists: { data } }) => { done.set(name, data); waiting.delete(name); for (const f of all) f(data); }; if (here) come(make()); else take(name, null, make, come); return texture;
}
