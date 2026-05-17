"""Safe-T Edge AI Gateway and Hardware Simulator.

This module acts as the AI edge processor for the Safe-T IoT platform. It subscribes
to raw physiological and environmental sensor data from MQTT topics, routes the 
sensor payloads through pre-trained machine learning classifiers to predict worker 
health risks, and securely pushes real-time safety metrics to the Spring Boot backend
via GraphQL mutations.

Additionally, this module features a complete hardware simulation engine to mimic
wearable safety bands and toxic gas releases for testing and demonstration purposes.

Typical usage:
    $ python onefilerunner.py
"""

import json
import paho.mqtt.client as mqtt
import threading
import time
import random
from concentration_monitor import air_status
from predict_params import predict_using_model
from blackbox_ai import get_status

# ================== SYSTEM CONFIGURATION ==================
# 💡 Toggle this boolean based on your deployment stage:
# - True: Runs local software simulation loop (ideal for presentations/offline testing).
# - False: Pure Edge Gateway Mode. Listens for physical ESP32 boards on MQTT.
SIMULATION_MODE = True
# ==========================================================

# ---------------- Factory Functions and Globals ----------------
# Holds factory safety status code (0 = Safe, 1 = Warning, 2 = Critical)
status = 0 
# Holds current factory ambient temperature in Celsius
surtemp = 25.0 
# Holds current factory ambient humidity percentage
surhumid = 50.0 

def process_factory_data(temp, humid, aqiscore, CO2, benzene, Ammonia, Alcohol):
    """Processes environmental air quality readings and publishes metrics to Spring Boot.

    Calculates the factory air status using a rules-based threshold monitor,
    updates local ambient parameters, and executes the GraphQL Mutation HTTP call.

    Args:
        temp (float): Ambient surrounding temperature in Celsius.
        humid (float): Ambient relative humidity percentage.
        aqiscore (int): Combined Air Quality Index score.
        CO2 (float): Carbon Dioxide concentration in PPM.
        benzene (float): Benzene chemical concentration in PPM.
        Ammonia (float): Ammonia gas concentration in PPM.
        Alcohol (float): Gaseous alcohol presence in PPM.
    """
    global surtemp, surhumid, status
    surtemp = temp
    surhumid = humid

    fact_dict = {
        "aqiscore": aqiscore,
        "CO2": CO2,
        "benzene": benzene,
        "Ammonia": Ammonia,
        "Alcohol": Alcohol
    }

    print(f"\n🌡 Factory Vitals Updated: Temp: {temp}°C, Humid: {humid}%, AQI: {aqiscore}")
    status = air_status(fact_dict)
    print(f"🚦 Factory Air Status: {status}")
    
    # Broadcast to Spring Boot GraphQL Subscription
    send_factory_data_http(temp, humid, aqiscore, CO2, benzene, Ammonia, Alcohol)


# ---------------- Band Functions and Globals ----------------
# Thread-safe dictionary storing the latest physiological readings per band ID
band_vitals = {}

# Precompute healthy safety thresholds using the custom regression model
band_params = {}
# Parameters for Band 1 (Gender 0 = Male, Age 25, Normal profile)
band_params["band1"] = predict_using_model(0, 0, 0, 1, 1)
# Parameters for Band 2 (Gender 1 = Female, Age 28, Warning profile)
band_params["band2"] = predict_using_model(1, 0, 1, 1, 0)
print("Band 1 Model Params:", band_params["band1"])
print("Band 2 Model Params:", band_params["band2"])


