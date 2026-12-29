// What the other buttons do with the thing in the hand, in the words of that thing: 'Pour', 'Shuffle', 'Turn the page'.
//
// A behaviour can say it itself: inHand(ev) returns {right, rightHold, key, wheel, rightWheel, click} (each a short line or missing), or null for "nothing special".
//   right      a short right click        rightHold  right button held        key   E        wheel  the wheel        rightWheel  the wheel while the right button is held        click  left click where it points
// ev as in prompt(), or null when nothing is in front of the hand. The table below speaks for the behaviours that do not have inHand().
// The words are English like all prompts; tr() of lang/index.js turns them into other languages.

const has = (T, ...names) => !!T?.chain?.some((b) => names.includes(b.behavior));
/** A thing with something to pour in it, open, and not a bottle with its cap on. */
const pours = (b) => (typeof b.litres === 'number' ? b.litres > 0.0004 : !!b.hs?.container?.level) && b.open !== false;

/** Behaviour name -> (instance, target of aim.js or null, all behaviours of the held thing) -> words or null. Only what is true everywhere: words for a certain target come from can(ev). */
export const TOOLS = {
  book: (b) => (b.reading ? { right: 'Turn the page', rightHold: 'Close it', rightWheel: 'Leaf through' } : { right: 'Open it', key: 'Open it' }),
  use_book: (b) => TOOLS.book(b),
  pour: (b) => (pours(b) ? { rightHold: 'Pour', key: 'Take a sip' } : null),
  kettle: (b) => (b.base ? null : pours(b) ? { rightHold: 'Pour' } : null),
  cookpot: (b) => (b.hs?.lid_for || !((b.liquid?.level ?? 0) >= 0.004) ? null : { rightHold: 'Pour it out' }),                 // the same limit as in cookpot.js: an empty pot is a thing to throw
  cutter: (b, T) => (has(T, 'cuttable') ? { right: 'Cut' } : null),
  drill: () => ({ rightHold: 'Drill' }),
  flashlight: (b) => (b.lens === null ? null : { right: b.on ? 'Switch off' : 'Switch on' }),
  gadget_desk: (b) => ({ speaker: { right: b.on ? 'Stop the music' : 'Play music' }, stapler: { right: 'Press it' } })[b.kind] ?? null,
  use_phone: () => ({ rightHold: 'Use the screen', key: 'Next page' }),
  gadget_screen: (b, T, chain) => ((b.kind === 'phone' || b.kind === 'tablet') && !chain?.some((x) => x.behavior === 'use_phone') ? { right: 'Turn the page' } : null),
  garage_remote: (b) => ({ right: b.cell ? 'Open the garage door' : 'Press the key' }),
  hand_mixer: () => ({ rightHold: 'Run it' }),
  remote: () => ({ right: 'TV on or off' }),
  sprayer: (b) => (b.hs?.jet === 'can' || b.hs?.jet === 'powder' ? { rightHold: 'Spray' } : { right: 'Squirt' }),
  use_bag: (b) => (b.zipped ? { right: b.o > 0.5 ? 'Close the zip' : 'Open the zip' } : null),
  use_band: () => ({ right: 'Flick it', rightHold: 'Pull and shoot it' }),
  use_battery: () => ({ rightHold: 'Open the battery door' }),
  use_bubbles: (b) => (b.left === 0 ? null : { rightHold: 'Pop the bubbles' }),
  use_card: () => ({ key: 'Turn it over' }),
  use_coin: () => ({ key: 'Flip it' }),
  use_cord: (b) => (b.plug ? { right: 'Pull the plug' } : null),
  use_deck: () => ({ right: 'Deal a card', rightHold: 'Shuffle' }),
  use_die: () => ({ right: 'Roll it' }),
  use_envelope: (b) => (b.done ? null : { rightHold: 'Tear it open' }),
  use_glasses: (b) => ({ right: b.want ? 'Unfold it' : 'Fold it' }),
  use_hammer: () => ({ right: 'Hit', rightHold: 'Pull a nail out' }),
  use_headphones: (b) => ({ right: b.on ? 'Stop the music' : 'Play music' }),
  use_keys: () => ({ key: 'Spin them' }),
  use_knife: (b) => ({ key: b.want ? 'Pull the blade in' : 'Push the blade out' }),
  use_level: () => ({ rightHold: 'Lay it on' }),
  use_lighter: () => ({ rightHold: 'Light it' }),
  use_lint: (b) => (b.way >= 0.3 ? { key: 'Pull the sheet off' } : null),                                                          // the same limit as there
  use_match: (b) => (b.lit ? { key: 'Blow it out' } : null),
  use_matchbox: (b) => (b.left ? { key: 'Take a match' } : null),
  use_measure: (b) => ({ in: { right: 'Hook it on', key: 'Pull the tape out' }, hooked: { right: 'Read it off', key: b.lock ? 'Let the tape in' : 'Lock the tape' }, free: { right: 'Let the tape in', key: 'Let the tape in' } })[b.state] ?? null,
  use_nail: (b) => (b.gives ? null : { right: 'Set it here' }),
  use_notepad: (b) => (b.left ? { right: 'Take a note', key: 'Take a note' } : null),
  use_paper: (b) => (b.ball ? { key: 'Smooth it out' } : { rightHold: 'Crumple it' }),
  use_roll: () => ({ rightHold: 'Pull off paper' }),
  use_scissors: () => ({ key: 'Snip' }),
  use_screwcap: (b) => (b.lost ? null : { right: b.want ? 'Screw the cap on' : 'Unscrew the cap' }),
  use_socket: (b) => ({ right: 'Lamp on or off', ...(b.out ? null : { rightHold: 'Unscrew the bulb' }) }),
  use_squeak: () => ({ right: 'Squeeze it' }),
  use_stapler: () => ({ right: 'Press it' }),
  use_tape: (b) => (b.desk ? null : { rightHold: 'Stick a strip on' }),
  use_umbrella: (b) => ({ right: b.want ? 'Close it' : 'Open it' }),
  use_wallet: (b) => (b.in?.length ? { key: 'Take something out' } : null),
  use_watering: (b) => (b.litres >= 0.01 ? { rightHold: 'Pour' } : null),
  use_wipe: (b) => ({ rightHold: 'Wipe', ...(b.paper ? null : { key: 'Wring it out' }) }),
  /** hood, label: the behaviour finds them out itself the first time (learn), as in its can(). */
  use_write: (b) => { b.learn?.(); return b.hood?.length ? { key: 'Cap on or off' } : b.label === 'pencil' ? { key: 'Turn it around' } : b.label === 'pen' ? { key: 'Click the pen' } : null; },
};
/** Which button does what can(ev) says: a short right click, unless it is one of these. */
const BUTTON = { use_write: 'rightHold', use_eraser: 'rightHold', use_scissors: 'rightHold', use_wipe: 'rightHold', use_screwdriver: 'rightHold', use_level: 'rightHold', use_lighter: 'rightHold', use_watering: 'rightHold', use_knife: 'rightHold', use_lint: 'rightHold', use_tape: 'rightHold' };

