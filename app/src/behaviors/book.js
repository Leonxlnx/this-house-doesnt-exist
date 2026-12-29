// Books of the study (blender/assets/study/book.py). A book in the hand opens with the right mouse button or E and comes up to read; the same again turns the page,
// the wheel turns forward and back, holding the button closes it. Letting go of the book closes it on the way.
// The open book is made here from the two materials of the closed one: cover and two printed spreads per atlas (cells 10 and 11), paper from study_pages.
// Own frame of the open book: x to the right, y out of the pages, z towards the foot of the page; the right edge of the spine is x = 0.
const CW = 682, CH = 512, N = 2048;                                            // atlas: 3 x 4 cells
const NX = 10, NL = 14;                                                        // steps across a page block, across the turning leaf
const OPEN = 0.55, SHUT = 0.36, RISE = 0.42, TURN = 0.62;                      // seconds
const HOLD = 0.45;                                                             // seconds of the button that close the book
const DIST = 0.40, DROP = 0.045, LEAN = 0.24;                                  // reading: metres before the eyes, below the middle, radians it leans back
const smooth = (x) => { const t = x < 0 ? 0 : x > 1 ? 1 : x; return t * t * (3 - 2 * t); };
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const nameOf = (m) => { const x = Array.isArray(m.material) ? m.material[0] : m.material; return x?.userData?.hs?.name ?? x?.name ?? ''; };

/** A net of rows x cols points with its own arrays, so that nothing is allocated while a page turns. */
class Sheet {
  constructor(T, rows, cols, uv, flip = false) {
    const n = rows * cols, g = (this.g = new T.BufferGeometry()), ix = []; this.rows = rows; this.cols = cols; this.p = new Float32Array(n * 3); this.n = new Float32Array(n * 3);
    for (let r = 0; r < rows - 1; r++) for (let c = 0; c < cols - 1; c++) { const a = r * cols + c, b = a + cols; if (flip) ix.push(a, a + 1, b, a + 1, b + 1, b); else ix.push(a, b, a + 1, a + 1, b, b + 1); }
    g.setAttribute('position', new T.BufferAttribute(this.p, 3)); g.setAttribute('normal', new T.BufferAttribute(this.n, 3)); this.uv = new T.BufferAttribute(new Float32Array(n * 2), 2); g.setAttribute('uv', this.uv); g.setIndex(ix); this.map(uv); g.boundingSphere = new T.Sphere(new T.Vector3(), 0.6);
  }
  map(uv) { const a = this.uv.array; for (let r = 0; r < this.rows; r++) for (let c = 0; c < this.cols; c++) { const k = (r * this.cols + c) * 2; uv(c / (this.cols - 1), r / (this.rows - 1), a, k); } this.uv.needsUpdate = true; }
  /** Columns run to +x and rows to +z: the face looks to +y. flip turns it over. */
  set(r, c, x, y, z, nx, ny, nz = 0) { const k = (r * this.cols + c) * 3; this.p[k] = x; this.p[k + 1] = y; this.p[k + 2] = z; this.n[k] = nx; this.n[k + 1] = ny; this.n[k + 2] = nz; }
  done() { this.g.attributes.position.needsUpdate = true; this.g.attributes.normal.needsUpdate = true; }
}

