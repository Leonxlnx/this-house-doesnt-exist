// The light in a cupboard goes on when its door opens and off when it is shut: {"behavior":"door_light","lamp":"cl_push_light"} on the door. The lamp is a behaviour "flashlight" with that id; a press on it still works.
export default {
  name: 'door_light',
  setup(node, hs, sys) {
    this.lamp = null; const j = sys.joints?.of?.(node); if (!j) return;
    const set = (on) => { this.lamp ??= sys.byBehavior?.('flashlight')?.find((b) => b.node?.userData?.id === hs.lamp) ?? null; this.lamp?.set?.(on); };
    this.off = [j.on('open', () => set(true)), j.on('close', () => set(false))];
  },
  dispose() { for (const f of this.off ?? []) f(); this.lamp = null; },
};
