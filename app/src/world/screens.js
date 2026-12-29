// sys.screen: canvas pictures on 'screen' materials (TV, computer, oven clock, arcade cabinet). Drawn at up to 30 Hz, only while visible.
import * as THREE from 'three';

export function createScreens(sys, { materials, records }) {
  const list = new Set(); let turn = 0;
  /**
   * node: a mesh with a 'screen' material or any object that contains one. w, h: canvas size in pixels.
   * draw(ctx, t, handle): paint one frame; return false when nothing changed (saves the upload). hz: how often (default 30, 0 = only on redraw()).
   * Returns {canvas, ctx, texture, material, level (brightness, 0 = off), hz, redraw(), stop()} or null when there is no screen in the node.
   */
  function screen(node, w = 512, h = 288, draw = null, { hz = 30, strength } = {}) {
    let mesh = null; node?.traverse?.((n) => { if (!mesh && n.isMesh && (n.hsRec?.type === 'screen' || n.material?.userData?.hs?.type === 'screen')) mesh = n; });
    if (!mesh) { if (node?.isMesh) mesh = node; else { sys.report('screen', new Error(`no mesh with a screen material in "${node?.name ?? node}"`)); return null; } }
    const canvas = document.createElement('canvas'); canvas.width = w; canvas.height = h; const ctx = canvas.getContext('2d'); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, w, h);
    const texture = new THREE.CanvasTexture(canvas); texture.colorSpace = THREE.SRGBColorSpace; texture.flipY = false; texture.generateMipmaps = true; texture.minFilter = THREE.LinearMipmapLinearFilter; texture.anisotropy = 8;
    const base = mesh.hsRec?.material ?? mesh.material, material = materials.owns(base) ? materials.unique(base) : new THREE.MeshStandardMaterial({ color: 0x030303, roughness: 0.15 });
    material.emissiveMap = texture; material.emissive.setRGB(1, 1, 1); const full = strength ?? material.userData.hs?.def.strength ?? 1; material.emissiveIntensity = full; material.needsUpdate = true;
    const old = mesh.material; mesh.material = material; const r = records.byMesh.get(mesh); if (r) r.custom = true;
    const s = {
      canvas, ctx, texture, material, hz, dirty: true, last: -1e9, turn: -1, mesh,
      get level() { return material.emissiveIntensity / full; }, set level(v) { material.emissiveIntensity = full * Math.max(0, v); },
      set(v) { s.level = v; }, redraw() { s.dirty = true; },
      stop() { list.delete(s); if (mesh.material === material) mesh.material = old; if (r) r.custom = false; texture.dispose(); materials.drop(material); },
      draw,
    };
    list.add(s); return s;
  }
  /** Spreads the uploads: at most two canvases per frame, the ones that waited longest first. */
  function update() {
    if (!list.size) return; let done = 0; turn++;
    while (done < 2) {
      let s = null; for (const x of list) if (x.turn !== turn && (s === null || x.last < s.last) && due(x)) s = x; if (s === null) return; s.turn = turn;
      s.dirty = false; s.last = sys.time; let changed = true;
      if (s.draw) { try { changed = s.draw(s.ctx, sys.time, s) !== false; } catch (e) { sys.report('screen draw', e); s.hz = 0; } }
      if (changed) { s.texture.needsUpdate = true; done++; }
    }
  }
  /** Is it time for a new picture on it, and does anybody see that? */
  const due = (s) => s.dirty || (((s.hz > 0 && !!s.draw && sys.time - s.last >= 1 / s.hz - 0.004) || sys.time < s.last) && !s.mesh.hsRec?.culled && s.material.emissiveIntensity > 0);
  sys.screen = screen;
  return { screen, update, list, stats: () => ({ screens: list.size }) };
}
