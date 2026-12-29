// Cordless roller shade: the hem bar is a slide joint, the cloth is part of the same node and reaches up to the roll.
//   {"joint":"slide","axis":"-z","behavior":"roller_shade","drop":0.42}   drop = length of the cloth as it was modelled (value 0)
// Only the upper edge of the cloth has to move (and its V, so the weave keeps its size). A click draws the shade down or lets it up, dragging works like
// on any slide. Built by blender/shell/exterior.py (_shade).
const SPEED = 0.55;                          // m/s after a click
const UP = 0.12;                             // share of the travel that still counts as "up"

export default {
  name: 'roller_shade',
  setup(node, hs, sys) { this.node = node; this.sys = sys; this.drop = hs.drop ?? 0.4; this.joint = null; this.edges = null; this.shown = 0; },

  /** Vertices at the upper edge of the cloth, with their V per metre. */
  prepare() {
    this.edges = [];
    this.node.traverse((mesh) => {
      const P = mesh.isMesh && mesh.geometry?.attributes.position, T = P && mesh.geometry.attributes.uv; if (!T) return;
      const top = []; let low = -1; for (let i = 0; i < P.count; i++) { if (P.getY(i) > this.drop * 0.9) top.push(i); else if (low < 0 && Math.abs(P.getY(i)) < 1e-4) low = i; }
      if (!top.length || low < 0) return;
      const g = (mesh.geometry = mesh.geometry.clone()), h = this.drop, perMetre = (T.getY(top[0]) - T.getY(low)) / h;
      this.sys.world?.batches?.forget?.(mesh.hsRec ?? {}); g.computeBoundingSphere(); if (g.boundingSphere) g.boundingSphere.radius += this.joint.max; g.boundingBox = null; // large enough for every position
      this.edges.push({ g, top, v0: T.getY(top[0]) - perMetre * h, perMetre });
    });
  },

  update() {
    if (!this.joint && !(this.joint = this.sys.joints.of(this.node))) return;
    const value = this.joint.value; if (value === this.shown) return;
    if (!this.edges) this.prepare();
    this.shown = value; const length = this.drop + value;
    for (const { g, top, v0, perMetre } of this.edges) {
      for (const i of top) { g.attributes.position.setY(i, length); g.attributes.uv.setY(i, v0 + perMetre * length); }
      g.attributes.position.needsUpdate = g.attributes.uv.needsUpdate = true;
    }
  },

  interact(kind, ev) {
    if (kind !== 'use' || !this.joint || ev?.held) return false; const j = this.joint;
    j.target(Math.abs(j.velocity) > 0.05 ? j.value : j.open01 > UP ? j.min : j.max, { speed: SPEED }); return true;
  },
  prompt(ev) { const j = this.joint; return !j || ev?.held ? null : Math.abs(j.velocity) > 0.05 ? 'Stop' : j.open01 > UP ? 'Raise shade' : 'Lower shade'; },
};
