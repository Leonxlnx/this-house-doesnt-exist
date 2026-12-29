// Blue noise by void-and-cluster (Ulichney), 64 x 64, two independent channels. About 40 ms once at start.
import * as THREE from 'three';

const N = 64, M = N - 1, CELLS = N * N, R = 7, SIGMA = 1.9;

function mulberry(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

const kernel = [];
for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++) kernel.push([x, y, Math.exp(-(x * x + y * y) / (2 * SIGMA * SIGMA))]);

function splat(energy, index, sign) {
  const px = index & M, py = index >> 6;
  for (let k = 0; k < kernel.length; k++) {
    const e = kernel[k];
    energy[(((py + e[1]) & M) << 6) | ((px + e[0]) & M)] += sign * e[2];
  }
}

function extreme(energy, bits, wantSet) {   // tightest cluster (set cells) or largest void (free cells)
  let best = -1, value = wantSet ? -Infinity : Infinity;
  for (let i = 0; i < CELLS; i++) {
    if ((bits[i] === 1) !== wantSet) continue;
    if (wantSet ? energy[i] > value : energy[i] < value) { value = energy[i]; best = i; }
  }
  return best;
}

/** Ranks 0..4095 as Float32Array of values in (0, 1). */
export function voidAndCluster(seed) {
  const rnd = mulberry(seed), bits = new Uint8Array(CELLS), energy = new Float32Array(CELLS), rank = new Float32Array(CELLS);
  const first = CELLS >> 3;
  let count = 0;
  while (count < first) { const i = (rnd() * CELLS) | 0; if (!bits[i]) { bits[i] = 1; splat(energy, i, 1); count++; } }
  for (let guard = 0; guard < 4000; guard++) {            // relax the start pattern
    const a = extreme(energy, bits, true); bits[a] = 0; splat(energy, a, -1);
    const b = extreme(energy, bits, false); bits[b] = 1; splat(energy, b, 1);
    if (a === b) break;
  }
  const bits2 = bits.slice(), energy2 = energy.slice();
  for (let r = first - 1; r >= 0; r--) { const i = extreme(energy2, bits2, true); bits2[i] = 0; splat(energy2, i, -1); rank[i] = r; }
  for (let r = first; r < CELLS; r++) { const i = extreme(energy, bits, false); bits[i] = 1; splat(energy, i, 1); rank[i] = r; }
  for (let i = 0; i < CELLS; i++) rank[i] = (rank[i] + 0.5) / CELLS;
  return rank;
}

export function blueNoiseTexture() {
  const a = voidAndCluster(11), b = voidAndCluster(4711), data = new Uint8Array(CELLS * 4);
  for (let i = 0; i < CELLS; i++) { data[i * 4] = a[i] * 256; data[i * 4 + 1] = b[i] * 256; data[i * 4 + 2] = a[(i + 1387) % CELLS] * 256; data[i * 4 + 3] = 255; }
  const t = new THREE.DataTexture(data, N, N, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = t.magFilter = THREE.NearestFilter;
  t.generateMipmaps = false;
  t.colorSpace = THREE.NoColorSpace;
  t.needsUpdate = true;
  t.name = 'blueNoise';
  return t;
}

/** Halton sequence, index from 1. */
export function halton(index, base) {
  let f = 1, r = 0, i = index;
  while (i > 0) { f /= base; r += f * (i % base); i = Math.floor(i / base); }
  return r;
}
