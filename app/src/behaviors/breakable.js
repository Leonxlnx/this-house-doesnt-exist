// Glass with a voice of its own: {"behavior":"breakable","pane":"annealed|tempered|mirror|screen|bulb","limit":<severity>} on a node with glass.
// No asset needs this to break: physics/panes.js finds every pane by its material and shape. It is for assets and other behaviours that want
// to know (`broken`, `cracked`, `on('change', fn)`), to break the glass themselves (`strike`) or to mend a single thing (`repair`), and for
// the "breakable" of a sentence in the menu. Without panes (?no=physics) it does nothing.
export default {
  name: 'breakable',
  setup(node, hs, sys) {
    this.sys = sys; this.listeners = new Set(); this.panes = null; this.off = sys.events.on('pane', (e) => { if (!this.owns(e.node)) return; for (const f of this.listeners) { try { f(e); } catch (err) { sys.report('breakable', err); } } });
  },
  dispose() { this.off?.(); this.listeners.clear(); this.panes = null; },
  owns(n) { for (let o = n; o; o = o.parent) if (o === this.node) return true; return false; },
  /** The panes below this node. They exist a moment after the room was loaded. */
  get units() { if (!this.panes?.length) this.panes = this.sys.panes?.of(this.node) ?? []; return this.panes; },
  get cracked() { return this.units.some((u) => u.sheets.some((s) => s.state > 0)); },
  get broken() { return this.units.some((u) => u.sheets.every((s) => s.state === 2)); },
  /** fn({state: 'cracked' | 'broken' | 'repaired', kind, point, node}); returns an unsubscribe function. */
  on(what, fn) { this.listeners.add(fn); return () => this.listeners.delete(fn); },
  /** Breaks it without anything being thrown. severity: in units of what it can take, 1 = just enough. */
  strike(options) { let any = false; for (const u of this.units) any = !!this.sys.panes?.strike(u, options) || any; return any; },
  repair() { let n = 0; for (const u of this.units) if (this.sys.panes?.repair(u)) n++; return n; },
};
