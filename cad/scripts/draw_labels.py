# Handheld remote: adds labels to the Blender pictures and draws the wiring diagram. Run after build_remote.py.
import os as _os; HERE = _os.path.dirname(_os.path.abspath(__file__)); REPO = _os.path.dirname(_os.path.dirname(HERE))
import json
from PIL import Image, ImageDraw, ImageFont
R = REPO + '\\pictures\\'; V = 'v2'
F = lambda s, b=False: ImageFont.truetype(r'C:\Windows\Fonts\segoeui%s.ttf' % ('b' if b else ''), s)
INK, GREY, GOLD, BG = (28, 32, 40), (95, 102, 114), (176, 122, 40), (244, 242, 237)

# --- exploded view with labels in one straight column ---
im = Image.open(R + f'_raw-exploded-{V}.png').convert('RGB'); pts = json.load(open(R + f'_raw-exploded-{V}.json'))
W, H = im.width + 330, im.height; c = Image.new('RGB', (W, H), im.getpixel((5, 5))); c.paste(im, (-170, 0)); d = ImageDraw.Draw(c)
d.text((60, 50), 'What goes inside', font=F(64, True), fill=INK)
d.text((60, 130), 'Handheld remote, Draft version 2. To scale.', font=F(34), fill=(60, 66, 78))
rows = [('top', 'Case top', '6.0 x 2.1 inches'), ('power', 'Power button', 'everything on or off'), ('caps', 'Top buttons', 'cross pad + 7 round'), ('boards', 'Button boards', 'a clicker under each cap'),
        ('lid', 'Battery cover', 'keeps sharp wires off it'), ('battery', 'Battery', 'rechargeable'), ('vol', 'Volume + and -', 'on the side, for the stereo'),
        ('chip', 'Wi-Fi board', 'the brain, USB-C charging'), ('sensor', 'Motion sensor', 'wakes it when picked up'), ('bottom', 'Case bottom', '4 screws from the back')]
rows.sort(key=lambda q: pts[q[0]][1]); y_at = {}; last = 0
for k, *_ in rows: y_at[k] = last = max(pts[k][1] - 10, last + 118)
for k, a, b in rows:
    x, y = pts[k][0] - 170, pts[k][1]; ly = y_at[k]
    d.line([(x, y), (1150, ly), (1195, ly)], fill=INK, width=3); d.ellipse((x-7, y-7, x+7, y+7), fill=INK)
    d.text((1208, ly-34), a, font=F(42, True), fill=INK); d.text((1208, ly+16), b, font=F(29), fill=(60, 66, 78))
c.save(R + f'remote-exploded-view-{V}.png')

# --- inside layout with sizes ---
im = Image.open(R + f'_raw-inside-{V}.png').convert('RGB'); p = json.load(open(R + f'_raw-inside-{V}.json'))
c = Image.new('RGB', (1500, 2000), im.getpixel((5, 5))); c.paste(im, (0, 0)); d = ImageDraw.Draw(c)
def lab(x, y, a, b, ly=None):
    ly = ly or y; d.line([(x, y), (880, ly), (915, ly)], fill=INK, width=3); d.ellipse((x-7, y-7, x+7, y+7), fill=INK)
    d.text((930, ly-34), a, font=F(42, True), fill=INK)
    for i, t in enumerate(b): d.text((930, ly+18+i*38), t, font=F(29), fill=(60, 66, 78))
lab(*p['bat1'], 'Battery, 1200 mAh', ['62 x 34 x 5 mm', '2.4 x 1.3 x 0.2 in'])
lab(p['ant'][0], p['ant'][1], 'Antenna', ['kept 12.5 mm (0.5 in)', 'away from the battery'], 1200)
lab(*p['vol'], 'Volume + and -', ['on the right side,', 'above the battery'], 930)
lab(*p['sens'], 'Motion sensor', ['22.9 x 12.7 mm', '0.9 x 0.5 in'])
lab(*p['chip'], 'Wi-Fi board', ['52.3 x 22.7 x 7.2 mm', '2.1 x 0.9 x 0.3 in'])
lab(p['usb'][0], p['usb'][1], 'USB-C charging', [])
x0, y1 = p['c0']; x1, y0 = p['c1']
d.line([(110, y0), (110, y1)], fill=INK, width=4); [d.line([(92, y), (128, y)], fill=INK, width=4) for y in (y0, y1)]
t = Image.new('RGBA', (420, 60), (0, 0, 0, 0)); ImageDraw.Draw(t).text((210, 30), '153 mm (6.0 in)', font=F(38, True), fill=INK, anchor='mm')
t = t.rotate(90, expand=True); c.paste(t, (36, 790), t)
d.line([(x0, 90), (x1, 90)], fill=INK, width=4); [d.line([(x, 72), (x, 108)], fill=INK, width=4) for x in (x0, x1)]
d.text(((x0+x1)/2, 42), '53.4 mm (2.1 in)', font=F(38, True), fill=INK, anchor='mm')
c.save(R + f'remote-inside-layout-{V}.png')
for a, b in (('outside', 'outside'), ('back', 'back'), ('port', 'charging-hole'), ('buttons', 'buttons'), ('docked', 'on-its-stand'), ('stand', 'stand')): Image.open(R + f'_raw-{a}-{V}.png').convert('RGB').save(R + f'remote-{b}-{V}.png')

