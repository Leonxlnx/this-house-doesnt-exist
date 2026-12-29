// The evening of the film: for the last shot only, inside the page (shots_lead.mjs puts this text into "before"). Nothing of the app is changed, stop() puts everything back.
//   lamps   the app has four small lights without shadows for the whole house: they shone through the porch roof, changed hands and left half of the lamps dark. Here every lamp of the groups in `lamps`
//           shines, with its shadow: the picture is drawn once more in even light (that gives the colour of every surface), then one pass adds all lamps to it. The shadows are photographed once
//   sky     a sky of its own, drawn for every point: afterglow at the horizon, deep blue above, thin clouds, stars. Light of the day, haze, mirror pictures, exposure follow one list of times (keys)
// window.__dusk = { start(options), stop(), t }
window.__dusk?.stop();
window.__dusk = await (async () => {
  const P = sys.render.parts, R = sys.renderer, T = THREE, L = sys.lights, post = P.post;
  const F = await import('/src/render/fullscreen.js'), O = await import('/src/render/onepicture.js'), { LOOK } = await import('/src/render/config.js');
  const fs = new F.Fullscreen(R), TILE = 512, SIDE = 16, MAX = 42, FAR = 16, K = 1000, undo = [];
  const lerp = (a, b, k) => (Array.isArray(a) ? a.map((x, i) => x + (b[i] - x) * k) : a + (b - a) * k), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), world = (n) => n.getWorldPosition(new T.Vector3()), three = (p) => new T.Vector3(p[0], p[2], -p[1]);
  const own = (o, k, d) => { const had = Object.getOwnPropertyDescriptor(o, k); Object.defineProperty(o, k, { configurable: true, enumerable: true, ...d }); undo.push(() => { if (had) Object.defineProperty(o, k, had); else delete o[k]; }); };
  const put = (o, k, v) => { const was = o[k]; o[k] = v; undo.push(() => { o[k] = was; }); };
  let G = null, atlas = null, face = null, amb = null, opt = null, list = [], on = false, last = null, terms = new Array(27).fill(0), whiteT = null, wash = 1, busy = false;

  // ------------------------------------------------------------------ everything solid once more
  function draw(target, camera, light, main) {
    const hidden = [], sky = P.sky.mesh, seen = sky.visible, q = P.quick; for (const m of P.index.transparent) if (m.visible) { m.visible = false; hidden.push(m); }
    sky.visible = false; amb.intensity = light; R.setRenderTarget(target); R.clear(true, true, false); if (q) { q.solids = true; q.fresh = main; }
    busy = true; try { R.render(sys.scene, camera); } finally { busy = false; if (q) q.solids = q.fresh = false; amb.intensity = 0; sky.visible = seen; for (const m of hidden) m.visible = true; }
  }
  const depthOf = (w, h) => { const d = new T.DepthTexture(w, h, T.UnsignedIntType); d.minFilter = d.magFilter = T.NearestFilter; return d; };
  function room(w, h) { if (G && G.width === w && G.height === h) return; if (G) { G.depthTexture.dispose(); G.dispose(); } G = O.packed(w, h, depthOf(w, h), 'dusk colours'); R.initRenderTarget(G); }

  // ------------------------------------------------------------------ shadows: six views from every lamp, how far away the next thing is
  const keep = F.fsMaterial('dusk keep', 'uniform highp sampler2D uDepth; uniform vec2 uNF; void main() { float d = texelFetch( uDepth, ivec2( vUv * float( textureSize( uDepth, 0 ).x ) ), 0 ).r; o0 = vec4( d >= 1.0 ? 1000.0 : uNF.x * uNF.y / ( uNF.y - d * ( uNF.y - uNF.x ) ) ); }', { uDepth: { value: null }, uNF: { value: new T.Vector2() } });
  // the same order and directions as in the shader: +x -x +y -y +z -z, right and up of each
  const FACES = [[[1, 0, 0], [0, 0, -1], [0, 1, 0]], [[-1, 0, 0], [0, 0, 1], [0, 1, 0]], [[0, 1, 0], [1, 0, 0], [0, 0, 1]], [[0, -1, 0], [1, 0, 0], [0, 0, -1]], [[0, 0, 1], [1, 0, 0], [0, 1, 0]], [[0, 0, -1], [-1, 0, 0], [0, 1, 0]]].map((f) => f.map((v) => new T.Vector3(...v)));
  function shadows() {
    const cam = new T.PerspectiveCamera(90, 1, 0.05, FAR); cam.matrixAutoUpdate = false; cam.matrixWorldAutoUpdate = false;
    atlas ??= F.target(TILE * SIDE, TILE * SIDE, { format: T.RedFormat, type: T.HalfFloatType, filter: T.NearestFilter, name: 'dusk shadows' }); face ??= O.packed(TILE, TILE, depthOf(TILE, TILE), 'dusk face'); atlas.scissorTest = true;
    list.forEach((l, i) => {
      if (l.shadow === false) return; cam.near = l.near; cam.updateProjectionMatrix();
      FACES.forEach(([d, x, y], f) => {
        cam.matrixWorld.makeBasis(x, y, d.clone().negate()).setPosition(l.at); cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); draw(face, cam, 0, false);
        const n = i * 6 + f, X = (n % SIDE) * TILE, Y = Math.floor(n / SIDE) * TILE; atlas.viewport.set(X, Y, TILE, TILE); atlas.scissor.set(X, Y, TILE, TILE); keep.uniforms.uDepth.value = face.depthTexture; keep.uniforms.uNF.value.set(cam.near, cam.far); fs.render(keep, atlas);
      });
    });
    R.setRenderTarget(null);
  }

  // ------------------------------------------------------------------ all lamps in one pass
  const vecs = () => ({ value: Array.from({ length: MAX }, () => new T.Vector4()) });
  const shine = F.fsMaterial('dusk lamps', `${F.FS_COMMON}
uniform highp usampler2D uG; uniform highp sampler2D uDepth, uAtlas; uniform mat4 uBack; uniform mat3 uTurn; uniform vec3 uEye; uniform vec4 uA[ ${MAX} ], uB[ ${MAX} ], uC[ ${MAX} ], uD[ ${MAX} ]; uniform int uN; uniform float uSeed;      // uD: 1 = has a shadow | what it may light: 0 all, 1 only outdoors (lamps of rooms with light maps of their own), 2 only the porch, 3 only the two floors, 4 only the loft | cosine of the bright core of a cone
vec3 un( uint x, uint y ) { return vec3( x & 2047u, x >> 11 & 2047u, x >> 22 | ( y & 1u ) << 10 ) * exp2( float( int( y >> 1 & 63u ) - 41 ) ); }
float free( int n, vec3 v, float soft, float turn ) {          // v: from the lamp to the place
  vec3 a = abs( v ); int f; float z; vec2 p;
  if ( a.x > a.y && a.x > a.z ) { z = a.x; f = v.x > 0.0 ? 0 : 1; p = vec2( v.x > 0.0 ? - v.z : v.z, v.y ); }
  else if ( a.y > a.z ) { z = a.y; f = v.y > 0.0 ? 2 : 3; p = vec2( v.x, v.y > 0.0 ? v.z : - v.z ); }
  else { z = a.z; f = v.z > 0.0 ? 4 : 5; p = vec2( v.z > 0.0 ? v.x : - v.x, v.y ); }
  n = n * 6 + f; vec2 at = vec2( float( n % ${SIDE} ), float( n / ${SIDE} ) ) * ${TILE}.0, c = ( p / z * 0.5 + 0.5 ) * ${TILE}.0; float r = clamp( soft / z * 0.5 * ${TILE}.0, 1.1, 14.0 ), s = 0.0, want = z - 0.012 - 0.010 * z;
  for ( int i = 0; i < 14; i ++ ) { float q = sqrt( ( float( i ) + 0.5 ) / 14.0 ) * r, w = float( i ) * 2.39996 + turn; vec2 u = clamp( c + vec2( cos( w ), sin( w ) ) * q, vec2( 0.5 ), vec2( ${TILE - 0.5} ) ); s += step( want, texelFetch( uAtlas, ivec2( at + u ), 0 ).r ); }
  return s / 14.0;
}
void main() {
  ivec2 px = ivec2( gl_FragCoord.xy ); float d = texelFetch( uDepth, px, 0 ).r; if ( d >= 1.0 ) discard;
  uvec4 g = texelFetch( uG, px, 0 ); vec3 base = un( g.y, g.z >> 7 ) * ${(Math.PI / K).toFixed(8)}; if ( max3( base ) < 0.0005 ) discard; base = min( base, vec3( 0.95 ) );
  vec4 h = uBack * vec4( vUv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0 ); vec3 w = h.xyz / h.w, V = normalize( uEye - w );
  vec3 n = normalize( uTurn * octDecodeN( vec2( g.w & 255u, g.w >> 8 & 255u ) / 255.0 ) ); float rough = max( float( g.w >> 16 & 255u ) / 255.0, 0.12 ), al = rough * rough; al *= al;
  bool inside = ( w.z < - 0.03 && w.z > - 11.8 && w.x > 0.0 && w.x < 16.0 ) || ( w.z < - 1.25 && w.z > - 8.4 && w.x > 16.0 && w.x < 23.0 );
  float turn = 6.2831853 * fract( 52.9829189 * fract( dot( gl_FragCoord.xy + uSeed * 5.588238, vec2( 0.06711056, 0.00583715 ) ) ) ); vec3 sum = vec3( 0.0 );
  for ( int i = 0; i < uN; i ++ ) {
    vec3 l = uA[ i ].xyz - w; float q = dot( l, l ), far = uA[ i ].w; if ( q > far * far || max3( uB[ i ].rgb ) <= 0.0 ) continue;
    int kind = int( uD[ i ].y ); if ( ( kind == 1 && inside ) || ( kind == 3 && ( ! inside || w.y > 6.19 ) ) || ( kind == 4 && ( ! inside || w.y < 6.19 ) ) || ( kind == 2 && ! ( w.y < 3.0 && w.z < 3.0 && w.z > - 0.05 && w.x > 4.5 && w.x < 16.6 ) ) ) continue;
    float r = sqrt( q ); vec3 u = l / r; float nl = dot( n, u ); if ( nl <= 0.0 ) continue;
    float e = q / ( far * far ), fall = ( 1.0 - e * e ); fall = fall * fall / max( q, 0.0025 );
    if ( uC[ i ].w > - 1.5 ) { float c = dot( - u, uC[ i ].xyz ); fall *= smoothstep( uC[ i ].w, uD[ i ].z, c ); if ( fall <= 0.0 ) continue; }
    if ( uD[ i ].x > 0.5 ) { fall *= free( i, - l + n * 0.018, uB[ i ].w, turn ); if ( fall <= 0.0 ) continue; }
    vec3 m = normalize( u + V ); float nh = max( dot( n, m ), 0.0 ), k = nh * nh * ( al - 1.0 ) + 1.0, nv = max( dot( n, V ), 0.05 ), gl = 0.5 / ( nl * ( nv * 0.8 + 0.2 ) + nv * ( nl * 0.8 + 0.2 ) );
    sum += uB[ i ].rgb * ( nl * fall ) * ( base / PI + 0.04 * min( al / ( PI * k * k ) * gl, 6.0 ) );
  }
  o0 = vec4( min( sum, vec3( 60.0 ) ), 0.0 );
}`, { uG: { value: null }, uDepth: { value: null }, uAtlas: { value: null }, uBack: { value: new T.Matrix4() }, uTurn: { value: new T.Matrix3() }, uEye: { value: new T.Vector3() }, uA: vecs(), uB: vecs(), uC: vecs(), uD: vecs(), uN: { value: 0 }, uSeed: { value: 0 } }, {}, { blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendEquation: T.AddEquation, transparent: true });
  function add(to, camera, frame) {
    const u = shine.uniforms; u.uG.value = G.texture; u.uDepth.value = G.depthTexture; u.uAtlas.value = atlas.texture; u.uBack.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).invert(); u.uTurn.value.setFromMatrix4(camera.matrixWorld); u.uEye.value.setFromMatrixPosition(camera.matrixWorld); u.uSeed.value = frame % 61; u.uN.value = list.length;
    list.forEach((l, i) => { const p = level(l) * l.cd; u.uA.value[i].set(l.at.x, l.at.y, l.at.z, l.range); u.uB.value[i].set(l.color[0] * p, l.color[1] * p, l.color[2] * p, l.soft); u.uC.value[i].set(l.dir.x, l.dir.y, l.dir.z, l.cone ?? -2); u.uD.value[i].set(l.shadow === false ? 0 : 1, l.kind ?? 0, l.core ?? 1, 0); });
    fs.render(shine, to);
  }
  const level = (l) => { let x = 1; if (l.group) { x = L.group(l.group).level; x *= x; } return x * (l.when ? clamp((api.t - l.when[0]) / l.when[1]) ** 2 : 1); };
  /** Lamps of the house by their light empties; with(node, small) may change one, null leaves it out. More lamps as they are given. */
  function gather() {
    list = []; for (const id of opt.groups) for (const s of L.group(id).small) {
      const spot = s.kind === 'spot', l = { name: s.node.name, group: id, at: world(s.node), cd: s.cd, color: [s.color.r, s.color.g, s.color.b], range: 9, soft: 0.05, near: 0.05, dir: spot ? s.dir.clone().transformDirection(s.node.matrixWorld) : new T.Vector3(), cone: spot ? Math.cos(s.angle) : -2, core: spot ? Math.cos(s.angle * (1 - s.blend)) : 1 };
      let more = null; for (const [rule, x] of opt.change ?? []) if (new RegExp(rule).test(l.name) || rule === id) more = { ...more, ...x }; if (more?.out) continue; if (more?.times) l.cd *= more.times; if (more?.to) l.dir = three(more.to).normalize(); list.push({ ...l, ...more, dir: l.dir, cd: l.cd });
    }
    for (const x of opt.more ?? []) list.push({ range: 9, soft: 0.08, near: 0.05, color: [1.75, 0.86, 0.3], cone: -2, ...x, at: three(x.at), dir: x.dir ? three(x.dir).normalize() : new T.Vector3() });
    if (list.length > MAX) { console.warn(`dusk: ${list.length} lamps, ${MAX} places`); list.length = MAX; }
  }

  // ------------------------------------------------------------------ the sky
  const SKY = `layout(location = 1) out highp vec4 hlOut1; layout(location = 2) out highp vec4 hlOut2; varying vec3 vDir;
uniform vec3 uTop, uMid, uLow, uGlow, uLit, uShade; uniform vec4 uForm; uniform float uStars, uTime, uAll;      // uForm: compass of the glow (radians from north to east), width, height of the glow, cover of the clouds
float h2( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z ); }
float vn( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * f * ( f * ( f * 6.0 - 15.0 ) + 10.0 ); return mix( mix( h2( i ), h2( i + vec2( 1, 0 ) ), f.x ), mix( h2( i + vec2( 0, 1 ) ), h2( i + vec2( 1, 1 ) ), f.x ), f.y ); }
float fbm( vec2 p ) { float a = 0.5, s = 0.0; for ( int i = 0; i < 6; i ++ ) { s += a * vn( p ); p = mat2( 0.8, 0.6, - 0.6, 0.8 ) * p * 2.03 + 11.7; a *= 0.5; } return s; }
float h31( vec3 p ) { p = fract( p * 0.1031 ); p += dot( p, p.zyx + 31.32 ); return fract( ( p.x + p.y ) * p.z ); }
void main() {
  vec3 d = normalize( vDir ); float y = max( d.y, 0.0 ), az = atan( d.x, - d.z ) - uForm.x; az = atan( sin( az ), cos( az ) ); float near = exp( - pow( abs( az ) / uForm.y, 1.6 ) );
  vec3 c = mix( uMid, uTop, smoothstep( 0.12, 0.75, y ) ); c = mix( uLow, c, 1.0 - exp( - y / 0.10 ) );
  vec3 warm = mix( uGlow, uGlow * vec3( 0.95, 0.62, 0.62 ), smoothstep( 0.0, uForm.z * 1.6, y ) ); c += warm * near * exp( - y / uForm.z );
  if ( uForm.w > 0.0 && d.y > 0.0 ) {
    vec2 q = d.xz / ( d.y + 0.10 ); q = vec2( q.x * 0.34 + q.y * 0.10, q.y * 1.15 - q.x * 0.22 ) + vec2( uTime * 0.0035, 0.0 );
    float n = fbm( q * 1.35 + 0.9 * fbm( q * 0.8 + 4.0 ) + 2.6 ), k = smoothstep( 1.0 - uForm.w, 1.0 - uForm.w + 0.30, n ) * smoothstep( 0.015, 0.10, d.y ) * smoothstep( 0.95, 0.35, d.y );
    vec3 lit = mix( uShade, uLit, near * exp( - y / 0.30 ) ); c = mix( c, c * 0.45 + lit, 0.72 * k );
  }
  if ( uStars > 0.0 && d.y > 0.06 ) { vec3 i = floor( d * 230.0 ); float r = h31( i ), px = max( length( fwidth( d ) ) * 0.62, 1e-4 ); if ( r > 0.9965 ) c += uStars * vec3( 0.85, 0.92, 1.0 ) * smoothstep( 1.4, 0.3, length( d - normalize( i + 0.5 ) ) / px ) * ( 0.12 + pow( ( r - 0.9965 ) / 0.0035, 5.0 ) ) * smoothstep( 0.10, 0.5, d.y ); }
  // far woods at the edge of the world: between the trunks behind the house the horizon was a white hole
  float edge = 0.013 + 0.012 * vn( vec2( az * 21.0, 3.0 ) ) + 0.005 * vn( vec2( az * 130.0, 7.0 ) ), soft = max( fwidth( d.y ), 0.0006 ); c = mix( c, uLow * 0.05, smoothstep( edge + soft, edge - soft, d.y ) );
  gl_FragColor = vec4( c * uAll, 0.0 ); hlOut1 = vec4( 0.0 ); hlOut2 = vec4( 0.0 );
}`;
  const v3 = () => ({ value: new T.Vector3() }), skyM = new T.ShaderMaterial({ name: 'dusk sky', vertexShader: 'varying vec3 vDir; void main() { vDir = position; vec4 p = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1.0 ); gl_Position = p.xyww; }', fragmentShader: SKY, side: T.DoubleSide, depthWrite: false, fog: false, uniforms: { uTop: v3(), uMid: v3(), uLow: v3(), uGlow: v3(), uLit: v3(), uShade: v3(), uForm: { value: new T.Vector4() }, uStars: { value: 0 }, uTime: { value: 0 }, uAll: { value: 1 } } });
  skyM.userData.renderInternal = skyM.userData.hlOutputs = true;

  // ------------------------------------------------------------------ one list of times for everything
  const at = (t) => { const k = opt.keys; let i = 0; while (i < k.length - 2 && t > k[i + 1].t) i++; const a = k[i], b = k[i + 1], x = clamp((t - a.t) / (b.t - a.t)), out = {}; for (const n of Object.keys(a)) out[n] = n === 't' ? t : a[n].log || LOG.has(n) ? (Array.isArray(a[n]) ? a[n].map((v, j) => v * (b[n][j] / v) ** x) : a[n] * (b[n] / a[n]) ** x) : lerp(a[n], b[n], x); return out; };
  const LOG = new Set(['top', 'mid', 'low', 'glow', 'lit', 'shade', 'day', 'exposure', 'air']);      // colours of the sky and the haze: as the picture shows them (linear, 1 = white); here they are divided by the exposure
  function set(t) {
    const s = at(t), u = skyM.uniforms, d = sys.render.sky, sh = P.shared; now = s;
    for (const [n, k] of [['uTop', 'top'], ['uMid', 'mid'], ['uLow', 'low'], ['uGlow', 'glow'], ['uLit', 'lit'], ['uShade', 'shade']]) u[n].value.set(...s[k]); u.uForm.value.set(opt.glowAt * Math.PI / 180, opt.glowWide, opt.glowHigh, s.cover ?? 0); u.uStars.value = s.stars ?? 0; u.uTime.value = t; const e = 1 / s.exposure; u.uAll.value = e;
    d.daylight = s.day; d.tint.setRGB(...s.tint); sh.hlDaylight.value.set(...s.tint).multiplyScalar(s.day); sh.hlSunColor.value.set(0, 0, 0);
    terms = new Array(27).fill(0); for (let c = 0; c < 3; c++) { const up = 0.55 * s.top[c] + 0.45 * s.mid[c], low = s.low[c]; terms[c] = (0.62 * up + 0.38 * low) * opt.ground * e; terms[3 + c] = 0.42 * up * opt.ground * e; } sys.world.materials.setSky(terms); air = s.air.map((x) => x * e);
    for (const [m, h, full, w] of glass) { const l = L.group(h.group).level; h.strength = full * clamp((t - w[0]) / w[1]) ** 2; m.emissiveIntensity = h.strength * l * l; }
    post.presetEv = 0; post.dim = 1; post.settings.value = s.exposure; { const l = (s.low[0] + s.low[1] + s.low[2] + s.mid[0] + s.mid[1] + s.mid[2]) * e; first0 ||= l; mirror((l / first0) ** 1.1); }
  }
  let now = null, air = [0, 0, 0], first0 = 0, glass = [];
  // what panes and paint outdoors mirror was photographed in the first second: it gets darker with the sky, a little in every picture and not in steps
  function mirror(x) { const g = x / wash; if (Math.abs(g - 1) < 1e-5) return; if (!P.probes.array) return; const { probes } = P, S = probes.array.width; wash = x; probes.dimmer.uniforms.uGain.value = g; for (const layer of [0, 1, 2]) for (let l = 0; l <= 5; l++) { probes.array.viewport.set(0, 0, S >> l, S >> l); fs.render(probes.dimmer, probes.array, layer, l); } probes.array.viewport.set(0, 0, S, S); }
  /** One look of the camera for the whole shot: gains of the cone signals for a white of this colour (linear rgb). */
  function balance(rgb) {
    const M = [[0.31038, 0.61742, 0.07219], [0.15132, 0.76472, 0.08396], [0.02579, 0.13631, 0.83789]], y = rgb[0] * 0.2126 + rgb[1] * 0.7152 + rgb[2] * 0.0722, g = M.map((r) => 1 / r.reduce((a, x, i) => a + (x * rgb[i]) / y, 0));
    whiteT ??= new T.DataTexture(new Float32Array(4), 1, 1, T.RGBAFormat, T.FloatType); whiteT.image.data.set([...g, 0]); whiteT.minFilter = whiteT.magFilter = T.NearestFilter; whiteT.needsUpdate = true;
  }

  const api = {
    t: 0, get list() { return list; }, get now() { return now; }, get atlas() { return atlas; }, level,
    async start(options) {
      opt = options; on = true; api.t = 0; wash = 1; first0 = 0; for (const [k, v] of Object.entries(opt.look ?? {})) put(LOOK, k, v);
      put(sys.settings, 'smallLights', 0); put(sys.settings, 'smallSpots', 0); amb = new T.AmbientLight(0xffffff, 0); sys.scene.add(amb); undo.push(() => amb.removeFromParent());
      put(P.sky.mesh, 'material', skyM); balance(opt.white); own(post, 'white', { get: () => whiteT });
      const { outside, field, ao, probes } = P, out = outside.update, fld = field.update, first = ao.render, mix = ao.combine;
      own(outside, 'update', { writable: true, value: (c, l, s, ...a) => { const r = out.call(outside, c, l, terms, ...a), u = outside.uniforms.uAir.value; u.x = air[0]; u.y = air[1]; u.z = air[2]; u.w = opt.haze; return r; } });
      own(field, 'update', { writable: true, value: (c, s, n) => fld.call(field, c, terms, n) });
      own(probes, 'fade', { writable: true, value: () => false });
      own(ao, 'render', { writable: true, value: (main, camera, ...a) => { first.call(ao, main, camera, ...a); if (busy) return; room(main.depthTexture.image.width, main.depthTexture.image.height); draw(G, camera, K, true); } });
      own(ao, 'combine', { writable: true, value: (main, to, camera, ...a) => { mix.call(ao, main, to, camera, ...a); if (atlas && list.length) add(to, camera, sys.frame); } });
      // the clock of the shot: the seconds the house has lived since start()
      const step = L.update, has = Object.prototype.hasOwnProperty.call(L, 'update'); L.update = (dt) => { api.t += dt; set(api.t); step.call(L, dt); }; undo.push(() => { if (has) L.update = step; else delete L.update; });
      glass = []; for (const m of sys.world.materials.emitters) for (const [rule, k, x] of opt.glow ?? []) if (new RegExp(rule).test(`${m.name}|${m.userData.hs.group}`)) { const h = m.userData.hs; put(h, 'strength', h.strength * k); const l = L.group(h.group).level; put(m, 'emissiveIntensity', h.strength * l * l); if (x?.color) { const c = m.emissive.clone(); m.emissive.setRGB(...x.color); undo.push(() => m.emissive.copy(c)); } if (x?.when) glass.push([m, h, h.strength, x.when]); }
      for (const [room, top] of opt.reach ?? []) { const q = probes.list.find((x) => x.id === room); if (q) put(q.influence.max, 'y', top); }
      for (const t of sys.interact.registry.named('computer') ?? []) if (t.role === 'screen' && t.on) { t.on = false; undo.push(() => { t.on = true; }); } for (const t of sys.interact.registry.named('projector') ?? []) if (t.on) t.power(false);
      // the neighbours: which window is lit is drawn by lot, some are white or blue. Here always the same ones, all of them warm
      for (const w of sys.interact.registry.named('life_windows') ?? []) for (const h of w.homes ?? []) {
        const was = h.units.map((u) => [u.on, u.color, u.light]); let r = 11; for (const c of `${h.mesh.parent?.name}|${h.mesh.name}`) r = (r * 31 + c.charCodeAt(0)) >>> 0; const dice = () => { r = (r * 1664525 + 1013904223) >>> 0; return r / 4294967296; };
        for (const u of h.units) { u.on = dice() < (opt.homes ?? 0.35); u.color = [1, 0.56, 0.25]; u.light = 0.35 + 0.45 * dice(); w.paint(h, u, u.light); } w.sort(h); undo.push(() => { h.units.forEach((u, i) => { [u.on, u.color, u.light] = was[i]; w.paint(h, u, u.light); }); w.sort(h); });
      }
      set(0); for (const m of opt.hide ?? []) sys.scene.traverse((o) => { if (o.name && new RegExp(m).test(o.name) && o.visible) put(o, 'visible', false); });
      const e = opt.whole; house.aim(e.pos, e.look, e.fov); probes.captureSky(); probes.invalidate(); await house.converge(1); probes.flush(sys.camera, 30); await house.converge(2);      // the pictures of all rooms anew: the windows of the office mirrored the afternoon
      const run = probes.update; own(probes, 'update', { writable: true, value: (c, n, q) => run.call(probes, c, 0, q) });
      sys.scene.updateMatrixWorld(true); gather(); shadows(); return list.map((l) => l.name);
    },
    stop() {
      if (!on) return; on = false; for (const f of undo.splice(0).reverse()) f(); for (const x of [G?.depthTexture, G, face?.depthTexture, face, atlas, whiteT]) x?.dispose(); G = atlas = face = whiteT = null; list = [];
      post.settings.value = 0; P.probes.captureSky(); P.probes.invalidate();
    },
    again() { gather(); shadows(); }, set,
  };
  return api;
})();
