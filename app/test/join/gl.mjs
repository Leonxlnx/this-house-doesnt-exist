// A WebGL2 context that draws nothing: it hands out objects, reads the uniforms and attributes out of the shader sources, checks the values that are
// sent (missing, NaN, wrong length), keeps every shader program for glsl.mjs and counts draws. Limits are those of the Radeon 780M through ANGLE d3d11.
import { preprocess } from './glsl.mjs'; import { stateOf } from './gl_state.mjs';

const K = { NO_ERROR: 0, POINTS: 0, LINES: 1, LINE_LOOP: 2, LINE_STRIP: 3, TRIANGLES: 4, FLOAT: 0x1406, UNSIGNED_INT: 0x1405, INT: 0x1404, UNSIGNED_SHORT: 0x1403, UNSIGNED_BYTE: 0x1401, VERTEX_SHADER: 0x8b31, FRAGMENT_SHADER: 0x8b30, TEXTURE0: 0x84c0, TEXTURE_2D: 0x0de1, TEXTURE_CUBE_MAP: 0x8513, TEXTURE_3D: 0x806f, TEXTURE_2D_ARRAY: 0x8c1a, TEXTURE_CUBE_MAP_POSITIVE_X: 0x8515, FRAMEBUFFER_COMPLETE: 0x8cd5, FRAMEBUFFER: 0x8d40, DRAW_FRAMEBUFFER: 0x8ca9, READ_FRAMEBUFFER: 0x8ca8, COLOR_ATTACHMENT0: 0x8ce0, DEPTH_ATTACHMENT: 0x8d00, BACK: 0x0405, NONE: 0, ZERO: 0, ONE: 1, FALSE: 0, TRUE: 1, HALF_FLOAT: 0x140b, SIGNALED: 0x9119, ALREADY_SIGNALED: 0x911a, CONDITION_SATISFIED: 0x911c, WAIT_FAILED: 0x911d, INVALID_INDEX: 0xffffffff };
const TYPE = { float: 0x1406, vec2: 0x8b50, vec3: 0x8b51, vec4: 0x8b52, int: 0x1404, ivec2: 0x8b53, ivec3: 0x8b54, ivec4: 0x8b55, uint: 0x1405, uvec2: 0x8dc6, uvec3: 0x8dc7, uvec4: 0x8dc8, bool: 0x8b56, bvec2: 0x8b57, bvec3: 0x8b58, bvec4: 0x8b59, mat2: 0x8b5a, mat3: 0x8b5b, mat4: 0x8b5c, sampler2D: 0x8b5e, samplerCube: 0x8b60, sampler3D: 0x8b5f, sampler2DShadow: 0x8b62, sampler2DArray: 0x8dc1, sampler2DArrayShadow: 0x8dc4, samplerCubeShadow: 0x8dc5, isampler2D: 0x8dca, isampler3D: 0x8dcb, isampler2DArray: 0x8dcf, usampler2D: 0x8dd2, usampler3D: 0x8dd3, usampler2DArray: 0x8dd7 };
const COUNT = { uniform1f: 1, uniform2f: 2, uniform3f: 3, uniform4f: 4 };
const LIMIT = { MAX_TEXTURE_IMAGE_UNITS: 16, MAX_VERTEX_TEXTURE_IMAGE_UNITS: 16, MAX_COMBINED_TEXTURE_IMAGE_UNITS: 32, MAX_TEXTURE_SIZE: 16384, MAX_CUBE_MAP_TEXTURE_SIZE: 16384, MAX_3D_TEXTURE_SIZE: 2048, MAX_ARRAY_TEXTURE_LAYERS: 2048, MAX_VERTEX_ATTRIBS: 16, MAX_VERTEX_UNIFORM_VECTORS: 4096, MAX_FRAGMENT_UNIFORM_VECTORS: 1024, MAX_VARYING_VECTORS: 30, MAX_SAMPLES: 8, MAX_DRAW_BUFFERS: 8, MAX_COLOR_ATTACHMENTS: 8, MAX_RENDERBUFFER_SIZE: 16384, MAX_UNIFORM_BUFFER_BINDINGS: 72, MAX_UNIFORMS_BLOCK_SIZE: 65536 };

