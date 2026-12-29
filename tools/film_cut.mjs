// From the shots to the finished film.
//   node tools/film_cut.mjs render [--only id,id] [--subs 4] [--w 3840] [--dir build/film/final]     every shot of cook/film/cut.mjs in full size, one after the other; what is there already and has not changed stays
//   node tools/film_cut.mjs draft [--dir build/film/draft]                                           the same small and quick (960, 30 a second), to judge the cut with the music
//   node tools/film_cut.mjs probe [--at 0.5] [--only id,id]                                          one picture of every shot in full size with the look: build/film/probe/
//   node tools/film_cut.mjs probe --t 10.48 --n 15 [--w 1920]                                         n pictures one after the other from that second of the film: build/film/probe/t<second>/
//   node tools/film_cut.mjs grade                                                                    the look for the shots that are there already
//   node tools/film_cut.mjs list                                                                     what is there and what is missing
//   node tools/film_cut.mjs master [--dir build/film/final] [--look golden] [--out build/film/House.mp4]       look, cuts, music, black bars, files
// cook/film/cut.mjs says which shot stands where in the film (at) and at which second of the shot it begins (from); every shot lasts until the next one
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawn } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import { ROOT } from './slots.mjs';
import { chain } from '../cook/film/grade/chain.mjs';

const o = {}, rest = []; { const a = process.argv.slice(2); for (let i = 0; i < a.length; i++) if (a[i].startsWith('--')) o[a[i].slice(2)] = a[++i]; else rest.push(a[i]); }
const cmd = rest[0], small = cmd === 'draft' || o.small, FPS = +(o.fps ?? (small ? 30 : 60)), W = +(o.w ?? (small ? 960 : 3840)), H = 2 * Math.round(W / 2.35 / 2), dir = path.resolve(ROOT, o.dir ?? (small ? 'build/film/draft' : 'build/film/final'));
const cut = (await import(pathToFileURL(path.resolve(ROOT, o.cut ?? 'cook/film/cut.mjs')).href)).default, clips = cut.clips, end = cut.end; fs.mkdirSync(dir, { recursive: true });
const say = (...a) => console.log(new Date().toTimeString().slice(0, 8), ...a);
const run = (bin, args) => new Promise((ok, no) => { const p = spawn(bin, args, { cwd: ROOT, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] }); let s = '', e = ''; p.stdout.on('data', (d) => { s += d; }); p.stderr.on('data', (d) => { e = (e + d).slice(-3000); }); p.on('close', (c) => (c ? no(new Error(`${bin} ${c}: ${e || s}`)) : ok(s + e))); });
// every clip: its shot (faster or slower, changed for the cut), its pictures on the grid of the film, a file named after all of that
const sha = (x) => crypto.createHash('sha1').update(JSON.stringify(x)).digest('hex').slice(0, 10), at = (t) => Math.round(t * FPS), total = at(end) / FPS, SUBS = +(o.subs ?? (small ? 1 : 4)), SHUTTER = +(o.shutter ?? 0.5);
for (const [i, c] of clips.entries()) {
  const all = (await import(pathToFileURL(path.resolve(ROOT, c.file)).href)).default; let s = structuredClone(all.find((x) => x.id === c.id) ?? (() => { throw new Error(`${c.id} is not in ${c.file}`); })());
  if (c.speed) { const v = c.speed, n = s.keys.length - 1; s.keys = s.keys.map((k, j) => ({ ...k, t: (k.t ?? (s.seconds * j) / n) / v })); s.events = (s.events ?? []).map(([t, js]) => [t / v, js]); s.seconds /= v; }
  if (c.edit) s = c.edit(s); c.shot = s; c.a = at(c.from); c.b = c.a + at(clips[i + 1]?.at ?? end) - at(c.at); c.subs = small || o.subs ? SUBS : c.subs ?? SUBS; c.shutter = +(o.shutter ?? c.shutter ?? SHUTTER); c.key = sha([cut.house, s, c.a, c.b, W, FPS, c.subs, c.shutter]);      // subs: drawings per picture; a fast flight needs 8, with 4 one sees four branches instead of one that is blurred
  c.out = path.join(dir, `${c.id}_${c.key}${small ? '.mp4' : '.mkv'}`);
  if (c.b > at(s.seconds) + 1) say(`${c.id} is too short: ${(c.b / FPS).toFixed(2)} s wanted, ${s.seconds.toFixed(2)} s long`);
}

