// Somebody walks against something and does not get on: is there an edge here that a person can climb? Then the interface says so, once or twice (index.js).
// It only asks after a moment of standing still, and then once a second: five rays, no shapes. player.js decides for itself what happens when Space is pressed.
import * as THREE from 'three';

/** Heights a person climbs: the lower one is more than a stair (STEP + 0.03 in player.js), the upper one is REACH there. */
export const LOWEST = 0.3, HIGHEST = 1.12;
/** Seconds against it before the question is asked, and between two questions. */
const AFTER = 0.8, AGAIN = 1;
/** So far in front of the body the top is looked for (the body is 0.23 m thick), and how much room is needed on it: enough to kneel. */
const AHEAD = [0.35, 0.5, 0.65], ROOM = 1.1;
const DOWN = new THREE.Vector3(0, -1, 0), UP = new THREE.Vector3(0, 1, 0), _o = new THREE.Vector3(), _d = new THREE.Vector3(), solid = { filter: (r) => r.kind !== 'shard' };

export class Edge {
  constructor(sys) { this.sys = sys; this.t = 0; }
  /** Once per picture. True when the person is stuck in front of something to climb onto. */
  update(dt) {
    const { player: p, input, interact: it } = this.sys; if (!p || p.seated || p.frozen || !p.grounded || p.crouch > 0.5 || p.legs?.climb || p.legs?.pushing || it?.busy || !(input.move.y > 0.5) || p.speed > 0.3) { this.t = 0; return false; }
    if ((this.t += dt) < AFTER) return false; this.t = AFTER - AGAIN; return this.top() > 0;
  }
  /** Height of the edge in front of the feet, 0 = none. */
  top() {
    const { player: p, physics } = this.sys, { x, y, z } = p.position, start = HIGHEST + 0.3; if (!physics?.raycast) return 0; _d.set(-Math.sin(p.yaw), 0, -Math.cos(p.yaw));
    for (const far of AHEAD) {
      const hit = physics.raycast(_o.set(x + _d.x * far, y + start, z + _d.z * far), DOWN, start - LOWEST, solid); if (!hit || hit.distance < 0.02 || !(hit.normal.y > 0.85)) continue;                // 0: the ray began inside a wall or a tall cabinet
      const rise = start - hit.distance, r = hit.rec; if (rise > HIGHEST || !r || r.kind === 'joint' || (r.kind === 'prop' && r.mass < 3)) continue;                                                      // a mug on the counter is not the counter
      if (physics.raycast(_o.setY(y + rise + 0.05), UP, ROOM, solid)) continue; if (physics.raycast(_o.set(x, y + rise + 0.35, z), _d, far, solid)) continue; return rise;
    }
    return 0;
  }
}
