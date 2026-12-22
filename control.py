from pybricks.hubs import PrimeHub
from pybricks.pupdevices import ForceSensor, UltrasonicSensor
from pybricks.parameters import Port, Icon
from pybricks.tools import wait, StopWatch

# --- Configuración de canales ---
# Este hub (control) TRANSMITE en el canal 47 y ESCUCHA el canal 48
hub = PrimeHub(broadcast_channel=47, observe_channels=[48])

# --- Puertos de los dispositivos del control ---
# AJUSTA estos puertos según en qué puerto físico conectaste cada uno
TRIGGER_PORT = Port.F   # Sensor de fuerza que usás como gatillo
SENSOR_PORT = Port.E    # Sensor ultrasónico (el de las luces)

trigger_sensor = ForceSensor(TRIGGER_PORT)
sensor = UltrasonicSensor(SENSOR_PORT)

# --- Velocidad máxima ---
# La bajamos un poco (antes 900) para que el vehículo ande más controlado.
# Ajustá este número si querés más o menos velocidad.
SPEED = 700

# --- Ángulo máximo que se usa como "inclinación completa" ---
MAX_TILT = 60

# --- Zona muerta: si te inclinas menos que esto, se considera 0 ---
DEAD_ZONE = 5

# --- Umbral del gatillo: fuerza en Newtons para considerar que está "apretado" ---
# El sensor mide de 0 a 10 N. Si lo apretás muy suave y no detecta, bajá este valor.
TRIGGER_THRESHOLD = 3

# --- Tiempo (ms) sin apretar el gatillo antes de dejar de transmitir del todo ---
# Si pasa este tiempo sin gatillo, se corta la transmisión
# (hub.ble.broadcast(None)) para que el vehículo note que el control dejó
# de mandar señal y pueda arrancar su temporizador de resumen
# (SUMMARY_TIMEOUT en vehiculo.py).
IDLE_TIMEOUT = 1000

watch = StopWatch()
last_trigger_time = 0

def clamp(value, low, high):
    return max(low, min(high, value))

def mostrar_flecha(forward, turn):
    # Muestra en la matriz de luces del control una flecha con la
    # dirección hacia la que se está moviendo el vehículo.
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
    # pitch = inclinación adelante(-)/atrás(+)
    # roll  = inclinación izquierda(-)/derecha(+)
    pitch, roll = hub.imu.tilt()

    # --- ¿Está apretado el gatillo? ---
    gatillo_apretado = trigger_sensor.pressed(TRIGGER_THRESHOLD)

    if not gatillo_apretado:
        # Si no apretás el gatillo, el robot se queda quieto
        # sin importar cómo esté inclinado el control.
        forward = 0
        turn = 0
        sensor.lights.off()
        hub.display.off()
    else:
        last_trigger_time = watch.time()

        # --- Adelante / atrás: proporcional al ángulo pitch ---
        if abs(pitch) < DEAD_ZONE:
            forward = 0
        else:
            # pitch negativo = agachado hacia adelante -> avanza (+)
            # pitch positivo = agachado hacia atrás    -> retrocede (-)
            forward_ratio = clamp(-pitch / MAX_TILT, -1, 1)
            forward = forward_ratio * SPEED

        # --- Izquierda / derecha: proporcional al ángulo roll ---
        if abs(roll) < DEAD_ZONE:
            turn = 0
        else:
            # roll positivo = inclinado a la derecha -> gira/avanza a la derecha
            # roll negativo = inclinado a la izquierda -> gira/avanza a la izquierda
            turn_ratio = clamp(roll / MAX_TILT, -1, 1)
            turn = turn_ratio * SPEED

        # --- Luces del sensor ultrasónico según hacia dónde te inclinás ---
        # sensor.lights.on([sup_izq, sup_der, inf_izq, inf_der]) valores 0-100
        # Si el orden de las luces no coincide con lo que ves físicamente,
        # solo reordená los 4 números de cada lista.
        if turn > 0:            # inclinado a la derecha
            sensor.lights.on([100, 0, 100, 0])
        elif turn < 0:          # inclinado a la izquierda
            sensor.lights.on([0, 100, 0, 100])
        elif forward > 0:       # inclinado hacia adelante
            sensor.lights.on([100, 100, 0, 0])
        elif forward < 0:       # inclinado hacia atrás
            sensor.lights.on([0, 0, 100, 100])
        else:
            # Gatillo apretado pero sin inclinación: luces tenues encendidas
            sensor.lights.on([20, 20, 20, 20])

        # --- Flecha en la matriz según la dirección de movimiento ---
        mostrar_flecha(forward, turn)

    # --- Enviar al vehículo: velocidad de avance y de giro ---
    if watch.time() - last_trigger_time > IDLE_TIMEOUT:
        # Hace rato que no apretás el gatillo: dejamos de transmitir del
        # todo (en vez de mandar (0,0) para siempre) para que el vehículo
        # note el silencio y pueda disparar su resumen de grietas.
        hub.ble.broadcast(None)
    else:
        hub.ble.broadcast((int(forward), int(turn)))

    wait(50)
