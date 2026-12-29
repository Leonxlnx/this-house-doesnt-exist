// Keyboard, mouse, touch and gamepad in one place. Read it from fixed() or update(); edges (pressed, released, dx, dy, wheel) last one frame.
const DEAD = 0.16, MOUSE = ['Mouse0', 'Mouse1', 'Mouse2', 'Mouse3', 'Mouse4'];

export function createInput(sys, canvas) {
  const down = new Set(), pressed = new Set(), released = new Set(), touches = new Map();
  const acc = { dx: 0, dy: 0, wheel: 0 }, next = { pressed: new Set(), released: new Set() };
  const input = {
    enabled: true,          // false: nothing reaches the game (a settings sheet is open, a computer is in use)
    locked: false,          // pointer lock is active
    dx: 0, dy: 0,           // mouse movement of this frame in CSS pixels (also touch look and right stick)
    wheel: 0,               // notches, + = away from the user
    move: { x: 0, y: 0 },   // walk intent -1..1: x right, y forward (WASD, arrows, left stick, left half of a touch screen)
    look: { x: 0, y: 0 },   // same as dx, dy
    pointer: { x: 0, y: 0 },// NDC of the free pointer (when not locked)
    touch: false, pad: null,
    down: (code) => input.enabled && down.has(code),
    pressed: (code) => input.enabled && pressed.has(code),
    released: (code) => released.has(code),
    /** Mouse buttons are keys too: Mouse0 left, Mouse1 middle, Mouse2 right. */
    button: (i) => input.enabled && down.has(MOUSE[i]),
    lock() {
      if (sys.shot || !canvas.requestPointerLock) return;
      try { const p = canvas.requestPointerLock({ unadjustedMovement: true }); p?.catch?.(() => { try { canvas.requestPointerLock()?.catch?.(() => {}); } catch { /* not allowed now */ } }); } catch { /* not allowed now */ }
    },
    unlock() { if (document.pointerLockElement === canvas) document.exitPointerLock(); },
    /** Everything typed, for a computer or a piano in use. fn(event) may return true to swallow it. Returns the unsubscribe function. */
    capture(fn) { captures.add(fn); return () => captures.delete(fn); },
    begin, end,
  };
  const captures = new Set();
  const typing = (e) => { const t = e.target; return t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)); };
  const press = (code) => { if (!down.has(code)) { down.add(code); next.pressed.add(code); } };
  const lift = (code) => { if (down.delete(code)) next.released.add(code); };
  const liftAll = () => { for (const c of [...down]) lift(c); touches.clear(); };

  addEventListener('keydown', (e) => {
    if (typing(e)) return;
    for (const fn of captures) if (fn(e) === true) { e.preventDefault(); return; }
    if (e.ctrlKey && !/^Control/.test(e.code) && !input.locked) return;     // browser shortcuts stay alive while the mouse is free
    if (input.locked || ['Space', 'Tab', 'ArrowUp', 'ArrowDown'].includes(e.code)) e.preventDefault();
    if (!e.repeat) press(e.code);
  });
  addEventListener('keyup', (e) => { for (const fn of captures) fn(e); lift(e.code); });
  addEventListener('blur', liftAll);
  document.addEventListener('visibilitychange', () => { if (document.hidden) liftAll(); });
  document.addEventListener('pointerlockchange', () => { input.locked = document.pointerLockElement === canvas; if (!input.locked) liftAll(); sys.events.emit('lock', input.locked); });

  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('pointerdown', (e) => {
    canvas.focus({ preventScroll: true });
    if (e.pointerType === 'touch') { input.touch = true; touches.set(e.pointerId, { x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, left: e.clientX < innerWidth * 0.4, t: performance.now() }); return; }
    if (!input.locked && input.enabled) input.lock();
    press(`Mouse${e.button}`);
  });
  addEventListener('pointerup', (e) => {
    const t = touches.get(e.pointerId);
    if (t) {      // a short tap is a click where the finger was
      touches.delete(e.pointerId);
      if (!t.left && performance.now() - t.t < 260 && Math.hypot(e.clientX - t.x0, e.clientY - t.y0) < 12) { press('Mouse0'); setTimeout(() => lift('Mouse0'), 40); }
      return;
    }
    lift(`Mouse${e.button}`);
  });
  addEventListener('pointercancel', (e) => touches.delete(e.pointerId));
  addEventListener('pointermove', (e) => {
    const t = touches.get(e.pointerId);
    if (t) { if (!t.left) { acc.dx += (e.clientX - t.x) * 1.6; acc.dy += (e.clientY - t.y) * 1.6; } t.x = e.clientX; t.y = e.clientY; return; }
    input.pointer.x = (e.clientX / innerWidth) * 2 - 1; input.pointer.y = 1 - (e.clientY / innerHeight) * 2;
    // Chrome sometimes reports one huge jump right after locking: drop it
    if (input.locked && Math.abs(e.movementX) < 600 && Math.abs(e.movementY) < 600) { acc.dx += e.movementX; acc.dy += e.movementY; }
  });
  canvas.addEventListener('wheel', (e) => { e.preventDefault(); acc.wheel -= Math.sign(e.deltaY) * Math.min(3, Math.max(0.2, Math.abs(e.deltaY) / (e.deltaMode === 1 ? 3 : 100))); }, { passive: false });

  // the other buttons (jump, turn, menus, the cross) are src/ui/pad.js: never one button in both
  const padButtons = { 0: 'KeyE', 1: 'Mouse2', 4: 'ControlLeft', 5: 'Mouse0', 7: 'Mouse0', 10: 'ShiftLeft', 3: 'KeyF' }, padDown = new Set();
  const pads = { quiet: 0 };                 // the browser builds a new list for every question: without a pad ask four times a second, one that was just plugged in is asked for at once
  addEventListener('gamepadconnected', () => { pads.quiet = 0; });
  function gamepad(dt) {
    if (pads.quiet > 0) { pads.quiet--; return; }
    let pad = null; const list = navigator.getGamepads?.();
    if (list) for (let i = 0; i < list.length; i++) { const p = list[i]; if (p?.connected && p.mapping === 'standard') { pad = p; break; } }
    input.pad = pad; if (!pad) { pads.quiet = 15; if (padDown.size) { for (const i of padDown) lift(padButtons[i]); padDown.clear(); } return; }
    const a = pad.axes.map((v) => (Math.abs(v) < DEAD ? 0 : Math.sign(v) * ((Math.abs(v) - DEAD) / (1 - DEAD)) ** 1.6));
    input.move.x += a[0] ?? 0; input.move.y -= a[1] ?? 0;
    acc.dx += (a[2] ?? 0) * 1500 * dt; acc.dy += (a[3] ?? 0) * 1100 * dt;
    for (const [i, code] of Object.entries(padButtons)) {
      const on = !!pad.buttons[i]?.pressed;
      if (on && !padDown.has(i)) { padDown.add(i); press(code); } else if (!on && padDown.delete(i)) lift(code);
    }
  }

  const held = (code) => (input.enabled && down.has(code) ? 1 : 0);
  function begin(dt) {
    const m = input.move;
    m.x = held('KeyD') + held('ArrowRight') - held('KeyA') - held('ArrowLeft'); m.y = held('KeyW') + held('ArrowUp') - held('KeyS') - held('ArrowDown');
    if (touches.size) for (const t of touches.values()) if (t.left) { m.x += (t.x - t.x0) / 55; m.y -= (t.y - t.y0) / 55; }
    if (!sys.shot) gamepad(dt);
    if (!input.enabled) m.x = m.y = 0;
    const l = Math.hypot(m.x, m.y); if (l > 1) { m.x /= l; m.y /= l; }
    // a set throws its storage away with every clear() and an empty loop still makes an iterator: only when there is something in it
    if (pressed.size) pressed.clear(); if (released.size) released.clear();
    if (next.pressed.size) { for (const c of next.pressed) pressed.add(c); next.pressed.clear(); }
    if (next.released.size) { for (const c of next.released) released.add(c); next.released.clear(); }
    input.dx = input.look.x = input.enabled ? acc.dx : 0; input.dy = input.look.y = input.enabled ? acc.dy : 0; input.wheel = input.enabled ? acc.wheel : 0;
    acc.dx = acc.dy = acc.wheel = 0;
  }
  function end() { /* edges are cleared in begin(), so late readers of this frame still see them */ }
  /** Tests: press or release a key as if typed. */
  input.fake = (code, on = true) => (on ? press(code) : lift(code));
  return input;
}