/** Every uniform three.js would find: arrays once ("a[0]", size n), members of structures one by one. */
export function uniformsOf(code) {
  const structs = new Map(), out = new Map(), size = (s) => (s ? Number(Function(`return (${s})`)()) : 0), text = code.replace(/\b(highp|mediump|lowp)\b/g, '');
  for (const [, name, body] of text.matchAll(/struct\s+(\w+)\s*\{([^}]*)\}/g)) structs.set(name, [...body.matchAll(/(\w+)\s+([^;]+);/g)].flatMap(([, t, list]) => list.split(',').map((x) => { const m = /(\w+)\s*(?:\[([^\]]+)\])?/.exec(x); return [t, m[1], size(m[2])]; })));
  const add = (t, name, n) => { const s = structs.get(t); if (s) { for (let i = 0; i < (n || 1); i++) for (const [t2, m, k] of s) add(t2, `${name}${n ? `[${i}]` : ''}.${m}`, k); } else out.set(n ? `${name}[0]` : name, { name: n ? `${name}[0]` : name, type: TYPE[t] ?? 0, glsl: t, size: n || 1 }); };
  for (const [, t, list] of text.matchAll(/\buniform\s+(\w+)\s+([^;{]+);/g)) for (const x of list.split(',')) { const m = /(\w+)\s*(?:\[([^\]]+)\])?/.exec(x); add(t, m[1], size(m[2])); }
  return out;
}

let next = 0x20000;                 // numbers for constants whose real value nobody needs
export const programs = [], counts = { draws: 0, triangles: 0, uniforms: 0, textures: 0, programs: 0 };

