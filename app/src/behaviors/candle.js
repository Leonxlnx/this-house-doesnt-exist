// Candles: {"behavior":"candle"} on the root (a prop) with an empty {"fx":"flame"} at the tip of the wick; "low": true for thin tapers.
// A click lights or puts out the flame, holding the button carries the candle. It goes out when it is tipped over, dropped or swung fast.
const HEIGHT = { low: 0.026, wide: 0.032 };  // metres above the wick
const TIPPED = 0.35;                         // cosine of the lean at which the wax drowns the wick
const DRAUGHT = 3.2;                         // m/s of the candle itself that blow the flame out

/** The mesh the flame shines through: the one of wax. Small candles are one mesh with one atlas: then the solid mesh whose surface comes closest below the wick. */
export function waxOf(node, wick) {
  let best = null, least = Infinity; node.updateWorldMatrix(true, true); const e = wick.matrixWorld.elements;
  node.traverse((o) => {
    const m = [].concat(o.material ?? [])[0]; if (!o.isMesh || !m || o.userData.fx || least < 0 || /^col_/.test(o.name) || !o.geometry?.attributes?.position) return;
    if (/wax/.test(m.name ?? '')) { best = o; least = -1; return; } if (m.transparent || m.transmission > 0 || /glass|clear|wick|burnt/.test(m.name ?? '')) return;
    const p = o.geometry.attributes.position, w = o.matrixWorld.elements, step = Math.ceil(p.count / 4000);
    for (let i = 0; i < p.count; i += step) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), d = Math.hypot(w[0] * x + w[4] * y + w[8] * z + w[12] - e[12], w[1] * x + w[5] * y + w[9] * z + w[13] - e[13], w[2] * x + w[6] * y + w[10] * z + w[14] - e[14]); if (d < least) { least = d; best = o; } }
  });
  return best;
}

export default {
  name: 'candle',
  setup(node, hs, sys) {
    const V = sys.THREE.Vector3; this.sys = sys; this.node = node; this.low = !!hs.low; this.wick = null; this.flame = null; this.lit = false; this.up = new V(); this.at = new V(); this.was = new V(); this.known = false;
    node.traverse((n) => { if (!this.wick && sys.hs(n).fx === 'flame') this.wick = n; });
  },
  dispose() { this.flame?.dispose?.(); this.flame = null; },
  light(on) {
    if (!this.wick || on === this.lit) return; this.lit = on; this.known = false;
    if (on && !this.flame) this.flame = this.sys.fx.flame({ at: this.wick, height: this.low ? HEIGHT.low : HEIGHT.wide, watts: this.low ? 0.10 : 0.15, level: 0, wax: waxOf(this.node, this.wick) });
    if (this.flame) this.flame.level = on ? 1 : 0;
    this.sys.audio.play(on ? 'match' : 'candle_out', { at: this.wick, gain: on ? 0.35 : 0.25 });
  },
  update(dt) {
    if (!this.lit || !(dt > 0)) return; const m = this.wick.matrixWorld.elements; this.at.set(m[12], m[13], m[14]);
    this.up.set(m[4], m[5], m[6]).normalize(); const speed = this.known ? this.at.distanceTo(this.was) / dt : 0; this.was.copy(this.at); this.known = true;
    if (this.up.y < TIPPED || (speed > DRAUGHT && speed < 40)) this.light(false);          // 40 m/s and more: it was put somewhere else, not swung
  },
  interact(kind, ev) { if (kind !== 'use' || !this.wick || ev.held) return false; this.light(!this.lit); return true; },
  prompt(ev) { return !this.wick || ev?.held ? null : this.lit ? 'Blow out candle' : 'Light candle'; },
};
