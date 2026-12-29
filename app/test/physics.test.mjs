// All headless physics checks, one process per file, side by side. Run: node app/test/physics.test.mjs [names of files, e.g. joints props]
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ALL = ['units', 'world', 'joints', 'contents', 'props', 'player', 'load', 'rooms', 'kitchen_late'], names = process.argv.slice(2).length ? process.argv.slice(2) : ALL;
const runFile = (name) => new Promise((done) => {
  const p = spawn(process.execPath, [fileURLToPath(new URL(`./physics.${name}.test.mjs`, import.meta.url))], { stdio: ['ignore', 'pipe', 'pipe'] }); let out = '';
  p.stdout.on('data', (d) => (out += d)); p.stderr.on('data', (d) => (out += d)); p.on('close', (code) => { console.log(`== ${name}\n${out.trimEnd()}`); done(code === 0); });
});
const good = await Promise.all(names.map(runFile)), bad = names.filter((_, i) => !good[i]);
console.log(bad.length ? `\nfailed: ${bad.join(', ')}` : '\nall files passed'); process.exit(bad.length ? 1 : 0);
