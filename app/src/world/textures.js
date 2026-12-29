// Texture loading: KTX2 (transcoder served from /basis/) and plain images, cached by path, plus the packed arrays for lightmaps.
import * as THREE from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { decodeBC6H } from './bc6h.js';
import { tagged } from './files.js';

const MAPS = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap'];
const pixel = (r, g, b, srgb) => {
  const t = new THREE.DataTexture(new Uint8Array([r, g, b, 255]), 1, 1, THREE.RGBAFormat);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t;
};

/** files: files.js of the world, for light maps (packed copies, beside the page). Without it they are fetched here. */
export function createTextures(sys, base, files = null) {
  const cache = new Map(), bytes = new Map(), given = new Map(), images = new THREE.ImageBitmapLoader();
  images.setOptions({ imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  let ktx = null, maxAniso = 1, bptc = false, sharp = null;
  const wanted = () => Math.min(maxAniso, sys.settings.anisotropy);
  const url = (p) => (/^(https?:|blob:|data:|\/)/.test(p) ? p : tagged(base, p));      // with the tag of the file: such a picture is never asked for twice

  const T = {
    white: pixel(255, 255, 255, true), whiteLinear: pixel(255, 255, 255, false), black: pixel(0, 0, 0, true), flat: pixel(128, 128, 255, false),
    ktx2: () => ktx,
    /** Can the card read BC6H (light maps, the large sky) as it is? */
    get blocks() { return bptc; },
    init(renderer) {
      ktx = new KTX2Loader().setTranscoderPath('/basis/').setWorkerLimit(2).detectSupport(renderer);
      maxAniso = renderer.capabilities.getMaxAnisotropy(); sharp = wanted(); bptc = renderer.extensions.has('EXT_texture_compression_bptc');
    },
    /** Loads a tiling or unique texture once. srgb = colour data. Rejects when the file is missing. */
    load(path, { srgb = false, wrap = true } = {}) {
      const key = `${path}|${srgb ? 1 : 0}|${wrap ? 1 : 0}`; let p = cache.get(key); if (p) return p;
      p = read(path).then((t) => {
        t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
        t.wrapS = t.wrapT = wrap ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
        t.anisotropy = wanted(); t.name = path; t.needsUpdate = true;
        return t;
      });
      cache.set(key, p); return p;
    },
    /**
     * One lightmap: raw values, no mipmaps (charts would bleed into each other). .bc6 (tools/lightmap_pack.mjs) holds linear HDR values and
     * sets userData.linear, pictures hold sqrt(value / scale).
     */
    async lightmap(path) {
      const t = await (/\.bc6(\?|$)/i.test(path) ? readBC6(path) : read(path)); t.colorSpace = THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
      t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; t.anisotropy = 1;
      if (t.isCompressedTexture) t.mipmaps = t.mipmaps.slice(0, 1);
      t.needsUpdate = true; t.name = path; return t;
    },
    /** Several lightmaps of the same size as layers of one array texture (one texture unit for all light groups). */
    async lightmapArray(paths) { return pack(await Promise.all(paths.map((p) => T.lightmap(p))), paths); },
    pack,
    /** A picture made in code (canvas or image) under a path, used like a file. */
    provide(path, image) { given.set(path, image); },
    count(key, n) { bytes.set(key.replace(/\?.*$/, ''), n); },
    megabytes() { let s = 0; for (const n of bytes.values()) s += n; return s / 1048576; },
    /** How sharp pictures are at a flat angle on this level. */
    get sharp() { return sharp ?? undefined; },
    /**
     * Another level: that number is a setting of a picture that is on the card already. needsUpdate would send all 2000 pictures once more in one frame (5 to 11 s without a picture),
     * and the large ones empty, because the page no longer has their data (pictures.js). each: fn -> calls it for every material.
     */
    quality(each) {
      const a = wanted(), old = sharp, r = sys.renderer; sharp = a; if (a === old || !r?.properties) return; const gl = r.getContext(), ext = r.extensions.get('EXT_texture_filter_anisotropic'), done = new Set();
      const one = (t) => {
        if (!t?.isTexture || t.anisotropy !== old || done.has(t)) return; done.add(t); const id = r.properties.get(t).__webglTexture;
        if (!id) { if (t.mipmaps?.length && !t.mipmaps[0].data) return; t.anisotropy = a; return; }      // a copy of a picture on the card that was never drawn finds it by its old number
        t.anisotropy = a; if (ext) { r.state.bindTexture(gl.TEXTURE_2D, id); gl.texParameterf(gl.TEXTURE_2D, ext.TEXTURE_MAX_ANISOTROPY_EXT, a); }
      };
      each?.((m) => { for (const k of MAPS) one(m[k]); }); if (done.size) r.state.unbindTexture();
      Promise.allSettled([...cache.values()].map((p) => p.then(one))).then(() => r.state.unbindTexture());
    },
  };

  async function read(path) {
    if (given.has(path)) { const t = new THREE.Texture(given.get(path)); t.flipY = false; return t; }
    const u = url(path);
    if (/\.ktx2(\?|$)/i.test(path)) {
      if (!ktx) throw new Error('KTX2 before init');
      const t = await ktx.loadAsync(u); let n = 0; for (const m of t.mipmaps ?? []) n += m.data?.byteLength ?? 0; bytes.set(path, n); return t;
    }
    const img = await images.loadAsync(u), t = new THREE.Texture(img); t.flipY = false; bytes.set(path, img.width * img.height * 4 * 1.34); return t;
  }

  async function plain(u) { const r = await fetch(u, { cache: 'no-cache' }); if (!r.ok) throw new Error(`${u}: ${r.status}`); return r.arrayBuffer(); }
  async function readBC6(path) {
    const b = files && !/^(https?:|blob:|data:|\/)/.test(path) ? await files.bytes(path) : await plain(url(path)), h = new DataView(b), w = h.getUint32(4, true), hh = h.getUint32(8, true), data = new Uint8Array(b, 16);
    if (h.getUint32(0) !== 0x484c4d31 || h.getUint32(12, true) !== 1 || data.length !== Math.ceil(w / 4) * Math.ceil(hh / 4) * 16) throw new Error(`${path} is not a lightmap of tools/lightmap_pack.mjs`);
    const t = bptc ? new THREE.CompressedTexture([{ data, width: w, height: hh }], w, hh, THREE.RGB_BPTC_UNSIGNED_Format, THREE.HalfFloatType) : new THREE.DataTexture(decodeBC6H(data, w, hh), w, hh, THREE.RGBAFormat, THREE.HalfFloatType);
    t.userData.linear = true; bytes.set(path, bptc ? data.length : w * hh * 8); return t;
  }

  function pack(list, names = []) {
    const a = list[0], w = a.image.width, h = a.image.height, n = list.length;
    if (list.some((t) => t.image.width !== w || t.image.height !== h || !!t.isCompressedTexture !== !!a.isCompressedTexture || t.format !== a.format || !!t.userData.linear !== !!a.userData.linear)) throw new Error(`light group maps differ in size or format: ${names.join(', ')}`);
    let out;
    if (a.isCompressedTexture) {
      const one = a.mipmaps[0].data, data = new Uint8Array(one.byteLength * n);
      list.forEach((t, i) => { const d = t.mipmaps[0].data; data.set(new Uint8Array(d.buffer, d.byteOffset, d.byteLength), i * one.byteLength); });
      out = new THREE.CompressedArrayTexture([{ data, width: w, height: h }], w, h, n, a.format, a.type);
      bytes.set(`array:${names[0]}`, data.byteLength);
    } else {
      const data = new (a.type === THREE.HalfFloatType ? Uint16Array : Uint8Array)(w * h * 4 * n);
      list.forEach((t, i) => data.set(pixels(t, w, h), i * w * h * 4));
      out = new THREE.DataArrayTexture(data, w, h, n); out.format = THREE.RGBAFormat; out.type = a.type;
      bytes.set(`array:${names[0]}`, data.byteLength);
    }
    out.userData.linear = !!a.userData.linear; out.colorSpace = THREE.NoColorSpace; out.minFilter = out.magFilter = THREE.LinearFilter; out.wrapS = out.wrapT = THREE.ClampToEdgeWrapping;
    out.generateMipmaps = false; out.needsUpdate = true; for (const t of list) { bytes.delete(t.name); t.dispose(); }
    return out;
  }

  function pixels(t, w, h) {
    if (t.image.data) return t.image.data;
    const c = new OffscreenCanvas(w, h), x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(t.image, 0, 0);
    return x.getImageData(0, 0, w, h).data;
  }
  return T;
}
