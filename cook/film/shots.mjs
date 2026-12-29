// The film, in order. Coordinates in Blender axes (metres). See README.md
const D = [5.8, 0, 1.0];
export default [
  // 1 coming home
  { id: 's01', name: 'up the walk to the front door', seconds: 3.6, N: 5.6, shake: 0.35, keys: [
    { pos: [7.6, -8.2, 0.75], look: [6.0, 0, 1.9], fov: 62 }, { pos: [6.5, -4.6, 1.2], look: [5.85, 0, 1.6], fov: 60 }, { pos: [6.0, -2.3, 1.45], look: [5.8, 0.2, 1.35], fov: 58 } ] },
  { id: 's02', name: 'the door opens, into the foyer', seconds: 5, N: 5.6, shake: 0.35, keys: [
    { pos: [5.95, -1.35, 1.5], look: [6.0, 1, 1.25], fov: 64 }, { pos: [5.86, -0.75, 1.52], look: [5.95, 2.4, 1.5], fov: 68 }, { pos: [5.85, 0.7, 1.58], look: [6.3, 4.6, 2.1], fov: 74 }, { pos: [6.0, 2.0, 1.75], look: [7.2, 5.4, 2.9], fov: 76 } ],
    events: [[0.5, "house.joint('door_front_handle', 1, { move: true })"], [0.9, "house.joint('door_front_leaf', 0.92, { move: true })"]], after: ["house.joint('door_front_leaf', 0)", "house.joint('door_front_handle', 0)"] },
  { id: 's03', name: 'rising through the foyer', seconds: 4, N: 5.6, shake: 0.2, keys: [
    { pos: [5.3, 1.0, 1.2], look: [7.6, 3.6, 2.3], fov: 76 }, { pos: [5.5, 1.3, 3.4], look: [7.6, 4.4, 3.4], fov: 76 }, { pos: [6.0, 1.6, 5.4], look: [7.0, 5.0, 4.6], fov: 74 } ] },
  // 2 the great room
  { id: 's04', name: 'out of the foyer into the great room', seconds: 4, N: 5.6, shake: 0.25, keys: [
    { pos: [6.6, 3.0, 1.5], look: [7.4, 10, 1.4], fov: 76 }, { pos: [6.9, 5.4, 1.55], look: [8.2, 11, 1.35], fov: 78 }, { pos: [7.4, 6.6, 1.7], look: [10.5, 10.6, 1.3], fov: 80 } ] },
  { id: 's05', name: 'over the island', seconds: 4.5, N: 4, shake: 0.2, keys: [
    { pos: [6.7, 6.1, 1.25], look: [1.6, 9.2, 1.05], fov: 64, focus: [3.2, 8.6, 1.0] }, { pos: [5.5, 6.0, 1.7], look: [1.6, 9.4, 1.0], fov: 66, focus: [3.0, 8.8, 1.0] }, { pos: [4.0, 6.1, 2.25], look: [2.2, 10.0, 0.85], fov: 70, focus: [2.6, 9.2, 1.0] } ] },
  { id: 's06', name: 'water runs', seconds: 2.6, N: 2.0, shake: 0.15, keys: [
    { pos: [1.35, 8.55, 1.28], look: [0.36, 7.98, 1.08], fov: 38, focus: [0.42, 7.98, 1.1] }, { pos: [1.2, 8.25, 1.22], look: [0.34, 7.98, 1.08], fov: 38, focus: [0.42, 7.98, 1.1] } ],
    before: ["await house.use('sink_faucet')", 'await house.step(1.2)'], after: ["await house.use('sink_faucet')", 'await house.step(1)'] },
  { id: 's07', name: 'the flame', seconds: 2.4, N: 2.0, shake: 0.12, keys: [
    { pos: [2.36, 10.72, 1.2], look: [2.68, 11.22, 0.96], fov: 42, focus: [2.66, 11.2, 0.95] }, { pos: [2.55, 10.72, 1.14], look: [2.7, 11.22, 0.95], fov: 40, focus: [2.66, 11.2, 0.95] } ] },
  { id: 's08', name: 'along the dining table', seconds: 4, N: 2.8, shake: 0.2, keys: [
    { pos: [6.1, 6.6, 1.05], look: [8.0, 9.6, 0.95], fov: 60, focus: [7.7, 8.6, 0.95] }, { pos: [6.4, 8.0, 1.12], look: [8.6, 11, 1.05], fov: 62, focus: [7.7, 9.0, 0.95] } ] },
  { id: 's09', name: 'the living room', seconds: 4.2, N: 5.6, shake: 0.2, keys: [
    { pos: [9.9, 6.0, 1.75], look: [14.8, 9.6, 1.05], fov: 74 }, { pos: [10.6, 8.2, 1.5], look: [15.4, 8.4, 1.1], fov: 72 }, { pos: [11.0, 9.8, 1.35], look: [15.6, 7.6, 1.15], fov: 70 } ] },
  { id: 's10', name: 'the fire', seconds: 2.6, N: 2.0, shake: 0.12, keys: [
    { pos: [14.0, 8.9, 0.75], look: [15.7, 7.9, 0.55], fov: 48 }, { pos: [14.1, 8.2, 0.65], look: [15.7, 7.9, 0.5], fov: 46 } ] },
  // 3 quiet rooms
  { id: 's11', name: 'piano', seconds: 3.2, N: 2.0, shake: 0.12, keys: [
    { pos: [1.6, 2.6, 1.15], look: [0.6, 1.6, 0.75], fov: 50 }, { pos: [1.5, 1.6, 1.0], look: [0.4, 1.7, 0.75], fov: 48 } ] },
  { id: 's12', name: 'the study', seconds: 3.4, N: 4, shake: 0.2, keys: [
    { pos: [4.0, 3.6, 1.6], look: [0.8, 1.6, 1.0], fov: 74 }, { pos: [3.0, 3.7, 1.45], look: [0.6, 1.5, 1.05], fov: 72 } ] },
  // 4 upstairs
  { id: 's13', name: 'up the stairs', seconds: 4, N: 5.6, shake: 0.3, keys: [
    { pos: [7.3, 5.9, 4.95], look: [5.4, 3.0, 4.3], fov: 76 }, { pos: [9.0, 5.7, 4.8], look: [5.0, 3.6, 4.5], fov: 74 } ] },
  { id: 's14', name: 'primary bedroom', seconds: 4, N: 4, shake: 0.2, keys: [
    { pos: [0.6, 7.0, 4.95], look: [4.2, 10.2, 4.1], fov: 74 }, { pos: [1.5, 7.2, 4.6], look: [4.2, 9.8, 4.0], fov: 70 } ] },
  { id: 's15', name: 'primary bath', seconds: 3, N: 4, shake: 0.2, keys: [
    { pos: [4.1, 5.8, 4.8], look: [0.7, 4.4, 4.0], fov: 74 }, { pos: [3.2, 5.4, 4.55], look: [0.6, 4.3, 3.95], fov: 70 } ] },
  { id: 's16', name: 'child', seconds: 2.6, N: 4, shake: 0.2, keys: [
    { pos: [9.0, 6.9, 4.9], look: [10.9, 11, 4.1], fov: 74 }, { pos: [9.4, 7.4, 4.6], look: [11.0, 11, 4.0], fov: 72 } ] },
  { id: 's17', name: 'the loft', seconds: 3.4, N: 5.6, shake: 0.25, keys: [
    { pos: [12.2, 7.4, 8.05], look: [3, 5.5, 7.3], fov: 76 }, { pos: [9.6, 7.2, 7.9], look: [2.6, 5.6, 7.25], fov: 74 } ] },
  // 5 the end
  { id: 's18', name: 'from above', seconds: 3, N: 4, shake: 0.1, keys: [
    { pos: [3.0, 8.2, 2.75], look: [3.02, 8.4, 0], fov: 82, roll: -14 }, { pos: [3.0, 8.4, 2.6], look: [3.02, 8.6, 0], fov: 82, roll: 10 } ] },
  { id: 's19', name: 'the last look', seconds: 6, N: 5.6, shake: 0.2, ease: 'out', keys: [
    { pos: [9.6, 9.6, 1.35], look: [1.4, 9.0, 1.2], fov: 62 }, { pos: [14.2, 9.4, 1.6], look: [2, 8.6, 1.2], fov: 66 } ] },
];
