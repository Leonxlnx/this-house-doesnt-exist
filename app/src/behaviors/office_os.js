// The small desktop of Mark's computer: windows, a sheet that calculates, notes, a browser with 14 tabs, photos, drawing, calculator, a game about potholes, lock screen.
// Only logic and 2D drawing, nothing of three.js in here: computer.js feeds it with pointer and keys and puts the pictures on the monitors. No default export: no behaviour of its own.
// Test: node cook/lanes/C_tools/tests/office.test.mjs
import { Sum } from './gadget_desk.js';

export const SIZE = [[1280, 720], [1024, 576]];                                   // pixels of the first and the second monitor
const FONT = 'Inter, "Segoe UI", "Helvetica Neue", Arial, sans-serif', BAR = 40, HEAD = 30, INK = '#24272b', SOFT = '#7b7f84', LINE = '#dddfe0', BLUE = '#2f6fb3';
const { min, max, floor, round, abs, sin, cos, hypot, PI } = Math, clamp = (x, a, b) => (x < a ? a : x > b ? b : x), two = (n) => String(n).padStart(2, '0');
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
export const clock = (d) => `${((d.getHours() + 11) % 12) + 1}:${two(d.getMinutes())} ${d.getHours() < 12 ? 'AM' : 'PM'}`;

const box = (c, x, y, w, h, fill, r = 0) => { c.fillStyle = fill; if (!r) { c.fillRect(x, y, w, h); return; } c.beginPath(); c.roundRect(x, y, w, h, r); c.fill(); };
const font = (c, size, weight = 450) => { c.font = `${weight} ${size}px ${FONT}`; };
const text = (c, s, x, y, size = 14, color = INK, weight = 450, align = 'left') => { font(c, size, weight); c.fillStyle = color; c.textAlign = align; c.textBaseline = 'middle'; c.fillText(s, x, y); };
const frame = (c, x, y, w, h, color = LINE) => { c.strokeStyle = color; c.lineWidth = 1; c.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1); };
const inside = (x, y, r) => x >= r[0] && y >= r[1] && x < r[0] + r[2] && y < r[1] + r[3];
/** Rows of a text in a width: [from, to] in the string, so that a caret can be found in both directions. */
export function wrap(c, s, w) {
  const out = []; let from = 0;
  for (let i = 0; i <= s.length; i++) {
    if (i === s.length || s[i] === '\n') { out.push([from, i]); from = i + 1; continue; }
    if (c.measureText(s.slice(from, i + 1)).width > w && i > from) { const cut = s.lastIndexOf(' ', i), at = cut > from ? cut + 1 : i; out.push([from, at]); from = at; }
  }
  return out;
}

