// The instant house: every room as one small mesh with its baked light (build/instant, made by app/instant.mjs), drawn in one or two calls with one short shader. It stands before anything else of
// the program is there, and later wherever a real room has not come yet. No imports and plain WebGL2, so it works before three.js exists and on the very same context afterwards.
//   const I = createInstant({ gl }); await I.start(['f1_foyer', ...]);            // files, corners, pictures on the card
//   I.draw({ view, proj, eye, ids, mode: 'screen', dt })                           // straight to the canvas, with exposure, white balance and tone curve like render/post.js
//   I.draw({ view, proj, eye, ids, mode: 'targets' })                              // into the three pictures of the opaque pass (render/index.js), which are bound already
//   I.under(id)                                                                    // the real room begins to stand: this one a hand behind it
//   I.fade(id)                                                                     // the real room stands: this one goes away over it, grain by grain
// The state of the context is not put back: with three.js on it call renderer.resetState() afterwards. Numbers of light, look and curve are those of render/config.js (LOOK), handed over in `look`.
const STATE = /* glsl */`
uniform highp sampler2D uState; uniform vec4 uOpen; flat out vec4 vE; flat out vec3 vWhite;      // uOpen: brightness of a day outdoors, 1 = somebody is in a room
void state() { vec4 e = texelFetch( uState, ivec2( 0 ), 0 ); vWhite = texelFetch( uState, ivec2( 1, 0 ), 0 ).rgb; float stops = uOpen.y > 0.5 ? clamp( uOpen.z * ( log2( uOpen.x / max( e.y * 1.6, 1e-4 ) ) - uOpen.w ), 0.0, float( HELD ) ) : 0.0; vE = vec4( e.x, exp2( - stops ), min( stops, 1.0 ), stops ); }`;
const LUM = /* glsl */`float lum( vec3 c ) { return dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ); }
float ign( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( 0.06711056, 0.00583715 ) ) ) ); }
`;
/** From light to the picture, as render/post.js. */
const SHOWN = /* glsl */`uniform vec4 uTone, uCurve, uGrade; uniform vec2 uHeld; uniform float uRaw, uOut; flat in vec4 vE; flat in vec3 vWhite;
const mat3 CONE = mat3( 0.401288, -0.250268, -0.002079, 0.650173, 1.204414, 0.048952, -0.051461, 0.045854, 0.953127 );
const mat3 UNCONE = mat3( 1.862068, 0.387527, -0.015842, -1.011255, 0.621447, -0.034123, 0.149187, -0.008974, 1.049964 );
float curve( float x ) { x = 0.18 * pow( max( x, 0.0 ) / 0.18, uCurve.x ); float a = uCurve.y, w = ( uCurve.z - a ) / ( 1.0 - a ), t = ( x - a ) / ( 1.0 - a ); return x < a ? x : a + ( 1.0 - a ) * min( t * ( 1.0 + t / ( w * w ) ) / ( 1.0 + t ), 1.0 ); }
vec3 shown( vec3 c, float far ) {
  bool out_ = uOut > 0.5 && vE.y < 0.999;
  if ( out_ ) { float l = lum( c ); c *= vE.y * exp2( - uHeld.y * vE.z * max( log2( max( l, 1e-6 ) / uHeld.x ), 0.0 ) ); c = mix( c, vec3( lum( c ) ), 0.2 ); }
  c *= vE.x * uTone.x; float l = lum( c ), s = clamp( log2( max( l, 1e-6 ) ), -10.0, 8.0 ), stops = - min( uTone.y, max( ( s - uTone.z ) * uTone.w, 0.0 ) ); c *= exp2( stops );
  if ( ! out_ ) c = max( UNCONE * ( ( CONE * c ) * vWhite ), vec3( 0.0 ) );
  float top = max( c.r, max( c.g, c.b ) ), grey = lum( c ), pale = min( min( c.r, c.g ), c.b ) / max( top, 1e-6 ), blue = smoothstep( 0.0, 0.1, ( c.b - c.r ) / max( top, 1e-6 ) ), even = c.g / max( c.r, 1e-6 ), cream = smoothstep( 0.84, 0.92, even ) * ( 1.0 - smoothstep( 1.0, 1.08, even ) ), sat = 1.0 - pale, red = step( c.b, c.r );
  float tone = ( 1.0 - uGrade.x * smoothstep( 0.84, 0.92, even ) * ( 1.0 - smoothstep( 1.06, 1.2, even ) ) * ( 1.0 - smoothstep( 0.22, 0.5, sat ) ) ) * ( 1.0 - uGrade.y * smoothstep( 1.02, 1.2, even ) * smoothstep( 0.35, 0.7, sat ) ) * ( 1.0 + uGrade.z * red * ( 1.0 - smoothstep( 0.74, 0.86, even ) ) * smoothstep( 0.22, 0.4, sat ) * ( 1.0 - smoothstep( 0.7, 0.9, sat ) ) );
  c = max( mix( vec3( grey ), c, ( 1.0 + 0.15 * pale * ( 1.0 - 0.8 * max( blue, cream ) ) ) * ( 1.0 - 0.55 * blue * smoothstep( 0.55, 0.8, pale ) ) * tone * uGrade.w ), vec3( 0.0 ) ); c.r += ( c.g - c.r ) * 0.2 * smoothstep( 1.02, 1.2, even ) * smoothstep( 0.35, 0.7, sat ) * step( c.b, c.r );
  top = max( c.r, max( c.g, c.b ) ); float y = curve( top ); c = mix( c * ( y / max( top, 1e-6 ) ), vec3( curve( c.r ), curve( c.g ), curve( c.b ) ), 0.35 ); c = clamp( mix( c, vec3( y ), 1.0 - 1.0 / ( uCurve.w * max( top - y, 0.0 ) + 1.0 ) ), 0.0, 1.0 );
  c = mix( c * 12.92, 1.055 * pow( max( c, vec3( 0.0031308 ) ), vec3( 1.0 / 2.4 ) ) - 0.055, step( vec3( 0.0031308 ), c ) ); return c + ( ign( gl_FragCoord.yx + uSeed * 7.0 ) - 0.5 ) / 255.0;
}
`;
const VERT = (kind) => /* glsl */`#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
layout(location=0) in uvec4 aP; layout(location=1) in vec2 aN; layout(location=2) in vec2 aU; layout(location=3) in uvec2 aL;
uniform mat4 uVP; uniform vec3 uMin, uSpan, uEye; uniform float uOver; uniform sampler2D uTab;
out vec3 vW, vN; out vec2 vU; centroid out vec3 vL; centroid out vec2 vM; flat out vec4 vT, vK, vX;
${kind === 'targets' ? '' : STATE}
void main() {
  ${kind === 'targets' ? '' : 'state();'}
  vec3 w = uMin + vec3( aP.xyz ) * ( uSpan / 65535.0 ); vW = w;
  vec3 n = vec3( aN.x, 1.0 - abs( aN.x ) - abs( aN.y ), aN.y ); if ( n.y < 0.0 ) n.xz = ( 1.0 - abs( n.zx ) ) * vec2( n.x >= 0.0 ? 1.0 : - 1.0, n.z >= 0.0 ? 1.0 : - 1.0 ); vN = n;
  int m = int( aP.w & 16383u ); vec4 a = texelFetch( uTab, ivec2( 0, m ), 0 ), b = texelFetch( uTab, ivec2( 1, m ), 0 ), c = texelFetch( uTab, ivec2( 2, m ), 0 );
  vT = a; vK = b; vX = vec4( c.y, c.z, c.w, ( aP.w & 32768u ) == 0u ? 0.0 : ( aP.w & 16384u ) == 0u ? 1.0 : 0.7 ); vU = aU * c.x;
  if ( ( aP.w & 32768u ) != 0u ) { uint q = aL.x | ( aL.y << 16u ); vL = vec3( q & 511u, ( q >> 9u ) & 511u, ( q >> 18u ) & 511u ) * exp2( float( q >> 27u ) - 24.0 ); vM = vec2( 0.0 ); } else { vL = vec3( 0.0 ); vM = vec2( aL ) / 65535.0; }
  if ( uOver != 0.0 ) { vec3 d = w - uEye; w = uEye + d * ( 1.0 - uOver * 0.003 - uOver * 0.004 / max( length( d ), 0.1 ) ); }
  gl_Position = uVP * vec4( w, 1.0 );
}`;
const FRAG = (kind) => /* glsl */`#version 300 es
precision highp float; precision highp int; precision highp sampler2D; precision mediump sampler2DArray; precision highp sampler2DShadow;
in vec3 vW, vN; in vec2 vU; centroid in vec3 vL; centroid in vec2 vM; flat in vec4 vT, vK, vX;
uniform sampler2DArray uT0, uT1, uT2; uniform sampler2D uLight; uniform sampler2DShadow uSun0, uSun1;
uniform vec3 uEye, uDay, uSunDir, uSunCol, uSX, uSY; uniform vec4 uS0, uS1; uniform vec2 uDeep; uniform float uFade, uSeed, uSuns; uniform mat4 uV; uniform samplerCube uRoom, uRoomL, uRoomH; uniform vec4 uLPos, uHPos; uniform vec2 uEdge; uniform vec4 uRMin; uniform vec3 uRMax, uRPos;      // what the room mirrors: its photograph, its walls (w: 1 = has walls, 0 = open air, -1 = no photograph yet), where it was taken. L, H: those of the open rooms beside it (w: 1 = there is one), uEdge: x where they begin
${kind === 'targets' ? 'layout(location = 0) out highp vec4 pc_fragColor; layout(location = 1) out highp vec4 hlOut1; layout(location = 2) out highp vec4 hlOut2;' : 'layout(location=0) out vec4 o0;'}
${LUM}${kind === 'targets' ? '' : SHOWN}vec3 mirror( samplerCube T, vec3 from, vec3 R, float rough ) {
  vec3 d = R; float rr = rough;
  if ( uRMin.w > 0.5 ) { vec3 s = vec3( R.x < 0.0 ? -1.0 : 1.0, R.y < 0.0 ? -1.0 : 1.0, R.z < 0.0 ? -1.0 : 1.0 ), inv = s / max( abs( R ), vec3( 1e-5 ) ), m = max( ( uRMax - vW ) * inv, ( uRMin.xyz - vW ) * inv ), h; float t = max( min( min( m.x, m.y ), m.z ), 0.0 ); h = vW + R * t - from; float dc = max( length( h ), 1e-3 ); rr = mix( min( rough * t / dc, rough ), rough, rough ); d = normalize( mix( h / dc, R, rough * rough ) ); }
  return textureLod( T, d, 4.0 * clamp( rr * ( 2.0 - rr ), 0.0, 1.0 ) ).rgb * uDay;
}
float shade( sampler2DShadow s, vec3 p, vec4 b, float size, float bias, out float inside ) {
  vec2 q = ( vec2( dot( p, uSX ), dot( p, uSY ) ) - b.xy ) * b.zw, e = min( q, 1.0 - q ); inside = min( e.x, e.y ) > 0.004 ? 1.0 : 0.0; if ( inside < 0.5 ) return 1.0;
  float z = ( dot( p, uSunDir ) - uDeep.x ) / ( uDeep.y - uDeep.x ) + bias; vec2 t = vec2( 0.9 / size );
  return 0.25 * ( texture( s, vec3( q + t * vec2( -0.5, -1.0 ), z ) ) + texture( s, vec3( q + t * vec2( 1.0, -0.5 ), z ) ) + texture( s, vec3( q + t * vec2( 0.5, 1.0 ), z ) ) + texture( s, vec3( q + t * vec2( -1.0, 0.5 ), z ) ) );
}
void main() {
  if ( uFade < 0.999 && ign( gl_FragCoord.xy + uSeed * 5.588 ) >= uFade ) discard;
  vec3 base = vT.rgb; vec2 dx = dFdx( vU ), dy = dFdy( vU );
  if ( vK.w >= 0.0 ) { float t = floor( vK.w / 256.0 ), l = vK.w - t * 256.0; vec4 c = t < 0.5 ? textureGrad( uT0, vec3( vU, l ), dx, dy ) : t < 1.5 ? textureGrad( uT1, vec3( vU, l ), dx, dy ) : textureGrad( uT2, vec3( vU, l ), dx, dy ); if ( vX.z > 0.5 ) { if ( c.a < 0.42 ) discard; c.rgb /= max( c.a, 0.3 ); } base *= c.rgb; }
  vec3 V = uEye - vW; float far = length( V ); V /= far; vec3 n = normalize( vN ); if ( dot( n, cross( dFdx( vW ), dFdy( vW ) ) ) * ( gl_FrontFacing ? 1.0 : - 1.0 ) < 0.0 && ! gl_FrontFacing ) n = - n; if ( dot( n, V ) < - 0.2 ) n = - n;
  vec3 irr = ( vX.w > 0.5 ? vL : texture( uLight, vM ).rgb ) * uDay;
  float metal = vT.w, rough = clamp( vK.x, 0.05, 1.0 ), nv = clamp( dot( n, V ), 0.0, 1.0 ), f0 = vK.z;
  vec4 r4 = rough * vec4( -1.0, -0.0275, -0.572, 0.022 ) + vec4( 1.0, 0.0425, 1.04, -0.04 ); vec2 ab = vec2( -1.04, 1.04 ) * ( min( r4.x * r4.x, exp2( -9.28 * nv ) ) * r4.x + r4.y ) + r4.zw;
  float ess = max( ab.x + ab.y, 1e-3 ); vec3 F0 = mix( vec3( f0 ), base, metal ), mir = ( F0 * ab.x + ab.y ) * ( 1.0 + F0 * ( 1.0 / ess - 1.0 ) ), diff = base * ( 1.0 - metal ) * ( 1.0 - ( f0 * ab.x + ab.y ) * ( 1.0 + f0 * ( 1.0 / ess - 1.0 ) ) );
  float ao = vK.y; vec3 soft = irr * diff * ao, spec = irr * mir * ( ao * ( 1.0 - 0.45 * metal ) );
  if ( uRMin.w > - 0.5 && vX.x < 0.01 ) {      // not leaves and curtains: they glittered. As render/quickglsl.js: the room mirrored in it, as soft as it is rough, darker where less light arrives than in the middle of the room
    float r4_ = rough * rough * rough * rough, lo = uLPos.w > 0.5 ? clamp( 0.5 - 2.0 * ( vW.x - uEdge.x ), 0.0, 0.5 ) : 0.0, hi = uHPos.w > 0.5 ? clamp( 0.5 - 2.0 * ( uEdge.y - vW.x ), 0.0, 0.5 ) : 0.0, q = min( rough * sqrt( sqrt( clamp( nv, 0.06, 1.0 ) ) ) + ( rough > 0.12 ? 0.25 * metal : 0.0 ), 1.0 ); vec3 R = normalize( mix( reflect( - V, n ), n, r4_ ) ), m = mirror( uRoom, uRPos, R, q ), wide = textureLod( uRoom, n, 4.0 ).rgb;
    if ( lo > 0.0 ) { m = mix( m, mirror( uRoomL, uLPos.xyz, R, q ), lo ); wide = mix( wide, textureLod( uRoomL, n, 4.0 ).rgb, lo ); } if ( hi > 0.0 ) { m = mix( m, mirror( uRoomH, uHPos.xyz, R, q ), hi ); wide = mix( wide, textureLod( uRoomH, n, 4.0 ).rgb, hi ); }
    float dim = sqrt( clamp( lum( irr ) / max( lum( wide * uDay ), 1e-4 ), 0.0, 1.0 ) );
    spec = m * mix( 1.0, dim, smoothstep( 0.04, 0.65, rough ) * 0.92 ) * mir * clamp( pow( nv + ao, exp2( - 16.0 * rough - 1.0 ) ) - 1.0 + ao, 0.0, 1.0 );
  }
  vec3 sun = vec3( 0.0 ); float nl = dot( n, uSunDir ), thr = vX.x;
  if ( uSuns > 0.5 && ( nl > 0.0 || thr > 0.0 ) ) {
    float in_, s = abs( nl ), k = sqrt( 1.0 - s * s ), v = shade( uSun0, vW + n * sign( nl ) * ( 0.006 + 0.02 * k ), uS0, 2048.0, 0.00012 + ( thr > 0.0 ? 0.0004 : 0.0 ), in_ ); if ( in_ < 0.5 ) v = shade( uSun1, vW + n * sign( nl ) * ( 0.03 + 0.12 * k ), uS1, 1024.0, 0.0009, in_ );
    if ( v > 0.0 ) { if ( nl > 0.0 ) { vec3 h = normalize( V + uSunDir ); float a = rough * rough, a2 = a * a, nh = max( dot( n, h ), 0.0 ), d = nh * nh * ( a2 - 1.0 ) + 1.0, vis = 0.5 / max( nl * sqrt( a2 + ( 1.0 - a2 ) * nv * nv ) + nv * sqrt( a2 + ( 1.0 - a2 ) * nl * nl ), 1e-5 );
      sun = uSunCol * ( v * nl ) * ( diff * 0.31831 * ( 1.0 - thr ) + min( F0 * ( vis * a2 / ( 3.14159265 * d * d ) * mix( 1.0, 0.12, smoothstep( 0.25, 0.45, rough ) * ( 1.0 - metal ) ) ), vec3( 25.0 ) ) ); } else sun = uSunCol * ( v * - nl * thr * 0.31831 ) * diff; }
  }
  vec3 total = min( soft + spec + sun + base * vX.y, vec3( 2000.0 ) );
${kind === 'targets' ? `  soft = min( soft, total ); pc_fragColor = vec4( total - soft, lum( spec ) ); vec3 m = mat3( uV ) * n; hlOut1 = vec4( soft, - ( uV * vec4( vW, 1.0 ) ).z );
  m /= abs( m.x ) + abs( m.y ) + abs( m.z ); vec2 e = m.z >= 0.0 ? m.xy : ( 1.0 - abs( m.yx ) ) * vec2( m.x >= 0.0 ? 1.0 : - 1.0, m.y >= 0.0 ? 1.0 : - 1.0 ); hlOut2 = vec4( e * 0.5 + 0.5, rough, ( ( vX.w > 0.9 ? 128.0 : 0.0 ) + floor( clamp( lum( mir ), 0.0, 1.0 ) * 127.0 + 0.5 ) ) / 255.0 );` : '  o0 = uRaw > 0.5 ? vec4( total, 1.0 ) : vec4( shown( total, far ), 1.0 );'}
}`;
const SKYV = () => `#version 300 es
precision highp float; uniform mat4 uInv; out vec3 vD; ${STATE}
void main() { state(); vec2 p = vec2( gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0 ); vec4 a = uInv * vec4( p, 1.0, 1.0 ); vD = a.xyz / a.w; gl_Position = vec4( p, 1.0, 1.0 ); }`;
/** Exposure and white of a small picture of the view, 40 x 24, as render/post.js finds them. Two numbers of four that stay on the card: nobody ever reads them back, because a page that reads waits for
 *  everything the card still has to do, and at the start that is a whole engine. Left: exposure, mean brightness. Right: white. */
