// A reader for GLSL ES 3.00 that finds what a driver would refuse, without a graphics card: preprocessor, unknown and doubled names, types of every
// operation and call (the language converts nothing by itself: 1 and 1.0 are different), what may be written to, varyings and uniforms of both
// stages, reserved words. No proof that a driver is content: precision, limits of the hardware and the HLSL behind ANGLE are not looked at.

const TOKEN = /\s+|0[xX][0-9a-fA-F]+[uU]?|(?:\d+\.\d*|\.\d+|\d+(?=[eE]))(?:[eE][+-]?\d+)?[fF]?|\d+[uU]?|[A-Za-z_]\w*|<<=|>>=|&&|\|\||\^\^|<=|>=|==|!=|\+\+|--|<<|>>|[-+*/%&|^]=|./gy;
const split = (s) => { const out = []; TOKEN.lastIndex = 0; let m; while ((m = TOKEN.exec(s))) if (m[0].trim()) out.push(m[0]); return out; };
const word = (t) => /^[A-Za-z_]/.test(t ?? '');

/** The source as the compiler sees it: comments and unused branches gone, macros filled in. One line of the source stays one line. */
export function preprocess(src) {
  const text = src.replace(/\\\r?\n/g, ' ').replace(/\/\*[\s\S]*?\*\//g, (c) => ' ' + c.replace(/[^\n]/g, '')).replace(/\/\/.*$/gm, ''), macros = new Map([['GL_ES', { body: ['1'] }], ['__VERSION__', { body: ['300'] }], ['GL_FRAGMENT_PRECISION_HIGH', { body: ['1'] }]]), out = [], stack = [];
  const live = () => stack.every((s) => s.on), lines = text.split('\n');
  const expand = (toks, busy = new Set()) => {
    if (!toks.some((t) => macros.has(t))) return toks; const r = []; for (let i = 0; i < toks.length; i++) {
      const t = toks[i], m = word(t) && !busy.has(t) ? macros.get(t) : null; if (!m) { r.push(t); continue; } let body = m.body;
      if (m.args) { if (toks[i + 1] !== '(') { r.push(t); continue; } let d = 0; const args = [[]]; for (i++; i < toks.length; i++) { const x = toks[i]; if (x === '(' && ++d === 1) continue; if (x === ')' && --d === 0) break; if (x === ',' && d === 1) args.push([]); else args.at(-1).push(x); } if (d) throw new Error(`macro ${t}: bracket is not closed on its line`); if (m.args.length && args.length !== m.args.length) throw new Error(`macro ${t} gets ${args.length} arguments`); const filled = args.map((a) => expand(a, busy)); body = m.body.flatMap((x) => { const k = m.args.indexOf(x); return k < 0 ? [x] : filled[k]; }); }
      r.push(...expand(body, new Set([...busy, t])));
    } return r;
  };
  const test = (rest, line) => { const toks = split(rest).filter((t, i, a) => t); let js = ''; for (let i = 0; i < toks.length; i++) { if (toks[i] === 'defined') { const p = toks[i + 1] === '('; const n = toks[i + (p ? 2 : 1)]; js += macros.has(n) ? ' 1 ' : ' 0 '; i += p ? 3 : 1; } else js += expand([toks[i]]).map((t) => (word(t) ? ` U(${JSON.stringify(t)}) ` : /^\d+u$/i.test(t) ? t.slice(0, -1) : t)).join(' '); } return !!Function('U', `return (${js})`)((n) => { throw new Error(`#if uses ${n}, which nobody defines (line ${line})`); }); };
  lines.forEach((l, n) => {
    const d = /^\s*#\s*(\w*)\s*(.*)$/.exec(l); if (!d) { out.push(live() ? expand(split(l)).join(' ') : ''); return; } out.push(''); const [, k, rest] = d, on = live();
    if (k === 'ifdef' || k === 'ifndef' || k === 'if') { const v = on && (k === 'if' ? test(rest, n + 1) : macros.has(rest.trim().split(/\s/)[0]) === (k === 'ifdef')); stack.push({ on: v, done: v || !on }); } else if (k === 'elif') { const s = stack.at(-1); if (s.done) s.on = false; else { s.on = true; s.on = live() && test(rest, n + 1); s.done = s.on; } } else if (k === 'else') { const s = stack.at(-1); if (!s) throw new Error(`#else without #if (line ${n + 1})`); s.on = !s.done; s.done = true; } else if (k === 'endif') { if (!stack.pop()) throw new Error(`#endif without #if (line ${n + 1})`); } else if (!on) return; else if (k === 'define') { const m = /^(\w+)(\(([^)]*)\))?\s*(.*)$/.exec(rest); if (!m) throw new Error(`#define ${rest}`); const body = split(m[4]), old = macros.get(m[1]); if (old && old.body.join(' ') !== body.join(' ')) throw new Error(`${m[1]} is defined twice, "${old.body.join(' ')}" and "${body.join(' ')}"`); macros.set(m[1], { body, args: m[2] ? m[3].split(',').map((s) => s.trim()).filter(Boolean) : null }); } else if (k === 'undef') macros.delete(rest.trim()); else if (k === 'error') throw new Error(`#error ${rest}`);
  });
  if (stack.length) throw new Error('#if without #endif'); return out.join('\n');
}

