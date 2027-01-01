#!/usr/bin/env python3
"""AURA GC9B72: Farbfolge, danach asymmetrisches Testbild. Beleuchtung fest an 3,3 V.

Verdrahtung und Einrichtung: docs/tests/display_gc9b72_pi5.md
Aufruf: ~/.venvs/aura-display/bin/python tools/display_test.py [--farbe 3] [--bild 20]
"""
import argparse
from time import sleep
from PIL import Image, ImageDraw, ImageFont
from gc9b72 import GC9B72

def testbild():
    im = Image.new("RGB", (360, 360), "black")
    d = ImageDraw.Draw(im)
    f = ImageFont.load_default(34)
    d.ellipse((2, 2, 357, 357), outline="white", width=4)
    d.polygon([(180, 25), (130, 95), (230, 95)], fill="yellow")
    d.rectangle((165, 95, 195, 140), fill="yellow")
    d.text((180, 180), "AURA", font=f, fill="white", anchor="mm")
    d.text((60, 180), "L", font=f, fill="red", anchor="mm")
    d.text((300, 180), "R", font=f, fill="lime", anchor="mm")
    for x, c in ((110, "red"), (160, "lime"), (210, "blue")):
        d.rectangle((x, 240, x + 40, 280), fill=c)
    return im

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Farb- und Ausrichtungstest für das GC9B72")
    ap.add_argument("--farbe", type=float, default=3, help="Sekunden je Farbe")
    ap.add_argument("--bild", type=float, default=20, help="Sekunden für das Testbild")
    args = ap.parse_args()
    bild = testbild()
    with GC9B72(dc=25, rst=24, bl=None, speed_hz=10_000_000, rotation=90) as disp:
        for name, rgb in (("Rot", (255, 0, 0)), ("Gruen", (0, 255, 0)),
                          ("Blau", (0, 0, 255)), ("Schwarz", (0, 0, 0))):
            print(name, flush=True)
            disp.fill(disp.rgb565(*rgb))
            sleep(args.farbe)
        print(f"Testbild {args.bild:g} s", flush=True)
        disp.show_image(bild)
        sleep(args.bild)
    print("fertig, Anzeige aus")
