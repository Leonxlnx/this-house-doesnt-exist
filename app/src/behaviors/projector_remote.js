// Remote control of the projector: works like remote.js (every key a press joint with hs.part, 1 and 2 on the keyboard are c1 and c2), only that it looks for a projector.
import remote from './remote.js';
export default {
  ...remote, name: 'projector_remote',
  setup(node, hs, sys) { remote.setup.call(this, node, hs, sys); this.told = true; let once = false; this.off.push(sys.events.on('grab', (e) => { if (e.node !== this.node || once) return; once = true; sys.ui?.note?.('Right button turns the projector on, keys 1 and 2 play a film, + and - the volume', 5); })); },
  tv() { let best = null, d = 14; this.node.getWorldPosition(this.p); for (const t of this.sys.byBehavior('projector')) { const l = t.node.getWorldPosition(this.q).distanceTo(this.p); if (l < d) { d = l; best = t; } } return best; },
};