// ================================================================ the sheet
/** Value of a cell: number, text or '#...'. Formulas: =B2-C2, =SUM(B2:B7)*1.1, + - * / ( ), SUM AVERAGE MIN MAX. */
export function valueOf(cells, ref, depth = 0) {
  const s = (cells[ref] ?? '').trim(); if (s[0] !== '=') { const n = Number(s.replace(/[$,]/g, '')); return s !== '' && Number.isFinite(n) ? n : s; } if (depth > 24) return '#loop';
  const T = s.slice(1).toUpperCase().match(/[A-Z]+\d+(?::[A-Z]+\d+)?|\d*\.?\d+|[A-Z]+|[-+*/(),]/g) ?? []; let i = 0; const bad = () => { throw new Error('?'); };
  const num = (r) => { const v = valueOf(cells, r, depth + 1); if (typeof v === 'number') return v; if (v === '') return 0; throw new Error(v[0] === '#' ? v : '#text'); };
  const area = (t) => { const [a, b = a] = t.split(':'), [, c0, r0] = a.match(/([A-Z]+)(\d+)/), [, c1, r1] = b.match(/([A-Z]+)(\d+)/), out = []; for (let r = +r0; r <= min(+r1, 99); r++) for (let k = c0.charCodeAt(0); k <= c1.charCodeAt(0); k++) { const v = valueOf(cells, String.fromCharCode(k) + r, depth + 1); if (typeof v === 'number') out.push(v); else if (v[0] === '#') throw new Error(v); } return out; };
  const atom = () => { const t = T[i++]; if (t === undefined) bad(); if (t === '-') return -atom(); if (t === '(') { const v = sum(); if (T[i++] !== ')') bad(); return v; } if (/^[\d.]/.test(t)) return Number(t); if (/^[A-Z]+\d+$/.test(t)) return num(t);
    const F = { SUM: (l) => l.reduce((a, b) => a + b, 0), AVERAGE: (l) => l.reduce((a, b) => a + b, 0) / (l.length || 1), MIN: (l) => min(...l), MAX: (l) => max(...l) }[t]; if (!F || T[i++] !== '(') bad(); const l = []; for (;;) { if (/:/.test(T[i] ?? '')) l.push(...area(T[i++])); else l.push(sum()); const e = T[i++]; if (e === ')') return F(l); if (e !== ',') bad(); } };
  const prod = () => { let v = atom(); while (T[i] === '*' || T[i] === '/') { const o = T[i++], b = atom(); v = o === '*' ? v * b : v / b; } return v; };
  const sum = () => { let v = prod(); while (T[i] === '+' || T[i] === '-') { const o = T[i++], b = prod(); v = o === '+' ? v + b : v - b; } return v; };
  try { const v = sum(); if (i < T.length) bad(); return Number.isFinite(v) ? v : '#div'; } catch (e) { return e.message[0] === '#' ? e.message : '#?'; }
}
const money = (v, col) => { const n = col === 1 && Number.isInteger(v) ? String(abs(v)) : abs(v).toFixed(2), [a, b] = n.split('.'); return (v < 0 ? '-' : '') + a.replace(/\B(?=(\d{3})+$)/g, ',') + (b ? '.' + b : ''); };
const BUDGET = { A1: 'July', B1: 'plan', C1: 'spent', D1: 'left', A2: 'Groceries', B2: '780', C2: '342.10', A3: 'Gas and car', B3: '210', C3: '96.40', A4: 'House', B4: '1940', C4: '1940', A5: 'Camp, Theo', B5: '260', C5: '260', A6: 'Eating out', B6: '180', C6: '74.85', A7: 'Block party', B7: '120', C7: '58.12', A9: 'all of it', B9: '=SUM(B2:B7)', C9: '=SUM(C2:C7)', D9: '=B9-C9', A11: 'plumber wed??', B11: '180', A12: 'new disposal instead', B12: '129' };
for (let r = 2; r < 8; r++) BUDGET[`D${r}`] = `=B${r}-C${r}`;
const COLS = [190, 84, 96, 96, 96], ROWS = 16, RH = 23, GUT = 32, FX = 30;
const colAt = (i) => String.fromCharCode(65 + i);
class Sheet {
  constructor(os) { this.os = os; this.cells = os.data.sheet ??= { ...BUDGET }; this.c = 2; this.r = 6; this.edit = null; }
  get ref() { return colAt(this.c) + this.r; }
  draw(c, w, h) {
    box(c, 0, 0, w, h, '#fff'); box(c, 0, 0, w, FX, '#f3f4f4'); text(c, this.ref, 12, FX / 2, 13, SOFT, 600); box(c, 48, 4, w - 56, FX - 8, '#fff'); frame(c, 48, 4, w - 56, FX - 8); text(c, this.edit ?? this.cells[this.ref] ?? '', 56, FX / 2 + 0.5, 13);
    let x = GUT; const y0 = FX + 22; box(c, 0, FX, w, 22, '#eceeee'); box(c, 0, FX, GUT, h, '#eceeee');
    COLS.forEach((q, i) => { text(c, colAt(i), x + q / 2, FX + 11, 12, i === this.c ? BLUE : SOFT, 600, 'center'); box(c, x + q, FX, 1, h - FX, LINE); for (let r = 1; r <= ROWS; r++) { const y = y0 + (r - 1) * RH; if (y > h) break; const v = valueOf(this.cells, colAt(i) + r), n = typeof v === 'number'; if (v !== '') { c.save(); c.beginPath(); c.rect(x + 2, y, q - 4, RH); c.clip(); text(c, n ? money(v, i) : v, n ? x + q - 8 : x + 8, y + RH / 2 + 0.5, 13.5, v[0] === '#' ? '#b3402f' : r === 1 ? SOFT : n && v < 0 ? '#b3402f' : INK, r === 1 || r === 9 ? 650 : 450, n ? 'right' : 'left'); c.restore(); } } x += q; });
    for (let r = 1; r <= ROWS; r++) { const y = y0 + (r - 1) * RH; box(c, GUT, y + RH - 1, w, 1, LINE); text(c, String(r), GUT / 2, y + RH / 2, 11.5, r === this.r ? BLUE : SOFT, 550, 'center'); }
    const sx = GUT + COLS.slice(0, this.c).reduce((a, b) => a + b, 0), sy = y0 + (this.r - 1) * RH; if (this.edit !== null) { box(c, sx, sy, COLS[this.c], RH, '#fff'); text(c, this.edit, sx + 8, sy + RH / 2 + 0.5, 13.5); font(c, 13.5); box(c, sx + 9 + c.measureText(this.edit).width, sy + 4, 1.5, RH - 8, INK); }
    c.strokeStyle = BLUE; c.lineWidth = 2; c.strokeRect(sx, sy, COLS[this.c], RH - 1);
  }
  done(dc = 0, dr = 0) { if (this.edit !== null) { if (this.edit === '') delete this.cells[this.ref]; else this.cells[this.ref] = this.edit; this.edit = null; this.os.save(); } this.c = clamp(this.c + dc, 0, COLS.length - 1); this.r = clamp(this.r + dr, 1, ROWS); }
  down(x, y, win, b, twice) { if (y < FX) { this.edit ??= this.cells[this.ref] ?? ''; return; } const r = floor((y - FX - 22) / RH) + 1; let i = 0, q = GUT; while (i < COLS.length - 1 && x > q + COLS[i]) q += COLS[i++]; if (r < 1 || r > ROWS || x < GUT) return; if (this.edit !== null && this.edit[0] === '=' && /[-+*/(,=]$/.test(this.edit)) { this.edit += colAt(i) + r; return; } this.done(); this.c = i; this.r = r; if (twice) this.edit = this.cells[this.ref] ?? ''; }        // in the middle of a formula a click on a cell writes its name
  key(e) {
    const k = e.code; if (k === 'Enter' || k === 'NumpadEnter') { this.done(0, e.shift ? -1 : 1); return; } if (k === 'Tab') { this.done(e.shift ? -1 : 1, 0); return; }
    const go = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[k]; if (go) { this.done(...go); return; }
    if (k === 'F2') { this.edit = this.cells[this.ref] ?? ''; return; } if (k === 'Delete' || (k === 'Backspace' && this.edit === null)) { this.edit = ''; this.done(); return; } if (k === 'Backspace') { this.edit = this.edit.slice(0, -1); return; } if (e.char && !e.ctrl) this.edit = (this.edit ?? '') + e.char;
  }
}

// ================================================================ notes
const NOTE = 'Block party, July 18\n\ntables: Dana has two, ask the Ramans for the long one\ncooler: big one is in the garage, left shelf, under the tent\nice! nobody ever brings ice\ncorn, 40 ears? ask Jess\nMr. Lindqvist: grill, do not discuss charcoal\nplaylist, not only 90s (Nora)\nstreet closed from 2 pm, call the county... that is me\n\n';
class Notes {
  constructor(os) { this.os = os; os.data.note ??= NOTE; this.at = os.data.note.length; this.lay = []; this.first = 0; }
  draw(c, w, h, win, focus) {
    box(c, 0, 0, w, h, '#fffdf3'); font(c, 15.5); const s = this.os.data.note, rows = (this.lay = wrap(c, s, w - 40)); const cur = max(0, rows.findLastIndex(([a]) => a <= this.at)), fit = floor((h - 24) / 23); this.first = clamp(this.first, max(0, cur - fit + 1), cur); this.c = c;
    rows.slice(this.first, this.first + fit).forEach(([a, b], i) => text(c, s.slice(a, b), 20, 26 + i * 23, 15.5, INK, a === 0 ? 700 : 450));
    if (focus) { font(c, 15.5, rows[cur][0] === 0 ? 700 : 450); box(c, 20 + c.measureText(s.slice(rows[cur][0], this.at)).width, 17 + (cur - this.first) * 23, 1.6, 19, '#a5452f'); }
  }
  put(s) { const d = this.os.data; d.note = (d.note.slice(0, this.at) + s + d.note.slice(this.at)).slice(0, 4000); this.at = min(this.at + s.length, d.note.length); this.os.save(); }
  near(row, x) { const [a, b] = this.lay[row] ?? [0, 0], c = this.c; if (!c) return b; font(c, 15.5, a === 0 ? 700 : 450); let i = a; while (i < b && c.measureText(this.os.data.note.slice(a, i + 1)).width - 4 < x) i++; return i; }
  down(x, y) { this.at = this.near(clamp(floor((y - 14) / 23) + this.first, 0, this.lay.length - 1), x - 20); }
  wheel(n) { this.first = max(0, this.first - n); }
  key(e) {
    const d = this.os.data, k = e.code; if (k === 'ArrowLeft') this.at = max(0, this.at - 1); else if (k === 'ArrowRight') this.at = min(d.note.length, this.at + 1);
    else if (k === 'ArrowUp' || k === 'ArrowDown') { const r = max(0, this.lay.findLastIndex(([a]) => a <= this.at)), c = this.c; if (!c || !this.lay.length) return; font(c, 15.5); this.at = this.near(clamp(r + (k === 'ArrowUp' ? -1 : 1), 0, this.lay.length - 1), c.measureText(d.note.slice(this.lay[r][0], this.at)).width); }
    else if (k === 'Home') this.at = this.lay.findLast(([a]) => a <= this.at)?.[0] ?? 0; else if (k === 'End') this.at = this.lay.findLast(([a]) => a <= this.at)?.[1] ?? d.note.length;
    else if (k === 'Backspace') { if (this.at > 0) { d.note = d.note.slice(0, this.at - 1) + d.note.slice(this.at); this.at--; this.os.save(); } } else if (k === 'Delete') { d.note = d.note.slice(0, this.at) + d.note.slice(this.at + 1); this.os.save(); }
    else if (k === 'Enter' || k === 'NumpadEnter') this.put('\n'); else if (e.char && !e.ctrl) this.put(e.char);
  }
}

// ================================================================ browser
/** [title of the tab, address, heading, paragraphs]. */
export const TABS = [
  ['can dogs eat blueberries', 'askapup.example/blueberries', 'Can dogs eat blueberries?', ['Yes. A few plain blueberries are a fine snack for most dogs. Wash them, and cut them in half for a small dog that swallows without chewing.', 'Blueberry loaf is another matter: sugar, butter and lemon do not belong in a dog.', '14 people found this helpful. One dog did, too.']],
  ['Tarrow County road closures', 'tarrow.example/roads', 'Road closures this week', ['Mill Street bridge: OPEN to all traffic since Saturday, July 11, 11 AM. Detour over Route 9 is lifted.', 'Quarry Road culvert: one lane, flaggers, until July 24.', 'Larkspur Lane: closed July 18, 2 to 9 PM, block party.']],
  ['Deck joints: how long do they', 'spanforum.example/t/8841', 'Deck joints: how long do they really last?', ['pier_pressure: Catalog says 20 years. Salt says 9.', 'marko_c: Ours leaked on day three. Resealed joint 3, held in the storm on Tuesday.', 'pier_pressure: Then sleep, man.']],
  ['disposal humming but not tur', 'fixitdad.example/disposal', 'Disposal hums but does not turn', ['Switch it off first. Then the hex key goes into the hole at the bottom, back and forth. Something will come out. Ours was a spoon, a bottle cap and a marble.', 'Still humming? The plumber costs more than a new one.']],
  ['Ashby Falls Day Camp what to', 'afdaycamp.example/pack', 'Ashby Falls Day Camp: what to pack', ['Two towels, hat, bug spray, water bottle with a NAME on it.', 'No phones. No, really.', 'Nature center: form and $6 in an envelope by Friday, July 17.']],
  ['used kayak near me', 'swapbarn.example/kayak', 'Used kayaks near Ashby Falls', ['12 ft, green, one owner, paddle has teeth marks. 180', '14 ft, two seats, "never tipped". 320', 'Free: canoe, needs everything.']],
  ['weather saturday 18', 'skylog.example/ashby-falls', 'Ashby Falls, Saturday July 18', ['High 82, light wind from the west, 10 percent chance of rain.', 'Last updated 3:12 PM. You checked this page 6 times today.']],
  ['kids tooth fairy how much', 'parentpile.example/tooth', 'Tooth fairy: what is the going rate?', ['One dollar, says Ohio. Two, if she forgot a night.']],
  ['Bridge camber calculator', 'spanforum.example/tools/camber', 'Camber calculator', ['Span 182 ft, dead load deflection 2.1 in, screed at 8.0 mm steps.', 'Result: put the crown where the drawing says, not where the truck says.']],
  ['how to get marker off oak', 'fixitdad.example/marker', 'Marker on an oak floor', ['Rubbing alcohol, soft cloth, small circles. Test it under the couch first.', 'Then ask who it was.']],
  ['piano tuner ashby falls', 'townlist.example/piano', 'Piano tuners', ['H. Brandt, Ashby Falls, booked until September.', 'Tip: ask the music teacher in your own house.']],
  ['5k training for beginners', 'slowrunner.example/5k', 'From the couch to 5 K', ['Week 1: walk five minutes, run one, eight times.', 'You are here. Since March.']],
  ['blinking orange light router', 'fixitdad.example/router', 'Router blinks orange', ['Off, count to thirty, on. This works for most of life.']],
  ['New tab', '', '', []],
];
class Browser {
  constructor(os) { this.os = os; this.tab = os.data.tab ?? 0; this.addr = null; }
  draw(c, w, h, win, focus) {
    const n = TABS.length, tw = (w - 16) / n; box(c, 0, 0, w, h, '#fff'); box(c, 0, 0, w, 30, '#dfe2e4');
    TABS.forEach((t, i) => { const x = 8 + i * tw, on = i === this.tab; if (on) box(c, x, 4, tw, 26, '#fff', [7, 7, 0, 0]); else if (i) box(c, x, 10, 1, 13, '#b9bdc0'); box(c, x + 7, 12, 9, 9, ['#5d8a4c', '#2f6fb3', '#c07a2c', '#8b5e8f', '#b3402f'][i % 5], 3); c.save(); c.beginPath(); c.rect(x + 20, 4, tw - 23, 26); c.clip(); text(c, t[0], x + 20, 17, 11.5, on ? INK : '#5b6065'); c.restore(); });
    const t = TABS[this.tab]; box(c, 8, 36, w - 16, 26, '#eef0f1', 13); text(c, this.addr ?? t[1], 24, 49.5, 13, this.addr === null ? '#5b6065' : INK); if (focus && this.addr !== null) { font(c, 13); box(c, 25 + c.measureText(this.addr).width, 42, 1.5, 14, INK); }
    if (!t[2]) { text(c, 'Type something', w / 2, h * 0.45, 17, '#a5a9ad', 500, 'center'); return; } text(c, t[2], 34, 102, 25, INK, 700); let y = 142; for (const p of t[3]) { font(c, 15.5); for (const [a, b] of wrap(c, p, min(w - 68, 560))) { text(c, p.slice(a, b), 34, y, 15.5, '#3a3e43'); y += 23; } y += 11; }
  }
  down(x, y, win) { if (y < 32) { this.tab = clamp(floor((x - 8) / ((win.w - 16) / TABS.length)), 0, TABS.length - 1); this.os.data.tab = this.tab; this.addr = null; this.os.save(); } else if (y < 66) this.addr = ''; else this.addr = null; }
  /** Whatever somebody asks: the tab whose words fit best. */
  ask(q) { const W = q.toLowerCase().match(/[a-z]{3,}|\d+/g) ?? []; let best = -1, n = 0; TABS.forEach((t, i) => { const s = (t[0] + ' ' + t[2] + ' ' + t[3].join(' ')).toLowerCase(), k = W.filter((v) => s.includes(v)).length; if (k > n) { n = k; best = i; } }); this.tab = best < 0 ? TABS.length - 1 : best; this.addr = null; }
  key(e) { if (e.code === 'Tab' && e.ctrl) { this.tab = (this.tab + (e.shift ? TABS.length - 1 : 1)) % TABS.length; return; } if (this.addr === null) { if (!e.char || e.ctrl) return; this.addr = ''; } if (e.code === 'Enter' || e.code === 'NumpadEnter') { if (this.addr) this.ask(this.addr); else this.addr = null; } else if (e.code === 'Backspace') this.addr = this.addr.slice(0, -1); else if (e.char && !e.ctrl) this.addr = (this.addr + e.char).slice(0, 80); }
}

// ================================================================ pictures
/** The Mill Street bridge from the bank, July, early in the morning: two years of work. Also the wallpaper of the second monitor. */
export function bridge(c, w, h, people = null) {
  const g = c.createLinearGradient(0, 0, 0, h * 0.62); g.addColorStop(0, '#7fa9c9'); g.addColorStop(0.7, '#cfdde0'); g.addColorStop(1, '#efe3c8'); c.fillStyle = g; c.fillRect(0, 0, w, h); const hill = (y, a, k, col) => { c.beginPath(); c.moveTo(0, h); for (let x = 0; x <= w + 12; x += 12) { const u = x / h; c.lineTo(x, h * y - h * a * (sin(u * 1.7 + k) + 0.45 * sin(u * 4.3 + k * 2) + 0.14 * abs(sin(u * 23 + k)))); } c.lineTo(w, h); c.fillStyle = col; c.fill(); };
  hill(0.50, 0.050, 1.2, '#8ea79d'); hill(0.56, 0.036, 3.1, '#5f8064'); hill(0.60, 0.022, 5.0, '#456b48'); const r = c.createLinearGradient(0, h * 0.66, 0, h); r.addColorStop(0, '#a9bcb4'); r.addColorStop(0.5, '#6f8f90'); r.addColorStop(1, '#3f5f63'); c.fillStyle = r; c.fillRect(0, h * 0.66, w, h); hill(0.665, 0.004, 0.3, 'rgba(60,92,62,.0)');
  // one steel truss of 182 ft with a bowed top, 14 panels, on two old stone abutments: the same bridge as on the drawings and in the photo on the desk. people(): drawn between the two trusses
  const Y = (x) => h * (0.455 + 0.035 * (x / w)), n = 14, a = w * 0.085, b = w * 0.915, step = (b - a) / n, rise = min(h * 0.24, (b - a) * 0.13), line = (x0, y0, x1, y1) => { c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.stroke(); };
  for (const [x, l] of [[0, a + w * 0.012], [b - w * 0.012, w - b + w * 0.012]]) { const y = Y(x + l / 2); c.fillStyle = '#a59d8c'; c.fillRect(x, y, l, h * 0.27); c.fillStyle = 'rgba(70,66,56,.35)'; c.fillRect(x ? x : x + l - w * 0.010, y, w * 0.010, h * 0.27); c.strokeStyle = 'rgba(84,78,66,.55)'; c.lineWidth = max(1, h * 0.0022); for (let k = 1; k < 8; k++) { const q = y + k * h * 0.034; line(x, q, x + l, q); for (let e = 0; e < 4; e++) { const v = x + (e + (k % 2 ? 0.25 : 0.7)) * l * 0.27; if (v < x + l) line(v, q - h * 0.034, v, q); } } }
  const truss = (dx, dy, col, k) => {
    const X = (i) => a + i * step + dx, lo = (i) => Y(a + i * step) + dy, up = (i) => lo(i) - rise * (0.80 + 0.20 * sin((PI * i) / n)); c.strokeStyle = col; c.lineCap = 'round'; c.lineWidth = h * 0.0125 * k; line(X(0), lo(0), X(1), up(1)); line(X(n), lo(n), X(n - 1), up(n - 1)); for (let i = 1; i < n - 1; i++) line(X(i), up(i), X(i + 1), up(i + 1)); line(X(0), lo(0) + h * 0.010, X(n), lo(n) + h * 0.010);
    c.lineWidth = h * 0.0072 * k; for (let i = 1; i < n; i++) line(X(i), lo(i), X(i), up(i)); c.lineWidth = h * 0.0052 * k; for (let i = 1; i < n - 1; i++) if (i < n / 2) line(X(i), up(i), X(i + 1), lo(i + 1)); else line(X(i + 1), up(i + 1), X(i), lo(i));
  };
  c.fillStyle = 'rgba(44,64,60,.30)'; c.fillRect(a, h * 0.70, b - a, h * 0.045); truss(w * 0.010, -h * 0.014, '#6d857b', 0.72); for (let i = 0; i <= n; i++) { const x = a + i * step; box(c, x - w * 0.003, Y(x) + h * 0.016, w * 0.006, h * 0.024, '#37493f'); }
  c.beginPath(); c.moveTo(0, Y(0) - h * 0.02); c.lineTo(w, Y(w) - h * 0.02); c.lineTo(w, Y(w) + h * 0.020); c.lineTo(0, Y(0) + h * 0.020); c.closePath(); c.fillStyle = '#cfc8b8'; c.fill(); people?.();
  c.strokeStyle = '#4c5a54'; c.lineWidth = max(1, h * 0.0030); line(0, Y(0) - h * 0.056, w, Y(w) - h * 0.056); line(0, Y(0) - h * 0.038, w, Y(w) - h * 0.038); for (let x = 0; x < w; x += h * 0.05) line(x, Y(x) - h * 0.056, x, Y(x) - h * 0.018); truss(0, 0, '#3b5a52', 1); c.lineCap = 'butt';
  c.fillStyle = 'rgba(240,244,236,.20)'; for (let i = 0; i < 60; i++) c.fillRect((i * 197.3) % w, h * (0.69 + ((i * 61.7) % 100) / 330), h * (0.03 + ((i * 13) % 9) / 90), max(1, h * 0.0022)); hill(1.005, 0.055, 2.2, '#2f4a30'); for (let i = 0; i < 90; i++) { const x = (i * 83.7) % w, y = h * (0.99 - 0.03 * sin((x / h) * 1.7 + 2.2)); c.strokeStyle = i % 3 ? '#3c5c38' : '#56743f'; c.lineWidth = 1.6; c.beginPath(); c.moveTo(x, y); c.lineTo(x + 5 * sin(i * 3), y - h * (0.02 + 0.03 * ((i * 7) % 10) / 10)); c.stroke(); }
  c.fillStyle = 'rgba(255,250,232,.08)'; c.fillRect(0, 0, w, h);
}
/** Biscuit on the lawn, too close to the lens: cream yellow, darker ears. */
function dog(c, w, h) {
  box(c, 0, 0, w, h, '#7c9d58'); for (let i = 0; i < 240; i++) { const x = (i * 97.7) % w, y = (i * 53.3) % h; c.strokeStyle = i % 2 ? '#6b8d4b' : '#93b06a'; c.lineWidth = 2; c.beginPath(); c.moveTo(x, y); c.lineTo(x + 6 * sin(i), y - 14); c.stroke(); } const X = w * 0.52, Y = h * 0.56, r = h * 0.25, E = (x, y, a, b, q, col) => { c.fillStyle = col; c.beginPath(); c.ellipse(X + x * r, Y + y * r, a * r, b * r, q, 0, 7); c.fill(); };
  E(0, 1.55, 1.25, 1.0, 0, '#dcc08c'); E(-0.88, -0.08, 0.34, 0.78, 0.32, '#c39a5e'); E(0.90, -0.02, 0.34, 0.80, -0.38, '#c39a5e'); E(0, 0, 0.92, 0.96, 0, '#e7cf9f'); E(0, 0.42, 0.52, 0.44, 0, '#f3e6c8'); E(0, 0.70, 0.17, 0.30, 0.08, '#d9808a'); E(0, 0.28, 0.20, 0.135, 0, '#2a2321'); E(-0.36, -0.16, 0.12, 0.14, 0, '#241b16'); E(0.36, -0.18, 0.12, 0.14, 0, '#241b16'); E(-0.33, -0.20, 0.035, 0.04, 0, '#fff'); E(0.39, -0.22, 0.035, 0.04, 0, '#fff'); E(-0.05, 0.23, 0.05, 0.028, 0, '#8b8380'); c.fillStyle = 'rgba(255,240,200,.12)'; c.fillRect(0, 0, w, h);
}
/** Four people on the closed bridge, last fall. Small in the picture, all of them waving. */
function four(c, w, h) { bridge(c, w, h, () => { const y = h * 0.458; [['#33475e', 0.445, 0.115], ['#a5452f', 0.485, 0.105], ['#3f7a5c', 0.522, 0.088], ['#e0a83e', 0.550, 0.066]].forEach(([col, x, t], i) => { const X = w * x, H = h * t; box(c, X - H * 0.13, y - H * 0.80, H * 0.26, H * 0.46, col, H * 0.08); box(c, X - H * 0.11, y - H * 0.38, H * 0.09, H * 0.38, '#3a3f49'); box(c, X + H * 0.02, y - H * 0.38, H * 0.09, H * 0.38, '#3a3f49'); c.fillStyle = '#d9ab87'; c.beginPath(); c.arc(X, y - H * 0.90, H * 0.09, 0, 7); c.fill(); c.strokeStyle = col; c.lineWidth = H * 0.07; c.beginPath(); c.moveTo(X + H * 0.10, y - H * 0.72); c.lineTo(X + H * (0.26 + 0.05 * sin(i * 2)), y - H * (0.98 + 0.04 * cos(i))); c.stroke(); }); }); }
const SHOTS = [['Mill Street bridge, 6:40 am', bridge], ['the four of us, October', four], ['Biscuit helps', dog]];
class Photos {
  constructor() { this.n = 0; }
  draw(c, w, h) { box(c, 0, 0, w, h, '#1b1d1f'); const H = h - 74, W = min(w - 40, H * 1.5); c.save(); c.translate((w - W) / 2, 14); c.beginPath(); c.rect(0, 0, W, H); c.clip(); SHOTS[this.n][1](c, W, H); c.restore(); text(c, SHOTS[this.n][0], w / 2, h - 32, 14, '#d6d8d9', 500, 'center'); text(c, '\u2039', 34, h - 34, 34, '#d6d8d9', 400, 'center'); text(c, '\u203a', w - 34, h - 34, 34, '#d6d8d9', 400, 'center'); }
  go(d) { this.n = (this.n + d + SHOTS.length) % SHOTS.length; }
  down(x, y, win) { this.go(x < win.w * 0.35 ? -1 : 1); }
  key(e) { if (e.code === 'ArrowLeft') this.go(-1); else if (e.code === 'ArrowRight' || e.code === 'Space') this.go(1); }
}

// ================================================================ drawing
const INKS = ['#24272b', '#b3402f', '#2f6fb3', '#3f7a5c', '#e0a83e', '#8b5e8f', '#ffffff'];
class Paint {
  constructor(os) { this.os = os; this.lines = os.data.lines ??= [['#2f6fb3', 5, [120, 190, 200, 150, 300, 140, 400, 152, 480, 190]], ['#24272b', 4, [90, 196, 510, 196]], ['#24272b', 4, [180, 196, 180, 260]], ['#24272b', 4, [420, 196, 420, 262]], ['#b3402f', 3, [286, 118, 300, 60, 322, 74, 300, 84]]]; this.ink = 1; this.size = 5; this.now = null; }
  draw(c, w, h) { box(c, 0, 0, w, h, '#fff'); c.save(); c.beginPath(); c.rect(0, 40, w, h - 40); c.clip(); c.lineCap = c.lineJoin = 'round'; for (const [col, s, p] of this.lines) { c.strokeStyle = col; c.lineWidth = s; c.beginPath(); c.moveTo(p[0], p[1] + 40); if (p.length < 4) c.lineTo(p[0] + 0.1, p[1] + 40); for (let i = 2; i < p.length; i += 2) c.lineTo(p[i], p[i + 1] + 40); c.stroke(); } c.restore();
    box(c, 0, 0, w, 40, '#f0f1f1'); INKS.forEach((q, i) => { box(c, 12 + i * 30, 10, 20, 20, q, 10); if (i === INKS.length - 1) { c.strokeStyle = '#b5b9bc'; c.lineWidth = 1; c.beginPath(); c.arc(22 + i * 30, 20, 10, 0, 7); c.stroke(); } if (i === this.ink) { c.strokeStyle = BLUE; c.lineWidth = 2; c.beginPath(); c.arc(22 + i * 30, 20, 13, 0, 7); c.stroke(); } }); [3, 6, 14].forEach((s, i) => { c.fillStyle = this.size === s || (this.size === 5 && i === 1) ? BLUE : SOFT; c.beginPath(); c.arc(250 + i * 28, 20, 2 + s / 2, 0, 7); c.fill(); }); text(c, 'Clear', w - 18, 20.5, 13, SOFT, 600, 'right'); }
  down(x, y, win) { if (y < 40) { if (x < 12 + INKS.length * 30) this.ink = clamp(floor((x - 7) / 30), 0, INKS.length - 1); else if (x > 236 && x < 322) this.size = [3, 6, 14][clamp(floor((x - 236) / 28), 0, 2)]; else if (x > win.w - 60) { this.lines.length = 0; this.os.save(); } return; } this.now = [INKS[this.ink], this.ink === 6 ? this.size * 3 : this.size, [round(x), round(y - 40)]]; this.lines.push(this.now); if (this.lines.length > 300) this.lines.shift(); }
  drag(x, y) { const p = this.now?.[2]; if (p && p.length < 1600 && hypot(x - p.at(-2), y - 40 - p.at(-1)) > 2.5) p.push(round(x), round(y - 40)); }
  up() { if (this.now) this.os.save(); this.now = null; }
  key(e) { if (e.code === 'KeyZ' && e.ctrl) { this.lines.pop(); this.os.save(); } }
}

// ================================================================ calculator
const KEYS = [['AC', '±', '%', '÷'], ['7', '8', '9', '×'], ['4', '5', '6', '−'], ['1', '2', '3', '+'], ['0', '.', 'C', '=']], TYPED = { '/': '÷', '*': '×', '-': '−', '+': '+', '=': '=', '.': '.', ',': '.', '%': '%' };
class Calc {
  constructor() { this.sum = new Sum(); }
  draw(c, w, h) { box(c, 0, 0, w, h, '#ededec'); box(c, 10, 10, w - 20, 54, '#dfe5dc', 5); text(c, this.sum.text, w - 22, 38, 29, INK, 500, 'right'); if (this.sum.op) text(c, this.sum.op, 22, 24, 14, SOFT, 600); const kw = (w - 20) / 4, kh = (h - 84) / 5; KEYS.forEach((r, j) => r.forEach((k, i) => { box(c, 12 + i * kw, 74 + j * kh, kw - 4, kh - 4, i === 3 ? '#d88a3c' : j ? '#fbfbfa' : '#d2d5d6', 6); text(c, k, 10 + (i + 0.5) * kw, 73 + (j + 0.5) * kh, 17, i === 3 ? '#fff' : INK, 550, 'center'); })); }
  down(x, y, win) { const k = KEYS[floor((y - 74) / ((win.h - 84) / 5))]?.[floor((x - 10) / ((win.w - 20) / 4))]; if (k) this.sum.key(k); }
  key(e) { const k = e.code === 'Enter' || e.code === 'NumpadEnter' ? '=' : e.code === 'Backspace' ? 'C' : /^\d$/.test(e.char ?? '') ? e.char : TYPED[e.char]; if (k) this.sum.key(k); }
}

// ================================================================ a game: find the potholes of Tarrow County without driving into one
export class Holes {
  constructor(os, w = 12, h = 9, n = 15) { this.w = w; this.h = h; this.n = n; this.rand = os?.rand ?? Math.random; this.reset(); }
  reset() { this.hole = null; this.open = new Uint8Array(this.w * this.h); this.flag = new Uint8Array(this.w * this.h); this.over = 0; }
  near(i) { const x = i % this.w, y = floor(i / this.w), out = []; for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) if ((a || b) && x + a >= 0 && x + a < this.w && y + b >= 0 && y + b < this.h) out.push(i + a + b * this.w); return out; }
  lay(safe) { const free = []; const no = new Set([safe, ...this.near(safe)]); for (let i = 0; i < this.w * this.h; i++) if (!no.has(i)) free.push(i); this.hole = new Uint8Array(this.w * this.h); for (let k = 0; k < this.n; k++) this.hole[free.splice(floor(this.rand() * free.length), 1)[0]] = 1; }
  count(i) { return this.near(i).reduce((a, q) => a + this.hole[q], 0); }
  dig(i) { if (this.over || this.flag[i] || this.open[i]) return; if (!this.hole) this.lay(i); if (this.hole[i]) { this.over = -1; return; } const todo = [i]; while (todo.length) { const q = todo.pop(); if (this.open[q] || this.flag[q]) continue; this.open[q] = 1; if (!this.count(q)) todo.push(...this.near(q)); } let left = 0; for (let k = 0; k < this.open.length; k++) if (!this.open[k] && !this.hole[k]) left++; if (!left) this.over = 1; }
  draw(c, w, h) {
    box(c, 0, 0, w, h, '#d9dad6'); let f = 0; for (const q of this.flag) f += q; text(c, this.over < 0 ? 'Axle gone. Click for a new road' : this.over ? 'Road is open! Click for a new one' : `${this.n - f} potholes left, right click sets a cone`, 14, 19, 13.5, INK, 600); const s = (w - 24) / this.w;
    for (let i = 0; i < this.open.length; i++) { const x = 12 + (i % this.w) * s, y = 38 + floor(i / this.w) * s, show = this.open[i] || (this.over && this.hole?.[i]); box(c, x, y, s - 2, s - 2, show ? '#b9bab4' : '#77797a', 4); if (this.over && this.hole?.[i]) { c.fillStyle = '#2b2b2a'; c.beginPath(); c.ellipse(x + s / 2 - 1, y + s / 2, s * 0.30, s * 0.22, 0.3, 0, 7); c.fill(); } else if (this.open[i]) { const n = this.count(i); if (n) text(c, String(n), x + s / 2 - 1, y + s / 2, s * 0.52, ['', '#2f6fb3', '#3f7a5c', '#b3402f', '#5a3f7a', '#8a3a1c', '#24272b', '#24272b', '#24272b'][n], 700, 'center'); } else if (this.flag[i]) { c.fillStyle = '#e07a2c'; c.beginPath(); c.moveTo(x + s * 0.48, y + s * 0.18); c.lineTo(x + s * 0.74, y + s * 0.78); c.lineTo(x + s * 0.22, y + s * 0.78); c.fill(); box(c, x + s * 0.34, y + s * 0.48, s * 0.28, s * 0.10, '#fff'); } }
  }
  down(x, y, win, b) { if (this.over) { this.reset(); return; } const s = (win.w - 24) / this.w, i = floor((x - 12) / s), j = floor((y - 38) / s); if (i < 0 || j < 0 || i >= this.w || j >= this.h) return; const q = j * this.w + i; if (b === 2) { if (!this.open[q]) this.flag[q] ^= 1; } else this.dig(q); }
  key(e) { if (e.code === 'KeyR') this.reset(); }
}

