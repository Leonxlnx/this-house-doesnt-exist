# How tidy is the house? One number per loose thing

Every loose thing has a number: the untidiness level FROM which on it is there.
The app shows what has a number not above the chosen level. **Standard is 2.** In the settings there is a slider 0 to 5, in the address `?mess=4`.

    0  always there: furniture, lamps, what a behaviour needs, what the room is known for
    1  there in a freshly tidied home: books in the shelf, the soap, a plant, the fruit bowl, plates in the cupboard
    2  a normal, tidy, lived-in day (THE STANDARD): the one book on the sofa table, a folded blanket, a mug by the machine
    3  not cleared away yet: a second mug, today's post, a jacket over the chair, an open magazine
    4  untidy: things on the floor, loose sheets, cables and chargers, several things of a kind on one surface
    5  chaos: everything that was ever placed

Aim at level 2: floors free (shoes on a mat or in the rack may stay), a worktop or table carries one group of 2 to 5 things with air around it, nothing
lies across a way. What lies in closed cupboards and drawers does not disturb anybody: leave it (0), as long as the drawer is not stuffed to the brim.

## The file: spec/tidy/<room>.json (one per room, only its owner writes it)

```json
{
  "note": "why it is like this, for people",
  "things": { "st_mug_2": 4, "sofa/back_cushion_1": 0 },
  "groups": { "st_paper_*": 5, "st_book_*": 1 },
  "rest": 0
}
```

- `things`: by id. A loose part without an id of its own is called `<id of what it hangs in>/<name>` (`sofa/back_cushion_1`). The name of the whole stands for its parts too: `"ls_shoes_theo": 3` counts for `ls_shoes_theo/sneaker_0`.
- `groups`: the beginning of an id with a star. The longest one that fits counts. `things` wins over `groups`.
- `rest`: every loose thing that is not named. Without it 0.
- **No file, or a broken one: everything in that room stays.** So nothing can break while you write.
- Things that are **melted into the room** (no `hs.prop`: cables, crumbs, stains, leaflets, a rug) can go as well, but only when they are named in `things` or by a
  group, never by `rest`. The app cuts their triangles out of the big meshes. The tool lists them under "melted into the room" and says so when something else would lose triangles.
  They were there when the light was calculated: a soft shadow of them stays on the floor until the layout itself is without them. For large things ask the owner of the layout.
- `cords`: `{"lamp_side": 3}`: a table or floor lamp whose cord would run across the open floor. Below that level it stands there without cord and plug (its light works as before).
- `skins`: `{"fridge": {"fridge_smudge": 3}}`: parts of ONE thing that are neither loose nor things of their own, by the name of their material: finger marks on the front of the fridge. Only for thin films: whatever threw a shadow when the light was calculated leaves its dark outline on the thing (tried with the papers of the fridge).
  Below that level the app takes exactly these meshes away. Only for things with nodes of their own (`id` in the layout), not for what is melted into the room; a star at the end is allowed; the tool says `does not exist` when the thing has no such material.
- Heavy things (3 kg and more) have a soft shadow in the light map. Without them the shadow stays until the next light calculation. The tool says "shadow stays".

## The tool

    node cook/tools/tidy.mjs                       all rooms: checks, writes build/tidy.json (the app reads only that), one line per room
    node cook/tools/tidy.mjs --new                 AFTER EVERY ASSEMBLY: the same, only for rooms that were assembled or whose numbers were changed since the last run (1 s a room)
    node cook/tools/tidy.mjs f1_living             the same, with the details of this room (build/tidy.json keeps the other rooms)
    node cook/tools/tidy.mjs f1_living --list      every loose thing: number, id, asset, name, size, where it stands, what carries it
    node cook/tools/tidy.mjs f1_living --list 3    only what is there at level 3
    node cook/tools/tidy.mjs f1_living --plan      build/tidy/f1_living.svg and .png: from above, what is left at level 2 (--level 4: at that level; --was: also what is gone, dashed)
    node cook/tools/tidy.mjs --dry                 only look, write nothing

Nothing hangs in the air: what stands on, lies in, sits on the rim of (a lid on its jar) or leans against a thing that goes, goes with it. The tool raises its number (it prints "goes with").
If the upper thing should stay, give the carrier a lower number instead.
When the tool is wrong and the thing stands by itself (a pillow that only touches the blanket over the bed): put its name into the list `"free": ["pillow"]` beside `rest`.
Melted things that are marks and dirt of a whole room are called `traces_<room>`; they are 4 everywhere but in the mudhall, where they hold the growth marks of the family.
Coordinates in the lists are Blender metres (x east, y north, z up), as in the layouts.

Lines the tool prints that somebody has to read: `new in this assembly, nobody has given it a number` (it is visible: give it a number or be content with `rest`),
`in the air` (it stands on something that spec/moves hides), `does not exist` (harmless: the layout has thrown it out).

The app has the numbers of a room ready in `build/tidy.json` whether or not the room is assembled; when a room was assembled anew the tool has to run once more (it then knows who carries whom).
Between the assembly and the pack step the file holds both: the new numbers and, as `before`, those of the room the app still shows. The app takes the ones whose `v` is the hash of its room file, so the tool may run at any time. Run it once more after the pack step.
Until it has run, the app leaves the melted things of that room alone (cables, marks: the boxes were measured in the old assembly and would cut holes into the new one) and says so in the console.
The strength of dust, prints, scuffs and crumbs (made by the picture itself, not things) follows the same level: `app/src/render/wear.json`, "mess".

After a change: run the tool for your room, then reload the page. `?mess=5` shows everything, `?no=tidy` switches the whole thing off.
