// A short number for a text: made.js (page), made_worker.js (beside the page) and app/made.mjs (node) compare with it whether a file of build/made still fits.
export function digest(text) { let a = 0xdeadbeef, b = 0x41c6ce57; for (let i = 0; i < text.length; i++) { const c = text.charCodeAt(i); a = Math.imul(a ^ c, 2654435761); b = Math.imul(b ^ c, 1597334677); } a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909); b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909); return ((b >>> 0) * 1048576 + ((a >>> 0) >>> 12)).toString(36); }
/** The number of what goes in. */
export const inputOf = (input) => digest(JSON.stringify(input ?? null));
