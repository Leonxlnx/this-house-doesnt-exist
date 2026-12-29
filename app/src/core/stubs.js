// Harmless stand-ins for parts of sys whose module is missing. Every method exists, does nothing and returns a handle that
// again accepts everything, so behaviours never have to test for undefined.

const HANDLE_KEYS = { gain: 1, rate: 1, level: 0, flow: 0, open: 0, value: 0, locked: false };

/** A handle: known numbers can be read and written, every other property is a function that returns the handle. */
function handle() {
  const data = { ...HANDLE_KEYS };
  const p = new Proxy(function noop() {}, {
    get(t, k) {
      if (typeof k === 'symbol' || k === 'then' || k === 'toJSON') return undefined;
      return k in data ? data[k] : () => p;
    },
    set(t, k, v) { data[k] = v; return true; },
    has() { return true; },
    apply() { return p; },
  });
  return p;
}
const HANDLE = handle();
const isStub = Symbol('stub');

/** fixed: values that must have a real type (null for "nothing there"). */
function stub(name, fixed = {}) {
  const own = { ...fixed };
  return new Proxy(own, {
    get(t, k) {
      if (k === isStub) return name;
      if (typeof k === 'symbol' || k === 'then' || k === 'toJSON') return t[k];
      return k in t ? t[k] : () => HANDLE;
    },
  });
}

export const isMissing = (x) => x == null || !!x[isStub];

/** Fills every part of sys that no module has provided. Called once before the modules start. */
export function installStubs(sys, THREE) {
  sys.physics ??= stub('physics', { world: null, body: () => null, raycast: () => null, spawn: () => null, remove() {}, contacts: () => () => {} });
  sys.joints ??= stub('joints', { of: () => null });
  sys.grab ??= stub('grab', { held: null });
  sys.lights ??= stub('lights', { groups: new Map(), rooms: new Map() });
  sys.fx ??= stub('fx', { puddles: stub('puddles', { list: [] }), unit: { value: 0 }, wind: stub('wind', { speed: 0 }), receivers: new Set() });       // fields that are read as lists and numbers while water and fire are still on their way
  sys.audio ??= stub('audio', { ctx: null });
  sys.player ??= stub('player', { position: new THREE.Vector3(), enabled: false });
  sys.byBehavior ??= () => [];
  sys.screen ??= () => HANDLE;
  sys.find ??= () => null;
}