def process_band_data(band, heart_rate, spo2, body_temp, sos_activated, client):
    """Classifies a worker's health risk using ML models and publishes the updates.

    Extracts gender/age thresholds precomputed by the model, evaluates vitals
    via a blackbox machine learning classification algorithm, decides safety status
    based on combined factory ambient hazards, and broadcasts outputs over MQTT
    and local GraphQL endpoints.

    Args:
        band (str): The unique identifier of the wearable device (e.g. 'band1').
        heart_rate (int): Physiological heart rate in beats per minute (BPM).
        spo2 (int): Blood oxygen saturation percentage (%).
        body_temp (float): Worker core body temperature in Celsius.
        sos_activated (bool): Safety panic button touch state.
        client (mqtt.Client): Active Paho MQTT client instance.
    """
    res = dict(band_params[band])
    global status, surtemp, surhumid

    print(f"\n📡 Processing {band} vitals:")
    print(f"Heart Rate: {heart_rate}, SpO2: {spo2}, Body Temp: {body_temp}, SOS: {sos_activated}")
    print(f"Factory: Temp: {surtemp}°C, Humidity: {surhumid}%")

    # Evaluate safety risk code using model-predicted biological thresholds
    band_status = get_status(
        surtemp, surhumid, heart_rate, spo2, body_temp,
        res["Surrounding_upper_temp"], res["Surrounding_lower_temp"],
        res["Humidity_Upper"], res["Humidity_Lower"],
        res["Heart_Rate_Upper"], res["Heart_Rate_Lower"],
        res["SpO2_Upper"], res["SpO2_Lower"],
        res["Body_Temp_Upper"], res["Body_Temp_lower"], res["gender"]
    )
    final_status = max(status, band_status)
    print(f"🚦 Status for {band}: {final_status}")

    # Publish safety status code back to MQTT (for physical LED indicators on the band)
    try:
        status_topic = f"SAFET/{band}/status"
        status_message = json.dumps({"status": final_status})
        client.publish(status_topic, status_message)
        print(f"✅ Published status to MQTT: {status_message} → {status_topic}")
    except Exception:
        pass

    # Publish aggregated data payload to MQTT broker
    try:
        all_data_topic = f"SAFET/{band}/all_data"
        all_data_message = json.dumps({
            "heart_rate": heart_rate,
            "spo2": spo2,
            "bodyTemp": body_temp,
            "led_status": final_status,
            "sos": sos_activated,
            "isActive": True
        })
        client.publish(all_data_topic, all_data_message)
        print(f"📊 Published all_data to MQTT: {all_data_message} → {all_data_topic}")
    except Exception:
        pass
        
    # Broadcast to Spring Boot GraphQL Subscription
    send_vitals_http(band, heart_rate, spo2, body_temp, final_status, sos_activated, True)


# ---------------- MQTT Callbacks ----------------
def on_connect(client, userdata, flags, rc):
    """Callback triggered upon establishing connection with the MQTT broker."""
    if rc == 0:
        print("✅ Connected to MQTT Broker")
        # Listen for raw sensor messages from physical hardware bands
        client.subscribe("SAFET/+/vitals")
    else:
        print(f"❌ Connection failed with error code {rc}")


def on_message(client, userdata, msg):
    """Intercepts and deserializes incoming messages from MQTT sub-topics."""
    try:
        topic_parts = msg.topic.split('/')
        identifier = topic_parts[1].lower()

        # Parse factory environmental data update
        if identifier == "factory":
            data = json.loads(msg.payload.decode("utf-8"))
            temp = data.get("Temperature", 0)
            humid = data.get("Humidity", 0)
            aqiscore = data.get("AQI_Score", 0)
            CO2 = data.get("CO2_PPM", 0)
            benzene = data.get("Benzene_PPM", 0)
            Ammonia = data.get("Ammonia_PPM", 0)
            Alcohol = data.get("Alcohol_PPM", 0)
            process_factory_data(temp, humid, aqiscore, CO2, benzene, Ammonia, Alcohol)
            return

        # Parse individual worker band physiological vitals
        data = json.loads(msg.payload.decode("utf-8"))
        band = identifier
        heart_rate = data.get("heart_rate", 0)
        spo2 = data.get("spo2", 0)
        body_temp = data.get("bodyTemp", 0)
        sos_activated = data.get("sos", False)

        band_vitals[band] = {
            "heart_rate": heart_rate,
            "spo2": spo2,
            "body_temp": body_temp,
            "sos": sos_activated
        }
        process_band_data(band, heart_rate, spo2, body_temp, sos_activated, client)

    except json.JSONDecodeError:
        print("❌ Error: Invalid JSON received.")
    except Exception as e:
        print(f"⚠️ Error processing incoming message: {e}")


