// A pause switch for a machine that has something else to do: while build/PAUSED exists no tool starts Blender or a browser.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const flag = path.join(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), 'build', 'PAUSED');
export const isPaused = () => fs.existsSync(flag);
export function stopIfPaused(tool) {
  if (!isPaused()) return;
  console.error(`[paused] build/PAUSED exists: ${tool} was not run. Delete that file to go on.`);
  process.exit(75);
}
/** The same for picture makers that need no Blender. */
export const stopOwnRenderer = stopIfPaused;
