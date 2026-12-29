// Slotted lid stay: {"behavior":"lid_stay"} on a bar that is a child of a hinged lid (axis -x) and turns about its own origin. Its slot slides over a fixed pin on the box,
// so the bar always points at the pin. hs: at [f, z] = pivot of the bar seen from the hinge of the closed lid, pin [f, z] (f = forwards, z = up, metres).
const { atan2, sin, cos, PI } = Math;
export function stayAngle(deg, at, pin) { const a = deg * PI / 180, f = pin[0] * cos(a) + pin[1] * sin(a), z = pin[1] * cos(a) - pin[0] * sin(a); return -atan2(z - at[1], f - at[0]); }
export default {
  name: 'lid_stay',
  setup(node, hs, sys) { this.node = node; this.sys = sys; this.at = hs.at ?? [0, 0]; this.pin = hs.pin ?? [0.04, -0.01]; this.joint = null; this.last = NaN; },
  update() {
    if (!this.joint) { this.joint = this.node.parent ? this.sys.joints.of(this.node.parent) : null; if (!this.joint) return; }
    const v = this.joint.value; if (v === this.last) return; this.last = v; this.node.rotation.x = stayAngle(v, this.at, this.pin); this.sys.world?.touch?.(this.node);
  },
};
