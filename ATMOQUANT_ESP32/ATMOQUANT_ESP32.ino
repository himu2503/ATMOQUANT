/*
 * =========================================================================
 *  ATMOQUANT - ESP32 Firmware (Render HTTPS Cloud Ready)
 *  Version: 3.3.0
 * =========================================================================
 *  WIRING:
 *  - SHT41: SDA -> GPIO 21, SCL -> GPIO 22, VCC -> 3.3V, GND -> GND
 *  - GPS:   TX  -> GPIO 26, RX  -> GPIO 25, VCC -> 3.3V/5V, GND -> GND
 * =========================================================================
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <WiFiClientSecure.h>
#include <Adafruit_SHT4x.h>
#include <Wire.h>
#include <TinyGPS++.h>

// Sensor & GPS Objects
Adafruit_SHT4x sht4;
TinyGPSPlus gps;

// Pin Definitions
const int GPS_RX_PIN = 26; // ESP32 receives from GPS TX
const int GPS_TX_PIN = 25; // ESP32 transmits to GPS RX

// Transmission interval: 3000 ms (3 seconds)
const unsigned long INTERVAL_MS = 3000; 

// =========================================================================
// UNIQUE DEVICE ID: Change this for each ESP32! (e.g. "ATMO-01", "ATMO-02")
// =========================================================================
const char* deviceId = "ATMO-08";

// Wi-Fi Credentials
const char* ssid = "ATMOQUANT";
const char* password = "qkvh8198";

// =========================================================================
// Server URL pointing to your Render cloud deployment:
// =========================================================================
String serverName = "http://10.119.216.49:8000/default.php";

HardwareSerial GPS_Serial(1);

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.println("\n--- ATMOQUANT ESP32 Starting ---");

  // Initialize GPS UART on pins 26 (RX) and 25 (TX)
  GPS_Serial.begin(9600, SERIAL_8N1, GPS_RX_PIN, GPS_TX_PIN);

  // Initialize I2C for SHT41 on SDA=21, SCL=22
  Wire.begin(21, 22);

  if (!sht4.begin()) {
    Serial.println("ERROR: Could not find SHT4x sensor! Check SDA/SCL wiring.");
    while (1) {
      delay(1000);
    }
  }
  Serial.println("SUCCESS: SHT4x sensor initialized.");
  sht4.setPrecision(SHT4X_HIGH_PRECISION);
  sht4.setHeater(SHT4X_NO_HEATER);

  // Connect to Wi-Fi
  connectToWiFi();

  // Instant Boot Ping
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("Sending immediate boot packet...");
    updateReadings();
  }
}

void loop() {
  static unsigned long previousMillis = 0;
  unsigned long currentMillis = millis();

  // Continuously feed GPS serial bytes
  updateGPS();

  // Periodic transmission every 3 seconds
  if (currentMillis - previousMillis >= INTERVAL_MS) {
    previousMillis = currentMillis;
    if (WiFi.status() != WL_CONNECTED) {
      Serial.println("WiFi dropped. Reconnecting...");
      connectToWiFi();
    }
    updateReadings();
  }
}

void connectToWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi: ");
  Serial.print(ssid);

  int retries = 0;
  while (WiFi.status() != WL_CONNECTED && retries < 20) {
    delay(400);
    Serial.print(".");
    retries++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWiFi Connected! IP: " + WiFi.localIP().toString());
  } else {
    Serial.println("\nWiFi Connection failed. Will retry in loop.");
  }
}

void updateGPS() {
  while (GPS_Serial.available() > 0) {
    char c = GPS_Serial.read();
    Serial.write(c); // Print raw GPS data to Serial Monitor
    gps.encode(c);
  }
}

void updateReadings() {
  // Read SHT41 Temperature & Humidity
  sensors_event_t humidity, temp;
  sht4.getEvent(&humidity, &temp);

  float tempValue = temp.temperature;
  float humidityValue = humidity.relative_humidity;

  // Read GPS Coordinates
  float latitudeValue = gps.location.isValid() ? gps.location.lat() : 0.0;
  float longitudeValue = gps.location.isValid() ? gps.location.lng() : 0.0;

  // Format Date (YYYY-MM-DD)
  char dateBuf[16];
  if (gps.date.isValid() && gps.date.year() >= 2020) {
    snprintf(dateBuf, sizeof(dateBuf), "%04d-%02d-%02d", gps.date.year(), gps.date.month(), gps.date.day());
  } else {
    snprintf(dateBuf, sizeof(dateBuf), "N/A"); // Server auto-substitutes current date
  }

  // Format Time (Indian Standard Time: UTC + 5:30)
  // Only trust GPS time once GPS date/year is valid (avoids 00:00:00 UTC -> 05:30:00 before fix)
  char timeBuf[16];
  if (gps.time.isValid() && gps.date.isValid() && gps.date.year() >= 2020) {
    int hour = gps.time.hour();
    int minute = gps.time.minute();
    int second = gps.time.second();
    minute += 30;
    if (minute >= 60) {
      minute -= 60;
      hour += 1;
    }
    hour = (hour + 5) % 24;
    snprintf(timeBuf, sizeof(timeBuf), "%02d:%02d:%02d", hour, minute, second);
  } else {
    snprintf(timeBuf, sizeof(timeBuf), "N/A"); // Server auto-substitutes current IST time
  }

  Serial.println("----------------------------------------");
  Serial.printf("Device: %s\n", deviceId);
  Serial.printf("Temp: %.2f °C | Humidity: %.2f %%\n", tempValue, humidityValue);
  Serial.printf("Lat: %.6f | Lon: %.6f\n", latitudeValue, longitudeValue);
  Serial.printf("Date: %s | Time: %s\n", dateBuf, timeBuf);

  sendToServer(tempValue, humidityValue, latitudeValue, longitudeValue, String(dateBuf), String(timeBuf));
}

void sendToServer(float temperature, float humidity, float latitude, float longitude, String date, String time) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("Skipping send: WiFi not connected.");
    return;
  }

  HTTPClient http;
  String postData = "device_id=" + String(deviceId) +
                    "&temperature=" + String(temperature, 2) +
                    "&humidity=" + String(humidity, 2) +
                    "&latitude=" + String(latitude, 6) +
                    "&longitude=" + String(longitude, 6) +
                    "&date=" + date +
                    "&time=" + time;

  // IMPORTANT: Keep clients in scope for the entire HTTP request!
  WiFiClientSecure secureClient;
  WiFiClient standardClient;

  if (serverName.startsWith("https://")) {
    secureClient.setInsecure(); // Allows HTTPS on Render/Cloudflare without CA cert file
    http.begin(secureClient, serverName);
  } else {
    http.begin(standardClient, serverName);
  }

  http.addHeader("Content-Type", "application/x-www-form-urlencoded");
  http.setTimeout(5000); // 5-second timeout for cloud networks

  int httpCode = http.POST(postData);

  if (httpCode > 0) {
    String payload = http.getString();
    Serial.printf("Server Response [%d]: %s\n", httpCode, payload.c_str());
  } else {
    Serial.printf("HTTP POST Error: %s (code %d)\n", http.errorToString(httpCode).c_str(), httpCode);
  }

  http.end();
}
