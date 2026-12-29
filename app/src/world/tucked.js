// Furniture behind shut fronts: wire frames of pull-outs, plumbing under the sink, ice trays, slides. The pack stage (cook/lanes/D/tools_diet/tucked.mjs) has put every piece that no straight line
// reaches while the doors and drawers around it are shut into a mesh of its own: extras.tuck = [numbers], and the fronts carry extras.lid = number. Such a mesh is drawn from the first picture in
// which one of its fronts is no longer shut, until all of them are shut again. No room door is among them. Loose things are not meant: crowd.js does those.
// Hook in world/index.js: init() makes it after the crowd, late() asks it before the records are looked at, so that a front and what is behind it change in one picture. ?no=tucked draws everything.
export function createTucked(sys) {
  const rooms = new Map(); let on = true;
  function add(room) {
    const lids = new Map(), sets = []; room.group?.traverse((n) => { const u = n.userData; if (u.lid !== undefined) lids.set(u.lid, { node: n, open: true, sets: [] }); if (Array.isArray(u.tuck)) sets.push({ node: n, by: u.tuck, open: 1, shown: true }); });
    const live = sets.filter((s) => s.by.length && s.by.every((k) => lids.has(k))); if (!live.length) return; for (const s of live) { s.open = s.by.length; for (const k of s.by) lids.get(k).sets.push(s); } rooms.set(room.id, { room, lids: [...lids.values()].filter((l) => l.sets.length), sets: live });      // a set whose front is missing stays visible for good
  }
  const show = (s, yes) => { if (s.shown === yes) return; s.shown = yes; s.node.visible = yes; sys.world?.touch?.(s.node); };
  /** Shut means: the joint exists NOW (asked every time: a door that is torn off or breaks loses it, its node may live on as a loose thing), stands at its end, and its node still hangs in the house. */
  const isOpen = (l) => { const j = sys.physics?.jointOf?.(l.node) ?? null; return !j || !j.atClosed || j.q > j.lo + 0.002 || !l.node.parent || !l.node.visible; };          // atClosed lets go of a door only after some millimetres
  function update() { if (!on) return; for (const r of rooms.values()) for (const l of r.lids) { const open = isOpen(l); if (open === l.open) continue; l.open = open; for (const s of l.sets) { s.open += open ? 1 : -1; show(s, s.open > 0); } } }
  sys.events.on('room', add); sys.events.on('room:unload', (room) => rooms.delete(room.id)); for (const r of sys.world?.rooms?.values?.() ?? []) if (r.loaded) add(r);
  return { update, rooms, /** false: everything is drawn again (to compare). */ set(yes) { on = !!yes; for (const r of rooms.values()) for (const s of r.sets) show(s, on ? s.open > 0 : true); }, stats: () => { let hidden = 0, all = 0; for (const r of rooms.values()) for (const s of r.sets) { all++; if (!s.shown) hidden++; } return { tucked: all, hidden }; } };
}
