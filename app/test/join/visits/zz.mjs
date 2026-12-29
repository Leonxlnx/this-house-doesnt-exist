import { fmt } from './visit.mjs';
export default { rooms: [process.env.ROOM ?? 'f1_kitchen'], room: process.env.ROOM ?? 'f1_kitchen', async story(v) {
  const t = v.used; await v.seconds(3); v.say(`3 quiet seconds: ${fmt(v.used - t)} s of processor time, awake ${v.phys.active.size ?? v.phys.active.length}`);
} };
