// The camera of the photo mode, as numbers: focal length and angle, the opening of a lens, and the sum of many pictures taken through different points of that opening.
// A soft background is made here the way a lens makes it: the picture is drawn again and again from points a few millimetres apart, all of them aimed so that the plane
// one wants sharp stays where it is. What is nearer or farther moves between the pictures, and their average is soft there. No filter, and edges are right by themselves.

/** Focal length of a 36 mm wide picture (the way phones count) <-> angle of the longer side in degrees. */
export const mmToFov = (mm) => (2 * Math.atan(18 / mm) * 180) / Math.PI;
export const fovToMm = (deg) => 18 / Math.tan((deg * Math.PI) / 360);
export const LENS = { min: 14, max: 110 };
/** Slider 0..1 <-> millimetres, the same step feels the same at both ends. */
export const lensAt = (x) => LENS.min * (LENS.max / LENS.min) ** x;
export const lensPlace = (mm) => Math.log(Math.min(LENS.max, Math.max(LENS.min, mm)) / LENS.min) / Math.log(LENS.max / LENS.min);
/** Distance slider 0..1 <-> metres, 0.15 to 30. */
export const NEAR = 0.15, FAR = 30;
export const metresAt = (x) => NEAR * (FAR / NEAR) ** x;
export const metresPlace = (m) => Math.log(Math.min(FAR, Math.max(NEAR, m)) / NEAR) / Math.log(FAR / NEAR);

/** Radius of the opening in metres. blur 0..1: closed to wide open, f/16 to f/1.4. 50 mm at f/1.4 is an opening of 36 mm. */
export function aperture(mm, blur) { return blur <= 0 ? 0 : mm / 1000 / (16 * (1.4 / 16) ** blur) / 2; }

/** Point i of n on a round opening of radius 1, evenly spread (sunflower). They go from the middle outwards, so a half finished picture looks like a lens that is still opening. */
export function lensPoint(i, n, out = { x: 0, y: 0 }) { const r = Math.sqrt((i + 0.5) / n), a = i * 2.399963229728653; out.x = Math.cos(a) * r; out.y = Math.sin(a) * r; return out; }

/**
 * Shifts the frustum of a camera that was moved by (dx, dy) metres to its right and up, so that everything in the plane `focus` metres in front of it stays at the same place of the picture.
 * A point (x, y, -d) in front of the camera lands at P0 x / d - P8. After the move it is at (x - dx, y - dy, -d), so P8 has to become P8 - P0 dx / d.
 */
export function shear(projection, dx, dy, focus) { const e = projection.elements; e[8] -= (e[0] * dx) / focus; e[9] -= (e[5] * dy) / focus; return projection; }

// ---------------------------------------------------------------- adding pictures
/** The finished picture has its highlights pressed below white. Before adding they are pulled up again (0.98 of white counts 12 times middle white), so a lamp out of focus becomes a bright disc, not a grey one. */
const LIFT = 0.92;
const linear = (s) => (s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4), display = (l) => (l <= 0.0031308 ? l * 12.92 : 1.055 * l ** (1 / 2.4) - 0.055);
export const lift = (l) => l / (1 - LIFT * l), press = (v) => v / (1 + LIFT * v);
const IN = Float32Array.from({ length: 256 }, (_, i) => lift(linear(i / 255)));
/** From the pressed linear value 0..1 back to 8 bits, fine enough for the dark end: the table is spaced by the square root. */
const OUT = Uint8ClampedArray.from({ length: 4097 }, (_, i) => Math.round(display((i / 4096) ** 2) * 255));

export class Film {
  constructor(width, height) { this.width = width; this.height = height; this.sum = new Float32Array(width * height * 3); this.n = 0; }
  clear() { this.sum.fill(0); this.n = 0; }
  /** data: RGBA bytes of one picture. */
  add(data) { const { sum } = this; for (let i = 0, j = 0; j < sum.length; i += 4, j += 3) { sum[j] += IN[data[i]]; sum[j + 1] += IN[data[i + 1]]; sum[j + 2] += IN[data[i + 2]]; } this.n++; }
  /** Writes the average into RGBA bytes. */
  read(data) {
    const { sum } = this, k = 1 / Math.max(1, this.n); for (let i = 0, j = 0; j < sum.length; i += 4, j += 3) {
      for (let c = 0; c < 3; c++) { const v = sum[j + c] * k; data[i + c] = OUT[(Math.sqrt(v / (1 + LIFT * v)) * 4096 + 0.5) | 0]; } data[i + 3] = 255;
    }
    return data;
  }
}

/** house-2026-07-11-160712.jpg */
export function fileName(d = new Date()) { const p = (n) => String(n).padStart(2, '0'); return `house-${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}.jpg`; }

/** Shapes of the saved picture, width to height; 0 = as the window is. 3:2 lies or stands like the window does, 4:5 always stands. */
export const SHAPES = { whole: 0, 32: 3 / 2, 45: 4 / 5, 11: 1 };
/** The largest piece of that shape in the middle of a picture. */
export function crop(w, h, shape) {
  let r = SHAPES[shape] ?? 0; if (!r) return { x: 0, y: 0, w, h }; if (String(shape) === '32' && h > w) r = 1 / r;
  const a = Math.min(w, Math.round(h * r)), b = Math.min(h, Math.round(w / r)); return { x: (w - a) >> 1, y: (h - b) >> 1, w: a, h: b };
}
