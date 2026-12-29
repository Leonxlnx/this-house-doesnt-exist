// One-shot sounds of mechanisms, written as scores: which part is struck when, how hard, and what scrapes between.
// A part is a small set of modes [Hz], their decay [s] and the noise of its contact. `once(name, variant)` renders one.
import { SR, rng, hash, ring, burst, band, bp, hp, white, pink, env, ad, ahr, add, finish, buf, pick, jitter, sweep, drift } from './core.js';
import { impact } from './impact.js';
import { strike, scrape, bubble, creak, tones } from './parts.js';
import { HANDLING } from './handling.js';
import { GLASS } from './glass.js';
import { BODY } from './body.js';
import { LIVING } from './living.js';
export { bubble, creak, tones };
/** Scores: hits [time, part, level, contact time], scrapes [time, length, low, high, level, grains per second]. */
export const SCORES = {
  // doors
  latch_door:       { len: 0.4, hits: [[0.004, 'door', 0.5, 0.0016], [0.01, 'tongue', 0.55, 0.0003], [0.034, 'strike', 1, 0.0002], [0.036, 'frame', 0.7, 0.0009], [0.05, 'tongue', 0.35, 0.0003]], scr: [[0.008, 0.03, 1500, 8000, 0.25, 200]] },
  unlatch_door:     { len: 0.3, hits: [[0.004, 'tongue', 0.6, 0.0003], [0.03, 'strike', 0.45, 0.0003], [0.034, 'frame', 0.3, 0.001]], scr: [[0.002, 0.035, 1800, 8000, 0.3, 180]] },
  door_slam:        { len: 0.7, hits: [[0.002, 'door', 1, 0.0009], [0.002, 'frame', 0.9, 0.0006], [0.004, 'strike', 0.5, 0.0002], [0.012, 'thud', 0.9, 0.003], [0.06, 'strike', 0.2, 0.0003], [0.09, 'door', 0.16, 0.0014]] },
  latch_door_heavy: { len: 0.55, hits: [[0.004, 'heavy', 0.8, 0.002], [0.012, 'tongue', 0.5, 0.0004], [0.042, 'strike', 0.9, 0.0002], [0.044, 'heavy', 0.6, 0.0014], [0.047, 'gasket', 0.5, 0.004]], scr: [[0.01, 0.035, 1200, 7000, 0.25, 180]] },
  unlatch_door_heavy: { len: 0.4, hits: [[0.004, 'tongue', 0.7, 0.0003], [0.038, 'strike', 0.6, 0.0003], [0.05, 'gasket', 0.45, 0.004], [0.052, 'heavy', 0.25, 0.002]], scr: [[0.003, 0.04, 1500, 7000, 0.3, 170]] },
  door_slam_heavy:  { len: 0.9, hits: [[0.002, 'heavy', 1, 0.001], [0.003, 'thud', 1.2, 0.003], [0.004, 'frame', 0.8, 0.0006], [0.006, 'strike', 0.4, 0.0002], [0.08, 'strike', 0.15, 0.0003]] },
  door_rattle:      { len: 0.5, hits: [[0, 'tongue', 0.6, 0.0003], [0.012, 'strike', 0.5, 0.0003], [0.014, 'door', 0.5, 0.0014], [0.11, 'strike', 0.55, 0.0003], [0.112, 'door', 0.45, 0.0014], [0.21, 'tongue', 0.4, 0.0003], [0.215, 'door', 0.35, 0.0016]] },
  door_locked:      { len: 0.3, hits: [[0, 'tongue', 0.8, 0.0003], [0.006, 'frame', 0.6, 0.0009], [0.07, 'tongue', 0.4, 0.0004]] },
  latch_slider:     { len: 0.4, hits: [[0.002, 'steel', 0.8, 0.0004], [0.006, 'glass', 0.55, 0.0016], [0.03, 'strike', 0.6, 0.0003], [0.004, 'gasket', 0.5, 0.004]] },
  unlatch_slider:   { len: 0.3, hits: [[0.002, 'steel', 0.7, 0.0004], [0.022, 'tongue', 0.5, 0.0003], [0.03, 'gasket', 0.4, 0.004]] },
  lever_down:       { len: 0.16, hits: [[0.03, 'tongue', 0.35, 0.0007]], scr: [[0, 0.09, 900, 5000, 0.35, 140]] },
  lever_up:         { len: 0.2, hits: [[0.045, 'tongue', 0.8, 0.0005], [0.05, 'spring', 0.22, 0.0004], [0.062, 'tongue', 0.3, 0.0005]], scr: [[0, 0.05, 900, 5000, 0.2, 140]] },
  deadbolt:         { len: 0.35, hits: [[0.02, 'pin', 0.3, 0.0003], [0.09, 'strike', 0.9, 0.0003], [0.092, 'frame', 0.7, 0.0008], [0.094, 'heavy', 0.3, 0.0015]], scr: [[0.02, 0.07, 900, 6000, 0.4, 160]] },
  key_out:          { len: 0.45, hits: [[0.17, 'key', 0.5, 0.0002], [0.19, 'key', 0.3, 0.0002]], scr: [[0, 0.16, 2500, 11000, 0.55, 90]], pins: [0.01, 5, 0.026] },
  key_in:           { len: 0.5, hits: [[0, 'key', 0.45, 0.0002], [0.2, 'strike', 0.55, 0.0003], [0.205, 'frame', 0.2, 0.001]], scr: [[0.02, 0.17, 2500, 11000, 0.55, 90]], pins: [0.035, 5, 0.03] },
  key_turn:         { len: 0.5, hits: [[0.03, 'pin', 0.6, 0.0003], [0.2, 'tongue', 0.8, 0.0004], [0.21, 'strike', 0.8, 0.0003], [0.213, 'frame', 0.5, 0.001]], scr: [[0.03, 0.18, 1200, 7000, 0.35, 120]] },
  // cupboards, drawers, lids
  cabinet_close:    { len: 0.22, hits: [[0.002, 'bumper', 0.8, 0.0022], [0.004, 'cabinet', 0.6, 0.0016], [0.04, 'steel', 0.05, 0.0006]] },
  cabinet_open:     { len: 0.16, hits: [[0, 'bumper', 0.35, 0.002], [0.012, 'steel', 0.12, 0.0006]], scr: [[0, 0.08, 500, 3500, 0.18, 90]] },
  drawer_close:     { len: 0.25, hits: [[0.002, 'bumper', 0.7, 0.0025], [0.004, 'drawer', 0.75, 0.0018], [0.02, 'steel', 0.08, 0.0006]] },
  drawer_open:      { len: 0.2, hits: [[0, 'steel', 0.16, 0.0006], [0.01, 'drawer', 0.3, 0.002]], scr: [[0, 0.1, 500, 4000, 0.2, 100]] },
  drawer_knock:     { len: 0.3, hits: [[0.002, 'drawer', 1, 0.0009], [0.004, 'cabinet', 0.6, 0.0009], [0.05, 'drawer', 0.2, 0.0014]] },
  lid_close:        { len: 0.22, hits: [[0.002, 'plastic', 0.6, 0.0008], [0.002, 'shell', 0.8, 0.001], [0.05, 'shell', 0.25, 0.001]] },
  lid_open:         { len: 0.14, hits: [[0, 'plastic', 0.5, 0.0009], [0.02, 'shell', 0.25, 0.0014]] },
  sash_close:       { len: 0.4, hits: [[0.002, 'frame', 0.9, 0.0012], [0.003, 'glass', 0.6, 0.002], [0.004, 'cabinet', 0.5, 0.0016], [0.035, 'glass', 0.2, 0.002]] },
  sash_open:        { len: 0.25, hits: [[0, 'frame', 0.4, 0.0014], [0.02, 'glass', 0.22, 0.002]], scr: [[0, 0.12, 300, 3000, 0.35, 70]] },
  // kitchen appliances
  fridge_close:     { len: 0.5, hits: [[0.003, 'gasket', 1, 0.005], [0.006, 'shell', 0.25, 0.003], [0.02, 'thud', 0.6, 0.005], [0.035, 'glass', 0.14, 0.0008], [0.06, 'glass', 0.08, 0.0008]] },
  fridge_open:      { len: 0.4, hits: [[0.05, 'gasket', 0.8, 0.005], [0.06, 'shell', 0.2, 0.003], [0.075, 'glass', 0.1, 0.0008]], scr: [[0, 0.09, 250, 2600, 0.55, 60]] },
  oven_close:       { len: 0.8, hits: [[0.002, 'sheet', 0.8, 0.0014], [0.003, 'thud', 0.8, 0.004], [0.006, 'gasket', 0.5, 0.004], [0.03, 'steel', 0.12, 0.0005], [0.055, 'sheet', 0.2, 0.0014]] },
  oven_open:        { len: 0.6, hits: [[0, 'sheet', 0.35, 0.002], [0.03, 'spring', 0.3, 0.0008], [0.05, 'steel', 0.12, 0.0006]], scr: [[0, 0.2, 300, 2500, 0.3, 40]] },
  latch_appliance:  { len: 0.4, hits: [[0.002, 'plastic', 0.8, 0.0006], [0.003, 'sheet', 0.4, 0.0014], [0.018, 'steel', 0.4, 0.0004], [0.02, 'shell', 0.7, 0.0012]] },
  unlatch_appliance: { len: 0.35, hits: [[0, 'plastic', 0.7, 0.0006], [0.03, 'steel', 0.5, 0.0004], [0.034, 'shell', 0.6, 0.0014], [0.05, 'sheet', 0.2, 0.0016]] },
  toaster_down:     { len: 0.55, hits: [[0.12, 'steel', 0.8, 0.0004], [0.121, 'shell', 0.8, 0.0009], [0.13, 'spring', 0.3, 0.0005], [0.16, 'sheet', 0.14, 0.0008]], scr: [[0, 0.12, 700, 5000, 0.35, 110]] },
  toaster_pop:      { len: 0.8, hits: [[0.002, 'snap', 0.5, 0.0002], [0.006, 'spring', 0.8, 0.0004], [0.055, 'steel', 1, 0.0004], [0.056, 'sheet', 0.6, 0.0008], [0.1, 'spring', 0.35, 0.0004], [0.16, 'steel', 0.25, 0.0005], [0.21, 'sheet', 0.1, 0.0008]] },
  microwave_open:   { len: 0.4, hits: [[0, 'plastic', 0.8, 0.0006], [0.012, 'snap', 0.4, 0.0002], [0.04, 'shell', 0.6, 0.0012], [0.045, 'spring', 0.15, 0.0005]] },
  microwave_close:  { len: 0.4, hits: [[0.002, 'shell', 1, 0.0011], [0.004, 'sheet', 0.4, 0.0012], [0.012, 'plastic', 0.7, 0.0005], [0.02, 'snap', 0.35, 0.0002]] },
  relay:            { len: 0.1, hits: [[0.001, 'snap', 0.6, 0.0002], [0.002, 'shell', 0.7, 0.0009], [0.006, 'wallbox', 0.3, 0.0012]] },
  metal_tick:       { len: 0.15, hits: [[0.001, 'steel', 0.5, 0.00025], [0.0012, 'sheet', 0.22, 0.0006]] },
  lid_rattle:       { len: 0.4, hits: [[0.002, 'strike', 0.7, 0.0003], [0.046, 'strike', 0.5, 0.0003], [0.081, 'strike', 0.36, 0.0003], [0.108, 'strike', 0.25, 0.0004], [0.128, 'strike', 0.17, 0.0004]] },
  spray_undock:     { len: 0.25, hits: [[0.002, 'plastic', 0.6, 0.0006], [0.012, 'snap', 0.25, 0.0002]], scr: [[0.01, 0.14, 900, 6000, 0.35, 80]] },
  spray_dock:       { len: 0.2, hits: [[0.002, 'plastic', 0.9, 0.0005], [0.003, 'steel', 0.5, 0.0005], [0.014, 'snap', 0.3, 0.0002]] },
  strainer:         { len: 0.25, hits: [[0.002, 'steel', 0.7, 0.0005], [0.004, 'bumper', 0.4, 0.0015], [0.03, 'sheet', 0.35, 0.0009]] },
  disposal_start:   { len: 0.45, hits: [[0.001, 'snap', 0.5, 0.0002], [0.02, 'shell', 1, 0.0014], [0.024, 'thud', 0.9, 0.004], [0.06, 'steel', 0.3, 0.0006]] },
  trash_drop:       { len: 0.4, hits: [[0.002, 'shell', 0.8, 0.002], [0.004, 'bumper', 0.6, 0.003], [0.09, 'shell', 0.25, 0.002]], scr: [[0, 0.18, 1800, 9000, 0.25, 45]] },
  // controls
  switch_flip:      { len: 0.12, hits: [[0.002, 'snap', 0.55, 0.00015], [0.0035, 'plastic', 1, 0.00025], [0.004, 'wallbox', 0.55, 0.0006], [0.0125, 'snap', 0.25, 0.0002]] },
  lamp_switch:      { len: 0.12, hits: [[0.002, 'snap', 0.8, 0.00015], [0.003, 'plastic', 0.7, 0.0003], [0.016, 'pin', 0.4, 0.0002]] },
  button_down:      { len: 0.07, hits: [[0.002, 'plastic', 0.6, 0.0005], [0.004, 'snap', 0.35, 0.0002]] },
  button_up:        { len: 0.06, hits: [[0.001, 'plastic', 0.4, 0.0004], [0.002, 'snap', 0.22, 0.0002]] },
  remote_button:    { len: 0.06, hits: [[0.002, 'plastic', 0.4, 0.0009], [0.006, 'bumper', 0.6, 0.0016]] },
  knob_tick:        { len: 0.06, hits: [[0.001, 'pin', 0.4, 0.0003], [0.0015, 'plastic', 0.4, 0.0006]] },
  knob_click:       { len: 0.09, hits: [[0.001, 'steel', 0.45, 0.0003], [0.0015, 'snap', 0.7, 0.0002], [0.003, 'shell', 0.4, 0.0009]] },
  mouse_click:      { len: 0.05, hits: [[0.001, 'snap', 0.7, 0.00015], [0.0015, 'plastic', 0.6, 0.0003]] },
  key_press:        { len: 0.12, hits: [[0.002, 'plastic', 0.8, 0.0005], [0.004, 'shell', 0.35, 0.001], [0.068, 'plastic', 0.32, 0.0005]] },
  doorbell_press:   { len: 0.12, hits: [[0.002, 'plastic', 0.7, 0.0005], [0.004, 'snap', 0.4, 0.0002], [0.006, 'wallbox', 0.4, 0.001]] },
  pull_chain:       { len: 0.3, hits: [[0.05, 'snap', 0.8, 0.0002], [0.052, 'steel', 0.4, 0.0004], [0.12, 'pin', 0.4, 0.0002], [0.15, 'pin', 0.25, 0.0002]], scr: [[0, 0.05, 3000, 12000, 0.2, 200]] },
  button_big:       { len: 0.15, hits: [[0.002, 'plastic', 0.8, 0.0006], [0.004, 'shell', 0.7, 0.001], [0.012, 'snap', 0.35, 0.0002], [0.09, 'plastic', 0.3, 0.0006]] },
  // garage and car
  garage_start:     { len: 0.9, hits: [[0, 'snap', 0.7, 0.0003], [0.03, 'steel', 0.7, 0.0006], [0.04, 'sheet', 0.9, 0.0016], [0.09, 'spring', 0.5, 0.0006], [0.13, 'sheet', 0.5, 0.0016], [0.22, 'steel', 0.3, 0.0006], [0.05, 'thud', 0.7, 0.004]] },
  garage_stop:      { len: 1.1, hits: [[0.002, 'sheet', 1, 0.0016], [0.004, 'thud', 1, 0.004], [0.05, 'steel', 0.5, 0.0006], [0.09, 'sheet', 0.45, 0.0014], [0.16, 'spring', 0.35, 0.0006], [0.24, 'sheet', 0.18, 0.0014]] },
  garage_release:   { len: 0.4, hits: [[0.05, 'steel', 1, 0.0004], [0.055, 'spring', 0.6, 0.0004], [0.1, 'steel', 0.4, 0.0005]], scr: [[0, 0.05, 1500, 8000, 0.3, 140]] },
  garage_hit:       { len: 1, hits: [[0.002, 'sheet', 1, 0.0011], [0.003, 'thud', 1, 0.003], [0.04, 'steel', 0.35, 0.0005], [0.11, 'sheet', 0.35, 0.0013], [0.19, 'spring', 0.25, 0.0006]] },
  car_door_open:    { len: 0.5, hits: [[0.004, 'steel', 0.8, 0.0006], [0.012, 'tongue', 0.6, 0.0004], [0.04, 'thud', 0.5, 0.005], [0.045, 'sheet', 0.18, 0.003]], scr: [[0.02, 0.12, 300, 2500, 0.25, 60]] },
  car_door_close:   { len: 0.7, hits: [[0.002, 'thud', 1.3, 0.004], [0.003, 'sheet', 0.35, 0.0032], [0.008, 'gasket', 0.9, 0.005], [0.014, 'steel', 0.4, 0.0006], [0.026, 'tongue', 0.35, 0.0004], [0.05, 'glass', 0.1, 0.002]] },
  car_locks:        { len: 0.35, hits: [[0.002, 'steel', 0.6, 0.0007], [0.004, 'shell', 0.8, 0.0011], [0.05, 'shell', 0.55, 0.0011], [0.052, 'steel', 0.4, 0.0007]] },
  // small things
  mailbox_close:    { len: 0.7, hits: [[0.002, 'sheet', 1, 0.0007], [0.004, 'steel', 0.6, 0.0004], [0.05, 'sheet', 0.3, 0.0008]] },
  gate_latch:       { len: 0.5, hits: [[0.002, 'steel', 1, 0.0004], [0.006, 'frame', 0.6, 0.001], [0.03, 'steel', 0.6, 0.0004], [0.09, 'steel', 0.25, 0.0005]] },
  needle_drop:      { len: 0.35, hits: [[0.002, 'thud', 0.9, 0.005], [0.004, 'wallbox', 0.35, 0.0015], [0.06, 'pin', 0.12, 0.0003]] },
  plug_pop:         { len: 0.2, hits: [[0.002, 'bumper', 0.8, 0.0016], [0.004, 'steel', 0.15, 0.0008]] },
  coin_slot:        { len: 0.9, hits: [[0, 'key', 0.6, 0.0002], [0.07, 'steel', 0.4, 0.0003], [0.16, 'key', 0.5, 0.0002], [0.27, 'sheet', 0.3, 0.0005], [0.31, 'key', 0.6, 0.0002], [0.4, 'snap', 0.4, 0.0002]] },
  valve_click:      { len: 0.12, hits: [[0.001, 'steel', 0.6, 0.0004], [0.002, 'shell', 0.4, 0.001]] },
  ball_click:       { len: 0.09, hits: [[0.001, 'ball', 1, 0.00016]] },
  pocket_drop:      { len: 0.6, hits: [[0.002, 'thud', 0.8, 0.004], [0.004, 'cabinet', 0.6, 0.0014], [0.12, 'ball', 0.2, 0.0002], [0.2, 'cabinet', 0.3, 0.0014]] },
};

