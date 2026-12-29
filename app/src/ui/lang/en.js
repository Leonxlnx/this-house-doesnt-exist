// English: the reference. Every other language has the same keys. Plain words, sentence case, no full stop on short lines.
export default {
  id: 'en', name: 'English', house: null,
  text: {
    // names of keys and buttons
    'k.click': 'Click', 'k.hold': 'Hold', 'k.right': 'Right click', 'k.rightHold': 'Hold right', 'k.wheel': 'Wheel', 'k.rightWheel': 'Hold right, wheel', 'k.mouse': 'Mouse', 'k.space': 'Space', 'k.shift': 'Shift', 'k.tab': 'Tab', 'k.esc': 'Esc', 'k.enter': 'Enter',
    'k.tap': 'Tap', 'k.press': 'Press and hold', 'k.dragLeft': 'Left thumb', 'k.dragRight': 'Right thumb', 'k.dragFar': 'Left thumb far out', 'k.long': 'Keep its button pressed', 'k.leftStick': 'Left stick', 'k.rightStick': 'Right stick', 'k.dpadUpDown': 'D-pad up, down', 'k.dpadLeft': 'D-pad left', 'k.dpadRight': 'D-pad right',
    'k.cross': 'Cross', 'k.circle': 'Circle', 'k.square': 'Square', 'k.triangle': 'Triangle',

    // before walking in, and when the mouse is free
    'start.in': 'Click to walk in', 'start.in.touch': 'Tap to walk in', 'start.in.pad': 'Press {key} to walk in', 'start.on': 'Click to go on', 'start.on.touch': 'Tap to go on', 'start.on.pad': 'Press {key} to go on', 'start.menu': 'Menu',
    'start.again': 'Click once more', 'start.nolock': 'This browser does not let the page hold the mouse',

    // the first minute
    'first.look': 'Look around', 'first.walk': 'Walk', 'first.take': 'Use or take what is in front of you', 'first.more': 'Hold to see all you can do', 'first.help': 'Help',

    // what can be done
    'do.put': 'Put it here', 'do.drop': 'Let go', 'do.throw': 'Throw it', 'do.throwFar': 'Throw it farther', 'do.wheel': 'Nearer or farther', 'do.turn': 'Turn it', 'do.close': 'Look closely', 'do.pull': 'Pull it yourself', 'do.turnHand': 'Turn it by hand', 'do.turnBit': 'Turn it bit by bit',
    'do.keepDown': 'Keep it down', 'do.chair': 'Move it', 'do.oneKey': 'Press one key', 'do.jump': 'Jump, climb', 'do.crouch': 'Crouch', 'do.up': 'Get up', 'do.lie': 'Lie down', 'do.forward': 'Lean forward', 'do.lean': 'Lean to the side', 'do.fast': 'Walk faster', 'do.lightOn': 'Flashlight on', 'do.lightOff': 'Flashlight off',
    'do.floor': 'Sit down here', 'do.photo': 'Take a photo', 'do.more': 'More', 'do.less': 'Less', 'do.climb': 'Climb up', 'do.near': 'Nearer', 'do.away': 'Farther away', 'do.leanLeft': 'Lean left', 'do.leanRight': 'Lean right',

    // notes
    'play.notes': 'Click the keys, or play with {a} to {l}. {z} and {x} change the octave, Esc ends it', 'play.keys': 'Click the keys or type. Esc ends it',

    // menu
    'menu.title': 'Menu', 'menu.photo': 'Take a photo', 'menu.settings': 'Settings', 'menu.help': 'Help', 'menu.door': 'Back to the front door', 'menu.back': 'Put everything back', 'menu.go': 'Go on', 'menu.in': 'Walk in',
    'sheet.done': 'Done', 'sheet.back': 'Back',
    'time.title': 'Time of day', 'time.morning': 'Morning', 'time.afternoon': 'Afternoon', 'time.evening': 'Evening', 'time.night': 'Night',

    // put everything back
    'back.title': 'Put everything back?', 'back.what': 'Every thing goes back to its place, what broke is whole again, and doors and lamps are as they were when you first came in.', 'back.keep': 'Your settings stay. The house loads again, that takes a moment.',
    'back.none': 'So far you have moved nothing.', 'back.one': 'So far you have moved one thing.', 'back.many': 'So far you have moved {n} things.', 'back.broken': 'Something is broken.', 'back.yes': 'Put everything back', 'back.no': 'Leave it as it is',

    // settings
    'set.title': 'Settings', 'set.picture': 'Picture', 'set.hands': 'Mouse, keys and view', 'set.reading': 'Sound and text',
    'set.quality': 'Picture quality', 'set.quality.hint': 'Lower runs smoother on a small computer', 'quality.low': 'Low', 'quality.medium': 'Medium', 'quality.best': 'Best', 'quality.still': 'Photo',
    'set.handheld': 'Hand-held camera', 'set.handheld.hint': 'The picture moves a little with your steps', 'handheld.0': 'Off', 'handheld.0.45': 'A little', 'handheld.1': 'Natural',
    'set.fov': 'Field of view', 'set.volume': 'Sound', 'set.sensitivity': 'Mouse speed', 'set.invert': 'Swap up and down', 'set.invert.hint': 'Pull the mouse towards you to look up',
    'set.latch': 'Press once instead of holding', 'set.latch.hint': 'For crouching, walking faster and the list of all you can do', 'set.hear': 'Sounds in words', 'set.hear.hint': 'Says when something rings, beeps or breaks, and where',
    'set.calm': 'Less motion', 'set.calm.hint': 'No swaying camera, nothing slides or fades', 'set.text': 'Text size', 'text.normal': 'Normal', 'text.large': 'Large', 'text.larger': 'Larger',
    'set.tips': 'Help at things', 'tips.full': 'Words and keys', 'tips.words': 'Words', 'tips.off': 'Off', 'set.lang': 'Language', 'unit.degrees': '{n}°', 'unit.percent': '{n}%',

    // help
    'help.title': 'How things work', 'help.moving': 'Moving', 'help.hands': 'Hands', 'help.holding': 'With something in your hand', 'help.sitting': 'Sitting', 'help.driving': 'In the car', 'help.drive': 'Drive, brake and reverse', 'help.steer': 'Steer', 'help.brake': 'Hand brake', 'help.view': 'From the seat or from behind', 'help.horn': 'Horn', 'help.lamps': 'Lights', 'help.garage': 'Garage door', 'help.home': 'Back to the driveway', 'help.out': 'Get out', 'help.house': 'The house', 'help.look': 'Look around', 'help.eyes': 'Look around without a mouse', 'help.palms': 'Left and right button without a mouse', 'help.walk': 'Walk', 'help.jump': 'Jump, climb onto something',
    'help.use': 'Use, open, take', 'help.pull': 'Pull, slide or turn by hand', 'help.push': 'Push heavy furniture', 'help.put': 'Put it down', 'help.throw': 'Throw it, or use it', 'help.far': 'Throw farther', 'help.catch': 'Catch something that flies', 'help.break': 'Break it',
    'help.sit': 'Sit down', 'help.floor': 'Sit on the floor', 'help.up': 'Get up', 'help.light': 'Flashlight', 'help.time': 'Time of day', 'help.photo': 'Take a photo', 'help.page': 'This page', 'help.menu': 'Menu', 'help.more': 'All you can do right now', 'help.moreHold': 'Hold {key}', 'help.touchButtons': 'Everything else has a button at the lower right as soon as you can use it.',

    // something to try, in the help sheet
    'help.try': 'Something to try', 'try.piano': 'Play the piano', 'try.candle': 'Strike a match and light a candle', 'try.record': 'Put on a record', 'try.climb': 'Climb onto something high', 'try.toast': 'Make toast', 'try.cards': 'Shuffle the cards and deal', 'try.lie': 'Lie down on a bed or the sofa', 'try.draw': 'Write something on a piece of paper',
    'try.water': 'Water the plants', 'try.night': 'Go through the house at night with the flashlight', 'try.bell': 'Ring the doorbell', 'try.bricks': 'Put a few toy bricks together', 'try.coffee': 'Make coffee', 'try.picture': 'Hang up a picture with a hammer', 'try.book': 'Leaf through a book', 'try.measure': 'Measure something with the tape',
    'try.garage': 'Open the garage door with the remote', 'try.tv': 'See what is on TV', 'try.letter': 'Open a letter', 'try.dishes': 'Start the dishwasher', 'try.wipe': 'Wipe off some dust', 'try.globe': 'Turn the globe',

    // sounds in words
    'hear.bell': 'The doorbell rings', 'hear.dog': 'The dog barks', 'hear.laundry': 'The laundry is done', 'hear.beep': 'Something beeps', 'hear.toast': 'The toast pops up', 'hear.lid': 'A pot lid rattles', 'hear.kettle': 'The kettle whistles', 'hear.garage': 'The garage door moves', 'hear.slam': 'A door slams', 'hear.smoke': 'The smoke alarm goes off', 'hear.alarm': 'An alarm clock goes off',
    'hear.clock': 'The clock strikes', 'hear.phone': 'A phone buzzes', 'hear.glass': 'Glass breaks', 'hear.breaks': 'Something breaks', 'hear.car': 'A car door closes', 'hear.mail': 'The mailbox closes', 'hear.behind': '{what}, behind you', 'hear.left': '{what}, on your left', 'hear.right': '{what}, on your right',

    // photo
    'photo.title': 'Photo', 'photo.lens': 'Lens', 'photo.mm': '{n} mm', 'photo.blur': 'Soft background', 'photo.blur.off': 'Off', 'photo.focus': 'Sharp at', 'photo.auto': 'Middle', 'photo.metres': '{n} m', 'photo.light': 'Brightness', 'photo.tilt': 'Tilt', 'photo.shape': 'Shape', 'shape.whole': 'Whole', 'shape.32': '3:2', 'shape.45': '4:5', 'shape.11': 'Square', 'photo.take': 'Take the picture', 'photo.hide': 'Hide this', 'photo.leave': 'Back to the house',
    'photo.hint': 'Click on what should be sharp. Drag to look, {walk} to move, {down} and {up} for down and up', 'photo.hint.pad': 'Sticks to look and move, triggers for up and down. D-pad for lens and brightness, {less} and {more} for the soft background', 'photo.hint.touch': 'Tap on what should be sharp. Drag to look, two fingers to move', 'photo.busy': 'Taking the picture', 'photo.part': 'Taking the picture, {n}%', 'photo.stopped': 'No picture taken', 'photo.saved': 'Saved with your downloads', 'photo.failed': 'The picture could not be saved', 'photo.bare': '{key} brings the controls back', 'photo.bare.touch': 'Tap to bring the controls back', 'photo.no': 'Photos do not work here',
    'photo.still': 'Time stands still while you are here',
  },
};
