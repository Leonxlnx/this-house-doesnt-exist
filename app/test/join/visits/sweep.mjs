// The patient visitor: goes to EVERY loose thing of a room, takes it, puts it back where it stood; then to every door, drawer, lid, knob, key and switch, clicks it, sees whether anything happens, and clicks it back.
//   node --max-old-space-size=900 app/test/join/visits/run.mjs sweep --room f1_kitchen [--with f1_dining,...] [--again] [--what things|parts]
// One run goes on for 50 s of processor time and writes down how far it came (build/t/playtest/sweep/<room>.json); the next run of the same line goes on from there. --again starts over.
// He is put in front of a thing instead of walking there (the other stories walk). What is wrong is listed by kind at the end, `run.mjs sweep --room x --list 1` prints the table again without running.
import fs from 'node:fs'; import path from 'node:path';
import { fmt, xy } from './visit.mjs';
const arg = (n) => { const i = process.argv.indexOf(`--${n}`); return i < 0 ? null : process.argv[i + 1] ?? true; }, ROOM = arg('room') ?? 'f1_foyer', OUT = path.resolve(import.meta.dirname, '../../../../build/t/playtest/sweep'), FILE = path.join(OUT, `${ROOM}.json`);
const old = !process.argv.includes('--again') && fs.existsSync(FILE) ? JSON.parse(fs.readFileSync(FILE, 'utf8')) : { room: ROOM, done: {} };
const kinds = () => { const m = new Map(); for (const [k, r] of Object.entries(old.done)) { const l = m.get(r.is) ?? m.set(r.is, []).get(r.is); l.push(`${k.replace(/^[tp]:/, '')}${r.why ? ` (${r.why})` : ''}`); } return m; };
const table = () => { for (const [k, l] of [...kinds()].sort((a, b) => b[1].length - a[1].length)) console.log(`${String(l.length).padStart(4)}  ${k}${/^(ok|behind)/.test(k) ? '' : `: ${l.slice(0, 40).join('; ')}`}`); };
if (process.argv.includes('--list')) { table(); process.exit(0); }

