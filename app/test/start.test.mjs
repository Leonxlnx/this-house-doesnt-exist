// The start: build/start/rapier.wasm holds the very bytes that the package carries as text, and Rapier runs with what index.html has had translated before (src/main.js, loadRapier). node app/test/start.test.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const APP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'); let bad = 0; const ok = (name, yes, note = '') => { console.log(`${yes ? 'ok  ' : 'FAIL'} ${name} ${note}`); if (!yes) bad++; }, sleep = (ms) => new Promise((r) => setTimeout(r, ms));
{
  const lib = fs.readFileSync(path.join(APP, 'node_modules/@dimforge/rapier3d-compat/dist/rapier.mjs'), 'utf8'), i = lib.indexOf('toByteArray("AGFzb') + 13, text = Buffer.from(lib.slice(i, lib.indexOf('"', i)), 'base64'), f = path.join(APP, '../build/start/rapier.wasm');
  if (!fs.existsSync(f)) console.log('skip build/start/rapier.wasm is not there (node app/small.mjs makes it): the page takes the text'); else ok('the machine code beside the page is that of the package', fs.readFileSync(f).equals(text), `${text.length} bytes`);
  const m = new WebAssembly.Module(text), R = await import('@dimforge/rapier3d-compat'), own = WebAssembly.instantiate; let used = 0; WebAssembly.instantiate = (what, imports) => (what?.byteLength === text.length ? (used++, own.call(WebAssembly, m, imports)) : own.call(WebAssembly, what, imports)); try { await (R.default?.init ?? R.init)(); } finally { WebAssembly.instantiate = own; }
  const X = R.default?.World ? R.default : R, w = new X.World({ x: 0, y: -9.81, z: 0 }), b = w.createRigidBody(X.RigidBodyDesc.dynamic().setTranslation(0, 1, 0)); w.createCollider(X.ColliderDesc.ball(0.1), b); for (let k = 0; k < 10; k++) w.step(); ok('Rapier runs with code that was translated beforehand', used === 1 && b.translation().y < 0.95, `${b.translation().y.toFixed(3)} m`);
}
console.log(bad ? `${bad} FAILED` : 'all ok'); process.exit(bad ? 1 : 0);