const MW = 40, MH = 24;
const METER = (L) => { const f = (v) => (Number.isInteger(+v) ? `${v}.0` : `${v}`); return /* glsl */`#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
uniform sampler2D uSrc, uLast; uniform vec4 uLight, uIn; out vec4 o0;      // uIn: seconds since the last one, 1 = in a room, 1 = jump
float lum( vec3 c ) { return dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ); }
vec3 cone( vec3 c ) { return mat3( 0.401288, -0.250268, -0.002079, 0.650173, 1.204414, 0.048952, -0.051461, 0.045854, 0.953127 ) * c; }
void main() {
  float sum = 0.0, w = 0.0, s2 = 0.0, w2 = 0.0, st = 0.0, sc = 0.0, wt = 0.0, sp = 0.0, wp = 0.0;
  for ( int y = 0; y < ${MH}; y ++ ) for ( int x = 0; x < ${MW}; x ++ ) { vec2 p = ( vec2( x, y ) + 0.5 ) / vec2( ${MW}.0, ${MH}.0 ) - vec2( 0.5, 0.47 ); float k = 0.35 + exp( - dot( p, p ) * 5.0 ); sum += log2( max( lum( texelFetch( uSrc, ivec2( x, y ), 0 ).rgb ), 1e-6 ) ) * k; w += k; }
  float mean = sum / w;
  for ( int y = 0; y < ${MH}; y ++ ) for ( int x = 0; x < ${MW}; x ++ ) {
    vec3 c = max( texelFetch( uSrc, ivec2( x, y ), 0 ).rgb, vec3( 1e-6 ) ); vec2 p = ( vec2( x, y ) + 0.5 ) / vec2( ${MW}.0, ${MH}.0 ) - vec2( 0.5, 0.47 ); float l = log2( lum( c ) ), k = 0.35 + exp( - dot( p, p ) * 5.0 ); k /= 1.0 + pow( abs( l - mean ) / ( l > mean ? 1.6 : 2.5 ), 4.0 ); s2 += l * k; w2 += k;
    float r = log2( c.r / c.g ), b = log2( c.b / c.g ), t = r * 0.56 - b * 0.83, off = r * 0.83 + b * 0.56; k *= exp( - 2.5 * off * off - 0.5 * t * t ) * exp2( clamp( l - mean, - 2.5, 0.3 ) ); st += clamp( t, - 2.0, 4.0 ) * k; sc += off * k; wt += k; k *= smoothstep( - 0.75, - 0.4, t ); sp += min( t, 4.0 ) * k; wp += k;
  }
  mean = exp2( w2 > 0.0 ? s2 / w2 : mean ); vec4 was = texelFetch( uLast, ivec2( 0 ), 0 ); bool jump = uIn.z > 0.5 || ! ( was.x > 0.0 );
  float want = clamp( ${f(L.key)} / ${f(L.adaptRef)} * pow( ${f(L.adaptRef)} / mean, mean > ${f(L.adaptRef)} ? ${f(L.adaptBright)} : ${f(L.adaptPower)} ), ${f(L.minExposure)}, ${f(L.maxExposure)} ) * ( uIn.y > 0.5 ? 1.0 : exp2( ${f(L.outEv)} ) );
  if ( gl_FragCoord.x < 1.0 ) { o0 = vec4( jump ? want : exp2( mix( log2( was.x ), log2( want ), 1.0 - exp( - uIn.x * ( want > was.x ? ${f(L.adaptUp)} : ${f(L.adaptDown)} ) ) ) ), jump ? mean : mix( was.y, mean, 1.0 - exp( - uIn.x * 3.0 ) ), 0.0, 1.0 ); return; }
  bool some = wt > 0.002 * w2; float warm = some ? st / wt : 0.0, shift = some ? sc / wt : 0.0; if ( uLight.w > 0.5 ) shift = mix( shift, dot( log2( uLight.rb / uLight.g ), vec2( 0.83, 0.56 ) ), 0.8 ); float outside = smoothstep( 0.03, 0.1, mean ), shade = mix( warm, wp > 0.05 * wt ? sp / wp : 0.0, outside );
  float fix = warm > ${f(L.whiteKeep)} ? min( ( warm - ${f(L.whiteKeep)} ) * ${f(L.whiteWarm)}, 1.5 ) : max( min( shade - ${f(L.whiteGoal)}, 0.0 ) * ${f(L.whiteCool)}, - 0.8 ); fix *= 1.0 - ( fix < 0.0 ? 0.3 : 0.65 ) * outside; float tinge = clamp( shift * ${f(L.whiteTint)}, - 0.35, 0.35 ) * ( 1.0 - 0.8 * outside ) - ${f(L.whitePink)} * ( 1.0 - outside );
  vec3 a = exp2( vec3( warm * 0.56 + shift * 0.83, 0.0, - warm * 0.83 + shift * 0.56 ) ), g = exp2( vec3( ( warm - fix ) * 0.56 + ( shift - tinge ) * 0.83, 0.0, - ( warm - fix ) * 0.83 + ( shift - tinge ) * 0.56 ) ); vec3 goal = cone( g * ( lum( a ) / lum( g ) ) ) / max( cone( a ), vec3( 1e-4 ) );
  o0 = vec4( jump ? goal : mix( texelFetch( uLast, ivec2( 1, 0 ), 0 ).rgb, goal, 1.0 - exp( - uIn.x * ${f(L.adaptUp)} ) ), 1.0 );
}`; };
const FULL = `#version 300 es
void main() { gl_Position = vec4( gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0, 0.0, 1.0 ); }`;
/** The engine holds bright light back by a soft map of the picture, here every point does it for itself: from which brightness (stops) and how much, and how much less light, so that the middle of five views comes nearest to the real picture (sweep of 72, 28 Dec 06:50: mean difference 11.3 -> 10.5). Indoors; outside nobody has measured it. */
const HOLD = { gain: 0.9, knee: -2, slope: 0.35 }, HOLD_OUT = { gain: 1, knee: -2.4, slope: 0.35 };
/** What render/post.js reads in LOOK (render/config.js), as far as it is needed here. */
export const LOOKS = { key: 0.4, adaptRef: 0.03, adaptPower: 0.95, adaptBright: 1.14, minExposure: 0.12, maxExposure: 400, adaptUp: 1.6, adaptDown: 3, highlights: 1.55, highlightsOut: 2, holdBack: 0.7, holdFrom: 3.1, holdMost: 2.2, outSoft: 0.45, outFrom: 0.04, contrast: 1.62, contrastOut: 1.35, shoulder: 0.4, white: 9, whiteWarm: 0.8, whiteCool: 0.9, whiteKeep: 0.11, whiteGoal: 0.1, whitePink: 0.022, whiteTint: 1, paint: 0.5, leaf: 0.25, fresh: 0.15, wood: 0.2, outEv: -0.25 };

