// The whole app as ONE file, for the visits: node app/test/join/visits/pack.mjs      -> build/t/playtest/app/app.mjs
// Why: a visit reads about 400 source files, every one looked at by the virus scanner. With the machine full that took a quarter of an hour before the first step; one file takes seconds.
// The sources go through the same three replacements as in env.mjs (glob, env, the texture loader). run.mjs takes this file when it is there and says how old it is; --src takes the sources.
// Run it again after every change in app/src.
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
import { rolldown } from 'rolldown';

const HERE = import.meta.dirname, SRC = path.resolve(HERE, '../../../src'), OUT = path.resolve(HERE, '../../../../build/t/playtest/app'), KTX = path.resolve(HERE, '../ktx2.mjs');
const DEV = '({ PROD: false, DEV: true, MODE: "development" })', UTIL = ['behaviors/kitchen_util.js', 'behaviors/appliance_util.js'], t0 = Date.now(); let n = 0, newest = 0;
function glob(dir, p) {
  if (!p.includes('*')) return fs.existsSync(path.join(dir, p)) ? [p] : []; const deep = p.includes('/**/'), base = p.slice(0, p.search(/\/\*/)), ext = path.extname(p), out = [];
  const walk = (d) => { for (const e of fs.readdirSync(path.join(dir, d), { withFileTypes: true })) if (e.isDirectory()) { if (deep) walk(`${d}/${e.name}`); } else if (e.name.endsWith(ext)) out.push(`${d}/${e.name}`); }; if (fs.existsSync(path.join(dir, base))) walk(base); return out;
}
const entry = { '\0quiet': `import { MeshoptDecoder } from 'meshoptimizer/decoder'; MeshoptDecoder.useWorkers = () => {};`,
  '\0entry': `import '\0quiet'; ${UTIL.map((u, i) => `import * as u${i} from ${JSON.stringify(path.join(SRC, u))};`).join(' ')} import ${JSON.stringify(path.join(SRC, 'main.js'))}; export const SRC = { ${UTIL.map((u, i) => `${JSON.stringify(u)}: u${i}`).join(', ')} };` };
const b = await rolldown({ input: '\0entry', cwd: path.resolve(HERE, '../../..'), treeshake: false, onLog: (level, log) => { if (level !== 'info' && level !== 'debug' && !/EVAL|CIRCULAR/.test(log.code ?? '')) console.log(level, String(log.message).slice(0, 300)); }, plugins: [{ name: 'as env.mjs does it',
  resolveId(id) { if (entry[id]) return id; if (id.endsWith('.css')) return '\0css'; if (/KTX2Loader\.js$/.test(id)) return KTX; return null; },
  load(id) {
    if (entry[id]) return entry[id]; if (id === '\0css') return 'export default ""'; if (!id.endsWith('.js') || !path.resolve(id).startsWith(SRC)) return null; const dir = path.dirname(id); n++; newest = Math.max(newest, fs.statSync(id).mtimeMs);
    return fs.readFileSync(id, 'utf8').replace(/import\.meta\.glob\(\s*(\[[^\]]*\]|'[^']*')\s*(,\s*\{[^}]*\})?\s*\)/g, (_, list, opt = '') => { const names = [...list.matchAll(/'([^']*)'/g)].flatMap(([, p]) => glob(dir, p)); return `({${names.map((x) => `${JSON.stringify(x)}: ${/eager/.test(opt) ? JSON.stringify(x) : `() => import(${JSON.stringify(x)})`}`).join(', ')}})`; }).replaceAll('import.meta.env', DEV).replaceAll('import.meta.url', JSON.stringify(pathToFileURL(id).href));
  } }] });
fs.mkdirSync(OUT, { recursive: true }); const tmp = path.join(OUT, 'app.new.mjs'); await b.write({ file: tmp, format: 'esm', codeSplitting: false }); await b.close(); fs.renameSync(tmp, path.join(OUT, 'app.mjs'));      // whole or not at all
fs.writeFileSync(path.join(OUT, 'app.json'), JSON.stringify({ files: n, newest, made: Date.now() })); console.log(`${n} files of app/src, newest ${new Date(newest).toLocaleTimeString('de-DE')}, ${(fs.statSync(path.join(OUT, 'app.mjs')).size / 1e6).toFixed(1)} MB, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
