// Flashlight and lantern: {"behavior":"flashlight","watts":40,"angle":22,"lens":0.0155} on the root (a prop) with an empty {"fx":"beam"} in the lens, its front (-Y in Blender) along the beam.
// A click (or the right button while it is in the hand) presses its button. The light follows the thing, also while it lies, rolls or flies.
export default {
  name: 'flashlight',
  setup(node, hs, sys) {
    this.sys = sys; this.on = false; this.lens = null; this.light = null; this.glow = null;
    node.traverse((n) => { if (!this.lens && sys.hs(n).fx === 'beam') this.lens = n; });
  },
  dispose() { this.light?.remove?.(); this.light = null; if (this.glow) { this.glow.removeFromParent(); this.glow.geometry.dispose(); this.glow.material.dispose(); this.glow = null; } },
  set(on) {
    if (!this.lens || on === this.on) return; this.on = on; const { sys, hs } = this;
    if (on && !this.light) {
      this.light = sys.lights?.small?.(this.lens, { type: 'spot', watts: hs.watts ?? 40, kelvin: hs.kelvin ?? 4600, angle: hs.angle ?? 22, blend: 0.9, range: 9, level: 0 }) ?? null;
      const T = sys.THREE, r = (hs.lens ?? 0.0155) * 0.94; this.glow = new T.Mesh(new T.CircleGeometry(r, 24), new T.ShaderMaterial({ name: 'flashlight', transparent: true, depthWrite: false, blending: T.AdditiveBlending,
        vertexShader: 'varying vec2 q; void main() { q = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }',
        fragmentShader: 'varying vec2 q; void main() { float d = dot( q, q ); gl_FragColor = vec4( vec3( 1.0, 0.94, 0.84 ) * ( 0.9 * ( 1.0 - d ) + 9.0 * exp( - d * 9.0 ) ), 1.0 ); }' }));
      this.glow.name = 'flashlight glow'; this.glow.userData.fx = true; this.glow.raycast = () => {}; this.glow.position.z = 0.0004; this.lens.add(this.glow);          // three.js: +Z is the front
    }
    this.light?.set?.(on ? 1 : 0); if (this.glow) this.glow.visible = on; sys.audio?.play?.('switch_flip', { at: this.lens, gain: 0.25, rate: 1.4 });
  },
  interact(kind, ev) { if (kind !== 'use' || !this.lens || (ev.held && !ev.tool)) return false; this.set(!this.on); return true; },
  prompt(ev) { return !this.lens || ev?.held ? null : `Turn ${this.on ? 'off' : 'on'} ${this.hs?.name ?? 'flashlight'}`; },
};
