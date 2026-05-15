import json
import paho.mqtt.client as mqtt
import sys
import os

# Add parent directory to sys.path to allow importing from model and methods
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from model.predict_usingmodel import predict_using_model
from methods.status_update import get_status

# =====================================================
# MQTT CONFIG
# =====================================================

BROKER = "broker.emqx.io"
PORT = 1883

CLIENT_ID = "mqttx_a17b47c4_python"

TOPIC_BAND = "safet/band"
TOPIC_FACTORY = "safet/factory"
TOPIC_STATUS = "safet/status"

# =====================================================
# GLOBAL STORAGE
# =====================================================

factory_data = {
    "temperature": 0,
    "humidity": 0,
    "co2": 0,
    "air_quality": "NORMAL"
}

# =====================================================
# BAND MODEL PARAMETERS
# =====================================================

band_params = predict_using_model(
    0,
    1,
    0,
    1,
    1
)

print("Band Params : ", band_params)
# =====================================================
# PROCESS BAND DATA
# =====================================================

def process_band_data(data, client):

    global factory_data

    # ==============================================
    # BAND VITALS
    # ==============================================

    heart_rate = data.get("pulse", 0)
    spo2 = data.get("spo2", 0)

    # Optional body temperature
    body_temp = data.get("bodyTemp", 36)

    # ==============================================
    # FACTORY DATA
    # ==============================================

    surtemp = factory_data.get("temperature", 0)
    surhumid = factory_data.get("humidity", 0)

    print("\n====================================")
    print("PROCESSING BAND DATA")
    print("====================================")

    print(f"Heart Rate : {heart_rate}")
    print(f"SpO2       : {spo2}")
    print(f"Body Temp  : {body_temp}")

    print(f"Factory Temp     : {surtemp}")
    print(f"Factory Humidity : {surhumid}")

    # ==============================================
    # AI STATUS PREDICTION
    # ==============================================

    status = get_status(

        surtemp,
        surhumid,

        heart_rate,
        spo2,
        body_temp,

        band_params["Surrounding_upper_temp"],
        band_params["Surrounding_lower_temp"],

        band_params["Humidity_Upper"],
        band_params["Humidity_Lower"],

        band_params["Heart_Rate_Upper"],
        band_params["Heart_Rate_Lower"],

        band_params["SpO2_Upper"],
        band_params["SpO2_Lower"],

        band_params["Body_Temp_Upper"],
        band_params["Body_Temp_lower"],

        band_params["gender"]
    )

    print(f"\nFINAL STATUS : {status}")

    # ==============================================
    # SEND STATUS TO HARDWARE
    # ==============================================

    response = {
        "status": status
    }

    client.publish(
        TOPIC_STATUS,
        json.dumps(response)
    )

    print(f"\nPublished → {TOPIC_STATUS}")
    print(response)

    print("====================================\n")


# =====================================================
# MQTT CALLBACKS
# =====================================================

def on_connect(client, userdata, flags, rc):

    if rc == 0:

        print("Connected to MQTT Broker")

        client.subscribe(TOPIC_BAND)
        client.subscribe(TOPIC_FACTORY)

        print(f"Subscribed to {TOPIC_BAND}")
        print(f"Subscribed to {TOPIC_FACTORY}")

    else:

        print(f"Connection Failed : {rc}")


def on_message(client, userdata, msg):

    global factory_data

    try:

        payload = msg.payload.decode("utf-8")

        data = json.loads(payload)

        print("\n====================================")
        print(f"TOPIC : {msg.topic}")
        print(f"DATA  : {data}")

        # ==========================================
        # FACTORY DATA
        # ==========================================

        if msg.topic == TOPIC_FACTORY:

            factory_data = data

            print("\nFactory data updated")

        # ==========================================
        # BAND DATA
        # ==========================================

        elif msg.topic == TOPIC_BAND:

            process_band_data(data, client)

    except json.JSONDecodeError:

        print("Invalid JSON Received")

    except Exception as e:

        print(f"Error : {e}")


# =====================================================
# MAIN
# =====================================================

def main():

    client = mqtt.Client(CLIENT_ID)

    client.on_connect = on_connect
    client.on_message = on_message

    try:

        print("Connecting to MQTT Broker...")

        client.connect(BROKER, PORT, 60)

        print("Listening for IoT data...\n")

        client.loop_forever()

    except Exception as e:

        print(f"MQTT Connection Error : {e}")


# =====================================================
# START
# =====================================================

if __name__ == "__main__":

    main()

