// Fetches, unpacks and reads files beside the page (files.js). A room that arrives while somebody is walking around must not cost a picture.
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { inflate, unpackRoom, handOver } from './packed.js';

self.onmessage = async ({ data: { id, url, what } }) => {
  try {
    const r = await fetch(url, { cache: /[?&]v=/.test(url) ? 'default' : 'no-cache' }); if (!r.ok) { self.postMessage({ id, error: String(r.status), status: r.status }); return; }
    const bytes = await inflate(await r.arrayBuffer()); let parts = null; if (what === 'room') { await MeshoptDecoder.ready; parts = unpackRoom(bytes, MeshoptDecoder); }
    if (parts) self.postMessage({ id, parts }, handOver(parts)); else self.postMessage({ id, bytes }, [bytes]);
  } catch (e) { self.postMessage({ id, error: String(e?.message ?? e) }); }
};
self.postMessage({ ready: true });
