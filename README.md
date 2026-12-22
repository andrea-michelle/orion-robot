# O.R.I.O.N.

**Object Recognition Intelligent Operational Navigator**

<p align="center">
  <img src="img/orion-catedral.jpg" width="420" />
</p>

Orion es un robot para inspeccionar edificios históricos. Camina por el piso, detecta grietas y daños, deja una marca justo donde los encontró y al final saca un reporte. También manda el video de su cámara y la temperatura y humedad del lugar en vivo a unos Meta Quest.

Lo hicimos en el equipo **RoboTigers** para la WRO 2026 (Future Innovators Senior) y lo probamos en la Catedral de Comayagua, Honduras.

---

## Cómo funciona

El movimiento son dos LEGO SPIKE Prime Hubs con [Pybricks](https://pybricks.com/) que se hablan por Bluetooth (BLE broadcast). La transmisión usa una M-Vision Cam y un MATRIX Mini R4 conectados a una laptop.

| Parte | Archivo | Qué hace |
|---|---|---|
| Control | `control.py` | Control por inclinación: lee el giroscopio del hub y manda velocidad y giro |
| Vehículo | `vehiculo.py` | Camina, esquiva paredes, detecta grietas, marca el punto y arma el reporte |
| Cámara | `transmision/main.py` | Corre en la M-Vision Cam: toma la imagen, la pasa a JPEG y la manda por USB |
| Servidor | `transmision/stream_server.py` | Corre en la laptop: junta el video y los datos del sensor y los pone en una página para los Quest |
| Sensor | `transmision/sensor_mini_r4.ino` | Corre en el Mini R4: lee temperatura y humedad y las manda por serial |

```mermaid
flowchart LR
    subgraph mov[Movimiento]
        C[Control<br/>SPIKE Hub] -- "BLE canal 47<br/>velocidad y giro" --> V[Vehículo<br/>SPIKE Hub]
        V -- "reporte CSV<br/>por USB" --> R[(Reporte)]
    end
    subgraph tx[Transmisión]
        CAM[M-Vision Cam] -- "USB serial<br/>JPEG" --> L[Laptop<br/>stream_server.py]
        S[Mini R4<br/>DHT11] -- "USB serial<br/>temp,hum" --> L
        L -- "WiFi hotspot<br/>HTTP :8080" --> Q[Meta Quest]
    end
```

### Control remoto (`control.py`)

<p align="center">
  <img src="img/orion-caminando.gif" width="260" />
</p>

- **Gatillo:** el robot solo se mueve mientras aprietas el sensor de fuerza.
- **Inclinación:** inclinas el control para adelante o atrás y el robot va para ese lado; a los lados, gira. Entre más inclinas, más rápido va (zona muerta de 5°).
- **Luces:** la matriz muestra una flecha con la dirección y el sensor ultrasónico prende las luces del lado al que inclinas.
- **Fin de inspección:** si sueltas el gatillo por 1 s deja de transmitir y el vehículo sabe que ya terminó.

### Vehículo (`vehiculo.py`)

- **Grietas:** un ultrasónico apunta al piso. Si mide más de 100 mm es que hay un hueco o grieta, entonces suena un beep y el dispensador deja un marcador ahí mismo.
- **Paredes:** otro ultrasónico de lado mide la distancia a la pared. A 40 mm o menos gira para no chocar.
- **Distancia:** suma los grados de los motores de las piernas y los pasa a metros.
- **Reporte:** 3 s después de que el control deja de transmitir, hace un resumen (un beep y un número por cada grieta) e imprime un reporte CSV por USB.

```
=== REPORTE DE INSPECCION ===
distancia_motor_izq_grados,...
distancia_izq_metros,...
total_activaciones_sensor_E,...
--- detalle_activaciones (numero,segundos,distancia_mm) ---
1,12,134
=== FIN REPORTE ===
```

### Transmisión a los Meta Quest (`transmision/`)

- **Cámara:** la M-Vision Cam manda cada imagen por USB así: `0xAA 0x55` + 4 bytes de tamaño + JPEG.
- **Sensor:** el Mini R4 lee un DHT11 cada segundo, lo enseña en su OLED y lo manda por serial como `temperatura,humedad`.
- **Servidor:** `stream_server.py` lee los dos puertos COM a la vez (un hilo para cada uno) y abre un servidor web en el puerto 8080.
- **Visor:** en el navegador de los Quest se ve el video en pantalla completa con la temperatura y humedad en una esquina. La página pide una imagen nueva cada 80 ms y los datos del sensor cada segundo.

| Ruta | Qué devuelve |
|---|---|
| `/` | La página con video y datos |
| `/frame` | Una imagen JPEG (la que usa la página) |
| `/stream` | Video MJPEG continuo |
| `/sensor` | Temperatura y humedad en JSON |
| `/update_sensor?temp=&hum=` | Para mandar los datos por WiFi en vez de cable |

---

## Fotos

<p align="center">
  <img src="img/orion-vista.jpg" width="260" />
  <img src="img/orion-campanario.jpg" width="260" />
  <img src="img/orion-control.jpg" width="260" />
</p>

---

## Hardware

**Control**
- SPIKE Prime Hub
- Sensor de fuerza (gatillo), puerto F
- Sensor ultrasónico (luces), puerto E

**Vehículo**
- SPIKE Prime Hub
- Motores de piernas: C (izquierda) y D (derecha)
- Motor del dispensador: A
- Ultrasónico de abajo (grietas): E
- Ultrasónico de lado (paredes): F

**Transmisión**
- M-Vision Cam (MS-010) por USB-C a la laptop
- MATRIX Mini R4 con DHT11 en D1
- Laptop con Windows y Python
- Meta Quest

---

## Cómo usarlo

1. Pon el firmware de Pybricks en los dos hubs desde [code.pybricks.com](https://code.pybricks.com).
2. Carga `vehiculo.py` en el hub del vehículo y `control.py` en el del control.
3. Prende los dos hubs. Usan los canales BLE 47 (control a vehículo) y 48.
4. Aprieta el gatillo e inclina el control para mover a Orion.
5. Cuando termines suelta el gatillo y conecta el vehículo por USB a Pybricks Code para ver el reporte.

### Transmisión

1. Guarda `transmision/main.py` en la M-Vision Cam (con el OpenMV IDE) para que arranque sola al prenderla.
2. Carga `sensor_mini_r4.ino` en el Mini R4 con el Arduino IDE (placa Arduino UNO R4 WiFi, librería `MatrixMiniR4`).
3. Conecta la cámara y el Mini R4 a la laptop. Revisa los puertos COM y cámbialos en `stream_server.py` si no son COM6 y COM7.
4. Instala lo necesario con `pip install -r requirements.txt`.
5. Corre `python transmision/stream_server.py`.
6. Prende el hotspot de Windows y conecta los Quest a esa red.
7. En el navegador de los Quest abre la dirección que sale en la consola, por ejemplo `http://192.168.137.1:8080/`.

### Valores que se pueden cambiar

| Variable | Archivo | Valor | Para qué |
|---|---|---|---|
| `SPEED` | control.py | 700 | Velocidad máxima |
| `TRIGGER_THRESHOLD` | control.py | 3 N | Fuerza mínima del gatillo |
| `GAP_DISTANCE` | vehiculo.py | 100 mm | Distancia al piso que cuenta como grieta |
| `OBSTACLE_DISTANCE` | vehiculo.py | 40 mm | Distancia a la pared para esquivar |
| `SUMMARY_TIMEOUT` | vehiculo.py | 3000 ms | Cuánto espera antes del resumen |
| `JPEG_QUALITY` | main.py | 60 | Calidad del video (más bajo = más fluido) |
| `CAMERA_PORT` / `SENSOR_PORT` | stream_server.py | COM6 / COM7 | Puertos de la cámara y del Mini R4 |
| `HTTP_PORT` | stream_server.py | 8080 | Puerto de la página para los Quest |

---

## Equipo

**RoboTigers** · Instituto Experimental Bilingüe La Salle · San Pedro Sula, Honduras

Licencia [MIT](LICENSE).
