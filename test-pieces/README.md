# Test pieces

Small prints cut from the real version 2 parts, so you can find problems before printing the whole remote. **Nobody has printed these yet.** STL files, in millimetres, already turned the way they print.

![All the pieces, numbered](test-pieces.png)

Use the same plastic and settings you plan to use for the real case. Pieces 2 to 6 stand on end, the way the case is meant to print, so add a brim, and supports where your slicer asks for them.

You need 3 clickers, a scrap of hole board, a few M2.5 inserts and screws, and 26 US quarters. Pieces 3 and 4 also need the real Wi-Fi board and battery.

## 0. Dummy remote, for the stand
With coins in, the wider stand (`stand-v3`) should tip at about 1.6 N sideways on the volume-up button. A clicker usually needs about 0.98 N, but can need 1.27 N. The weights are guesses, so test it.

1. Print `stand-v3.stl` from `print/`, and both dummy halves. Put 10 quarters in each pocket under the stand.
2. Put quarters in the dummy until it weighs about 105 g with its clickers. Expect 5 or 6; there is room for 10. Pack the space with paper so they can't move, then tape the halves together. Two bits of 1.75 mm filament line them up.
3. Cut the legs off two clickers. Glue one into the pocket on the right side (volume up) and one into the pocket on the front (power).
4. Stand it on the table you will use. Press each clicker slowly with a fingertip, 20 times.

**Pass:** it clicks every time and the foot never lifts. **Fail:** it lifts or slides first. The stand then needs a wider foot or more weight. Thick feet under the coin pockets make tipping easier, because the stand then pivots further in. Put thin pads right at the edge of the foot instead.

## 1 to 9
| # | Files | What to do | Pass |
|---|---|---|---|
| 1 | `1-screw-posts` | One to four dots mark holes of 3.3, 3.5, 3.6 and 3.8 mm. The case uses 3.5. Press an insert into each | Goes in straight, no split, the screw clamps before it bottoms out |
| 2 | `2-button-row-case-back`, `-front`, three `2-button-*` | Cut hole board to 40 x 12 mm. Put 3 clickers 12.7 mm apart, the middle one centred, 6.5 mm from the edge nearest the tail. The caps leave gaps of 0.25 (Back), 0.35 (Home, the real size) and 0.45 mm (Menu). Tape the halves shut | Each clicks 50 times without sticking and can't be pulled out. About 0.4 mm of lift is by design. Note which gap feels best |
| 3 | `3-tail-end-back`, `-front` | Tilt the Wi-Fi board in, plug in the battery lead, close it, add the two screws, plug in a USB-C cable | Board stays down, cable goes fully in, battery lead clears the wall |
| 4 | `4-battery-case-back`, `4-battery-cover` | Lay the end of the real battery in, cover on top | Drops in with no force, with space left above it. Never squeeze a battery to make it fit |
| 5 | `5-volume-back`, `-front`, `5-volume-battery-cover`, two `5-volume-button-*` | Cut hole board to 19.4 x 8.6 mm with two clickers 10.2 mm apart. Stand it in the groove on the cover | Each clicks alone, without dragging or moving the other |
| 6 | `6-seam-back`, `-front` | Push the halves together. Quick to print, so use it to tune your settings | Closes by hand, with a step you can hardly feel |
| 7 | no file | Use the stand from test 0 with piece 3 and your own USB-C cable. The plug clamp is sized for a guessed plug, so measure yours first | Seats 10 times out of 10 and lifts out with one hand |
| 8 | `8-power-button`, `8-power-button-sign` | Load both together as one object with two parts, in two colours | The sign is clean, with no gaps or smears |
| 9 | `9-cord-clips` | Four clips for the stand's cord. One to four holes mark cords about 3.0, 3.5, 4.0 and 4.5 mm thick. See below | A firm tug on the cord doesn't move the plug |

### The cord clip
![The clip in the back groove, seen from underneath](cord-clip.png)

This is also a real part of the finished stand. Without it, a tug on the cord pulls on the plug.

1. Fit the plug, clamp and bar first, and leave a little slack in the bend.
2. Turn the stand over and lay the cord in the back groove.
3. Press in the clip nearest your cord's size, ridges against the cord and the wide end inside the hollow. Go up or down a size if it is loose or won't go in. Don't crush the cord.
4. To take it out, pry at the small notch.

If the plug itself is a little loose in its clamp, wrap a thin strip of rubber or tape around it. If it is much smaller than 11.6 x 6.2 mm, change `PLUG` in `cad/scripts/build_stand.py` instead.

`test-pieces-check.json` has the computer's checks. To rebuild after changing the design, run `cad/scripts/build_test_pieces.py`.

Found something? Please open an issue with the number of the piece, your printer and plastic, and what happened.
