// The join check in the real browser: a script for tools/shot.mjs, from the root of the repository.
//   node tools/shot.mjs --script app/test/join/browser.mjs --part look --timeout 900            pictures of real rooms, shaders the card refused, errors
//   node tools/shot.mjs --script app/test/join/browser.mjs --part hands,walk,light --timeout 900      door, drawer, thing, seat, times of day, quality through play.mjs
//   node tools/shot.mjs --script app/test/join/browser.mjs --part cost --timeout 900             frame time at 1920x1080, five views
// --views S05,S08,S11 chooses the presets of cook/shots.json. Pictures: build/shots/join/. boot.mjs does the same without a browser, except for the picture and the frame time.
import fs from 'node:fs';

const DIR = 'build/shots/join', START = ['f1_foyer', 'f1_kitchen', 'f1_dining', 'f1_living', 'f1_study', 'f2_hall'];

export default async ({ page, house, still, evaluate, log, args, sleep, ROOT }) => {
  const part = String(args.part ?? 'look'), has = (n) => part.split(',').includes(n), all = JSON.parse(fs.readFileSync(`${ROOT}/cook/shots.json`, 'utf8')), shots = Array.isArray(all) ? all : Object.entries(all.shots).map(([id, s]) => ({ id, ...s }));
  const views = String(args.views ?? 'S05,S08,S09,S11,S12').split(',').map((id) => shots.find((s) => s.id === id)).filter(Boolean);
  log('rooms', await evaluate(`await Promise.all(${JSON.stringify(START)}.filter((r) => sys.world.rooms.has(r)).map((r) => sys.world.loadRoom(r))); return [...sys.world.rooms.values()].filter((r) => r.ready).map((r) => r.id).join(' ')`));

  /** Programs that did not link, with the first lines of the log. Must be empty. */
  const broken = () => evaluate(`const gl = sys.renderer.getContext(), bad = []; for (const p of sys.renderer.info.programs) if (!gl.getProgramParameter(p.program, gl.LINK_STATUS)) bad.push([p.name, String(gl.getProgramInfoLog(p.program)).slice(0, 400)]); return { programs: sys.renderer.info.programs.length, broken: bad, glError: gl.getError() }`);
  const errors = () => evaluate('house.errors.map((e) => `${e.count}x ${e.where}: ${e.message}`)');

  if (has('look')) for (const s of views) { await still(`${DIR}/${s.id}.png`, { ...s, res: '900x600', converge: 64 }); log(s.id, JSON.stringify(await house('visible')), JSON.stringify(await broken())); }

  const steps = ['hands', 'walk', 'light', 'rooms', 'all'].filter(has);
  if (steps.length) {
    const text = await page.evaluate(async (part) => {
      const out = [], house = window.__house, { default: play } = await import(/* @vite-ignore */ '/test/join/play.mjs'), breathe = () => new Promise((r) => setTimeout(r, 0));
      await play({ house, sys: house.sys, part, say: (...a) => out.push(a.map(String).join(' ')), frames: async (n, dt = 1 / 60) => { for (let i = 0; i < n; i++) { house.frame(dt); if (i % 4 === 3) await breathe(); } } }); return out;
    }, steps.join(','));
    for (const l of text) log(l); log('shaders', JSON.stringify(await broken())); await still(`${DIR}/after_play.png`, { ...views[0], res: '900x600', converge: 32 });
  }

  if (has('cost')) {
    await page.setViewportSize({ width: 1920, height: 1080 }); await sleep(300);
    for (const s of views) { await house('view', { pos: s.pos, target: s.target, fov: s.fov, room: s.room }); await house('step', 0.5); const g = await house('gpu', 60), t = await house('stats'); log(s.id, 'ms per frame', JSON.stringify(g), 'cpu', JSON.stringify(t.cpu), 'calls', t.calls, 'triangles', t.triangles, 'scale', t['render.scale'] ?? '-'); }
    log('60 fps needs 16.7 ms or less in `median`; other programs on the card make every number larger, `best` is the least disturbed one');
  }
  const e = await errors(); log(e.length ? `ERRORS ${e.length}` : 'no errors', e.join('\n'));
};