const BESIDE = [[0, 'uRoomL', 'uLPos', 9], [1, 'uRoomH', 'uHPos', 10]];
const note = (n) => { try { performance.mark(`instant:${n}`); } catch { /* only for the tools: what the first picture waits for */ } };
const SLICE = 3, PIECE = 1 << 20;       // ms of the page thread in one go while a picture is shown, bytes copied in one go

export function createInstant({ gl, base = '/build/instant/', worker = globalThis.__first?.hands?.again?.() ?? null, look = null, clean = null, report = (w, e) => console.warn(`[instant] ${w}: ${e?.message ?? e}`) }) {
  const L = { ...LOOKS, ...look }, rooms = new Map(), kinds = new Map(), later = gl.getExtension('KHR_parallel_shader_compile'), bc1 = gl.getExtension('WEBGL_compressed_texture_s3tc_srgb'), bc6 = gl.getExtension('EXT_texture_compression_bptc'), soft = gl.getExtension('EXT_texture_filter_anisotropic'), half = gl.getExtension('EXT_color_buffer_float');
  const jobs = new Map(), hands = []; let W = null, nr = 0, seen = false, index = null, suns = null, seed = 0, meter = null, last = 0;
  const stats = { calls: 0, triangles: 0, bytes: 0, ms: 0 }, mem = (n) => { stats.bytes += n; };

  { const x = gl.getExtension('WEBGL_provoking_vertex'); x?.provokingVertexWEBGL?.(x.FIRST_VERTEX_CONVENTION_WEBGL); }      // flat values from the first corner, as Direct3D has them: the browser then needs no geometry shader (found by speed_lead)

  // ---- files
  function ask(url, kind, sizes) {
    if (W === null || (W && !worker && hands.length < 2 && jobs.size)) { try { const w = worker && typeof worker !== 'string' ? worker : new Worker(worker ?? new URL('./instant_worker.js', import.meta.url), { type: 'module' }); w.onmessage = ({ data }) => { const j = jobs.get(data.nr); jobs.delete(data.nr); if (data.error) j?.no(new Error(data.error)); else j?.ok(data.r); }; w.onerror = () => { const l = [...jobs].filter(([, j]) => j.w === w); for (const [k] of l) jobs.delete(k); W = false; for (const [, j] of l) j.here(); }; hands.push(w); W = true; } catch { W = hands.length > 0; } }
    const here = () => import('./instant_worker.js').then((m) => m.fetched(url, kind, sizes)); if (!W) return here();
    const busy = (w) => { let n = 0; for (const j of jobs.values()) if (j.w === w) n++; return n; }, w = hands.length > 1 && busy(hands[1]) < busy(hands[0]) ? hands[1] : hands[0];
    return new Promise((ok, no) => { jobs.set(++nr, { ok, no, w, here: () => here().then(ok, no) }); w.postMessage({ nr, url: new URL(url, globalThis.location?.href).href, kind, sizes }); });
  }
  const list = () => (index ??= Promise.resolve(globalThis.__instantIndex ?? fetch(`${base}index.json`, { cache: 'no-cache' }).then((r) => { if (!r.ok) throw new Error(`index.json: ${r.status}`); return r.json(); })).then((j) => { note('list'); return (I.index = j); }));

  // ---- programs
  function build(vs, fs, names) { const p = gl.createProgram(), a = [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].map(([t, s]) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); gl.attachShader(p, x); return x; }); gl.linkProgram(p); return { p, a, names, u: null }; }
  /** True once the driver has it: nobody ever waits for it. */
  function done(k) { if (k.u) return true; if (k.bad || (later && !gl.getProgramParameter(k.p, later.COMPLETION_STATUS_KHR))) return false; if (!gl.getProgramParameter(k.p, gl.LINK_STATUS)) { k.bad = true; report('program', new Error(`${gl.getProgramInfoLog(k.p)} ${k.a.map((x) => gl.getShaderInfoLog(x)).join(' ')}`)); return false; } k.u = {}; const n = gl.getProgramParameter(k.p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const { name } = gl.getActiveUniform(k.p, i); k.u[name.replace('[0]', '')] = gl.getUniformLocation(k.p, name); } note('program'); return true; }
  /** kind: 'screen' or 'targets'. through: changes the text on its way to the driver (render/onepicture.js). */
  function program(kind, through = null) { let k = kinds.get(kind); if (!k) { const t = FRAG(kind); k = build(VERT(kind).replace('HELD', L.holdMost.toFixed(3)), through ? through(t) : t); kinds.set(kind, k); if (kind === 'screen') { kinds.set('sky', build(SKYV().replace('HELD', L.holdMost.toFixed(3)), FRAGSKY)); kinds.set('meter', build(FULL, METER(L))); } } return k; }

  // ---- what lies on the card
  const texture = (target, near = false, wrap = gl.REPEAT) => { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(target, t); gl.texParameteri(target, gl.TEXTURE_MAG_FILTER, near ? gl.NEAREST : gl.LINEAR); gl.texParameteri(target, gl.TEXTURE_MIN_FILTER, near ? gl.NEAREST : gl.LINEAR); gl.texParameteri(target, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(target, gl.TEXTURE_WRAP_T, wrap); return t; };
  const plain = () => { gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ROW_LENGTH, 0); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0); gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, 0); gl.pixelStorei(gl.UNPACK_IMAGE_HEIGHT, 0); gl.pixelStorei(gl.UNPACK_SKIP_IMAGES, 0); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null); };
  /** Copies a room to the card. Once somebody looks at the picture it is done in pieces of a few ms, one per picture. clean(): called after each piece (three.js on the same context: renderer.resetState()). */
  async function upload(r, d) {
    const steps = [], T2 = gl.TEXTURE_2D, TA = gl.TEXTURE_2D_ARRAY; r.vao = gl.createVertexArray(); r.vb = gl.createBuffer(); r.ib = gl.createBuffer(); r.pics = {};
    const buffer = (target, b, data) => { const x = new Uint8Array(data.buffer, data.byteOffset, data.byteLength), on = () => { gl.bindVertexArray(null); gl.bindBuffer(target, b); }; steps.push(() => { on(); gl.bufferData(target, x.length, gl.STATIC_DRAW); }); for (let o = 0; o < x.length; o += PIECE) steps.push(() => { on(); gl.bufferSubData(target, o, x, o, Math.min(PIECE, x.length - o)); }); mem(x.length); }; buffer(gl.ARRAY_BUFFER, r.vb, d.vertices); buffer(gl.ELEMENT_ARRAY_BUFFER, r.ib, d.index);
    steps.push(() => { r.tab = texture(T2, true, gl.CLAMP_TO_EDGE); gl.texImage2D(T2, 0, gl.RGBA32F, 3, d.materials, 0, gl.RGBA, gl.FLOAT, d.table); });
    const F = bc1?.COMPRESSED_SRGB_ALPHA_S3TC_DXT1_EXT; if (F) for (const p of d.pictures) { steps.push(() => { const t = (r.pics[p.size] = texture(TA)); gl.texStorage3D(TA, p.levels, F, p.size, p.size, p.layers); gl.texParameteri(TA, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); if (soft) gl.texParameterf(TA, soft.TEXTURE_MAX_ANISOTROPY_EXT, 6); void t; }); let o = 0; for (let k = 0; k < p.levels; k++) { const q = p.size >> k, one = (q * q) / 2, many = Math.max(1, Math.floor(PIECE / one)); for (let l = 0; l < p.layers; l += many) { const n = Math.min(many, p.layers - l), at = o + l * one; steps.push(() => { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(TA, r.pics[p.size]); gl.compressedTexSubImage3D(TA, k, 0, 0, l, q, q, n, F, p.data, at, n * one); }); } o += one * p.layers; } mem(p.data.byteLength); }
    if (d.light && bc6) { steps.push(() => { r.light = texture(T2, false, gl.CLAMP_TO_EDGE); gl.texStorage2D(T2, 1, bc6.COMPRESSED_RGB_BPTC_UNSIGNED_FLOAT_EXT, d.light.w, d.light.h); gl.compressedTexSubImage2D(T2, 0, 0, 0, d.light.w, d.light.h, bc6.COMPRESSED_RGB_BPTC_UNSIGNED_FLOAT_EXT, d.light.data); }); mem(d.light.data.byteLength); }
    steps.push(() => {
      gl.bindVertexArray(r.vao); gl.bindBuffer(gl.ARRAY_BUFFER, r.vb); for (let i = 0; i < 4; i++) gl.enableVertexAttribArray(i); gl.vertexAttribIPointer(0, 4, gl.UNSIGNED_SHORT, 20, 0); gl.vertexAttribPointer(1, 2, gl.SHORT, true, 20, 8); gl.vertexAttribPointer(2, 2, gl.SHORT, true, 20, 12); gl.vertexAttribIPointer(3, 2, gl.UNSIGNED_SHORT, 20, 16); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, r.ib); gl.bindVertexArray(null);
      Object.assign(r, { min: d.min, span: d.span, solid: d.solid, cut: d.cut, pieces: d.pieces, type: d.wide ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, step: d.wide ? 4 : 2, state: 'ready' }); if (seen && performance.now() - last < 300) r.fade = 0.01;
    });
    let t = performance.now(); plain(); for (const f of steps) {
      if (seen && performance.now() - t > SLICE) { gl.bindVertexArray(null); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, null); clean?.(); stats.ms += performance.now() - t; await new Promise((ok) => (globalThis.requestAnimationFrame && !globalThis.document?.hidden ? requestAnimationFrame(() => setTimeout(ok, 0)) : setTimeout(ok, 4))); if (rooms.get(r.id) !== r) { free(r); return false; } t = performance.now(); plain(); }
      f();
    }
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, null); clean?.(); stats.ms += performance.now() - t; return true;
  }
  function shadows(all, S) { plain(); suns = all.map((a, i) => { const N = S.frames[i].size, t = texture(gl.TEXTURE_2D, false, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.GEQUAL); gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT16, N, N, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_SHORT, a); mem(a.byteLength); return t; }); }
  /** What the rooms mirror: a cube of its own for every photograph, five sizes, softer and softer. */
  const seenBy = new Map(), cubes = []; let dome = null; function mirrors(a, P) { plain(); let o = 0; for (const p of P.list) { const t = texture(gl.TEXTURE_CUBE_MAP, false, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_CUBE_MAP, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texStorage2D(gl.TEXTURE_CUBE_MAP, P.levels, gl.RGB9_E5, P.size, P.size); for (let k = 0; k < P.levels; k++) { const S = P.size >> k; for (let f = 0; f < 6; f++, o += S * S) gl.texSubImage2D(gl.TEXTURE_CUBE_MAP_POSITIVE_X + f, k, 0, 0, S, S, gl.RGB, gl.UNSIGNED_INT_5_9_9_9_REV, a, o); } cubes.push(t); for (const id of p.rooms) seenBy.set(id, { t, box: p.box, place: p.place, beside: p.beside }); }
    if (P.sky) { const [w, h] = P.sky; dome = texture(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGB9_E5, w, h); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RGB, gl.UNSIGNED_INT_5_9_9_9_REV, a, o); } mem(a.byteLength); }
  let one = null; const blank = () => (one ??= (() => { plain(); const a = texture(gl.TEXTURE_2D_ARRAY); gl.texImage3D(gl.TEXTURE_2D_ARRAY, 0, gl.RGBA8, 1, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([255, 255, 255, 255])); const f = texture(gl.TEXTURE_2D, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255])); const d = texture(gl.TEXTURE_2D, false, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT16, 1, 1, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_SHORT, new Uint16Array([0])); const c = texture(gl.TEXTURE_CUBE_MAP, true, gl.CLAMP_TO_EDGE); for (let i = 0; i < 6; i++) gl.texImage2D(gl.TEXTURE_CUBE_MAP_POSITIVE_X + i, 0, gl.RGBA8, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); return { a, f, d, c }; })());
  function free(r) { if (!r.vao) return; gl.deleteVertexArray(r.vao); gl.deleteBuffer(r.vb); gl.deleteBuffer(r.ib); if (r.tab) gl.deleteTexture(r.tab); for (const t of Object.values(r.pics)) gl.deleteTexture(t); if (r.light) gl.deleteTexture(r.light); r.vao = null; }
  /** Away with it. One that is still being copied stops at its next piece and frees itself. */
  function drop(id) { const r = rooms.get(id); if (!r) return; rooms.delete(id); if (r.state === 'ready') free(r); }
  /** Asks for one room. Resolves true when it can be drawn, false when there is none. */
  function room(id) { let r = rooms.get(id); if (!r) { rooms.set(id, (r = { id, state: 'asked', fade: 1, to: 1 })); r.job = list().then((j) => { const e = j.rooms[id]; if (!e) throw new Error('not in index.json'); r.out = !!e.out; return ask(`${base}${e.file}?v=${e.tag}`, 'room'); }).then((d) => { if (!seen) note(`file ${id}`); return rooms.get(id) === r && upload(r, d); }).catch((e) => { r.state = 'none'; report(id, e); return false; }); } return r.job; }
  /** The other rooms, one after the other (two on their way), the ones in the picture first. */
  async function follow(l, want) { const q = l.filter((id) => !rooms.has(id)); await Promise.all([0, 1].map(async () => { while (q.length && !gone) { const id = q.shift(); if (!want || want(id)) await room(id); } })); }
  let light = null, gone = false; const daylight = () => (light ??= list().then((j) => Promise.all([j.photos ? ask(`${base}${j.photos.file}?v=${j.photos.tag}`, 'photos').then((a) => mirrors(a, j.photos)) : null, j.sun ? ask(`${base}${j.sun.file}?v=${j.sun.tag}`, 'sun', j.sun.frames.map((f) => f.size)).then((a) => shadows(a, j.sun)) : null])).then(() => note('light')).catch((e) => report('sun', e)));

  // ---- one picture
  const mul = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
  const bind = (u, unit, target, t) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(target, t); gl.bindSampler(unit, null); gl.uniform1i(u, unit); };
  function paint(k, o, ids) {
    const u = k.u, B = blank(), S = I.index?.sun, vp = mul(o.proj, o.view), e = o.eye, sunny = suns && S && (o.sun?.[1] ?? 1) > 0 && o.suns !== false; gl.useProgram(k.p); gl.uniformMatrix4fv(u.uVP, false, vp); gl.uniform3f(u.uEye, e[0], e[1], e[2]); if (u.uV) gl.uniformMatrix4fv(u.uV, false, o.view); seed = (seed + 0.61803) % 1; gl.uniform1f(u.uSeed, o.still ? 0 : seed * 64);
    const day = o.day ?? [1, 1, 1], c = o.sun ?? I.index?.sky.sun ?? [4.2, 3.8, 3.3], F = S?.frames; gl.uniform3f(u.uDay, day[0], day[1], day[2]); gl.uniform1f(u.uSuns, sunny ? 1 : 0); if (F) { gl.uniform3fv(u.uSunDir, F[0].d); gl.uniform3fv(u.uSX, F[0].x); gl.uniform3fv(u.uSY, F[0].y); gl.uniform3f(u.uSunCol, c[0], c[1], c[2]); gl.uniform2f(u.uDeep, S.deep[0], S.deep[1]); F.forEach((f, i) => gl.uniform4f(u[`uS${i}`], f.lo[0], f.lo[1], 1 / (f.hi[0] - f.lo[0]), 1 / (f.hi[1] - f.lo[1]))); }
    bind(u.uSun0, 5, gl.TEXTURE_2D, sunny ? suns[0] : B.d); bind(u.uSun1, 6, gl.TEXTURE_2D, sunny ? suns[1] : B.d); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(true); gl.colorMask(true, true, true, true); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); gl.disable(gl.STENCIL_TEST); gl.disable(gl.SCISSOR_TEST); gl.disable(gl.POLYGON_OFFSET_FILL);
    const near = (r) => { let d = 0; for (let q = 0; q < 3; q++) { const x = Math.max(r.min[q] - e[q], e[q] - r.min[q] - r.span[q], 0); d += x * x; } return d + (r.out ? 1e6 : 0); }, all = ids.map((id) => rooms.get(id)).filter((r) => r?.state === 'ready' && r.fade > 0.001 && inside(r, vp)).sort((a, b) => near(a) - near(b)); let n = 0;
    for (const r of all) {
      bind(u.uTab, 0, gl.TEXTURE_2D, r.tab); bind(u.uT0, 1, gl.TEXTURE_2D_ARRAY, r.pics[512] ?? B.a); bind(u.uT1, 2, gl.TEXTURE_2D_ARRAY, r.pics[256] ?? B.a); bind(u.uT2, 3, gl.TEXTURE_2D_ARRAY, r.pics[128] ?? B.a); bind(u.uLight, 4, gl.TEXTURE_2D, r.light ?? B.f); gl.uniform3fv(u.uMin, r.min); gl.uniform3fv(u.uSpan, r.span); gl.uniform1f(u.uFade, r.fade); { const m = seenBy.get(r.id), b = m?.box; bind(u.uRoom, 8, gl.TEXTURE_CUBE_MAP, m?.t ?? B.c); gl.uniform4f(u.uRMin, b?.[0] ?? 0, b?.[1] ?? 0, b?.[2] ?? 0, m?.t ? (b ? 1 : 0) : -1); if (b) { gl.uniform3f(u.uRMax, b[3], b[4], b[5]); gl.uniform3fv(u.uRPos, m.place); } const s = m?.beside; for (const [k, T, P, unit] of BESIDE) { const o = s && seenBy.get(s.rooms[k]); bind(u[T], unit, gl.TEXTURE_CUBE_MAP, o?.t ?? B.c); gl.uniform4f(u[P], ...(o?.place ?? [0, 0, 0]), o ? 1 : 0); } if (s) gl.uniform2f(u.uEdge, s.x[0], s.x[1]); } if (u.uOut) gl.uniform1f(u.uOut, r.out ? 1 : 0); gl.uniform1f(u.uOver, r.under ? -1 : r.to < 1 ? 1 : 0); gl.bindVertexArray(r.vao);
      n++; if (!r.pieces) { gl.drawElements(gl.TRIANGLES, r.solid + r.cut, r.type, 0); stats.triangles += (r.solid + r.cut) / 3; continue; }
      // only the pieces in the picture, neighbours in one go
      let from = -1, to = 0; const go = () => { if (from >= 0) { gl.drawElements(gl.TRIANGLES, to - from, r.type, from * r.step); stats.triangles += (to - from) / 3; } from = -1; }; for (const p of r.pieces) { if (!boxIn(vp, p[2], p[3], p[4], p[5], p[6], p[7])) continue; if (p[0] !== to || from < 0) { go(); from = p[0]; } to = p[0] + p[1]; } go();
    }
    gl.bindVertexArray(null); stats.calls += n; return n;
  }
  /** Is a box in the picture? */
  function boxIn(m, x0, y0, z0, x1, y1, z1) { let a = 0, b = 0, c = 0, d = 0, e = 0; for (let i = 0; i < 8; i++) { const x = i & 1 ? x1 : x0, y = i & 2 ? y1 : y0, z = i & 4 ? z1 : z0, X = m[0] * x + m[4] * y + m[8] * z + m[12], Y = m[1] * x + m[5] * y + m[9] * z + m[13], W = m[3] * x + m[7] * y + m[11] * z + m[15]; if (X < -W) a++; if (X > W) b++; if (Y < -W) c++; if (Y > W) d++; if (W < 0) e++; } return a < 8 && b < 8 && c < 8 && d < 8 && e < 8; }
  const inside = (r, m) => boxIn(m, r.min[0], r.min[1], r.min[2], r.min[0] + r.span[0], r.min[1] + r.span[1], r.min[2] + r.span[2]);
  const invert = (m) => { const o = new Float32Array(16), b = []; const a = (i) => m[i]; b[0] = a(0) * a(5) - a(1) * a(4); b[1] = a(0) * a(6) - a(2) * a(4); b[2] = a(0) * a(7) - a(3) * a(4); b[3] = a(1) * a(6) - a(2) * a(5); b[4] = a(1) * a(7) - a(3) * a(5); b[5] = a(2) * a(7) - a(3) * a(6); b[6] = a(8) * a(13) - a(9) * a(12); b[7] = a(8) * a(14) - a(10) * a(12); b[8] = a(8) * a(15) - a(11) * a(12); b[9] = a(9) * a(14) - a(10) * a(13); b[10] = a(9) * a(15) - a(11) * a(13); b[11] = a(10) * a(15) - a(11) * a(14); const d = 1 / (b[0] * b[11] - b[1] * b[10] + b[2] * b[9] + b[3] * b[8] - b[4] * b[7] + b[5] * b[6]);
    o[0] = (a(5) * b[11] - a(6) * b[10] + a(7) * b[9]) * d; o[1] = (a(2) * b[10] - a(1) * b[11] - a(3) * b[9]) * d; o[2] = (a(13) * b[5] - a(14) * b[4] + a(15) * b[3]) * d; o[3] = (a(10) * b[4] - a(9) * b[5] - a(11) * b[3]) * d; o[4] = (a(6) * b[8] - a(4) * b[11] - a(7) * b[7]) * d; o[5] = (a(0) * b[11] - a(2) * b[8] + a(3) * b[7]) * d; o[6] = (a(14) * b[2] - a(12) * b[5] - a(15) * b[1]) * d; o[7] = (a(8) * b[5] - a(10) * b[2] + a(11) * b[1]) * d; o[8] = (a(4) * b[10] - a(5) * b[8] + a(7) * b[6]) * d; o[9] = (a(1) * b[8] - a(0) * b[10] - a(3) * b[6]) * d; o[10] = (a(12) * b[4] - a(13) * b[2] + a(15) * b[0]) * d; o[11] = (a(9) * b[2] - a(8) * b[4] - a(11) * b[0]) * d; o[12] = (a(5) * b[7] - a(4) * b[9] - a(6) * b[6]) * d; o[13] = (a(0) * b[9] - a(1) * b[7] + a(2) * b[6]) * d; o[14] = (a(13) * b[1] - a(12) * b[3] - a(14) * b[0]) * d; o[15] = (a(8) * b[3] - a(9) * b[1] + a(10) * b[0]) * d; return o; };

  // ---- the camera, only for mode 'screen'
  /** Is somebody in one of the rooms? */
  const indoors = (e) => I.boxes?.find((b) => e[0] > b[0] && e[0] < b[3] && e[1] > b[1] && e[1] < b[4] && e[2] > b[2] && e[2] < b[5]);
  /** The view once more, 40 x 24 points large, four times a second; from the last one of them the exposure goes on in every picture. */
  function measure(k, o, ids, dt) {
    const m = kinds.get('meter'), T2 = gl.TEXTURE_2D; meter ??= (() => { const make = (w, h, F) => { const t = texture(T2, true, gl.CLAMP_TO_EDGE), f = gl.createFramebuffer(); gl.texStorage2D(T2, 1, F, w, h); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, T2, t, 0); return { t, f }; }, src = make(MW, MH, gl.RGBA16F), d = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, MW, MH); gl.bindFramebuffer(gl.FRAMEBUFFER, src.f); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d); return { src, d, two: [make(2, 1, gl.RGBA32F), make(2, 1, gl.RGBA32F)], turn: 0, old: 1e9, fresh: true }; })();
    const jump = meter.fresh || dt < 0; meter.old += Math.max(dt, 0); if (jump || meter.old > 0.25 || meter.rooms !== ids.length) {
      meter.old = 0; meter.rooms = ids.length; gl.bindFramebuffer(gl.FRAMEBUFFER, meter.src.f); gl.viewport(0, 0, MW, MH); gl.disable(gl.SCISSOR_TEST); gl.clearColor(0.9, 1.0, 1.15, 1); gl.clearDepth(1); gl.depthMask(true); gl.colorMask(true, true, true, true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.useProgram(k.p); gl.uniform1f(k.u.uRaw, 1); bind(k.u.uState, 7, T2, meter.two[1 - meter.turn].t); const was = [stats.calls, stats.triangles]; paint(k, o, ids); [stats.calls, stats.triangles] = was; gl.uniform1f(k.u.uRaw, 0);
    }
    const next = 1 - meter.turn; gl.bindFramebuffer(gl.FRAMEBUFFER, meter.two[next].f); gl.viewport(0, 0, 2, 1); gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); gl.disable(gl.SCISSOR_TEST); gl.colorMask(true, true, true, true); gl.useProgram(m.p); bind(m.u.uSrc, 0, T2, meter.src.t); bind(m.u.uLast, 1, T2, meter.two[meter.turn].t); gl.uniform4fv(m.u.uLight, o.light); gl.uniform4f(m.u.uIn, Math.max(dt, 0), o.within ? 1 : 0, jump ? 1 : 0, 0); gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3); meter.turn = next; meter.fresh = false;
  }
  /** Only for tests and tools: waits for the card. {exposure, mean, white}. */
  function read() { if (!meter) return null; const a = new Float32Array(8), was = gl.getParameter(gl.FRAMEBUFFER_BINDING); gl.bindFramebuffer(gl.FRAMEBUFFER, meter.two[meter.turn].f); gl.readPixels(0, 0, 2, 1, gl.RGBA, gl.FLOAT, a); gl.bindFramebuffer(gl.FRAMEBUFFER, was); return { exposure: a[0], mean: a[1], white: [a[4], a[5], a[6]] }; }
  /** The canvas may be made without a depth buffer: then the picture is made beside and laid onto it. */
  let back = null; const own = !gl.getContextAttributes()?.depth;
  function beside(w, h) {
    if (back && back.w === w && back.h === h) return back.f; if (back) { gl.deleteFramebuffer(back.f); gl.deleteRenderbuffer(back.c); gl.deleteRenderbuffer(back.d); } back = { w, h, f: gl.createFramebuffer(), c: gl.createRenderbuffer(), d: gl.createRenderbuffer() }; gl.bindFramebuffer(gl.FRAMEBUFFER, back.f);
    for (const [b, F, A] of [[back.c, gl.RGBA8, gl.COLOR_ATTACHMENT0], [back.d, gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT]]) { gl.bindRenderbuffer(gl.RENDERBUFFER, b); gl.renderbufferStorage(gl.RENDERBUFFER, F, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, A, gl.RENDERBUFFER, b); } gl.bindRenderbuffer(gl.RENDERBUFFER, null); return back.f;
  }
  function screen(o, ids) {
    const k = program('screen'), sky = kinds.get('sky'), all = [k, sky, kinds.get('meter')].map(done); if (all.includes(false)) return 0; if (!half) { report('screen', new Error('no float pictures on this card')); return 0; } const here = indoors(o.eye), within = (o.within = !!here), tint = here && I.index.rooms[here[6]]?.light; o.light = tint ? [tint[0], tint[1], tint[2], 1] : [1, 1, 1, 0]; const W0 = gl.drawingBufferWidth, H0 = gl.drawingBufferHeight; measure(k, o, ids, o.dt ?? 0.016);
    const F = own ? beside(W0, H0) : null; gl.bindFramebuffer(gl.FRAMEBUFFER, F); gl.viewport(0, 0, W0, H0); gl.disable(gl.SCISSOR_TEST); gl.depthMask(true); gl.colorMask(true, true, true, true); gl.clearColor(0.75, 0.82, 0.9, 1); gl.clearDepth(1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); const u = k.u; gl.useProgram(k.p); gl.uniform1f(u.uRaw, 0); 
    const S = I.index.sky, day = (S.sh ? 0.2126 * (S.sh[0] + S.sh[3]) + 0.7152 * (S.sh[1] + S.sh[4]) + 0.0722 * (S.sh[2] + S.sh[5]) : 1.2) + (3.9 * 0.616) / Math.PI, T = meter.two[meter.turn].t, open = (u) => { gl.uniform4f(u.uOpen, day, within ? 1 : 0, L.holdBack, L.holdFrom); bind(u.uState, 7, gl.TEXTURE_2D, T); gl.uniform2f(u.uHeld, L.outFrom * day, L.outSoft); const h = within ? HOLD : HOLD_OUT; gl.uniform4f(u.uTone, o.gain ?? h.gain, within ? L.highlights : L.highlightsOut, o.knee ?? h.knee, o.slope ?? h.slope); gl.uniform4f(u.uCurve, within ? L.contrast : L.contrastOut, L.shoulder, L.white, L.desat ?? 0.6); gl.uniform4f(u.uGrade, L.paint, within ? L.leaf : -L.fresh, L.wood, 1); }; open(u);
    const n = paint(k, o, ids); { gl.useProgram(sky.p); open(sky.u); gl.uniform1f(sky.u.uOut, 1); gl.uniform1f(sky.u.uSeed, o.still ? 0 : seed * 64); bind(sky.u.uDome, 0, gl.TEXTURE_2D, dome ?? blank().f); gl.uniform1f(sky.u.uHas, dome ? 1 : 0); gl.uniformMatrix4fv(sky.u.uInv, false, invert(mul(o.proj, o.view.map((v, i) => (i > 11 && i < 15 ? 0 : v))))); gl.bindVertexArray(null); gl.disable(gl.CULL_FACE); gl.depthFunc(gl.LEQUAL); gl.drawArrays(gl.TRIANGLES, 0, 3); } if (F) { gl.bindFramebuffer(gl.READ_FRAMEBUFFER, F); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null); gl.blitFramebuffer(0, 0, W0, H0, 0, 0, W0, H0, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.bindFramebuffer(gl.FRAMEBUFFER, null); } return n;
  }

  const I = {
    index: null, boxes: null, rooms, stats, look: L,
    /** Asks for these rooms (all of `index.start` when nothing is said). Resolves when the first picture can be drawn: rooms, sun; the program comes when the driver has it (draw() says 0 until then). Without ids all other rooms follow by themselves (I.rest); {rest: false} keeps them away. */
    async start(ids = null, { mode = 'screen', rest = !ids, want = null } = {}) { if (mode === 'targets') seen = true; program(mode); blank(); const j = await list(); I.boxes = j.boxes ?? I.boxes; await Promise.all([daylight(), ...(ids ?? j.start ?? Object.keys(j.rooms).slice(0, 4)).map(room)]); if (rest) I.rest = follow(Array.isArray(rest) ? rest : [...(j.start ?? []), ...(j.next ?? [])], want); return I; },
    /** The photo of what a room mirrors: {t: cube of the card (sizes 32 .. 2, LEVELS of them), place, box}, or null. For render/waiting.js, which lends it to the real room. */
    photo: (id) => seenBy.get(id) ?? null,
    load: room, drop, program: (kind, through) => program(kind, through), built: (kind) => done(program(kind)), ready: (id) => rooms.get(id)?.state === 'ready',
    /** o: {view, proj: column by column, eye: [x, y, z], ids: null = all that are there, mode, dt, day: weight of the daylight, sun: its colour, suns: false = no direct sun}. Returns how many rooms were drawn: 0 = nothing to show yet. */
    draw(o) {
      const t = performance.now(), dt = last ? Math.min((t - last) / 1000, 0.1) : 0; last = t; stats.calls = stats.triangles = 0; for (const r of rooms.values()) if (r.state !== 'ready') continue; else if (r.to > r.fade) r.fade = o.dt < 0 ? 1 : Math.min(1, r.fade + (o.dt ?? dt) / 0.25); else if (r.to < r.fade) { r.fade = Math.max(r.to, r.fade - (o.dt ?? dt) / 0.35); if (r.fade <= 0) drop(r.id); }
      const ids = o.ids ?? [...rooms.keys()]; if (!I.index) return 0; if (o.mode === 'targets') { const k = program('targets'), n = done(k) ? paint(k, o, ids) : 0; if (n) seen = true; return n; } const n = screen(o, ids); if (n) seen = true; return n;
    },
    /** The real room stands: this one goes away over it in 0.35 s. now: at once. */
    fade(id, now = false) { const r = rooms.get(id); if (!r) return; if (now || r.state !== 'ready') drop(id); else r.to = 0; },
    /** The real room is there but perhaps not all of it can be drawn yet: this one goes a hand behind it and shows only where something is still missing. Then fade(). */
    under(id) { const r = rooms.get(id); if (r) r.under = true; },
    /** True when the driver has refused one of the programs (then draw() says 0 for ever): take the long way in. */
    get broken() { return [...kinds.values()].some((k) => k.bad); },
    fading: () => [...rooms.values()].some((r) => r.to < r.fade),
    read,
    dispose() { for (const id of [...rooms.keys()]) drop(id); for (const k of kinds.values()) gl.deleteProgram(k.p); kinds.clear(); for (const t of [...(suns ?? []), ...cubes, ...(dome ? [dome] : [])]) gl.deleteTexture(t); suns = dome = null; cubes.length = 0; seenBy.clear(); light = null; if (meter) { for (const x of [meter.src, ...meter.two]) { gl.deleteFramebuffer(x.f); gl.deleteTexture(x.t); } gl.deleteRenderbuffer(meter.d); meter = null; } if (back) { gl.deleteFramebuffer(back.f); gl.deleteRenderbuffer(back.c); gl.deleteRenderbuffer(back.d); back = null; } for (const w of hands) if (w !== worker) w.terminate(); hands.length = 0; W = false; gone = true; },
  };
  return I;
}
/** The photo of the sky (build/instant/photos.bin, from the horizon up), through the same curve as everything else. Without it a plain blue. */
const FRAGSKY = `#version 300 es
precision highp float; precision highp int; in vec3 vD; out vec4 o0; uniform sampler2D uDome; uniform float uHas, uSeed;
${LUM}${SHOWN}
void main() { vec3 d = normalize( vD ); float h = clamp( d.y, 0.0, 1.0 ); vec3 c = uHas > 0.5 ? textureLod( uDome, vec2( atan( d.z, d.x ) * 0.15915494 + 0.5, asin( h ) * 0.63661977 ), 0.0 ).rgb : mix( vec3( 1.15, 1.25, 1.35 ), vec3( 0.42, 0.68, 1.2 ), sqrt( h ) ); o0 = vec4( shown( c, 1e3 ), 1.0 ); }`;
