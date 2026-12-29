// Looks from a second thread where the main thread is: prints its call stack every "every" milliseconds. import { watch } from './watch.mjs'; watch(20000)
import { Worker } from 'node:worker_threads';
export function watch(every = 20000) {
  const code = `const { Session } = require('node:inspector'); const s = new Session(); s.connectToMainThread(); let t0 = Date.now();
    s.on('Debugger.paused', ({ params }) => { const l = params.callFrames.slice(0, 14).map((f) => f.functionName + ' ' + f.url.split('/').slice(-2).join('/') + ':' + (f.location.lineNumber + 1) + ':' + f.location.columnNumber); require('node:fs').writeSync(1, '[after ' + Math.round((Date.now() - t0) / 1000) + ' s]\\n  ' + l.join('\\n  ') + '\\n'); s.post('Debugger.resume'); });
    s.post('Debugger.enable'); setInterval(() => s.post('Debugger.pause'), ${every});`;
  const w = new Worker(code, { eval: true }); w.unref(); return w;
}
