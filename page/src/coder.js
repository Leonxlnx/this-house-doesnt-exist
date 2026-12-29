// Numbers to bits and back. One adaptive binary coder (range coder, every decision has a probability that learns); the same description of a file is run in both directions:
// with a Writer the values given are written, with a Reader they are ignored and the read ones come back. No imports, no eval, no WebAssembly.
const RATE_A = 4, RATE_B = 7;
class Learn {
  constructor(n) { this.A = new Uint16Array(n).fill(32768); this.B = new Uint16Array(n).fill(32768); this.K = new Uint8Array(n); }
}
export class Reader extends Learn {
  constructor(src, n, at = 0) { super(n); this.src = src; this.at = at; this.S = new Uint32Array(2); this.S[0] = 0xffffffff; let c = 0; for (let i = 0; i < 4; i++) c = ((c << 8) | src[this.at++]) >>> 0; this.S[1] = c; this.reading = true; }
  bit(k) {
    const S = this.S, a = this.A[k], b = this.B[k], n = this.K[k]; let p = (a + b) >>> 5, r = S[0], c = S[1], out; if (p < 1) p = 1; else if (p > 4095) p = 4095;
    const m = (r >>> 12) * p, ra = n < RATE_A ? n + 1 : RATE_A, rb = n < RATE_B ? n + 1 : RATE_B; if (n < RATE_B) this.K[k] = n + 1;
    if (c < m) { r = m; out = 1; this.A[k] = a + ((65535 - a) >> ra); this.B[k] = b + ((65535 - b) >> rb); } else { c -= m; r -= m; out = 0; this.A[k] = a - (a >> ra); this.B[k] = b - (b >> rb); }
    while (r < 16777216) { r *= 256; c = c * 256 + (this.src[this.at++] | 0); } S[0] = r; S[1] = c; return out;
  }
  raw(n) { const S = this.S; let v = 0, r = S[0], c = S[1]; while (n-- > 0) { r = r >>> 1; if (c < r) v = v * 2 + 1; else { c -= r; v = v * 2; } while (r < 16777216) { r *= 256; c = c * 256 + (this.src[this.at++] | 0); } } S[0] = r; S[1] = c; return v; }
}
export class Writer extends Learn {
  constructor(n) { super(n); this.out = new Uint8Array(1 << 20); this.at = 0; this.r = 0xffffffff; this.low = 0; this.keep = 0; this.many = 0; this.first = true; this.reading = false; }
  put(b) { if (this.at === this.out.length) { const o = new Uint8Array(this.at * 2); o.set(this.out); this.out = o; } this.out[this.at++] = b; }
  shift() { if (this.low < 0xff000000 || this.low >= 4294967296) { const carry = this.low >= 4294967296 ? 1 : 0; if (!this.first) this.put((this.keep + carry) & 255); this.first = false; for (; this.many > 0; this.many--) this.put((255 + carry) & 255); this.keep = Math.floor(this.low / 16777216) & 255; } else this.many++; this.low = (this.low % 16777216) * 256; }
  bit(k, bit) {
    const a = this.A[k], b = this.B[k], n = this.K[k]; let p = (a + b) >>> 5; if (p < 1) p = 1; else if (p > 4095) p = 4095; const m = (this.r >>> 12) * p, ra = n < RATE_A ? n + 1 : RATE_A, rb = n < RATE_B ? n + 1 : RATE_B; if (n < RATE_B) this.K[k] = n + 1;
    if (bit) { this.r = m; this.A[k] = a + ((65535 - a) >> ra); this.B[k] = b + ((65535 - b) >> rb); } else { this.low += m; this.r -= m; this.A[k] = a - (a >> ra); this.B[k] = b - (b >> rb); }
    while (this.r < 16777216) { this.r *= 256; this.shift(); } return bit ? 1 : 0;
  }
  raw(n, v) { for (let i = n - 1; i >= 0; i--) { this.r = this.r >>> 1; if (!(Math.floor(v / 2 ** i) & 1)) this.low += this.r; while (this.r < 16777216) { this.r *= 256; this.shift(); } } return v; }
  end() { for (let i = 0; i < 5; i++) this.shift(); return this.out.slice(0, this.at); }
}
/** Places a whole number needs. */
export const NUM = 88;
/** A number of any size, small ones cheap; k: its places. */
export function num(C, k, v) {
  if (C.bit(k, v === 0)) return 0; const s = C.bit(k + 1, v < 0); return s ? -(plus(C, k + 2, -v - 1) + 1) : plus(C, k + 2, v - 1) + 1;
}
/** 0, 1, 2 ... */
export function plus(C, k, v) {
  let n = 0; const m = v + 1, len = C.reading ? 0 : 31 - Math.clz32(m); while (n < 20 && C.bit(k + n, C.reading ? 0 : n < len)) n++;
  if (!n) return 0; let x = 1, left = n; x = x * 2 + C.bit(k + 21 + n, (m >>> --left) & 1); if (left) { x = x * 2 + C.bit(k + 42 + n * 2 + (x & 1), (m >>> --left) & 1); if (left) x = x * 2 ** left + C.raw(left, C.reading ? 0 : m % 2 ** left); } return x - 1;
}
/** One of 2^n, every one with a probability of its own. Needs 2^n places. */
export function pick(C, k, n, v) { let x = 1; for (let i = n - 1; i >= 0; i--) x = x * 2 + C.bit(k + x, (v >> i) & 1); return x - (1 << n); }
