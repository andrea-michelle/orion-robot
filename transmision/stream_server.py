# servidor para ver la camara y el sensor en los meta quest
# pip install pyserial
# correr: python stream_server.py y abrir la ip que sale en el navegador del quest

import json
import socket
from urllib.parse import urlparse, parse_qs
import struct
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import serial
import serial.tools.list_ports

CAMERA_PORT = "COM6"     # cambiar si cambia el COM
SENSOR_PORT = "COM7"     # mini r4
CAMERA_BAUDRATE = 115200
SENSOR_BAUDRATE = 115200
HTTP_PORT = 8080
SYNC = b"\xAA\x55"

_lock_video = threading.Lock()
_ultimo_frame = None
_ultimo_timestamp = 0.0

_lock_sensor = threading.Lock()
_temperatura = None
_humedad = None
_sensor_timestamp = 0.0


def listar_puertos():
    print("Puertos disponibles:")
    for p in serial.tools.list_ports.comports():
        print(f"  {p.device}  -  {p.description}")


def obtener_ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


# lee los jpeg que manda la camara por usb
class LectorCamara(threading.Thread):
    def __init__(self, puerto, baudrate=CAMERA_BAUDRATE):
        super().__init__(daemon=True)
        self.puerto_nombre = puerto
        self.baudrate = baudrate
        self._detener = False

    def run(self):
        global _ultimo_frame, _ultimo_timestamp
        while not self._detener:
            try:
                ser = serial.Serial(self.puerto_nombre, self.baudrate,
                                     timeout=1, dsrdtr=False)
                buffer = b""
                while not self._detener:
                    chunk = ser.read(4096)
                    if not chunk:
                        continue
                    buffer += chunk
                    while True:
                        idx = buffer.find(SYNC)
                        if idx == -1:
                            if len(buffer) > 1_000_000:
                                buffer = buffer[-1024:]
                            break
                        buffer = buffer[idx:]
                        if len(buffer) < 6:
                            break
                        length = struct.unpack(">I", buffer[2:6])[0]
                        if len(buffer) < 6 + length:
                            break
                        jpeg_bytes = buffer[6:6 + length]
                        buffer = buffer[6 + length:]
                        with _lock_video:
                            _ultimo_frame = jpeg_bytes
                            _ultimo_timestamp = time.time()
            except (serial.SerialException, OSError):
                time.sleep(1)

    def detener(self):
        self._detener = True


# lee "temp,hum" del mini r4
class LectorSensor(threading.Thread):
    def __init__(self, puerto, baudrate=SENSOR_BAUDRATE):
        super().__init__(daemon=True)
        self.puerto_nombre = puerto
        self.baudrate = baudrate
        self._detener = False

    def run(self):
        global _temperatura, _humedad, _sensor_timestamp
        while not self._detener:
            try:
                ser = serial.Serial(self.puerto_nombre, self.baudrate,
                                     timeout=1, dsrdtr=False)
                while not self._detener:
                    linea = ser.readline().decode(errors="ignore").strip()
                    if not linea:
                        continue
                    partes = linea.split(",")
                    if len(partes) == 2:
                        try:
                            with _lock_sensor:
                                _temperatura = float(partes[0])
                                _humedad = float(partes[1])
                                _sensor_timestamp = time.time()
                        except ValueError:
                            pass
            except (serial.SerialException, OSError):
                time.sleep(1)

    def detener(self):
        self._detener = True


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        # quitar el ?t=... que pone el navegador
        ruta = self.path.split("?")[0]

        if ruta == "/stream":
            self._servir_stream()
        elif ruta == "/frame":
            self._servir_frame_unico()
        elif ruta == "/sensor":
            self._servir_sensor()
        elif ruta == "/update_sensor":
            self._recibir_sensor_wifi()
        else:
            self._servir_pagina_index()

    # pagina para el quest: video de fondo y datos en la esquina
    def _servir_pagina_index(self):
        html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Camara + Sensor</title>
<style>
  html, body { margin:0; padding:0; background:#000; height:100%; overflow:hidden; }
  img { width:100vw; height:100vh; object-fit:contain; display:block; }
  #panel {
    position:fixed; top:16px; right:16px;
    background:rgba(0,0,0,0.55); color:#fff;
    font-family:sans-serif; padding:12px 18px; border-radius:10px;
    font-size:22px; line-height:1.4;
  }
  #panel .valor { font-weight:bold; }
  #panel .temp { color:#ff9800; }
  #panel .hum { color:#29b6f6; }
