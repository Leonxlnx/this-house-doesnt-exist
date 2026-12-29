// Finds the key racks of the house (hooks with {"socket": "key"} or {"socket": "key_hook"}) and starts key_rack on them, so that no asset has to name it.
import { all, things } from './life_common.js';

const RACK = /key (rack|rail|hooks?)|key_?(rack|rail|hook)/i;
export default {
  name: 'key_racks', house: true,
  setup(node, hs, sys) { this.sys = sys; this.look = 0; },
  update(dt) {
    if ((this.look -= dt) > 0) return; this.look = 1.5; const reg = this.sys.interact?.registry; if (!reg?.defs?.has?.('key_rack') || !reg.byNode) return;
    const l = things(this.sys, 'key_racks', (e) => RACK.test(`${e.id ?? ''} ${e.hs?.name ?? ''}`) && !e.hs?.prop && !e.hs?.part); if (l.length === this.n && all(this.sys, 'key_rack').length >= this.got) return; this.n = l.length; this.got = 0;
    for (const e of l) { if (!reg.byNode.get(e.node)?.some((i) => i.behavior === 'key_rack')) reg.add(e.node, 'key_rack', e.room?.id ?? e.room ?? null); this.got++; }
  },
};