# --- wiring diagram ---
c = Image.new('RGB', (1500, 2560), BG); d = ImageDraw.Draw(c)
d.text((60, 45), 'Wiring', font=F(64, True), fill=INK)
d.text((60, 125), 'Wi-Fi board seen from the front, USB-C at the top. Pins in their real order.', font=F(32), fill=GREY)
bx0, bx1, top, st = 560, 940, 230, 72
d.rounded_rectangle((bx0, top-10, bx1, top+16*st+30), 28, fill=(36, 52, 84)); d.rounded_rectangle((690, top-34, 810, top+40), 10, fill=(190, 194, 200))
d.text((750, top+120), 'Feather', font=F(38, True), fill='white', anchor='mm'); d.text((750, top+165), 'ESP32-S3', font=F(32), fill='white', anchor='mm')
left = ['RST', '3V', '3V', 'GND', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'SCK', 'MO', 'MI', 'RX', 'TX', 'DB']
right = [None]*4 + ['BAT', 'EN', 'USB', '13', '12', '11', '10', '9', '6', '5', 'SCL', 'SDA']
use = {'A0': 'Up', 'A1': 'Down', 'A2': 'Left', 'A3': 'Right', 'A4': 'OK', 'A5': 'Back', 'SCK': 'Menu *', 'MO': 'Previous *', 'MI': 'Next *', 'RX': 'Charge sensing', 'USB': 'Charge sensing',
       '12': 'Home', '11': 'Play / Pause', '10': 'Power', '9': 'Volume down', '6': 'Volume up'}
sens = {'5': 'INT1, by diode *', 'SCL': 'SCL', 'SDA': 'SDA'}
py = lambda i: top + 60 + i*st
for side, names in (('L', left), ('R', right)):
    for i, n in enumerate(names):
        if not n: continue
        y = py(i); x = bx0 if side == 'L' else bx1; s = -1 if side == 'L' else 1
        on = n in use or n in sens or n in ('3V', 'GND') and i in (1, 3)
        d.ellipse((x-s*24-11, y-11, x-s*24+11, y+11), fill=(232, 190, 90) if on else (110, 120, 140))
        d.text((x-s*48, y), n, font=F(30, True), fill='white' if on else (150, 160, 180), anchor='lm' if s < 0 else 'rm')
        if n in use:
            d.line([(x-s*24, y), (x+s*90, y)], fill=GOLD, width=6)
            b = (x-s*0-440, y-28, x-90, y+28) if s < 0 else (x+90, y-28, x+440, y+28)
            d.rounded_rectangle(b, 14, fill='white', outline=GOLD, width=3); d.text(((b[0]+b[2])/2, y), use[n], font=F(32, True), fill=INK, anchor='mm')
        elif i == 1 and s < 0: d.line([(x+24, y), (x-60, y)], fill=(200, 50, 40), width=6); d.text((x-75, y), 'power for sensor + resistors', font=F(27), fill=(170, 40, 30), anchor='rm')
        elif i == 3 and s < 0: d.line([(x+24, y), (x-60, y)], fill=INK, width=6); d.text((x-75, y), 'other side of every button', font=F(27), fill=INK, anchor='rm')
        elif n == '13': d.text((x+30, y), 'leave empty (runs a light)', font=F(27), fill=GREY, anchor='lm')
