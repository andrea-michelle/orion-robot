from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, UltrasonicSensor
from pybricks.parameters import Port, Direction
from pybricks.tools import wait, StopWatch

# --- Configuracion de canales ---
hub = PrimeHub(broadcast_channel=48, observe_channels=[47])

# --- Motores de las piernas ---
left_leg = Motor(Port.C)
right_leg = Motor(Port.D, Direction.COUNTERCLOCKWISE)

# --- Sensor ultrasonico del lado izquierdo ---
LEFT_SENSOR_PORT = Port.F
left_sensor = UltrasonicSensor(LEFT_SENSOR_PORT)

# --- Sensor ultrasonico de abajo (detecta grietas en el piso, Puerto E) ---
BOTTOM_SENSOR_PORT = Port.E
bottom_sensor = UltrasonicSensor(BOTTOM_SENSOR_PORT)

# --- Motor del dispensador ---
DISPENSER_PORT = Port.A
dispenser_motor = Motor(DISPENSER_PORT)
DISPENSER_SPEED = 300

OBSTACLE_DISTANCE = 40
GAP_DISTANCE = 100
DEBUG = True

TURN_SPEED = 300
TURN_MOTOR_ANGLE = 50
MAX_SPEED = 900

# --- Para convertir grados de motor a distancia real ---
DIAMETRO_RUEDA_MM = 41.7
CIRCUNFERENCIA_RUEDA_MM = 3.14159265 * DIAMETRO_RUEDA_MM  # ~131.0 mm por vuelta completa (360 grados)
TIMEOUT = 200
SUMMARY_TIMEOUT = 3000

last_signal_time = 0
watch = StopWatch()
grieta_activa = False
obstaculo_activo = False  # evita re-esquivar en cada vuelta del loop

inspeccion_iniciada = False
resumen_reproducido = False
grietas_detectadas = 0
grietas_historial = []  # (numero, segundos, distancia_mm_que_activo)
resumen_visible = False
reporte_listo = False   # se pone True cuando ya hay un reporte para mostrar
ultimo_print_reporte = 0  # controla cada cuanto se repite el reporte, sin bloquear el loop

# =========================================================
# Registro para el reporte
# =========================================================
# Distancia recorrida, medida en GRADOS DE MOTOR acumulados. La conversion
# a metros usa el diametro de rueda; con el mecanismo de piernas es una
# aproximacion hasta calibrarlo.
distancia_grados_izq = 0
distancia_grados_der = 0
ultimo_angulo_izq = left_leg.angle()
ultimo_angulo_der = right_leg.angle()

def clamp(value, low, high):
    return max(low, min(high, value))

def esquivar_derecha():
    left_leg.stop()
    right_leg.stop()
    left_leg.run_angle(TURN_SPEED, TURN_MOTOR_ANGLE, wait=False)
    right_leg.run_angle(TURN_SPEED, -TURN_MOTOR_ANGLE, wait=True)

def activar_dispensador():
    hub.speaker.beep()
    dispenser_motor.run_angle(DISPENSER_SPEED, 20, wait=True)
    dispenser_motor.run_angle(DISPENSER_SPEED, -20, wait=True)

def imprimir_reporte():
    # =========================================================
    # Imprime el reporte completo por USB (Pybricks Code debe
    # estar conectado para verlo en la consola). El formato CSV
    # se puede copiar directo a una hoja de calculo.
    # =========================================================
    # Conversion de grados a metros, usando la rueda de 41.7mm
    distancia_izq_m = (distancia_grados_izq / 360) * (CIRCUNFERENCIA_RUEDA_MM / 1000)
    distancia_der_m = (distancia_grados_der / 360) * (CIRCUNFERENCIA_RUEDA_MM / 1000)

    print("=== REPORTE DE INSPECCION ===")
    print("distancia_motor_izq_grados," + str(distancia_grados_izq))
    print("distancia_motor_der_grados," + str(distancia_grados_der))
    print("distancia_izq_metros," + str(distancia_izq_m))
    print("distancia_der_metros," + str(distancia_der_m))
    print("total_activaciones_sensor_E," + str(grietas_detectadas))
    print("--- detalle_activaciones (numero,segundos,distancia_mm) ---")
    for numero, segundos, dist_mm in grietas_historial:
        print(str(numero) + "," + str(segundos) + "," + str(dist_mm))
    print("=== FIN REPORTE ===")

