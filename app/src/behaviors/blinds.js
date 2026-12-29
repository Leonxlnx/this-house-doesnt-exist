// Horizontal blind inside a window (blender/assets/decor/blind.py). {"behavior": "blinds", "blind": {...numbers}, "h": height, "drop": length of the cord} on the root; parts: rail (slide joint), bar (the rail itself,
// it can hang crooked), wand (rotary joint), slats (slats and ladders in one mesh), cord with line and tassel. Dragging the rail lifts the blind, a click on the rail or the cord sends it up or down, a click on slats or wand
// opens and closes them, dragging the wand tilts them. Slats that the rail reaches lie down on the pile, one after the other, and one hears each of them. A crooked blind gets straight when it has been all the way up or down.
// The box collider of the slats (the thing one points at) ends at the rail and is made shorter and longer with it. `slat` is the same function as in blender/assets/decor/blind_decor_common.py: change both.
import { clamp, rng, say } from './life_common.js';
import { partsOf } from './kitchen_util.js';

const RAD = Math.PI / 180, OPEN = 4, SHUT = 72, PER_DEG = 5;                  // the wand turns five times as far as the slats
const HALF = 0.0251, THIN = 0.0018, SPEED = 0.62;                             // half a slat (m), half its thickness with room for rounding, m/s of a pull on the cord

/** Height and angle (radians) of slat i at x, written into out. */
export function slat(b, i, x, lift, tilt, skew, out = [0, 0]) {
  const hang = b.top - b.pitch * (i + 1) - (i === b.slip[0] ? b.slip[1] * Math.max(0, (-2 * x) / b.w) : 0), pile = railZ(b, x, lift, skew) + b.rail + b.stack * (b.n - i - 0.5);
  out[0] = Math.max(hang, pile); out[1] = tilt * RAD * clamp((hang - pile) / 0.02, 0, 1); return out;
}
const _s = [0, 0];
export const railZ = (b, x, lift, skew) => b.zr + lift + (skew * x) / b.w;

