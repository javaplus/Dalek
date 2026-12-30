from machine import Pin
from ir_rx.nec import NEC_8
import utime


last_data = None


def ir_callback(data, addr, ctrl):
    global last_data

    # Negative values indicate NEC repeat codes.
    if data >= 0:
        last_data = data


# Same IR receiver library and GPIO pin as main.py.
ir_receiver = NEC_8(Pin(28, Pin.IN), ir_callback)

print("IR receiver listening on pin 28")

while True:
    if last_data is not None:
        print(last_data)
        last_data = None

    utime.sleep_ms(10)
