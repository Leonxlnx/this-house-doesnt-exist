// The film: which shot stands on which bar of the music. at: second in the film; from: second inside the shot (after speed and edit).
// Bars of "Chasing Daylight": 0.05 + 3.374 n (3.42 6.79 10.17 13.55 16.93 20.30 23.68 27.05 30.42 33.80 37.17 40.54 43.92 47.29 50.67 54.04 57.41), halves + 1.687.
// 10.17 strings and piano come in: the front door opens. 37.17 the second step up: the needle has just gone down, the camera draws back from the record player. 40.54 the flight. 49.9 the peak. 50.67, 54.04, 57.41 the last chords.
import fs from 'node:fs';
const A = 'cook/film/shots_arrive.mjs', G = 'cook/film/shots_great.mjs', C = 'cook/film/shots_close.mjs', Q = 'cook/film/shots_quiet.mjs', L = 'cook/film/shots_lead.mjs', D = 'cook/film/shots_flights.mjs';
const F = (id) => fs.readFileSync(new URL(`./grade/f_${id}.txt`, import.meta.url), 'utf8').trim();      // a shot's own colour correction before the look; its seconds count from the start of the clip and belong to `from` and `speed`
const later = (s, d) => ({ ...s, seconds: s.seconds + d, events: (s.events ?? []).map(([t, js]) => [t + d, js]) });
export default {
  house: '28 Dec 18:05, repairs and real art in',      // state of the house: change it when the house has changed, then every shot is made again
  music: { file: 'build/t/film/music/edits/chasing_daylight_1cut.wav', start: 0, fadeIn: 0.05, fadeOut: 2.2 }, look: 'golden', fadeIn: 0.15, fadeOut: 1.2, end: 60.7,
  clips: [
    { at: 0, id: 'a_drone', file: A, from: 0.1 },
    { at: 5.11, id: 'a_flowers', file: A, from: 0.3 },
    // the door starts to move at 1.05 of the shot; 0.64 s more of the slow approach before it, so that it opens on the strings
    { at: 8.48, id: 'a_oner', file: A, from: 0, filter: F('a_oner'), edit: (s) => { const d = 0.64, r = later(s, d); r.keys = [{ ...s.keys[0], t: 0, pos: [5.99, -1.1, 1.125] }, ...s.keys.map((k) => ({ ...k, t: k.t + d }))]; return r; } },
    { at: 16.93, id: 'a_down', file: A, from: 0.6 },
    { at: 20.30, id: 's12', file: Q, speed: 1.3, from: 0.1 },
    { at: 23.68, id: 'g_roof', file: G, speed: 1.5, from: 1.1, subs: 8, filter: F('g_roof') },
    { at: 27.05, id: 's06', file: C, from: 0.3 },
    { at: 29.30, id: 's07', file: C, from: 0.7 },
    { at: 30.42, id: 's09', file: G, speed: 1.4, from: 0.3 },
    { at: 33.80, id: 's11', file: C, from: 1.0 },
    { at: 34.92, id: 'c_record', file: C, from: 0.26 },
    { at: 37.17, id: 'q_library', file: Q, from: 0.9 },
    // three flights, one bar each: from the garden through the house up to the chandelier, on from there upstairs, and through the great room to the window over the sink
    { at: 40.54, id: 'd_in', file: D, speed: 1.41, from: 0, subs: 8, shutter: 0.35, filter: F('d_in') },
    { at: 43.92, id: 'd_up', file: D, speed: 1.41, from: 0, subs: 8, shutter: 0.35 },
    { at: 47.29, id: 'd_fly', file: D, speed: 1.41, from: 0, subs: 8, shutter: 0.35 },
    // back outside where the film began: night falls, the lamps are on
    // drawn in three pieces on two pages and joined by build/t/film/lead/join.py (the light of the pieces differed by a trace)
    { at: 50.67, id: 'l_home', file: L, from: 0.5, subs: 8, filter: F('l_home') },
  ],
};
