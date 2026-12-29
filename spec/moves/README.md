# Nothing inside another thing, nothing in the air: the finder and the quick cure

Nothing may stand inside another thing or hang in the air.
of `build/scene/<room>`, and a line in `spec/moves/<room>.json` cures them **at once in the app, without a new assembly**.

## Find

    node cook/tools/clash.mjs f1_living                    what is there at untidiness 2, the most visible first; writes build/moves.json for this room too
    node cook/tools/clash.mjs f1_living --all              everything ever placed (untidiness 5), also what is fine, no line left out
    node cook/tools/clash.mjs f1_living --level 3          at another untidiness
    node cook/tools/clash.mjs f1_living --id mug           only findings with "mug" in one of the two names
    node cook/tools/clash.mjs f1_living --show mug,table   build/t/clash/f1_living_mug+table.png: the two from four sides, red where they go through each other
    node cook/tools/clash.mjs f1_living --plan             build/t/clash/f1_living.png: the room from above with every finding
    node cook/tools/clash.mjs f1_living --raw              as it was assembled, without spec/moves
    node cook/tools/clash.mjs f1_living --dry              with spec/moves, but build/moves.json stays as it is (never needed, only to try something)
    node cook/tools/clash.mjs --moves                      only puts all spec/moves/*.json together into build/moves.json (no search, a few seconds)
    node cook/tools/clash.mjs --test                       the made up cases
    node cook/tools/clash.mjs --all                        all rooms in one table, from the last search of each, and which have to be searched again

One room is one process of 5 to 35 seconds of the processor and 160 to 350 MB, the kitchen 350, the rooms outside about 650 MB (the machine is full: one room at a time). The complete
list lies in `build/t/clash/<room>.found.json` (at another untidiness `<room>.level5.found.json`; `--all --level 5` makes the table from those). Places are Blender metres (x east, y north, z up), as in the layouts.

Six lists: **inside each other** (more than 3 mm; a cushion pressed 2 cm into a sofa, a lamp 1 cm into a deep carpet, a stem in the earth, a fruit 5 mm into its bowl
count as right, also two cushions of one sofa that press each other by 4 cm, the contents of a printed carton, what is planted or driven into lawn and beds, shrubs among each other) with the shortest way out for the first of the two; **in the air** (touches nothing at all, or only
what lies on it, or only things that touch nothing themselves; a fixed thing up to 6 mm before its wall counts as hung on it); **held only at the side** (right for a magnet, a hook, tape,
wrong for a mug); **stands badly** (what carries it spans less than a third of its foot, or its middle is not above what carries it; then it says by how many degrees it would tip:
6 degrees = lay it down tilted in the layout, "it falls over" = move it); **parts that touch nothing** (a piece of an asset
that hangs beside it: a matter of the asset, or of the wall it should be fixed to); **let into the house** (fixed things, mostly on purpose: only a look).
"seen 0.64" = free line of sight from 64 % of the places around it. 0.00 = in a closed cupboard, behind something: comes last.
Things of the rooms next door are looked at too; they are called `f1_dining:chair_2`.

## Cure: spec/moves/<room>.json (only the owner of the room writes it)

```json
{
  "note": "why, for people",
  "moves": {
    "shelf_vase_olive": { "by": [0, 0, -0.0141] },
    "ls_mug": { "by": [0.002, 0.0035, 0], "turn": 5 },
    "tray": { "by": [0.02, 0, 0], "alone": true }
  },
  "hide": ["ls_car_sill"]
}
```

- `by`: metres in Blender axes, added to the place it has in the layout. `turn`: degrees about the vertical through its origin, counter-clockwise from above.
- **What stands on it goes along**, and what stands on that, and its parts and colliders. An own entry of such a thing comes on top. `"alone": true`: what stands on it stays.
- The names are the ids of the tool; a loose part is `<id of its asset>/<name>`, exactly as in the lists.
- Loose things: any distance. **Things of 3 kg and more, and fixed ones, have their shadow in the baked light: at most 5 cm** (fixed ones at most 3 degrees); more belongs into the
  layout, the tool says so. Things that are melted into the room (a rug, a sofa) are moved too, with their colliders.
- `hide`: it is not there at any untidiness. For a loose thing that is only to go at the standard untidiness use spec/tidy instead.
- Walls, windows, doors and stairs cannot be moved.

After a change: run the tool for the room, then reload the page. The tool works with the moves already applied: when a finding is gone from the list, it is cured.

**While rooms are being assembled** nobody has to think of anything: the file holds what was made for the assembly on show and for the newest one, the app takes the one that
belongs to the room it loads (`hash` = `v` in build/manifest.json), and whoever runs the tool for any room brings every newly assembled one up to date. The tool never keeps a file of
build/scene open (an assembly cannot put a room there that somebody has open: dining room and study were lost that way on 26 Dec), and says "NOT DONE" when a room changes under its hands.

**The layout wins.** Put the same change into the layout file as soon as build/ASSEMBLY allows it. After the next assembly the thing stands somewhere else than the entry
remembers, so the entry does nothing any more (the app and the tool compare the place, 1 mm) and the tool asks you to take it out. Nothing is ever moved twice.
`?no=moves` switches all of it off in the app.
