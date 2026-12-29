// Cross-process semaphore on lock files, so many builders share this laptop politely.
// Taking a slot is one piece of work behind a gate (a folder: only one process can make it). Before that, two processes that found the same dead lock
// could both take the slot: the second one removed the new lock of the first. Test: node cook/lanes/D/tools_leftovers/slots_test.mjs
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dir = path.join(root, 'build', 'locks');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function alive(pid) {
  try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; }
}

/** Is the owner of this lock gone? Its process has ended, or the machine was started again since (the number may belong to somebody else now). */
function dead(f) {
  try {
    const o = JSON.parse(fs.readFileSync(f, 'utf8')); return !alive(o.pid) || Date.parse(o.at) < Date.now() - os.uptime() * 1000 - 60000;
  } catch (e) {
    if (e.code === 'ENOENT') return false;                       // given back in this moment: the next round finds it free
    try { return Date.now() - fs.statSync(f).mtimeMs > 30000; } catch { return false; }      // half written: wait before calling it broken
  }
}

/** Runs fn while no other process is inside. Everything in it is synchronous and takes milliseconds. Returns undefined when somebody else is in there. */
function alone(name, fn) {
  const gate = path.join(dir, `${name}.gate`);
  try { fs.mkdirSync(gate); } catch {
    // a process that was killed inside leaves the gate shut: after 20 s it is put aside, and only if it is still the same one
    try {
      const was = fs.statSync(gate); if (Date.now() - was.mtimeMs < 20000) return undefined;
      const aside = `${gate}.${process.pid}.${Date.now()}`; fs.renameSync(gate, aside); const got = fs.statSync(aside);
      // by the time of the last change: Windows gives a folder that is made again under the same name its old time of birth back
      if (Date.now() - got.mtimeMs < 20000) { try { fs.renameSync(aside, gate); } catch { fs.rmdirSync(aside); } } else fs.rmdirSync(aside);
    } catch {}
    return undefined;
  }
  try { return fn(); } finally { try { fs.rmdirSync(gate); } catch {} }
}

// The row (27 Dec): who waits keeps a file <name>.wait.<time it came>.<pid>.<x> and touches it at every look. Only as many of the oldest as there are free places may take one.
// Before, whoever looked in the right moment got it, and some waited 45 minutes while younger ones went in. A file that nobody touched for 10 s does not count
// (its process gets no time at the moment, or is gone), after 2 minutes it is taken away.
function row(name) {
  const list = [];
  for (const f of fs.readdirSync(dir)) if (f.startsWith(`${name}.wait.`)) {
    let age; try { age = Date.now() - fs.statSync(path.join(dir, f)).mtimeMs; } catch { continue; }
    if (age > 120000) { try { fs.unlinkSync(path.join(dir, f)); } catch {} } else if (age < 10000) list.push(f);
  }
  return list.sort();
}

export async function acquire(name, slots, label = '') {
  fs.mkdirSync(dir, { recursive: true });
  const t0 = Date.now(), mine = `${process.pid}.${t0.toString(36)}.${Math.random().toString(36).slice(2)}`;
  const ticket = `${name}.wait.${String(t0).padStart(15, '0')}.${process.pid}.${Math.random().toString(36).slice(2, 7)}`, mark = path.join(dir, ticket);
  const drop = () => { try { fs.unlinkSync(mark); } catch {} }; process.on('exit', drop);
  let told = 0;
  for (;;) {
    try { fs.writeFileSync(mark, label.slice(0, 200)); } catch {}
    const f = alone(name, () => {
      let free = 0; for (let i = 0; i < slots; i++) { const l = path.join(dir, `${name}.${i}.lock`); if (!fs.existsSync(l) || dead(l)) free++; }
      if (!free) return null; const at = row(name).indexOf(ticket); if (at >= free) return null;
      for (let i = 0; i < slots; i++) {
        const f = path.join(dir, `${name}.${i}.lock`);
        for (let round = 0; round < 2; round++) {
          try { fs.writeFileSync(f, JSON.stringify({ pid: process.pid, label, at: new Date().toISOString(), mine }), { flag: 'wx' }); return f; } catch { /* taken */ }
          if (round || !dead(f)) break; try { fs.unlinkSync(f); } catch { break; }
        }
      }
      return null;
    });
    if (f) {
      drop();
      // gives back its own lock only, whatever happened to the file in the meantime
      const release = () => { try { if (JSON.parse(fs.readFileSync(f, 'utf8')).mine === mine) fs.unlinkSync(f); } catch {} };
      process.on('exit', release);
      for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(s, () => { release(); process.exit(1); });
      return { release, waited: (Date.now() - t0) / 1000 };
    }
    if (Date.now() - t0 > told + 60000) { told = Date.now() - t0; console.error(`[${name}] waiting for a free slot, ${Math.round(told / 1000)} s`); }
    await sleep(f === undefined ? 20 + Math.random() * 60 : 700 + Math.random() * 600);          // undefined: somebody was at the gate, ask again at once
  }
}

export const ROOT = root;
