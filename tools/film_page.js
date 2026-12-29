// Runs inside the page of the house (tools/film.mjs puts it there). Everything a film needs: a camera on a curve, a lens with depth of field, several pictures in one
// (movement blurs as on film), pictures of 10 bits sent to the recorder. Shots are plain data, see cook/film/README.md.
window.__film = (() => {
  const house = window.__house, sys = house.sys, T = sys.THREE, renderer = sys.renderer, gl = renderer.getContext(), post = sys.render.parts.post;
  const wait = (ms) => new Promise((r) => setTimeout(r, ms)), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  let F = null, fs = null, W = 0, H = 0, shown = null, sum = null, out = null, flat = null, blur = null, add = null, encode = null, lens = null, ring = [], glass = null, tileOf = null, widen = null, tiles = [], traced = false;

  // ------------------------------------------------------------------ curve of the camera
  /** Natural cubic curve through values at times: speed and acceleration without a step. */
  function curve(t, v) {
    const n = t.length; if (n === 1) return () => v[0]; if (n === 2) return (x) => v[0] + (v[1] - v[0]) * (x - t[0]) / (t[1] - t[0]);
    const h = [], a = new Array(n).fill(0), l = new Array(n).fill(1), mu = new Array(n).fill(0), z = new Array(n).fill(0), c = new Array(n).fill(0), b = [], d = [];
    for (let i = 0; i < n - 1; i++) h[i] = t[i + 1] - t[i];
    for (let i = 1; i < n - 1; i++) { a[i] = 3 * ((v[i + 1] - v[i]) / h[i] - (v[i] - v[i - 1]) / h[i - 1]); l[i] = 2 * (t[i + 1] - t[i - 1]) - h[i - 1] * mu[i - 1]; mu[i] = h[i] / l[i]; z[i] = (a[i] - h[i - 1] * z[i - 1]) / l[i]; }
    for (let i = n - 2; i >= 0; i--) { c[i] = z[i] - mu[i] * c[i + 1]; b[i] = (v[i + 1] - v[i]) / h[i] - h[i] * (c[i + 1] + 2 * c[i]) / 3; d[i] = (c[i + 1] - c[i]) / (3 * h[i]); }
    return (x) => { let i = 0; while (i < n - 2 && x > t[i + 1]) i++; const s = x - t[i]; return v[i] + s * (b[i] + s * (c[i] + s * d[i])); };
  }
  const EASE = { linear: (u) => u, inout: (u) => u * u * u * (u * (6 * u - 15) + 10), sine: (u) => 0.5 - 0.5 * Math.cos(Math.PI * u), out: (u) => 1 - (1 - u) ** 2.2, in: (u) => u ** 2.2, soft: (u) => 0.5 * u + 0.5 * (0.5 - 0.5 * Math.cos(Math.PI * u)) };
  /** The view of a shot at t seconds: {pos, look, fov, roll, focus}. */
  function path(shot) {
    const K = shot.keys, end = shot.seconds, at = K.map((k, i) => k.t ?? (K.length > 1 ? end * i / (K.length - 1) : 0)), fill = (name, none) => { const L = K.map((k) => k[name]); for (let i = 0; i < L.length; i++) if (L[i] === undefined) L[i] = i ? L[i - 1] : L.find((x) => x !== undefined) ?? none; return L; };
    const P = fill('pos'), L = fill('look'), fov = curve(at, fill('fov', 60)), roll = curve(at, fill('roll', 0)), foc = fill('focus', 0), fc = curve(at, foc.map((x) => (Array.isArray(x) ? 0 : x))), pick = foc.map((x) => (Array.isArray(x) ? x : null));
    const p = [0, 1, 2].map((i) => curve(at, P.map((x) => x[i]))), l = [0, 1, 2].map((i) => curve(at, L.map((x) => x[i]))), ease = EASE[shot.ease ?? 'linear'] ?? EASE.linear, A = shot.shake ?? 0.25;
    const spot = pick.every(Boolean) ? [0, 1, 2].map((i) => curve(at, pick.map((x) => x[i]))) : null;
    return (sec) => {
      const u = at[0] + (at.at(-1) - at[0]) * ease(clamp(sec / end)), pos = p.map((f) => f(u)), look = l.map((f) => f(u)), dist = Math.hypot(look[0] - pos[0], look[1] - pos[1], look[2] - pos[2]);
      // a hand or a drone is never quite still: three slow waves per axis, A is about the largest angle in tenths of a degree
      const w = (k) => Math.sin(sec * 1.7 + k * 2.1) * 0.5 + Math.sin(sec * 2.9 + k * 4.7) * 0.3 + Math.sin(sec * 0.83 + k * 1.3) * 0.6, q = A * 0.0017 * dist;
      look[0] += w(1) * q; look[1] += w(2) * q; look[2] += w(3) * q;
      const focus = spot ? Math.hypot(...spot.map((f, i) => f(u) - pos[i])) : fc(u);
      return { pos, look, fov: fov(u), roll: roll(u) + w(4) * A * 0.06, focus: focus > 0 ? focus : dist };
    };
  }

  // ------------------------------------------------------------------ passes
  const COC = `
uniform highp sampler2D uDepth; uniform vec4 uCam; uniform vec3 uLens;
float zAt( vec2 p ) { float d = textureLod( uDepth, p, 0.0 ).r; return uCam.x * uCam.y / ( uCam.y - d * ( uCam.y - uCam.x ) ); }
float coc( float z ) { return clamp( uLens.x * abs( 1.0 / uLens.y - 1.0 / max( z, 0.02 ) ), 0.0, uLens.z ); }
`;
  // how far anything in a square of 16 points spreads at most: then only as many looks as are needed, and none where it is sharp
  const TILE = COC + `
uniform vec4 uRes;
void main() { float m = 0.0; vec2 o = floor( gl_FragCoord.xy ) * 16.0; for ( int y = 0; y < 6; y ++ ) for ( int x = 0; x < 6; x ++ ) m = max( m, coc( zAt( ( o + vec2( float( x ), float( y ) ) * 2.8 + 1.0 ) * uRes.zw ) ) ); o0 = vec4( m ); }`;
  const WIDE = `
uniform sampler2D uSrc; uniform vec2 uStep; uniform float uReach;
void main() { float m = 0.0; for ( int y = -4; y <= 4; y ++ ) for ( int x = -4; x <= 4; x ++ ) { float d = max( abs( float( x ) ), abs( float( y ) ) ) - 1.0; float v = textureLod( uSrc, vUv + vec2( float( x ), float( y ) ) * uStep, 0.0 ).r; if ( v > d * 16.0 ) m = max( m, v ); } o0 = vec4( m ); }`;
  const LENS = COC + `
uniform sampler2D uSrc; uniform sampler2D uTile; uniform vec4 uRes; uniform float uSeed;
void main() {
  vec3 mid = textureLod( uSrc, vUv, 0.0 ).rgb; float R = textureLod( uTile, vUv, 0.0 ).r; if ( R < 0.7 ) { o0 = vec4( mid, 1.0 ); return; }
  float z = zAt( vUv ), c = coc( z ), n = 1.0; vec3 sum = mid; int N = int( clamp( 5.0 + R * R * 0.9, 8.0, float( TAPS ) ) );
  float a = fract( 52.9829189 * fract( dot( gl_FragCoord.xy + uSeed * 5.588238, vec2( 0.06711056, 0.00583715 ) ) ) ) * 6.2831853, q = fract( uSeed * 0.61803 );
  for ( int i = 0; i < N; i ++ ) {
    float r = sqrt( ( float( i ) + 0.25 + 0.5 * q ) / float( N ) ) * R; a += 2.39996323; vec2 p = vUv + vec2( cos( a ), sin( a ) ) * r * uRes.zw;
    float zs = zAt( p ), s = coc( zs ); if ( zs > z ) s = min( s, c * 1.6 );
    float m = smoothstep( r - 1.0, r + 1.0, s ); vec3 t = min( textureLod( uSrc, p, 0.0 ).rgb, vec3( 60.0 ) );
    sum += mix( sum / n, t, m ); n += 1.0;
  }
  o0 = vec4( sum / n, 1.0 );
}`;
  async function setup(w, h) {
    if (!F) { F = await import('/src/render/fullscreen.js'); fs = new F.Fullscreen(renderer); }
    if (w !== W || h !== H) {
      for (const x of [shown, sum, flat, blur, ...tiles]) x?.dispose(); tiles = [0, 1].map((i) => F.target(Math.ceil(w / 16), Math.ceil(h / 16), { name: `film tiles ${i}`, format: T.RedFormat, filter: i ? T.LinearFilter : T.NearestFilter })); W = w; H = h;
      shown = F.target(W, H, { name: 'film shown' }); sum = F.target(W, H, { name: 'film sum', type: T.HalfFloatType, filter: T.NearestFilter }); blur = F.target(W, H, { name: 'film lens' });
      if (out) { gl.deleteTexture(out.t); gl.deleteFramebuffer(out.f); } out = { t: gl.createTexture(), f: gl.createFramebuffer() }; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, out.t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGB10_A2, W, H); gl.bindFramebuffer(gl.FRAMEBUFFER, out.f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, out.t, 0); if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error('no picture of 10 bits'); renderer.resetState();
      flat = F.target(W, H, { name: 'film flat' });
      for (const r of ring) gl.deleteBuffer(r.buffer); ring = [0, 1, 2].map(() => { const buffer = gl.createBuffer(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, buffer); gl.bufferData(gl.PIXEL_PACK_BUFFER, W * H * 4, gl.STREAM_READ); return { buffer, busy: null }; }); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
      sys.scene && post.settings; post.out = shown;
    }
    add ??= F.fsMaterial('film add', 'uniform sampler2D uSrc; uniform float uShare; vec3 lin( vec3 c ) { return mix( c / 12.92, pow( ( c + 0.055 ) / 1.055, vec3( 2.4 ) ), step( 0.04045, c ) ); } void main() { o0 = vec4( lin( clamp( textureLod( uSrc, vUv, 0.0 ).rgb, 0.0, 1.0 ) ) * uShare, uShare ); }', { uSrc: { value: null }, uShare: { value: 1 } }, {}, { blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendEquation: T.AddEquation, transparent: true });
    encode ??= F.fsMaterial('film out', 'uniform sampler2D uSrc; void main() { vec3 c = textureLod( uSrc, vec2( vUv.x, 1.0 - vUv.y ), 0.0 ).rgb; c = mix( c * 12.92, 1.055 * pow( max( c, 1e-6 ), vec3( 1.0 / 2.4 ) ) - 0.055, step( 0.0031308, c ) ); o0 = vec4( c, 1.0 ); }', { uSrc: { value: null } });
    lens ??= F.fsMaterial('film lens', LENS, { uSrc: { value: null }, uDepth: { value: null }, uCam: { value: new T.Vector4() }, uLens: { value: new T.Vector3() }, uRes: { value: new T.Vector4() }, uSeed: { value: 0 } }, { TAPS: 96 });
    lens.uniforms.uTile ??= { value: null }; tileOf ??= F.fsMaterial('film tile', TILE, { uDepth: lens.uniforms.uDepth, uCam: lens.uniforms.uCam, uLens: lens.uniforms.uLens, uRes: lens.uniforms.uRes }); widen ??= F.fsMaterial('film wide', WIDE, { uSrc: { value: null }, uStep: { value: new T.Vector2() }, uReach: { value: 1 } });
    sys.lens = (src, depth, camera, cw, ch, frame) => {
      if (!glass) return src; const u = lens.uniforms, f = 18 / Math.tan(T.MathUtils.degToRad(glass.fov) / 2) / 1000;      // focal length in metres on a sensor of 36 mm
      const k = f * f / (glass.N * 0.036) * 0.5 * cw, most = Math.min(cw * 0.016, k * Math.max(1 / glass.focus, Math.abs(1 / glass.focus - 1 / 0.35))); if (most < 0.6) return src;
      u.uSrc.value = src; u.uDepth.value = depth; u.uCam.value.set(camera.near, camera.far, 0, 0); u.uLens.value.set(k, glass.focus, Math.max(1, most)); u.uRes.value.set(cw, ch, 1 / cw, 1 / ch); u.uSeed.value = frame % 61;
      fs.render(tileOf, tiles[0]); widen.uniforms.uSrc.value = tiles[0].texture; widen.uniforms.uStep.value.set(1 / tiles[0].width, 1 / tiles[0].height); fs.render(widen, tiles[1]); u.uTile.value = tiles[1].texture;
      fs.render(lens, blur); return blur.texture;
    };
  }
  /** Shaders: a still waits up to 170 s for the last one. Here it waits `patience` ms, and what is missing is told by name. */
  const quick = sys.render.parts.quick, whole = quick?.complete.bind(quick); let patience = 60000; const late = () => [...quick.open].map(([p, w]) => `built: ${w.map((x) => x[0].m.name).slice(0, 3)}`).concat([...quick.queue].filter((c) => c.hits > 0).map((c) => `queue: ${c.m.name} hits ${c.hits} wants ${c.wants.map((o) => (o ? (o.isBatchedMesh ? `batch${o._matricesTexture ? '' : ' without table'}` : o.name || o.type) : '-'))} ready ${c.ready}`));
  if (quick) {
    quick.complete = (draw) => whole(draw, patience);
    // twelve side by side, and whoever is finished without saying so is asked
    const since = new Map(); setInterval(() => { for (let i = 0; i < 6 && quick.queue.size && quick.open.size < 12; i++) quick.step(12); const now = performance.now(); for (const p of quick.open.keys()) { const t = since.get(p); if (t === undefined) since.set(p, now); else if (now - t > 5000) { gl.getProgramParameter(p.program, gl.LINK_STATUS); since.set(p, now); break; } } }, 120);
  }
  const settle = async () => { const s = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); for (;;) { const r = gl.clientWaitSync(s, 0, 0); if (r !== gl.TIMEOUT_EXPIRED) break; await wait(1); } gl.deleteSync(s); };
  function clear() { renderer.setRenderTarget(sum); renderer.setClearColor(0, 0); renderer.clear(true, false, false); }
  function gather(share) { add.uniforms.uSrc.value = shown.texture; add.uniforms.uShare.value = share; fs.render(add, sum); }
  /** Orders the finished picture from the card; comes back when a place is free. send(buffer) gets the bytes later, in order. */
  let line = Promise.resolve(), slot = 0;
  async function deliver(send) {
    const r = ring[slot]; slot = (slot + 1) % ring.length; if (r.busy) await r.busy;
    encode.uniforms.uSrc.value = sum.texture; fs.render(encode, flat);
    // half floats to 10 bits: a plain copy between the two buffers
    renderer.setRenderTarget(flat); const from = gl.getParameter(gl.FRAMEBUFFER_BINDING); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, from); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, out.f); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, out.f);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, r.buffer); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_INT_2_10_10_10_REV, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); gl.bindFramebuffer(gl.FRAMEBUFFER, null); renderer.state.bindFramebuffer(gl.FRAMEBUFFER, null); renderer.resetState();
    const s = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); const before = line;
    r.busy = line = (async () => {
      for (;;) { const x = gl.clientWaitSync(s, 0, 0); if (x !== gl.TIMEOUT_EXPIRED) break; await wait(1); } gl.deleteSync(s); const b = new Uint8Array(W * H * 4);
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, r.buffer); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, b); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); await before; await send(b);
    })();
  }

  // ------------------------------------------------------------------ a shot
  const AF = Object.getPrototypeOf(async function f() {}).constructor, run = async (src) => new AF('house', 'sys', 'THREE', src)(house, sys, T);
  const put = (v, shot) => { house.aim(v.pos, v.look, v.fov, v.roll); glass = shot.N ? { N: shot.N, focus: v.focus, fov: v.fov } : null; };
  const joints = new Map(), touched = (id, v) => { try { if (!joints.has(id)) joints.set(id, house.joint(id, v)); else house.joint(id, v); } catch (e) { return `${id}: ${e.message}`; } return null; };
  async function begin(shot, w, h, warm = true) {
    const t0 = performance.now(), problems = []; await setup(w, h); const view = path(shot), v = view(0);
    house.time(shot.time ?? 'afternoon', 0); sys.render.setExposure(shot.ev ?? null); glass = null; if (!traced) { traced = true; try { const { QUALITY } = await import('/src/render/config.js'); QUALITY.still.ssr = !window.__filmNoTrace; sys.render.quality('still'); } catch (e) { problems.push(`reflections: ${e.message}`); } } await house.view({ pos: v.pos, target: v.look, fov: v.fov });
    if (shot.warp !== undefined) sys.filmSpeed = shot.warp;
    for (const [id, x] of Object.entries(shot.groups ?? {})) house.group(id, x);
    for (const [id, x] of Object.entries(shot.joints ?? {})) { const p = touched(id, x); if (p) problems.push(p); }
    for (const s of [].concat(shot.before ?? [])) try { await run(s); } catch (e) { problems.push(`before: ${e.message}`); }
    // every place of the way once: rooms, shaders, mirrors and room pictures are there before the first picture counts
    const n = warm ? shot.warm ?? Math.max(2, Math.round(shot.seconds * 1.2)) : 0; if (warm)
    for (let i = n; i >= 0; i--) { put(view(shot.seconds * i / n), shot); glass = null; await house.converge(i ? 1 : 2); await settle(); }
    return { view, problems, ms: performance.now() - t0 };
  }
  async function finish(shot) { glass = null; sys.render.setExposure(null); for (const [id, v] of joints) try { house.joint(id, 0); } catch { /* gone */ } joints.clear(); for (const s of [].concat(shot.after ?? [])) try { await run(s); } catch { /* told before */ } }
  const post_ = (url, body) => fetch(url, { method: 'POST', body, headers: { 'content-type': 'application/octet-stream' } }).then((r) => { if (!r.ok) throw new Error(`recorder ${r.status}`); });

  const orders = {
    path,
    /** n pictures spread over the shot, each averaged from `soft` drawings. */
    async sheet(shot, { w, h, n = 8, soft = 10, url, at = null }) {
      const { view, problems, ms } = await begin(shot, w, h), T_ = at ?? Array.from({ length: n }, (_, i) => shot.seconds * (n > 1 ? i / (n - 1) : 0.5)), E = [...(shot.events ?? [])].sort((a, b) => a[0] - b[0]); let now = 0, k = 0; const seen = [];
      for (const [i, t] of T_.entries()) {
        while (k < E.length && E[k][0] <= t) { if (E[k][0] > now) { await house.step(E[k][0] - now); now = E[k][0]; } try { await run(E[k][1]); } catch (e) { problems.push(`event ${E[k][0]}: ${e.message}`); } k++; }
        if (t > now) { await house.step(t - now); now = t; } const v = view(t); put(v, shot); await house.converge(soft); clear(); const many = shot.N ? 6 : 1; for (let j = 0; j < many; j++) { if (j) house.frame(1e-5); gather(1 / many); } await deliver((b) => post_(`${url}&i=${i}`, b)); await line; seen.push({ t: +t.toFixed(2), pos: v.pos.map((x) => +x.toFixed(2)), rooms: house.visible().rooms.length, focus: +v.focus.toFixed(2) });
      }
      await finish(shot); return { problems, warm: Math.round(ms), seen };
    },
    /** Only the way, small: rooms, shaders and room pictures are there when the large pictures begin. */
    async warm(shot, { w, h }) { const r = await begin(shot, w, h); await finish(shot); return Math.round(r.ms); },
    /** The moving picture. subs drawings per picture while the shutter is open (share of the time between two pictures). */
    async film(shot, { w, h, fps = 60, subs = 4, shutter = 0.5, url, from = 0, to = null, warm = true }) {
      const { view, problems, ms } = await begin(shot, w, h, warm), total = Math.round(shot.seconds * fps), end = Math.min(total, to ?? total), E = [...(shot.events ?? [])].sort((a, b) => a[0] - b[0]), slow = shot.warp ?? 1, t0 = performance.now(); let k = 0, last = 0;
      put(view(from / fps), shot); await house.converge(6);
      for (let i = 0; i < end; i++) {
        const t = i / fps; while (k < E.length && E[k][0] <= t + 1e-6) { try { await run(E[k][1]); } catch (e) { problems.push(`event ${E[k][0]}: ${e.message}`); } k++; }
        if (i < from) { await house.step(1 / fps * slow); last = t + 1 / fps; continue; }
        if (i === from && from) { put(view(t), shot); await house.converge(12); }      // the light outside is worked out bit by bit while drawing: after a skip it has to catch up before the first picture
        clear();
        for (let s = 0; s < subs; s++) { const x = t + shutter * s / (subs * fps), dt = Math.max(0, x - last); last = x; put(view(x), shot); house.frame(Math.max(dt * slow, 1e-5)); gather(1 / subs); gl.flush(); if (s % 2) await settle(); }
        await deliver((b) => post_(`${url}&i=${i - from}`, b));
      }
      await line; await finish(shot); return { problems, warm: Math.round(ms), frames: end - from, msPerPicture: Math.round((performance.now() - t0) / Math.max(1, end - from)) };
    },
    /** Does the way go through something? Least room to all sides, and what lies between two places of the way. */
    async check(shot, gap = 0.12) {
      const view = path(shot), v0 = view(0), bad = []; await house.view({ pos: v0.pos, target: v0.look, fov: v0.fov }); const three = (p) => new T.Vector3(p[0], p[2], -p[1]); let was = null, least = 9; const D = []; for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) for (const z of [-1, 0, 1]) if (x || y || z) D.push(new T.Vector3(x, y, z).normalize());
      for (let t = 0; t <= shot.seconds + 1e-6; t += 1 / 20) { const p = three(view(t).pos); for (const d of D) { const h = sys.physics.raycast(p, d, 0.6); if (h && h.distance < least) least = h.distance; if (h && h.distance < gap) bad.push([+t.toFixed(2), +h.distance.toFixed(3), h.node?.name ?? '?']); } if (was && was.distanceTo(p) > 1e-4) { const d = p.clone().sub(was), h = sys.physics.raycast(was, d, d.length()); if (h) bad.push([+t.toFixed(2), 'through', h.node?.name ?? '?']); } was = p; }
      let speed = 0; for (let t = 0; t < shot.seconds; t += 0.1) { const a = view(t).pos, b = view(Math.min(shot.seconds, t + 0.1)).pos; speed = Math.max(speed, Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) * 10); }
      return { least: +least.toFixed(3), fastest: +speed.toFixed(2), bad: bad.slice(0, 20), count: bad.length };
    },
    stats: () => ({ W, H, ...house.stats() }), run, late, /** ms of each part of a picture, one after the other */
    async cost(shot, { w, h }) { const { view } = await begin(shot, w, h, false), px = new Uint8Array(4), sync = () => { renderer.setRenderTarget(null); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); renderer.resetState(); }, O = {}, time = (n, f) => { sync(); const t = performance.now(); f(); sync(); (O[n] ??= []).push(performance.now() - t); };
      const keep = sys.lens; for (let i = 0; i < 6; i++) { put(view(i / 60), shot); sys.lens = null; time('frame without lens', () => house.frame(1 / 120)); sys.lens = keep; time('frame with lens', () => house.frame(1 / 120)); time('gather', () => gather(0.5)); time('encode', () => { encode.uniforms.uSrc.value = sum.texture; fs.render(encode, flat); }); const t = performance.now(); await deliver(async () => {}); await line; (O.deliver ??= []).push(performance.now() - t); }
      await finish(shot); return Object.fromEntries(Object.entries(O).map(([k, v]) => [k, Math.round(v.sort((a, b) => a - b)[v.length >> 1])])); }, set patience(x) { patience = x; },
  };
  // an order that fails leaves the house as it was, too: an evening that stayed on made every shot after it dark (28 Dec)
  for (const k of ['sheet', 'film', 'cost']) { const f = orders[k]; orders[k] = async (shot, o) => { try { return await f(shot, o); } catch (e) { await finish(shot).catch(() => {}); throw e; } }; }
  return orders;
})();
