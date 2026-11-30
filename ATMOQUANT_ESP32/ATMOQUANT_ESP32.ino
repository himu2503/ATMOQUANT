/*
 * =========================================================================
 *  ATMOQUANT - ESP32 Firmware (High-Responsiveness)
 *  Version: 3.2.0
 * =========================================================================
 * 
 *  HARDWARE WIRING:
 *  ----------------
 *  1. SHT41 Temperature & Humidity Sensor (I2C):
 *     - VCC -> 3.3V
 *     - GND -> GND
 *     - SDA -> GPIO 21 (ESP32 D21)
 *     - SCL -> GPIO 22 (ESP32 D22)
 * 
 *  2. U-blox Neo-6M GPS Module (Serial / UART):
 *     - VCC -> 3.3V or 5V
 *     - GND -> GND
 *     - TX  -> GPIO 26 (ESP32 RX)  [GPS TX connects to ESP32 RX!]
 *     - RX  -> GPIO 25 (ESP32 TX)  [GPS RX connects to ESP32 TX!]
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

// High responsiveness: transmit every 2500 ms (2.5 seconds)
const unsigned long INTERVAL_MS = 2500; 

// Wi-Fi Credentials
const char* ssid = "ATMOQUANT";
const char* password = "qkvh8198";

// =========================================================================
// SERVER URL CONFIGURATION:
// Your PC's Wi-Fi IP is: 10.119.216.49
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

  // Instant Boot Ping: Send first packet immediately upon Wi-Fi connection
  // (Zero latency connection detection!)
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

  // Periodic transmission every INTERVAL_MS (2.5 seconds)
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
    gps.encode(GPS_Serial.read());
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

  // Format Date (YYYY-MM-DD) with zero padding
  char dateBuf[16];
  if (gps.date.isValid() && gps.date.year() >= 2020) {
    snprintf(dateBuf, sizeof(dateBuf), "%04d-%02d-%02d", gps.date.year(), gps.date.month(), gps.date.day());
  } else {
    snprintf(dateBuf, sizeof(dateBuf), "N/A"); // Server will auto-substitute server date
  }

  // Format Time (HH:MM:SS) with zero padding
  char timeBuf[16];
  if (gps.time.isValid()) {
    snprintf(timeBuf, sizeof(timeBuf), "%02d:%02d:%02d", gps.time.hour(), gps.time.minute(), gps.time.second());
  } else {
    snprintf(timeBuf, sizeof(timeBuf), "N/A"); // Server will auto-substitute server time
  }

  Serial.println("----------------------------------------");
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
  String postData = "temperature=" + String(temperature, 2) +
                    "&humidity=" + String(humidity, 2) +
                    "&latitude=" + String(latitude, 6) +
                    "&longitude=" + String(longitude, 6) +
                    "&date=" + date +
                    "&time=" + time;

  // Handle HTTPS vs HTTP
  if (serverName.startsWith("https://")) {
    WiFiClientSecure secureClient;
    secureClient.setInsecure();
    http.begin(secureClient, serverName);
  } else {
    WiFiClient standardClient;
    http.begin(standardClient, serverName);
  }

  http.addHeader("Content-Type", "application/x-www-form-urlencoded");
  http.setTimeout(3000); // 3-second timeout

  int httpCode = http.POST(postData);

  if (httpCode > 0) {
    String payload = http.getString();
    Serial.printf("Server Response [%d]: %s\n", httpCode, payload.c_str());
  } else {
    Serial.printf("HTTP POST Error: %s (code %d)\n", http.errorToString(httpCode).c_str(), httpCode);
  }

  http.end();
}
