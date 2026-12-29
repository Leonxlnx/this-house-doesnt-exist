// The finish as a filter chain for ffmpeg: table, light that glows into the film (halation, red orange round bright edges), fine soft bloom, corners a trace darker, grain. w, h = size of the picture.
export function chain({ w, h, look = 'film', grain = 5, glow = 0.16, halo = 0.10, vignette = 0.32, dir = 'cook/film/grade' }) {
  const s = w / 3840, b = Math.max(1, Math.round(34 * s)), r = Math.max(1, Math.round(13 * s));
  return [
    `[0:v]format=gbrp10le,lut3d=file=${dir}/${look}.cube:interp=tetrahedral,split=3[base][a][b]`,
    // what is bright, wide and soft
    `[a]curves=all='0/0 0.72/0 0.90/0.45 1/1',scale=${Math.round(w / 4) * 2 / 2}:-2:flags=area,gblur=sigma=${(b / 4).toFixed(2)}:steps=3,scale=${w}:${h}:flags=bicubic,format=gbrp10le[soft]`,
    `[b]curves=all='0/0 0.80/0 0.94/0.55 1/1',scale=${Math.round(w / 2)}:-2:flags=area,gblur=sigma=${(r / 2).toFixed(2)}:steps=3,colorchannelmixer=rr=1:gg=0.36:bb=0.12,scale=${w}:${h}:flags=bicubic,format=gbrp10le[red]`,
    `[base][soft]blend=all_mode=screen:all_opacity=${glow}[x]`, `[x][red]blend=all_mode=screen:all_opacity=${halo}[y]`,
    `[y]vignette=angle=${vignette}:mode=forward:dither=1,noise=c0s=${grain}:c1s=${grain}:c2s=${grain}:allf=t,format=gbrp10le[v]`,
  ].join(';');
}
if (process.argv[1]?.endsWith('chain.mjs')) console.log(chain({ w: +process.argv[2], h: +process.argv[3], look: process.argv[4] ?? 'film' }));
