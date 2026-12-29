// The sky: an HDR photo (build/manifest.json sky.hdr) for the afternoon, a computed atmosphere with clouds for the
// evening, the night and whenever there is no photo. Both end up in equirect textures, the dome cross-fades two of them.
import * as THREE from 'three';
import { fsMaterial, target } from './fullscreen.js';
import { SUN_TAN } from './config.js';

const UV = /* glsl */`
vec2 skyUv( vec3 d ) { return vec2( atan( d.z, d.x ) * 0.15915494 + 0.5, asin( clamp( d.y, -1.0, 1.0 ) ) * 0.31830989 + 0.5 ); }
`;

// Single scattering through air, haze and ozone, a constant for the light scattered more than once, and one cloud layer.
const ATMOSPHERE = /* glsl */`
uniform vec3 uSunDir;
uniform vec3 uSunE;          // irradiance above the atmosphere
uniform vec3 uGlow;          // light of the night sky
uniform vec3 uGround;
uniform float uCloud;        // cover 0..1
uniform float uDim;          // light of the clouds: at night they were brighter than every house
uniform float uSeed;
uniform ivec4 uSteps;       // 8 towards the sun, 28 through the air, 28 through the clouds, 6 sizes of noise. Not as numbers in the text: Direct3D writes a loop with a known end out, 28 x 8 and 28 x 24 of them, and needed 6 s for it, and the card 6 more at the first draw
const float RE = 6360e3, RA = 6460e3, HR = 8000.0, HM = 1200.0;
const vec3 BR = vec3( 5.802e-6, 13.558e-6, 33.1e-6 ), BO = vec3( 0.650e-6, 1.881e-6, 0.085e-6 );
const float BM = 3.0e-6, BMA = 3.5e-6;
#define PI 3.14159265359
float sphere( vec3 o, vec3 d, float r ) { float b = dot( o, d ), c = dot( o, o ) - r * r, h = b * b - c; return h < 0.0 ? -1.0 : -b + sqrt( h ); }
bool hitsGround( vec3 o, vec3 d ) { float b = dot( o, d ), c = dot( o, o ) - RE * RE, h = b * b - c; return h > 0.0 && -b - sqrt( h ) > 0.0; }
vec3 density( float h ) { return vec3( exp( -h / HR ), exp( -h / HM ), max( 0.0, 1.0 - abs( h - 25e3 ) / 15e3 ) ); }
vec3 extinct( vec3 od ) { return exp( -( BR * od.x + BMA * od.y + BO * od.z ) ); }
vec3 opticalToSun( vec3 p ) {
  float t = sphere( p, uSunDir, RA ); vec3 od = vec3( 0.0 ); int N = uSteps.x;
  for ( int i = 0; i < N; i ++ ) { vec3 q = p + uSunDir * t * ( float( i ) + 0.5 ) / float( N ); od += density( length( q ) - RE ); }
  return od * t / float( N );
}
vec3 sunAt( vec3 p ) { return hitsGround( p, uSunDir ) ? vec3( 0.0 ) : uSunE * extinct( opticalToSun( p ) ); }
vec3 atmosphere( vec3 d, out vec3 trans ) {
  vec3 o = vec3( 0.0, RE + 60.0, 0.0 );
  float t = sphere( o, d, RA ); int N = uSteps.y;
  float mu = dot( d, uSunDir ), g = 0.78;
  float pr = 3.0 / ( 16.0 * PI ) * ( 1.0 + mu * mu );
  float pm = 3.0 / ( 8.0 * PI ) * ( 1.0 - g * g ) * ( 1.0 + mu * mu ) / ( ( 2.0 + g * g ) * pow( 1.0 + g * g - 2.0 * g * mu, 1.5 ) );
  vec3 many = 0.07 * uSunE * extinct( opticalToSun( vec3( 0.0, RE + 9000.0, 0.0 ) ) * 0.6 ) * max( uSunDir.y + 0.12, 0.0 );
  vec3 od = vec3( 0.0 ), sum = vec3( 0.0 ), ms = vec3( 0.0 ); float last = 0.0;
  for ( int i = 0; i < N; i ++ ) {
    float a = ( float( i ) + 0.5 ) / float( N ), e = ( float( i ) + 1.0 ) / float( N );
    float s = t * a * a, next = t * e * e, ds = next - last; last = next;
    vec3 p = o + d * s, k = density( length( p ) - RE );
    vec3 T = extinct( od + k * ds * 0.5 ); od += k * ds;
    vec3 L = sunAt( p );
    sum += T * L * ( BR * k.x * pr + BM * k.y * pm ) * ds;
    ms += T * ( BR * k.x + BM * k.y ) * ds * many;
  }
  trans = extinct( od );
  return sum + ms;
}
float hash( vec3 p ) { p = fract( p * vec3( 0.1031, 0.1030, 0.0973 ) ); p += dot( p, p.yxz + 33.33 ); return fract( ( p.x + p.y ) * p.z ); }
float noise( vec3 p ) {
  vec3 i = floor( p ), f = fract( p ); f = f * f * f * ( f * ( f * 6.0 - 15.0 ) + 10.0 );
  return mix( mix( mix( hash( i ), hash( i + vec3( 1, 0, 0 ) ), f.x ), mix( hash( i + vec3( 0, 1, 0 ) ), hash( i + vec3( 1, 1, 0 ) ), f.x ), f.y ),
    mix( mix( hash( i + vec3( 0, 0, 1 ) ), hash( i + vec3( 1, 0, 1 ) ), f.x ), mix( hash( i + vec3( 0, 1, 1 ) ), hash( i + vec3( 1, 1, 1 ) ), f.x ), f.y ), f.z );
}
float fbm( vec3 p, int n ) { float a = 0.5, s = 0.0; for ( int i = 0; i < n; i ++ ) { s += a * noise( p ); p = p * 2.03 + vec3( 17.1, 9.2, 5.3 ); a *= 0.5; } return s; }
float cloud( vec3 p, int n ) {
  vec3 q = p / 1500.0 + uSeed;
  float base = fbm( q * vec3( 1.0, 1.6, 1.0 ) + 0.35 * fbm( q * 2.3, uSteps.w - 3 ), n );
  float h = clamp( ( p.y - 1500.0 ) / 900.0, 0.0, 1.0 );
  return clamp( ( base - ( 1.0 - uCloud ) * 0.62 - 0.09 - 0.22 * h * h ) * 5.0, 0.0, 1.0 ) * smoothstep( 0.0, 0.12, h ) * smoothstep( 1.0, 0.75, h );
}
void main() {
  float az = ( vUv.x - 0.5 ) * 2.0 * PI, el = ( vUv.y - 0.5 ) * PI;
  vec3 d = vec3( cos( az ) * cos( el ), sin( el ), sin( az ) * cos( el ) );
  vec3 up = normalize( vec3( d.x, max( d.y, 0.004 ), d.z ) ), T;
  vec3 c = atmosphere( up, T );
  c += uGlow * ( 0.6 + 1.4 * pow( 1.0 - max( d.y, 0.0 ), 5.0 ) );
  if ( d.y > 0.02 && uCloud > 0.0 ) {
    // light from the whole sky: overhead, on the side of the sun and away from it
    vec3 zen, tz, flat_ = normalize( vec3( uSunDir.x, 0.0, uSunDir.z ) );
    zen = 0.45 * atmosphere( vec3( 0.0, 1.0, 0.0 ), tz ) + 0.25 * atmosphere( normalize( flat_ + vec3( 0.0, 0.35, 0.0 ) ), tz ) + 0.3 * atmosphere( normalize( vec3( 0.0, 0.35, 0.0 ) - flat_ ), tz ) + uGlow;
    vec3 sun = sunAt( vec3( 0.0, RE + 1900.0, 0.0 ) );
    float mu = dot( d, uSunDir ), ph = 0.5 + 0.5 * pow( max( mu, 0.0 ), 3.0 ) + 1.6 * pow( max( mu, 0.0 ), 24.0 );
    float t0 = 1500.0 / d.y, t1 = 2400.0 / d.y, fade = smoothstep( 0.02, 0.12, d.y ), tr = 1.0; vec3 sc = vec3( 0.0 ); int N = uSteps.z;
    float shift = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );          // every point begins at another depth: with the same one the layers lay in the clouds as stripes
    float ds = ( t1 - t0 ) / float( N );
    for ( int i = 0; i < N; i ++ ) {
      vec3 p = d * ( t0 + ( float( i ) + shift ) * ds ); float k = cloud( p, uSteps.w );
      if ( k > 0.002 ) {
        float od = 0.0; for ( int j = 1; j <= uSteps.w - 3; j ++ ) od += cloud( p + uSunDir * float( j * j ) * 60.0, uSteps.w - 2 ) * float( 2 * j - 1 ) * 60.0;
        float sig = 0.011, a = exp( -k * sig * min( ds, 220.0 ) ), h = clamp( ( p.y - 1500.0 ) / 900.0, 0.0, 1.0 );
        // light that was scattered once, a few times and very often: thick clouds stay bright inside
        vec3 L = sun * ( exp( -od * sig ) * 0.6 * ph + exp( -od * sig * 0.2 ) * 0.3 + exp( -od * sig * 0.03 ) * 0.28 ) / PI + ( zen * ( 0.9 + 0.6 * h ) + uGround * 0.5 * ( 1.0 - h ) );
        sc += tr * ( 1.0 - a ) * L * uDim; tr *= a;
      }
      if ( tr < 0.01 ) break;
    }
    // the air in front of the clouds: takes a little blue away and adds its own part of the sky light
    vec3 front = extinct( vec3( 0.91, 0.53, 0.0 ) * min( t0, 60000.0 ) );
    c = mix( c, c * tr + sc * front + ( 1.0 - tr ) * c * ( 1.0 - front ) / max( vec3( 1.0 ) - T, vec3( 0.02 ) ), fade );
  }
  if ( d.y < 0.0 ) c = mix( c, uGround, smoothstep( 0.0, 0.05, -d.y ) );
  // single scattering in three wavelengths comes out too violet
  c = mix( vec3( dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ) ), c, 0.84 ) * vec3( 0.93, 1.05, 0.95 );
  o0 = vec4( max( c, vec3( 0.0 ) ), 1.0 );
}
`;