// ---------------------------------------------------------------- types
const VEC = { float: 'vec', int: 'ivec', uint: 'uvec', bool: 'bvec' }, parts = (t) => { const m = /^([iub]?)vec([234])$/.exec(t); if (m) return { b: { '': 'float', i: 'int', u: 'uint', b: 'bool' }[m[1]], n: +m[2] }; if (/^(float|int|uint|bool)$/.test(t)) return { b: t, n: 1 }; return null; }, vec = (b, n) => (n === 1 ? b : VEC[b] + n);
const mat = (t) => { const m = /^mat([234])(?:x([234]))?$/.exec(t); return m ? { c: +m[1], r: +(m[2] ?? m[1]) } : null; }, matName = (c, r) => (c === r ? `mat${c}` : `mat${c}x${r}`), TYPES = new Set(['void', 'float', 'int', 'uint', 'bool', ...[2, 3, 4].flatMap((n) => [`vec${n}`, `ivec${n}`, `uvec${n}`, `bvec${n}`, `mat${n}`, ...[2, 3, 4].map((m) => `mat${n}x${m}`)]), ...['', 'i', 'u'].flatMap((p) => ['2D', '3D', 'Cube', '2DArray'].map((s) => `${p}sampler${s}`)), 'sampler2DShadow', 'samplerCubeShadow', 'sampler2DArrayShadow']);
const RESERVED = new Set('attribute varying coherent volatile restrict readonly writeonly resource atomic_uint noperspective patch sample subroutine common partition active asm class union enum typedef template this goto inline noinline public static extern external interface long short double half fixed unsigned superp input output hvec2 hvec3 hvec4 dvec2 dvec3 dvec4 fvec2 fvec3 fvec4 sampler3DRect filter image1D image2D image3D imageCube sampler1D sampler2DRect sizeof cast namespace using switch case default lowp mediump highp precision in out inout uniform layout centroid flat smooth invariant const struct return if else for while do break continue discard true false'.split(' '));