// ================================================================ the desktop
const APPS = { sheet: ['Budget July.sheet', Sheet, 600, 430, '#3a8f5d'], notes: ['block party', Notes, 440, 330, '#d9a13a'], web: ['Browser', Browser, 760, 460, '#4b7bb8'], photos: ['Photos', Photos, 640, 470, '#8b5e8f'], paint: ['Drawing', Paint, 600, 420, '#a5452f'], calc: ['Calculator', Calc, 250, 340, '#6a6f75'], holes: ['Potholes', Holes, 432, 390, '#e07a2c'] };
const ORDER = Object.keys(APPS), PASS = /^bisc?uits?$/i;
const arrow = (c, x, y) => { c.beginPath(); [[0, 0], [0, 17], [4, 13.4], [6.8, 19.6], [9.4, 18.4], [6.7, 12.4], [12, 12]].forEach(([a, b], i) => c[i ? 'lineTo' : 'moveTo'](x + a, y + b)); c.closePath(); c.fillStyle = '#fff'; c.fill(); c.strokeStyle = '#111'; c.lineWidth = 1.1; c.stroke(); };

export class Desk {
  /** data: what is kept between visits (plain object). save(): called after changes of it. now(): Date. rand(): 0..1. */
  constructor({ data = {}, save = () => {}, now = () => new Date(), rand = Math.random } = {}) {
    this.data = data; this.save = save; this.now = now; this.rand = rand; this.p = { s: 0, x: 700, y: 420 }; this.state = 'desk'; this.typed = ''; this.wrong = 0; this.menu = false; this.drag = null; this.wins = []; this.last = { t: -9, x: 0, y: 0 }; this.dirty = [true, true];
    this.open('web', 0, 470, 96); this.open('notes', 0, 806, 330); this.open('sheet', 0, 62, 54);
  }
  get top() { return this.wins.at(-1) ?? null; }
  touch() { this.dirty[0] = this.dirty[1] = true; }
  open(app, s, x, y) { this.touch(); const old = this.wins.find((w) => w.app === app); if (old) { old.min = false; this.front(old); return old; } const [title, Kind, w, h] = APPS[app], n = this.wins.length, win = { app, title, s: s ?? 0, x: x ?? 120 + 34 * (n % 7), y: y ?? 60 + 28 * (n % 7), w, h, min: false, it: new Kind(this) }; this.wins.push(win); return win; }
  front(w) { const i = this.wins.indexOf(w); if (i >= 0) { this.wins.splice(i, 1); this.wins.push(w); } this.touch(); }
  close(w) { const i = this.wins.indexOf(w); if (i >= 0) this.wins.splice(i, 1); this.touch(); }
  lock() { this.state = 'lock'; this.typed = ''; this.menu = false; this.drag = null; this.touch(); }

