// Out of the garage: big door up, down the driveway, back in, the door down again; then out by the front and over the lawn. Everything real.
import { fmt, place } from './visit.mjs';
export default { rooms: ['garage', 'ext_yard'], room: 'garage', async story(v) {
  const P = (x, y, z) => place(v.THREE, x, y, z), Z = v.floor(P(20.5, 6, 0.4)) ?? -0.4; await v.jumpTo(P(20.7, 6.4, Z), Math.PI); const low = () => v.box('door_garage_big_s0').min.y, still = async () => { let was = -9, n = 0; await v.until(() => { const l = low(); n = Math.abs(l - was) < 1e-4 ? n + 1 : 0; was = l; return n > 40; }, 6); };
  await v.step('big door up', async () => { await v.click('garage_wall_button_key'); await v.until(() => low() > Z + 1.9, 16); await still(); v.need(low() > Z + 1.8, `the lower edge is at ${fmt(low())}`); return `lower edge ${fmt(low())}`; });
  await v.step('walk out under the door and down the driveway', async () => { await v.walk(P(20.7, -2.5, Z), { reach: 0.5 }); v.need(-v.p.position.z < -1.5, v.here()); return v.here(); });
  await v.step('over the lawn beside it and back into the garage', async () => { await v.walk(P(17.5, -2.5, Z), { reach: 0.6 }); const o = v.here(); await v.walk(P(20.7, 5.4, Z), { reach: 0.5 }); return `${o}, back at ${v.here()}`; });
  await v.step('the door down again', async () => { await v.click('garage_wall_button_key'); await v.until(() => low() < Z + 0.05, 18); await v.seconds(1); v.need(low() < Z + 0.05, `the lower edge is at ${fmt(low())}`); return `${fmt(low() - Z)} m over the floor`; });
  await v.step('he cannot walk through the shut door', async () => { const a = v.here(); await v.jumpTo(P(20.7, 2.2, Z), Math.PI); v.key('KeyW', true); await v.seconds(1.5); v.key('KeyW', false); const y = -v.p.position.z; v.need(y > 0.2, `he is outside at ${v.here()}`); return `${a}, stopped at ${v.here()}`; });
} };