// ---------------------------------------------------------------- built-in functions: F genType, I, U, B the same for int, uint, bool; f i u b one number
const SIG = new Map(), def = (names, ...list) => { for (const n of names.split(' ')) SIG.set(n, [...(SIG.get(n) ?? []), ...list.map((s) => { const m = /^(\S+?)\((.*)\)$/.exec(s); return { ret: m[1], args: m[2].split(',') }; })]); };
def('radians degrees sin cos tan asin acos atan sinh cosh tanh asinh acosh atanh exp log exp2 log2 sqrt inversesqrt floor trunc round roundEven ceil fract normalize dFdx dFdy fwidth', 'F(F)'); def('atan pow reflect', 'F(F,F)'); def('abs sign', 'F(F)', 'I(I)'); def('mod', 'F(F,F)', 'F(F,f)'); def('modf', 'F(F,F)');
def('min max', 'F(F,F)', 'F(F,f)', 'I(I,I)', 'I(I,i)', 'U(U,U)', 'U(U,u)'); def('clamp', 'F(F,F,F)', 'F(F,f,f)', 'I(I,I,I)', 'I(I,i,i)', 'U(U,U,U)', 'U(U,u,u)'); def('mix', 'F(F,F,F)', 'F(F,F,f)', 'F(F,F,B)'); def('step', 'F(F,F)', 'F(f,F)'); def('smoothstep', 'F(F,F,F)', 'F(f,f,F)'); def('isnan isinf', 'B(F)');
def('floatBitsToInt', 'I(F)'); def('floatBitsToUint', 'U(F)'); def('intBitsToFloat', 'F(I)'); def('uintBitsToFloat', 'F(U)'); def('packSnorm2x16 packUnorm2x16 packHalf2x16', 'uint(vec2)'); def('unpackSnorm2x16 unpackUnorm2x16 unpackHalf2x16', 'vec2(uint)');
def('length', 'float(F)'); def('distance dot', 'float(F,F)'); def('cross', 'vec3(vec3,vec3)'); def('faceforward', 'F(F,F,F)'); def('refract', 'F(F,F,f)'); def('lessThan lessThanEqual greaterThan greaterThanEqual', 'B(F,F)', 'B(I,I)', 'B(U,U)'); def('equal notEqual', 'B(F,F)', 'B(I,I)', 'B(U,U)', 'B(B,B)'); def('any all', 'bool(B)'); def('not', 'B(B)');
for (const n of [2, 3, 4]) { def('transpose inverse', `mat${n}(mat${n})`); def('determinant', `float(mat${n})`); def('matrixCompMult', `mat${n}(mat${n},mat${n})`); def('outerProduct', `mat${n}(vec${n},vec${n})`); }
for (const p of ['', 'i', 'u']) {
  const r = `${p}vec4`; for (const [s, c, sz, ld] of [['2D', 'vec2', 'ivec2', 'ivec2'], ['3D', 'vec3', 'ivec3', 'ivec3'], ['Cube', 'vec3', 'ivec2', null], ['2DArray', 'vec3', 'ivec3', 'ivec3']]) {
    const t = `${p}sampler${s}`, off = s === '3D' ? 'ivec3' : 'ivec2', g = c === 'vec2' || s === '2DArray' ? 'vec2' : 'vec3'; def('texture', `${r}(${t},${c})`, `${r}(${t},${c},float)`); def('textureLod', `${r}(${t},${c},float)`); def('textureGrad', `${r}(${t},${c},${g},${g})`); def('textureSize', `${sz}(${t},int)`); if (ld) { def('texelFetch', `${r}(${t},${ld},int)`); def('texelFetchOffset', `${r}(${t},${ld},int,${off})`); def('textureOffset', `${r}(${t},${c},${off})`, `${r}(${t},${c},${off},float)`); def('textureLodOffset', `${r}(${t},${c},float,${off})`); }
  } def('textureProj', `${r}(${p}sampler2D,vec3)`, `${r}(${p}sampler2D,vec4)`);
}
def('texture', 'float(sampler2DShadow,vec3)', 'float(sampler2DShadow,vec3,float)', 'float(samplerCubeShadow,vec4)', 'float(sampler2DArrayShadow,vec4)'); def('textureLod textureProj', 'float(sampler2DShadow,vec3,float)'); def('textureOffset', 'float(sampler2DShadow,vec3,ivec2)'); def('textureGrad', 'float(sampler2DShadow,vec3,vec2,vec2)', 'float(sampler2DArrayShadow,vec4,vec2,vec2)', 'float(samplerCubeShadow,vec4,vec3,vec3)'); def('textureSize', 'ivec2(sampler2DShadow,int)', 'ivec3(sampler2DArrayShadow,int)', 'ivec2(samplerCubeShadow,int)');
const GEN = { F: 'float', I: 'int', U: 'uint', B: 'bool' }, ONE = { f: 'float', i: 'int', u: 'uint', b: 'bool' };
function builtin(name, args) {
  for (const s of SIG.get(name)) { if (s.args.length !== args.length) continue; let n = 0, ok = true; s.args.forEach((a, i) => { if (!ok) return; if (GEN[a]) { const p = parts(args[i]); if (!p || p.b !== GEN[a] || (n && p.n !== n)) ok = false; else n = p.n; } else if ((ONE[a] ?? a) !== args[i]) ok = false; }); if (ok) return GEN[s.ret] ? vec(GEN[s.ret], n || 1) : s.ret; } return null;
}

// ---------------------------------------------------------------- the reader
const PREC = [['||'], ['^^'], ['&&'], ['|'], ['^'], ['&'], ['==', '!='], ['<', '>', '<=', '>='], ['<<', '>>'], ['+', '-'], ['*', '/', '%']];

