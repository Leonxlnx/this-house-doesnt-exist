// Reads GLSL ES 3.00 the way a compiler does, as far as the usual mistakes go: preprocessor, declarations in order, scopes, and the type of every
// expression (the language converts nothing by itself: 1 is not 1.0). No optimiser and no driver: a shader that passes here can still fail on a card,
// one that fails here will fail everywhere. check(source, {defines}) -> {errors: [{line, text, near}], uniforms, ins, outs, used}.

const KEYWORDS = new Set('attribute const uniform varying layout centroid flat smooth break continue do for while switch case default if else in out inout float int void bool true false invariant discard return mat2 mat3 mat4 mat2x2 mat2x3 mat2x4 mat3x2 mat3x3 mat3x4 mat4x2 mat4x3 mat4x4 vec2 vec3 vec4 ivec2 ivec3 ivec4 bvec2 bvec3 bvec4 uint uvec2 uvec3 uvec4 lowp mediump highp precision sampler2D sampler3D samplerCube sampler2DShadow samplerCubeShadow sampler2DArray sampler2DArrayShadow isampler2D isampler3D isamplerCube isampler2DArray usampler2D usampler3D usamplerCube usampler2DArray struct'.split(' '));
const RESERVED = new Set('coherent volatile restrict readonly writeonly resource atomic_uint noperspective patch sample subroutine common partition active asm class union enum typedef template this goto inline noinline public static extern external interface long short double half fixed unsigned superp input output hvec2 hvec3 hvec4 dvec2 dvec3 dvec4 fvec2 fvec3 fvec4 sampler3DRect filter image1D image2D image3D imageCube sizeof cast namespace using'.split(' '));
const TYPE = /^(void|float|int|uint|bool|[iub]?vec[234]|mat[234](x[234])?|[iu]?sampler(2D|3D|Cube|2DArray)|sampler(2D|Cube|2DArray)Shadow)$/;
const OPS = ['<<=', '>>=', '++', '--', '<=', '>=', '==', '!=', '&&', '||', '^^', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '<<', '>>'];

// ---------------------------------------------------------------- tokens and preprocessor
function lex(text, line) {
  const out = []; let i = 0;
  while (i < text.length) {
    const c = text[i];
    if (/\s/.test(c)) { i++; continue; }
    let m;
    if ((m = /^(?:\d+\.\d*|\.\d+|\d+(?=[eE]))(?:[eE][+-]?\d+)?[fF]?/.exec(text.slice(i))) || (m = /^(?:0[xX][0-9a-fA-F]+|\d+)[uU]?/.exec(text.slice(i)))) { out.push({ k: 'num', v: m[0], line }); i += m[0].length; continue; }
    if ((m = /^[A-Za-z_]\w*/.exec(text.slice(i)))) { out.push({ k: 'id', v: m[0], line }); i += m[0].length; continue; }
    const op = OPS.find((o) => text.startsWith(o, i)) ?? c; out.push({ k: 'op', v: op, line }); i += op.length;
  }
  return out;
}

