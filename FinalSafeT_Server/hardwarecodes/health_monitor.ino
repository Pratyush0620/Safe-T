#include <ESP8266WiFi.h>
#include <PubSubClient.h>

#include <Wire.h>
#include "MAX30105.h"
#include "spo2_algorithm.h"

// =====================================================
// WIFI CONFIG
// =====================================================

const char* ssid = "TITAN";
const char* password = "11221122";

// =====================================================
// MQTT CONFIG
// =====================================================

const char* mqtt_server = "broker.emqx.io";

const char* topic_band   = "safet/band";
const char* topic_status = "safet/status";

// =====================================================
// PIN CONFIGURATION
// =====================================================

#define BUTTON_PIN D7

// RGB LED PINS
// RED   -> D0
// GREEN -> D1
// BLUE  -> D2

#define RED_LED    D0
#define GREEN_LED  D1
#define BLUE_LED   D2

// MAX30102
// SDA -> D6
// SCL -> D5

// =====================================================
// BUTTON SETTINGS
// =====================================================

#define DEBOUNCE_MS          50
#define DOUBLE_CLICK_GAP_MS  400

// =====================================================
// SENSOR SETTINGS
// =====================================================

#define SAMPLE_SIZE          100
#define REFRESH_SIZE         25
#define FINGER_THRESHOLD     50000

#define TOTAL_READINGS       15

// =====================================================
// MQTT TIMEOUT SETTINGS
// =====================================================

#define MQTT_TIMEOUT 5000

unsigned long lastMQTTMessageTime = 0;

// =====================================================
// OBJECTS
// =====================================================

MAX30105 sensor;

WiFiClient espClient;
PubSubClient client(espClient);

// =====================================================
// BUTTON VARIABLES
// =====================================================

bool buttonState = HIGH;
bool buttonRaw   = HIGH;

unsigned long lastChangeMs = 0;

int clickCount = 0;

unsigned long firstClickMs = 0;

// =====================================================
// SENSOR VARIABLES
// =====================================================

uint32_t irBuffer[SAMPLE_SIZE];
uint32_t redBuffer[SAMPLE_SIZE];

int32_t spo2;
int8_t validSPO2;

int32_t heartRate;
int8_t validHeartRate;

bool fingerDetected = false;

unsigned long lastPublishTime = 0;

// =====================================================
// WIFI CONNECT
// =====================================================

void setup_wifi() {

  delay(10);

  Serial.println();
  Serial.print("Connecting to ");
  Serial.println(ssid);

  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {

    delay(500);

    Serial.print(".");
  }

  Serial.println("");
  Serial.println("WiFi connected");

  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());
}

// =====================================================
// RED LED BLINK FUNCTION
// =====================================================

void blinkRedLED() {

  digitalWrite(GREEN_LED, LOW);
  digitalWrite(BLUE_LED, LOW);

  for (int i = 0; i < 3; i++) {

    digitalWrite(RED_LED, HIGH);
    delay(150);

    digitalWrite(RED_LED, LOW);
    delay(150);
  }
}

// =====================================================
// MQTT CALLBACK
// =====================================================

void callback(char* topic, byte* payload, unsigned int length) {

  String message = "";

  for (int i = 0; i < length; i++) {

    message += (char)payload[i];
  }

  Serial.print("Message Received: ");
  Serial.println(message);

  // Update timestamp
  lastMQTTMessageTime = millis();

  // =================================================
  // JSON STATUS PARSE
  // =================================================

  int status = -1;

  int index = message.indexOf(":");

  if (index != -1) {

    String value = message.substring(index + 1);

    value.replace("}", "");
    value.replace(" ", "");

    status = value.toInt();
  }

  Serial.print("Parsed Status: ");
  Serial.println(status);

  // =================================================
  // RESET LEDS
  // =================================================

  digitalWrite(RED_LED, LOW);
  digitalWrite(GREEN_LED, LOW);
  digitalWrite(BLUE_LED, LOW);

  // =================================================
  // STATUS HANDLING
  // =================================================

  // SAFE
  if (status == 0) {

    digitalWrite(GREEN_LED, HIGH);

    Serial.println("SAFE STATUS");
  }

  // WARNING
  else if (status == 1) {

    digitalWrite(BLUE_LED, HIGH);

    Serial.println("WARNING STATUS");
  }

  // CRITICAL
  else if (status == 2) {

    digitalWrite(RED_LED, HIGH);

    Serial.println("CRITICAL STATUS");
  }

  else {

    Serial.println("UNKNOWN STATUS");
  }
}