ys = [py(right.index(k)) for k in ('5', 'SCL', 'SDA')]
d.rounded_rectangle((bx1+90, ys[0]-34, bx1+440, ys[2]+110), 14, fill=(255, 240, 238), outline=(190, 50, 45), width=3)
for k, y in zip(('5', 'SCL', 'SDA'), ys):
    d.line([(bx1-24, y), (bx1+90, y)], fill=(190, 50, 45), width=6); d.text((bx1+110, y), sens[k], font=F(30, True), fill=INK, anchor='lm')
d.text((bx1+110, ys[2]+42), 'VCC to 3V, GND to GND', font=F(26), fill=INK, anchor='lm'); d.text((bx1+110, ys[2]+80), 'MOTION SENSOR', font=F(28, True), fill=(190, 50, 45), anchor='lm')
d.rounded_rectangle((bx1+90, py(0)-20, bx1+440, py(2)+20), 14, fill=(232, 238, 248), outline=(60, 90, 150), width=3)
d.line([(bx1-20, py(1)), (bx1+90, py(1))], fill=(60, 90, 150), width=6)
for i, t in enumerate(('BATTERY', 'plugs into its own', 'socket, no soldering')): d.text((bx1+110, py(0)+22+i*48), t, font=F(30, i == 0), fill=INK, anchor='lm')
y = top + 16*st + 130
d.text((60, y-30), 'Every button is wired the same way', font=F(40, True), fill=INK); y += 100
d.line([(80, y+90), (560, y+90)], fill=GOLD, width=6); d.text((80, y+110), 'board pin', font=F(30), fill=INK)
d.line([(330, y+90), (330, y+62)], fill=INK, width=5); d.rectangle((312, y+2, 348, y+62), outline=INK, width=5); d.line([(330, y+2), (330, y-24)], fill=INK, width=5)
d.text((365, y+12), '100k resistor', font=F(28), fill=INK); d.text((300, y-24), '3V', font=F(32, True), fill=(170, 40, 30), anchor='rm')
d.ellipse((556, y+82, 572, y+98), fill=INK); d.line([(572, y+88), (650, y+56)], fill=INK, width=6); d.ellipse((652, y+82, 668, y+98), fill=INK); d.text((612, y+110), 'button', font=F(30), fill=INK, anchor='ma')
d.line([(668, y+90), (830, y+90)], fill=INK, width=6); d.text((845, y+90), 'GND', font=F(32, True), fill=INK, anchor='lm')
PUR = (120, 50, 160); y += 215
d.text((60, y), '* Four diodes let these wake the remote', font=F(40, True), fill=INK); y += 85
d.text((80, y), 'pin 5', font=F(32, True), fill=INK); d.text((80, y+44), '+ its own 100k', font=F(26), fill=GREY); d.text((80, y+76), 'resistor to 3V', font=F(26), fill=GREY)
d.line([(180, y+20), (420, y+20)], fill=PUR, width=6); d.line([(420, y+20), (420, y+20+3*66)], fill=PUR, width=6)
for i, n in enumerate(('Menu  (pin SCK)', 'Previous  (pin MO)', 'Next  (pin MI)', 'Motion sensor INT1')):
    q = y+20+i*66; d.line([(420, q), (820, q)], fill=PUR, width=6); d.rectangle((560, q-17, 670, q+17), fill=(236, 170, 120), outline=INK, width=3); d.rectangle((640, q-17, 654, q+17), fill=INK); d.text((840, q), n, font=F(30, True), fill=INK, anchor='lm')
d.text((60, y+262), 'BAT85 diodes. The striped end points at the button or the sensor, never at pin 5.', font=F(30), fill=INK); y += 345
d.text((60, y), 'Charge sensing', font=F(40, True), fill=INK); y += 85
d.line([(170, y), (1130, y)], fill=GOLD, width=6)
for a, b, n in ((290, 440, '100k'), (790, 940, '150k')): d.rectangle((a, y-19, b, y+19), fill=BG, outline=INK, width=5); d.text(((a+b)/2, y+32), n, font=F(28), fill=INK, anchor='ma')
d.text((155, y), 'USB', font=F(32, True), fill=INK, anchor='rm'); d.text((1145, y), 'GND', font=F(32, True), fill=INK, anchor='lm'); d.line([(615, y), (615, y+42)], fill=GOLD, width=6); d.text((615, y+48), 'RX pin', font=F(32, True), fill=INK, anchor='ma')
c.save(R + f'remote-wiring-{V}.png')