function preprocess(source, given, errors) {
  const text = source.replace(/\/\*[\s\S]*?\*\//g, (s) => s.replace(/[^\n]/g, ' ')).replace(/\/\/[^\n]*/g, ''), macros = new Map(), out = [], stack = []; let part = [];
  for (const [k, v] of Object.entries(given ?? {})) macros.set(k, { body: lex(String(v), 0) });
  macros.set('GL_ES', { body: lex('1', 0) }); macros.set('__VERSION__', { body: lex('300', 0) });
  const live = () => stack.every((s) => s.on), fail = (line, t) => errors.push({ line, text: t });
  /** Replaces macros in a list of tokens, not again inside of themselves. */
  function expand(toks, hide = new Set()) {
    const res = [];
    for (let i = 0; i < toks.length; i++) {
      const t = toks[i], m = t.k === 'id' && !hide.has(t.v) ? macros.get(t.v) : null;
      if (!m) { res.push(t); continue; }
      const inner = new Set(hide).add(t.v);
      if (!m.args) { res.push(...expand(m.body.map((b) => ({ ...b, line: t.line })), inner)); continue; }
      if (toks[i + 1]?.v !== '(') { res.push(t); continue; }
      const args = [[]]; let d = 0, j = i + 1;
      for (; j < toks.length; j++) { const x = toks[j].v; if (x === '(' || x === '[') { if (d++) args.at(-1).push(toks[j]); } else if (x === ')' || x === ']') { if (--d === 0) break; args.at(-1).push(toks[j]); } else if (x === ',' && d === 1) args.push([]); else args.at(-1).push(toks[j]); }
      if (j >= toks.length) { fail(t.line, `macro ${t.v}: bracket is never closed`); return res; }
      if (args.length !== m.args.length && !(m.args.length === 0 && args.length === 1 && !args[0].length)) fail(t.line, `macro ${t.v} wants ${m.args.length} arguments, has ${args.length}`);
      const ready = args.map((a) => expand(a, hide));
      res.push(...expand(m.body.flatMap((b) => { const n = b.k === 'id' ? m.args.indexOf(b.v) : -1; return n < 0 ? [{ ...b, line: t.line }] : ready[n] ?? []; }), inner)); i = j;
    }
    return res;
  }
  const flush = () => { if (part.length) out.push(...expand(part)); part = []; };
  function truth(rest, line) {
    let toks = lex(rest, line); const done = [];
    for (let i = 0; i < toks.length; i++) { if (toks[i].v === 'defined') { const p = toks[i + 1]?.v === '('; const n = toks[i + (p ? 2 : 1)]?.v; done.push({ k: 'num', v: macros.has(n) ? '1' : '0', line }); i += p ? 3 : 1; } else done.push(toks[i]); }
    toks = expand(done); let i = 0; const at = () => toks[i]?.v;
    const LV = [['||'], ['&&'], ['|'], ['^'], ['&'], ['==', '!='], ['<', '>', '<=', '>='], ['<<', '>>'], ['+', '-'], ['*', '/', '%']];
    const unary = (on) => { const t = toks[i++]; if (!t) { fail(line, '#if without a value'); return 0; } if (t.v === '!') return unary(on) ? 0 : 1; if (t.v === '-') return -unary(on); if (t.v === '+') return unary(on); if (t.v === '(') { const v = level(0, on); if (at() !== ')') fail(line, '#if: bracket'); i++; return v; } if (t.k === 'num') { if (/\./.test(t.v)) fail(line, `#if with a float ${t.v}`); return parseInt(t.v); } if (on) fail(line, `#if uses ${t.v}, which is not defined`); return 0; };
    const level = (l, on) => { if (l === LV.length) return unary(on); let a = level(l + 1, on); while (LV[l].includes(at())) { const o = toks[i++].v, b = level(l + 1, on && !(o === '&&' && !a) && !(o === '||' && a)); a = { '||': () => +(!!a || !!b), '&&': () => +(!!a && !!b), '|': () => a | b, '^': () => a ^ b, '&': () => a & b, '==': () => +(a === b), '!=': () => +(a !== b), '<': () => +(a < b), '>': () => +(a > b), '<=': () => +(a <= b), '>=': () => +(a >= b), '<<': () => a << b, '>>': () => a >> b, '+': () => a + b, '-': () => a - b, '*': () => a * b, '/': () => Math.trunc(a / b), '%': () => a % b }[o](); } return a; };
    const v = level(0, true); if (i < toks.length) fail(line, `#if: unexpected ${at()}`); return !!v;
  }
  text.split('\n').forEach((raw, n) => {
    const line = n + 1, d = /^\s*#\s*(\w*)\s*(.*)$/.exec(raw);
    if (!d) { if (live()) part.push(...lex(raw, line)); return; }
    const [, what, rest] = d;
    if (what === 'if' || what === 'ifdef' || what === 'ifndef') { flush(); const on = live(), v = on && (what === 'if' ? truth(rest, line) : macros.has(rest.trim().split(/\s/)[0]) === (what === 'ifdef')); stack.push({ on: v, was: v, dead: !on, line }); return; }
    if (what === 'elif' || what === 'else') { flush(); const s = stack.at(-1); if (!s) { fail(line, `#${what} without #if`); return; } s.on = !s.dead && !s.was && (what === 'else' || (stack.slice(0, -1).every((x) => x.on) && truth(rest, line))); s.was ||= s.on; return; }
    if (what === 'endif') { flush(); if (!stack.pop()) fail(line, '#endif without #if'); return; }
    if (!live()) return;
    if (what === 'define') {
      flush(); const m = /^(\w+)(\(([^)]*)\))?(.*)$/.exec(rest); if (!m) { fail(line, '#define without a name'); return; }
      const body = lex(m[4], line), args = m[2] !== undefined ? m[3].split(',').map((x) => x.trim()).filter(Boolean) : null, old = macros.get(m[1]), same = old && old.body.map((t) => t.v).join(' ') === body.map((t) => t.v).join(' ') && String(old.args ?? '') === String(args ?? '');
      if (old && !same) fail(line, `${m[1]} is defined a second time, differently`); macros.set(m[1], { body, args });
    } else if (what === 'undef') { flush(); macros.delete(rest.trim()); }
    else if (what === 'error') fail(line, `#error ${rest}`);
  });
  flush(); if (stack.length) errors.push({ line: stack[0].line, text: '#if is never closed' });
  return out;
}