export default {
  name: 'blinds',
  setup(node, hs, sys) {
    this.sys = sys; this.node ??= node; this.b = hs.blind; const p = partsOf(sys, node), b = this.b; this.rail = p.get('rail') ?? null; this.bar = p.get('bar') ?? null; this.wand = p.get('wand') ?? null; this.slats = p.get('slats') ?? null; this.cord = p.get('cord') ?? null; this.line = p.get('line') ?? null; this.tassel = p.get('tassel') ?? null;
    this.h = hs.h; this.drop = hs.drop; this.lift = b.lift; this.tilt = b.tilt; this.skew = b.skew; this.straight = b.skew; this.shown = [b.lift, b.tilt, b.skew]; this.ends = new Float64Array(b.n * 4); this.meshes = null; this.box = null; this.jr = this.jw = null; this.off = []; this.rand = rng((b.n * 7919 + Math.round(b.lift * 1e4)) >>> 0); this.piled = this.count(); this.quiet = 0;
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; },
  /** How many slats lie on the rail. */
  count() { const b = this.b, z = b.zr + this.lift + b.rail; let n = 0; for (let i = b.n - 1; i >= 0 && b.top - b.pitch * (i + 1) <= z + b.stack * (b.n - i - 0.5) + 1e-6; i--) n++; return n; },

  /** Finds out once which slat every vertex belongs to: the exported pose is known. What is no slat is a ladder and keeps its share between rail and head. Three.js axes: x, height, -y. */
  prepare() {
    const b = this.b, S = []; this.meshes = [];
    this.slats?.traverse((mesh) => {
      const P = mesh.isMesh && mesh.geometry?.attributes.position, N = P && mesh.geometry.attributes.normal; if (!P) return;
      const n = P.count, id = new Int16Array(n).fill(-1), a = new Float32Array(n * 5), pos = new Float32Array(n * 3), nor = new Float32Array(n * 3);
      for (let v = 0; v < n; v++) {
        const x = P.getX(v), z = P.getY(v), y = -P.getZ(v), nx = N ? N.getX(v) : 0, nz = N ? N.getY(v) : 1, ny = N ? -N.getZ(v) : 0; pos[v * 3] = x; pos[v * 3 + 1] = z; pos[v * 3 + 2] = -y; nor[v * 3] = nx; nor[v * 3 + 1] = nz; nor[v * 3 + 2] = -ny; a[v * 5] = x;
        let best = THIN, k = -1; for (let i = 0; i < b.n; i++) { slat(b, i, x, b.lift, b.tilt, b.skew, _s); const zi = _s[0], an = _s[1]; if (Math.abs(z - zi) > HALF + THIN) continue; const c = Math.cos(an), s = Math.sin(an), dy = y - b.yc, dz = z - zi, u = dy * c + dz * s, t = -dy * s + dz * c; if (Math.abs(u) <= HALF && Math.abs(t) <= best) { best = Math.abs(t); k = i; S[0] = u; S[1] = t; S[2] = ny * c + nz * s; S[3] = -ny * s + nz * c; } }
        id[v] = k; if (k >= 0) { a[v * 5 + 1] = S[0]; a[v * 5 + 2] = S[1]; a[v * 5 + 3] = S[2]; a[v * 5 + 4] = S[3]; } else { const lo = railZ(b, x, b.lift, b.skew) + b.rail - 0.004, hi = this.h - 0.047; a[v * 5 + 1] = (z - lo) / (hi - lo); a[v * 5 + 2] = y; }
      }
      const g = mesh.geometry.clone(), T = this.sys.THREE; g.setAttribute('position', new T.BufferAttribute(pos, 3)); g.setAttribute('normal', new T.BufferAttribute(nor, 3)); g.boundingBox = null; g.boundingSphere = new T.Sphere(new T.Vector3(0, this.h / 2, -b.yc), Math.hypot(b.w, this.h) / 2 + 0.05);
      this.sys.world?.batches?.forget?.(mesh.hsRec ?? {}); if (mesh.userData) mesh.userData.batched = false; mesh.geometry = g; this.meshes.push({ g, id, a, pos, nor });
    });
  },
  /** The solid box of the hanging slats ends above the rail: whoever pulls the blind up can reach the window again. */
  reach() {
    let c = this.box; if (!c?.isValid?.()) { c = null; for (const r of this.sys.physics?.recs?.values?.() ?? []) if (r.node === this.slats && r.kind === 'static') { c = r.colliders[0]; break; } this.box = c; } if (!c?.setHalfExtents) return;
    const b = this.b, lo = b.zr + this.lift + b.rail + 0.004, hi = this.h - 0.068, V = (this.v ??= new this.sys.THREE.Vector3()).set(0, (lo + hi) / 2, -b.yc); this.slats.localToWorld(V);
    c.setHalfExtents({ x: b.w / 2, y: Math.max(0.004, (hi - lo) / 2), z: 0.025 }); if (c.parent?.()) c.setTranslationWrtParent(V); else c.setTranslation(V);
  },
  /** Writes the pose into the meshes. As long as nobody has moved it the blind stays as it was exported and costs nothing. */
  draw(force = false) {
    const b = this.b, o = this.shown, up = Math.abs(this.lift - o[0]) > 5e-5; if (!force && !up && Math.abs(this.tilt - o[1]) < 5e-3 && Math.abs(this.skew - o[2]) < 5e-5) return;
    if (!this.meshes) this.prepare(); o[0] = this.lift; o[1] = this.tilt; o[2] = this.skew; if (up) this.reach();
    const hi = this.h - 0.047, e = this.ends; for (let i = 0; i < b.n; i++) { slat(b, i, -b.w / 2, this.lift, this.tilt, this.skew, _s); e[i * 4] = _s[0]; e[i * 4 + 1] = _s[1]; slat(b, i, b.w / 2, this.lift, this.tilt, this.skew, _s); e[i * 4 + 2] = _s[0]; e[i * 4 + 3] = _s[1]; }
    for (const { g, id, a, pos, nor } of this.meshes) {
      for (let v = 0; v < id.length; v++) {
        const x = a[v * 5], i = id[v], q = clamp(x / b.w + 0.5, 0, 1); let z, y;
        if (i >= 0) { const z0 = e[i * 4], a0 = e[i * 4 + 1], z1 = e[i * 4 + 2], a1 = e[i * 4 + 3], an = a0 + (a1 - a0) * q, c = Math.cos(an), s = Math.sin(an), u = a[v * 5 + 1], t = a[v * 5 + 2], nu = a[v * 5 + 3], nt = a[v * 5 + 4]; z = z0 + (z1 - z0) * q + u * s + t * c; y = b.yc + u * c - t * s; nor[v * 3 + 1] = nu * s + nt * c; nor[v * 3 + 2] = -(nu * c - nt * s); }
        else { const lo = railZ(b, x, this.lift, this.skew) + b.rail - 0.004; z = lo + (hi - lo) * a[v * 5 + 1]; y = a[v * 5 + 2]; }
        pos[v * 3 + 1] = z; pos[v * 3 + 2] = -y;
      }
      g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true;
    }
    if (this.bar) this.bar.rotation.z = Math.atan2(this.skew, b.w);
    const L = Math.min(0.4 + this.lift, this.h - 0.115); if (this.line) this.line.scale.y = L / this.drop; if (this.tassel) this.tassel.position.y = -L;
  },

  update(dt) {
    const J = this.sys.joints; if (!this.jr && this.rail) this.jr = J?.of?.(this.rail) ?? null; if (!this.jw && this.wand) this.jw = J?.of?.(this.wand) ?? null; const b = this.b;
    if (this.jw) this.tilt = clamp(this.jw.value / PER_DEG, -SHUT, SHUT);
    if (this.jr) this.lift = clamp(b.lift + this.jr.value, 0, b.max);
    // all the way up or down the cords run even again; stopped somewhere in between, one of them catches a few millimetres earlier
    const end = this.lift < 0.012 || this.lift > b.max - 0.02; if (end) this.straight = 0; const s = this.lift < 0.03 ? this.straight * (this.lift / 0.03) : this.straight; if (this.skew !== s) this.skew = Math.abs(this.skew - s) < 1e-4 ? s : this.skew + (s - this.skew) * Math.min(1, dt * 5);
    const n = this.count(); this.quiet -= dt; if (n !== this.piled) { if (this.quiet <= 0) { this.quiet = 0.045; say(this.sys, 'metal_tick', this.rail ?? this.node, 0.10 + 0.05 * this.rand(), 0.55 + 0.25 * this.rand()); } if (end) say(this.sys, 'lid_rattle', this.rail ?? this.node, 0.22, 1.25); this.piled = n; if (!end && Math.abs(this.straight) < 0.002) this.straight = (this.rand() - 0.5) * 0.014; }
    this.draw();
  },

  shut() { return Math.abs(this.tilt) > SHUT * 0.6; },
  interact(kind, ev) {
    if (kind !== 'use' || ev?.held || ev?.tool) return false; const part = ev?.part;
    if (part === 'rail' || part === 'bar' || part === 'cord' || part === 'line' || part === 'tassel') { const j = this.jr; if (!j) return false; if (Math.abs(j.velocity ?? 0) > 0.04) { j.target(j.value); return true; } j.target(this.lift < this.b.max * 0.5 ? j.max : j.min, { speed: SPEED }); say(this.sys, 'pull_chain', this.cord ?? this.node, 0.25, 0.8); return true; }
    const w = this.jw; if (!w) return false; w.target((this.shut() ? OPEN : SHUT) * PER_DEG, { speed: 420 }); say(this.sys, 'lid_rattle', this.node, 0.16, 1.5); return true;
  },
  prompt(ev) {
    if (ev?.held || ev?.tool) return null; const p = ev?.part; if (p === 'rail' || p === 'bar' || p === 'cord' || p === 'line' || p === 'tassel') return Math.abs(this.jr?.velocity ?? 0) > 0.04 ? 'Stop' : this.lift < this.b.max * 0.5 ? 'Raise blind' : 'Lower blind';
    return this.shut() ? 'Open slats' : 'Close slats';
  },
};
