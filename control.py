from pybricks.hubs import PrimeHub
from pybricks.pupdevices import ForceSensor, UltrasonicSensor
from pybricks.parameters import Port, Icon
from pybricks.tools import wait, StopWatch

# control manda en 47, escucha 48
hub = PrimeHub(broadcast_channel=47, observe_channels=[48])

# puertos
TRIGGER_PORT = Port.F   # gatillo (sensor de fuerza)
SENSOR_PORT = Port.E    # ultrasonico, solo para las luces

trigger_sensor = ForceSensor(TRIGGER_PORT)
sensor = UltrasonicSensor(SENSOR_PORT)

SPEED = 700  # antes 900, iba muy rapido
MAX_TILT = 60  # inclinacion maxima
DEAD_ZONE = 5  # menos de esto = 0
TRIGGER_THRESHOLD = 3  # newtons, bajar si no agarra

# si no se aprieta el gatillo en 1s deja de mandar señal
# asi el vehiculo sabe que termino y hace el resumen
IDLE_TIMEOUT = 1000

watch = StopWatch()
last_trigger_time = 0

def clamp(value, low, high):
    return max(low, min(high, value))

# flecha en la matriz segun la direccion
def mostrar_flecha(forward, turn):
    if forward == 0 and turn == 0:
        hub.display.off()
    elif forward > 0 and turn == 0:
        hub.display.icon(Icon.ARROW_DOWN)
    elif forward < 0 and turn == 0:
        hub.display.icon(Icon.ARROW_UP)
    elif forward == 0 and turn > 0:
        hub.display.icon(Icon.ARROW_RIGHT)
    elif forward == 0 and turn < 0:
        hub.display.icon(Icon.ARROW_LEFT)
    elif forward > 0 and turn > 0:
        hub.display.icon(Icon.ARROW_RIGHT_DOWN)
    elif forward > 0 and turn < 0:
        hub.display.icon(Icon.ARROW_LEFT_DOWN)
    elif forward < 0 and turn > 0:
        hub.display.icon(Icon.ARROW_RIGHT_UP)
    elif forward < 0 and turn < 0:
        hub.display.icon(Icon.ARROW_LEFT_UP)

while True:
    # pitch: adelante -, atras +
    # roll: izq -, der +
    pitch, roll = hub.imu.tilt()

    gatillo_apretado = trigger_sensor.pressed(TRIGGER_THRESHOLD)

    if not gatillo_apretado:
        # sin gatillo no se mueve
        forward = 0
        turn = 0
        sensor.lights.off()
        hub.display.off()
    else:
        last_trigger_time = watch.time()

        # adelante/atras
        if abs(pitch) < DEAD_ZONE:
            forward = 0
        else:
            forward_ratio = clamp(-pitch / MAX_TILT, -1, 1)
            forward = forward_ratio * SPEED

        # giro
        if abs(roll) < DEAD_ZONE:
            turn = 0
        else:
            turn_ratio = clamp(roll / MAX_TILT, -1, 1)
            turn = turn_ratio * SPEED

        # luces [sup_izq, sup_der, inf_izq, inf_der]
        if turn > 0:
            sensor.lights.on([100, 0, 100, 0])
        elif turn < 0:
            sensor.lights.on([0, 100, 0, 100])
        elif forward > 0:
            sensor.lights.on([100, 100, 0, 0])
        elif forward < 0:
            sensor.lights.on([0, 0, 100, 100])
        else:
            sensor.lights.on([20, 20, 20, 20])

        mostrar_flecha(forward, turn)

    # mandar al vehiculo
    if watch.time() - last_trigger_time > IDLE_TIMEOUT:
        hub.ble.broadcast(None)  # silencio = fin de inspeccion
    else:
        hub.ble.broadcast((int(forward), int(turn)))

    wait(50)
