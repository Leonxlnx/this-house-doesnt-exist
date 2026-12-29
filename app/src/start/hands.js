// The files of the first picture, as fast as they can come. Found on 28 Dec 03:36 (build/t/fast_start/rd/wait_a.log): between the script and the first picture nobody waited for the card or for a shader, all of it
// (2 to 22 s on the full machine) was the way of eight files: fetch a worker, let it begin, unzip, add up 30 MB of numbers. Now that is done once, at build time (app/first.mjs): the numbers as the
// card wants them, in six pieces that come side by side, asked for in the first line of the page, no worker in between. Where it is missing or old, workers unpack the eight small files as before. `?no=hold` = the way before.
/** The objects of world/instant_worker.js out of the finished file: nothing is copied, the numbers are looked at where they lie. */
export function whole(ab) {
  const v = new DataView(ab); if (ab.byteLength < 8 || v.getUint32(0, true) !== 0x31304648) throw new Error('not a file of app/first.mjs'); const n = v.getUint32(4, true), base = 8 + n, KIND = { Uint8Array, Uint16Array, Uint32Array, Int8Array, Int16Array, Int32Array, Float32Array };
  const walk = (x) => { if (Array.isArray(x)) return x.map(walk); if (!x || typeof x !== 'object') return x; if (x.$) return new KIND[x.$[0]](ab, base + x.$[1], x.$[2]); const o = {}; for (const k of Object.keys(x)) o[k] = walk(x[k]); return o; };
  return new Map(Object.entries(walk(JSON.parse(new TextDecoder().decode(new Uint8Array(ab, 8, n))).parts)));
}

/**
 * Stands where world/instant.js expects its worker (option `worker`): postMessage({nr, url, kind, sizes}) and onmessage({data: {nr, r | error}}). index: build/instant/index.json or a promise of it.
 * What the finished file holds is answered from it; every other room goes to one of two workers of the usual kind (make), which are not made before the first of them is wanted.
 * arrived: the file is here (true), or there is none (false).
 */
export function createHands(index, make, { base = '/build/instant/', count = 2, get = globalThis.fetch.bind(globalThis), where = globalThis.location?.href } = {}) {
  const hands = [], work = new Map(), log = { asked: 0, here: 0, rooms: 0 }, kept = new Map(); let again = false, parts = null, over = false, broken = false; const now = () => Math.round(performance.now()), name = (u) => u.split('?')[0].split('/').pop();
  const begin = async (j) => { const e = j?.first; if (!e?.files?.length) return false; log.asked = now(); const all = new Uint8Array(e.bytes); let at = 0;
    await Promise.all(e.files.map(async (p) => { const from = at; at += p.bytes; const r = await get(new URL(`${base}${p.file}?v=${p.tag}`, where).href, { priority: 'high' }); if (!r.ok) throw new Error(`${p.file}: ${r.status}`); const b = await r.arrayBuffer(); if (b.byteLength !== p.bytes) throw new Error(`${p.file}: ${b.byteLength} bytes instead of ${p.bytes}`); all.set(new Uint8Array(b), from); }));
    log.here = now(); parts = whole(all.buffer); log.rooms = parts.size; return true; };
  const arrived = (async () => { try { return await begin(await index); } catch (e) { console.info(`[first] ${e?.message ?? e}`); return false; } })();
  const failed = () => { if (broken || over) return; broken = true; for (const h of hands.splice(0)) h.w.terminate(); work.clear(); H.onerror?.(); };          // then instant.js reads its files in the page, as it always could
  function give(m) {
    if (over) return; if (broken) { H.onerror?.(); return; }
    const l = [...hands].sort((a, b) => a.load - b.load)[0]; let h = l; if (!l || (l.load && hands.length < count)) try { const w = make(); h = { w, load: 0 }; w.onmessage = ({ data }) => { const j = work.get(data.nr); j?.free(); work.delete(data.nr); if (data.r && j && again) kept.set(j.name, data.r); H.onmessage?.({ data }); }; w.onerror = failed; hands.push(h); } catch { if (!l) { failed(); return; } }
    h.load++; work.set(m.nr, { name: name(m.url), free() { h.load--; } }); h.w.postMessage(m);
  }
  const H = {
    onmessage: null, onerror: null, arrived, log,
    postMessage(m) { arrived.then(() => { const k = name(m.url), r = parts?.get(k); if (!r) { give(m); return; } parts.delete(k); kept.set(k, r); if (!over) H.onmessage?.({ data: { nr: m.nr, r } }); }); },
    /** The same files once more, for the canvas of the engine: rooms the real house does not have yet stand there as small ones (render/waiting.js). What has been unpacked for the first canvas is given out a second time. */
    again() {
      again = true; let own = null, end = false; const G = { onmessage: null, onerror: null, terminate() { end = true; own?.terminate(); own = null; kept.clear(); },
        postMessage(m) { arrived.then(() => { if (end) return; const k = name(m.url), r = kept.get(k); if (r) { kept.delete(k); G.onmessage?.({ data: { nr: m.nr, r } }); return; } if (!own) { own = make(); own.onmessage = (e) => G.onmessage?.(e); own.onerror = () => G.onerror?.(); } own.postMessage(m); }); } }; return G;
    },
    /** Nobody needs them a second time any more. */
    forget() { again = false; kept.clear(); },
    terminate() { if (!again) kept.clear(); over = true; for (const h of hands.splice(0)) h.w.terminate(); work.clear(); parts = null; },
  };
  return H;
}