def reproducir_resumen():
    hub.display.off()
    wait(200)

    if grietas_detectadas == 0:
        hub.speaker.beep(400, 600)
    else:
        for numero, segundos, dist_mm in grietas_historial:
            hub.display.number(min(numero, 99))
            hub.speaker.beep(600, 150)
            wait(400)
        wait(300)
        hub.display.number(min(grietas_detectadas, 99))

    # =========================================================
    # Como el robot corre desconectado durante la prueba, el
    # print() se perderia si nadie esta viendo la consola en ese
    # instante. Por eso se marca "reporte listo" y se repite en el
    # loop principal: al conectar el cable USB (aunque sea minutos
    # despues), Pybricks Code lo muestra solo.
    global reporte_listo
    reporte_listo = True

while True:
    distance = left_sensor.distance()
    bottom_distance = bottom_sensor.distance()

    # --- Acumular distancia recorrida (en grados de motor) ---
    angulo_izq_actual = left_leg.angle()
    angulo_der_actual = right_leg.angle()
    distancia_grados_izq += abs(angulo_izq_actual - ultimo_angulo_izq)
    distancia_grados_der += abs(angulo_der_actual - ultimo_angulo_der)
    ultimo_angulo_izq = angulo_izq_actual
    ultimo_angulo_der = angulo_der_actual

    if DEBUG and not resumen_visible:
        hub.display.number(min(9, distance // 10))

    if bottom_distance > GAP_DISTANCE:
        if not grieta_activa:
            grietas_detectadas += 1
            # Tambien guardamos la distancia (mm) que activo el sensor
            grietas_historial.append(
                (grietas_detectadas, watch.time() // 1000, bottom_distance)
            )
            activar_dispensador()
            grieta_activa = True
    else:
        grieta_activa = False

    obstaculo_detectado = distance <= OBSTACLE_DISTANCE

    data = hub.ble.observe(47)

    if data is not None:
        forward, turn = data
        last_signal_time = watch.time()

        if not inspeccion_iniciada:
            inspeccion_iniciada = True
            resumen_reproducido = False
            resumen_visible = False
            grietas_detectadas = 0
            grietas_historial = []
            # Reinicia el conteo de distancia al empezar una inspeccion nueva
            distancia_grados_izq = 0
            distancia_grados_der = 0

        if obstaculo_detectado:
            if not obstaculo_activo:
                # Solo esquiva UNA VEZ al detectar el obstaculo,
                # no en cada vuelta del loop mientras siga cerca (si no,
                # el control remoto se congelaria si el robot
                # queda cerca de una pared).
                esquivar_derecha()
                obstaculo_activo = True
        else:
            obstaculo_activo = False
            left_speed = clamp(forward + turn, -MAX_SPEED, MAX_SPEED)
            right_speed = clamp(forward - turn, -MAX_SPEED, MAX_SPEED)
            left_leg.run(left_speed)
            right_leg.run(right_speed)

    else:
        if watch.time() - last_signal_time > TIMEOUT:
            left_leg.stop()
            right_leg.stop()

        if (inspeccion_iniciada and not resumen_reproducido
                and watch.time() - last_signal_time > SUMMARY_TIMEOUT):
            reproducir_resumen()
            resumen_reproducido = True
            resumen_visible = True
            inspeccion_iniciada = False

    # Si ya hay un reporte listo (la inspeccion termino),
    # lo repetimos cada ~3 segundos SIN afectar la velocidad del
    # bucle principal (que debe seguir corriendo cada 50ms para
    # que el control siga respondiendo normal en todo momento).
    if reporte_listo and watch.time() - ultimo_print_reporte > 3000:
        imprimir_reporte()
        ultimo_print_reporte = watch.time()

    wait(50)