/** Light of the photo of the sky in the form of irradiance(), as it was read on 27 Dec: what stands outdoors has it until the photo is there. */
const DAY = Object.assign(new Array(27).fill(0), { 0: 0.30, 1: 0.44, 2: 0.72 });

const DOME_VERT = /* glsl */`
varying vec3 vDir;
void main() {
  vDir = position;
  vec4 p = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1.0 );
  gl_Position = p.xyww;
}
`;

const DOME_FRAG = /* glsl */`
layout(location = 1) out highp vec4 hlOut1;
layout(location = 2) out highp vec4 hlOut2;
uniform highp sampler2D uA;
uniform highp sampler2D uB;
uniform vec4 uGainA;      // rgb gain, w = rotation about the vertical axis
uniform vec4 uGainB;
uniform vec2 uPhoto;      // 1 = this one is the photo
uniform float uMix;
uniform float uStars;
uniform vec3 hlSunDir;
uniform vec3 hlSunColor;
uniform float uDisc;
uniform float hlMode;
varying vec3 vDir;
${UV}
vec3 turn( vec3 d, float a ) { float c = cos( a ), s = sin( a ); return vec3( c * d.x + s * d.z, d.y, -s * d.x + c * d.z ); }
// the photo is more violet than a phone shows a summer sky (Lab hue 279 instead of 270), and its clouds are beige with a touch of pink: through a window, softened as everything out there, that looked painted.
// They become white, their undersides a cool grey. The glow round the sun stays, and the probes take their light from the photo as it is (hlMode)
vec3 summer( vec3 c, float on ) {
  c += on * max( c.b - min( c.r, c.g ), 0.0 ) * vec3( -0.03, 0.08, 0.0 ); if ( hlMode > 0.5 ) return c;
  float w = max( c.r - c.b, 0.0 ), pink = max( 0.5 * ( c.r + c.b ) - c.g, 0.0 ), calm = on * ( 1.0 - smoothstep( 0.25, 0.55, w / max( c.r, 1e-5 ) ) ) * ( 1.0 - smoothstep( 1.1, 1.35, c.b / max( c.r, 1e-5 ) ) ); return c + calm * ( w * vec3( -0.55, -0.10, 0.45 ) + pink * vec3( -0.4, 0.8, -0.2 ) );
}
float h31( vec3 p ) { p = fract( p * 0.1031 ); p += dot( p, p.zyx + 31.32 ); return fract( ( p.x + p.y ) * p.z ); }
void main() {
  vec3 d = normalize( vDir ), c = vec3( 0.0 );
  if ( uMix < 0.999 ) c += ( 1.0 - uMix ) * summer( textureLod( uA, skyUv( turn( d, uGainA.w ) ), 0.0 ).rgb * uGainA.rgb, uPhoto.x );
  if ( uMix > 0.001 ) c += uMix * summer( textureLod( uB, skyUv( turn( d, uGainB.w ) ), 0.0 ).rgb * uGainB.rgb, uPhoto.y );
  if ( hlMode < 0.5 ) {
    if ( uStars > 0.0 && d.y > 0.0 ) {
      // a point of light about two pixels wide on every screen: with a fixed size (0.23 degrees, half a moon) the stars were white balls
      vec3 i = floor( d * 210.0 ); float r = h31( i ), px = max( length( fwidth( d ) ) * 0.71, 1e-4 );
      if ( r > 0.994 ) c += uStars * smoothstep( 1.4, 0.3, length( d - normalize( i + 0.5 ) ) / px ) * ( 0.02 + pow( ( r - 0.994 ) / 0.006, 8.0 ) ) * 0.05 * smoothstep( 0.0, 0.3, d.y );
    }
    float a = length( cross( d, hlSunDir ) );
    if ( dot( d, hlSunDir ) > 0.0 ) c += hlSunColor * uDisc * smoothstep( ${(SUN_TAN * 1.06).toFixed(6)}, ${(SUN_TAN * 0.94).toFixed(6)}, a );
    c = min( c, vec3( 2000.0 ) );
  } else c = min( c, vec3( 24.0 ) );
  gl_FragColor = vec4( c, 0.0 );
  hlOut1 = vec4( 0.0 );
  hlOut2 = vec4( 0.0 );
}
`;