# ---------------- Local HTTP Fallback Senders ----------------
def send_vitals_http(band, heart_rate, spo2, body_temp, led_status, sos, is_active):
    """Executes GraphQL Mutation POST to broadcast worker vitals to dashboard subscribers.

    Utilizes Python's native urllib standard library to guarantee dependency-free,
    highly stable HTTP transmission that operates successfully even in sandboxed
    or firewall-restricted development PCs.

    Args:
        band (str): The unique worker identifier ('band1', 'band2').
        heart_rate (int): Worker BPM.
        spo2 (int): Worker oxygen levels.
        body_temp (float): Core temp.
        led_status (int): Safety risk level.
        sos (bool): Active SOS panic state.
        is_active (bool): Activity flag.
    """
    import urllib.request
    
    query = """
    mutation SendVitals($topic: String!, $heartRate: Int!, $spo2: Int!, $bodyTemp: Float!, $ledStatus: Int!, $sos: Boolean!, $isActive: Boolean!) {
        sendVitals(topic: $topic, heartRate: $heartRate, spo2: $spo2, bodyTemp: $bodyTemp, ledStatus: $ledStatus, sos: $sos, isActive: $isActive) {
            topic
        }
    }
    """
    variables = {
        "topic": band,
        "heartRate": int(heart_rate),
        "spo2": int(spo2),
        "bodyTemp": float(body_temp),
        "ledStatus": int(led_status),
        "sos": bool(sos),
        "isActive": bool(is_active)
    }
    
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "http://localhost:8080/graphql",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=2) as response:
            if response.status == 200:
                print(f"📡 [GraphQL Push] Live vitals updated for {band} (HR: {heart_rate}, Status: {led_status})")
    except Exception as e:
        print(f"⚠️ [GraphQL Push] Direct update failed (Backend might be offline or starting up): {e}")

def send_factory_data_http(temp, humid, aqiscore, CO2, benzene, Ammonia, Alcohol):
    """Executes GraphQL Mutation POST to broadcast air metrics to dashboard subscribers.

    Args:
        temp (float): Surrounding temperature.
        humid (float): Surrounding humidity.
        aqiscore (int): AQI Index score.
        CO2 (float): Carbon Dioxide concentration in PPM.
        benzene (float): Benzene chemical concentration in PPM.
        Ammonia (float): Ammonia concentration in PPM.
        Alcohol (float): Gaseous alcohol concentration in PPM.
    """
    import urllib.request
    
    query = """
    mutation SendFactoryData($topic: String!, $temperature: Float!, $humidity: Float!, $aqiScore: Int!, $co2Ppm: Float!, $benzenePpm: Float!, $ammoniaPpm: Float!, $alcoholPpm: Float!) {
        sendFactoryData(topic: $topic, temperature: $temperature, humidity: $humidity, aqiScore: $aqiScore, co2Ppm: $co2Ppm, benzenePpm: $benzenePpm, ammoniaPpm: $ammoniaPpm, alcoholPpm: $alcoholPpm) {
            topic
        }
    }
    """
    variables = {
        "topic": "factory",
        "temperature": float(temp),
        "humidity": float(humid),
        "aqiScore": int(aqiscore),
        "co2Ppm": float(CO2),
        "benzenePpm": float(benzene),
        "ammoniaPpm": float(Ammonia),
        "alcoholPpm": float(Alcohol)
    }
    
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "http://localhost:8080/graphql",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=2) as response:
            if response.status == 200:
                print(f"🏭 [GraphQL Push] Factory environmental data updated (Temp: {temp}°C, AQI: {aqiscore})")
    except Exception as e:
        print(f"⚠️ [GraphQL Push] Direct update failed (Backend might be offline or starting up): {e}")


