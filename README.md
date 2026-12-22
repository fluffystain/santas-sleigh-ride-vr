# Santa's Sleigh Ride: Elf & Safety Gone Mad!

A WebXR Christmas ride for Meta Quest 3. Sit beside Santa, steer eight reindeer with real reins, duck under branches and high-five elves on a 5 km run to the North Pole. It also plays on phones, tablets and computers.

## Play

1. Open the game's web address in the Quest 3 browser.
2. Press **Enter VR** and allow it. Sit comfortably, facing forwards.
3. Point at **Play Game** and pull the trigger.

Meta's minimum age for Quest headsets is 10. Younger children can play the same game on a phone, tablet or computer.

## Controls

| | Quest 3 | Keyboard | Touch |
|---|---|---|---|
| Steer | Pull the left or right rein back, or use a thumbstick | A / D or arrows | Drag left or right |
| Slow down | Pull both reins, or thumbstick back | S | Slow |
| Duck | Dip your head a little, or hold A / X | Space or down arrow | DUCK |
| High-five | Touch the elf's mitten | Q left, E right | Buttons, or tap the elf |
| Let go / take reins | Grip buttons (reaching out also lets go; reins re-grab themselves) | | |
| Pause | B / Y | P or Esc | Pause button |

## Run it locally

No build step. `python3 -m http.server 8080 -d site`, then open http://localhost:8080. WebXR on a headset needs HTTPS.

## Layout

- `site/` is the whole deployed game. `src/sim.js`, `level.js`, `route.js` and `config.js` hold the rules and never touch graphics.
- `tools/` regenerates the art and audio. `tests/` holds the tests.

## Publish

`.github/workflows/pages.yml` tests and deploys every push to `main`. One-time setup: **Settings > General > Change visibility > Public** (needed for Pages on a free account), then **Settings > Pages > Source: GitHub Actions**, then **Actions > Test and deploy > Run workflow**.

## Change things

- **Difficulty, speed, warning time, points:** `site/src/config.js`. Run `npm test` afterwards: it proves every obstacle is still beatable.
- **Santa's lines:** edit `tools/lines.json`, run `python3 tools/make_voice.py`.
- **A real Santa voice:** record a line and save it over `site/assets/audio/voice/<id>.mp3`. The ids are in `tools/lines.json`.
- **Route and scenery:** `site/src/route.js` and `site/src/props.js`.

## Tests

- `npm test`: fairness, scoring, collisions, checkpoints, restart, comfort limits.
- `python3 tests/soak.py`: rides the full route on every mode in Chrome.
- `python3 tests/xr.py <iwer bundle>`: plays in VR on Meta's Immersive Web Emulation Runtime.

These use an emulated Quest 3. The game has not been tested on a physical headset: see `docs/HEADSET_CHECKLIST.md`.