export class Sky {
  constructor(renderer, fs, shared) {
    this.renderer = renderer; this.fs = fs;
    this.computed = new Map();        // preset name -> render target
    this.photo = null; this.photoGain = 1; this.photoTurn = 0; this.coming = false; this.waits = { A: false, B: false };      // coming: the photo is on its way, a plain sky stands in (waits: in this slot)
    this.plain = new THREE.DataTexture(new Float32Array([0.30, 0.44, 0.72, 1]), 1, 1, THREE.RGBAFormat, THREE.FloatType); this.plain.needsUpdate = true; this.day = DAY;
    const black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); black.needsUpdate = true;
    this.uniforms = {
      uA: { value: black }, uB: { value: black }, uGainA: { value: new THREE.Vector4(1, 1, 1, 0) }, uGainB: { value: new THREE.Vector4(1, 1, 1, 0) }, uPhoto: { value: new THREE.Vector2() },
      uMix: { value: 0 }, uStars: { value: 0 }, uDisc: { value: 300 }, hlSunDir: shared.hlSunDir, hlSunColor: shared.hlSunColor, hlMode: shared.hlMode,
    };
    this.material = new THREE.ShaderMaterial({ name: 'sky', vertexShader: DOME_VERT, fragmentShader: DOME_FRAG, uniforms: this.uniforms, side: THREE.DoubleSide, depthWrite: false, fog: false });
    this.material.userData.renderInternal = this.material.userData.hlOutputs = true;
    this.mesh = new THREE.Mesh(new THREE.IcosahedronGeometry(100, 2), this.material);
    this.mesh.name = 'sky';
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 1e6; this.mesh.castShadow = false; this.mesh.raycast = () => {};
    this.mesh.userData.renderInternal = true;
    this.atmosphere = fsMaterial('atmosphere', ATMOSPHERE, {
      uSunDir: { value: new THREE.Vector3(0, 1, 0) }, uSunE: { value: new THREE.Vector3(1, 1, 1) }, uGlow: { value: new THREE.Vector3() },
      uGround: { value: new THREE.Vector3() }, uCloud: { value: 0.4 }, uDim: { value: 1 }, uSeed: { value: 3.7 }, uSteps: { value: new Int32Array([8, 28, 28, 6]) },
    });
    this.shTarget = target(64, 32, { type: THREE.FloatType, filter: THREE.NearestFilter, name: 'skySh' });
    this.shMaterial = fsMaterial('skySh', /* glsl */`
      uniform highp sampler2D uA; uniform highp sampler2D uB; uniform vec4 uGainA; uniform vec4 uGainB; uniform float uMix;
      ${UV}
      vec3 turn( vec3 d, float a ) { float c = cos( a ), s = sin( a ); return vec3( c * d.x + s * d.z, d.y, -s * d.x + c * d.z ); }
      void main() {
        vec3 c = vec3( 0.0 );
        for ( int y = 0; y < 6; y ++ ) for ( int x = 0; x < 6; x ++ ) {
          vec2 uv = vUv + ( ( vec2( x, y ) + 0.5 ) / 6.0 - 0.5 ) / vec2( 64.0, 32.0 );
          float az = ( uv.x - 0.5 ) * 6.2831853, el = ( uv.y - 0.5 ) * 3.14159265;
          vec3 d = vec3( cos( az ) * cos( el ), sin( el ), sin( az ) * cos( el ) );
          c += min( mix( textureLod( uA, skyUv( turn( d, uGainA.w ) ), 0.0 ).rgb * uGainA.rgb, textureLod( uB, skyUv( turn( d, uGainB.w ) ), 0.0 ).rgb * uGainB.rgb, uMix ), vec3( 24.0 ) );
        }
        o0 = vec4( c / 36.0, 1.0 );
      }`, { uA: this.uniforms.uA, uB: this.uniforms.uB, uGainA: this.uniforms.uGainA, uGainB: this.uniforms.uGainB, uMix: this.uniforms.uMix });
  }

  /** Loads the photo. gain = strength used by the bake, turn = extra rotation in radians (Blender mapping node, Z). */
  async load(url, gain = 1, turn = 0) { this.coming = true; try { return await this.fetch(url, gain, turn); } catch (e) { console.warn('[render] the photo of the sky:', e.message ?? e); return null; } finally { this.coming = false; } }      // null: then the sky is computed

  async fetch(url, gain, turn) {
    const exr = /\.exr(\?|$)/i.test(url);
    const mod = exr ? await import('three/examples/jsm/loaders/EXRLoader.js') : await import('three/examples/jsm/loaders/HDRLoader.js');
    const loader = exr ? new mod.EXRLoader() : new mod.HDRLoader();
    loader.setDataType(THREE.HalfFloatType);
    const t = await loader.loadAsync(url);
    t.wrapS = THREE.RepeatWrapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.needsUpdate = true;
    this.photo = t; this.photoGain = gain; this.photoTurn = turn;
    return t;
  }

  /** Computes the atmosphere for a preset (cached). */
  compute(name, p, dir) {
    let rt = this.computed.get(name);
    if (rt) return rt.texture;
    rt = target(2048, 1024, { name: `sky-${name}` });
    rt.texture.wrapS = THREE.RepeatWrapping;
    const u = this.atmosphere.uniforms, night = p.stars > 0;
    u.uSunDir.value.copy(dir);
    // back from the light that arrives at the ground to the light above the air (rough, clear day)
    const air = 1 / Math.max(dir.y, 0.05), k = [0.055, 0.13, 0.30];
    u.uSunE.value.set(...p.sun.map((v, i) => v * Math.exp(Math.min(k[i] * air, 3.2)) * (night ? 0.55 : 1)));
    u.uGlow.value.set(...(night ? (p.glow ?? [0.00022, 0.00045, 0.0012]) : [0.002, 0.003, 0.006]));
    const down = p.sun.map((v) => v * Math.max(dir.y, 0.03) / Math.PI);
    u.uGround.value.set(down[0] * 0.16 + (night ? 0.0003 : p.sun[0] * 0.0045), down[1] * 0.16 + (night ? 0.0003 : p.sun[1] * 0.0055), down[2] * 0.11 + (night ? 0.0003 : p.sun[2] * 0.0045));
    u.uCloud.value = night ? 0.12 : name === 'evening' ? 0.2 : 0.38; u.uDim.value = night ? 0.3 : 1;
    this.fs.render(this.atmosphere, rt);
    this.computed.set(name, rt);
    return rt.texture;
  }

  /** Puts a preset into slot A or B of the dome. */
  setSlot(slot, name, preset, dir) {
    const photo = preset.day > 0.5 && this.photo, u = this.uniforms, gain = slot === 'A' ? u.uGainA.value : u.uGainB.value;
    // the photo follows Blender's equirect layout: u = 0.5 looks along Blender +X, u grows clockwise seen from above = three (x, z)
    const wait = !photo && preset.day > 0.5 && this.coming; this.waits[slot] = wait; if (wait) { (slot === 'A' ? u.uA : u.uB).value = this.plain; u.uPhoto.value[slot === 'A' ? 'x' : 'y'] = 0; gain.set(1, 1, 1, 0); return; }
    (slot === 'A' ? u.uA : u.uB).value = photo ? this.photo : this.compute(name, preset, dir);
    u.uPhoto.value[slot === 'A' ? 'x' : 'y'] = photo ? 1 : 0;
    const g = photo ? this.photoGain : preset.skyScale;
    gain.set(g, g, g, photo ? this.photoTurn : 0);
  }

  /** Sky light as 9 rgb coefficients: irradiance / pi in the polynomial form that src/world/shader.js uses. */
  irradiance() {
    if (this.waits[this.uniforms.uMix.value > 0.5 ? 'B' : 'A']) return new Float32Array(this.day);      // of the plain sky: nothing is drawn and read back for it, the page would stand still until the card has caught up
    this.fs.render(this.shMaterial, this.shTarget);
    const W = 64, H = 32, px = new Float32Array(W * H * 4), out = new Float32Array(27);
    this.renderer.readRenderTargetPixels(this.shTarget, 0, 0, W, H, px);
    const K = [0.282095, 0.488603, 0.488603, 0.488603, 1.092548, 1.092548, 0.315392, 1.092548, 0.546274], C = [1, 2 / 3, 2 / 3, 2 / 3, 0.25, 0.25, 0.25, 0.25, 0.25];
    for (let y = 0; y < H; y++) {
      const el = ((y + 0.5) / H - 0.5) * Math.PI, ce = Math.cos(el), dw = (2 * Math.PI / W) * (Math.PI / H) * ce;
      for (let x = 0; x < W; x++) {
        const az = ((x + 0.5) / W - 0.5) * 2 * Math.PI, X = Math.cos(az) * ce, Y = Math.sin(el), Z = Math.sin(az) * ce, i = (y * W + x) * 4;
        const b = [1, Y, Z, X, X * Y, Y * Z, 3 * Z * Z - 1, X * Z, X * X - Y * Y];
        for (let j = 0; j < 9; j++) { const w = b[j] * K[j] * K[j] * C[j] * dw; for (let c = 0; c < 3; c++) out[j * 3 + c] += px[i + c] * w; }
      }
    }
    return out;
  }
}