# ---------------- Hardware Simulator Loop ----------------
def simulator_loop(client):
    """Background simulator thread generating dynamic mock sensor parameters.

    Simulates realistic baseline safety parameters, periodically injecting 
    anomalous spikes (abnormal BPM, low SpO2, chemical gas leaks, SOS clicks) 
    to demonstrate safety alert system responsiveness.

    Args:
        client (mqtt.Client): Active Paho MQTT client instance.
    """
    print("📈 Hardware simulator thread started!")
    time.sleep(2)  # Give time for MQTT client to connect
    
    sos_states = {"band1": False, "band2": False}
    sos_timers = {"band1": 0, "band2": 0}
    
    while True:
        try:
            # 1. Simulate Factory Environmental Data
            is_anomaly = random.random() < 0.10
            if is_anomaly:
                factory_temp = round(random.uniform(32.0, 36.0), 1)
                factory_humid = round(random.uniform(66.0, 75.0), 1)
                aqi_score = random.randint(110, 150)
                co2_ppm = random.uniform(1050.0, 1400.0)
            else:
                factory_temp = round(random.uniform(23.0, 27.0), 1)
                factory_humid = round(random.uniform(50.0, 60.0), 1)
                aqi_score = random.randint(35, 75)
                co2_ppm = round(random.uniform(380.0, 550.0))
                
            benzene_ppm = round(random.uniform(1.0, 4.0), 1)
            ammonia_ppm = round(random.uniform(5.0, 15.0), 1)
            alcohol_ppm = round(random.uniform(10.0, 30.0), 1)
            
            # 5% chance of chemical release to trigger severe critical warning
            if random.random() < 0.05:
                benzene_ppm = round(random.uniform(22.0, 35.0), 1)
                aqi_score = random.randint(160, 220)
                print("⚠️ HAZARD WARNING: High Benzene concentration simulated!")

            factory_payload = {
                "Temperature": factory_temp,
                "Humidity": factory_humid,
                "AQI_Score": aqi_score,
                "CO2_PPM": co2_ppm,
                "Benzene_PPM": benzene_ppm,
                "Ammonia_PPM": ammonia_ppm,
                "Alcohol_PPM": alcohol_ppm
            }
            
            # Publish simulated factory data to MQTT broker
            try:
                client.publish("SAFET/factory/vitals", json.dumps(factory_payload))
            except Exception:
                pass
            
            # Trigger standard calculations and HTTP push directly
            process_factory_data(factory_temp, factory_humid, aqi_score, co2_ppm, benzene_ppm, ammonia_ppm, alcohol_ppm)
            
            # 2. Simulate Worker Band Vitals
            for band in ["band1", "band2"]:
                # Normal Ranges: HR 65-90, SpO2 96-99, Body Temp 36.4 - 37.1
                is_worker_anomaly = random.random() < 0.08
                if is_worker_anomaly:
                    heart_rate = random.randint(115, 140)
                    spo2 = random.randint(84, 91)
                    body_temp = round(random.uniform(38.6, 39.8), 1)
                    print(f"⚠️ HEALTH ALERT: Abnormal vitals simulated for {band}!")
                else:
                    heart_rate = random.randint(68, 88)
                    spo2 = random.randint(96, 99)
                    body_temp = round(random.uniform(36.5, 37.0), 1)
                    
                # Simulate SOS touch button
                if sos_states[band]:
                    sos_timers[band] -= 1
                    if sos_timers[band] <= 0:
                        sos_states[band] = False
                        print(f"🚨 SOS alert for {band} has been resolved/reset.")
                else:
                    if random.random() < 0.03:
                        sos_states[band] = True
                        sos_timers[band] = 4
                        print(f"🚨 EMERGENCY: {band} user pressed the SOS touch button!")

                band_payload = {
                    "heart_rate": heart_rate,
                    "spo2": spo2,
                    "bodyTemp": body_temp,
                    "sos": sos_states[band]
                }
                
                # Publish simulated vitals to MQTT broker
                try:
                    client.publish(f"SAFET/{band}/vitals", json.dumps(band_payload))
                except Exception:
                    pass

                # Trigger standard calculations and HTTP push directly
                process_band_data(band, heart_rate, spo2, body_temp, sos_states[band], client)
                
            time.sleep(5)
        except Exception as e:
            print(f"❌ Error in simulator loop: {e}")
            time.sleep(5)


# ---------------- Main ----------------
def main():
    """Main execution block starting MQTT connection loops and simulator threads."""
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message

    mqtt_server = "test.mosquitto.org"
    mqtt_port = 1883
    
    try:
        client.connect(mqtt_server, mqtt_port, 60)
        print(f"🚀 Connected to MQTT Broker: {mqtt_server}")
        
        # Start the hardware simulator loop only if SIMULATION_MODE is enabled
        if SIMULATION_MODE:
            sim_thread = threading.Thread(target=simulator_loop, args=(client,), daemon=True)
            sim_thread.start()
        else:
            print("🔌 Real Hardware Mode active! Simulator completely deactivated.")
            print("📡 Waiting for incoming MQTT messages from ESP32 bands on topic 'SAFET/+/vitals'...")
            
        client.loop_forever()
    except Exception as e:
        if SIMULATION_MODE:
            print(f"⚠️ MQTT Broker unavailable: {e}. Defaulting fully to 100% stable local HTTP push mode!")
            sim_thread = threading.Thread(target=simulator_loop, args=(client,), daemon=True)
            sim_thread.start()
            while True:
                time.sleep(1)
        else:
            print(f"❌ Error: MQTT connection failed: {e}.")
            print("💡 In Real Hardware Mode, a working MQTT broker is required so the ESP32 can send data.")
            print("💡 Connect your PC & ESP32 to a mobile hotspot or start a local MQTT broker (e.g. Mosquitto) on port 1883!")
    
if __name__ == "__main__":
    main()