# This House Doesn't Exist

A family house that runs in a browser. You walk in, open doors and drawers, turn on the stove, play the piano, put a record on or take the car out of the garage. No game engine: the house is code, from the hinges to the light.

[![The house in the evening](docs/evening.jpg)](docs/evening.jpg)

[Run it](#run-it) · [Controls](#controls) · [How it works](#how-it-works) · [Change it](#change-it) · [Credits](CREDITS.md)

The project was built with Claude Code.

| | |
| --- | --- |
| [![Dining room](docs/dining.jpg)](docs/dining.jpg) | [![Living room](docs/living.jpg)](docs/living.jpg) |
| [![Study with the piano](docs/piano.jpg)](docs/piano.jpg) | [![Kitchen](docs/kitchen.jpg)](docs/kitchen.jpg) |
| [![Bedroom](docs/bedroom.jpg)](docs/bedroom.jpg) | [![Record player](docs/record.jpg)](docs/record.jpg) |

These stills come from a film that was rendered frame by frame from the browser version, with depth of field and a colour grade on top. The live version looks plainer.

## Run it

You need [Node.js](https://nodejs.org) 22.12 or newer and a desktop browser with WebGL 2. The download is about 1.5 GB.

```
git clone --depth 1 https://github.com/Leonxlnx/this-house-doesnt-exist.git
cd this-house-doesnt-exist/app
npm install
npm run dev
```

Then open http://localhost:5190. The first start prepares a few files, which took about ten seconds here.

It was built and tested on a Windows laptop with a Radeon 780M, a graphics chip without memory of its own. The textures are BC7, which desktop graphics cards read directly and most phones do not. If it runs slowly, pick a lower quality level in the menu (Esc).

### Without installing

Download [page/house.html](page/house.html) and open it. It is the whole house in one 16 MB file that loads nothing from the internet. You can walk through every room, but nothing opens or switches on, and the light is simpler. `node page/page.mjs` builds it again after the first `npm run dev`.

## Controls

| | Mouse and keyboard | Gamepad |
| --- | --- | --- |
| Look and walk | mouse, W A S D, Shift to go faster | sticks |
| Use, open, take | click or E | A |
| Pull a door or drawer by hand | hold the left button and move | hold RT |
| Throw, or use the tool in your hand | right button | B |
| Look at something closely | Q | right stick |
| Jump, crouch, lean | Space, C, Z and X | X, LB, D-pad |
| Flashlight | F | Y |
| Show everything you can do now | hold Tab | View |
| Time of day, photo, help, menu | T, P, H, Esc | menu |

## The house in numbers

- 18 rooms on three floors, the garage included, plus garden and street
- about 590 Python scripts that each build one thing or a part of it in Blender
- 235 behaviours, from the toaster to the garage door
- about 46,000 lines of JavaScript and 59,000 lines of Python

## How it works

- **Plan** (`spec/`). `house.json` holds walls, openings and levels. The Blender side and the app both read it.
- **Models** (`blender/assets/`). Every object is a Python script with real dimensions. Joints, weights and materials are written into the object, so a drawer knows how far it opens.
- **Rooms** (`blender/layout/`, `blender/scene/`). Layouts place the objects, then each room is packed into one file.
- **Light** (`blender/scene/bake.py`). Daylight is baked in Cycles for every room, and so are the lamps of the main rooms. The app mixes these layers, so a light switch works. Other lamps are ordinary realtime lights.
- **App** (`app/src/`). [three.js](https://threejs.org) draws, [Rapier](https://rapier.rs) does the physics. Sun shadows, reflections, water, flames, steam and sound sit on top. The parts and their API are described in [app/README.md](app/README.md).
- **Quick start** (`app/instant.mjs`, `app/start.mjs`). A light version of the whole house appears first and you can walk in it while the real one loads behind it.
- **Film** (`tools/film.mjs`, `tools/film_cut.mjs`, `cook/film/`). Renders shots from the page picture by picture and cuts them together.

## Change it

Behaviours, sounds, physics and rendering are plain JavaScript. Edit a file in `app/src/` and reload the page. Tests run one file at a time, for example `node --test app/test/car.test.mjs`. Most of the 130 files pass. About 20 were written for earlier versions of the rooms and fail today.

To change models or rooms you also need Blender 5.2 and [KTX-Software](https://github.com/KhronosGroup/KTX-Software). `blender/README.md` explains the steps. The original surface scans are not in this repository. They are free to download and are all listed in [CREDITS.md](CREDITS.md). The scripts look for Blender in its standard folder on Windows (set `BLENDER` for another place) and for KTX-Software in `assets-src/ktx-software-4.4.2/pkg`. A complete rebuild from an empty folder has not been tested.

Comments in the code sometimes point to notes in `cook/lanes/` or `cook/ROUNDS.md`. Those are working notes and not part of this repository.

## Licence

The code is under the [MIT licence](LICENSE). Surfaces, sounds, photographs and artworks keep their own terms, which are in [CREDITS.md](CREDITS.md).
