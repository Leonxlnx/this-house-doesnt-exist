// Which small thing gets which use, by its name (hs.name) and mass, so that no finished asset has to be built again. Not a behaviour of its own: interact/registry.js asks
//   defs.get('use_table').of(node, hs)
// for every node with metadata and starts these names first, then the ones the asset names itself. A name that is in both lists runs once, at the place it has here.
// An asset says no with "uses": false, or lists its own with "uses": ["use_wipe"].
const list = (b) => (b ? [].concat(b) : []);
/** [name, behaviours, condition]. The first line that fits counts. */
const TABLE = [
  // paper to read
  [/^(book|cookbook|hardcover|picture book|comic|manual|magazine|newspaper|courier|paperback|novel|notebook|composition book|journal|legal pad|catalog|catalogue|sketchbook|diary)$/, ['use_target', 'use_book'], (h, own) => !own.includes('book')],
  [/^(letter|envelope|bill|mail|bank letter|gas bill|electric bill)$/, ['use_target', 'use_envelope'], (h, own) => !own.includes('use_paper')], [/^(card|greeting card|birthday card|invitation)$/, ['use_target', 'use_envelope'], (h, own) => !own.includes('use_card') && (h.mass ?? 0) > 0.012],
  [/^(small parcel|padded envelope)$/, ['use_target', 'use_envelope']],
  [/^paper (air)?plane$/, ['use_target', 'use_plane']],
  [/^(drawing|kids drawing|flyer|recipe|recipe card|worksheet|homework|permission slip|school notice|shopping list|note|receipt|list|takeout menu|sheet of paper|sheet|seed packet)$/, ['use_target', 'use_paper'], (h, own) => !own.some((b) => /^(use_|gadget)/.test(b))], [/^(business card|postcard|coffee card)$/, ['use_target'], (h, own) => !own.length], [/^(parcel|parcel box|cardboard box|carton|pizza box|board game|puzzle box|poster)$/, ['use_target']],
  // desk
  [/^(pen|gel pen|ball ?point pen|felt pen|marker|highlighter|pencil|carpenter pencil|colou?red pencil|crayon|chalk|correction tape|glue stick)$/, ['use_write'], (h, own) => !own.length], [/^(rubber band|hair tie|elastic band)$/, ['use_band']], [/^(push ?pin|thumb ?tack|drawing pin)$/, ['use_pin']], [/^(paper ?clip|binder clip|bulldog clip|clothes ?(peg|pin))$/, ['use_clip']], [/^(pencil )?sharpener$/, ['use_sharpener']], [/^(utility knife|box cutter|craft knife|hobby knife)$/, ['use_knife']], [/^wallet$/, ['use_wallet']], [/^(sticky notes|note ?pad|scratch pad|memo block)$/, ['use_notepad'], (h, own) => !own.length],
  [/(tape dispenser|masking tape|painter'?s? tape|duct tape|packing tape|electrical tape|paper tape|washi tape)$|^(clear )?tape$/, ['use_tape']], [/^stapler$/, ['use_stapler']], [/^scissors$/, ['use_scissors']], [/^eraser$/, ['use_eraser']],
  [/^(quarter|dime|nickel|penny|coin)$/, ['use_coin']], [/^(phone|cell phone|smartphone)$/, ['use_phone']], [/^(remote|tv remote|remote control|old remote control|old remote)$/, ['use_battery']],
  // bags, bottles
  [/^(backpack|school bag|tote bag|tote|gym bag|diaper bag|handbag|shopping bag|grocery bag|canvas bag|beach bag|lunch bag)$/, ['use_bag']], [/^(water bottle|steel bottle|travel mug|pill bottle|vitamin bottle|vitamins|medicine bottle|jar of (screws|nails)|spice jar)$/, ['use_screwcap'], (h, own) => !own.includes('pour')],
  [/^(jar( of .+)?|peanut butter|.*\bjam|honey|mayonnaise|pickles|marinara sauce|salsa|cookie jar|shampoo|conditioner|lotion|mouthwash|nail polish|hand cream|toothpaste|glue|sunscreen)$/, ['use_screwcap'], (h, own) => !own.length && h.mat !== 'metal'],
  // personal
  [/^umbrella$/, ['use_umbrella']], [/^(house|car|shed|spare|kid'?s|kids) keys?$|^(key|keys|key ring|bunch of keys)$/, ['use_keys']], [/^(reading glasses|sunglasses|glasses)$/, ['use_glasses'], (h) => h.mat !== 'glass'], [/^headphones$/, ['use_headphones']],
  // paper and cloth
  [/^(tissue box|box of tissues)$/, ['use_tissue']], [/^(tissue|used tissue|paper napkin|napkin)$/, ['use_wipe']], [/^(toilet paper|toilet roll|paper towels?|kitchen paper|paper towel roll|kitchen roll)$/, ['use_roll'], (h, own) => !own.includes('paper_towel')],
  [/^(sponge|kitchen sponge|microfibre cloth|microfiber cloth|dust cloth|rag|old rag|dish towel|dish cloth|kitchen towel|washcloth|hand towel)$/, ['use_wipe']],
  [/^lint (roller|brush)$/, ['use_lint']], [/^(roll of )?bubble wrap$/, ['use_bubbles']],
  // toys
  [/^train engine$/, ['train'], (h, own) => !own.length],
  [/^(toy|race|model) car$|^(toy|garbage|fire|dump|pick ?up) truck$/, ['use_pullback'], (h, own) => !own.length && (h.mass ?? 0) < 0.4],
  [/^(chew bone|squeaky toy|squeak toy|rubber duck|squeaky ball|dog toy)$/, ['use_squeak']], [/^(tennis ball|dog ball)$/, []], [/^dic?e$/, ['use_die']], [/^(playing cards|deck of cards)$/, ['use_target', 'use_deck']], [/^(tea light|tealight|jar candle|candle|taper candle)$/, ['use_blow'], (h, own) => own.includes('candle')],
  // outside
  [/^wind chimes?$/, ['use_chime']], [/^bubble wand$/, ['use_soap']], [/^bubble bottle$/, ['use_target']],
  // light and power
  [/lamp$/, ['use_socket'], (h, own) => own.includes('lamp')], [/^extension cord( reel)?$/, ['use_cord']],
  // tools
  [/^(hammer|claw hammer|rubber mallet|mallet|meat mallet)$/, ['use_hammer']], [/screwdriver$/, ['use_screwdriver']], [/^tape measure$/, ['use_measure']], [/^(spirit level|torpedo level|level)$/, ['use_level']], [/^(nail|screw|wood screw|drywall screw|picture hook)$/, ['use_nail'], (h) => (h.mass ?? 1) < 0.02], [/^(box of screws|box of nails|picture hooks)$/, ['use_nail']],
  [/^(photo|picture|framed photo|framed print|wall art|canvas print|painting|small painting)$/, ['use_picture'], (h) => !!h.hang], [/^watering can$/, ['use_watering']],
];
/** A closed jar of screws has a lid (use_screwcap), and gives one only when it is off; so both, the lid first. */
const BOTH = /^jar of (screws|nails)$/;
/** Whatever else it can do: one hears what is loose in it. */
const LOUD = /^(honey oat rings|.*(cereal|granola|crackers|puzzle box|puzzle)|jar of (rice|beans|lentils|oats|coffee|pasta|screws|nails)|spaghetti|seed packet|bird seed|board game|box of (staples|screws|nails|bricks)|basket of clothes pegs|cable ties|battery pack|matches|piggy bank|dog (food|treats)|mints)$/;
export default {
  name: 'use_table',
  /** Names of behaviours for a node, in the order they are asked. */
  of(node, hs) {
    if (!hs || hs.uses === false || !hs.name || !hs.prop) return []; if (hs.uses) return list(hs.uses); const name = String(hs.name).toLowerCase().trim(), l = this.main(hs, name); if (LOUD.test(name)) l.push('use_rattle'); return l;
  },
  main(hs, name) {
    const own = list(hs.behavior); if (own.length && own.every((b) => /^use_(target|paper|sticky|card|deck|die|brick|match|matchbox|lighter|write|notepad|pen)$/.test(b)) && /^(playing card|sticky note|match|matches|lighter|pen|pencil|sheet|receipt)$/.test(name)) return [];
    for (const [re, uses, when] of TABLE) if (re.test(name)) { if (when && !when(hs, own)) return []; return BOTH.test(name) ? [...uses, 'use_nail'] : [...uses]; } return [];
  },
  /** All names this list can give, for the test. */
  get names() { return [...new Set(TABLE.flatMap(([, u]) => u).concat('use_nail', 'use_rattle'))]; },
};
