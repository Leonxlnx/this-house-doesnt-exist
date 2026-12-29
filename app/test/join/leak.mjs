// Does a room take everything along when it goes? Unloads and loads one room several times and compares bodies, colliders, joints, props, geometries, textures, listeners.
//   node app/test/join/boot.mjs "rooms=f1_foyer,f1_dining&room=f1_foyer" --frames 5 --script app/test/join/leak.mjs [--of f1_dining] [--times 3]
const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i < 0 ? d : process.argv[i + 1]; };
export default async ({ sys, say, frames }) => {
  const id = arg('of', 'f1_dining'), { physics: phys, world } = sys, i = sys.renderer.info;
  const settle = async () => { for (let k = 0; k < 600 && world.work.waiting; k++) await frames(1); await frames(150); };
  const count = () => { let nodes = 0; sys.scene.traverse(() => nodes++); return { bodies: phys.world.bodies.len(), colliders: phys.world.colliders.len(), joints: phys.list.length, props: phys.props.size, behaviours: [...sys.interact.registry.list].length, nodes, geometries: i.memory.geometries, textures: i.memory.textures, programs: i.programs.length }; };
  const names = () => new Set([...phys.props].map((p) => p.node.userData?.id ?? p.node.name)); await settle(); const first = count(), had = names(); say('at first ', JSON.stringify(first));
  for (let n = 0; n < +arg('times', 3); n++) {
    world.unloadRoom(id); await settle(); say('gone     ', JSON.stringify(count())); let done = false; world.loadRoom(id).then(() => { done = true; }); for (let k = 0; k < 4000 && !done; k++) await frames(1); await settle(); const now = count(); say('back     ', JSON.stringify(now));
    const more = Object.keys(now).filter((k) => now[k] > first[k]); if (more.length) say(`   more than at first: ${more.map((k) => `${k} +${now[k] - first[k]}`).join(', ')}`); const l = [...names()].filter((x) => !had.has(x)); if (l.length) say('   new names:', l.slice(0, 20).join(', '));
  }
};
