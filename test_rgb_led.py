"""
Standalone RGB LED connection test.
Cycles through primary colors (red, green, blue, white, off) and prints
each state to the terminal so you can verify all three LED channels work.
"""
import utime
from picozero import RGBLED

# Same pins as main.py
rgb = RGBLED(red=12, green=21, blue=20)

COLORS = [
    ("RED",   (255,   0,   0)),
    ("GREEN", (  0, 255,   0)),
    ("BLUE",  (  0,   0, 255)),
    ("WHITE", (255, 255, 255)),
    ("OFF",   (  0,   0,   0)),
]

HOLD_MS = 1000  # milliseconds each color stays on

print("RGB LED test starting — cycling through primary colors")
print(f"Pins: red=22  green=21  blue=20")
print("-" * 40)

try:
    while True:
        for name, color in COLORS:
            print(f"Color: {name}  {color}")
            rgb.color = color
            utime.sleep_ms(HOLD_MS)
except KeyboardInterrupt:
    rgb.off()
    print("\nTest stopped — LED turned off")
