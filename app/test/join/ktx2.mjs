// Takes the place of three's KTX2Loader: a texture of the right kind without the transcoder. Checks that the file is there.
import * as THREE from 'three';
export class KTX2Loader {
  setTranscoderPath() { return this; } setWorkerLimit() { return this; } detectSupport() { return this; } dispose() {}
  async loadAsync(url) { const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`); const h = new DataView(await r.arrayBuffer()), w = h.getUint32(20, true), t = new THREE.CompressedTexture([{ data: new Uint8Array(16), width: w, height: h.getUint32(24, true) || 1 }], w, h.getUint32(24, true) || 1, THREE.RGBA_ASTC_4x4_Format); t.format = THREE.RGBA_BPTC_Format; t.minFilter = THREE.LinearMipmapLinearFilter; t.isStandIn = true; return t; }
  load(url, ok, _, no) { this.loadAsync(url).then(ok, no); }
}
