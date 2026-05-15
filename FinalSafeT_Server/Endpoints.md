1. MQTT Broker Details:
    1.1 Name: safethware
    1.2 Host: mqtt://broker.emqx.io
    1.3 Port: 1883
    1.4 Client ID: mqttx_a17b47c4

2. Topics:
    2.1 safet/status: this returns the status to the band so as to reflect it on led bulb according to that which is processed by the python ml codebase or program.
    2.2 safet/band: this serves the vitals of the heart rate sensor from the iot to the python server  
    2.3 safet/factory: this serves the temperature and humidity and air quality data from factory iot to the python server

3. JS Code:

const mqtt = require("mqtt");

// =====================================================
// MQTT CONFIG
// =====================================================

const brokerUrl = "mqtt://broker.emqx.io:1883";

const options = {
  clientId: "mqttx_a17b47c4_js",
  clean: true,
  connectTimeout: 4000,
  reconnectPeriod: 1000,
};

// =====================================================
// CONNECT MQTT
// =====================================================

const client = mqtt.connect(brokerUrl, options);

// =====================================================
// TOPICS
// =====================================================

const TOPIC_STATUS  = "safet/status";
const TOPIC_BAND    = "safet/band";
const TOPIC_FACTORY = "safet/factory";

// =====================================================
// ON CONNECT
// =====================================================

client.on("connect", () => {

  console.log("Connected to EMQX MQTT Broker");

  // Subscribe Topics
  client.subscribe([
    TOPIC_STATUS,
    TOPIC_BAND,
    TOPIC_FACTORY
  ], (err) => {

    if (!err) {

      console.log("Subscribed Successfully");

    } else {

      console.log("Subscription Error:", err);
    }
  });
});
