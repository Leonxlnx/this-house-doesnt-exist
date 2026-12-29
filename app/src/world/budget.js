// One purse for everything that is not the picture itself: rooms that arrive, pictures and light maps on their way to the card, behaviours that are set up, sounds, stand-ins.
// Everybody takes from the same few milliseconds of a picture, so ten modules that are each "only 3 ms" cannot make one picture 30 ms long.
//   left()            ms still free in this picture        spend(name, ms)   what somebody took in a loop of his own
//   room(bytes)       may so much go to the card in this picture? (books it)
//   send(texture, o)  a texture goes up in rows over several pictures; resolves when all of it is there. Nobody may draw it before
//   near(roomId)      0 here, 1 in the picture, 2 where one is going, 3 next door, 5 and more: farther. The order for everything that is fetched or built
// How much: WALK while somebody walks, turns or presses something, STAND a moment after he stopped, BEHIND before the first picture. A picture that already takes long gets less, never nothing.
// Reached as sys.budget (world/work.js makes it). ?no=budget: 6 ms always and textures in one go, as until 27 Dec.
import { without } from '../render/config.js';
import { OUTSIDE } from './plan.js';

const WALK = 4, STAND = 12, BEHIND = 40, LEAST = 1.2;      // ms a picture
const SMALL = { walk: 10, stand: 24, share: 0.5, most: 40 }; // while the small house of the start (sys.first) is what one sees: more, and at least this share of the last picture
const LACK = { walk: 8, stand: 20, share: 0.3, most: 26 };   // after that, while a room in the picture is still the small one: nothing in it answers yet
const STEP = 1000 / 60, REST = 1.8;                        // a picture of the screen, and what the browser needs of it for itself
const CALM = 350;                                          // ms without a movement until somebody counts as standing
const MB = 1048576, UP = { walk: 0.5 * MB, lack: 1.25 * MB, stand: 3 * MB, behind: 96 * MB }, PIECE = 0.5 * MB;      // bytes to the card per picture, and in one call
const FENCES = 3, LATE = 70, HELD = 8000;                  // portions the card may still have before it; ms after which it counts as busy; ms that somebody may hold everything back (hold)
const AGAIN = 160;                                         // ms between two looks at who is near

/** Numbers of WebGL for blocks: [plain, sRGB]. What is not here goes up in one go. */
const BLOCKS = { 36492: [36492, 36493], 36494: [36494], 36495: [36495], 33776: [33776, 35916], 33777: [33777, 35917], 33778: [33778, 35918], 33779: [33779, 35919], 36283: [36283], 36284: [36284], 36285: [36285], 36286: [36286], 37492: [37492, 37493], 37496: [37496, 37497], 37808: [37808, 37840] };
const ONE = { list: [0] }, PLAIN = { 1023: ['RGBA', 4], 1030: ['RG', 2], 1028: ['RED', 1] }, BYTE = 1009, HALF = 1016;               // three's names for four, two and one channel, of 8 and of 16 bits

