// One entry point for everything that is computed ahead of time. Runs in the worker, in Node, and on the main thread when there is no
// worker. A job is a small plain object, its result is a list of channels plus the loudness of the first one.
import { SR, lafMax, laEq } from './core.js';
import { once } from './mechanisms.js';
import { loop } from './loops.js';
import { impact, SIZES, TAUS } from './impact.js';
import { step } from './steps.js';
import { response } from './rooms.js';
import { roomTone } from './tone.js';
import { note, release, pedal, resonance, seconds } from './piano.js';

/** Sample rate of a piano string: low notes have nothing above 8 kHz, half the memory. */
export const pianoRate = (midi) => (midi < 52 ? 24000 : SR);

/** job.k: once {name, v} | loop {name} | impact {mat, s, t, v, take} | step {floor, v} | room {size, soft, open} | tone {size, soft, kind, seed} | note {midi, force} | release {midi} | pedal {down} | resonance {pitch}. Returns {ch, sr, laf}. */
export function render(job) {
  let ch, sr = SR, laf = null;
  switch (job.k) {
    case 'once': ch = [once(job.name, job.v)]; break;
    case 'loop': ch = [loop(job.name)]; laf = laEq(ch[0]); break;
    case 'impact': ch = [impact({ mat: job.mat, size: SIZES[job.s], tau: TAUS[job.t], seed: 1 + (job.v ?? 0), take: job.take ?? 0 })]; break;
    case 'step': ch = [step(job.floor, job.v)]; break;
    case 'room': ch = response(job.size, job.soft, { open: job.open, seed: job.seed ?? 1 }); laf = 0; break;
    case 'tone': sr = SR / 2; ch = [roomTone({ size: job.size, soft: job.soft, kind: job.kind, seed: job.seed ?? 1, sr })]; laf = laEq(ch[0], sr); break;
    case 'note': sr = pianoRate(job.midi); ch = [note(job.midi, job.force, { sr, len: seconds(job.midi) })]; laf = lafMax(ch[0], sr); break;
    case 'release': ch = [release(job.midi)]; break;
    case 'pedal': ch = [pedal(job.down)]; break;
    case 'resonance': sr = 24000; ch = [resonance(job.pitch, { sr })]; laf = lafMax(ch[0], sr); break;
    default: throw new Error('audio job ' + job.k);
  }
  return { ch, sr, laf: laf ?? lafMax(ch[0], sr) };
}
