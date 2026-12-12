// albus-Auto: ESP32 + L298N. Das Auto macht ein eigenes WLAN auf ("albus-car") und hört auf Port 8080.
// Befehle (je eine Zeile): F vor, B zurück, L links, R rechts, S stopp. Ohne Befehl stoppt es nach 2 s.
#include <WiFi.h>
const int IN1 = 26, IN2 = 27, IN3 = 14, IN4 = 12;  // Pins am L298N anpassen
WiFiServer server(8080);
unsigned long last = 0;

void drive(int a, int b, int c, int d) {
  digitalWrite(IN1, a); digitalWrite(IN2, b); digitalWrite(IN3, c); digitalWrite(IN4, d);
}

void setup() {
  int pins[] = {IN1, IN2, IN3, IN4};
  for (int p : pins) pinMode(p, OUTPUT);
  WiFi.softAP("albus-car", "albus1234");  // Adresse: 192.168.4.1
  server.begin();
}

void loop() {
  WiFiClient c = server.available();
  while (c && c.connected()) {
    if (c.available()) {
      char k = c.read();
      last = millis();
      if (k == 'F') drive(1, 0, 1, 0);
      else if (k == 'B') drive(0, 1, 0, 1);
      else if (k == 'L') drive(0, 1, 1, 0);
      else if (k == 'R') drive(1, 0, 0, 1);
      else if (k == 'S') drive(0, 0, 0, 0);
    }
    if (millis() - last > 2000) drive(0, 0, 0, 0);  // Sicherheit: Verbindung weg = anhalten
  }
  drive(0, 0, 0, 0);
}
