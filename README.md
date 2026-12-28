# Couch remote

A 3D printed remote for an Xbox and a stereo that works through [Home Assistant](https://www.home-assistant.io/) over Wi-Fi. No infrared, so no pointing at the TV.

![The remote on its charging stand](pictures/remote-on-its-stand-v3.png)

> **Don't print the whole thing yet. Nobody has built one.** Version 2 fixes the faults we found in version 1, but only on the computer. Nothing has been printed, soldered or run on real hardware. Print small test pieces first: see [What to test first](#what-to-test-first).

### If you downloaded version 1, don't print it
We measured it and found these faults. The design was wrong, not your printer.

| Version 1 fault | Version 2 (measured in the model) |
|---|---|
| Buttons could lift 0.65 to 2.3 mm and rattle | Stop after 0.4 mm. OK can still lift 0.55 mm |
| Nothing held the Wi-Fi board down (5.3 mm of lift) | Lifts 0.35 mm, with stops behind it for the push of the plug |
| Rim around the charging hole was 0.25 mm thick | Thicker and deeper, and the hole is bigger: 13.5 x 7.4 mm |
| Volume buttons were 0.1 mm apart and could stick | 0.46 mm apart |
| The stand tipped when you pressed a button | Leans back 35 degrees on a wider, longer foot, made wider again in stand version 3. **Needs the coins below.** Estimated, not tested |
| Two screws had 0.19 mm to spare | 1.09 mm |

**[Try it in 3D](viewer/)**: turn it, press the buttons, take it apart, drop it in the stand. (Needs a web server or GitHub Pages; it won't open from a folder.)

## What it does
- Real buttons: up, down, left, right, OK, back, home, menu, previous, play, next, power, and volume on the side.
- Wakes when you pick it up, or when you press any button. Sleeps after a minute.
- Charges by USB-C, in a stand or with any cable.

| Buttons | Inside | Stand, cut in half |
|---|---|---|
| ![Buttons](pictures/remote-buttons-v2.png) | ![All the parts](pictures/remote-exploded-view-v2.png) | ![Stand](pictures/remote-stand-cutaway-v3.png) |

## Building it with an AI's help
Give your AI this page's link, or a copy of the files, and tell it which parts and printer you have. Good places for it to start:
- This page, above all [What to test first](#what-to-test-first) and [Known problems](#known-problems).
- `print/*.json` and `test-pieces/test-pieces-check.json`: sizes, gaps and wire lengths from the model.
- `cad/scripts/`: the sizes are at the top of each script. Change one, run it again, and look at the checks it prints.

It can be wrong, and so can we. Trust your test prints over either, and have a person who knows electronics check the wiring.

## What's in here
| Folder | What it is |
|---|---|
| `print/` | STL files, in millimetres, for printing |
| `test-pieces/` | Small prints to try before the whole thing |
| `step/` | STEP files of the same parts, in millimetres, for changing them in CAD |
| `pictures/` | Pictures, inside layout, wiring diagram |
| `firmware/` | ESPHome settings. **Compiles, never run on a real board** |
| `home-assistant/` | Two scripts for the power button, and an optional 80% charge limit. **Draft** |
| `viewer/` | The 3D page |
| `cad/` | Python scripts that build the model in Blender 5.3 |

## Parts
| Part | Notes |
|---|---|
| [Adafruit ESP32-S3 Feather, #5477](https://www.adafruit.com/product/5477) | the brain, with a battery charger |
| [SparkFun LIS3DH motion sensor, SEN-13963](https://www.sparkfun.com/sparkfun-triple-axis-accelerometer-breakout-lis3dh.html) | cut its small SJ2 jumper |
| 14 x Omron B3F-1000 clickers | 6 x 6 x 4.3 mm |
| 16 x 100k resistors, 1 x 150k | one per button, one for the wake line, two for charge sensing |
| 4 x BAT85 diodes | let Menu, Previous, Next and the motion sensor share one wake pin |
| Thin wire, about 0.8 mm outside (30 AWG silicone) | about 3 m to be safe, lengths in `print/wires-check-v2.json` |
| [Adafruit 1200 mAh battery, #258](https://www.adafruit.com/product/258) or [500 mAh, #1578](https://www.adafruit.com/product/1578) | about 7 or 3 weeks at 10 minutes a day (estimates) |
| Hole board, 1.6 mm, 0.1 inch spacing | cut into three small boards |
| M2.5 screws and heat-set inserts | 4 for the case, a few small ones for the stand |
| A thin USB-C cable | for the stand |

## Wiring
![Wiring](pictures/remote-wiring-v2.png)

![Where the wires run, button boards hidden](pictures/remote-wires-boards-hidden-v2.png)

- Leave pin 13 empty: it runs a light on the board.
- The diodes' striped ends point at the button or the sensor, never at pin 5.
- Wire each clicker from corner to corner. Two legs on the same side can already be joined inside.
- In the computer model all 33 wires and the battery plug fit with nothing touching. The short jumpers under each button board are not drawn, but 1.2 mm is kept free for them.
- Power the sensor from the 3V pin, not the small STEMMA plug, which switches off during sleep.

## Printing
- Sizes: remote 153 x 53 x 28 mm, stand 126 x 138 x 69 mm. Use `stand-v3`; the other parts are still version 2.
- The stand needs weight. Put 10 US quarters (or about 57 g) in each of the two round pockets underneath, and cover them with tape. If you add feet, put thin pads right at the edge of the foot, because thick feet further in make it easier to tip.
- For two colours, load `button-caps` and `button-symbols-green` together as one object with two parts.
- The two case halves should come out smoothest standing on the wide end, with a brim and supports. Not tested.
- The stand's cord needs one of the clips in [`test-pieces/9-cord-clips.stl`](test-pieces/#the-cord-clip), so a tug doesn't pull on the plug.
- The stand's plug clamp is sized for a guessed plug (11.6 x 6.2 mm). Measure yours, change `PLUG` in `cad/scripts/build_stand.py`, and run it again.

## What to test first
Notes from an outside review of version 2 (December 27, 2026). Every number on this page comes from the computer model, and some weights are guesses. Printing will use up part of the small gaps, such as the 0.4 mm button lift and the 0.46 mm between the volume buttons.

**The stand is new, so test it first.** Version 2 of the stand could be tipped by a stiff volume-up button (about 1.16 N). Version 3 has a foot 126 mm wide instead of 100, and should take about **1.6 N**. A clicker usually needs about 0.98 N and can need 1.27 N. The weights are guesses. A light stand can also slide before it tips, so give it grippy pads.

**[Print the test pieces first](test-pieces/)**: a dummy remote for testing the stand, then small pieces for the screw posts, buttons, tail end, battery, volume buttons, seam, power sign and cord clip, each with what to do and what counts as a pass.

![Test pieces](test-pieces/test-pieces.png)

Before you close the case:
- Test the Wi-Fi signal with the case open, then again closed and in your hand.
- Have someone who knows electronics check the wiring before you connect the battery.
- Time how long you must hold Menu, Previous or Next for the press to be sent from sleep. Half a second is a guess at how long the board takes to start. It is not a setting, so making it shorter means a faster start or different wiring.

Buy only the cheap parts until the small pieces fit. Steps 3 and 4 do need the real Wi-Fi board and battery. Start with a plain USB-C plug in the stand. If you want a magnetic tip later, choose a real one first and size the hole from it.

## STEP files
- They were made from the STL files. Flat faces and round holes came out as true flats and cylinders, and the curved outside as smooth surfaces. The largest difference we measured from the STL is about 0.46 mm, on the stand; 0.09 mm or less on the rest. Print from the STL files, and use these for making changes.
- There is no feature history, and the curved skin is split into patches with uneven seams, so holes are easy to change but the outer shape is not. To change that, edit the scripts in `cad/`.
- `button-caps` holds 11 parts and `button-symbols-green` holds 22 small ones, all in their real places.

## Setting it up
If you used an earlier copy of the software, replace it: that one didn't compile, and it never switched on power for the motion sensor.

1. Wire it on a breadboard first.
2. Copy `firmware/secrets.example.yaml` to `secrets.yaml` and fill it in. Never share that file.
3. Change the three names at the top of `firmware/couch-remote.yaml` to yours, and load it with [ESPHome](https://esphome.io/).
4. In Home Assistant, open the remote in the ESPHome integration and allow it to perform Home Assistant actions.
5. Add the two scripts from `home-assistant/`.

## Stopping the charge at 80% (optional)
The board's charger always goes to 100%. To be kinder to the battery, plug the stand into a smart plug and use `home-assistant/charge-to-80.yaml`. It needs two extra resistors so the remote knows it is charging: USB pin, 100k, RX pin, 150k, GND.

## Known problems
- Three buttons sit close to the Wi-Fi antenna. Check the signal before you close the case.
- The stand should stay put for any normal click with the coins in (about 1.6 N to tip, against up to 1.27 N for a click), but the weights are guesses and it may slide on a smooth table. Without the coins a stiff volume button could tip it.
- A quick tap on Menu, Previous or Next wakes the remote but isn't sent. Hold it about half a second (a guess), or press again.
- The software compiles with ESPHome 2026.12.2 but has never run on a real board. The volume buttons use Home Assistant's normal volume steps with no upper limit.
- 6 of the 33 wires still pass over the Wi-Fi antenna, because the small button board sits above it.
- The stand takes a plain USB-C plug. A magnetic tip has not been designed in or tested.
- Face down, the power button could be pressed by the table.

## Battery safety
This uses a lithium battery. Use one with built-in protection, charge it only through the board, and check that red and black match the board before plugging it in, because brands differ. Never squeeze, bend or pierce it. Stop if it swells or gets hot. You build this at your own risk.

## Rebuilding the model
```
blender -b --factory-startup --python cad/scripts/build_remote.py
blender -b --factory-startup --python cad/scripts/route_wires.py
blender -b --factory-startup --python cad/scripts/build_stand.py
blender -b --factory-startup --python cad/scripts/build_test_pieces.py
blender -b --factory-startup --python cad/scripts/export_viewer.py
python cad/scripts/draw_labels.py
```
Written on Windows; the labels need Pillow and the Segoe UI font. Made with help from AI.

## Licence
Free to use, change and share, **not for commercial use**. So it is "source available" rather than "open source" in the strict sense.
- Design files, pictures and text: [CC BY-NC-SA 4.0](licenses/CC-BY-NC-SA-4.0.txt)
- Software (`firmware/`, `home-assistant/`, `cad/scripts/`, `viewer/index.html`): [PolyForm Noncommercial 1.0.0](licenses/PolyForm-Noncommercial-1.0.0.md)
- Not ours: three.js in `viewer/lib/` (MIT), and Adafruit's Feather model in `cad/_source/` and inside `viewer/remote.glb` (MIT).

Xbox is a trademark of Microsoft. This project is not connected with Microsoft, Adafruit, SparkFun or Home Assistant.