// ---------------------------------------------------------------- types
const vecOf = (base, n) => (n === 1 ? base : `${{ float: '', int: 'i', uint: 'u', bool: 'b' }[base]}vec${n}`);
function info(t) {
  let m; if (t === 'float' || t === 'int' || t === 'uint' || t === 'bool') return { base: t, n: 1 };
  if ((m = /^([iub]?)vec([234])$/.exec(t))) return { base: { '': 'float', i: 'int', u: 'uint', b: 'bool' }[m[1]], n: +m[2] };
  if ((m = /^mat([234])(?:x([234]))?$/.exec(t))) return { base: 'float', n: 0, cols: +m[1], rows: +(m[2] ?? m[1]) };
  return null;
}
const matOf = (c, r) => (c === r ? `mat${c}` : `mat${c}x${r}`), array = (t) => /^(.*)\[(\d*)\]$/.exec(t);
/** Result of a + b and so on, null when the language does not know it. */
function arith(op, a, b) {
  const A = info(a), B = info(b); if (!A || !B || A.base !== B.base || A.base === 'bool') return null; if (op === '%' && A.base === 'float') return null;
  if (A.cols || B.cols) {
    if (op === '*' && A.cols && B.cols) return A.cols === B.rows ? matOf(B.cols, A.rows) : null; if (op === '*' && A.cols && B.n > 1) return B.n === A.cols ? vecOf('float', A.rows) : null; if (op === '*' && B.cols && A.n > 1) return A.n === B.rows ? vecOf('float', B.cols) : null;
    if (A.n === 1) return b; if (B.n === 1) return a; return a === b ? a : null;
  }
  return A.n === B.n ? a : A.n === 1 ? b : B.n === 1 ? a : null;
}
// name -> list of [arguments, result]. G: float or vec, V: vec, I and U the same for int and uint, B: bool or bvec, M: square matrix; f, i, b, v2.. are fixed. All letters of a kind have the same size.
const SIG = {}; const sig = (names, ...list) => { for (const n of names.split(' ')) (SIG[n] ??= []).push(...list.map((s) => { const [a, r] = s.split('>'); return [a ? a.split(',') : [], r]; })); };
sig('radians degrees sin cos tan asin acos sinh cosh tanh asinh acosh atanh exp log exp2 log2 sqrt inversesqrt floor trunc round roundEven ceil fract normalize dFdx dFdy fwidth', 'G>G'); sig('atan', 'G>G', 'G,G>G'); sig('pow reflect', 'G,G>G'); sig('mod', 'G,G>G', 'G,f>G');
sig('abs sign', 'G>G', 'I>I'); sig('min max', 'G,G>G', 'G,f>G', 'I,I>I', 'I,i>I', 'U,U>U'); sig('clamp', 'G,G,G>G', 'G,f,f>G', 'I,I,I>I', 'I,i,i>I', 'U,U,U>U'); sig('mix', 'G,G,G>G', 'G,G,f>G', 'G,G,B>G'); sig('step', 'G,G>G', 'f,G>G'); sig('smoothstep', 'G,G,G>G', 'f,f,G>G');
sig('length', 'G>f'); sig('distance dot', 'G,G>f'); sig('cross', 'v3,v3>v3'); sig('faceforward', 'G,G,G>G'); sig('refract', 'G,G,f>G'); sig('lessThan lessThanEqual greaterThan greaterThanEqual equal notEqual', 'V,V>B', 'I,I>B', 'U,U>B'); sig('equal notEqual', 'B,B>B'); sig('any all', 'B>b'); sig('not', 'B>B'); sig('isnan isinf', 'G>B');
sig('transpose inverse', 'M>M'); sig('determinant', 'M>f'); sig('matrixCompMult', 'M,M>M'); sig('outerProduct', 'v3,v3>mat3'); sig('floatBitsToInt', 'G>I'); sig('floatBitsToUint', 'G>U'); sig('intBitsToFloat', 'I>G'); sig('uintBitsToFloat', 'U>G'); sig('packHalf2x16 packSnorm2x16 packUnorm2x16', 'v2>uint'); sig('unpackHalf2x16 unpackSnorm2x16 unpackUnorm2x16', 'uint>v2');
for (const [s, c, z, texel] of [['sampler2D', 'v2', 'ivec2', 'ivec2'], ['sampler3D', 'v3', 'ivec3', 'ivec3'], ['samplerCube', 'v3', 'ivec2', null], ['sampler2DArray', 'v3', 'ivec3', 'ivec3']]) for (const [p, r] of [['', 'v4'], ['i', 'ivec4'], ['u', 'uvec4']]) {
  sig('texture', `${p}${s},${c}>${r}`, `${p}${s},${c},f>${r}`); sig('textureLod', `${p}${s},${c},f>${r}`); sig('textureSize', `${p}${s},i>${z}`); if (texel) sig('texelFetch', `${p}${s},${texel},i>${r}`); const g = c === 'v2' || s === 'sampler2DArray' ? 'v2' : 'v3'; sig('textureGrad', `${p}${s},${c},${g},${g}>${r}`);
}
sig('textureProj', 'sampler2D,v3>v4', 'sampler2D,v4>v4'); sig('texture', 'sampler2DShadow,v3>f', 'sampler2DShadow,v3,f>f', 'samplerCubeShadow,v4>f', 'sampler2DArrayShadow,v4>f'); sig('textureLod', 'sampler2DShadow,v3,f>f'); sig('textureSize', 'sampler2DShadow,i>ivec2', 'samplerCubeShadow,i>ivec2', 'sampler2DArrayShadow,i>ivec3'); sig('textureOffset', 'sampler2D,v2,ivec2>v4'); sig('textureLodOffset', 'sampler2D,v2,f,ivec2>v4');
const SHORT = { f: 'float', i: 'int', b: 'bool', v2: 'vec2', v3: 'vec3', v4: 'vec4' };
function builtin(name, args) {
  for (const [want, res] of SIG[name]) {
    if (want.length !== args.length) continue; let n = 0, mat = null;
    const fit = want.every((w, k) => {
      const t = args[k], q = info(t); if (w === 'M') { if (!q?.cols || q.cols !== q.rows || (mat && mat !== t)) return false; mat = t; return true; }
      const base = { G: 'float', V: 'float', I: 'int', U: 'uint', B: 'bool' }[w]; if (!base) return (SHORT[w] ?? w) === t; if (!q || q.cols || q.base !== base || (w === 'V' && q.n < 2) || (n && n !== q.n)) return false; n = q.n; return true;
    });
    if (!fit) continue; const base = { G: 'float', I: 'int', U: 'uint', B: 'bool' }[res]; return res === 'M' ? mat : base ? vecOf(base, n || 1) : SHORT[res] ?? res;
  }
  return null;
}

