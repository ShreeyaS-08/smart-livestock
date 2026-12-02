// Animal GPS Tracker - ESP32-C3 + NEO-6M
// Your original GPS code is kept exactly as it was.
// NEW: ANIMAL_ID, and the sendGpsData() function that prints one
//      machine-readable line for the Python program (gps_reader.py).
//
// Machine line format:  GPS,COW001,12.966997,77.711693,12*2B
//                       GPS,<animal id>,<latitude>,<longitude>,<satellites>*<checksum>
//
// Board: ESP32C3 Dev Module   Port: COM5   Baud (Serial Monitor): 115200

#include <TinyGPSPlus.h>

TinyGPSPlus gps;
HardwareSerial gpsSerial(1);

#define GPS_RX 4
#define GPS_TX 5

// NEW: must be EXACTLY the Animal ID registered on the website
#define ANIMAL_ID "COW001"

unsigned long lastDisplay = 0;

// NEW: print one GPS line that Python can read
void sendGpsData() {
  String message = "GPS,";
  message += ANIMAL_ID;
  message += ",";
  message += String(gps.location.lat(), 6);
  message += ",";
  message += String(gps.location.lng(), 6);
  message += ",";
  message += String(gps.satellites.value());

  // Checksum: lets Python detect a damaged line
  byte checksum = 0;
  for (unsigned int i = 0; i < message.length(); i++) {
    checksum ^= message[i];
  }

  Serial.print(message);
  Serial.print("*");
  if (checksum < 16) Serial.print("0");
  Serial.println(checksum, HEX);
}

void setup() {
  Serial.begin(115200);

  gpsSerial.begin(9600, SERIAL_8N1, GPS_RX, GPS_TX);

  Serial.println();
  Serial.println("================================");
  Serial.println("       ANIMAL GPS TRACKER");
  Serial.println("================================");
  Serial.println("ESP32-C3 INITIALIZED");
  Serial.println("GPS TEST STARTED");
  Serial.println("Waiting for GPS data...");
}

void loop() {

  while (gpsSerial.available() > 0) {
    char c = gpsSerial.read();

    gps.encode(c);
  }

  if (millis() - lastDisplay >= 2000) {
    lastDisplay = millis();

    Serial.println();
    Serial.println("---------- GPS STATUS ----------");

    Serial.print("GPS Characters Received: ");
    Serial.println(gps.charsProcessed());

    if (gps.location.isValid()) {

      Serial.println("GPS STATUS: LOCATION FOUND");

      Serial.print("Latitude: ");
      Serial.println(gps.location.lat(), 6);

      Serial.print("Longitude: ");
      Serial.println(gps.location.lng(), 6);

      Serial.print("Satellites: ");
      Serial.println(gps.satellites.value());

      // NEW: send to the website only if the fix is fresh (updated in the last 5 seconds)
      if (gps.location.age() < 5000) {
        sendGpsData();
      }

    } else {

      Serial.println("GPS STATUS: WAITING FOR FIX");

      if (gps.charsProcessed() == 0) {
        Serial.println("WARNING: NO GPS DATA RECEIVED");
      } else {
        Serial.println("GPS DATA RECEIVED, WAITING FOR SATELLITES");
      }
    }

    Serial.println("--------------------------------");
  }
}
