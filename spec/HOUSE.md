# The house: plan and style (single source of truth, with `spec/house.json`)

Units: metres. Blender axes: X east, Y north, Z up. Front of the house (street) faces SOUTH, that is -Y.
three.js conversion: (x, y, z)three = (x, z, -y)blender. So in three.js the street is at +Z.
z = 0 is the finished floor of the ground floor.

Wall lines are CENTRE LINES. Exterior walls 0.20 thick, interior walls 0.12 thick (so an exterior wall on x=0 has its inner face at x=0.10; an interior wall on y=4.8 has faces at 4.74 and 4.86).

Sun (main preset "afternoon", summer about 4 pm): compass azimuth 245 deg, altitude 38 deg. Direction TO the sun in Blender = (-0.714, -0.333, 0.616). It rakes the front facade and pours through all west windows (kitchen sink window, study, primary bath, primary bedroom, loft gable).

## Levels
| Level | floor z | ceiling z | note |
|---|---|---|---|
| Garage slab | -0.40 | 2.75 | |
| F1 | 0.00 | 3.05 | 10 ft ceilings |
| F2 | 3.40 | 6.14 | 9 ft ceilings |
| F3 loft | 6.49 | flat part 9.09 | under the roof, knee walls at y=2.0 and y=9.8 |

Grade at the house z=-0.45, porch deck z=-0.02, back patio z=-0.15, back lawn z=-0.30, sidewalk z=-0.75, street about z=-0.88.

## F1 rooms (wall centre lines)
| id | x | y | notes |
|---|---|---|---|
| f1_study | 0 to 4.6 | 0 to 4.8 | music and reading room: upright piano (playable), bookshelves, armchair, record player |
| f1_foyer | 4.6 to 9.4 | 0 to 4.8 | hall part x 4.6-7.0 is double height (void above); stair in x 7.0-9.4 |
| f1_kitchen | 0 to 5.8 | 4.8 to 11.8 | the star |
| f1_dining | 5.8 to 9.6 | 4.8 to 11.8 | open to kitchen and living |
| f1_living | 9.6 to 16 | 4.8 to 11.8 | fireplace + TV on the east wall |
| f1_mudhall | 9.4 to 16 | 2.6 to 4.8 | bench, coats, key hooks, door to garage |
| f1_powder | 9.4 to 11.6 | 0 to 2.6 | |
| f1_laundry | 11.6 to 16 | 0 to 2.6 | washer, dryer, sink |
| garage | 16 to 23 | 1.2 to 8.4 | two-car, one car inside, workbench |

Kitchen, dining and living are ONE open space (no walls between them), 15.8 x 6.9 m.

### Stairs
U-stair in x 7.0-9.4. Lower flight x 7.0-8.15: 10 risers (0.179) starting at y=4.40 going south, 9 treads of 0.267, reaching the landing (z=1.789, y 0.90-2.00, full width x 7.0-9.4). Upper flight x 8.25-9.4: 9 risers going north from y=2.00, 8 treads, arriving on F2 (z=3.40) at y=4.136.
F2 to F3: same footprint, 17 risers of 0.1818: lower flight 9 risers from y=4.40 south, landing z=5.036, upper flight 8 risers north from y=2.00 arriving on F3 at y=3.87.
Oak treads, white risers, white square balusters, oak handrail, square newels.

### Kitchen layout (interior x 0.10-5.8, y 4.86-11.70)
- West run (counter along x=0.10, depth 0.64, y 6.50 to 11.70): sink centred on y=8.00 under the window, dishwasher just south of it (y 6.95-7.55), drawers, trash pull-out north of the sink.
- North run (counter along y=11.70, depth 0.64, x 0.10 to 4.60): 36 inch gas range centred on x=2.90, plaster hood above, upper cabinets or oak shelves either side.
- South tall run (along y=4.86, depth 0.66, x 0.10 to 4.40): pull-out pantry 0.10-0.90, wall oven + microwave tower 0.90-1.70, French-door fridge 1.70-2.65, double pantry cupboard 2.65-3.60, coffee/toaster nook with counter 3.60-4.40.
- Island centre (2.60, 8.45), 1.30 (x) by 2.90 (y), height 0.92, four stools on the east side, three pendants above.

### Dining: table centre (7.70, 8.60) for 6-8, pendant/linear light, sliding doors to the patio.
### Living: fireplace centre (15.9, 7.60) with built-ins either side, TV above the mantel, sofa facing east, two armchairs, coffee table, rug, piano is in the study.