export default { rooms: [ROOM, ...String(arg('with') ?? '').split(',').filter((x) => x && x !== 'null' && x !== 'true')], room: ROOM, async story(v) {
  fs.mkdirSync(OUT, { recursive: true }); const what = arg('what') ?? 'both', TOP = 50, save = () => fs.writeFileSync(FILE, JSON.stringify(old, null, 0)), errors = v.house.errors, count = () => errors.reduce((n, e) => n + e.count, 0);
  const mine = (n) => { for (let o = n; o; o = o.parent) if (o.name === ROOM || o.userData?.room === ROOM) return true; return false; }, uses = new Map(); const name = (n) => { const id = v.id(n), k = uses.get(id) ?? 0; uses.set(id, k + 1); return k ? `${id}~${k + 1}` : id; };
  /** Stands in front of it, without walking. -> null, or why not */
  const stand = async (n, max) => {
    try { await v.approach(n, { foot: false, max }); return null; } catch (e) { const m = /hidden behind (.*)$/.exec(e.message)?.[1] ?? e.message, a = /^([^ ]+) \((\w+)\)/.exec(m); return a ? { by: a[1], kind: a[2], all: m } : { by: 'nothing', kind: '', all: m.slice(0, 90) }; }
  };
  const free = async () => { if (v.p.seated) await v.getUp().catch(() => {}); if (v.held) { const h = v.id(v.held); v.button(0, false); if (v.held) { await v.press(0, 0.06); await v.until(() => !v.held, 1.2); } if (v.held) v.sys.interact.hand?.drop?.(); return h; } await v.letGo(); return null; };

  if (what !== 'parts') await v.step(`every loose thing of ${ROOM}`, async () => {
    const list = [...v.phys.props].filter((r) => r.body && r.node.parent && mine(r.node)).map((r) => [name(r.node), r]), todo = list.filter(([k]) => !old.done[`t:${k}`]); let n = 0;
    for (const [k, r] of todo) {
      if (v.used > (what === 'both' ? 34 : TOP)) break; const done = (is, why = '') => { old.done[`t:${k}`] = { is, why }; }; n++; const node = r.node; if (!r.body?.isValid?.() || !node.parent) { done('gone meanwhile'); continue; } if (r.mass > 25) { done('ok too heavy to lift'); continue; }
      await free(); if (v.sys.input.down('KeyC')) v.key('KeyC', false); const at = v.at(node).clone(), base = v.bottom(node), e0 = count(), no = await stand(node, 2); if (no) { done(no.kind === 'joint' || no.kind === 'prop' ? 'behind something' : 'cannot be reached', `${xy(at)} z ${fmt(at.y)}, ${no.by} ${no.kind}`); continue; }
      try { await v.aim(node, { duck: false }); } catch (e) { done('cannot be pointed at', e.message.replace(/^cannot point at [^:]*: /, '').slice(0, 90)); continue; }
      const prompt = v.prompt; await v.press(0, 0.07); await v.seconds(0.2); let held = v.held === node; if (!held && !v.held) { try { await v.aim(node, { duck: false }); } catch { /* it has moved */ } v.button(0, true); await v.seconds(0.35); held = v.held === node; if (!held) v.button(0, false); }
      if (!held) { const o = await free(); done(o ? 'another thing came along' : v.p.seated ? 'ok one sits on it' : prompt ? 'used, not taken' : 'does not come', o ?? prompt ?? ''); continue; }
      await v.seconds(0.35); const back = v.V(at.x, base, at.z); await v.look(back, 24); if (v.sys.input.down('Mouse0')) v.button(0, false); else await v.press(0, 0.07); await v.until(() => !v.held, 1.6); if (v.held) { await free(); done('cannot be put back', `prompt "${v.prompt}"`); continue; }
      await v.seconds(0.5); if (!r.body?.isValid?.()) { done('broke when put back'); continue; } const b = v.at(node), d = Math.hypot(b.x - at.x, b.z - at.z), dy = v.bottom(node) - base; if (count() > e0) { done('ERROR', errors.at(-1)?.message); continue; }
      if (d > 0.35 || Math.abs(dy) > 0.25) done('fell or went elsewhere', `${fmt(d)} m beside, ${fmt(dy)} m high`); else done('ok taken and put back');
    }
    await free(); save(); return `${n} of ${list.length} tried now, ${list.length - todo.length + n} in all`;
  }, { allow: /inside|fast|lost/ });

  if (what !== 'things') await v.step(`every part that moves in ${ROOM}`, async () => {
    const list = [...v.phys.list].filter((j) => j.node && mine(j.node) && !j.hs.driven).map((j) => [name(j.node), j]), todo = list.filter(([k]) => !old.done[`p:${k}`]); let n = 0;
    for (const [k, j] of todo) {
      if (v.used > TOP + 3) break; const done = (is, why = '') => { old.done[`p:${k}`] = { is, why }; }; n++; const node = j.node; if (!node.parent) { done('gone meanwhile'); continue; }
      await free(); const e0 = count(), no = await stand(node, 2); if (no) { done(no.kind === 'joint' || no.kind === 'prop' ? 'behind something' : 'cannot be reached', `${no.by} ${no.kind}`); continue; }
      try { await v.aim(node, { duck: false }); } catch (e) { done('cannot be pointed at', e.message.replace(/^cannot point at [^:]*: /, '').slice(0, 90)); continue; }
      const q0 = j.q, s0 = v.sounds.length, h0 = v.happened.length, prompt = v.prompt, way = () => Math.abs(j.q - q0) / (j.reach || 1); let far = 0, i = 0; await v.press(0, 0.07); await v.seconds(1.1, () => { if (i++ % 3 === 0) far = Math.max(far, way()); });
      if (v.held) { const o = await free(); done('a thing came into the hand instead', o); continue; } const heard = v.sounds.length - s0, told = v.happened.slice(h0).filter((e) => !/grab|drop|footstep/.test(e[0])).length; if (count() > e0) { done('ERROR', errors.at(-1)?.message); continue; }
      if (far < 0.02 && !heard && !told && !v.p.seated) { done(j.locked ? 'ok locked' : 'nothing happens', `${j.kind} ${prompt ? `"${prompt}"` : 'no prompt'}`); continue; }
      if (!prompt && far < 0.02) { done('something is heard, nothing moves, no prompt', j.kind); continue; }
      if (far > 0.05 && way() > 0.05) { try { await v.aim(node, { duck: false }); await v.press(0, 0.07); await v.seconds(1.4); } catch { /* it has gone where he cannot see it */ } }
      done('ok answers', '');
    }
    await free(); save(); return `${n} of ${list.length} tried now, ${list.length - todo.length + n} in all`;
  }, { allow: /inside|fast|lost/ });
  save(); table();
} };
