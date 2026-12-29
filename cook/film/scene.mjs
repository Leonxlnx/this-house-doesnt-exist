// What the whole film wants different from the house, and what only one film can want: runs once before every shot (tools/film.mjs puts `before` in front of the shot's own and `after` behind it).
// Each line leaves the house as it was in `after`. Every shot that does the same by itself still works.
// sys.find knows neither of them, so the scene itself is searched; the cover is the one small piece of its paint on the chimney (metres, Blender axes 15.47 / 7.57 / 1.41)
const OFF = (on) => `{ let R = sys.find('door_patio_screen'); while (R?.parent) R = R.parent; R?.traverse((n) => { if (n.name === 'thermostat_f1_dining') n.visible = ${on}; else if (n.name === 's_liv_painted_white' && n.geometry) { n.geometry.boundingSphere ?? n.geometry.computeBoundingSphere(); const s = n.geometry.boundingSphere, c = s.center.clone().applyMatrix4(n.matrixWorld); if (s.radius < 0.3 && Math.hypot(c.x - 15.47, c.z + 7.57) < 0.2) n.visible = ${on}; } }); }`;
export const before = [
  // the insect screen stands behind the left pane of the patio door: its middle rail is a black bar across the garden from every place in the great room
  "{ const n = sys.find('door_patio_screen'); if (n) n.visible = false; }",
  // a small black disc in the middle of the white wall, a white cable cover and two ends of cable below the television
  OFF(false),
];
export const after = ["{ const n = sys.find('door_patio_screen'); if (n) n.visible = true; }", OFF(true)];
