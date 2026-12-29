// Physics materials (CONTRACT section 3, `mat`). SI units.
//   friction, restitution   per material; combined per pair by `rule` (friction: average). Sliding friction of worn household surfaces, both sides taken together:
//                           ceramic on quartz 0.38, chair on oak 0.41, book on book 0.40, mug on oak 0.40, anything on a rug 0.5
//   density                 fallback when a prop has no `mass`, kg/m3 (solid)
//   hard                    0..1, how hard a hit on this surface is for something brittle, and how much a hit WITH it leaves on a wall
//   strength                impact speed in m/s on stone that breaks a breakable thing of this material
//   give                    0..1, how much of the bounce of a rubber ball this surface swallows (share of the speed)
//   roll                    rolling resistance of the surface: a ball at 1 m/s runs 7 m on oak, 1.2 m on a rug, 0.5 m on grass
export const MATERIALS = {
  wood:        { friction: 0.41, restitution: 0.32, density: 650,  hard: 0.60, strength: 14,  give: 0,    roll: 0.004, rule: 'average' },
  metal:       { friction: 0.37, restitution: 0.28, density: 7800, hard: 1.00, strength: 99,  give: 0,    roll: 0.003, rule: 'average' },
  metal_thin:  { friction: 0.35, restitution: 0.30, density: 2700, hard: 0.85, strength: 99,  give: 0.05, roll: 0.004, rule: 'average' },
  glass:       { friction: 0.32, restitution: 0.30, density: 2500, hard: 0.95, strength: 2.9, give: 0,    roll: 0.003, rule: 'average' },
  ceramic:     { friction: 0.38, restitution: 0.24, density: 2300, hard: 1.00, strength: 3.2, give: 0,    roll: 0.004, rule: 'average' },
  plastic:     { friction: 0.36, restitution: 0.38, density: 950,  hard: 0.50, strength: 18,  give: 0,    roll: 0.005, rule: 'average' },
  rubber:      { friction: 0.90, restitution: 0.80, density: 1100, hard: 0.22, strength: 99,  give: 0,    roll: 0.012, rule: 'max' },
  fabric:      { friction: 0.58, restitution: 0.03, density: 250,  hard: 0.07, strength: 99,  give: 0.20, roll: 0.045, rule: 'min' },
  paper:       { friction: 0.40, restitution: 0.06, density: 700,  hard: 0.15, strength: 99,  give: 0.25, roll: 0.010, rule: 'min' },
  cardboard:   { friction: 0.42, restitution: 0.12, density: 180,  hard: 0.25, strength: 99,  give: 0.2,  roll: 0.010, rule: 'average' },
  stone:       { friction: 0.38, restitution: 0.26, density: 2650, hard: 1.00, strength: 12,  give: 0,    roll: 0.004, rule: 'average' },
  food_soft:   { friction: 0.62, restitution: 0.05, density: 900,  hard: 0.08, strength: 99,  give: 0.45, roll: 0.100, rule: 'min' },
  food_hard:   { friction: 0.46, restitution: 0.30, density: 850,  hard: 0.45, strength: 99,  give: 0.1,  roll: 0.015, rule: 'average' },
  leather:     { friction: 0.55, restitution: 0.06, density: 860,  hard: 0.12, strength: 99,  give: 0.45, roll: 0.050, rule: 'min' },
  foam:        { friction: 0.68, restitution: 0.08, density: 60,   hard: 0.04, strength: 99,  give: 0.55, roll: 0.110, rule: 'min' },
  liquid_full: { friction: 0.36, restitution: 0.12, density: 1000, hard: 0.60, strength: 5.0, give: 0,    roll: 0.006, rule: 'average' },
};

const FALLBACK = MATERIALS.wood;

/** Material row by name; unknown names behave like wood. */
export const material = (name) => MATERIALS[name] ?? FALLBACK;
/** Rolling resistance of a surface. */
export const rollOf = (name) => material(name).roll;

/** Sets friction, restitution and combine rules on a Rapier collider descriptor. `hs` may override both numbers. */
export function applyMaterial(RAPIER, desc, name, hs) {
  const m = material(name), C = RAPIER.CoefficientCombineRule;
  const own = typeof hs?.restitution === 'number';          // an explicit value is meant literally: it wins against the other surface
  desc.setFriction(hs?.friction ?? m.friction).setFrictionCombineRule(C.Average);
  desc.setRestitution(own ? hs.restitution : m.restitution);
  desc.setRestitutionCombineRule(own || m.rule === 'max' ? C.Max : m.rule === 'min' ? C.Min : C.Average);
  return desc;
}

/** True when a bouncy thing lands on something that swallows the bounce. Rapier's Max rule would ignore the soft side. */
export const swallowsBounce = (a, b) => (material(a).rule === 'max' && material(b).rule === 'min') || (material(a).rule === 'min' && material(b).rule === 'max');
/** Share of the rebound speed that is lost then: a tennis ball keeps 80 % on a rug over oak and less than half on a sofa. */
export const bounceLoss = (a, b) => Math.max(material(a).give, material(b).give);