/** What two hands can do to it with B held. physics/damage.js writes the words to the thing in the hand every step ('crack it'), '' when it is too strong for two hands. */
export function breaks(rec) { const d = rec?.dmg, w = d && !d.gone && typeof d.words === 'string' ? d.words : ''; return w && w.charAt(0).toUpperCase() + w.slice(1); }

const warned = new WeakSet();
/** One behaviour is asked. A mistake in one of them costs its words, nothing else. */
function ask(sys, b, fn) { if (warned.has(b)) return null; try { return fn(); } catch (e) { warned.add(b); sys.report?.(`words of ${b.behavior}`, e); return null; } }

/**
 * Words for the thing in the hand: {right, rightHold, key, wheel, rightWheel, click, at, by}. at: the button whose word is about what one points at now (a pen over paper), '' when none is.
 * chain: behaviours of the held thing, nearest first; the first word for a button wins. by: the behaviour that spoke first, '' when none did.
 */
export function toolWords(sys, chain, T, ev) {
  const out = { right: '', rightHold: '', key: '', wheel: '', rightWheel: '', click: '', at: '', by: '' };
  for (const b of chain) {
    // can(ev) is what use_target.js asks too: the verb for the thing in front, or null
    const at = ev && typeof b.can === 'function' ? ask(sys, b, () => b.can(ev)) : null;
    const own = typeof b.inHand === 'function' ? ask(sys, b, () => b.inHand(ev)) : TOOLS[b.behavior] ? ask(sys, b, () => TOOLS[b.behavior](b, T, chain)) : null;
    if (!own && typeof at !== 'string') continue; if (!out.by) out.by = b.behavior;
    if (own) for (const k of ['right', 'rightHold', 'key', 'wheel', 'rightWheel', 'click']) out[k] ||= own[k] ?? '';
    if (typeof at === 'string' && at && !out.at) { out.at = BUTTON[b.behavior] ?? 'right'; out[out.at] = at; }
  }
  return out;
}
