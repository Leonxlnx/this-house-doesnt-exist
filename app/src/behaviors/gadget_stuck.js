// A note that already sticks when the house is loaded: on a wall, on the fridge, on a cupboard door or a screen. {"behavior": ["gadget_stuck", "use_sticky"], "hang": [0, 0, 0]}
// "hang" keeps it up while the room settles behind the loading screen. Then this looks what is behind it and fastens it there (use_common.js): it rides on the door,
// comes off when somebody takes it, and falls when its host is gone. From then on use_sticky does the rest.
import { propOf, stickTo } from './use_common.js';

const REACH = 0.05, TRIES = 60;                             // metres behind the paper; how many steps to wait for the wall of a room that is still being built

export default {
  name: 'gadget_stuck',
  setup(node, hs, sys) { this.node = node; this.sys = sys; this.left = TRIES; this.host = null; this.from = new sys.THREE.Vector3(); this.dir = new sys.THREE.Vector3(); this.q = new sys.THREE.Quaternion(); },
  fixed() {
    if (this.left <= 0) return; const { sys, node, from, dir } = this, r = propOf(sys, node); if (!r?.body) return; if (r.held) { this.left = 0; return; } this.left--;
    node.updateWorldMatrix(true, false); node.getWorldQuaternion(this.q); dir.set(0, 0, -1).applyQuaternion(this.q); from.copy(r.bc).applyMatrix4(node.matrixWorld).addScaledVector(dir, -0.004);
    const hit = sys.physics.raycast(from, dir, REACH, { exclude: node }); if (!hit?.rec?.node) return;
    const hung = sys.tumble?.hung, nail = hung?.get?.(r); if (nail) { nail.release?.(); nail.dispose?.(); hung.delete(r); }                 // it sticks from now on and does not swing on a nail. First the nail: it gives the thing back to the open world
    if (stickTo(sys, node, hit.rec.node, { quiet: true })) { this.left = 0; this.host = hit.rec.node; }
  },
};
