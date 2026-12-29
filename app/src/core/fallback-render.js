// Simple renderer used only when src/render/index.js is missing or fails: sun with a shadow map, neutral tone curve, no post effects.
import * as THREE from 'three';

export function createFallbackRender(sys) {
  const r = new THREE.WebGLRenderer({ canvas: sys.canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: sys.shot });
  r.toneMapping = THREE.NeutralToneMapping; r.toneMappingExposure = 1; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
  sys.renderer = r; sys.scene.background = new THREE.Color(0.72, 0.84, 1.0);
  const sun = new THREE.DirectionalLight(0xfff0dd, 4), pos = new THREE.Vector3();
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 3; sun.shadow.normalBias = 0.02; sun.shadow.bias = -0.0002;
  Object.assign(sun.shadow.camera, { left: -11, right: 11, top: 11, bottom: -11, near: 1, far: 90 });
  sys.scene.add(sun, sun.target);
  const GLASS = /* glsl */`
    float hsNV = saturate( dot( geometryNormal, geometryViewDir ) ), hsF = 0.04 + 0.96 * pow( 1.0 - hsNV, 5.0 );
    diffuseColor.a = clamp( hsF * 1.6 + ( 1.0 - max3( uHsTint ) ) + roughness * 0.4, 0.0, 1.0 );
    outgoingLight = totalSpecular + totalEmissiveRadiance + hsIrr * uHsTint * ( roughness * 0.35 + hsF );`;
  sys.world.materials.addPatch({
    id: 'fallback', order: 50,
    fragment: (src, m) => (m.userData.hs.type === 'glass' || m.userData.hs.type === 'water' ? src.replace('// @hs:out', GLASS) : src)
      // without a reflection probe, glossy things reflect the light level of their place
      .replace('// @hs:specular', 'radiance += hsIrr * 0.8; clearcoatRadiance += hsIrr * 0.8;'),
  });
  let outdoors = 1;
  return {
    renderer: r, compileTarget: null,      // draws straight into the canvas
    resize(w, h, dpr) { r.setPixelRatio(dpr); r.setSize(w, h, false); },
    time(preset) { sun.intensity = preset === 'afternoon' ? 4 : preset === 'morning' ? 3.5 : preset === 'evening' ? 1.2 : 0.02; outdoors = preset === 'afternoon' || preset === 'morning' ? 1 : 1.8; },
    render() {
      r.toneMappingExposure = outdoors * (sys.world.current ? 3.2 : 1);      // no metering here, only two steps
      pos.copy(sys.camera.position); sun.target.position.set(Math.round(pos.x), 0, Math.round(pos.z));
      sun.position.copy(sun.target.position).addScaledVector(sys.world.toSun, 45);
      sun.updateMatrixWorld(); sun.target.updateMatrixWorld();
      r.render(sys.scene, sys.camera);
    },
  };
}
