// Software reader for the BC6H blocks that tools/lightmap_pack.mjs writes (one region, modes 11 to 13). Only used where the graphics
// card cannot read the format (phones). Returns half float RGBA.
const W4 = [0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64];
const expand = (q, bits) => (q === 0 ? 0 : q === (1 << bits) - 1 ? 0xffff : ((q << 16) + 0x8000) >> bits);

export function decodeBC6H(src, width, height) {
  const out = new Uint16Array(width * height * 4), a = [0, 0, 0], b = [0, 0, 0], bw = Math.ceil(width / 4); let at = 0, pos = 0;
  const get = (n) => { let v = 0; for (let i = 0; i < n; i++, pos++) v |= ((src[at + (pos >> 3)] >> (pos & 7)) & 1) << i; return v; };
  for (let k = 0, blocks = bw * Math.ceil(height / 4); k < blocks; k++) {
    at = k * 16; pos = 0; const mode = get(5), bits = mode === 0x0b ? 12 : mode === 0x07 ? 11 : 10; for (let c = 0; c < 3; c++) a[c] = get(10);
    for (let c = 0; c < 3; c++) {
      if (bits === 10) { b[c] = get(10); continue; }
      let d = get(bits === 12 ? 8 : 9); if (bits === 12) { if (d > 127) d -= 256; a[c] |= get(1) << 11; } else if (d > 255) d -= 512;
      a[c] |= get(1) << 10; b[c] = (a[c] + d) & ((1 << bits) - 1);
    }
    for (let c = 0; c < 3; c++) { a[c] = expand(a[c], bits); b[c] = expand(b[c], bits); }
    const x0 = (k % bw) * 4, y0 = Math.floor(k / bw) * 4;
    for (let i = 0; i < 16; i++) {
      const w = W4[get(i ? 4 : 3)], x = x0 + (i & 3), y = y0 + (i >> 2); if (x >= width || y >= height) continue; const o = (y * width + x) * 4;
      for (let c = 0; c < 3; c++) out[o + c] = (((a[c] * (64 - w) + b[c] * w + 32) >> 6) * 31) >> 6; out[o + 3] = 0x3c00;
    }
  }
  return out;
}
