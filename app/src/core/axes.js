// The only place where Blender axes become three.js axes.
// Blender (x, y, z) = three (x, z, -y). Blender: X east, Y north, Z up. three: Y up, street at +Z.
import * as THREE from 'three';

const AXES = {
  x: new THREE.Vector3(1, 0, 0), y: new THREE.Vector3(0, 0, -1), z: new THREE.Vector3(0, 1, 0),
  '-x': new THREE.Vector3(-1, 0, 0), '-y': new THREE.Vector3(0, 0, 1), '-z': new THREE.Vector3(0, -1, 0),
};
for (const v of Object.values(AXES)) Object.freeze(v);

/** Blender axis name ('x', '-y', '+z') to a unit vector in three axes. The vector is shared and frozen: clone it before changing it. */
export function axis(name) { return AXES[String(name ?? 'z').replace('+', '').toLowerCase()] ?? AXES.z; }

/** Blender point [x, y, z] (array or {x, y, z}) to a three Vector3. */
export function toThree(p, out = new THREE.Vector3()) {
  const x = p.x ?? p[0], y = p.y ?? p[1], z = p.z ?? p[2];
  return out.set(x, z, -y);
}

/** three Vector3 to a Blender point [x, y, z]. */
export function toBlender(v, out = [0, 0, 0]) { out[0] = v.x; out[1] = v.z === 0 ? 0 : -v.z; out[2] = v.y; return out; }

/** Blender box ([[min], [max]], {min, max} or six numbers) to a three Box3. */
export function boxToThree(b, out = new THREE.Box3()) {
  const lo = b.min ?? (Array.isArray(b[0]) ? b[0] : b.slice(0, 3)), hi = b.max ?? (Array.isArray(b[0]) ? b[1] : b.slice(3, 6));
  out.min.set(lo[0], lo[2], -hi[1]); out.max.set(hi[0], hi[2], -lo[1]);
  return out;
}

/**
 * 9 real spherical harmonics coefficients (r g b each) from Blender axes to three axes.
 * Order 00, 1-1 (y), 10 (z), 11 (x), 2-2 (xy), 2-1 (yz), 20 (3zz-1), 21 (xz), 22 (xx-yy).
 */
export function shToThree(src, so, dst, d) {
  const H = 0.5, R = Math.sqrt(3) / 2;
  for (let c = 0; c < 3; c++) {
    const s = (i) => src[so + i * 3 + c];
    const s1 = s(1), s2 = s(2), s4 = s(4), s5 = s(5), s6 = s(6), s7 = s(7), s8 = s(8);
    dst[d + c] = s(0);
    dst[d + 3 + c] = s2; dst[d + 6 + c] = -s1; dst[d + 9 + c] = s(3);
    dst[d + 12 + c] = s7; dst[d + 15 + c] = -s5; dst[d + 18 + c] = -H * s6 - R * s8; dst[d + 21 + c] = -s4; dst[d + 24 + c] = -R * s6 + H * s8;
  }
  return dst;
}