  // ---------------------------------------------------------------- pointer
  move(s, x, y) {
    const [W, H] = SIZE[s], p = this.p, was = p.s; p.s = s; p.x = clamp(x, 0, W - 1); p.y = clamp(y, 0, H - 1); const d = this.drag; if (!d) return;
    if (d.how === 'title') { const w = d.win; w.s = s; w.x = clamp(p.x - d.dx, 60 - w.w, W - 60); w.y = clamp(p.y - d.dy, 0, H - (s ? HEAD : HEAD + BAR)); this.touch(); }
    else if (was === s && d.win.s === s) { d.win.it.drag?.(p.x - d.win.x, p.y - d.win.y - HEAD, d.win); this.touch(); }
  }
  /** t: seconds, for the double click. */
  down(b = 0, t = 0) {
    const { p } = this, twice = b === 0 && t - this.last.t < 0.42 && hypot(p.x - this.last.x, p.y - this.last.y) < 7; this.last = { t: twice ? -9 : t, x: p.x, y: p.y }; this.touch(); if (this.state === 'lock') { this.wrong = 0; return; }
    const [W, H] = SIZE[p.s]; if (this.menu) { const i = floor((p.y - (H - BAR - 75)) / 34); if (p.s === 0 && p.x < 180 && p.y > H - BAR - 78 && p.y < H - BAR) { this.menu = false; if (i <= 0) this.lock(); else for (const w of this.wins) w.min = true; return; } this.menu = false; }
    if (p.s === 0 && p.y >= H - BAR) { if (p.x < 48) { this.menu = true; return; } const i = floor((p.x - 56) / 46); if (ORDER[i]) { const w = this.wins.find((q) => q.app === ORDER[i]); if (w && !w.min && w === this.top) w.min = true; else this.open(ORDER[i]); } return; }
    for (let i = this.wins.length - 1; i >= 0; i--) {
      const w = this.wins[i]; if (w.min || w.s !== p.s || !inside(p.x, p.y, [w.x, w.y, w.w, w.h + HEAD])) continue; this.front(w); const x = p.x - w.x, y = p.y - w.y;
      if (y < HEAD) { if (x > w.w - 34) this.close(w); else if (x > w.w - 64) w.min = true; else this.drag = { how: 'title', win: w, dx: x, dy: y }; return; } this.drag = { how: 'in', win: w }; w.it.down?.(x, y - HEAD, w, b, twice); return;
    }
    if (p.s === 1 && twice) this.open('photos');
  }
  up() { const d = this.drag; this.drag = null; if (d?.how === 'in') { d.win.it.up?.(); this.touch(); } }
  wheel(n) { for (let i = this.wins.length - 1; i >= 0; i--) { const w = this.wins[i]; if (!w.min && w.s === this.p.s && inside(this.p.x, this.p.y, [w.x, w.y, w.w, w.h + HEAD])) { w.it.wheel?.(n); this.touch(); return; } } }

