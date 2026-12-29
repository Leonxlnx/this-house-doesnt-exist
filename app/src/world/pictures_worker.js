// Fetches the rest of a picture and unpacks its sizes beside the page (pictures.js). With `flat` (a whole packed file) it gives the same file back unpacked.
import { ZSTDDecoder } from 'three/examples/jsm/libs/zstddec.module.js';
import { facts, sizes, part, join, flatten } from './pictures.js';
const zstd = new ZSTDDecoder(), ready = zstd.init();
self.onmessage = async ({ data: { id, url, head, from, to, k, flat } }) => {
  try {
    if (flat) { await ready; const file = flatten(new Uint8Array(flat), (x, n) => zstd.decode(x, n)); self.postMessage({ id, file }, [file.buffer]); return; }
    const b = await part((u, o) => fetch(u, o), url, from, to); await ready; const bytes = b.from === 0 ? b.bytes : join(head, b.bytes), mips = sizes(bytes, facts(bytes), k, (x, n) => zstd.decode(x, n));
    self.postMessage({ id, mips, got: b.bytes.length }, [...new Set(mips.map((m) => m.data.buffer))]);
  } catch (e) { self.postMessage({ id, error: String(e?.message ?? e) }); }
};
