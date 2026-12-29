// Dev server of the house. Two rules shape this file:
//  1. Many builders edit files at once. A running page must never reload by itself (stills would break), so hot reload is off.
//     Reload the page by hand to get new code; every request is revalidated, so a reload always sees the newest files.
//  2. The dependency optimizer is off: three, Rapier and meshoptimizer are native ES modules, and a new import by any builder
//     must not trigger a re-bundle in the middle of a session.
//  3. The page gets all modules in one answer and may keep the files of the build (start.mjs). `?no=pack` = one request per module.
import { defineConfig } from 'vite';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { startPlugin, tagOf } from './start.mjs';

const APP = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(APP, '..');
const BASIS = path.join(APP, 'node_modules/three/examples/jsm/libs/basis');

const TYPES = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json', '.bin': 'application/octet-stream',
  '.ktx2': 'image/ktx2', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.avif': 'image/avif',
  '.svg': 'image/svg+xml', '.hdr': 'application/octet-stream', '.exr': 'application/octet-stream', '.js': 'text/javascript; charset=utf-8',
  '.wasm': 'application/wasm', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.wav': 'audio/wav', '.mp4': 'video/mp4', '.webm': 'video/webm', '.txt': 'text/plain; charset=utf-8',
};

const NAMED = /^\/start\/app\/.+-[\w-]{8}\.\w+$/;      // the finished program (bundle.mjs): the name holds what is in it
const WHOLE = 64 << 20;          // bytes: files up to this size are read and sent in one piece
/** Serves a folder with revalidation and range requests. An address with ?v=tag (start.mjs) may stay in the browser for good, but only while it is the tag of the file as it is. Always answers itself: a missing file is a 404, never the index page. */
function files(dir) {
  const base = path.resolve(dir);
  return (req, res) => {
    let rel;
    try { rel = decodeURIComponent((req.url || '/').split('?')[0]); } catch { res.statusCode = 400; res.end(); return; }
    const file = path.normalize(path.join(base, rel));
    if (file !== base && !file.startsWith(base + path.sep)) { res.statusCode = 403; res.end(); return; }
    fs.stat(file, (err, st) => {
      if (err || !st.isFile()) { res.statusCode = 404; res.setHeader('Content-Type', 'text/plain'); res.end('not found'); return; }
      // without W/ in front: Chrome throws parts of a file (the small pictures) away when their tag is a weak one, and asked for all of them again at every start
      const own = tagOf(st), tag = `"${own}"`;
      res.setHeader('Cache-Control', /[?&]v=([\w-]+)/.exec(req.url)?.[1] === own || NAMED.test(rel) ? 'public, max-age=31536000, immutable' : 'no-cache'); res.setHeader('ETag', tag); res.setHeader('Last-Modified', st.mtime.toUTCString()); res.setHeader('Accept-Ranges', 'bytes');
      res.setHeader('Content-Type', TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream');
      if (req.headers['if-none-match'] === tag) { res.statusCode = 304; res.end(); return; }
      let start = 0, end = st.size - 1; const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
      if (m && (m[1] || m[2])) {
        if (m[1]) { start = +m[1]; if (m[2]) end = Math.min(end, +m[2]); } else start = Math.max(0, st.size - +m[2]);
        if (start > end) { res.statusCode = 416; res.setHeader('Content-Range', `bytes */${st.size}`); res.end(); return; }
        res.statusCode = 206; res.setHeader('Content-Range', `bytes ${start}-${end}/${st.size}`);
      }
      res.setHeader('Content-Length', st.size ? end - start + 1 : 0);
      if (req.method === 'HEAD' || !st.size) { res.end(); return; }
      // in one piece: a stream sends 64 KB, waits for its turn, reads the next. On a full machine every turn takes 0.2 to 0.5 s, and a file of 6 MB took 12 to 32 s where one of 4.3 MB that is sent at once took 0.6 to 1.3 (27 Dec 06:35)
      if (end - start < WHOLE) {
        fs.open(file, 'r', (e, fd) => {
          if (e) { res.destroy(); return; } const want = end - start + 1, b = Buffer.allocUnsafe(want); let have = 0;
          const more = () => fs.read(fd, b, have, want - have, start + have, (x, n) => { have += n ?? 0; if (!x && n && have < want && !res.destroyed) { more(); return; } fs.close(fd, () => {}); if (x || have < want) res.destroy(); else res.end(b); }); more();
        }); return;
      }
      // pipe() alone leaves the file open when the browser goes away in the middle of a large map (reload, cancelled load): close it with the answer
      const read = fs.createReadStream(file, { start, end }); res.on('close', () => read.destroy()); read.on('error', () => res.destroy()).pipe(res);
    });
  };
}

function house() {
  const mount = (server) => {
    server.middlewares.use('/build', files(path.join(ROOT, 'build')));
    server.middlewares.use('/basis', files(BASIS));
  };
  return {
    name: 'house-files',
    configureServer: mount,
    configurePreviewServer: mount,
    generateBundle() {
      for (const f of ['basis_transcoder.js', 'basis_transcoder.wasm']) this.emitFile({ type: 'asset', fileName: `basis/${f}`, source: fs.readFileSync(path.join(BASIS, f)) });
    },
  };
}

export default defineConfig({
  root: APP,
  publicDir: false,
  plugins: [house(), startPlugin({ app: APP, build: path.join(ROOT, 'build') })],
  dev: { sourcemap: false },          // the lines are the same without: Vite only changes the addresses in the imports. With them the program had 47 MB instead of 7
  resolve: { dedupe: ['three'] },
  optimizeDeps: { noDiscovery: true, include: [] },
  server: {
    port: 5190, strictPort: true, host: 'localhost', hmr: false,
    fs: { allow: [APP, path.join(ROOT, 'spec')] },
    watch: { ignored: ['**/node_modules/**', '**/dist/**', '**/build/**', '**/assets-src/**', '**/*.tmp'] },
  },
  build: { target: 'es2022', outDir: 'dist', chunkSizeWarningLimit: 6000, sourcemap: true },
});
