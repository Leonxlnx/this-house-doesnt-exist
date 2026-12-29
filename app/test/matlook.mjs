// Close views of the materials in the real house, many in one browser start.
//   node tools/shot.mjs --script app/test/matlook.mjs --pick wall_near,floor_near [--to build/preview/matlook/raw] [--tag _a] [--timeout 600]
//   --set "liv_oak:rough=.5,.8;floor_oak:tint=.9,.9,.9;normal=1.4"  tries values without building textures (tint, rough lo,hi, normal, sheen)
// Views: app/test/matlook.json. --pick all | names | beginnings with * (floor*). --time evening overrides.
import fs from 'node:fs';
const T = JSON.parse(fs.readFileSync(new URL('./matlook.json', import.meta.url), 'utf8'));
export default async ({ still, evaluate, log, args }) => {
  const want = (args.pick ?? 'all').split(','), names = Object.keys(T.shots).filter((n) => want.some((w) => w === 'all' || w === n || (w.endsWith('*') && n.startsWith(w.slice(0, -1)))));
  const to = args.to ?? 'build/preview/matlook/raw', tag = args.tag ?? '', t0 = Date.now(), min = [];
  for (const n of names) {
    const job = { ...T.defaults, ...T.shots[n], ...(args.time ? { time: args.time } : null) }; const t = Date.now();
    if (args.set) job.eval = `(${apply})(house, sys, THREE, ${JSON.stringify(args.set)})`;
    try { await still(`${to}/${n}${tag}.jpg`, job); } catch (e) { log(`${n}: ${e.message.split('\n')[0]}`); continue; }
    min.push(`${n} ${((Date.now() - t) / 1000).toFixed(1)}`); if (args.info) log(n, JSON.stringify(await evaluate(`(${hit})(house, sys, THREE)`)));
  }
  log(`${min.join(', ')}; ${((Date.now() - t0) / 1000).toFixed(0)} s`);
};
/** What the middle of the picture shows. */
function hit(house, sys, THREE) {
  const r = new THREE.Raycaster(); r.setFromCamera(new THREE.Vector2(0, 0), sys.camera); r.camera = sys.camera; const h = r.intersectObjects([sys.scene], true).find((x) => x.object.visible && x.object.isMesh && !/^col_/.test(x.object.name)); if (!h) return null;
  const m = Array.isArray(h.object.material) ? h.object.material[h.face?.materialIndex ?? 0] : h.object.material; return [m?.name, +h.distance.toFixed(2), m?.userData?.hs?.mode, m?.userData?.hs?.room];
}
/** Changes a material in the running page. */
function apply(house, sys, THREE, text) {
  let name = null; const done = [];
  for (const part of text.split(';')) {
    let p = part.trim(); if (!p) continue; if (p.includes(':')) { [name, p] = p.split(':'); name = name.trim(); } const [k, v] = p.split('='), x = v.split(',').map(Number);
    sys.world.materials.each((m, i) => { if (i.name !== name) return; const o = m.userData.u.uHsOrm.value;
      if (k === 'tint') m.color.setRGB(x[0], x[1], x[2], THREE.SRGBColorSpace); if (k === 'rough') { o.x = x[0]; o.y = x[1] ?? x[0]; } if (k === 'normal') m.normalScale.set(x[0], -x[0]); if (k === 'sheen' && m.sheen !== undefined) m.sheen = x[0]; done.push(k); });
  }
  return `${done.length} changes`;
}