export let gpuState = null;
export function fakeGL(canvas, note) {
  let serial = 0; const made = (kind) => ({ kind, id: ++serial }), ext = new Map(), state = { program: null };
  const extension = (n) => { if (/astc|etc|pvrtc|s3tc_srgb/i.test(n)) return null; if (n === 'WEBGL_multi_draw') return { multiDrawElementsWEBGL: (m, c, co, t, o, oo, n2) => tally(n2), multiDrawArraysWEBGL: (m, f, fo, c, co, n2) => tally(n2) }; if (n === 'WEBGL_lose_context') return { loseContext() {}, restoreContext() {} }; if (n === 'WEBGL_debug_renderer_info') return { UNMASKED_VENDOR_WEBGL: 1, UNMASKED_RENDERER_WEBGL: 2 }; return new Proxy({}, { get: (t, k) => (typeof k === 'string' && /^[A-Z]/.test(k) ? constant(k) : undefined) }); };
  const constant = (k) => (K[k] ??= next++), nameOf = (v) => Object.keys(K).find((k) => K[k] === v && v >= 0x20000) ?? '', gpu = stateOf(note, constant, nameOf, counts), tally = (n = 1) => { counts.draws++; counts.triangles += n; gpu.check(state.program); };
  const send = (kind) => (addr, ...v) => {
    counts.uniforms++; if (!addr) return; if (addr.sampler) { const n = `${addr.name}`, l = state.program.units, was = l.get(n), x = v[0]; if (typeof x === 'number') { if (was) was[0] = x; else l.set(n, [x]); } else l.set(n, [...x]); } const matrix = /^uniformMatrix/.test(kind), arr = matrix ? v[1] : v[0], where = `${state.program?.name}: ${addr.name}`; if (v.length > (matrix ? 2 : 1) || /[fiu]$/.test(kind)) { const n = COUNT[kind]; if (n && v.length !== n) note('uniform', `${where} gets ${v.length} numbers`); for (const x of v) if (typeof x !== 'number' && typeof x !== 'boolean') { note('uniform', `${where} gets ${x}`); break; } else if (Number.isNaN(x)) { note('uniform', `${where} gets NaN`); break; } return; }
    if (!arr || arr.length === undefined) { note('uniform', `${where} gets ${arr}`); return; } for (let i = 0; i < arr.length; i++) if (Number.isNaN(arr[i]) || arr[i] === undefined) { note('uniform', `${where} gets ${arr[i]} at ${i}`); break; }
  };
  gpuState = gpu;
  const own = {
    canvas, drawingBufferColorSpace: 'srgb', get drawingBufferWidth() { return canvas.width; }, get drawingBufferHeight() { return canvas.height; },
    getContextAttributes: () => ({ alpha: false, antialias: false, depth: false }), isContextLost: () => false, getError: () => 0, getExtension(n) { if (!ext.has(n)) ext.set(n, extension(n)); return ext.get(n); }, getSupportedExtensions: () => ['EXT_color_buffer_float', 'EXT_texture_compression_bptc', 'WEBGL_multi_draw', 'KHR_parallel_shader_compile'],
    getParameter(p) { for (const k in LIMIT) if (constant(k) === p) return LIMIT[k]; if (p === constant('VERSION')) return 'WebGL 2.0 (stand-in)'; if (p === constant('SHADING_LANGUAGE_VERSION')) return 'WebGL GLSL ES 3.00'; if (p === constant('SCISSOR_BOX') || p === constant('VIEWPORT')) return new Int32Array([0, 0, canvas.width, canvas.height]); if (p === constant('MAX_TEXTURE_MAX_ANISOTROPY_EXT')) return 16; return 0; },
    getShaderPrecisionFormat: () => ({ precision: 23, rangeMin: 127, rangeMax: 127 }), getInternalformatParameter: () => new Int32Array([4]), checkFramebufferStatus: () => K.FRAMEBUFFER_COMPLETE,
    createShader: (type) => ({ ...made('shader'), type, source: '' }), shaderSource(s, src) { s.source = src; }, getShaderParameter: () => true, getShaderInfoLog: () => '', getShaderSource: (s) => s.source,
    createProgram: () => ({ ...made('program'), shaders: [], name: '' }), attachShader(p, s) { p.shaders.push(s); }, getProgramInfoLog: () => '',
    linkProgram(p) {
      const [vs, fs] = [K.VERTEX_SHADER, K.FRAGMENT_SHADER].map((t) => p.shaders.find((s) => s.type === t)?.source ?? ''); p.vertex = vs; p.fragment = fs; p.name = /#define SHADER_NAME (\S+)/.exec(fs)?.[1] ?? ''; counts.programs++;
      try { const V = preprocess(vs), F = preprocess(fs); p.uniforms = [...new Map([...uniformsOf(V), ...uniformsOf(F)]).values()]; p.attributes = [...V.matchAll(/^\s*(?:layout\s*\([^)]*\)\s*)?in\s+(?:highp\s+|mediump\s+)?(\w+)\s+(\w+)\s*;/gm)].map(([, t, n]) => ({ name: n, type: TYPE[t], size: 1 })); gpu.learn(p, V, F); } catch (e) { note('shader', `${p.name}: ${e.message}`); p.uniforms = []; p.attributes = []; }
      programs.push(p);
    },
    getProgramParameter: (p, k) => (k === constant('ACTIVE_UNIFORMS') ? p.uniforms.length : k === constant('ACTIVE_ATTRIBUTES') ? p.attributes.length : k === constant('ACTIVE_UNIFORM_BLOCKS') ? 0 : true), getActiveUniform: (p, i) => p.uniforms[i], getActiveAttrib: (p, i) => p.attributes[i], getAttribLocation: (p, n) => p.attributes.findIndex((a) => a.name === n), getUniformLocation: (p, name) => { const u = p.uniforms.find((u) => u.name === name || u.name === `${name}[0]`); return u ? { name: u.name, sampler: /sampler/.test(u.glsl ?? '') } : null; }, getUniformBlockIndex: () => K.INVALID_INDEX, useProgram(p) { state.program = p; },
    drawElements: (m, n) => tally(n / 3), drawArrays: (m, f, n) => tally(n / 3), drawElementsInstanced: (m, n, t, o, c) => tally((n / 3) * c), drawArraysInstanced: (m, f, n, c) => tally((n / 3) * c),
    getQueryParameter: (q, k) => (k === constant('QUERY_RESULT_AVAILABLE') ? true : 1), getSyncParameter: () => K.SIGNALED, clientWaitSync: () => K.ALREADY_SIGNALED, createTexture: () => { counts.textures++; return made('texture'); }, ...gpu.own,
  };
  return new Proxy(own, { get(t, k) {
    if (k in t) return t[k]; if (typeof k === 'symbol') return undefined; if (/^[A-Z][A-Z0-9_]*$/.test(k)) return constant(k);
    let f; if (/^uniform(Matrix)?\d/.test(k)) f = send(k); else if (/^create/.test(k)) f = () => made(k.slice(6).toLowerCase()); else if (/^is[A-Z]/.test(k)) f = () => true; else if (/^(get|bind|active|tex|compressed|copy|clear|delete|enable|disable|blend|depth|stencil|color|cull|front|poly|pixel|generate|buffer|vertex|frame|render|draw|read|blit|invalidate|scissor|viewport|sampler|hint|line|flush|finish|begin|end|fence|compile|detach|sample|validate|uniform|transform|pause|resume|wait|query)/.test(k)) f = () => undefined; else { note('gl', `gl.${k} is not known`); return undefined; }
    t[k] = f; return f;
  }, set(t, k, v) { t[k] = v; return true; } });
}
