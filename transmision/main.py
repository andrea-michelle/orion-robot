# va en la m-vision cam como main.py
# manda video por usb a la laptop: AA 55 + largo (4 bytes) + jpeg
# si se traba bajar JPEG_QUALITY o volver a QQVGA

import sensor
import time
import pyb

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)      # 320x240, antes QQVGA
sensor.skip_frames(time=2000)
sensor.set_auto_gain(True)
sensor.set_auto_whitebal(True)
sensor.set_auto_exposure(True)

usb = pyb.USB_VCP()

SYNC = b"\xAA\x55"
JPEG_QUALITY = 60   # 60 se ve bien y no se traba

clock = time.clock()

while True:
    clock.tick()

    if not usb.isconnected():
        time.sleep_ms(100)
        continue

    img = sensor.snapshot()

    img.compress(quality=JPEG_QUALITY)
    data = img.bytearray()
    length = len(data)

    try:
        usb.send(SYNC)
        usb.send(length.to_bytes(4, "big"))
        usb.send(data)
    except OSError:
        time.sleep_ms(200)
