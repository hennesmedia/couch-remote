# Couch remote

A 3D printed remote for an Xbox and a stereo that works through [Home Assistant](https://www.home-assistant.io/) over Wi-Fi. No infrared, so no pointing at the TV.

![The remote on its charging stand](pictures/remote-on-its-stand-v1.png)

> **Early design. Nobody has built one yet.** The parts fit together on the computer, but nothing has been printed, soldered or run on real hardware. Print a test piece before you buy parts.

**[Try it in 3D](viewer/)**: turn it, press the buttons, take it apart, drop it in the stand. (Needs a web server or GitHub Pages; it won't open from a folder.)

## What it does
- Real buttons: up, down, left, right, OK, back, home, menu, previous, play, next, power, and volume on the side.
- Wakes when you pick it up, or when you press most buttons. Sleeps after a minute.
- Charges by USB-C, in a stand or with any cable.

| Buttons | Inside | Stand, cut in half |
|---|---|---|
| ![Buttons](pictures/remote-buttons-v1.png) | ![All the parts](pictures/remote-exploded-view-v1.png) | ![Stand](pictures/remote-stand-cutaway-v1.png) |

## What's in here
| Folder | What it is |
|---|---|
| `print/` | STL files, in millimetres |
| `pictures/` | Pictures, inside layout, wiring diagram |
| `firmware/` | ESPHome settings. **Draft, never compiled** |
| `home-assistant/` | Two scripts for the power button, and an optional 80% charge limit. **Draft** |
| `viewer/` | The 3D page |
| `cad/` | Python scripts that build the model in Blender 5.3 |

## Parts
| Part | Notes |
|---|---|
| [Adafruit ESP32-S3 Feather, #5477](https://www.adafruit.com/product/5477) | the brain, with a battery charger |
| [SparkFun LIS3DH motion sensor, SEN-13963](https://www.sparkfun.com/sparkfun-triple-axis-accelerometer-breakout-lis3dh.html) | cut its small SJ2 jumper |
| 14 x Omron B3F-1000 clickers | 6 x 6 x 4.3 mm |
| 14 x 100k resistors | one per button |
| [Adafruit 1200 mAh battery, #258](https://www.adafruit.com/product/258) or [500 mAh, #1578](https://www.adafruit.com/product/1578) | about 7 or 3 weeks at 10 minutes a day (estimates) |
| Hole board, 1.6 mm, 0.1 inch spacing | cut into three small boards |
| M2.5 screws and heat-set inserts | 4 for the case, a few small ones for the stand |
| A thin USB-C cable | for the stand |

## Wiring
![Wiring](pictures/remote-wiring-v1.png)

- Leave pin 13 empty: it runs a light on the board.
- Power the sensor from the 3V pin, not the small STEMMA plug, which switches off during sleep.

## Printing
- Sizes: remote 153 x 53 x 28 mm, stand 81 x 72 x 63 mm.
- For two colours, load `button-caps` and `button-symbols-green` together as one object with two parts.
- The two case halves should come out smoothest standing on the wide end, with a brim and supports. Not tested.
- The stand's plug clamp is sized for a guessed plug (11.6 x 6.2 mm). Measure yours, change `PLUG` in `cad/scripts/build_stand.py`, and run it again.

## Setting it up
1. Wire it on a breadboard first.
2. Copy `firmware/secrets.example.yaml` to `secrets.yaml` and fill it in. Never share that file.
3. Change the three names at the top of `firmware/couch-remote.yaml` to yours, and load it with [ESPHome](https://esphome.io/).
4. In Home Assistant, open the remote in the ESPHome integration and allow it to perform Home Assistant actions.
5. Add the two scripts from `home-assistant/`.

## Stopping the charge at 80% (optional)
The board's charger always goes to 100%. To be kinder to the battery, plug the stand into a smart plug and use `home-assistant/charge-to-80.yaml`. It needs two extra resistors so the remote knows it is charging: USB pin, 100k, RX pin, 150k, GND.

## Known problems
- Three buttons sit close to the Wi-Fi antenna. Check the signal before you close the case.
- Pressing buttons hard while it is on the stand may tip it.
- Face down, the power button could be pressed by the table.

## Battery safety
This uses a lithium battery. Use one with built-in protection, charge it only through the board, and check that red and black match the board before plugging it in, because brands differ. Never squeeze, bend or pierce it. Stop if it swells or gets hot. You build this at your own risk.

## Rebuilding the model
```
blender -b --factory-startup --python cad/scripts/build_remote.py
blender -b --factory-startup --python cad/scripts/build_stand.py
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
