# O.R.I.O.N.

**Object Recognition Intelligent Operational Navigator**

Robot de inspección de patrimonio histórico. Recorre el piso de edificios antiguos, detecta grietas y daños, marca el punto exacto y genera un reporte de la inspección.

Proyecto del equipo **RoboTigers** para la World Robot Olympiad 2026, categoría Future Innovators Senior. Probado en la Catedral de Comayagua, Honduras.

---

## Cómo funciona

El sistema usa dos LEGO SPIKE Prime Hubs programados en [Pybricks](https://pybricks.com/) que se comunican por Bluetooth (BLE broadcast).

| Hub | Archivo | Función |
|---|---|---|
| Control | `control.py` | Control remoto por inclinación: lee el giroscopio del hub y transmite velocidad de avance y de giro |
| Vehículo | `vehiculo.py` | Camina, esquiva paredes, detecta grietas, marca el punto y genera el reporte |

### Control remoto (`control.py`)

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

---

## Cómo usarlo

1. Instala el firmware de Pybricks en ambos hubs desde [code.pybricks.com](https://code.pybricks.com).
2. Carga `vehiculo.py` en el hub del vehículo y `control.py` en el hub del control.
3. Enciende los dos hubs. Usan los canales BLE 47 (control a vehículo) y 48.
4. Aprieta el gatillo e inclina el control para mover a Orion.
5. Al terminar, suelta el gatillo. Conecta el vehículo por USB a Pybricks Code para ver el reporte.

### Parámetros ajustables

| Variable | Archivo | Valor | Qué controla |
|---|---|---|---|
| `SPEED` | control.py | 700 | Velocidad máxima enviada |
| `TRIGGER_THRESHOLD` | control.py | 3 N | Fuerza mínima del gatillo |
| `GAP_DISTANCE` | vehiculo.py | 100 mm | Distancia al piso que cuenta como grieta |
| `OBSTACLE_DISTANCE` | vehiculo.py | 40 mm | Distancia a la pared para esquivar |
| `SUMMARY_TIMEOUT` | vehiculo.py | 3000 ms | Espera antes del resumen |

---

## Equipo

**RoboTigers** · Instituto Experimental Bilingüe La Salle · San Pedro Sula, Honduras