  // ---------------------------------------------------------------- keys: {code, char, shift, ctrl}
  key(e) {
    this.touch(); if (this.state === 'lock') { if (e.code === 'Enter' || e.code === 'NumpadEnter') { if (PASS.test(this.typed.trim())) { this.state = 'desk'; this.wrong = 0; } else { this.wrong++; } this.typed = ''; } else if (e.code === 'Backspace') this.typed = this.typed.slice(0, -1); else if (e.char && !e.ctrl) this.typed = (this.typed + e.char).slice(0, 24); return; }
    if (e.ctrl && e.code === 'KeyL') { this.lock(); return; } if (/^Meta/.test(e.code)) { this.menu = !this.menu; return; } let w = null; for (let i = this.wins.length - 1; i >= 0 && !w; i--) if (!this.wins[i].min) w = this.wins[i]; w?.it.key?.(e);
  }

  // ---------------------------------------------------------------- picture
  draw(c, s) {
    const [W, H] = SIZE[s]; c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; this.dirty[s] = false;
    if (s) bridge(c, W, H); else { const g = c.createLinearGradient(0, 0, W, H); g.addColorStop(0, '#33505f'); g.addColorStop(1, '#5d7a78'); c.fillStyle = g; c.fillRect(0, 0, W, H); }
    const d = this.now(); if (this.state === 'lock') { if (s) return; c.fillStyle = 'rgba(14,22,28,.35)'; c.fillRect(0, 0, W, H); text(c, clock(d), W / 2, 190, 88, '#fff', 300, 'center'); text(c, `${DAYS[d.getDay()]}, ${MONTHS[d.getMonth()]} ${d.getDate()}`, W / 2, 258, 20, '#e6eaec', 500, 'center'); text(c, 'Mark Calloway', W / 2, 402, 21, '#fff', 600, 'center'); box(c, W / 2 - 130, 428, 260, 38, 'rgba(255,255,255,.92)', 6); text(c, this.typed ? '\u2022'.repeat(this.typed.length) : 'Password', W / 2 - 116, 448, this.typed ? 22 : 15, this.typed ? INK : '#8d9296'); text(c, this.wrong ? 'Hint: who ate the sock?' : 'Enter', W / 2, 492, 14, '#dfe5e8', 500, 'center'); return; }
    if (s) { [['Mill St', '#d9a13a'], ['receipts', '#d9a13a'], ['stl_12.plan', '#6a6f75'], ['taxes OLD', '#d9a13a']].forEach(([t, col], i) => { const x = 46, y = 40 + i * 84; box(c, x - 17, y - 13, 34, 27, col, 4); box(c, x - 17, y - 17, 15, 8, col, 3); c.shadowColor = 'rgba(0,0,0,.6)'; c.shadowBlur = 3; text(c, t, x, y + 28, 12, '#fff', 550, 'center'); c.shadowBlur = 0; c.shadowColor = 'transparent'; }); }
    const top = this.wins.findLast((w) => !w.min);
    for (const w of this.wins) { if (w.min || w.s !== s) continue; const f = w === top; c.save(); c.shadowColor = 'rgba(0,0,0,.38)'; c.shadowBlur = f ? 22 : 10; c.shadowOffsetY = 5; box(c, w.x, w.y, w.w, w.h + HEAD, '#fff', 7); c.shadowColor = 'transparent'; c.shadowBlur = c.shadowOffsetY = 0; box(c, w.x, w.y, w.w, HEAD, f ? '#f4f5f5' : '#e6e8e8', [7, 7, 0, 0]); text(c, w.title, w.x + 14, w.y + HEAD / 2 + 0.5, 13, f ? INK : SOFT, 600); c.strokeStyle = f ? '#54585c' : '#a3a7aa'; c.lineWidth = 1.5; const X = w.x + w.w - 18, Y = w.y + 15; c.beginPath(); c.moveTo(X - 5, Y - 5); c.lineTo(X + 5, Y + 5); c.moveTo(X + 5, Y - 5); c.lineTo(X - 5, Y + 5); c.moveTo(X - 36, Y + 4); c.lineTo(X - 25, Y + 4); c.stroke(); c.beginPath(); c.rect(w.x, w.y + HEAD, w.w, w.h); c.clip(); c.translate(w.x, w.y + HEAD); w.it.draw(c, w.w, w.h, w, f); c.restore(); }
    if (s) return; box(c, 0, H - BAR, W, BAR, 'rgba(24,30,34,.94)'); for (let i = 0; i < 3; i++) box(c, 17, H - BAR + 13 + i * 6, 15, 2, '#d3d8da'); ORDER.forEach((a, i) => { const x = 58 + i * 46, w = this.wins.find((q) => q.app === a); box(c, x + 6, H - BAR + 7, 26, 26, APPS[a][4], 6); text(c, { sheet: '#', notes: '\u2261', web: '\u25cb', photos: '\u25e9', paint: '\u270e', calc: '=', holes: '\u25b2' }[a], x + 19, H - BAR + 20.5, 15, '#fff', 700, 'center'); if (w) box(c, x + 13, H - 4, 12, 2.5, w === top ? '#fff' : '#8e979b', 1); }); text(c, clock(d), W - 16, H - BAR + 14, 13, '#eef1f2', 550, 'right'); text(c, `${d.getMonth() + 1}/${d.getDate()}/${d.getFullYear()}`, W - 16, H - BAR + 29, 11, '#aeb6ba', 500, 'right');
    if (this.menu) { box(c, 6, H - BAR - 78, 174, 74, '#f4f5f5', 7); ['Lock', 'Show desktop'].forEach((t, i) => text(c, t, 24, H - BAR - 58 + i * 34, 14, INK, 550)); }
  }
  cursor(c, s) { if (s === this.p.s) arrow(c, this.p.x, this.p.y); }
}
