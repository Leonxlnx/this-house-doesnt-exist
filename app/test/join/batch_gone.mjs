// The browser message GL_INVALID_OPERATION glMultiDrawElementsANGLE "texture format against sampler type": a glass batch that was thrown away was still drawn from
// the list of the transparent pass. And: shards that come loose after the first picture have to be drawn.
// node app/test/join/boot.mjs "rooms=f1_powder&room=f1_powder&no=audio,ui,fx" --frames 3 --script app/test/join/batch_gone.mjs      expected: both lines "ok", notes: 0
import * as THREE from '../../node_modules/three/build/three.module.js';
export default async ({ sys, say, frames }) => {
  const M = sys.world.materials, name = M.names().find((n) => M.typeOf(n) === 'glass'), at = sys.camera.position.clone().add(new THREE.Vector3(0, -0.3, -0.8).applyQuaternion(sys.camera.quaternion));
  const make = () => { const g = new THREE.BoxGeometry(0.1, 0.1, 0.004), m = new THREE.BatchedMesh(4, 24 * 4, 36 * 4, M.batched(M.get(name))); m.sortObjects = m.perObjectFrustumCulled = m.frustumCulled = false; m.castShadow = false; m.geo = m.addGeometry(g); m.put = (x) => { const i = m.addInstance(m.geo); m.setMatrixAt(i, new THREE.Matrix4().makeTranslation(at.x + x, at.y, at.z)); return i; }; return m; };
  let drawn = -1; const a = make(); a.onBeforeRender = function (...q) { THREE.BatchedMesh.prototype.onBeforeRender.apply(this, q); drawn = this._multiDrawCount; };
  a.put(0); sys.scene.add(a); await frames(3); const one = drawn; const i = a.put(0.1); a.put(0.2); await frames(2); const three = drawn; a.setVisibleAt(i, false); await frames(2); say(one === 1 && three === 3 && drawn === 2 ? 'ok   ' : 'FAIL ', 'shards added and taken out after the first picture:', one, three, drawn); a.removeFromParent(); a.dispose();
  const b = make(); b.put(0); b.layers.mask = 0; sys.scene.add(b); await frames(2); b.layers.mask = 1; b.removeFromParent(); b.dispose(); let ghost = 0; b.onBeforeRender = () => { ghost++; }; await frames(4); say(ghost ? 'FAIL ' : 'ok   ', 'a batch that was thrown away is drawn', ghost, 'times');
};