</style>
</head>
<body>
  <img id="video" src="">
  <div id="panel">
    <div>Temp: <span class="valor temp" id="temp">--</span> C</div>
    <div>Hum: <span class="valor hum" id="hum">--</span> %</div>
  </div>
<script>
let ultimaUrl = null;

async function actualizarVideo() {
  try {
    const r = await fetch('/frame?t=' + Date.now());
    if (r.ok) {
      const blob = await r.blob();
      const nuevaUrl = URL.createObjectURL(blob);
      document.getElementById('video').src = nuevaUrl;
      if (ultimaUrl) URL.revokeObjectURL(ultimaUrl);
      ultimaUrl = nuevaUrl;
    }
  } catch (e) {}
  setTimeout(actualizarVideo, 80);
}

async function actualizarSensor() {
  try {
    const r = await fetch('/sensor');
    const datos = await r.json();
    if (datos.disponible) {
      document.getElementById('temp').textContent = datos.temp.toFixed(1);
      document.getElementById('hum').textContent = datos.hum.toFixed(0);
    } else {
      document.getElementById('temp').textContent = '--';
      document.getElementById('hum').textContent = '--';
    }
  } catch (e) {}
  setTimeout(actualizarSensor, 1000);
}

actualizarVideo();
actualizarSensor();
</script>
</body>
</html>"""
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _recibir_sensor_wifi(self):
        # por si el mini r4 manda los datos por wifi
        # ej: /update_sensor?temp=24.5&hum=47
        global _temperatura, _humedad, _sensor_timestamp
        query = parse_qs(urlparse(self.path).query)
        try:
            t = float(query["temp"][0])
            h = float(query["hum"][0])
            with _lock_sensor:
                _temperatura = t
                _humedad = h
                _sensor_timestamp = time.time()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
        except (KeyError, ValueError, IndexError):
            self.send_response(400)
            self.end_headers()

    def _servir_sensor(self):
        with _lock_sensor:
            fresco = (time.time() - _sensor_timestamp) < 3.0
            data = {
                "disponible": fresco and _temperatura is not None,
                "temp": _temperatura if _temperatura is not None else 0,
                "hum": _humedad if _humedad is not None else 0,
            }
        body = json.dumps(data).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _servir_frame_unico(self):
        # una sola foto, el quest la agarra mejor que /stream
        # si el frame es muy chico esta corrupto, esperar otro
        TAMANO_MINIMO_RAZONABLE = 3000  # bytes
        intentos = 0
        frame = None
        while intentos < 5:
            with _lock_video:
                frame = _ultimo_frame
            if frame is not None and len(frame) >= TAMANO_MINIMO_RAZONABLE:
                break
            intentos += 1
            time.sleep(0.03)

        if frame is None:
            self.send_response(503)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(frame)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.end_headers()
        try:
            self.wfile.write(frame)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def _servir_stream(self):
        boundary = "frame"
        self.send_response(200)
        self.send_header("Content-Type", f"multipart/x-mixed-replace; boundary={boundary}")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()

        ultimo_enviado = 0.0
        try:
            while True:
                with _lock_video:
                    frame = _ultimo_frame
                    ts = _ultimo_timestamp
                if frame is None or ts == ultimo_enviado:
                    time.sleep(0.03)
                    continue
                ultimo_enviado = ts
                self.wfile.write(f"--{boundary}\r\n".encode())
                self.wfile.write(b"Content-Type: image/jpeg\r\n")
                self.wfile.write(f"Content-Length: {len(frame)}\r\n\r\n".encode())
                self.wfile.write(frame)
                self.wfile.write(b"\r\n")
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass


def main():
    listar_puertos()

    lector_cam = LectorCamara(CAMERA_PORT)
    lector_sensor = LectorSensor(SENSOR_PORT)
    lector_cam.start()
    lector_sensor.start()

    servidor = ThreadingHTTPServer(("0.0.0.0", HTTP_PORT), Handler)
    ip = obtener_ip_local()
    print()
    print("Servidor corriendo. Abre esto en el navegador del visor VR:")
    print()
    print(f"    http://{ip}:{HTTP_PORT}/")
    print()
    print("Presiona Ctrl+C para detener.")

    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        lector_cam.detener()
        lector_sensor.detener()
        servidor.shutdown()


if __name__ == "__main__":
    main()
