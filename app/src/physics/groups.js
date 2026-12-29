// Collision groups. ASK is the bit rays and shape queries use; every pickable collider answers to it.
export const G = { STATIC: 1, JOINT: 2, PROP: 4, PLAYER: 8, HELD: 16, SHARD: 32, CONTROL: 64, PICK: 128, ASK: 1 << 14 };
export const groups = (member, filter) => ((member << 16) | filter) >>> 0;
const LOOSE = G.PROP | G.HELD | G.SHARD, HOUSE = G.STATIC | G.JOINT | G.CONTROL;
// Jointed parts never touch the house itself: their limits come from the joint, so a door cannot jam in its own frame.
export const GROUPS = {
  static: groups(G.STATIC, LOOSE | G.PLAYER | G.ASK),
  joint: groups(G.JOINT, LOOSE | G.PLAYER | G.ASK),
  control: groups(G.CONTROL, LOOSE | G.ASK),
  pick: groups(G.PICK, G.ASK),
  prop: groups(G.PROP, LOOSE | HOUSE | G.PLAYER | G.ASK),
  held: groups(G.HELD, G.PROP | G.SHARD | HOUSE | G.ASK),
  shard: groups(G.SHARD, LOOSE | HOUSE | G.PLAYER | G.ASK),
  ask: groups(G.ASK, 0xffff),
  playerQuery: groups(G.PLAYER, G.STATIC | G.JOINT | G.PROP),
  playerShove: groups(G.PLAYER, G.JOINT | G.PROP | G.SHARD),
  ghost: groups(G.PLAYER, 0),
};
