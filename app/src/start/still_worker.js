// Makes the still of the last visit (main.js keepStill) beside the page: smaller, looked at (black: not kept), as JPEG text. Reading a picture back from the card stood still for 110 to 300 ms on the page (27 Dec).
self.onmessage = async ({ data: { bitmap, width } }) => {
  try {
    const w = width, h = Math.round((w * bitmap.height) / bitmap.width), c = new OffscreenCanvas(w, h), x = c.getContext('2d'); x.imageSmoothingQuality = 'medium'; x.drawImage(bitmap, 0, 0, w, h); bitmap.close();
    const small = new OffscreenCanvas(8, 8), y = small.getContext('2d', { willReadFrequently: true }); y.drawImage(c, 0, 0, 8, 8); const p = y.getImageData(0, 0, 8, 8).data; let sum = 0; for (let i = 0; i < p.length; i += 4) sum += p[i] + p[i + 1] + p[i + 2];
    if (sum / 192 < 24) { self.postMessage(null); return; }      // black: something went wrong, or it is night
    const r = new FileReader(); r.onload = () => self.postMessage(r.result); r.onerror = () => self.postMessage(null); r.readAsDataURL(await c.convertToBlob({ type: 'image/jpeg', quality: 0.8 }));
  } catch { self.postMessage(null); }
};
