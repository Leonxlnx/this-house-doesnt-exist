// Sounds in words, for people who do not hear them or have the sound off: 'The doorbell rings, behind you'. Off until somebody switches it on (settings.js: hear).
// The sounds of the house go through sys.audio.play and sys.audio.tone; both are only listened to here, never changed. No page elements in here: say(key, side) draws.

/** Sound (src/audio/catalog.js) -> text. Only what one would turn round for: not every drawer. */
const SAYS = {
  doorbell_chime: 'hear.bell', washer_done: 'hear.laundry', beep_done: 'hear.beep', oven_ready: 'hear.beep', toaster_pop: 'hear.toast', lid_rattle: 'hear.lid', kettle_whistle: 'hear.kettle', garage_start: 'hear.garage', door_slam: 'hear.slam', smoke_beep: 'hear.smoke',
  break_glass: 'hear.glass', pane_break: 'hear.glass', tempered_crumble: 'hear.glass', mirror_break: 'hear.glass', bulb_pop: 'hear.glass', break_ceramic: 'hear.breaks', car_door_close: 'hear.car', mailbox_close: 'hear.mail',
};
/** Things that make their own tones (sys.audio.tone), by the behaviour of the node the tone comes from. The dog has no node, only a place. */
const TONES = { smoke_alarm: 'hear.smoke', alarm_clock: 'hear.alarm', life_clock: 'hear.clock', use_phone: 'hear.phone', gadget_screen: 'hear.phone' };
const SOFTEST = 40, BARK = 70;                    // dB at one metre: a phone that buzzes on wood, a dog
/** Quieter than this it is a crumb and not a plate (gain, 0.5 is normal); farther away (m) nobody hears it; the same words not twice within (ms). */
const LOUD = 0.2, FAR = 22, AGAIN = 6000;

export class Hear {
  /** on(): is it wanted? say(key, side): side is '', 'behind', 'left' or 'right'. */
  constructor(sys, on, say) {
    this.sys = sys; this.on = on; this.say = say; this.last = new Map(); const a = sys.audio; if (!a) return;
    this.wrap(a, 'play', (name, o) => (SAYS[name] && (o?.gain ?? 0.5) >= LOUD ? SAYS[name] : '')); this.wrap(a, 'tone', (o) => this.tone(o), true);
  }
  tone(o) {
    if (!o?.at || (o.db === undefined ? (o.gain ?? 0.5) < LOUD : o.db < SOFTEST)) return ''; const all = (name) => this.sys.byBehavior?.(name) ?? []; if (o.db >= BARK) for (const d of all('life_dog')) if (d.at?.isVector3 && o.at.isVector3 && d.at.distanceToSquared(o.at) < 0.5) return 'hear.dog';
    if (o.at.isObject3D) for (const k in TONES) for (const b of all(k)) if (b.node === o.at) return TONES[k]; return '';
  }
  /** Before the sound is made. Whatever goes wrong in here, the sound comes. */
  wrap(a, fn, what, first = false) {
    const old = a[fn]; if (typeof old !== 'function' || old.heard) return; const me = this;
    a[fn] = function (...args) { if (me.on()) { try { const key = what(...args); if (key) me.tell(key, (first ? args[0] : args[1])?.at); } catch { /* no words then */ } } return old.apply(this, args); }; a[fn].heard = true;
  }
  tell(key, at) {
    const now = performance.now(); if (now - (this.last.get(key) ?? -1e9) < AGAIN) return; const side = this.side(at); if (side === null) return; this.last.set(key, now); this.say(key, side);
  }
  /** Where it comes from, seen from the person. null: too far away. Without a place, or straight ahead: ''. */
  side(at) {
    const p = this.sys.player, m = at?.isObject3D ? at.matrixWorld.elements : null, x = m ? m[12] : at?.x, z = m ? m[14] : at?.z; if (!p?.position || !Number.isFinite(x) || !Number.isFinite(z)) return '';
    const dx = x - p.position.x, dz = z - p.position.z, l = Math.hypot(dx, dz); if (l > FAR) return null; if (l < 1.2) return ''; const s = Math.sin(p.yaw ?? 0), c = Math.cos(p.yaw ?? 0), front = (-dx * s - dz * c) / l, right = (dx * c - dz * s) / l;
    return front > 0.7 ? '' : front < -0.7 ? 'behind' : right > 0 ? 'right' : 'left';
  }
}