export default {
  name: 'book',
  setup(node, hs, sys) {
    this.node = node; this.hs = hs; this.sys = sys; this.body = []; node.traverse((m) => { if (m.isMesh) this.body.push(m); }); this.open = 0; this.want = 0; this.rise = 0; this.page = 0; this.turn = 0; this.dir = 0; this.next = 0; this.show = null; this.off = [];
    this.spread = hs.pose === 'open'; this.off.push(sys.events.on('drop', (e) => { if (e.node === node) this.close(); }));
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; this.remove(); },
  get held() { return this.sys.grab?.held === this.node; },
  get reading() { return this.want === 1; },

  // ---------------------------------------------------------------- the open book
  make() {
    if (this.show) return true; const { hs, sys } = this, T = sys.THREE, w = hs.w, h = hs.h, t = hs.t; if (!(w > 0) || !this.body.length) return false;
    let cover = null, paper = null; for (const m of this.body) { const n = nameOf(m); if (/books_/.test(n)) cover ??= m.material; else if (/pages/.test(n)) paper ??= m.material; } cover ??= this.body[0].material; paper ??= this.body[this.body.length - 1].material;
    this.mats = []; const plain = (m, color) => { const x = Array.isArray(m) ? m[0] : m, n = x?.userData?.hs?.name ?? x?.name; if (!n) return x; const c = new T.MeshStandardMaterial({ name: n, color, roughness: 0.8 }); this.mats.push(c); return c; };       // world.adopt replaces it by the finished material of that name
    const C = plain(cover, 0xb9b0a0), P = plain(paper, 0xe9e4d8);
    const cell = hs.cell ?? 0, cx = (cell % 3) * CW, cy = Math.floor(cell / 3) * CH, b = hs.soft ? 0.0005 : 0.0024; this.b = b; this.o = hs.soft ? 0.0004 : 0.0033; this.pw = w - (hs.soft ? 0.0005 : 0.0050); this.tb = (t - 2 * b) / 2;
    const at = (x, y, a, k) => { a[k] = (cx + x) / N; a[k + 1] = (cy + y) / N; }, blank = (u, v, a, k) => at(5 + 2 * u, 8 + 490 * v, a, k), front = (u, v, a, k) => at(376 + u * 302, 2 + v * 508, a, k), back = (u, v, a, k) => at(304 - u * 302, 2 + v * 508, a, k), spine = (u, v, a, k) => at(307 + u * 66, 2 + v * 508, a, k);
    const root = (this.show = new T.Group()); root.name = 'open_book'; root.visible = false; this.right = new T.Group(); this.spine = new T.Group(); this.left = new T.Group(); root.add(this.right, this.spine); this.spine.add(this.left);
    const add = (parent, sheet, mat, name) => { const m = new T.Mesh(sheet.g, mat); m.name = name; m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; parent.add(m); (this.sheets ??= []).push(sheet); return m; };
    // a board: outside, inside and a rim. s = 1: right (back cover), -1: left (front cover); `up` is the side of the pages
    const board = (parent, s, x0, x1, outside, name) => {
      const S = new Sheet(T, 2, 2, outside, s > 0), I = new Sheet(T, 2, 2, blank, s < 0), E = new Sheet(T, 2, 8, (u, v, a, k) => at(6 + v, 8 + u * 480, a, k), s < 0), zs = h / 2;
      for (let r = 0; r < 2; r++) for (let c = 0; c < 2; c++) { S.set(r, c, s * (c ? x1 : x0), 0, r ? zs : -zs, 0, -1); I.set(r, c, s * (c ? x1 : x0), b, r ? zs : -zs, 0, 1); }
      const ring = [[x0, -zs, 0, -1], [x1, -zs, 1, 0], [x1, zs, 0, 1], [x0, zs, -1, 0]]; for (let r = 0; r < 2; r++) for (let c = 0; c < 8; c++) { const e = ring[c >> 1], q = ring[((c + 1) >> 1) % 4]; E.set(r, c, s * q[0], r ? b : 0, q[1], s * e[2], 0, e[3]); }
      S.done(); I.done(); E.done(); add(parent, S, C, name); add(parent, I, C, name + '_in'); add(parent, E, C, name + '_edge');
    };
    // u runs from the joint to the fore edge, on the spine from the back cover to the front cover
    board(this.right, 1, 0, w, back, 'back_cover'); board(this.left, -1, 0, w, front, 'front_cover'); board(this.spine, -1, 0, t, spine, 'spine_cover');
    // blocks: printed upper side, three cut edges
    this.blocks = [1, -1].map((s) => { const parent = s > 0 ? this.right : this.left, top = new Sheet(T, 2, NX + 1, () => {}, s < 0), sides = [0, 1].map((k) => new Sheet(T, 2, NX + 1, (u, v, a, i) => { a[i] = v * this.tb; a[i + 1] = u * w; }, s !== (k ? 1 : -1))), fore = new Sheet(T, 2, 2, (u, v, a, k) => { a[k] = u * this.tb; a[k + 1] = v * h; }, s > 0);
      const B = { s, top, sides, fore, mesh: add(parent, top, C, s > 0 ? 'page_right' : 'page_left') }; add(parent, sides[0], P, 'pages_head'); add(parent, sides[1], P, 'pages_foot'); add(parent, fore, P, 'pages_fore'); return B; });
    // the leaf: two faces with their own print
    this.leaf = [new Sheet(T, 2, NL + 1, () => {}), new Sheet(T, 2, NL + 1, () => {}, true)]; this.leafMesh = this.leaf.map((l, i) => { const m = add(root, l, C, i ? 'leaf_back' : 'leaf_front'); m.visible = false; return m; });
    this.V = new T.Vector3(); this.Q = new T.Quaternion(); this.V2 = new T.Vector3(); this.V3 = new T.Vector3(); this.Q2 = new T.Quaternion(); this.E = new T.Euler(0, 0, 0, 'YXZ'); this.home = { p: new T.Vector3(), q: new T.Quaternion() }; const pose = hs.pose, m4 = new T.Matrix4();
    if (pose === 'flat') this.home.p.set(-w / 2, 0, 0); else if (pose === 'open') this.home.p.set(t / 2, 0, 0); else { m4.makeBasis(new T.Vector3(0, 0, -1), new T.Vector3(1, 0, 0), new T.Vector3(0, -1, 0)); this.home.q.setFromRotationMatrix(m4); this.home.p.set(-t / 2, h / 2, w / 2); }
    this.print(); this.fold(this.open); this.sys.scene.add(root); try { sys.world?.adopt?.(root); } catch { /* optional */ } return true;
  },
  remove() { const g = this.show; if (!g) return; this.show = null; try { this.sys.world?.release?.(g); } catch { /* gone */ } g.removeFromParent(); for (const s of this.sheets ?? []) s.g.dispose(); this.sheets = null; for (const m of this.mats) m.dispose(); for (const m of this.body) m.visible = true; },
  /** Print of page p: even ones are left pages, odd ones right pages; two spreads take turns. s: 1 when u runs from the gutter to the right, -1 to the left. */
  face(sheet, p) { const pair = Math.floor(p / 2), left = p % 2 === 0, cell = 10 + ((((pair + (this.hs.cell ?? 0)) % 2) + 2) % 2), cx = (cell % 3) * CW, cy = Math.floor(cell / 3) * CH; sheet.map((u, v, a, k) => { a[k] = (cx + 341 + (left ? -1 : 1) * (3 + u * 334)) / N; a[k + 1] = (cy + 3 + v * 506) / N; }); },
  /** The two open pages, and during a turn the leaf with what comes below it. */
  print() {
    const p = this.page * 2, [R, L] = this.blocks; if (!this.dir) { this.face(L.top, p); this.face(R.top, p + 1); return; }
    const q = this.next * 2; if (this.dir > 0) { this.face(L.top, p); this.face(R.top, q + 1); this.face(this.leaf[0], p + 1); this.face(this.leaf[1], q); } else { this.face(L.top, q); this.face(R.top, p + 1); this.face(this.leaf[0], q + 1); this.face(this.leaf[1], p); }
  },
  /** Height of the page block at the share u of its width; o = how far the book is open. */
  height(u, o) { const x = u * this.pw, full = this.tb; return this.b + full * (1 - 0.72 * o * Math.exp(-x / 0.0085)) + o * (0.0014 * Math.sin(Math.PI * Math.min(1, u)) - 0.0020 * u ** 3); },
  /** o: 0 closed, 1 open. The spine stands up when the book is closed and lies flat when it is open, the front half turns with it. */
  fold(o) {
    const { hs } = this, t = hs.t, h = hs.h / 2 - this.o, q = (-Math.PI / 2) * (1 - o); this.spine.rotation.z = q; this.left.position.set(-t, 0, 0); this.left.rotation.z = q;       // both hinges turn by the same angle
    for (const B of this.blocks) {
      const s = B.s, gut = -(t / 2) * o;
      for (let c = 0; c <= NX; c++) {
        const u = (c / NX) ** 1.6, x = gut * (1 - u) + u * this.pw, y = this.height(u, o), e = 0.02, d = (this.height(Math.min(1, u + e), o) - this.height(Math.max(0, u - e), o)) / (2 * e * this.pw), l = Math.hypot(1, d);
        for (let r = 0; r < 2; r++) B.top.set(r, c, s * x, y, r ? h : -h, (-s * d) / l, 1 / l);
        for (let k = 0; k < 2; k++) { const S = B.sides[k], z = k ? h : -h; for (let r = 0; r < 2; r++) { const i = (r * S.cols + c) * 3; S.p[i] = s * x; S.p[i + 1] = r ? this.b * 0.9 : y; S.p[i + 2] = z; S.n[i] = 0; S.n[i + 1] = 0; S.n[i + 2] = k ? 1 : -1; } }
      }
      const y1 = this.height(1, o); for (let r = 0; r < 2; r++) { B.fore.set(r, 0, s * this.pw, this.b * 0.9, r ? h : -h, s, 0); B.fore.set(r, 1, s * this.pw, y1, r ? h : -h, s, 0); } B.top.done(); B.fore.done(); for (const S of B.sides) S.done();
    }
  },
  /** a: 0 on the right, 1 on the left. The free edge leads, the paper follows in a bow. */
  bend(a) {
    const { hs } = this, t = hs.t, h = hs.h / 2 - this.o - 0.0006, cx = -t / 2, w = this.pw + t / 2 - 0.0008, F = this.leaf[0], B = this.leaf[1], ds = 1 / NL, lift = smooth(Math.min(1, 5 * a, 5 * (1 - a))); let x = 0, y = 0, px = 0, py = 0;
    for (let c = 0; c <= NL; c++) {
      const u = c / NL, s = a < 0.5 ? 1 : -1, ang = Math.PI * smooth(a * 1.42 - 0.42 * (1 - u)); if (c) { x += Math.cos(ang) * ds * w; y += Math.sin(ang) * ds * w; }
      const rest = this.height(u, 1) + 0.0004, qx = cx + s * u * w * (1 - lift) + x * lift, base = this.height(0, 1), qy = rest * (1 - lift) + (base + y + 0.0008) * lift; let nx = -(qy - py), ny = qx - px; if (!c) { nx = -Math.sin(ang) * lift; ny = Math.cos(ang) * lift + s * (1 - lift); } const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l; px = qx; py = qy;
      for (let r = 0; r < 2; r++) { const z = r ? h : -h; F.set(r, c, qx + nx * 0.00008, qy + ny * 0.00008, z, nx, ny); B.set(r, c, qx - nx * 0.00008, qy - ny * 0.00008, z, -nx, -ny); }
    }
    F.done(); B.done();
  },

  // ---------------------------------------------------------------- what the reader does
  start() { if (!this.make()) return false; if (this.want) return true; this.want = 1; if (this.spread) this.open = 1; for (const m of this.body) m.visible = false; this.show.visible = true; this.sys.audio?.play?.('page_turn', { at: this.node, gain: 0.45, rate: 0.9 }); return true; },
  close() { if (!this.want) return; this.want = 0; if (this.dir) this.settle(); this.sys.audio?.play?.('book_close', { at: this.node, gain: this.spread ? 0.12 : 0.4 }); },
  flip(d) {
    if (!this.show || !this.want || this.open < 0.9) return; if (this.dir) { if (this.turn < 0.7) return; this.settle(); } const n = this.page + d; if (n < 0) return; this.dir = d; this.next = n; this.turn = 0; this.print(); this.bend(d > 0 ? 0 : 1); for (const m of this.leafMesh) m.visible = true;
    this.sys.audio?.play?.('page_turn', { at: this.node, gain: 0.5 });
  },
  settle() { this.page = this.next; this.dir = 0; this.turn = 0; this.print(); for (const m of this.leafMesh) m.visible = false; },
  place() {
    const { show, node, sys, home } = this, k = smooth(this.rise), cam = sys.camera; node.updateWorldMatrix(true, false); node.getWorldQuaternion(this.Q); this.V.copy(home.p).applyMatrix4(node.matrixWorld); this.Q.multiply(home.q);
    // before the eyes: pages towards the reader, the middle of the spread in the middle of the view
    if (k > 0) { cam.updateWorldMatrix(true, false); this.E.setFromQuaternion(cam.getWorldQuaternion(this.Q2)); this.E.x = clamp(this.E.x, -1.15, 0.5) + Math.PI / 2 - LEAN; this.E.z = 0; this.Q2.setFromEuler(this.E); const d = Math.max(DIST, this.hs.h * 1.45, this.hs.w * 1.35);
      this.V2.set(0, -DROP - this.hs.h * 0.08, -d).applyMatrix4(cam.matrixWorld); this.V3.set(this.hs.t / 2, -this.tb, 0).applyQuaternion(this.Q2); this.V2.add(this.V3); this.V.lerp(this.V2, k); this.Q.slerp(this.Q2, k); }
    show.position.copy(this.V); show.quaternion.copy(this.Q);
  },
  update(dt) {
    if (!this.show) return; const on = this.want === 1; if (on && !this.held) this.close(); const was = this.open;
    this.open = this.spread ? 1 : clamp(this.open + (on ? (this.rise > 0.25 ? dt / OPEN : 0) : -dt / SHUT), 0, 1); this.rise = clamp(this.rise + (on ? dt / RISE : -dt / SHUT), 0, 1); if (this.open !== was) this.fold(smooth(this.open));
    if (this.dir) { this.turn += dt / TURN; if (this.turn >= 1) this.settle(); else { const e = smooth(this.turn); this.bend(this.dir > 0 ? e : 1 - e); } }
    if (!on && this.rise <= 0 && (this.spread || this.open <= 0)) { this.remove(); return; } this.place();
  },
  interact(kind, ev) {
    if (!ev?.tool || !this.held) return false; if (kind === 'press') { this.wheel = 0; return true; }
    if (kind === 'drag') { this.wheel = (this.wheel ?? 0) + (ev.wheel || 0); if (Math.abs(this.wheel) >= 1) { this.flip(this.wheel > 0 ? 1 : -1); this.wheel = 0; this.turned = true; } return true; }
    if (kind === 'release') { if (this.turned) { this.turned = false; return true; } if (!this.reading) this.start(); else if ((ev.time ?? 0) > HOLD) this.close(); else this.flip(1); return true; }
    if (kind === 'use') { if (this.reading) this.flip(1); else this.start(); return true; } return false;
  },
};
