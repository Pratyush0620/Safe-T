#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <math.h>

// ---------------- WiFi Credentials ----------------
const char* ssid = "TITAN";
const char* password = "11221122";

// ---------------- MQTT Broker ----------------
const char* mqtt_server = "broker.emqx.io";
const int mqtt_port = 1883;

const char* client_id = "mqttx_a17b47c4";

// MQTT Topic
const char* topic = "safet/factory";

// ---------------- Pin Definitions ----------------
#define DHTPIN 4          // GPIO4
#define DHTTYPE DHT11

#define MQ2PIN 34         // Analog pin for MQ2

// ---------------- MQ2 Constants ----------------
const float RL = 5.0;     
const float Ro = 10.0;

const int ADC_MAX = 4095;     // ESP32 ADC Resolution
const float ADC_REF = 3.3;

// ---------------- Objects ----------------
WiFiClient espClient;
PubSubClient client(espClient);
DHT dht(DHTPIN, DHTTYPE);

// ---------------- WiFi Setup ----------------
void setup_wifi() {

  delay(10);

  Serial.println();
  Serial.print("Connecting to WiFi: ");
  Serial.println(ssid);

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {

    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi Connected!");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());
}

// ---------------- MQTT Reconnect ----------------
void reconnect() {

  while (!client.connected()) {

    Serial.print("Connecting to MQTT Broker...");

    if (client.connect(client_id)) {

      Serial.println("Connected!");
    }

    else {

      Serial.print("Failed, rc=");
      Serial.print(client.state());

      Serial.println(" Retrying in 5 seconds...");
      delay(5000);
    }
  }
}

// ---------------- Setup ----------------
void setup() {

  Serial.begin(115200);

  dht.begin();

  setup_wifi();

  client.setServer(mqtt_server, mqtt_port);

  // ESP32 ADC setup
  analogReadResolution(12); // 12-bit ADC (0-4095)
}

// ---------------- Main Loop ----------------
void loop() {

  // Ensure MQTT Connection
  if (!client.connected()) {
    reconnect();
  }

  client.loop();

  // -------- Read DHT11 --------
  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();

  if (isnan(temperature) || isnan(humidity)) {

    Serial.println("Failed to read DHT11!");
    delay(2000);
    return;
  }

  // -------- Read MQ2 --------
  int rawValue = analogRead(MQ2PIN);

  float voltage = (rawValue / (float)ADC_MAX) * ADC_REF;

  if (voltage <= 0) {

    Serial.println("Invalid MQ2 voltage!");
    delay(2000);
    return;
  }

  // -------- MQ2 Calculations --------
  float Rs = ((ADC_REF - voltage) / voltage) * RL;

  float ratio = Rs / Ro;

  // Approximate Gas Concentrations
  float co2_ppm      = 400 * pow(ratio, -1.4);
  float ammonia_ppm  = 25 * pow(ratio, -1.7);
  float alcohol_ppm  = 30 * pow(ratio, -1.6);
  float benzene_ppm  = 20 * pow(ratio, -1.5);

  // -------- AQI Calculation --------
  int aqi = 0;

  if (co2_ppm <= 600) {
    aqi = 50;
  }
  else if (co2_ppm <= 1000) {
    aqi = 100;
  }
  else if (co2_ppm <= 2000) {
    aqi = 150;
  }
  else if (co2_ppm <= 5000) {
    aqi = 200;
  }
  else {
    aqi = 300;
  }

  // -------- Serial Monitor Output --------
  Serial.println("\n========== AIR QUALITY DATA ==========");

  Serial.print("Temperature: ");
  Serial.print(temperature);
  Serial.println(" °C");

  Serial.print("Humidity: ");
  Serial.print(humidity);
  Serial.println(" %");

  Serial.print("Raw MQ2 Value: ");
  Serial.println(rawValue);

  Serial.print("CO2 PPM: ");
  Serial.println(co2_ppm, 2);

  Serial.print("Ammonia (NH3) PPM: ");
  Serial.println(ammonia_ppm, 2);

  Serial.print("Alcohol (C2H5OH) PPM: ");
  Serial.println(alcohol_ppm, 2);

  Serial.print("Benzene (C6H6) PPM: ");
  Serial.println(benzene_ppm, 2);

  Serial.print("AQI Score: ");
  Serial.println(aqi);

  Serial.println("======================================");

  // -------- JSON Payload --------
  String jsonPayload = "{";

  jsonPayload += "\"temperature\":";
  jsonPayload += String(temperature, 2);

  jsonPayload += ",\"humidity\":";
  jsonPayload += String(humidity, 2);

  jsonPayload += ",\"co2_ppm\":";
  jsonPayload += String(co2_ppm, 2);

  jsonPayload += ",\"ammonia_ppm\":";
  jsonPayload += String(ammonia_ppm, 2);

  jsonPayload += ",\"alcohol_ppm\":";
  jsonPayload += String(alcohol_ppm, 2);

  jsonPayload += ",\"benzene_ppm\":";
  jsonPayload += String(benzene_ppm, 2);

  jsonPayload += ",\"aqi\":";
  jsonPayload += String(aqi);

  jsonPayload += "}";

  // -------- Publish MQTT --------
  if (client.publish(topic, jsonPayload.c_str())) {

    Serial.println("Data Published to MQTT!");
  }

  else {

    Serial.println("MQTT Publish Failed!");
  }

  delay(5000);
}