if (cmd === 'render' || cmd === 'draft') {
  say(`${clips.length} shots, ${total.toFixed(2)} s, ${W}x${H}, ${FPS} a second`); const only = o.only?.split(','); let bad = 0;
  const line = [...clips.entries()], ports = o.port ? [o.port] : small ? ['5291', '5292'] : ['5291'];      // small ones on both pages at once, the big ones have the card to themselves
  await Promise.all(ports.map(async (port) => { while (line.length) {
    const [i, c] = line.shift(), { a, b, out, shot, key } = c; if (only && !only.includes(c.id) && !only.includes(`${c.id}@${c.at}`)) continue;
    if (fs.existsSync(out)) { say(`${c.id} is there`); continue; }
    const t0 = Date.now(), tmp = path.join(dir, 'work', port); fs.mkdirSync(tmp, { recursive: true }); const list = path.join(tmp, `${c.id}_${key}.mjs`); fs.writeFileSync(list, `export default ${JSON.stringify([shot])};`);
    for (let round = 0; round < 3; round++) {
      try {
        const s = await run(process.execPath, ['tools/film.mjs', small ? 'preview' : 'render', list, c.id, '--w', String(W), '--fps', String(FPS), '--subs', String(c.subs), '--shutter', String(c.shutter), '--from', String(a), '--to', String(b), '--out', tmp, '--port', port]);
        const r = JSON.parse(s.slice(s.indexOf('{'), s.lastIndexOf('}') + 1)); if (r.error) throw new Error(r.error); if (r.problems?.length) say(`${c.id} says: ${r.problems.join('; ')}`);
        fs.renameSync(path.join(tmp, `${c.id}${small ? '.mp4' : '.mkv'}`), out); say(`${i + 1}/${clips.length} ${c.id}: ${b - a} pictures, ${((Date.now() - t0) / 1000 / (b - a)).toFixed(2)} s each, ${(fs.statSync(out).size / 1e6).toFixed(0)} MB`); break;
      } catch (e) { say(`${c.id} failed: ${String(e.message).slice(0, 400)}`); if (round === 2) bad++; else { await new Promise((r) => setTimeout(r, 4000)); if (!small) await run(process.execPath, ['tools/film.mjs', 'restart', '--port', port]).catch(() => {}); } }
    }
  } }));
  say(bad ? `${bad} shots are missing` : 'all shots are there'); if (cmd === 'draft' && !bad && !only) await master(); process.exit(bad ? 1 : 0);
} else if (cmd === 'probe' && o.t) {
  const t = +o.t, n = +(o.n ?? 8), c = clips.findLast((x) => x.at <= t + 1e-6), a = c.a + at(t) - at(c.at), out = path.resolve(ROOT, `build/film/probe/t${t.toFixed(2)}`), list = path.join(out, `${c.id}.mjs`); fs.mkdirSync(out, { recursive: true }); fs.writeFileSync(list, `export default ${JSON.stringify([c.shot])};`);
  const s = await run(process.execPath, ['tools/film.mjs', 'render', list, c.id, '--w', String(W), '--fps', String(FPS), '--subs', String(c.subs), '--shutter', String(c.shutter), '--from', String(a), '--to', String(a + n), '--out', out, '--port', o.port ?? '5291']), r = JSON.parse(s.slice(s.indexOf('{'), s.lastIndexOf('}') + 1)); if (r.error) throw new Error(r.error);
  await run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', path.join(out, `${c.id}.mkv`), '-filter_complex', chain({ w: W, h: H, look: c.look ?? cut.look }).replace('[0:v]', '[0:v]scale=in_color_matrix=bt709:in_range=tv,'), '-map', '[v]', '-pix_fmt', 'rgb24', path.join(out, '%02d.png')]); say(`${c.id} ${out}`);
} else if (cmd === 'probe') {
  // one real picture of every shot in full size with the look, before the long run: build/film/probe/<id>_<share>.png
  const share = +(o.at ?? 0.5), only = o.only?.split(','), line = clips.filter((c) => !only || only.includes(c.id)), out = path.resolve(ROOT, 'build/film/probe'); fs.mkdirSync(out, { recursive: true });
  await Promise.all((o.port ? [o.port] : ['5291', '5292']).map(async (port) => { while (line.length) {
    const c = line.shift(), a = Math.round(c.a + (c.b - c.a - 2) * share), tmp = path.join(out, 'work'), list = path.join(tmp, `${c.id}.mjs`), png = path.join(out, `${c.id}_${Math.round(share * 100)}.png`); fs.mkdirSync(tmp, { recursive: true }); fs.writeFileSync(list, `export default ${JSON.stringify([c.shot])};`);
    try { const s = await run(process.execPath, ['tools/film.mjs', 'render', list, c.id, '--w', String(W), '--fps', String(FPS), '--subs', String(c.subs), '--shutter', String(c.shutter), '--from', String(a), '--to', String(a + 2), '--out', tmp, '--port', port]), r = JSON.parse(s.slice(s.indexOf('{'), s.lastIndexOf('}') + 1)); if (r.error) throw new Error(r.error);
      await run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', path.join(tmp, `${c.id}.mkv`), '-filter_complex', graph(c), '-map', '[v]', '-frames:v', '1', '-pix_fmt', 'rgb24', png]); say(`${c.id} ${png}`);
    } catch (e) { say(`${c.id} failed: ${String(e.message).slice(0, 300)}`); } } }));
} else if (cmd === 'master') await master();
else if (cmd === 'grade') await look(clips.filter((c) => fs.existsSync(c.out)), +(o.jobs ?? 1));
else if (cmd === 'list') { for (const c of clips) console.log(fs.existsSync(c.out) ? 'there  ' : 'missing', c.id.padEnd(10), String(c.at).padStart(6), `${c.b - c.a} pictures, ${c.subs} subs`, path.relative(ROOT, c.out)); }
else console.log(fs.readFileSync(new URL(import.meta.url), 'utf8').split('\nimport')[0].replace(/^\/\/ ?/gm, ''));

