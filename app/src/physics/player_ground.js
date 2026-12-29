// What gives under the feet: sofa, bed, armchair, bean bag, trampoline, loose pillows. One row per kind.
//   w      stiffness as the angular frequency of a person on it (rad/s): it sinks in by g / w^2 when somebody stands still
//   z      damping ratio: 1 swallows everything, 0.05 throws you back
//   deep   metres; beyond that it gets hard quickly (springs on the ground)
//   push   m/s the legs add when they push off from it; top: no launch is faster than that
//   slow   walking speed on it, wob: how much every step sways, hop: share of the landing speed that loose things on it take
//   sound  played by landing and stepping; springs: played when it swings back
export const SOFT = {
  sofa:       { w: 14.0, z: 0.36, deep: 0.15, push: 3.15, top: 3.3, slow: 0.62, wob: 0.24, hop: 0.75, sound: 'cushion' },
  chair:      { w: 16.0, z: 0.42, deep: 0.10, push: 3.10, top: 3.2, slow: 0.62, wob: 0.18, hop: 0.40, sound: 'cushion' },
  arm:        { w: 24.0, z: 0.55, deep: 0.04, push: 2.95, top: 3.0, slow: 0.70, wob: 0.10, hop: 0.16, sound: 'cushion' },
  bed:        { w: 11.8, z: 0.19, deep: 0.26, push: 3.05, top: 3.8, slow: 0.60, wob: 0.34, hop: 0.70, sound: 'cushion', springs: 'bed_creak' },
  pillow:     { w: 13.0, z: 0.80, deep: 0.08, push: 3.00, top: 3.0, slow: 0.70, wob: 0.16, hop: 0.12, sound: 'cloth' },
  beanbag:    { w:  7.6, z: 0.90, deep: 0.26, push: 1.90, top: 2.2, slow: 0.40, wob: 0.40, hop: 0.14, sound: 'cloth' },
  trampoline: { w:  7.2, z: 0.05, deep: 0.75, push: 3.30, top: 5.7, slow: 0.72, wob: 0.55, hop: 0.62, sound: 'cloth', springs: 'trampoline_bounce' },
};
/** Upholstered things whose collider belongs to a wooden prop: soft only where one sits. */
const UPHOLSTERED = /lounge|arm_?chair|recliner|reading_chair|chaise|loveseat|sofa|couch|sectional/;
const NAMES = [[/trampoline/, 'trampoline'], [/bean_?bag/, 'beanbag'], [/bedding|bedside|bed_(lamp|table|bench|frame|leg|skirt|post|rail)|headboard|(garden|flower|plant|planting|raised|g)_?bed|bed_?room\/(?!bed|mattress)/, null], [/mattress|box_?spring|(^|[_/# ])(king|queen|twin|bunk|day)?_?bed([_# ]|$)|(^|[_/# ])crib/, 'bed'],
  [/sofa|couch|sectional|loveseat|settee/, 'sofa'], [/pillow|cushion|comforter|duvet|plush|dog_bed/, 'pillow'], [/arm_?chair|recliner|ottoman|pouf|hassock|footstool/, 'chair']];
const HARD = new Set(['wood', 'metal', 'metal_thin', 'stone', 'glass', 'ceramic']);

/** Kind of soft ground for a physics record, or null. phys: sys.physics; p: where the foot is (world). */
export class Soft {
  constructor(phys) { this.phys = phys; this.cache = new WeakMap(); }
  /** Metadata first ({"soft": "bed"} on the node or above it), then names, never against a hard material. */
  about(rec) {
    let i = this.cache.get(rec); if (i) return i; i = { kind: null, near: false }; this.cache.set(rec, i); let told = null, names = '';
    for (let n = rec.node; n && !n.isScene; n = n.parent) { const h = this.phys.hs(n); if (typeof h.soft === 'string' && !told) told = h.soft; if (h.soft === false) return i; if (!n.userData?.room) names += ` ${n.userData?.asset ?? ''}# ${n.userData?.id ?? ''} ${n.name ?? ''} ${h.name ?? ''}`; if (n.userData?.asset || n.userData?.room) break; }
    names = names.toLowerCase(); if (told) { i.kind = SOFT[told] ? told : null; return i; }
    if (rec.kind === 'joint') return i; for (const [re, kind] of NAMES) if (re.test(names)) { i.kind = kind; break; }
    if (i.kind === 'pillow' && /sofa|couch|sectional/.test(names) && /seat/.test(names)) i.kind = 'sofa';                 // the loose seat cushion of a sofa
    if (i.kind === 'sofa' && rec.kind === 'static') i.kind = 'arm';                                                        // frame, arms and back are firm
    if (HARD.has(rec.mat)) { i.near = UPHOLSTERED.test(names); i.kind = null; } return i;
  }
  of(rec, p) {
    if (!rec) return null; const i = this.about(rec); if (i.kind) return SOFT[i.kind]; if (!i.near) return null;
    for (const s of this.phys.seats) { let n = s.node; while (n && n !== rec.node) n = n.parent; if (!n) continue; const e = s.node.matrixWorld.elements; if (Math.hypot(e[12] - p.x, e[14] - p.z) < 0.34 && Math.abs(e[13] - p.y) < 0.14) return SOFT.chair; }
    return null;
  }
}
