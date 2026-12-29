// The one short line under the crosshair, for things whose behaviour has nothing better to say. Sentence case, no key names.

/** Heavier than this (kg) a thing is moved, not picked up. */
const HEAVY = 11;

/** The name inside a sentence: small first letter, but "TV", "LED strip" and "T-shirt" stay as they are. */
const clean = (s) => { const t = String(s ?? '').replace(/[_.]+/g, ' ').replace(/\s+\d+$/, '').trim(); return /^[A-Z]([A-Z0-9]|-)/.test(t) ? t : t.charAt(0).toLowerCase() + t.slice(1); };
/** Names that come from nodes without a written name ("Object 12", "col 3", "part") are not shown. */
const said = (s) => { const t = clean(s); return !t || /^(part|node|object|mesh|group|root|col)\b/.test(t) ? '' : t; };
const line = (verb, name) => (name ? `${verb} ${name}` : verb);

/** T: target of aim.js. held: something is in the hand. Returns null when there is nothing to do here. */
export function promptFor(T, { sys, held, play }) {
  const j = T.joint, name = said(j?.name ?? T.rec?.hs?.name);
  if (j?.locked) return typeof j.lockReason === 'string' ? j.lockReason : 'Locked';
  switch (T.kind) {
    case 'press': { const g = play?.keysOf(T.node); return g ? `Play ${said(play.nameOf(g)) || 'the keys'}` : line('Press', name); }
    case 'toggle': return typeof j.hs.light !== 'string' ? line('Flip', name) : sys.lights.group(j.hs.light).on === true ? 'Turn off the light' : 'Turn on the light';
    case 'knob': return line('Turn', name);
    case 'turn': return line(j.turned > 0.04 ? 'Turn off' : 'Turn on', name);
    case 'lever': return line('Push', name);
    case 'pull': return line(j.turned > 0.1 ? 'Close' : 'Open', name);
    case 'prop': return held ? null : T.seat ? 'Sit down' : line(T.rec.mass > HEAVY ? 'Move' : 'Pick up', name);
    case 'shard': return held ? null : 'Pick up the piece';
    case 'seat': return held ? null : 'Sit down';
    default: return null;
  }
}
