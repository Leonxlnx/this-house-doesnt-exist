// Small helper to build the interface without strings of HTML: names of things come from files of many builders, none of them may end up as markup.

/** Written as properties, everything else is an attribute. value and checked come last: a slider first has to know its range. */
const PROPS = new Set(['className', 'textContent', 'hidden', 'disabled', 'tabIndex']), LAST = ['value', 'checked'];

/** h('button', { class: 'u-main', onclick: fn }, 'Done'). Kids: nodes, strings, lists; null and false are left out. */
export function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const k in props) {
    const v = props[k]; if (v === undefined || v === null || LAST.includes(k)) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (PROPS.has(k)) el[k] = v;
    else if (v !== false) el.setAttribute(k, v === true ? '' : String(v));
  }
  put(el, ...kids);
  for (const k of LAST) if (props[k] !== undefined) el[k] = props[k];
  return el;
}

/** Appends nodes and texts, lists too. */
export function put(el, ...kids) { for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) el.append(c); return el; }
/** Empties an element and fills it again. */
export function fill(el, ...kids) { el.textContent = ''; return put(el, ...kids); }

/** What the Tab key visits: of a group of radio buttons only the chosen one, as browsers do it. */
export function stops(root) {
  return [...root.querySelectorAll('button, input, a')].filter((x) => !x.disabled && !(x.type === 'radio' && !x.checked) && x.offsetParent !== null);
}
/** Moves the focus to the next stop and starts again at the end. core/input.js takes the Tab key away from the browser, so this does its work. */
export function cycle(root, back = false) {
  const l = stops(root); if (!l.length) return null; const i = l.indexOf(document.activeElement), to = l[i < 0 ? (back ? l.length - 1 : 0) : (i + (back ? -1 : 1) + l.length) % l.length];
  to.focus(); return to;
}
