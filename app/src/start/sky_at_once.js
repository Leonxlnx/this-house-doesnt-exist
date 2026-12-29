// The sky of the start as it will stay. render/sky.js begins with an HDR picture that the page reads (0.5 to 1.2 s in one piece) and, until that is there, with a computed sky (its program stands still for up to
// 6 s in the first draw) whose light is read back from the card. The build has all of it finished: the large picture as blocks for the card (sky.large) and its light as numbers (sky.sh, the same
// to 0.0007: build/t/fast_start/w/sh.mjs). So the photo lies ready before anybody asks for the time of day, and nothing is computed, read back or exchanged later. Evening and night are computed as ever.
import * as THREE from 'three';
import { ProbeVolume } from '../world/light.js';

/** Before the first sys.setTime(). false: this build or this card has no such picture, then everything goes the old way. */
export async function skyAtOnce(sys, world, idle = () => Promise.resolve(), longest = 8000) {
  const sky = sys.render?.parts?.sky, s = world.manifest?.sky, T = world.textures; if (!sky?.load || !sky.irradiance || !sky.uniforms?.uA || sky.photo || !s?.large || !s.sh || s.hdr === s.full || !T?.blocks || !T.lightmap) return false;
  const t0 = performance.now(), photo = await T.lightmap(s.large); if (sky.photo || performance.now() - t0 > longest) { photo.dispose(); return false; } photo.wrapS = THREE.RepeatWrapping; await idle(); sys.renderer.initTexture?.(photo); await idle();
  const terms = new ProbeVolume({ origin: [0, 0, 0], step: 1, count: [1, 1, 1], sh: s.sh, axes: 'blender', kind: 'radiance' }).sky, read = sky.irradiance;
  // the picture is in its place when load() returns, so there is nothing to put in order afterwards: whoever hangs something on it does not get it called a second time (it would take all pictures of the sky again)
  sky.load = (url, gain = 1, turn = 0) => { delete sky.load; sky.photo = photo; sky.photoGain = gain; sky.photoTurn = turn; return { then: () => Promise.resolve(photo) }; };
  sky.irradiance = () => { const u = sky.uniforms, shown = u.uMix.value > 0.5 ? u.uB.value : u.uA.value; return shown === photo && !sky.photoTurn ? Float32Array.from(terms, (v) => v * sky.photoGain) : read.call(sky); };
  s.hdr = s.full; return true;          // world/index.js sharpSky(): the large one is there already
}