// the look of a shot; filter: its own correction before that (10 bits, seconds count from the start of the clip)
function graph(c) { return chain({ w: W, h: H, look: c.look ?? o.look ?? cut.look ?? 'golden' }).replace('[0:v]', `[0:v]scale=in_color_matrix=bt709:in_range=tv,${c.filter ? `${c.filter},` : ''}`); }

// the look shot by shot, nearly without loss; what has it already and has not changed stays (grade: does it for the shots that are there while the others are still being drawn)
async function look(list, many) {
  const look = o.look ?? cut.look ?? 'golden', graded = path.join(dir, 'graded'); fs.mkdirSync(graded, { recursive: true });
  const jobs = list.map((c) => async () => {
    const from = c.out, to = path.join(graded, `${path.basename(from).replace(/\.\w+$/, '')}.mkv`), l = c.look ?? look, key = crypto.createHash('sha1').update(JSON.stringify([fs.statSync(from).mtimeMs, l, graph(c), fs.statSync(path.join(ROOT, 'cook/film/grade', `${l}.cube`)).mtimeMs, 'qp 11, 420'])).digest('hex').slice(0, 12), note = `${to}.key`;
    if (fs.existsSync(to) && fs.existsSync(note) && fs.readFileSync(note, 'utf8') === key) return;
    await run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', from, '-filter_complex', graph(c).replace(/\[v\]$/, ',scale=out_color_matrix=bt709:out_range=tv[v]'), '-map', '[v]', '-c:v', 'libx264', '-preset', 'veryfast', '-qp', small ? '14' : '11', '-pix_fmt', 'yuv420p10le', '-vf', 'null', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', to].filter((x, k, A) => !(x === '-vf' || A[k - 1] === '-vf'))); fs.writeFileSync(note, key); say(`look: ${c.id} @${c.at}`);
  });
  let n = 0; await Promise.all(Array.from({ length: many }, async () => { while (n < jobs.length) await jobs[n++](); }));
}

async function master() {
  const out = path.resolve(ROOT, o.out ?? (small ? 'build/film/draft/draft.mp4' : 'build/film/House.mp4')), graded = path.join(dir, 'graded'); await look(clips, small ? 4 : 2);
  const list = path.join(dir, 'list.txt'); fs.writeFileSync(list, clips.map((c, i) => `file '${path.join(graded, `${path.basename(c.out).replace(/\.\w+$/, '')}.mkv`).replace(/\\/g, '/')}'`).join('\n'));
  const fi = cut.fadeIn ?? 0.35, fo = cut.fadeOut ?? 1.6, full = 2 * Math.round(W * 9 / 16 / 2), m = cut.music, sound = m ? ['-ss', String(m.start ?? 0), '-t', String(total), '-i', path.resolve(ROOT, m.file)] : [];
  const vf = `fade=t=in:d=${fi},fade=t=out:st=${(total - fo).toFixed(3)}:d=${fo},pad=${W}:${full}:0:${Math.round((full - H) / 2)}:black`, af = m ? ['-map', '1:a', '-af', `afade=t=in:d=${m.fadeIn ?? 0.25},afade=t=out:st=${(total - (m.fadeOut ?? 2.4)).toFixed(3)}:d=${m.fadeOut ?? 2.4},loudnorm=I=-14:TP=-1.2:LRA=14`, '-ar', '48000', '-c:a', 'aac', '-b:a', '320k'] : [];
  const color = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv'], base = ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, ...sound, '-map', '0:v', ...af];
  say('putting it together'); await run('ffmpeg', [...base, '-vf', `${vf},scale=out_color_matrix=bt709:out_range=tv:sws_dither=ed,format=yuv420p`, ...color, '-r', String(FPS), '-c:v', 'libx264', '-preset', small ? 'veryfast' : 'slow', '-crf', small ? '19' : '15', ...(small ? [] : ['-tune', 'grain', '-maxrate', '140M', '-bufsize', '200M', '-profile:v', 'high']), '-movflags', '+faststart', '-t', String(total), out]);
  say(`${out} ${(fs.statSync(out).size / 1e6).toFixed(0)} MB, ${total.toFixed(2)} s`);
  if (!small && o.hevc) { const h = out.replace(/\.mp4$/, '_10bit.mp4'); await run('ffmpeg', [...base, '-vf', `${vf},format=yuv420p10le`, ...color, '-c:v', 'libx265', '-preset', 'medium', '-crf', '16', '-tag:v', 'hvc1', '-movflags', '+faststart', '-t', String(total), h]); say(`${h} ${(fs.statSync(h).size / 1e6).toFixed(0)} MB`); }
  if (!small) { const s = out.replace(/\.mp4$/, '_1080p.mp4'); await run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', out, '-vf', 'scale=1920:-2:flags=lanczos', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-c:a', 'copy', '-movflags', '+faststart', s]); say(`${s} ${(fs.statSync(s).size / 1e6).toFixed(0)} MB`); }
}