/** Problems of one stage. Returns {errors: [text], inputs, outputs, uniforms, samplers: used ones}. stage: 'vertex' | 'fragment'. */
export function check(source, stage) {
  const errors = [], code = preprocess(source), lines = code.split('\n'), toks = [], at = []; lines.forEach((l, n) => { for (const t of split(l)) { toks.push(t); at.push(n); } }); let i = 0, loops = 0, fn = null;
  const fail = (m, p = i) => { const n = at[Math.min(p, at.length - 1)] ?? 0; const e = `${m}   [line ${n + 1}: ${lines[n].slice(0, 170)}]`; if (!errors.includes(e)) errors.push(e); }, peek = (k = 0) => toks[i + k], is = (t) => toks[i] === t, eat = (t) => (toks[i] === t ? (i++, true) : false), need = (t) => { if (toks[i] === t) i++; else { fail(`"${t}" expected, "${toks[i]}" found`); throw errors; } };
  const structs = new Map(), funcs = new Map(), io = { inputs: new Map(), outputs: new Map(), uniforms: new Map(), used: new Set() }, precision = new Set(['sampler2D', 'samplerCube']); if (stage === 'vertex') precision.add('float').add('int'); else precision.add('int');
  const scopes = [new Map()], find = (n) => { for (let k = scopes.length - 1; k >= 0; k--) { const v = scopes[k].get(n); if (v) return v; } return null; }, put = (n, v) => { if (RESERVED.has(n) || TYPES.has(n)) fail(`"${n}" is a reserved word`); if (/^(gl_|webgl_|_webgl_)/.test(n)) fail(`"${n}": such names belong to the system`); const s = scopes.at(-1); if (s.has(n)) fail(`"${n}" is declared twice`); s.set(n, v); };
  const sys = (n, t, w = false) => scopes[0].set(n, { t, w, sys: true }); if (stage === 'vertex') { sys('gl_Position', 'vec4', true); sys('gl_PointSize', 'float', true); sys('gl_VertexID', 'int'); sys('gl_InstanceID', 'int'); sys('gl_DrawID', 'int'); } else { sys('gl_FragCoord', 'vec4'); sys('gl_FrontFacing', 'bool'); sys('gl_PointCoord', 'vec2'); sys('gl_FragDepth', 'float', true); }
  const isType = (t) => TYPES.has(t) || structs.has(t), scalarInt = (e) => e.t === 'int' || e.t === 'uint', bad = { t: '?' };

  function arrays(t) { while (is('[')) { i++; if (is(']')) { i++; t += '[]'; } else { const e = expr(); need(']'); if (e.v === undefined) fail('size of an array has to be a constant'); t += `[${e.v ?? '?'}]`; } } return t; }
  const inner = (t) => /^(.*?)\[([^\]]*)\]((?:\[.*\])?)$/.exec(t);

  // ---- expressions: {t: type, w: may be written to, v: value of a constant int, c: constant}
  function expr() { let e = assign(); while (is(',')) { i++; e = assign(); } return e; }
  function assign() {
    const p = i, a = ternary(); const op = peek(); if (!/^([-+*/%&|^]|<<|>>)?=$/.test(op ?? '')) return a; i++; const b = assign(); if (!a.w && a.t !== '?') fail(`"${toks[p]}" cannot be written to`, p); if (op === '=') same(a.t, b.t, p, 'assignment'); else { const r = binary(op.slice(0, -1), a, b, p); same(a.t, r.t, p, op); } return { t: a.t };
  }
  const same = (a, b, p, what) => { if (a !== b && a !== '?' && b !== '?' && !(a.endsWith('[]') && b.startsWith(a.slice(0, -1)))) fail(`${what}: ${a} and ${b}`, p); };
  function ternary() { const p = i, c = level(0); if (!is('?')) return c; i++; if (c.t !== 'bool' && c.t !== '?') fail(`condition is ${c.t}`, p); const a = assign(); need(':'); const b = assign(); same(a.t, b.t, p, '? :'); return { t: a.t, c: c.c && a.c && b.c, v: c.v === undefined ? undefined : c.v ? a.v : b.v }; }
  function level(n) { if (n === PREC.length) return unary(); let a = level(n + 1); while (PREC[n].includes(peek())) { const p = i, op = toks[i++], b = level(n + 1); a = binary(op, a, b, p); } return a; }
  function binary(op, a, b, p) {
    const c = a.c && b.c, out = (t, v) => ({ t, c, v }); if (a.t === '?' || b.t === '?') return bad; const A = parts(a.t), B = parts(b.t), no = () => { fail(`${a.t} ${op} ${b.t}`, p); return bad; }, V = (f) => (a.v !== undefined && b.v !== undefined ? f(a.v, b.v) : undefined);
    if (op === '&&' || op === '||' || op === '^^') return a.t === 'bool' && b.t === 'bool' ? out('bool') : no(); if (op === '==' || op === '!=') return a.t === b.t ? out('bool') : no(); if (op === '<' || op === '>' || op === '<=' || op === '>=') return a.t === b.t && A?.n === 1 && A.b !== 'bool' ? out('bool', V((x, y) => (op === '<' ? x < y : op === '>' ? x > y : op === '<=' ? x <= y : x >= y))) : no();
    if (/^(%|&|\||\^|<<|>>)$/.test(op)) { const shift = op === '<<' || op === '>>'; if (!A || !B || A.b === 'float' || B.b === 'float' || A.b === 'bool' || B.b === 'bool' || (!shift && A.b !== B.b) || (A.n !== B.n && B.n !== 1 && (shift || A.n !== 1))) return no(); return out(A.n >= B.n ? a.t : b.t, V((x, y) => (op === '%' ? x % y : op === '&' ? x & y : op === '|' ? x | y : op === '^' ? x ^ y : op === '<<' ? x << y : x >> y))); }
    if (A && B) { if (A.b !== B.b || A.b === 'bool' || (A.n !== B.n && A.n !== 1 && B.n !== 1)) return no(); return out(vec(A.b, Math.max(A.n, B.n)), A.b === 'int' ? V((x, y) => (op === '+' ? x + y : op === '-' ? x - y : op === '*' ? x * y : Math.trunc(x / y))) : undefined); }
    const M = mat(a.t), N = mat(b.t); if (M && b.t === 'float') return out(a.t); if (N && a.t === 'float') return out(b.t); if (op === '*') { if (M && N) return M.c === N.r ? out(matName(N.c, M.r)) : no(); if (M && B?.b === 'float') return M.c === B.n ? out(vec('float', M.r)) : no(); if (N && A?.b === 'float') return N.r === A.n ? out(vec('float', N.c)) : no(); } else if (M && a.t === b.t) return out(a.t); return no();
  }
  function unary() { const p = i, t = peek(); if (t === '++' || t === '--') { i++; const e = unary(); if (!e.w && e.t !== '?') fail(`"${toks[p + 1]}" cannot be written to`, p); return { t: e.t }; } if (t === '-' || t === '+') { i++; const e = unary(), q = parts(e.t); if (e.t !== '?' && (q ? q.b === 'bool' : !mat(e.t))) fail(`${t}${e.t}`, p); return { t: e.t, c: e.c, v: e.v === undefined ? undefined : t === '-' ? -e.v : e.v }; } if (t === '!') { i++; const e = unary(); if (e.t !== 'bool' && e.t !== '?') fail(`!${e.t}`, p); return { t: 'bool', c: e.c }; } if (t === '~') { i++; return unary(); } return postfix(); }
  function postfix() {
    let e = primary(); for (;;) {
      const p = i; if (is('[')) { i++; const k = expr(); need(']'); if (!scalarInt(k) && k.t !== '?') fail(`index is ${k.t}`, p); if (e.t === '?') continue; const a = inner(e.t), v = parts(e.t), m = mat(e.t); if (a) { if (k.v !== undefined && a[2] !== '' && k.v >= +a[2]) fail(`index ${k.v} of ${e.t}`, p); if (/sampler/.test(a[1]) && !k.c) fail('samplers need a constant index', p); e = { t: a[1] + a[3], w: e.w, c: e.c && k.c }; } else if (v && v.n > 1) { if (k.v >= v.n) fail(`index ${k.v} of ${e.t}`, p); e = { t: v.b, w: e.w, c: e.c && k.c }; } else if (m) e = { t: vec('float', m.r), w: e.w, c: e.c && k.c }; else { fail(`${e.t} has no index`, p); e = bad; } }
      else if (is('.')) { i++; const f = toks[i++]; if (e.t === '?') continue; if (is('(') && f === 'length') { need('('); need(')'); const a = inner(e.t); e = { t: 'int', c: true, v: a ? +a[2] : undefined }; continue; } const s = structs.get(e.t); if (s) { const t = s.get(f); if (!t) { fail(`${e.t} has no part "${f}"`, p); e = bad; } else e = { t, w: e.w }; continue; } const v = parts(e.t); if (!v || v.n === 1 || !/^([xyzw]{1,4}|[rgba]{1,4}|[stpq]{1,4})$/.test(f)) { fail(`${e.t} has no part "${f}"`, p); e = bad; continue; } const idx = [...f].map((c) => 'xyzwrgbastpq'.indexOf(c) % 4); if (Math.max(...idx) >= v.n) fail(`${e.t} has no part "${f}"`, p); e = { t: vec(v.b, f.length), w: e.w && new Set(idx).size === idx.length, c: e.c }; }
      else if (is('++') || is('--')) { i++; if (!e.w && e.t !== '?') fail('++ or -- on something that cannot be written to', p); e = { t: e.t }; } else return e;
    }
  }
  function call() { need('('); const a = [], p = []; if (is('void') && peek(1) === ')') i++; while (!is(')')) { p.push(i); a.push(assign()); if (!is(')')) need(','); } need(')'); return { a, p }; }
  function construct(t, p) {
    const { a } = call(), ty = a.map((x) => x.t), c = a.every((x) => x.c); if (ty.includes('?')) return { t, c }; const arr = inner(t);
    if (arr) { const want = arr[1] + arr[3]; if (arr[2] && +arr[2] !== a.length) fail(`${t} gets ${a.length} values`, p); for (const x of ty) if (x !== want) fail(`${t} gets ${x}`, p); return { t: `${arr[1]}[${a.length}]${arr[3]}`, c }; }
    const s = structs.get(t); if (s) { const w = [...s.values()]; if (w.length !== ty.length || w.some((x, k) => x !== ty[k])) fail(`${t}(${w.join(', ')}) gets (${ty.join(', ')})`, p); return { t, c }; }
    const q = parts(t), m = mat(t), size = (x) => parts(x)?.n ?? (mat(x) ? mat(x).c * mat(x).r : NaN), n = q?.n ?? (m ? m.c * m.r : NaN); if (!a.length || Number.isNaN(n)) { fail(`${t}(${ty.join(', ')})`, p); return { t }; }
    if (a.length === 1) { const k = size(ty[0]); if (Number.isNaN(k) || (k > 1 && k < n && !(m && mat(ty[0])))) fail(`${t}(${ty[0]})`, p); } else { let k = 0; ty.forEach((x) => { if (k >= n) fail(`${t} gets more than it needs: (${ty.join(', ')})`, p); k += size(x); }); if (Number.isNaN(k) || k < n) fail(`${t} gets too little: (${ty.join(', ')})`, p); } return { t, c, v: t === 'int' || t === 'uint' ? a[0].v : undefined };
  }
  function primary() {
    const p = i, t = toks[i++]; if (t === '(') { const e = expr(); need(')'); return e; } if (t === undefined) { fail('the source ends in the middle'); throw errors; } if (/^[\d.]/.test(t) && t !== '.') { if (/^0x/i.test(t)) return { t: /u$/i.test(t) ? 'uint' : 'int', c: true, v: parseInt(t, 16) }; if (/u$/i.test(t)) return { t: 'uint', c: true, v: parseInt(t, 10) }; if (/[.eEfF]/.test(t)) return { t: 'float', c: true }; return { t: 'int', c: true, v: +t }; }
    if (t === 'true' || t === 'false') return { t: 'bool', c: true }; if (!word(t)) { fail(`"${t}" is not expected here`, p); throw errors; } if (isType(t)) { const ty = is('[') ? arrays(t) : t; return construct(ty, p); }
    if (is('(')) {
      const { a, p: ps } = call(), ty = a.map((x) => x.t), f = funcs.get(t); if (ty.includes('?')) return { t: f?.[0]?.ret ?? '?' }; if (f) { const g = f.find((s) => s.args.length === ty.length && s.args.every((x, k) => x.t === ty[k])); if (!g) { fail(`${t}(${ty.join(', ')}) fits none of: ${f.map((s) => `${t}(${s.args.map((x) => x.t).join(', ')})`).join('; ')}`, p); return { t: f[0].ret }; } g.args.forEach((x, k) => { if (x.out && !a[k].w) fail(`${t}: argument ${k + 1} is written to, but what is given cannot be`, ps[k]); }); g.used = true; if (fn) fn.calls.add(g); return { t: g.ret }; }
      if (SIG.has(t)) { if (stage === 'vertex' && /^(dFdx|dFdy|fwidth)$/.test(t)) fail(`${t} in a vertex shader`, p); const r = builtin(t, ty); if (!r) { fail(`${t}(${ty.join(', ')})`, p); return bad; } return { t: r, c: a.every((x) => x.c) && !/^(texture|texel|dF|fwidth)/.test(t) }; } fail(`function ${t} is not known here`, p); return bad;
    }
    const v = find(t); if (!v) { fail(funcs.has(t) ? `${t} is a function` : `"${t}" is not known here`, p); return bad; } io.used.add(t); if (v.u) (fn?.reads ?? io.used).add(t); return { t: v.t, w: v.w, c: v.c, v: v.v };
  }

  // ---- declarations
  const PRE = new Set(['highp', 'mediump', 'lowp']), STORE = new Set(['const', 'in', 'out', 'inout', 'uniform', 'flat', 'smooth', 'centroid', 'invariant', 'varying', 'attribute']);
  function qualifiers() { const q = new Set(); for (;;) { const t = peek(); if (t === 'layout') { i++; need('('); q.layout = ''; let d = 1; while (d) { const x = toks[i++]; if (x === '(') d++; else if (x === ')') d--; if (d) q.layout += x; } } else if (STORE.has(t) || PRE.has(t)) { q.add(t); i++; } else return q; } }
  function struct() { need('struct'); const name = toks[i++], f = new Map(); need('{'); while (!is('}')) { qualifiers(); const t = toks[i++]; if (!isType(t)) fail(`type ${t} is not known`, i - 1); do { const n = toks[i++]; f.set(n, arrays(t)); } while (eat(',')); need(';'); } need('}'); if (structs.has(name)) fail(`structure ${name} is declared twice`); structs.set(name, f); return name; }
  function type(p = i) { if (is('struct')) return struct(); const t = toks[i++]; if (!isType(t)) { fail(`type "${t}" is not known`, p); throw errors; } return arrays(t); }
  /** Variables after their type, up to the semicolon. */
  function variables(t0, q, global) {
    do {
      const p = i, n = toks[i++]; let t = arrays(t0), init = null; if (!word(n)) { fail(`name expected, "${n}" found`, p); throw errors; } const io_ = q.has('in') || q.has('out') || q.has('uniform');
      if (eat('=')) { if (is('{')) { fail('{ } lists do not exist in GLSL ES 3.00', p); throw errors; } init = assign(); if (t.endsWith('[]')) t = init.t; same(t, init.t, p, n); if (io_) fail(`${n}: this kind of variable has no first value`, p); if (global && !init.c) fail(`${n}: outside of functions a first value has to be a constant`, p); if (q.has('const') && !init.c && global) fail(`${n} is const but its value is not`, p); } else if (q.has('const')) fail(`const ${n} without a value`, p);
      if (/sampler/.test(t)) { if (!q.has('uniform')) fail(`${n}: samplers are always uniform`, p); const b = t.replace(/\[.*/, ''); if (!precision.has(b) && ![...PRE].some((x) => q.has(x))) fail(`${n}: ${b} has no precision`, p); }
      if (stage === 'fragment' && /^(float|vec|mat)/.test(t) && !precision.has('float') && ![...PRE].some((x) => q.has(x))) fail(`${n}: float has no precision`, p);
      put(n, { t, w: !(q.has('const') || q.has('in') || q.has('uniform')), c: q.has('const') && !!init?.c, v: q.has('const') ? init?.v : undefined, u: q.has('uniform') }); if (global) { if (q.has('uniform')) io.uniforms.set(n, { t, prec: [...PRE].find((x) => q.has(x)) }); if (q.has('in')) io.inputs.set(n, { t, flat: q.has('flat') }); if (q.has('out')) io.outputs.set(n, { t, flat: q.has('flat'), layout: q.layout }); }
    } while (eat(',')); need(';');
  }
  function global() {
    if (eat(';')) return; if (is('precision')) { i++; i++; precision.add(toks[i++]); need(';'); return; } const p = i, q = qualifiers(); if (is(';')) { i++; return; } if (word(peek()) && find(peek()) && q.has('invariant')) { i++; need(';'); return; }
    if (q.has('uniform') && peek(1) === '{') { fail('uniform blocks are not read by this checker'); throw errors; } const t = type(p); if (eat(';')) return; if (peek(1) !== '(') { variables(t, q, true); return; }
    const name = toks[i++], args = [], here = new Map(); if (RESERVED.has(name)) fail(`"${name}" is a reserved word`, i - 1); if (SIG.has(name)) fail(`${name} exists already in the language`, i - 1); need('('); if (is('void') && peek(1) === ')') i++; while (!is(')')) { const a = qualifiers(); let at_ = type(); const n = is(',') || is(')') ? null : toks[i++]; at_ = arrays(at_); args.push({ t: at_, out: a.has('out') || a.has('inout') }); if (n) { if (here.has(n)) fail(`${name}: "${n}" twice`); here.set(n, { t: at_, w: !a.has('const') }); } if (!is(')')) need(','); } need(')');
    const list = funcs.get(name) ?? funcs.set(name, []).get(name); let me = list.find((s) => s.args.length === args.length && s.args.every((x, k) => x.t === args[k].t)); if (me && me.ret !== t) fail(`${name} is declared with ${me.ret} and ${t}`); if (!me) { me = { name, ret: t, args, body: false, calls: new Set(), reads: new Set() }; list.push(me); } if (scopes[0].has(name)) fail(`${name} is a variable and a function`); if (eat(';')) return; if (me.body) fail(`${name}(${args.map((a) => a.t).join(', ')}) is written twice`, p); me.body = true;
    fn = me; me.returns = false; scopes.push(here); need('{'); while (!is('}')) { if (i >= toks.length) { fail(`${name}: "}" is missing`); throw errors; } statement(); } i++; scopes.pop(); if (t !== 'void' && !me.returns) fail(`${name} never returns a value`, p); fn = null;
  }
  const block = () => { scopes.push(new Map()); statement(true); scopes.pop(); };
  const condition = (p) => { const e = expr(); if (e.t !== 'bool' && e.t !== '?') fail(`condition is ${e.t}`, p); };
  function statement(noScope = false) {
    const t = peek(), p = i; if (t === '{') { i++; if (!noScope) scopes.push(new Map()); while (!is('}')) { if (i >= toks.length) { fail('"}" is missing'); throw errors; } statement(); } i++; if (!noScope) scopes.pop(); return; } if (eat(';')) return;
    if (t === 'if') { i++; need('('); condition(p); need(')'); block(); if (eat('else')) block(); return; } if (t === 'while') { i++; need('('); condition(p); need(')'); loops++; block(); loops--; return; } if (t === 'do') { i++; loops++; block(); loops--; need('while'); need('('); condition(p); need(')'); need(';'); return; }
    if (t === 'for') { i++; need('('); scopes.push(new Map()); if (!eat(';')) simple(); if (!is(';')) condition(p); need(';'); if (!is(')')) expr(); need(')'); loops++; block(); loops--; scopes.pop(); return; } if (t === 'return') { i++; fn.returns = true; if (is(';')) { if (fn.ret !== 'void') fail(`${fn.name} returns nothing`, p); } else { const e = expr(); same(fn.ret, e.t, p, `${fn.name} returns`); } need(';'); return; }
    if (t === 'break' || t === 'continue') { i++; if (!loops) fail(`${t} outside of a loop`, p); need(';'); return; } if (t === 'discard') { i++; if (stage !== 'fragment') fail('discard in a vertex shader', p); need(';'); return; } if (t === 'switch') { fail('switch is not read by this checker'); throw errors; } simple();
  }
  function simple() { const q = qualifiers(); if (q.size || ((isType(peek()) || is('struct')) && word(peek(1)) && peek(1) !== '(') || (isType(peek()) && peek(1) === '[' && toks[toks.indexOf(']', i) + 1] !== '(')) { variables(type(), q, false); return; } expr(); need(';'); }

  try { while (i < toks.length) global(); } catch (e) { if (e !== errors) throw e; return { errors, ...io, whole: false }; }
  const main = funcs.get('main')?.[0]; if (!main?.body) errors.push('there is no main()'); for (const [n, l] of funcs) for (const f of l) if (!f.body && f.used) errors.push(`${n} is used but never written`);
  const reach = new Set(), go = (f) => { if (reach.has(f)) return; reach.add(f); for (const g of f.calls) { if (g === f) errors.push(`${f.name} calls itself`); go(g); } }; if (main) go(main); const read = new Set([...reach].flatMap((f) => [...f.reads])); io.samplers = [...io.uniforms].filter(([n, u]) => /sampler/.test(u.t) && read.has(n)).map(([n, u]) => [n, u.t]); io.units = io.samplers.reduce((s, [, t]) => s + (+(/\[(\d+)\]/.exec(t)?.[1] ?? 1)), 0);
  if (stage === 'fragment') { const o = [...io.outputs]; if (o.length > 1) for (const [n, x] of o) if (!/location/.test(x.layout ?? '')) errors.push(`output ${n} has no location`); } return { errors, ...io, whole: true };
}

