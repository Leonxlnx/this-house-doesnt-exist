// No behaviour of bath and laundry may leave garbage behind in every frame. Runs the tests "garbage" of house.bath and house.laundry with the switches
// they need for that (without them these tests only say so). node app/test/house.alloc.test.mjs
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
let bad = 0;
for (const f of ['house.bath', 'house.laundry']) bad += spawnSync(process.execPath, ['--expose-gc', '--no-concurrent-recompilation', fileURLToPath(new URL(`./${f}.test.mjs`, import.meta.url)), 'garbage'], { stdio: 'inherit' }).status ? 1 : 0;
process.exit(bad);