// =====================================================
// MQTT FALLBACK
// =====================================================

void mqttFallbackCheck() {

  if (millis() - lastMQTTMessageTime > MQTT_TIMEOUT) {

    static bool blinkState = false;
    static unsigned long lastBlink = 0;

    if (millis() - lastBlink > 500) {

      lastBlink = millis();

      blinkState = !blinkState;

      // OFF all LEDs
      digitalWrite(RED_LED, LOW);
      digitalWrite(GREEN_LED, LOW);

      // Blink BLUE LED
      digitalWrite(BLUE_LED, blinkState);

      Serial.println("MQTT TIMEOUT -> BLUE BLINK");
    }
  }
}

// =====================================================
// MQTT RECONNECT
// =====================================================

void reconnect() {

  while (!client.connected()) {

    Serial.print("Attempting MQTT connection...");

    String clientId = "ESP8266Band-";
    clientId += String(random(0xffff), HEX);

    if (client.connect(clientId.c_str())) {

      Serial.println("connected");

      client.subscribe(topic_status);

    } else {

      Serial.print("failed, rc=");
      Serial.print(client.state());

      Serial.println(" try again in 5 seconds");

      delay(5000);
    }
  }
}

// =====================================================
// SETUP
// =====================================================

void setup() {

  Serial.begin(115200);

  pinMode(BUTTON_PIN, INPUT_PULLUP);

  // RGB LEDs
  pinMode(RED_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(BLUE_LED, OUTPUT);

  digitalWrite(RED_LED, LOW);
  digitalWrite(GREEN_LED, LOW);
  digitalWrite(BLUE_LED, LOW);

  // WIFI
  setup_wifi();

  // MQTT
  client.setServer(mqtt_server, 1883);

  client.setCallback(callback);

  // MAX30102
  Wire.begin(D6, D5);

  if (!sensor.begin(Wire, I2C_SPEED_FAST)) {

    Serial.println("MAX30102 NOT FOUND");

    while (1);
  }

  sensor.setup(
    60,
    4,
    2,
    100,
    411,
    4096
  );

  Serial.println("SYSTEM READY");

  // Initial Sensor Buffer Fill
  for (int i = 0; i < SAMPLE_SIZE; i++) {

    while (!sensor.check());

    redBuffer[i] = sensor.getRed();
    irBuffer[i]  = sensor.getIR();
  }

  // Initialize timeout timer
  lastMQTTMessageTime = millis();
}

// =====================================================
// MAIN LOOP
// =====================================================

void loop() {

  if (!client.connected()) {

    reconnect();
  }

  client.loop();

  mqttFallbackCheck();

  taskButton();

  taskSensor();
}

// =====================================================
// BUTTON TASK
// =====================================================

void taskButton() {

  unsigned long now = millis();

  bool raw = digitalRead(BUTTON_PIN);

  if (raw != buttonRaw) {

    buttonRaw = raw;

    lastChangeMs = now;
  }

  if ((now - lastChangeMs) >= DEBOUNCE_MS) {

    if (buttonRaw != buttonState) {

      buttonState = buttonRaw;

      if (buttonState == LOW) {

        blinkRedLED();

        clickCount++;

        if (clickCount == 1) {

          firstClickMs = now;
        }

        else if (clickCount == 2) {

          if ((now - firstClickMs) <= DOUBLE_CLICK_GAP_MS) {

            Serial.println("\nEMERGENCY");
          }

          clickCount = 0;
        }
      }
    }
  }

  if (clickCount == 1 &&
      (now - firstClickMs) > DOUBLE_CLICK_GAP_MS) {

    Serial.println("\nFOUL");

    clickCount = 0;
  }
}

// =====================================================
// SENSOR TASK
// =====================================================

void taskSensor() {

  if (!sensor.check()) return;

  static int newSamples = 0;

  uint32_t irValue  = sensor.getIR();
  uint32_t redValue = sensor.getRed();

  // =================================================
  // NO FINGER
  // =================================================

  if (irValue < FINGER_THRESHOLD) {

    fingerDetected = false;

    newSamples = 0;

    if (millis() - lastPublishTime >= 2000) {

      lastPublishTime = millis();

      String payload = "{";
      payload += "\"finger\":false,";
      payload += "\"pulse\":0,";
      payload += "\"spo2\":0";
      payload += "}";

      client.publish(topic_band, payload.c_str());

      Serial.println("\nNO FINGER DETECTED");

      Serial.println("Published To MQTT:");
      Serial.println(payload);
    }

    return;
  }

  fingerDetected = true;

  // =================================================
  // BUFFER UPDATE
  // =================================================

  redBuffer[SAMPLE_SIZE - REFRESH_SIZE + newSamples] = redValue;

  irBuffer[SAMPLE_SIZE - REFRESH_SIZE + newSamples] = irValue;

  newSamples++;

  if (newSamples < REFRESH_SIZE) return;

  newSamples = 0;

  for (int i = REFRESH_SIZE; i < SAMPLE_SIZE; i++) {

    redBuffer[i - REFRESH_SIZE] = redBuffer[i];

    irBuffer[i - REFRESH_SIZE] = irBuffer[i];
  }

  // =================================================
  // CALCULATE READINGS
  // =================================================

  long totalHR = 0;
  long totalSpO2 = 0;

  int validCount = 0;

  for (int i = 0; i < TOTAL_READINGS; i++) {

    maxim_heart_rate_and_oxygen_saturation(
      irBuffer,
      SAMPLE_SIZE,
      redBuffer,
      &spo2,
      &validSPO2,
      &heartRate,
      &validHeartRate
    );

    if (validHeartRate && validSPO2) {

      totalHR += heartRate;
      totalSpO2 += spo2;

      validCount++;
    }

    yield();
  }

  int finalHR = 0;
  int finalSpO2 = 0;

  if (validCount > 0) {

    finalHR = totalHR / validCount;
    finalSpO2 = totalSpO2 / validCount;
  }

  // =================================================
  // PRINT DATA
  // =================================================

  Serial.println("\n======================================");
  Serial.println("        HEALTH SENSOR DATA");
  Serial.println("======================================");

  Serial.print("Finger      : ");

  if (fingerDetected) {
    Serial.println("TRUE");
  } else {
    Serial.println("FALSE");
  }

  Serial.print("Pulse Rate  : ");

  if (validCount > 0) {

    Serial.print(finalHR);
    Serial.println(" BPM");

  } else {

    Serial.println("0 BPM");
  }

  Serial.print("SpO2 Level  : ");

  if (validCount > 0) {

    Serial.print(finalSpO2);
    Serial.println(" %");

  } else {

    Serial.println("0 %");
  }

  Serial.println("======================================");

  // =================================================
  // MQTT PUBLISH
  // =================================================

  if (millis() - lastPublishTime >= 2000) {

    lastPublishTime = millis();

    String payload = "{";

    payload += "\"finger\":";
    payload += fingerDetected ? "true" : "false";
    payload += ",";

    payload += "\"pulse\":";
    payload += String(finalHR);
    payload += ",";

    payload += "\"spo2\":";
    payload += String(finalSpO2);

    payload += "}";

    client.publish(topic_band, payload.c_str());

    Serial.println("Published To MQTT:");
    Serial.println(payload);
  }
}