## F2 rooms
| id | x | y | notes |
|---|---|---|---|
| f2_hall | 4.6 to 16 | 4.8 to 6.4 | railing at y=4.65 over the foyer void x 4.7-7.0 |
| f2_void | 4.6 to 7.0 | 0 to 4.6 | open to the foyer below, chandelier |
| f2_primary | 0 to 5.6 | 6.4 to 11.8 | king bed |
| f2_primary_bath | 0 to 4.6 | 3.2 to 6.4 | freestanding tub under the west window, walk-in shower, double vanity |
| f2_closet | 0 to 4.6 | 0 to 3.2 | walk-in closet |
| f2_hallbath | 5.6 to 8.4 | 6.4 to 11.8 | tub/shower combo with curtain |
| f2_kid | 8.4 to 12.2 | 6.4 to 11.8 | child's room, toys, train set, bunk or twin bed |
| f2_guest | 12.2 to 16 | 6.4 to 11.8 | queen bed |
| f2_office | 9.4 to 16 | 0 to 4.8 | desk with working computer, gym corner |

## F3
| f3_loft | 0 to 13.0 | knee walls y=2.0 to 9.8 | game room: pool table, projector + screen, arcade cabinet, bar fridge, sofa |
Ceiling underside follows the roof: z = 6.05 + 0.8333*y (south half), mirrored about y=5.9, flat at z=9.09.

## Openings: see `spec/house.json` (exact numbers). Windows: black aluminium-clad exterior, white painted interior, double-hung unless noted, with working sashes. Interior doors: white 2-panel shaker, 2.10 high, brass-black lever handles, 3 hinges, working latch.

## Roof and exterior
Main gable roof: ridge along X at y=5.9, z=11.2, pitch 10:12, eave plate z=6.30, 0.45 overhang; charcoal architectural shingles. Front cross-gable over x -0.3 to 4.9 (ridge along Y at x=2.3, pitch 12:12). Porch x 4.6-16, y -2.4 to 0, black standing-seam shed roof, white square columns at x=4.8, 8.4, 12.0, 15.8. Garage: own lower gable roof, ridge along X at y=4.8, plate z=2.95. Loft west gable has a triple window. One front dormer centred x=12.2, two rear skylights.
Cladding: white board-and-batten on the cross-gable bay, white lap siding elsewhere, thin ledgestone skirt under the porch, natural oak front door. Modern American farmhouse, restrained, premium, not a caricature.

## Site
Lot x -6 to 29. Sidewalk y -12.6 to -11.1. Planting strip y -14.6 to -12.6 with street trees. Curb y=-14.7. Asphalt street y -23.5 to -14.7 running E-W with a gentle curve far away. Mirrored sidewalk and lots across the street. Driveway x 16.8-22.4 from the garage to the street (light concrete, control joints). Front walk x 5.0-6.6 from the porch steps to the sidewalk. Back yard to y=26, white/cedar fence, patio x 5-15, y 11.9-16.5 with grill, dining set, fire pit; trampoline or swing.
Neighbours: varied houses either side and across the street, mature trees, parked cars, mailboxes, hydrant, street lamps, trash bins. Clean suburb, summer afternoon.

## Style
Warm modern American. White oak wide-plank floors (satin), warm-white walls, white trim, shaker cabinets (perimeter warm white, island deep muted green), white quartz with soft grey veining, handmade-look white tile backsplash, aged brass + black hardware, linen, wool, leather, ceramics, real plants, books. No beige soup: white, oak, green, black accents, some blue and rust in textiles. Lived in but tidy: mail on the counter, a jacket on a hook, shoes, a half-full fruit bowl, a dish towel, kids' drawings on the fridge.

## Changes after the first version (these win over the text above)
- 02:20 `win_stair` is now sill 3.70, head 4.65: the porch roof meets the south wall at z 3.45 (flashing to 3.55), porch ceiling at z 2.90. The window sits above the porch roof and below the upper stair landing.
- 02:20 Garage roof pitch 4:12, ridge z 4.15 (so `win_hall_e` stays clear). Main eave soffits are raked, because the F2 window heads (5.75) are above a flat soffit.
- 02:20 Fireplace vent cap: east wall, y 9.35, z 2.95 (the garage is behind the wall at y 7.6).
- 02:20 Dormer `dormer_front`: the interior shell cuts the F3 knee wall down to z 7.35 for x 11.2 to 13.0 and the loft ceiling from y 2.0 to about 3.08, and owns the drywall inside the dormer and inside both skylight wells. The exterior shell owns the dormer window, both skylight units with their glass, and the outside.
