// cargar en el mini r4 (placa: arduino uno r4 wifi, libreria MatrixMiniR4)
// lee temp y humedad cada 1s, las pone en el oled y las manda por serial como "temp,hum"

#include <MatrixMiniR4.h>

float temp;
int hum;

void setup() {
  MiniR4.begin();
  Serial.begin(115200);

  MiniR4.OLED.clearDisplay();
  MiniR4.OLED.setTextSize(2);
  MiniR4.OLED.setCursor(5, 5);
  MiniR4.OLED.print("Iniciando...");
  MiniR4.OLED.display();
  delay(1000);
  MiniR4.OLED.setTextSize(1);
}

void loop() {
  MiniR4.D1.MXDHT.readTemperatureHumidity(temp, hum);

  // oled
  MiniR4.OLED.clearDisplay();
  MiniR4.OLED.setCursor(5, 5);
  MiniR4.OLED.print("Temp: " + String(temp, 1) + " C");
  MiniR4.OLED.setCursor(5, 20);
  MiniR4.OLED.print("Hum:  " + String(hum) + " %");
  MiniR4.OLED.display();

  // serial para el servidor
  Serial.print(temp, 1);
  Serial.print(",");
  Serial.println(hum);

  delay(1000);
}
