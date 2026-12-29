// Stand-in for the player controller while the physics module is missing: walk through everything at eye height.
import * as THREE from 'three';

export function createFallbackPlayer(sys) {
  const pos = new THREE.Vector3(), fwd = new THREE.Vector3(), side = new THREE.Vector3(), euler = new THREE.Euler(0, 0, 0, 'YXZ');
  let yaw = 0, pitch = 0;
  const player = {
    position: pos, enabled: true, eye: 1.62,
    teleport(p, y = yaw, x = pitch) { pos.copy(p); yaw = y; pitch = x; },
    seat() {}, stand() {},
  };
  sys.player = player;
  const place = () => {
    const s = sys.world.spawnPoint; if (s) player.teleport(s.position, s.yaw, s.pitch);
  };
  sys.events.once('ready', place);
  return {
    update(dt) {
      const i = sys.input; if (!player.enabled || !i) return;
      yaw -= i.dx * 0.0021; pitch = Math.max(-1.45, Math.min(1.45, pitch - i.dy * 0.0021));
      fwd.set(-Math.sin(yaw), 0, -Math.cos(yaw)); side.set(-fwd.z, 0, fwd.x);
      const v = (i.down('ShiftLeft') ? 3.2 : 1.5) * dt;
      pos.addScaledVector(fwd, i.move.y * v).addScaledVector(side, i.move.x * v);
      if (i.down('Space')) pos.y += v; if (i.down('ControlLeft')) pos.y -= v;
      euler.set(pitch, yaw, 0); sys.camera.quaternion.setFromEuler(euler);
      sys.camera.position.set(pos.x, pos.y + player.eye, pos.z);
    },
  };
}
