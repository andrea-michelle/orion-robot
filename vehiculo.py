from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, UltrasonicSensor
from pybricks.parameters import Port, Direction
from pybricks.tools import wait, StopWatch

# vehiculo manda en 48, escucha al control en 47
hub = PrimeHub(broadcast_channel=48, observe_channels=[47])

# piernas
left_leg = Motor(Port.C)
right_leg = Motor(Port.D, Direction.COUNTERCLOCKWISE)

# sensor lateral (paredes)
LEFT_SENSOR_PORT = Port.F
left_sensor = UltrasonicSensor(LEFT_SENSOR_PORT)

# sensor de abajo (grietas)
BOTTOM_SENSOR_PORT = Port.E
bottom_sensor = UltrasonicSensor(BOTTOM_SENSOR_PORT)

# dispensador de marcadores
DISPENSER_PORT = Port.A
dispenser_motor = Motor(DISPENSER_PORT)
DISPENSER_SPEED = 300

OBSTACLE_DISTANCE = 40  # mm
GAP_DISTANCE = 100  # mm, mas que esto = grieta
DEBUG = True

TURN_SPEED = 300
TURN_MOTOR_ANGLE = 50
MAX_SPEED = 900

# para pasar grados a metros
DIAMETRO_RUEDA_MM = 41.7
CIRCUNFERENCIA_RUEDA_MM = 3.14159265 * DIAMETRO_RUEDA_MM  # ~131 mm por vuelta
TIMEOUT = 200
SUMMARY_TIMEOUT = 3000

last_signal_time = 0
watch = StopWatch()
grieta_activa = False
obstaculo_activo = False  # para no esquivar en cada loop

inspeccion_iniciada = False
resumen_reproducido = False
grietas_detectadas = 0
grietas_historial = []  # (numero, segundos, distancia_mm)
resumen_visible = False
reporte_listo = False
ultimo_print_reporte = 0

# distancia en grados de motor (aproximado, falta calibrar con las piernas)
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

# reporte por usb (conectar a pybricks code para verlo)
def imprimir_reporte():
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

    # el robot va sin cable, asi que el reporte se repite
    # hasta que lo conectemos
    global reporte_listo
    reporte_listo = True

while True:
    distance = left_sensor.distance()
    bottom_distance = bottom_sensor.distance()

    # sumar distancia recorrida
    angulo_izq_actual = left_leg.angle()
    angulo_der_actual = right_leg.angle()
    distancia_grados_izq += abs(angulo_izq_actual - ultimo_angulo_izq)
    distancia_grados_der += abs(angulo_der_actual - ultimo_angulo_der)
    ultimo_angulo_izq = angulo_izq_actual
    ultimo_angulo_der = angulo_der_actual

    if DEBUG and not resumen_visible:
        hub.display.number(min(9, distance // 10))

    # grieta
    if bottom_distance > GAP_DISTANCE:
        if not grieta_activa:
            grietas_detectadas += 1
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

        # empieza inspeccion nueva
        if not inspeccion_iniciada:
            inspeccion_iniciada = True
            resumen_reproducido = False
            resumen_visible = False
            grietas_detectadas = 0
            grietas_historial = []
            distancia_grados_izq = 0
            distancia_grados_der = 0

        if obstaculo_detectado:
            # esquiva solo una vez, si no se traba el control
            if not obstaculo_activo:
                esquivar_derecha()
                obstaculo_activo = True
        else:
            obstaculo_activo = False
            left_speed = clamp(forward + turn, -MAX_SPEED, MAX_SPEED)
            right_speed = clamp(forward - turn, -MAX_SPEED, MAX_SPEED)
            left_leg.run(left_speed)
            right_leg.run(right_speed)

    else:
        # sin señal
        if watch.time() - last_signal_time > TIMEOUT:
            left_leg.stop()
            right_leg.stop()

        if (inspeccion_iniciada and not resumen_reproducido
                and watch.time() - last_signal_time > SUMMARY_TIMEOUT):
            reproducir_resumen()
            resumen_reproducido = True
            resumen_visible = True
            inspeccion_iniciada = False

    # repetir reporte cada 3s sin trabar el loop
    if reporte_listo and watch.time() - ultimo_print_reporte > 3000:
        imprimir_reporte()
        ultimo_print_reporte = watch.time()

    wait(50)
