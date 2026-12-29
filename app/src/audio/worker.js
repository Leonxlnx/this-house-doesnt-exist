// Renders sounds away from the main thread. In: {id, job}. Out: {id, ch, sr, laf} or {id, error}.
import { render } from './dsp/render.js';
self.onmessage = ({ data: { id, job } }) => {
  try { const r = render(job); self.postMessage({ id, ...r }, r.ch.map((c) => c.buffer)); } catch (e) { self.postMessage({ id, error: String(e?.message ?? e) }); }
};