// ---------------------------------------------------------------- parser
export function check(source, { defines = {}, stage = 'fragment' } = {}) {
  const errors = [], toks = preprocess(source, defines, errors), funcs = new Map(), structs = new Map(), scopes = [new Map()], uniforms = new Map(), ins = new Map(), outs = new Map(), used = new Set(), precise = new Set(stage === 'vertex' ? ['float', 'int', 'sampler2D', 'samplerCube'] : ['int', 'sampler2D', 'samplerCube']); let i = 0, ret = null, loop = 0;
  const tok = () => toks[i] ?? { v: '<end>', line: toks.at(-1)?.line ?? 0, k: 'end' }, is = (v) => tok().v === v && tok().k !== 'num';
  const near = () => toks.slice(Math.max(0, i - 6), i + 5).map((t) => t.v).join(' ');
  const bad = (text, line = tok().line) => { errors.push({ line, text, near: near() }); };
  class Stop extends Error {}
  const eat = (v) => { if (!is(v)) { bad(`expected "${v}", found "${tok().v}"`); throw new Stop(); } return toks[i++]; }, maybe = (v) => is(v) && !!toks[i++];
  const isType = (t = tok()) => t.k === 'id' && (TYPE.test(t.v) || structs.has(t.v));
  const look = (n) => { for (let s = scopes.length - 1; s >= 0; s--) if (scopes[s].has(n)) return scopes[s].get(n); return null; };
  const BUILT = { gl_FragCoord: 'vec4', gl_FrontFacing: 'bool', gl_PointCoord: 'vec2', gl_FragDepth: 'float', gl_Position: 'vec4', gl_PointSize: 'float', gl_VertexID: 'int', gl_InstanceID: 'int', gl_DrawID: 'int' };
  function name() { const t = tok(); if (t.k !== 'id' || KEYWORDS.has(t.v) || TYPE.test(t.v)) { bad(`"${t.v}" cannot be a name`); throw new Stop(); } if (RESERVED.has(t.v)) bad(`"${t.v}" is a reserved word`); if (/^(gl_|webgl_|_webgl_)/.test(t.v)) bad(`names may not begin like "${t.v}"`); i++; return t.v; }
  function declare(n, v, line) { const s = scopes.at(-1); if (s.has(n)) bad(`"${n}" is declared twice in the same scope`, line); if (scopes.length === 1 && funcs.has(n)) bad(`"${n}" is a function already`, line); s.set(n, v); }
  const known = (t, line) => { const e = array(t); if (e) t = e[1]; const q = info(t); const p = q ? (q.base === 'uint' ? 'int' : q.base) : t; if (p !== 'bool' && p !== 'void' && !structs.has(p) && !precise.has(p)) { bad(`${p} has no default precision here`, line); precise.add(p); } };

  // expressions: {t: type, l: may stand on the left of =, c: constant}
  const E = (t, l = false, c = false, v) => ({ t, l, c, v }), ANY = E(null, true, true);
  function primary() {
    const t = tok();
    if (t.k === 'num') { i++; return E(/[uU]$/.test(t.v) ? 'uint' : /^0[xX]|^\d+$/.test(t.v) ? 'int' : 'float', false, true, parseFloat(t.v)); }
    if (is('(')) { i++; const e = comma(); eat(')'); return { ...e, l: false }; }
    if (t.v === 'true' || t.v === 'false') { i++; return E('bool', false, true); }
    if (isType()) {
      let ty = t.v; i++; if (is('[')) { i++; let n = ''; if (!is(']')) { const e = ternary(); n = e.v ?? ''; } eat(']'); ty += `[${n}]`; }
      const line = tok().line, a = args(), c = a.every((x) => x.c); return build(ty, a, line, c);
    }
    if (t.k !== 'id' || KEYWORDS.has(t.v)) { bad(`unexpected "${t.v}"`); throw new Stop(); }
    i++; const v = look(t.v);
    if (is('(')) {
      if (v) bad(`"${t.v}" is a variable here and hides the function`, t.line); const a = args(), ts = a.map((x) => x.t); if (ts.includes(null)) return E(funcs.get(t.v)?.[0]?.ret ?? null);
      const f = funcs.get(t.v); if (f) { const m = f.find((g) => g.args.length === ts.length && g.args.every((x, k) => x.t === ts[k])); if (!m && !SIG[t.v]) { bad(`${t.v}( ${ts.join(', ')} ): it takes ${f.map((g) => `( ${g.args.map((x) => x.t).join(', ')} )`).join(' or ')}`, t.line); return E(f[0].ret); } if (m) { used.add(t.v); m.args.forEach((x, k) => { if (x.q !== 'in' && !a[k].l) bad(`${t.v}: argument ${k + 1} is written to and must be a variable`, t.line); }); return E(m.ret); } }
      if (!SIG[t.v]) { bad(`function "${t.v}" is not declared before this place`, t.line); return ANY; }
      const r = builtin(t.v, ts); if (!r) bad(`${t.v}( ${ts.join(', ')} ) does not exist`, t.line); return E(r, false, a.every((x) => x.c) && !/^(texture|texel|dF|fwidth)/.test(t.v));
    }
    if (v) { used.add(t.v); return E(v.t, !v.ro, !!v.c, v.v); } if (BUILT[t.v]) return E(BUILT[t.v], stage === 'vertex' || t.v === 'gl_FragDepth');
    bad(`"${t.v}" is not declared before this place`, t.line); scopes[0].set(t.v, { t: null }); return ANY;
  }
  function args() { eat('('); const a = []; if (!is(')')) do { if (is('void')) { i++; break; } a.push(assign()); } while (maybe(',')); eat(')'); return a; }
  function build(ty, a, line, c) {
    const s = structs.get(ty), arr = array(ty), q = info(ty);
    if (arr) { for (const x of a) if (x.t && x.t !== arr[1]) bad(`${ty}( ): element of type ${x.t}`, line); if (arr[2] && +arr[2] !== a.length) bad(`${ty}( ) has ${a.length} elements`, line); return E(`${arr[1]}[${a.length}]`, false, c); }
    if (s) { const f = [...s]; if (f.length !== a.length || f.some(([, t], k) => a[k].t && t !== a[k].t)) bad(`${ty}( ${a.map((x) => x.t).join(', ')} ) does not fit its members`, line); return E(ty, false, c); }
    if (!q || !a.length) { bad(`${ty}( ${a.map((x) => x.t).join(', ')} ) does not exist`, line); return E(ty); }
    if (a.some((x) => x.t === null)) return E(ty, false, c);
    const need = q.cols ? q.cols * q.rows : q.n, n = a.map((x) => { const p = info(x.t); return p ? (p.cols ? p.cols * p.rows : p.n) : NaN; });
    if (n.some(Number.isNaN)) bad(`${ty}( ${a.map((x) => x.t).join(', ')} ) does not exist`, line);
    else if (a.length === 1 && (n[0] === 1 || (q.cols && info(a[0].t).cols))) { /* one number, or a matrix out of a matrix */ }
    else { const sum = n.reduce((x, y) => x + y, 0); if (sum < need || sum - n.at(-1) >= need || (q.cols && sum !== need)) bad(`${ty}( ${a.map((x) => x.t).join(', ')} ): ${sum} numbers for ${need}`, line); }
    return E(ty, false, c, a.length === 1 ? a[0].v : undefined);
  }
  function postfix() {
    let e = primary();
    for (;;) {
      const line = tok().line;
      if (is('.')) {
        i++; const n = toks[i++]?.v ?? ''; if (n === 'length' && is('(')) { args(); e = E('int', false, true); continue; } if (e.t === null) continue; const s = structs.get(e.t);
        if (s) { if (!s.has(n)) { bad(`${e.t} has no member "${n}"`, line); e = ANY; } else e = E(s.get(n), e.l, e.c); continue; }
        const q = info(e.t), set = ['xyzw', 'rgba', 'stpq'].find((x) => [...n].every((c) => x.includes(c)));
        if (!q || q.cols || q.n < 2 || !set || n.length > 4 || [...n].some((c) => set.indexOf(c) >= q.n)) { bad(`${e.t} has no .${n}`, line); e = ANY; } else e = E(vecOf(q.base, n.length), e.l && new Set(n).size === n.length, e.c);
      } else if (is('[')) {
        i++; const x = comma(); eat(']'); if (x.t && x.t !== 'int' && x.t !== 'uint') bad(`index of type ${x.t}`, line); if (e.t === null) continue; const a = array(e.t), q = info(e.t);
        if (a) { if (/sampler/.test(a[1]) && !x.c) bad(`textures in an array need a constant index`, line); if (a[2] && x.v !== undefined && x.v >= +a[2]) bad(`index ${x.v} of ${e.t}`, line); e = E(a[1], e.l, e.c); } else if (q?.cols) e = E(vecOf('float', q.rows), e.l, e.c); else if (q?.n > 1) { if (x.v >= q.n) bad(`index ${x.v} of ${e.t}`, line); e = E(q.base, e.l, e.c); } else { bad(`${e.t} cannot be indexed`, line); e = ANY; }
      } else if (is('++') || is('--')) { i++; if (!e.l) bad('++ or -- on something that is no variable', line); e = E(e.t); } else return e;
    }
  }
  function unary() {
    const t = tok(); if (t.k === 'op' && ['-', '+', '!', '~', '++', '--'].includes(t.v)) {
      i++; const e = unary(); if (e.t === null) return e; if (t.v === '!') { if (e.t !== 'bool') bad(`! on ${e.t}`, t.line); return E('bool', false, e.c); } const q = info(e.t); if (!q || q.base === 'bool') bad(`${t.v} on ${e.t}`, t.line); return E(e.t, false, e.c, e.v === undefined ? undefined : t.v === '-' ? -e.v : e.v);
    }
    return postfix();
  }
  const LV = [['||'], ['^^'], ['&&'], ['|'], ['^'], ['&'], ['==', '!='], ['<', '>', '<=', '>='], ['<<', '>>'], ['+', '-'], ['*', '/', '%']];
  function binary(l) {
    if (l === LV.length) return unary(); let a = binary(l + 1);
    while (tok().k === 'op' && LV[l].includes(tok().v)) {
      const o = toks[i++], b = binary(l + 1), c = a.c && b.c; if (a.t === null || b.t === null) { a = l <= 2 || l === 6 || l === 7 ? E('bool') : E(null, false, c); continue; } let r;
      if (l <= 2) r = a.t === 'bool' && b.t === 'bool' ? 'bool' : null; else if (l === 6) r = a.t === b.t && !/sampler/.test(a.t) ? 'bool' : null; else if (l === 7) r = a.t === b.t && ['float', 'int', 'uint'].includes(a.t) ? 'bool' : null; else if (l >= 9) r = arith(o.v, a.t, b.t); else { const A = info(a.t), B = info(b.t); r = A && B && ['int', 'uint'].includes(A.base) && ['int', 'uint'].includes(B.base) && (A.n === B.n || B.n === 1) ? a.t : null; }
      if (!r) bad(`${a.t} ${o.v} ${b.t}`, o.line); const f = { '+': (x, y) => x + y, '-': (x, y) => x - y, '*': (x, y) => x * y }[o.v]; a = E(r, false, c, a.v !== undefined && b.v !== undefined && f ? f(a.v, b.v) : undefined);
    }
    return a;
  }
  function ternary() { const a = binary(0); if (!is('?')) return a; const line = tok().line; i++; if (a.t && a.t !== 'bool') bad(`${a.t} ? :`, line); const b = comma(); eat(':'); const c = assign(); if (b.t && c.t && b.t !== c.t) bad(`? ${b.t} : ${c.t}`, line); return E(b.t ?? c.t, false, a.c && b.c && c.c); }
  function assign() {
    const a = ternary(), t = tok(); if (t.k !== 'op' || !['=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '<<=', '>>='].includes(t.v)) return a; i++; const b = assign(); if (!a.l) bad(`left side of ${t.v} cannot be written`, t.line);
    if (a.t && b.t) { const r = t.v === '=' ? b.t : /^[+\-*/%]=/.test(t.v) ? arith(t.v[0], a.t, b.t) : a.t; if (r !== a.t) bad(`${a.t} ${t.v} ${b.t}`, t.line); } return E(a.t);
  }
  function comma() { let e = assign(); while (maybe(',')) e = assign(); return e; }

  // declarations
  function qualifiers() {
    const q = new Set(); for (;;) { const v = tok().v; if (v === 'layout') { i++; eat('('); while (!is(')')) i++; i++; q.add('layout'); } else if (['const', 'uniform', 'in', 'out', 'inout', 'varying', 'attribute', 'highp', 'mediump', 'lowp', 'flat', 'smooth', 'centroid', 'invariant'].includes(v)) { q.add(v); i++; } else return q; }
  }
  function sizes(t) { let e = t; while (is('[')) { i++; let n = ''; if (!is(']')) { const x = ternary(); if (x.t && x.t !== 'int' && x.t !== 'uint') bad(`size of type ${x.t}`); if (!x.c) bad('size of an array must be constant'); n = x.v ?? ''; } eat(']'); e = `${e}[${n}]`; } return e; }
  function struct() { eat('struct'); const n = name(), f = new Map(); eat('{'); while (!is('}')) { qualifiers(); const t = tok().v; if (!isType()) { bad(`type "${t}" is not known`); throw new Stop(); } i++; do { const m = name(); f.set(m, sizes(t)); } while (maybe(',')); eat(';'); } eat('}'); structs.set(n, f); funcs.delete(n); return n; }
  function variables(q, t, outer) {
    const line0 = tok().line; let first = sizes(t);
    if (!q.has('highp') && !q.has('mediump') && !q.has('lowp') && t !== 'void') known(t, line0);
    do {
      const line = tok().line, n = name(), ty = sizes(first), global = scopes.length === 1, v = { t: ty, ro: q.has('const') || q.has('uniform') || q.has('in') || q.has('varying') || q.has('attribute'), c: q.has('const') }; if (stage === 'vertex' && q.has('varying')) v.ro = false; if (ty === 'void') bad('a variable of type void', line);
      if (/sampler/.test(ty) && !q.has('uniform')) bad('textures can only be uniforms or arguments', line);
      if (is('=')) { if (q.has('uniform') || (v.ro && !v.c)) bad(`"${n}" cannot have a start value`, line); i++; const e = assign(); if (e.t && e.t !== ty && !(array(ty) && array(e.t) && array(ty)[1] === array(e.t)[1] && !array(ty)[2])) bad(`${ty} ${n} = ${e.t}`, line); if (array(ty) && !array(ty)[2] && e.t) v.t = e.t; if ((q.has('const') || global) && !e.c) bad(`start value of "${n}" must be constant`, line); if (v.c) v.v = e.v; } else if (q.has('const')) bad(`const "${n}" without a value`, line);
      declare(n, v, line); if (global) { if (q.has('uniform')) uniforms.set(n, ty); else if (q.has('in') || (q.has('varying') && stage === 'fragment') || q.has('attribute')) ins.set(n, ty); else if (q.has('out') || q.has('varying')) outs.set(n, ty); }
    } while (maybe(','));
    if (!outer) eat(';');
  }
  function statement(own = true) {
    const t = tok();
    if (is('{')) { i++; if (own) scopes.push(new Map()); while (!is('}')) { if (tok().k === 'end') { bad('"}" is missing'); throw new Stop(); } statement(); } i++; if (own) scopes.pop(); return; }
    if (maybe(';')) return;
    if (is('if')) { i++; eat('('); const e = comma(); if (e.t && e.t !== 'bool') bad(`if ( ${e.t} )`, t.line); eat(')'); scopes.push(new Map()); statement(); scopes.pop(); if (maybe('else')) { scopes.push(new Map()); statement(); scopes.pop(); } return; }
    if (is('for')) { i++; eat('('); scopes.push(new Map()); if (!maybe(';')) { if (isType() || is('const') || is('highp')) { const q = qualifiers(), ty = toks[i++].v; variables(q, ty); } else { comma(); eat(';'); } } if (!is(';')) { const e = comma(); if (e.t && e.t !== 'bool') bad(`for ( ; ${e.t} ; )`, t.line); } eat(';'); if (!is(')')) comma(); eat(')'); loop++; statement(false); loop--; scopes.pop(); return; }
    if (is('while')) { i++; eat('('); comma(); eat(')'); loop++; scopes.push(new Map()); statement(); scopes.pop(); loop--; return; }
    if (is('do')) { i++; loop++; scopes.push(new Map()); statement(); scopes.pop(); loop--; eat('while'); eat('('); comma(); eat(')'); eat(';'); return; }
    if (is('switch')) { i++; eat('('); comma(); eat(')'); eat('{'); loop++; scopes.push(new Map()); while (!is('}')) { if (is('case')) { i++; ternary(); eat(':'); } else if (is('default')) { i++; eat(':'); } else statement(); } i++; scopes.pop(); loop--; return; }
    if (is('return')) { i++; const e = is(';') ? E('void') : comma(); eat(';'); if (e.t && ret && e.t !== ret) bad(`return ${e.t} from a function of type ${ret}`, t.line); return; }
    if (is('break') || is('continue')) { i++; eat(';'); if (!loop) bad(`${t.v} outside of a loop`, t.line); return; }
    if (is('discard')) { i++; eat(';'); if (stage !== 'fragment') bad('discard in a vertex shader', t.line); return; }
    if (is('precision')) { i += 2; precise.add(toks[i++].v); eat(';'); return; }
    if (['const', 'highp', 'mediump', 'lowp', 'invariant'].includes(t.v) || (isType() && toks[i + 1]?.v !== '(' && !(toks[i + 1]?.v === '[' && toks[i + 3]?.v === ']' && toks[i + 4]?.v === '('))) { const q = qualifiers(); if (!isType()) { bad(`type "${tok().v}" is not known`); throw new Stop(); } const ty = toks[i++].v; variables(q, ty); return; }
    comma(); eat(';');
  }
  function external() {
    if (maybe(';')) return; if (is('precision')) { i += 2; const t = toks[i++].v; precise.add(t); eat(';'); return; }
    const q = qualifiers(); if (is('struct')) { struct(); if (!is(';')) bad('";" is missing after a struct'); maybe(';'); return; } if (q.size && is(';')) { i++; return; }
    if (!isType()) { bad(`type "${tok().v}" is not known`); throw new Stop(); } const t = toks[i++].v;
    if (toks[i + 1]?.v === '(' && tok().k === 'id') {
      const line = tok().line, n = name(), a = []; eat('('); if (maybe('void')) { /* none */ } else if (!is(')')) do { const p = qualifiers(); if (!isType()) { bad(`type "${tok().v}" is not known`); throw new Stop(); } const pt = toks[i++].v; let pn = null, ty = sizes(pt); if (tok().k === 'id') { pn = name(); ty = sizes(ty); } if (!p.has('highp') && !p.has('mediump') && !p.has('lowp')) known(ty, line); a.push({ t: ty, n: pn, q: p.has('inout') ? 'inout' : p.has('out') ? 'out' : 'in', ro: p.has('const') }); } while (maybe(',')); eat(')');
      if (scopes[0].has(n)) bad(`"${n}" is a variable already`, line); if (SIG[n]) bad(`"${n}" is a function of the language, GLSL ES 3.00 forbids another one`, line); let list = funcs.get(n); if (!list) funcs.set(n, (list = [])); let f = list.find((g) => g.args.length === a.length && g.args.every((x, k) => x.t === a[k].t)); if (f && f.ret !== t) bad(`${n} was declared with another result`, line); if (!f) list.push((f = { args: a, ret: t, body: false }));
      if (maybe(';')) return; if (f.body) bad(`${n}( ${a.map((x) => x.t).join(', ')} ) is defined twice`, line); f.body = true; ret = t; scopes.push(new Map()); for (const p of a) if (p.n) declare(p.n, { t: p.t, ro: p.ro }, line); if (!is('{')) { bad('"{" is missing'); throw new Stop(); } statement(false); scopes.pop(); ret = null; return;
    }
    variables(q, t);
  }
  while (i < toks.length && errors.length < 40) {
    const from = i, depth = scopes.length;
    try { external(); } catch (e) { if (!(e instanceof Stop)) throw e; scopes.length = 1; ret = null; loop = 0; if (depth !== 1) break; /* to the end of this function or declaration */ let d = 0; i = from; for (; i < toks.length; i++) { const v = toks[i].v; if (v === '{') d++; else if (v === '}') { if (--d <= 0) { i++; break; } } else if (v === ';' && d === 0) { i++; break; } } }
  }
  for (const [n, l] of funcs) for (const f of l) if (!f.body && used.has(n)) errors.push({ line: 0, text: `${n}( ${f.args.map((x) => x.t).join(', ')} ) is used and has no body` });
  if (!funcs.has('main')) errors.push({ line: 0, text: 'main() is missing' });
  return { errors, uniforms, ins, outs, used, tokens: toks.length };
}
