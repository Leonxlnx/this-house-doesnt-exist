// Full-screen passes and render targets.
import * as THREE from 'three';

const VERT = /* glsl */`
in vec3 position;
out vec2 vUv;
void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4( position.xy, 0.0, 1.0 ); }
`;

const HEAD = /* glsl */`
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler2DArray;
precision highp sampler3D;
precision highp samplerCube;
in vec2 vUv;
`;

/** Every material made below, for prepare(). */
export const passes = [];

/**
 * Material of a full-screen pass. The fragment source declares its own `layout(location=n) out vec4 ...`
 * or uses `o0` (declared here when it does not contain "layout(").
 */
export function fsMaterial(name, fragment, uniforms = {}, defines = {}, extra = {}) {
  const out = fragment.includes('layout(') ? '' : 'layout(location = 0) out vec4 o0;\n';
  const m = new THREE.RawShaderMaterial({
    name, glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: HEAD + out + fragment,
    uniforms, defines, depthTest: false, depthWrite: false, blending: THREE.NoBlending, toneMapped: false, ...extra,
  });
  m.userData.renderInternal = m.userData.hlOutputs = true; passes.push(m);
  return m;
}

export class Fullscreen {
  constructor(renderer) {
    this.renderer = renderer;
    this.scene = new THREE.Scene();
    this.scene.matrixWorldAutoUpdate = false;
    this.camera = new THREE.Camera();
    this.camera.matrixWorldAutoUpdate = false;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), Infinity);
    this.mesh = new THREE.Mesh(g, null);
    this.mesh.frustumCulled = false;
    this.scene.children.push(this.mesh); this.prepared = new WeakMap();
    /** false: every pass goes through renderer.render(), as before ('?no=direct') */
    this.direct = typeof renderer.state?.useProgram === 'function' && typeof renderer.properties?.get === 'function';
    this.textures = null; this.corners = null; this.count = { direct: 0, whole: 0 };
  }

  /** Orders the shader of a pass without waiting for it: the driver builds many side by side on its threads, but one after the other when each is asked for by the picture that needs it. */
  prepare(material) {
    if (material.version === this.prepared.get(material)) return; this.prepared.set(material, material.version);
    this.mesh.material = material; this.renderer.compile(this.scene, this.camera);
  }

  /** Draws `material` into `target` (null = canvas). layer/mip address array layers, cube faces and mip levels. */
  render(material, target, layer = 0, mip = 0) {
    if (this.direct && this.triangle(material, target, layer, mip)) { this.count.direct++; return; }
    this.mesh.material = material; this.count.whole++;
    this.renderer.setRenderTarget(target, layer, mip);
    this.renderer.render(this.scene, this.camera);
  }

  /**
   * renderer.render() looks through a scene, sorts it, asks for lamps, shadows and the background, and does so about 40 times a picture for a single triangle. Here only what is left of
   * it: shader, numbers, pictures, draw. The first time a pass goes the long way, so that three.js makes its shader and its list of numbers. False: not possible now.
   */
  triangle(material, target, layer, mip) {
    const r = this.renderer, p = r.properties.get(material), list = p.uniformsList, program = p.currentProgram; if (!list || !program || p.__version !== material.version) return false;
    if (this.textures === null) { this.listen(program); return false; }
    const gl = r.getContext(), { textures } = this, U = p.uniforms; if (this.corners === null && !this.make(gl)) return false;
    if (program.hlPlain === undefined) { const at = program.getAttributes(), names = Object.keys(at); program.hlPlain = names.length === 1 && at.position?.location === 0; } if (!program.hlPlain) return false;
    r.setRenderTarget(target, layer, mip); r.state.useProgram(program.program); r.state.setMaterial(material, false); textures.resetTextureUnits();
    for (let i = 0, n = list.length; i < n; i++) { const u = list[i], v = U[u.id]; if (v.needsUpdate !== false) u.setValue(gl, v.value, textures); }
    // three.js believes that its own list of corners is still in place: it gets it back (the browser answers this from its own notes, without asking the card)
    const was = gl.getParameter(gl.VERTEX_ARRAY_BINDING); gl.bindVertexArray(this.corners); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(was);
    r.info.update(3, gl.TRIANGLES, 1); if (target !== null && mip === 0 && target.texture.generateMipmaps) textures.updateRenderTargetMipmap(target);
    return true;
  }
  make(gl) {
    const vao = gl.createVertexArray(), buffer = gl.createBuffer(), was = gl.getParameter(gl.VERTEX_ARRAY_BINDING), old = gl.getParameter(gl.ARRAY_BUFFER_BINDING); if (!vao || !buffer) return false;
    gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, buffer); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    gl.bindVertexArray(was); gl.bindBuffer(gl.ARRAY_BUFFER, old); this.corners = vao; return true;
  }
  /** What binds pictures inside three.js is not handed out, but it is among what the next upload of numbers is given: taken there, once. */
  listen(program) {
    const C = program.getUniforms().constructor, before = C.upload, me = this; if (typeof before !== 'function' || before.hlListens) return;
    const ear = (gl, seq, values, textures) => { if (typeof textures?.updateRenderTargetMipmap === 'function' && typeof textures.resetTextureUnits === 'function') me.textures = textures; else me.direct = false; if (C.upload === ear) C.upload = before; return before.call(C, gl, seq, values, textures); };
    ear.hlListens = true; C.upload = ear;
  }
}