/** Both stages of a program and what has to fit between them. */
export function checkProgram(vs, fs) {
  const out = [], run = (s, stage) => { try { const r = check(s, stage); out.push(...r.errors.map((e) => `${stage}: ${e}`)); return r; } catch (e) { out.push(`${stage}: ${e.message}`); return null; } }, V = run(vs, 'vertex'), F = run(fs, 'fragment'); if (!V || !F) return { errors: out, units: 0 };
  if (V.whole && F.whole) { for (const [n, x] of F.inputs) { const y = V.outputs.get(n); if (!y) { if (F.used.has(n)) out.push(`link: the fragment shader reads ${n}, the vertex shader does not write it`); } else if (y.t !== x.t) out.push(`link: ${n} is ${y.t} and ${x.t}`); else if (y.flat !== x.flat) out.push(`link: ${n} is flat in one stage only`); } for (const [n, x] of F.uniforms) { const y = V.uniforms.get(n); if (y && (y.t !== x.t || y.prec !== x.prec)) out.push(`link: uniform ${n} is ${y.prec ?? ''} ${y.t} and ${x.prec ?? ''} ${x.t}`); } }
  return { errors: out, units: F.units, samplers: F.samplers, outputs: [...(F.outputs ?? [])].map(([n, o]) => [n, o.t, o.layout]) };
}