export function createBudget(sys) {
  const off = without(sys).has('budget'), line = [], fences = [], since = [], book = new Map(), order = new Map(); let gl = null, seen = -1, spent = 0, inside = 0, sent = 0, allow = BEHIND, mean = 0, moved = -1e9, looked = -1e9, room = null, tired = 0, held = 0, at = 0, ranked = -1e9, lacks = 0, lookedFor = -1e9;
  const cam = new Float64Array(7), dir = { x: 0, y: 0, z: 0, speed: 0 }, S = { pictures: 0, ms: 0, bytes: 0, textures: 0, buffers: 0, over: 0, most: 0, whole: 0, dropped: 0 };
  const live = () => !sys.shot && !sys.paused && sys.loop?.frames > 0;
  /** Somebody walks in the small house of the start already, and the engine has not drawn one picture: there is a loading picture no longer, so nothing may take long although nobody counts pictures yet (work.js tells when a new one has begun: fresh). */
  const early = () => !off && !!sys.first && sys.breath?.on !== false && !sys.shot && !sys.paused && !(sys.loop?.frames > 0), shared = () => live() || early();
  if (typeof addEventListener === 'function' && !sys.shot) for (const n of ['keydown', 'pointerdown', 'wheel']) addEventListener(n, () => { moved = performance.now(); }, { passive: true, capture: true });

  /** A new picture has begun: the purse is full again. Nobody has to call it, the first question of a picture does. */
  function begin() {
    const n = sys.loop?.frames ?? 0; if (n === seen || B.after) return; seen = n; mean += (inside - mean) * 0.05; inside = 0; if (spent > allow + 2) S.over++; if (spent > S.most && shared()) S.most = spent; S.pictures++; S.ms += spent; S.bytes += sent; spent = 0; sent = 0;
    if (!shared()) { allow = BEHIND; return; } step();
    const now = performance.now(), own = Math.max(0, (sys.loop?.ms || 0) - mean), next = Math.ceil((own + REST) / STEP) * STEP - REST - own;      // next: what is free until the screen asks for the picture
    B.moving = now - moved < CALM; allow = off ? 6 : B.moving ? Math.min(WALK, Math.max(LEAST, next)) : Math.min(STAND, Math.max(WALK, 31 - own));
    if (now - lookedFor > AGAIN) { lookedFor = now; lacks = lacking(); } const more = off ? null : sys.first || lacks === 2 ? SMALL : lacks ? LACK : null;
    if (more) allow = Math.max(B.moving ? more.walk : more.stand, Math.min(more.most, more.share * 1000 * (sys.dt || 0)));
  }
  /** 2: the room somebody stands in is not there yet, 1: one in the picture, 0: all of them are. */
  function lacking() { const W = sys.world, V = W?.visibility, R = W?.rooms; if (!V?.rects || !R) return 0; const none = (id) => { const r = R.get(id); return !!r && !r.loaded; }; if (none(V.cameraRoom)) return 2; for (const id of V.rects.keys()) if (id === OUTSIDE ? none('ext_yard') || none('ext_house') : none(id)) return 1; return 0; }
  /** Has the eye moved since the last picture? Breathing and the swing of a hand do not count. */
  function step() {
    const c = sys.camera; if (!c?.position) return; const p = c.position, q = c.quaternion, dt = Math.max(0.004, sys.dt || 1 / 60), x = p.x - cam[0], y = p.y - cam[1], z = p.z - cam[2], d = Math.sqrt(x * x + y * y + z * z), turn = 2 * Math.acos(Math.min(1, Math.abs(q.x * cam[3] + q.y * cam[4] + q.z * cam[5] + q.w * cam[6])));
    cam[0] = p.x; cam[1] = p.y; cam[2] = p.z; cam[3] = q.x; cam[4] = q.y; cam[5] = q.z; cam[6] = q.w; if (d > 3) { looked = -1e9; dir.speed = 0; return; }      // somebody was put elsewhere
    const k = Math.min(1, dt * 6); dir.x += (x / dt - dir.x) * k; dir.y += (y / dt - dir.y) * k; dir.z += (z / dt - dir.z) * k; dir.speed = Math.sqrt(dir.x * dir.x + dir.y * dir.y + dir.z * dir.z); if (d / dt > 0.2 || turn / dt > 0.15) moved = performance.now();
  }

  // ---------------------------------------------------------------- the card
  /** Bytes of this picture. A picture that takes three times as long may carry three times as much: what the card gets in a second stays the same, and never more than UP.stand. */
  const bytesOf = () => (shared() ? (B.moving && !sys.first ? Math.min(UP.stand, (lacks ? UP.lack : UP.walk) * Math.max(1, (sys.dt || 0) * 1000 / STEP / 1.2)) : sys.first ? UP.stand * Math.min(3, Math.max(1, (sys.dt || 0) * 30)) : UP.stand) : UP.behind);
  /**
   * Has the card taken in what it was sent? Never waits. Up to FENCES portions may be on their way, but nothing new while one of them is older than LATE: then the card builds a program or has its hands full,
   * and the page would stand still in front of it (27 Dec: 4.4 s in one call of 1 MB).
   */
  function ready() {
    if (held && shared()) { if (performance.now() - held < HELD) return false; held = 0; }
    if (!fences.length || !gl) return true; while (fences.length && (gl.getSyncParameter(fences[0], gl.SYNC_STATUS) === gl.SIGNALED || gl.isContextLost() || tired > 600)) { gl.deleteSync(fences.shift()); since.shift(); tired = 0; }
    if (!fences.length || (fences.length < FENCES && performance.now() - since[0] < LATE)) return true; tired++; return false;          // a card that never answers must not stop the house from loading
  }
  function mark() { gl ??= sys.renderer?.getContext?.() ?? null; if (!gl?.fenceSync || fences.length >= FENCES) return; fences.push(gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0)); since.push(performance.now()); gl.flush(); }

  /** The sizes of a texture as pieces of rows, or null when it can only go up whole. */
  function cut(t) {
    const data = t.isDataTexture || t.isDataArrayTexture || t.isData3DTexture; if (off || (t.generateMipmaps && !data) || t.isCubeTexture || t.isRenderTargetTexture) return null; const list = t.mipmaps?.length ? t.mipmaps : t.image?.data ? [t.image] : null; if (!list?.every((m) => m.data?.byteLength > 0)) return null;
    const layers = t.isCompressedArrayTexture || t.isDataArrayTexture || t.isData3DTexture ? t.image.depth : 0; if (t.image?.depth > 1 && !layers) return null;
    if (t.isCompressedTexture) { const f = BLOCKS[t.format]; if (!f) return null; const format = t.colorSpace === 'srgb' ? f[1] : f[0]; if (!format) return null; return { list, layers, format, type: 0, unit: 4 }; }
    const f = PLAIN[t.format]; if (!data || !f || (t.type !== BYTE && t.type !== HALF) || t.mipmaps?.length || t.flipY || t.premultiplyAlpha || t.updateRanges?.length || t.layerUpdates?.size) return null; return { list, layers, format: f[0], type: t.type, unit: 1, volume: t.isData3DTexture === true, sizes: t.generateMipmaps === true };          // sizes: the smaller ones are made by the card at the end
  }
  /** Makes the place on the card, without contents. */
  function open(j) {
    const r = sys.renderer, t = j.t; gl ??= r.getContext(); t.source.dataReady = false; try { r.initTexture(t); } finally { t.source.dataReady = true; } j.id = r.properties.get(t).__webglTexture; j.level = 0; j.row = 0; j.layer = 0; j.open = true; if (!j.id) throw new Error('no place on the card');
  }
  /** Sends the next rows, at most n bytes. Returns how many it were: 0 when not one row fits, unless it must (nothing else went to the card in this picture). */
  function rows(j, n, must) {
    if (j.bytes) {          // a buffer: the place for copies of the card is used, so nothing that three.js has bound changes
      gl ??= sys.renderer.getContext(); const take = Math.min(Math.max(4, Math.min(n, PIECE) & ~3), j.bytes.length - j.row); if (!j.gone?.()) { gl.bindBuffer(gl.COPY_WRITE_BUFFER, j.id); gl.bufferSubData(gl.COPY_WRITE_BUFFER, j.row, j.bytes, j.row, take); gl.bindBuffer(gl.COPY_WRITE_BUFFER, null); } else j.row = j.bytes.length - take;          // its room has gone in the meantime
      j.row += take; if (j.row >= j.bytes.length) j.level = 1; return take;
    }
    const { list, layers, format, type, unit } = j.how, m = list[j.level], count = Math.ceil(m.height / unit), one = m.data.byteLength / Math.max(1, layers) / count, many = unit === 1 && layers > 1 && j.row === 0 ? Math.min(layers - j.layer, Math.floor(Math.min(n, PIECE) / (one * count))) : 0, take = Math.min(count - j.row, Math.floor(Math.min(n, PIECE) / one) || (must ? 1 : 0)), y = j.row * unit, h = Math.min(m.height - y, take * unit), from = m.data.byteOffset + (j.layer * count + j.row) * one, len = take * one; if (!take) return 0;
    const state = sys.renderer.state, target = layers ? (j.how.volume ? gl.TEXTURE_3D : gl.TEXTURE_2D_ARRAY) : gl.TEXTURE_2D; state.bindTexture(target, j.id); let sent = len;
    if (unit === 4) { const v = new Uint8Array(m.data.buffer, from, len); if (layers) gl.compressedTexSubImage3D(target, j.level, 0, y, j.layer, m.width, h, 1, format, v); else gl.compressedTexSubImage2D(target, j.level, 0, y, m.width, h, format, v); } else {
      if (many > 1) sent = many * count * one; const half = type === HALF, v = half ? new Uint16Array(m.data.buffer, from, sent / 2) : new Uint8Array(m.data.buffer, from, sent), f = gl[format], g = half ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE; state.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); state.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); state.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      if (many > 1) { gl.texSubImage3D(target, j.level, 0, 0, j.layer, m.width, m.height, many, f, g, v); if ((j.layer += many) >= layers) { j.layer = 0; j.level++; } } else if (layers) gl.texSubImage3D(target, j.level, 0, y, j.layer, m.width, h, 1, f, g, v); else gl.texSubImage2D(target, j.level, 0, y, m.width, h, f, g, v);
    }
    if (many <= 1) { j.row += take; if (j.row >= count) { j.row = 0; if (++j.layer >= Math.max(1, layers)) { j.layer = 0; j.level++; } } } if (j.how.sizes && j.level >= list.length) gl.generateMipmap(target); return sent;
  }
  const size = (t) => { let n = 0; const l = t.mipmaps?.length ? t.mipmaps : [t.image]; for (const m of l) n += m?.data?.byteLength ?? (m?.width ? m.width * m.height * 4 : 0); return n; };

  /** Once per picture, before the other work: textures that wait, what one is about to see first. share: of the bytes of this picture, the rest is for the rooms. Returns true when something was sent. */
  function pump(share = 1) {
    begin(); if (!line.length || !ready()) return false; let left = shared() ? bytesOf() * share - (share > 1 ? 0 : sent) : UP.behind, any = false; const t0 = performance.now(); let anew = t0 - ranked > AGAIN; if (anew) ranked = t0; const end = t0 + (shared() ? Math.max(1, Math.min(left_(), WALK)) : BEHIND);
    let j = null; while (line.length && left > 0) {
      if (!j || line[at] !== j) { let best = Infinity; at = 0; for (let i = 0; i < line.length; i++) { const x = line[i]; if (anew || x.r < 0) x.r = x.rank ? x.rank() : 1; if (x.r < best) { best = x.r; at = i; } } anew = false; j = line[at]; } const k = at;          // what is half there goes on when nothing nearer has come
      try {
        if (!j.how) { const n = size(j.t); if (any && n > left) break; sys.renderer.initTexture(j.t); left -= n; sent += n; S.whole++; line.splice(k, 1); j.ok(j.t); any = true; } else {
          if (!j.open) { open(j); any = true; } else { const n = rows(j, left, sent === 0); if (!n) break; left -= n; sent += n; any = true; if (j.level >= j.how.list.length) { line.splice(k, 1); if (j.bytes) S.buffers++; else S.textures++; j.ok(j.t); } }
        }
      } catch (e) { line.splice(line.indexOf(j), 1); j.no(e); }
      if (performance.now() >= end) break;
    }
    if (any) { sys.renderer?.state?.unbindTexture?.(); mark(); } take('to the card', performance.now() - t0); return any;
  }

  // ---------------------------------------------------------------- who is near
  function look() {
    const now = performance.now(), W = sys.world, V = W?.visibility, P = W?.plan, here = V?.cameraRoom ?? null; if (now - looked < AGAIN && here === room) return; looked = now; room = here; order.clear(); if (!P || !V) return;
    const put = (id, r) => { const o = order.get(id); if (o === undefined || r < o) order.set(id, r); }, out = (r) => { for (const id of V.exteriorRooms ?? []) put(id, r + (id === 'ext_street' ? 0.3 : 0)); }, set = (id, r) => (id === OUTSIDE ? out(r) : put(id, r));
    const e = sys.camera?.matrixWorld?.elements, p = sys.camera?.position; let gx = dir.x, gy = dir.y, gz = dir.z, l = dir.speed; if (l < 0.4 && e) { gx = -e[8]; gy = -e[9] * 0.3; gz = -e[10]; l = Math.hypot(gx, gy, gz) || 1; }      // standing: where one looks
    set(here ?? OUTSIDE, 0); for (const id of V.rects?.keys?.() ?? []) set(id, 1);
    const ways = (id, base) => { for (const w of P.links.get(id) ?? []) { const other = w.a === id ? w.b : w.a, c = w.center; if (!p) { set(other, base + 1); continue; } const x = c.x - p.x, y = c.y - p.y, z = c.z - p.z, d = Math.sqrt(x * x + y * y + z * z) || 0.01, to = (x * gx + y * gy + z * gz) / (d * l), door = w.solid && !w.closed; set(other, base + (d < 6 && (to > 0.5 || d < 1.2 || door) ? Math.min(0.9, d * 0.12) : 1 + Math.min(0.9, d * 0.06))); } };
    ways(here ?? OUTSIDE, 2); for (const id of [...order.keys()]) if (id !== here && order.get(id) < 3) ways(id, order.get(id) < 2 ? 3 : order.get(id) + 1.2); let i = 0; for (const id of P.around(here ?? OUTSIDE)) put(id, 5 + 0.1 * i++);
  }
  function take(name, ms) { spent += ms; if (!B.after) inside += ms; let b = book.get(name); if (!b) book.set(name, (b = { n: 0, ms: 0, most: 0 })); b.n++; b.ms += ms; if (ms > b.most && shared()) b.most = ms; }
  const left_ = () => { begin(); return shared() ? Math.max(0, allow - spent) : BEHIND; };

  const B = {
    moving: false, after: false, stats: S,          // after: the picture is drawn already, what is done now does not count as part of it (loop.ms)
    begin, pump, ready, mark, live, early, /** A new picture of the small house: the purse is full again. */ fresh() { seen = -1; begin(); },
    left: left_, spend(name, ms) { begin(); take(name, ms); },
    /** 0: every room in the picture is the real one. 1: one is missing, 2: the one somebody stands in. Then its numbers go to the card before the large pictures (pictures.js) and get more of the bytes (work.js). */
    get lacks() { return live() ? lacks : 0; },
    /** What one picture may cost now. */
    get allow() { begin(); return allow; },
    /** true: nothing more to the card for now, somebody knows that it builds a large program. Ends by itself after 8 s. */
    get hold() { return held > 0; }, set hold(v) { held = v ? performance.now() : 0; },
    /** May n bytes go to the card in this picture? The first of a picture always may, however large it is. */
    room(n) { begin(); if (!shared()) { sent += n; return true; } if (sent > 0 && sent + n > bytesOf()) return false; if (!ready()) return false; sent += n; return true; },
    /** rank(): the smaller the sooner (near() of its room), asked again and again while it waits. */
    send(t, { name = t.name, rank = null } = {}) {
      const r = sys.renderer; if (!r?.initTexture) return Promise.resolve(t); if (sys.shot || off) { r.initTexture(t); return Promise.resolve(t); } let how = cut(t); if (how && !(r.properties && r.state && t.source)) how = null;
      return new Promise((yes, not) => { const j = { t, how, name, rank, ok: null, no: null, r: -1, open: false, id: null, level: 0, row: 0, layer: 0 }, away = () => { const k = line.indexOf(j); t.removeEventListener('dispose', away); if (k >= 0) { line.splice(k, 1); S.dropped++; yes(t); } }; j.ok = (x) => { t.removeEventListener('dispose', away); yes(x); }; j.no = (e) => { t.removeEventListener('dispose', away); not(e); }; t.addEventListener('dispose', away); line.push(j); B.wake?.(); });      // thrown away while it waits (pictures.js changes over to another size): its place on the card is gone, and its rows would be written into whatever is bound then (28 Dec: 255 times in one walk)
    },
    /** The contents of a buffer that has its place on the card already (warmup.js), in rows. gone(): its geometry was thrown away in the meantime. (Never ask gl.isBuffer: the page would wait for the card, once it was 4.8 s.) */
    fill(buffer, data, { name = 'buffer', rank = null, gone = null } = {}) { return new Promise((ok, no) => { line.push({ t: null, how: ONE, bytes: new Uint8Array(data.buffer, data.byteOffset, data.byteLength), name, rank, gone, ok, no, r: -1, open: true, id: buffer, level: 0, row: 0, layer: 0 }); B.wake?.(); }); },
    /** The same for a job of work.js: `yield* sys.budget.sending(texture)`. */
    *sending(t, o) { yield* B.waitFor(B.send(t, o)); return t; },
    /** A job of work.js waits for a promise without taking time from anybody. */
    *waitFor(p) { let done = false, bad = null; p.then(() => { done = true; }, (e) => { bad = e; done = true; }); while (!done) yield 'wait'; if (bad) throw bad; },
    get waiting() { return line.length; }, wake: null,
    near(id) { look(); return order.get(id) ?? 9; },
    /** Where one is going, metres a second. */
    way: dir,
    report() { const o = {}; for (const [k, b] of [...book].sort((x, y) => y[1].most - x[1].most).slice(0, 14)) o[k] = [b.n, +b.ms.toFixed(0), +b.most.toFixed(1)]; return { allow: +allow.toFixed(1), msAPicture: +(S.ms / Math.max(1, S.pictures)).toFixed(2), longest: +S.most.toFixed(1), tooMuch: S.over, sentMB: +(S.bytes / MB).toFixed(1), textures: S.textures, buffers: S.buffers, whole: S.whole, dropped: S.dropped, waiting: line.length, 'name: [times, ms, longest]': o }; },
  };
  return B;
}