/** Colour target without depth. */
export function target(w, h, { type = THREE.HalfFloatType, format = THREE.RGBAFormat, filter = THREE.LinearFilter, mips = false, count = 1, name = '' } = {}) {
  const rt = new THREE.WebGLRenderTarget(Math.max(1, w | 0), Math.max(1, h | 0), {
    type, format, count, depthBuffer: false, stencilBuffer: false, generateMipmaps: mips,
    minFilter: mips ? THREE.LinearMipmapLinearFilter : filter, magFilter: filter,
    wrapS: THREE.ClampToEdgeWrapping, wrapT: THREE.ClampToEdgeWrapping, colorSpace: THREE.NoColorSpace,
  });
  rt.textures.forEach((t, i) => { t.name = `${name}${count > 1 ? i : ''}`; });
  return rt;
}

/** Common GLSL for the full-screen passes. */
export const FS_COMMON = /* glsl */`
#define PI 3.14159265359
#define saturate(x) clamp(x, 0.0, 1.0)
float lum(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
float max3(vec3 c) { return max(c.r, max(c.g, c.b)); }
vec2 octWrap(vec2 v) { return (1.0 - abs(v.yx)) * vec2(v.x >= 0.0 ? 1.0 : -1.0, v.y >= 0.0 ? 1.0 : -1.0); }
vec3 octDecodeN(vec2 e) {               // view-space normal, z towards the viewer
  e = e * 2.0 - 1.0;
  vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y));
  if (n.z < 0.0) n.xy = octWrap(n.xy);
  return normalize(n);
}
`;

/** linear sRGB <-> cone signals (CAT16), white = 1, 1, 1. White balance there does not turn wood yellow, as plain rgb gains do. */
export const FS_CONES = /* glsl */`
const mat3 CONE = mat3( 0.31038, 0.15132, 0.02579,  0.61742, 0.76472, 0.13631,  0.07219, 0.08396, 0.83789 );
const mat3 UNCONE = mat3( 5.31302, -1.05213, 0.00761,  -4.28458, 2.17992, -0.22275,  -0.02844, -0.12779, 1.21514 );
`;

/** One mirrored ray, spread by the roughness (GGX without the longest tail, which would only be noise). V: from the eye, n: two random numbers. */
export const FS_REFLECT = /* glsl */`
vec3 roughReflect(vec3 V, vec3 N, float rough, vec2 n) {
  float a = max(rough * rough, 1e-4), c2 = (1.0 - n.x * 0.92) / (1.0 + (a * a - 1.0) * n.x * 0.92), s = sqrt(max(1.0 - c2, 0.0)), phi = n.y * 2.0 * PI;
  vec3 T = normalize(abs(N.z) < 0.9 ? cross(N, vec3(0.0, 0.0, 1.0)) : cross(N, vec3(1.0, 0.0, 0.0))), B = cross(N, T);
  vec3 R = reflect(V, normalize((T * cos(phi) + B * sin(phi)) * s + N * sqrt(c2)));
  return dot(R, N) < 0.02 ? normalize(R + N * (0.04 - dot(R, N))) : R;
}
`;
