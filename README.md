# O.R.I.O.N.

**Object Recognition Intelligent Operational Navigator**

<p align="center">
  <img src="img/orion-catedral.jpg" width="420" />
</p>

Robot de inspección de patrimonio histórico. Recorre el piso de edificios antiguos, detecta grietas y daños, marca el punto exacto y genera un reporte de la inspección. Además transmite el video de su cámara y la temperatura y humedad del lugar en vivo a unos lentes Meta Quest.

Proyecto del equipo **RoboTigers** para la World Robot Olympiad 2026, categoría Future Innovators Senior. Probado en la Catedral de Comayagua, Honduras.

---

## Cómo funciona

El movimiento usa dos LEGO SPIKE Prime Hubs programados en [Pybricks](https://pybricks.com/) que se comunican por Bluetooth (BLE broadcast). La transmisión usa una M-Vision Cam y un MATRIX Mini R4 conectados a una laptop.

| Parte | Archivo | Función |
|---|---|---|
| Control | `control.py` | Control remoto por inclinación: lee el giroscopio del hub y transmite velocidad de avance y de giro |
| Vehículo | `vehiculo.py` | Camina, esquiva paredes, detecta grietas, marca el punto y genera el reporte |
| Servidor | `transmision/stream_server.py` | Corre en la laptop: junta el video y los datos del sensor y los sirve en una página para los Meta Quest |
| Sensor | `transmision/sensor_mini_r4.ino` | Corre en el MATRIX Mini R4: lee temperatura y humedad y las manda por serial |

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

- **Gatillo de seguridad:** el robot solo se mueve mientras se aprieta el sensor de fuerza.
- **Dirección por inclinación:** inclinar el control hacia adelante o atrás mueve el robot en esa dirección, e inclinarlo a los lados lo hace girar. La velocidad es proporcional al ángulo, con zona muerta de 5°.
- **Indicadores:** la matriz de luces muestra una flecha con la dirección y las luces del sensor ultrasónico se encienden hacia el lado de la inclinación.
- **Fin de inspección:** después de 1 s sin gatillo deja de transmitir, y así el vehículo sabe que la inspección terminó.

### Vehículo (`vehiculo.py`)

- **Detección de grietas:** un sensor ultrasónico apunta al piso. Si la distancia supera 100 mm hay un hueco o grieta, y entonces el robot emite un beep y el dispensador deja un marcador físico en el punto exacto.
- **Esquiva de obstáculos:** un sensor ultrasónico lateral mide la distancia a la pared. A 40 mm o menos, el robot gira para evitar el choque.
- **Odometría:** acumula los grados de los motores de las piernas y los convierte a metros recorridos.
- **Resumen y reporte:** 3 s después de que el control deja de transmitir, el robot reproduce un resumen (un beep y un número por cada grieta) e imprime un reporte CSV por USB.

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

- **Cámara:** la M-Vision Cam manda cada imagen por USB con el formato `0xAA 0x55` + 4 bytes de tamaño + JPEG.
- **Sensor:** el Mini R4 lee un DHT11 cada segundo, muestra los valores en su pantalla OLED y los manda por serial como `temperatura,humedad`.
- **Servidor:** `stream_server.py` lee los dos puertos COM al mismo tiempo, cada uno en su propio hilo, y levanta un servidor web en el puerto 8080.
- **Visor:** en el navegador de los Meta Quest se ve el video en pantalla completa, con la temperatura y la humedad en una esquina. La página pide una imagen nueva cada 80 ms y los datos del sensor cada segundo.

| Ruta | Qué devuelve |
|---|---|
| `/` | Página con video y datos del sensor |
| `/frame` | Una imagen JPEG (la que usa la página) |
| `/stream` | Video MJPEG continuo |
| `/sensor` | Temperatura y humedad en JSON |
| `/update_sensor?temp=&hum=` | Recibe los datos por WiFi en vez de por cable |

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
- Sensor ultrasónico (indicador de luces), puerto E

**Vehículo**
- SPIKE Prime Hub
- Motores de piernas: puertos C (izquierda) y D (derecha)
- Motor del dispensador de marcadores: puerto A
- Sensor ultrasónico inferior (grietas): puerto E
- Sensor ultrasónico lateral (paredes): puerto F

**Transmisión**
- M-Vision Cam (MS-010), conectada a la laptop por USB-C
- MATRIX Mini R4 Controller con sensor DHT11 en el puerto D1
- Laptop con Windows y Python
- Lentes Meta Quest

---

## Cómo usarlo

1. Instala el firmware de Pybricks en ambos hubs desde [code.pybricks.com](https://code.pybricks.com).
2. Carga `vehiculo.py` en el hub del vehículo y `control.py` en el hub del control.
3. Enciende los dos hubs. Usan los canales BLE 47 (control a vehículo) y 48.
4. Aprieta el gatillo e inclina el control para mover a Orion.
5. Al terminar, suelta el gatillo. Conecta el vehículo por USB a Pybricks Code para ver el reporte.

### Transmisión

1. Carga `sensor_mini_r4.ino` en el Mini R4 desde el Arduino IDE (placa Arduino UNO R4 WiFi, librería `MatrixMiniR4`).
2. Conecta la cámara y el Mini R4 a la laptop. Revisa sus puertos COM y cámbialos en `stream_server.py` si es necesario (por defecto COM6 y COM7).
3. Instala las dependencias con `pip install -r requirements.txt`.
4. Corre `python transmision/stream_server.py`.
5. Activa el hotspot de Windows y conecta los Meta Quest a esa red.
6. En el navegador de los Quest, abre la dirección que muestra la consola, por ejemplo `http://192.168.137.1:8080/`.

### Parámetros ajustables

| Variable | Archivo | Valor | Qué controla |
|---|---|---|---|
| `SPEED` | control.py | 700 | Velocidad máxima enviada |
| `TRIGGER_THRESHOLD` | control.py | 3 N | Fuerza mínima del gatillo |
| `GAP_DISTANCE` | vehiculo.py | 100 mm | Distancia al piso que cuenta como grieta |
| `OBSTACLE_DISTANCE` | vehiculo.py | 40 mm | Distancia a la pared para esquivar |
| `SUMMARY_TIMEOUT` | vehiculo.py | 3000 ms | Espera antes del resumen |
| `CAMERA_PORT` / `SENSOR_PORT` | stream_server.py | COM6 / COM7 | Puertos de la cámara y del Mini R4 |
| `HTTP_PORT` | stream_server.py | 8080 | Puerto de la página para los Quest |

---

## Equipo

**RoboTigers** · Instituto Experimental Bilingüe La Salle · San Pedro Sula, Honduras

Código bajo licencia [MIT](LICENSE).
