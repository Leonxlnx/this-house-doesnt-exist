// The sliding door to the garden, its screen, out on the patio and back in.
import { fmt, place, xy } from './visit.mjs';
export default { rooms: ['f1_dining', 'ext_house', 'ext_yard'], room: 'f1_dining', async story(v) {
  const P = (x, y, z = 0) => place(v.THREE, x, y, z);
  await v.step('sliding door to the garden: unlatch and slide', async () => { await v.jumpTo(P(8.4, 6.2), Math.PI); const s = v.joint('door_patio_leaf'), l = v.joint('door_patio_latch'); await v.click('door_patio_leaf'); await v.seconds(2.5); if (v.gap(s) < 0.5) { v.note(`one click: door ${fmt(s.value)} m, latch ${fmt(l.value)}, prompt "${v.prompt}"`); await v.click('door_patio_leaf'); await v.seconds(2.5); } v.need(v.gap(s) > 0.5, `open ${fmt(s.value)} m, latch ${fmt(l.value)}, prompt "${v.prompt}", ${s.lockReason ?? ''}`); return `${fmt(s.value)} m, ${v.soundList()}`; });
  await v.step('screen door behind it, out on the patio and back', async () => { const s = v.joint('door_patio_screen'); if (v.gap(s) < 0.5) { await v.click('door_patio_screen'); await v.seconds(2); } const x = v.at('door_patio_leaf'); v.note(`screen at ${fmt(s.value)}, leaf ${xy(x)}`); await v.walk(P(7.7, 12.9), { reach: 0.4 }); v.need(-v.p.position.z > 12, v.here()); const out = v.here(); await v.walk(P(7.7, 10.6), { reach: 0.4 }); return `${out}, back at ${v.here()}`; });
} };
