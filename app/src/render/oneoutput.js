// Room probes and mirrors are drawn into a target with three pictures, because the shaders of everything solid write three and Direct3D would build each of them once more for a target
// with one (glsl.js, hlOut1). What is seen through writes one, and WebGL refuses to draw it into three. So the first thing of the transparent part of such a pass is a
// triangle without a size that closes the second and third picture, and after the pass they are opened again.
import * as THREE from 'three';

export class OneOutput {
  constructor(renderer, scene) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)); g.boundingSphere = new THREE.Sphere();
    const m = new THREE.MeshBasicMaterial({ name: 'one output', transparent: true, colorWrite: false, depthWrite: false, depthTest: false }), o = (this.first = new THREE.Mesh(g, m)), gl = renderer.getContext();
    o.name = 'one output'; o.frustumCulled = false; o.visible = false; o.renderOrder = -1e9; o.userData.renderInternal = true; o.raycast = () => {};
    this.renderer = renderer; this.scene = scene; this.shut = false; this.one = [gl.COLOR_ATTACHMENT0, gl.NONE, gl.NONE]; this.three = [gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT0 + 1, gl.COLOR_ATTACHMENT0 + 2];
    o.onBeforeRender = () => { this.shut = true; gl.drawBuffers(this.one); }; scene.add(o); this.gl = gl;
  }
  /** The scene into the target that is set now, which has three pictures. */
  render(camera) {
    const { first, renderer, scene } = this; first.visible = true;
    try { renderer.render(scene, camera); } finally { first.visible = false; if (this.shut) { this.shut = false; this.gl.drawBuffers(this.three); } }
  }
}
