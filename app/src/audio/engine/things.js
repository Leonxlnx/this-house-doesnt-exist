// What a loose thing sounds like beyond "a piece of plastic of this size": coins, cartons, full cans, half full bottles, pans, bikes. Physics
// calls every single contact, so nearly all of these are one hit; the few that settle by themselves (plate, lid, bike) say so with `once`.
// First the label of the thing is asked (hs.name, what the person would call it), then its node id and asset path; rows marked `rest` only then.
//   on     names          mat   materials it may have (all when missing)
//   to     sound          with  share of the plain material hit that is heard as well, dB (missing: none)
//   least  the thing has to weigh at least / most: at most, kg
//   add    own sound this much louder or softer than the energy of the hit says, dB      top   never louder than this, dB(A) at 1 m
//   rate   pitch: small brothers of the same thing are higher
//   over   only for hits above this level, dB(A) at 1 m; softer ones are the plain material (a plate that is put down does not dance)
//   once   for so many seconds after it the thing makes only plain hits: the sound holds the whole landing
//   then   what often follows by itself [name, dB against the hit, chance, seconds later]
//   hard   not on carpets, cushions, lawn: nothing rings there
//   hand   sound when it is picked up [name, dB(A) at 1 m]
//   walk   sound while it is carried [name, dB(A) at 1 m, chance per step]
//   step   sound under a shoe [name, dB(A) at 1 m]
//   drag, roll   loops of engine/contacts.js for sliding on a hard floor and for rolling
/** Whole words. _ stands for a joint of any kind, also a blank or nothing (labels: "Cereal box", ids: cereal_box). A plural may follow. */
const W = (s) => new RegExp(`(^|[^a-z])(${s.replace(/_\??/g, '[ _]?')})(s|es)?([^a-z]|$)`);
export const THINGS = [
  // ---- small metal, keys, pills, bricks
  { on: W('coin|quarter|dime|nickel|penny|pennie'), mat: /metal/, most: 0.012, to: 'coin_drop', once: 0.9, then: ['coin_settle', -9, 0.55, 0.16], hard: true, hand: ['coin_drop', 40] },
  { on: W('light_?bulb|bulb'), mat: /glass/, most: 0.12, to: 'bulb_drop', hard: true },
  { on: W('pill|pill_bottle|vitamin|aspirin|ibuprofen|antacid|allergy|pain_?relief|throat_drop|mint'), mat: /plastic|liquid|metal_thin/, least: 0.02, to: 'pill_rattle', with: -3, hand: ['pill_rattle', 46], walk: ['pill_rattle', 36, 0.5] },
  { on: W('key_?ring|keys?|car_?key'), mat: /metal|plastic/, to: 'keys_drop', most: 0.3, hard: true, hand: ['keys_jingle', 50], walk: ['keys_jingle', 40, 0.6] },
  { on: W('bucket_of_brick|box_of_brick|brick_bucket'), to: 'clutter_shift', with: -2, hand: ['clutter_shift', 50], walk: ['clutter_shift', 42, 0.5] },
  { on: /(^|[^a-z])(toy[ _]?brick|building[ _]?brick|bricks?)([^a-z]|$)/, mat: /plastic/, most: 0.12, to: 'brick_drop', hard: true, hand: ['brick_drop', 42], step: ['brick_click', 58] },
  { on: W('bottle_cap|jar_lid|tea_?light|crown_cap|button|(wedding_)?ring|(dog_|spare_)?tag'), mat: /metal/, most: 0.03, to: 'cap_spin', once: 0.7, hard: true },
  // ---- bags, boxes, sacks
  { on: W('chips?_?bag|(potato|tortilla)_chip|crisp|crisps?_?bag|snack_?bag|pretzel|pretzel_twist|popcorn_?bag'), mat: /paper|plastic|foil|fabric|cardboard|metal_thin|food/, to: 'bag_drop', hand: ['bag_rustle', 54], walk: ['bag_rustle', 40, 0.35], step: ['crisps_crunch', 58], most: 0.6 },
  { on: W('flour|sugar|charcoal|dog_?food|potting_?(soil|mix)|sand_?bag|cement|bird_?seed'), mat: /paper|cardboard|plastic|fabric/, least: 0.9, to: 'sack_drop', hand: ['paper_bag', 46] },
  { on: W('coffee_?bean|lentil|popping_?corn|popcorn|frozen_pea|pea|bean_?bag|rice_?bag|rice|dried_bean'), mat: /paper|plastic|food_soft|fabric/, least: 0.02, most: 3, to: 'beans_drop', hand: ['beans_drop', 42] },
  { on: W('box_of_(screw|nail|staple)|screw|nail|staple|picture_hook|washer|fastener|cable_tie|tin_of_bottle_cap'), mat: /cardboard|plastic|metal_thin/, least: 0.03, to: 'screws_rattle', with: -2, hand: ['screws_rattle', 46], walk: ['screws_rattle', 38, 0.4] },
  { on: W('spaghetti|macaroni|pasta|pasta_?box|pasta_shell|rice_?box|rolled_oat'), mat: /cardboard/, least: 0.05, to: 'grain_rattle', with: -1, hand: ['grain_rattle', 44], walk: ['grain_rattle', 35, 0.4] },
  { on: W('cereal|cracker|granola|oatmeal|oat_ring|biscuit|cookie|cookie_?box|kibble|dog_?treat'), mat: /cardboard|paper|plastic/, least: 0.05, to: 'cereal_rattle', with: -2, hand: ['cereal_rattle', 44], walk: ['cereal_rattle', 34, 0.4] },
  { on: W('puzzle|board_?game|half_a_puzzle|domino|crayon'), mat: /cardboard/, least: 0.05, to: 'wood_rattle', with: 0, add: -4, hand: ['wood_rattle', 44], walk: ['wood_rattle', 34, 0.4] },
  { on: W('(bin|trash|garbage|freezer|sandwich)_?bag|parchment|aluminum_foil|cling_film|tissue_?box|tea_bag|battery_pack'), mat: /cardboard/, least: 0.03, to: 'box_drop', with: -4 },
  { on: W('waste_?bin|trash_?can|waste_?basket|recycling_?bin|bucket|laundry_?basket|crate|dish_?pan|sled|food_?box|toy_?tub|gas(oline)?_?can|dustpan|bin_lid|watering_?can|plant_saucer'), mat: /plastic/, least: 0.05, most: 6, to: 'hollow_drop' },
  { on: W('(trash|recycling|garbage|wheelie)_?(bin|cart)'), mat: /plastic/, least: 6, to: 'bin_drop', top: 80 },
  { on: W('(plastic|grocery|shopping|bin|trash|garbage|produce|zip|freezer|sandwich)_?bag|baby_spinach|bin_?liner|bubble_?wrap|roll_of_bin_bag'), mat: /plastic|food_soft/, to: 'plastic_bag', with: -2, hand: ['plastic_bag', 48], walk: ['plastic_bag', 38, 0.4], step: ['plastic_bag', 50], most: 2 },
  { on: W('(paper|lunch|gift|flour|sugar|muffin|takeout)_?bag'), mat: /paper|cardboard/, to: 'paper_bag', hand: ['paper_bag', 48], walk: ['paper_bag', 38, 0.4], step: ['paper_bag', 50] },
  { on: W('storage_?bin|tote_?bin|moving_?box|tool_?box|cooler|jewelry_?box|cleaning_?caddy|caddy|drawer_insert|sewing_?box|pencil_?case|make_?up_bag|tackle_?box|first_?aid_?(kit|box)|piggy_?bank|dishwasher_tabs|patch_kit'), least: 0.04, to: 'clutter_shift', with: -1, add: -4, hand: ['clutter_shift', 48], walk: ['clutter_shift', 40, 0.45] },
  // ---- the kitchen
  { on: W('fork|spoon|teaspoon|tablespoon|(butter|table|dinner|steak|paring|bread|utility|chef|chef.s|cook.s)_?knife|santoku|knife|cutlery|flatware|whisk|tongs|turner|ladle|masher|potato_masher|scoop|ice_cream_scoop|zester|corkscrew|opener|bottle_opener|can_opener|measuring_spoon|measuring_cup|pizza_?wheel|dough_?hook|peeler'), mat: /metal/, to: 'cutlery_drop', most: 0.26, hard: true },
  { on: W('stack_of_.*'), mat: /ceramic|glass/, to: 'dishes_clink', hand: ['dishes_clink', 50], walk: ['dishes_clink', 38, 0.35] },
  { on: W('plate|saucer|pie_dish|platter|side_plate'), mat: /ceramic|glass/, to: 'plate_wobble', over: 54, once: 0.7, hard: true },
  { on: W('bowl|dog_bowl|soap_dish|small_dish'), mat: /ceramic/, least: 0.15, to: 'plate_wobble', rate: 0.82, over: 56, once: 0.7, hard: true },
  { on: W('wine_?glass|champagne|goblet'), mat: /glass/, to: 'wineglass_ting', with: -6, hard: true, once: 0.25, top: 72 },
  { on: W('lid|pot_lid|(mixing|steel|small_steel|small_mixing)_bowl|bowl|cake_?tin|baking_?sheet|small_baking_sheet|sheet_?pan|cookie_sheet|cooling_?rack|muffin_?tin|ring_dish|tray'), mat: /metal/, least: 0.08, most: 1, to: 'lid_wobble', over: 52, once: 1, hard: true, top: 80 },
  { on: W('(sauce|frying|egg|saute|sheet)?_?pan|skillet|cast_iron_skillet|stock_?pot|dutch_?oven|griddle|pot|kettle|wok|roaster'), mat: /metal$/, least: 0.4, to: 'pan_drop', once: 0.5, hard: true, top: 84 },
  { on: W('can_of_.*|tomato|crushed_tomato|chickpea|soup|tomato_soup|black_bean|bean|white_bean|corn|sweet_corn|tuna|tomato_paste|paint_?can|fire_extinguisher|coffee_can'), mat: /metal$/, least: 0.1, to: 'tin_drop', hand: ['tin_drop', 38], roll: 'roll_hard' },
  { on: W('(soda|beer|drink|seltzer|cola|tin)_?can|can_(soda|beer|drink|empty)'), mat: /metal/, to: 'can_drop', most: 0.06 },
  { on: W('can_of_.*|(small_)?paint_can|sparkling_?water|lemonade|root_beer|root_beer_soda|soda|cola|beer'), mat: /metal_thin/, least: 0.06, to: 'tin_drop', rate: 1.2, with: -6, walk: ['slosh', 32, 0.2] },
  { on: W('olive_?oil|vinegar|red_wine_vinegar|balsamic_vinegar|wine|beer|syrup|maple_syrup|soy_sauce|hot_sauce|cough_syrup|vanilla|vanilla_extract|perfume|perfume_bottle|bottle|carafe|water_carafe|coffee_pot|diffuser'), mat: /glass/, least: 0.1, to: 'bottle_drop', hand: ['bottle_drop', 36], walk: ['slosh', 33, 0.25], roll: 'roll_glass' },
  { on: W('spice_?jar|spice|cinnamon|paprika|cumin|oregano|turmeric|thyme|basil|clove|chili_powder|black_pepper|garlic_powder|bay_leave|sea_salt|pepper_shaker'), mat: /glass/, most: 0.2, to: 'jar_drop', rate: 1.35, roll: 'roll_glass' },
  { on: W('jar|jar_of_.*|jam|salsa|mustard|pickle|peanut_?butter|marinara|marinara_sauce|sauce|mayonnaise|honey|dressing|ranch_dressing|leftover|candle|cream|cream_jar'), mat: /glass/, least: 0.1, to: 'jar_drop', hand: ['jar_drop', 36], roll: 'roll_glass' },
  { on: W('milk|gallon_of_milk|carton_of_milk|carton_of_.*|(chicken|vegetable)_broth|steel_bottle|half_and_half|juice|orange_juice|water_?bottle|travel_?mug|root_?beer|lemonade|vinegar|bleach|cleaner|glass_cleaner|motor_?oil|mouth_?wash|dish_?soap|detergent|shampoo|gasoline|bottle_of_.*|.*juice_bottle|.*beer_bottle'), mat: /plastic|cardboard|liquid_full|metal_thin/, least: 0.14, to: 'slosh', with: 0, add: -10, top: 56, once: 0.6, hand: ['slosh', 42], walk: ['slosh', 36, 0.4] },
  { on: W('water_?bottle|soda_?bottle|empty_bottle|squeeze_?bottle|ketchup|mustard'), mat: /plastic/, most: 0.3, least: 0.012, to: 'bottle_plastic', hand: ['bottle_plastic', 40] },
  // ---- gadgets, toys, sport
  { on: W('remote|remote_control|garage_remote|game_?controller|gamepad|controller|calculator|alarm_?clock|kitchen_timer|timer|radio|speaker|hair_?dryer|flash_?light|cassette|old_cassette|earbuds_case|knife_sharpener|cordless_drill|drill|hand_mixer|battery_charger|tape_measure|chalk_line|camera|smoke_alarm|toothbrush|bike_helmet|magnifying_glass|sunglasses|glasses|reading_glasses|yo_?yo|stapler|tape_dispenser|watch|wrist_watch'), mat: /plastic|metal|metal_thin|rubber/, to: 'gadget_drop', with: -3 },
  { on: W('toy_car|race_car|excavator|toy_excavator|(dump|fire|garbage|toy|pick_?up)_?truck|train_engine|train_wagon|wagon|toy_submarine'), least: 0.01, most: 0.9, to: 'toy_drop', hand: ['toy_drop', 40] },
  { on: W('xylophone|glockenspiel'), to: 'xylo_drop', once: 0.5, with: -6, hand: ['xylo_drop', 44], top: 76 },
  { on: W('bead|bead_garland|garland|wooden_link|necklace'), mat: /wood|plastic|glass/, least: 0.02, to: 'beads_drop', once: 0.5, hand: ['beads_drop', 46], walk: ['beads_drop', 34, 0.3] },
  { on: W('basket_?ball|soccer_?ball|football|volley_?ball|kick_?ball'), mat: /rubber|leather|plastic/, least: 0.2, to: 'ball_bounce', roll: 'roll_ball' },
  { on: W('tennis_?ball|dog_ball'), to: 'tennis_bounce', roll: 'roll_ball' },
  { on: W('base_?ball|soft_?ball|bouncy_?ball|golf_?ball|croquet_?ball|ball|rubber_band_ball'), mat: /rubber|leather|plastic|wood/, most: 0.4, to: 'ball_hard' },
  // ---- garage, garden, furniture
  { on: W('.*wrench|.*plier|.*hammer|mallet|chisel|.*mm_chisel|.*saw|hacksaw|.*clamp|tin_snip|snip|file|flat_file|rasp|paint_scraper|scraper|putty_knife|combination_square|pry_?bar|flat_pry_bar|staple_gun|caulking_gun|hand_plane|trowel|garden_trowel|hand_fork|spirit_level|hex_key_set|pruner|shears|padlock|carabiner|scissors'), mat: /metal/, least: 0.03, most: 2, to: 'tool_drop', hard: true, top: 80 },
  { on: W('.*bike|bicycle|scooter'), mat: /metal/, least: 5, to: 'bike_drop', once: 1.4, top: 82 },
  { on: W('step_?ladder|ladder|step_stool'), mat: /metal/, least: 3, to: 'ladder_drop', once: 0.8, top: 82, drag: 'slide_metal' },
  { on: W('broom|.*rake|.*shovel|mop|hoe|skis|kid.s_skis|ski_pole|.*racket|bat|pool_cue|yard_?stick'), least: 0.2, most: 7, to: 'pole_drop', with: -4, top: 78 },
  { on: W('extension_cord.*|power_?strip|jumper_?cable|cable|charger|phone_charger|charging_cable|headphone|earbud|leash|dog_leash|jump_?rope|rope_toy'), mat: /rubber|plastic|fabric|leather/, to: 'cord_drop' },
  { on: W('photo|picture|(photo|picture)_?frame|framed_.*|mirror|hand_mirror'), mat: /wood|metal|glass/, least: 0.1, most: 4, to: 'frame_drop', top: 78 },
  { on: W('hanger|coat_?hanger'), mat: /wood|metal|plastic/, most: 0.3, to: 'hanger_tick', with: -4, hand: ['hanger_tick', 48] },
  { on: W('basket|wicker_.*|bread_basket|picnic_basket'), mat: /fabric|wood/, least: 0.2, to: 'wicker_creak', with: -2, hand: ['wicker_creak', 44], walk: ['wicker_creak', 32, 0.3] },
  { on: W('umbrella'), mat: /fabric|plastic|metal/, least: 0.15, most: 1, to: 'umbrella_drop' },
  { on: W('.*chair|.*stool|bench|side_?table|coffee_?table|luggage_?rack|high_?chair|night_?stand'), mat: /wood|metal$/, least: 1.5, drag: 'drag_chair' },
  // ---- shoes, paper, cloth
  { on: W('shoe|sneaker|running_shoe|boot|ski_boot|sandal|slipper|clog|cleat|flip_?flop|loafer|trainer'), mat: /rubber|leather|fabric|foam|plastic|wood/, to: 'shoe_drop' },
  { on: W('.*tape|roll_of_tape|empty_roll'), mat: /cardboard|plastic|paper/ },                                                  // a roll of tape is not a sheet of paper: plain
  { on: W('magazine|newspaper|catalog|catalogue|seed_catalog|comic|booklet|brochure|.*issue|calendar|manual|user_manual'), mat: /paper|cardboard/, to: 'paper_drop', with: -3, hand: ['paper_rustle', 42], walk: ['paper_rustle', 30, 0.25], step: ['step_paper', 50] },
  { on: W('book|novel|cookbook|notebook|atlas|dictionary|album|binder|planner|diary|journal|notepad'), mat: /paper|cardboard|leather|fabric/, least: 0.06, to: 'book_drop', hand: ['paper_slide', 34] },
  { on: W('paper_?towel|toilet_paper|kitchen_roll|paper_napkins'), mat: /paper/, least: 0.08, to: 'soft_drop', with: -6 },              // a whole roll
  { on: W('letter|envelope|mail|receipt|note|card|sheet|photo|drawing|flyer|postcard|bill|ticket|sticky|paper|list|form|permit|sticker|poster|menu|seed_packet|homework|plan|invitation|stamp'), mat: /paper|cardboard/, most: 0.09, to: 'paper_drop', hand: ['paper_slide', 36], step: ['step_paper', 47] },
  { on: W('tissue|napkin|coffee_filter'), mat: /paper/, to: 'paper_drop', add: -4, most: 0.2, hand: ['paper_rustle', 36], step: ['step_paper', 40] },
  { on: W('box|carton|parcel|package|case|game|tunnel|playing_cards'), mat: /cardboard/, least: 0.03, to: 'box_drop', with: -4, step: ['box_dent', 58] },
  { on: W('blanket|throw|.*jacket|coat|tablecloth|beach_towel|cardigan|sweatshirt'), mat: /fabric/, least: 0.3, to: 'soft_drop', hand: ['cloth_flap', 42] },
  { on: W('pillow|cushion|.*towel|blanket|throw|plush|teddy|bear|jacket|coat|sweater|hoodie|shirt|jeans|trouser|sock|backpack|bag|napkin|cloth|mitt|hat|cap|glove|cardigan|sweatshirt|blazer|skirt|shorts|pajama_top|apron|rag|yarn|knitting|tablecloth|placemat'), mat: /fabric|foam|leather/, least: 0.015, to: 'soft_drop', hand: ['cloth', 38] },
  // ---- what is left, by material: a sheet, a block of sheets, a piece of cloth
  { rest: true, on: /./, mat: /^paper$/, most: 0.12, to: 'paper_drop', with: -3, step: ['step_paper', 44] },
  { rest: true, on: /./, mat: /^paper$/, least: 0.12, most: 0.9, to: 'book_drop', add: -3 },
  { rest: true, on: /./, mat: /^cardboard$/, least: 0.03, to: 'box_drop', with: -4 },
  { rest: true, on: /./, mat: /^(fabric|foam)$/, least: 0.015, to: 'soft_drop', hand: ['cloth', 36] },
];
const SOFT = /fabric|foam|food_soft/, cache = new WeakMap(), low = (s) => String(s ?? '').toLowerCase().replace(/[-./#]/g, '_');
/** Node id, node name and asset path, in lower case. Goes up only until the asset the node belongs to: a cup in a cupboard is not a cupboard. */
const names = (r) => { let s = ''; for (let n = r.node, i = 0; n && i < 3; n = n.parent, i++) { const u = n.userData ?? {}; if (u.room) break; s += ` ${u.asset ?? ''} ${u.id ?? ''} ${n.name ?? ''}`; if (u.asset) break; } return low(s); };
const fits = (x, s, r, kg) => x.on.test(s) && (!x.mat || x.mat.test(r.mat ?? '')) && kg >= (x.least ?? 0) && kg <= (x.most ?? 1e3);
/** The row for a thing, or null. rec: record of physics. */
export function thingOf(rec) {
  if (!rec || typeof rec !== 'object') return null; let t = cache.get(rec); if (t !== undefined) return t; t = null;
  if (rec.kind === 'shard') t = rec.mat === 'glass' && (rec.radius ?? 0) > 0.012 && (rec.radius ?? 0) < 0.2 ? { to: 'glass_piece', hard: true } : null;
  else if (rec.kind === undefined || rec.kind === 'prop') { const kg = rec.mass ?? 0.2, label = low(rec.hs?.name), s = names(rec); t = (label && THINGS.find((x) => !x.rest && fits(x, label, rec, kg))) || THINGS.find((x) => fits(x, `${label} ${s}`, rec, kg)) || null; }
  cache.set(rec, t); return t;
}
/** Sound of a hit between two records: the row of the one that has its own, or null. A coin on a carpet does not ring: things keep their own sound on soft ground only when they are soft or full of something. */
export function landingOf(ra, rb, matA, matB) { for (const [r, other] of [[ra, matB], [rb, matA]]) { const t = thingOf(r); if (t?.to && !(t.hard && SOFT.test(other))) return t; } return null; }