function score(name, r) {
  const s = SCORES[name], out = buf(s.len + 0.15), k = jitter(r, 0.08);
  for (const [t, part, g, tau] of s.hits) strike(out, r, part, t * k + 0.0006 * r(), g * jitter(r, 0.18), tau * jitter(r, 0.1));
  for (const [t, d, lo, hi, g, rough] of s.scr ?? []) scrape(out, r, t * k, d * k, lo, hi, g, rough);
  if (s.pins) for (let i = 0; i < s.pins[1]; i++) strike(out, r, 'pin', s.pins[0] + i * s.pins[2] * jitter(r, 0.2), 0.45 * jitter(r, 0.4), 0.0003);
  return finish(out, { hpf: 35, fadeIn: 0.0004 });
}

const SPECIAL = {
  drip(r) { const o = buf(0.3); strike(o, r, 'pin', 0.002, 0.06, 0.0006); bubble(o, r, 0.012, pick(r, 0.0016, 0.0026), 1, 0.14); if (r() > 0.5) bubble(o, r, pick(r, 0.03, 0.06), pick(r, 0.0011, 0.0017), 0.35, 0.1); return finish(o); },
  drip_hard(r) { const o = buf(0.35); ring(o, [310, 520, 870, 1480, 2300].map((f, i) => ({ f: f * jitter(r, 0.05), t60: 0.09 / (1 + i * 0.3), a: 0.5 / (1 + i * 0.3) })), { at: 0.001, tau: 0.0007 }); add(o, burst(r, { lo: 1500, hi: 9000, t60: 0.012, g: 0.7 }), 0.001); bubble(o, r, 0.006, 0.0012, 0.25); return finish(o); },
  splash(r) { const o = buf(0.9); add(o, env(band(white(SR * 0.6, r), 500, 9000), ad(0.012, 0.35)), 0, 1); for (let i = 0; i < 60; i++) bubble(o, r, 0.02 + r() ** 2 * 0.5, pick(r, 0.0012, 0.006), 0.25 * r(), 0.08); return finish(o); },
  spark(r) { const o = buf(0.06); for (let i = 0; i < 3; i++) add(o, burst(r, { lo: 2200, hi: 16000, a: 0.00005, t60: 0.0035, g: [1, 0.45, 0.2][i] }), 0.0006 + i * 0.0011 * jitter(r, 0.3)); strike(o, r, 'steel', 0.0008, 0.12, 0.0003); return finish(o, { fadeIn: 0.0002 }); },
  igniter_burst(r) { const o = buf(1.1); for (let t = 0.01; t < 0.9; t += 0.235) add(o, SPECIAL.spark(r), t, jitter(r, 0.1)); return finish(o); },
  fire_crackle(r) { const o = buf(0.25), k = 1 + ((r() * 3) | 0); for (let i = 0; i < k; i++) { const t = 0.001 + i * pick(r, 0.012, 0.05); add(o, burst(r, { lo: 900 + 1200 * r(), hi: 9000, a: 0.00008, t60: 0.004 + 0.01 * r(), g: 0.5 + 0.5 * r() }), t); ring(o, [{ f: pick(r, 420, 900), t60: 0.018, a: 0.5 }, { f: pick(r, 1200, 2400), t60: 0.01, a: 0.3 }], { at: t, tau: 0.0002 }); } return finish(o, { fadeIn: 0.0002 }); },
  gas_ignite(r) { const o = buf(1.1), n = SR; add(o, sweep(pink(n, r), 'lp', (t) => 180 + 1500 * Math.exp(-t * 9), 0.9), 0); env(o, (t) => ad(0.035, 0.55)(t)); const w = buf(0.4); let p = 0; for (let i = 0; i < w.length; i++) { const t = i / SR; p += (6.2832 * (88 - 60 * t)) / SR; w[i] = Math.sin(p) * ad(0.03, 0.22)(t); } add(o, w, 0.01, 0.35); return finish(o, { hpf: 40, fadeIn: 0.004, fadeOut: 0.1 }); },
  gas_off(r) { const o = buf(0.35); add(o, env(band(white(SR * 0.2, r), 150, 1800), ad(0.004, 0.12)), 0.004, 0.8); strike(o, r, 'steel', 0.001, 0.2, 0.0006); return finish(o, { hpf: 50 }); },
  gas_whoosh(r) { const o = buf(0.8); add(o, env(sweep(pink(Math.round(SR * 0.75), r), 'lp', (t) => 160 + 900 * Math.exp(-t * 7), 0.8), ad(0.05, 0.5))); return finish(o, { hpf: 40, fadeIn: 0.004 }); },
  electric_arc(r) { const o = buf(0.4); for (let t = 0.002; t < 0.28; t += jitter(r, 0.06) / 120) add(o, burst(r, { lo: 1500, hi: 15000, a: 0.00006, t60: 0.0035, g: 0.35 + 0.65 * r() }), t); return finish(o, { hpf: 200 }); },   // twice per cycle of the mains
  popcorn_pop(r) { const o = buf(0.15); ring(o, [[480, 0.02, 1], [910, 0.014, 0.6], [1720, 0.009, 0.35]].map(([f, t60, a]) => ({ f: f * jitter(r, 0.2), t60, a })), { at: 0.001, tau: 0.0004 }); add(o, burst(r, { lo: 400, hi: 5500, a: 0.0002, t60: 0.014, g: 0.8 }), 0.001); return finish(o); },
  disposal_grind(r) { const o = buf(1); for (let t = 0.004; t < 0.8; t += 0.004 + 0.024 * r()) { const g = (0.2 + 0.8 * r() ** 2) * (1 - 0.7 * t); add(o, burst(r, { lo: 350 + 500 * r(), hi: 7000, a: 0.0002, t60: 0.012, g }), t); if (r() < 0.25) strike(o, r, 'shell', t, 0.7 * g, 0.0008); } return finish(o); },
  disposal_stop(r) { const n = SR, o = buf(1), x = sweep(white(n, r), 'bp', (t) => 2600 * Math.exp(-t * 3) + 130, 0.8); let p = 0; for (let i = 0; i < n; i++) { const t = i / SR; p += (6.2832 * 232 * Math.exp(-t * 2.4)) / SR; x[i] = (x[i] + 0.35 * Math.sin(p) + 0.18 * Math.sin(2 * p)) * Math.exp(-t * 4.5); } strike(o, r, 'snap', 0.001, 0.3, 0.0002); add(o, x, 0.002); return finish(o, { hpf: 50, fadeOut: 0.1 }); },
  water_spill(r) { const o = buf(1.3), d = drift(r, 22, 2); add(o, env(band(white(Math.round(SR * 1.1), r), 450, 9000), (t) => ahr(0.06, 0.35, 0.6)(t) * (0.35 + 0.65 * d(t))), 0, 1); for (let i = 0; i < 90; i++) bubble(o, r, 0.04 + r() * 0.8, pick(r, 0.001, 0.0045), 0.3 * r(), 0.08); return finish(o, { fadeIn: 0.004 }); },
  match(r) {
    const o = buf(1.5), d = drift(r, 90, 2); add(o, env(band(white(SR * 0.2, r), 1800, 12000), (t) => ahr(0.02, 0.1, 0.06)(t) * (0.4 + d(t))), 0);
    add(o, env(sweep(white(Math.round(SR * 1.2), r), 'bp', (t) => 3800 * Math.exp(-t * 2) + 900, 0.6), (t) => ad(0.03, 0.7)(t) * (0.6 + 0.6 * d(t * 0.4))), 0.15, 1.5); return finish(o, { fadeIn: 0.003, fadeOut: 0.12 });
  },
  candle_out(r) { const n = Math.round(SR * 0.45), x = pink(n, r); sweep(x, 'bp', (t) => 900 + 700 * Math.sin(7 * t), 0.5); env(x, ahr(0.05, 0.12, 0.25)); return finish(x, { fadeIn: 0.01, fadeOut: 0.05 }); },
  doorbell_chime(r) {   // two metal bars, struck by a plunger on press and on release
    const o = buf(3.4); for (const [at, f, g] of [[0.01, 659.3, 1], [0.62, 523.3, 0.95]]) { ring(o, [[1, 2.6, 1], [2.756, 0.9, 0.28], [5.404, 0.35, 0.12], [1.003, 2.2, 0.35]].map(([k, t60, a]) => ({ f: f * k, t60, a })), { at, tau: 0.0009, g }); strike(o, r, 'shell', at, 0.12, 0.0012); } return finish(o, { fadeOut: 0.2 });
  },
  beep() { return tones([[0, 0.09, 2048, 1]], 0.0025); },
  beep_ok() { return tones([[0, 0.1, 1568, 0.8], [0.12, 0.16, 2093, 0.8]], 0.004); },
  beep_done() { return tones([[0, 0.45, 2048, 1], [0.9, 0.45, 2048, 1], [1.8, 0.45, 2048, 1]], 0.004); },
  oven_ready() { return tones([[0, 0.22, 1047, 0.8], [0.26, 0.22, 1319, 0.8], [0.52, 0.4, 1568, 0.8]], 0.006, 0.25); },
  washer_done() { return tones([[0, 0.16, 1319, 0.7], [0.2, 0.16, 1175, 0.7], [0.4, 0.16, 1047, 0.7], [0.6, 0.32, 1568, 0.7]], 0.006, 0.3); },
  car_unlock(r) { const o = buf(0.75); add(o, tones([[0, 0.045, 2750, 0.9], [0.11, 0.045, 2750, 0.9]], 0.002), 0.05, 0.5); add(o, score('car_locks', r), 0, 0.8); return finish(o); },
  car_lock(r) { const o = buf(0.6); add(o, tones([[0, 0.06, 2600, 0.9]], 0.002), 0.06, 0.5); add(o, score('car_locks', r), 0, 0.9); return finish(o); },
  keys_jingle(r) { const o = buf(1); let t = 0.005; while (t < 0.6) { strike(o, r, 'key', t, (0.3 + 0.7 * r()) * (t < 0.35 ? 1 : 0.5), 0.0002); t += pick(r, 0.012, 0.075); } return finish(o); },
  keys_drop(r) { const o = buf(0.7); for (const [t, g] of [[0.002, 1], [0.014, 0.7], [0.03, 0.8], [0.055, 0.5], [0.09, 0.35], [0.12, 0.2]]) strike(o, r, 'key', t * jitter(r, 0.2), g, 0.00016); strike(o, r, 'frame', 0.002, 0.5, 0.0009); return finish(o); },
  page_turn(r) { const o = buf(0.75), d = drift(r, 45, 1), n = Math.round(SR * 0.6); add(o, env(sweep(white(n, r), 'bp', (t) => 1800 + 4200 * Math.sin(Math.min(1, t / 0.5) * 3.14), 0.7), (t) => ahr(0.12, 0.15, 0.3)(t) * (0.25 + d(t) ** 2 * 1.5))); for (let i = 0; i < 14; i++) add(o, burst(r, { lo: 1500, hi: 9000, t60: 0.006, g: 0.5 * r() }), 0.05 + r() * 0.5); return finish(o, { fadeIn: 0.004 }); },
  book_close(r) { const o = buf(0.4); add(o, impact({ mat: 'paper', size: 0.12, tau: 0.0018, seed: 3 }), 0.004, 0.9); add(o, impact({ mat: 'cardboard', size: 0.12, tau: 0.0018, seed: 5 }), 0.004, 0.8); add(o, env(band(white(SR * 0.12, r), 200, 2500), ad(0.02, 0.08)), 0, 0.3); return finish(o); },
  cloth(r) { const n = Math.round(SR * 0.7), d = drift(r, 28, 1), x = band(pink(n, r), 350, 6500); env(x, (t) => ahr(0.1, 0.3, 0.3)(t) * (0.15 + 1.4 * d(t) ** 2)); return finish(x, { fadeIn: 0.01, fadeOut: 0.05 }); },
  cushion(r) { const o = buf(0.7); add(o, env(band(pink(SR * 0.6, r), 90, 1800), (t) => ad(0.05, 0.4)(t))); strike(o, r, 'thud', 0.02, 0.8, 0.007); add(o, SPECIAL.cloth(r), 0.02, 0.25); return finish(o, { fadeIn: 0.006 }); },
  bed_creak(r) { const o = buf(0.9); creak(o, r, 0.05, 0.6, 210, 0.7); add(o, SPECIAL.cushion(r), 0, 0.6); return finish(o); },
  wood_creak(r) { const o = buf(0.7); creak(o, r, 0.02, pick(r, 0.25, 0.5), pick(r, 160, 320), 1); return finish(o); },
  chop(r) { const o = buf(0.3); add(o, impact({ mat: 'wood', size: 0.17, tau: 0.0006, seed: 11 }), 0.003, 1); strike(o, r, 'steel', 0.003, 0.25, 0.0003); add(o, burst(r, { lo: 900, hi: 6000, a: 0.002, t60: 0.02, g: 0.35 }), 0); return finish(o); },
  slice(r) { const o = buf(0.4); scrape(o, r, 0, 0.2, 900, 6500, 0.7, 60); strike(o, r, 'cabinet', 0.2, 0.35, 0.0012); return finish(o, { fadeIn: 0.004 }); },
  egg_crack(r) { const o = buf(0.35); for (let i = 0; i < 9; i++) add(o, burst(r, { lo: 1300, hi: 9000, a: 0.0002, t60: 0.006, g: i ? 0.5 * r() : 1 }), i ? 0.004 + r() * 0.06 : 0.002); ring(o, [{ f: 640, t60: 0.02, a: 0.6 }, { f: 1120, t60: 0.012, a: 0.4 }], { at: 0.002, tau: 0.0004 }); add(o, env(band(white(SR * 0.15, r), 300, 2500), ad(0.03, 0.09)), 0.11, 0.25); return finish(o); },
  can_open(r) { const o = buf(0.9); strike(o, r, 'snap', 0.004, 1, 0.0002); strike(o, r, 'sheet', 0.005, 0.25, 0.0006); add(o, env(hp(white(SR * 0.5, r), 2500), ad(0.004, 0.25)), 0.006, 0.7); strike(o, r, 'steel', 0.12, 0.25, 0.0004); add(o, env(band(white(SR * 0.6, r), 5000, 14000), ad(0.05, 0.6)), 0.1, 0.12); return finish(o); },
  bottle_cap(r) { const o = buf(0.6); strike(o, r, 'key', 0.004, 0.5, 0.0002); add(o, env(hp(white(SR * 0.25, r), 1800), ad(0.002, 0.09)), 0.004, 0.9); for (const t of [0.22, 0.31, 0.37, 0.41]) strike(o, r, 'key', t * jitter(r, 0.05), 0.3, 0.0002); return finish(o); },
  cork_pop(r) { const o = buf(0.35); ring(o, [{ f: 430, t60: 0.055, a: 1 }, { f: 1290, t60: 0.02, a: 0.35 }, { f: 2150, t60: 0.012, a: 0.15 }], { at: 0.004, tau: 0.0006 }); add(o, burst(r, { lo: 300, hi: 5000, t60: 0.02, g: 0.6 }), 0.003); return finish(o); },
  ice_drop(r) { const o = buf(0.6); add(o, impact({ mat: 'glass', size: 0.045, tau: 0.0004, seed: 2 }), 0.003); add(o, impact({ mat: 'glass', size: 0.045, tau: 0.0004, seed: 2 }), 0.06, 0.45); add(o, burst(r, { lo: 2500, hi: 9000, t60: 0.008, g: 0.4 }), 0.003); return finish(o); },
  zip(r) { const o = buf(0.7), T = 0.45; for (let t = 0, i = 0; t < T; i++) { add(o, burst(r, { lo: 1400 + 1800 * (t / T), hi: 9500, a: 0.0002, t60: 0.004, g: 0.6 + 0.4 * r() }), t); t += 0.0085 - 0.004 * Math.sin((3.14 * t) / T); } return finish(o); },
  glug(r) { const o = buf(0.4); const a = 0.0095 + 0.003 * r(); bubble(o, r, 0.01, a, 1, 0.1); bubble(o, r, 0.075 + 0.04 * r(), a * 0.64, 0.5, 0.12); return finish(o); },
  sip(r) { const x = env(sweep(white(SR * 0.4, r), 'bp', (t) => 1200 + 1800 * t, 1.2), ahr(0.06, 0.15, 0.18)); return finish(x, { fadeIn: 0.01 }); },
  pump_soap(r) { const o = buf(0.5); strike(o, r, 'plastic', 0.004, 0.4, 0.0007); scrape(o, r, 0.01, 0.14, 500, 4500, 0.5, 70); strike(o, r, 'plastic', 0.27, 0.35, 0.0008); strike(o, r, 'spring', 0.25, 0.08, 0.0006); return finish(o); },
  trash_lid(r) { const o = buf(0.5); strike(o, r, 'shell', 0.003, 1, 0.0013); strike(o, r, 'sheet', 0.003, 0.3, 0.001); strike(o, r, 'shell', 0.09, 0.3, 0.0014); return finish(o); },
  spring_stop(r) { const o = buf(0.8); for (let i = 0; i < 9; i++) strike(o, r, 'spring', 0.003 + i * 0.037, 0.8 ** i, 0.0006); return finish(o); },
  ball_bounce(r) { const o = buf(0.5); ring(o, [{ f: 92, t60: 0.09, a: 1 }, { f: 188, t60: 0.07, a: 0.6 }, { f: 910, t60: 0.05, a: 0.22 }, { f: 1530, t60: 0.03, a: 0.12 }], { at: 0.002, tau: 0.004 }); add(o, burst(r, { lo: 200, hi: 2500, a: 0.001, t60: 0.02, g: 0.3 }), 0.001); return finish(o); },
  break_glass(r) { return shatter(r, 'glass', 26); },
  break_ceramic(r) { return shatter(r, 'ceramic', 16); },
  toilet_flush(r) {
    const o = buf(9), d = drift(r, 14, 10); strike(o, r, 'steel', 0.01, 0.4, 0.0007); strike(o, r, 'shell', 0.015, 0.5, 0.0014);
    add(o, env(band(white(SR * 5, r), 160, 5200), (t) => (0.35 + 0.65 * d(t)) * (t < 0.5 ? t / 0.5 : t < 2.6 ? 1 : Math.exp(-(t - 2.6) * 2.1))), 0.05, 1);
    for (let i = 0; i < 240; i++) { const t = 0.3 + r() * 3.6; bubble(o, r, t, pick(r, 0.004, 0.022) * (1 + (t > 2.8 ? 0.5 : 0)), 0.5 * r() * (t > 2.4 && t < 3.5 ? 1.7 : 1), 0.06); }
    add(o, env(band(white(SR * 8, r), 1400, 7500), (t) => (t < 0.8 ? t / 0.8 : t < 5.5 ? 1 : Math.exp(-(t - 5.5) * 2.2)) * (0.8 + 0.2 * d(t * 0.7))), 0.6, 0.16); return finish(o, { fadeOut: 0.4 });
  },
  smoke_beep() { return tones([[0, 0.5, 3150, 1]], 0.003); },
  whistle(r) { const n = Math.round(SR * 0.7), x = new Float32Array(n), nz = bp(white(n, r), 2900, 6); let p = 0; for (let i = 0; i < n; i++) { const t = i / SR; p += (6.2832 * (2900 + 90 * Math.sin(6.2832 * 38 * t))) / SR; x[i] = Math.sin(p) * 0.7 + nz[i]; } return finish(env(x, ahr(0.02, 0.45, 0.12))); },
};
/** A vessel breaks: the crack, then the pieces land and slide apart. */
function shatter(r, mat, n) {
  const o = buf(1.6); add(o, burst(r, { lo: mat === 'glass' ? 1800 : 900, hi: 15000, a: 0.0002, t60: 0.05, g: 1.2 }), 0.001); add(o, impact({ mat, size: 0.07, tau: 0.00014, seed: 1 + ((r() * 9) | 0) }), 0.001, 0.8);
  const kinds = Array.from({ length: 6 }, (_, i) => impact({ mat, size: 0.012 + 0.02 * r(), tau: 0.00014, seed: 20 + i })); for (let i = 0; i < n; i++) add(o, kinds[(r() * 6) | 0], 0.01 + r() ** 1.8 * 0.85, 0.5 * r() ** 1.3 * (i < 6 ? 1 : 0.6));
  add(o, env(band(white(SR * 0.7, r), 3000, 13000), (t) => ad(0.01, 0.5)(t) * r()), 0.02, 0.12); return finish(o, { hpf: 60, fadeOut: 0.1 });
}

Object.assign(SPECIAL, HANDLING, GLASS, BODY, LIVING);
export const ONCE = [...Object.keys(SCORES), ...Object.keys(SPECIAL)];
/** Renders a one-shot. variant changes timing, force and spectrum a little, like doing it again by hand. */
export function once(name, variant = 0) {
  const r = rng((hash(name) + Math.imul(variant + 1, 40503)) >>> 0); if (SCORES[name]) return score(name, r); if (SPECIAL[name]) return SPECIAL[name](r); throw new Error('no one-shot called ' + name);
}
