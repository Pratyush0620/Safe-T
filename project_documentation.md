# 🛡️ Safe-T (Nirman): Real-Time AI Worker Safety System
## System Architecture, Developer Handbook & Hardware Integration Manual

Safe-T is a production-grade, AI-powered industrial IoT safety platform designed to monitor worker physiological vitals and environmental hazard exposure in real-time. By leveraging edge simulation, multi-threaded machine learning classification, and reactive WebSockets, the platform delivers sub-second risk warnings and SOS alerts for industrial environments.

---

## 📐 System Architecture Blueprint

The diagram below details the dual-mode data flow (Simulation vs. Real ESP32 Hardware) from the Edge up to the reactive React Web UI:

```mermaid
graph TD
    subgraph ESP32 Edge Devices [Physical Hardware Mode]
        HW1[Wearable Band ESP32] -->|MQTT Publish: SAFET/bandX/vitals| Broker[MQTT Broker: test.mosquitto.org / Local Mosquitto]
        HW2[Factory Environment ESP32] -->|MQTT Publish: SAFET/factory/vitals| Broker
    end

    subgraph Edge Simulator Loop [Simulation Mode]
        SimV[Simulated Vitals Generator] -->|Runs locally when SIMULATION_MODE = True| GatewayProcess[Edge AI Gateway Engine]
        SimG[Simulated Gases Generator] -->|Runs locally when SIMULATION_MODE = True| GatewayProcess
    end

    subgraph Edge AI Gateway Engine (Python)
        Broker -->|MQTT Subscribe: SAFET/+/vitals| GatewayProcess
        GatewayProcess -->|Runs Scikit-Learn Classifiers & concentrations analysis| Evaluator[AI Risk Status Classifier]
        Evaluator -->|Failsafe Local GraphQL Push| HTTPClient[GraphQL Mutation Client]
    end

    subgraph Central Enterprise Backend (Spring Boot)
        HTTPClient -->|HTTP Mutation POST| GQLController[GraphQL API Endpoint]
        GQLController --> CoreService[GraphQL Mutation Resolver]
        CoreService --> Broadcaster[Subscription Stream Flux]
    end

    subgraph Safety Web App Client (React + Vite)
        Broadcaster -->|GraphQL WebSocket Stream| Dashboard[Interactive Glassmorphism UI]
        Dashboard --> DynamicCards[Risk-Coded Cards Green/Blue/Red]
        Dashboard --> SOSAlerts[Immediate Modal SOS Alerts]
    end

    style Edge Simulator Loop fill:#1e293b,stroke:#3b82f6,stroke-width:2px,color:#fff
    style Edge AI Gateway Engine fill:#172554,stroke:#3b82f6,stroke-width:2px,color:#fff
    style ESP32 Edge Devices fill:#2e1065,stroke:#a855f7,stroke-width:2px,color:#fff
    style Central Backend fill:#14532d,stroke:#22c55e,stroke-width:2px,color:#fff
    style Safety Web App Client fill:#3b0764,stroke:#d946ef,stroke-width:2px,color:#fff
```

---

## ⚙️ The Dual-Mode Toggle System

Any developer can toggle the entire platform between a self-contained software demo and a live physical hardware deployment using a single variable inside the Python gateway script [onefilerunner.py](file:///c:/Users/satwi/OneDrive/Desktop/Safet/Safe-T/AI/TwoBandIteration/onefilerunner.py):

```python
# ================== SYSTEM CONFIGURATION ==================
# 💡 Set this to False when you want to connect real hardware!
# 💡 Keep it as True for software simulation/presentation.
SIMULATION_MODE = True
# ==========================================================
```

### 1. Simulation Mode (`SIMULATION_MODE = True`)
* **What it does**: Automatically starts a multi-threaded background loop that generates dynamic, realistic physiological data for two worker bands and ambient chemical levels.
* **Why use it**: Ideal for quick presentations, local offline testing, and codebase audits without needing hardware devices nearby.

### 2. Real Hardware Mode (`SIMULATION_MODE = False`)
* **What it does**: Completely deactivates the simulated generator thread. The Python script enters a pure listener state, waiting for physical ESP32 boards to publish live sensor data over MQTT.
* **Why use it**: Ready for deployment in a live warehouse or factory setting.

---

## 🔌 Hardware MQTT Payload Specifications

To connect real hardware sensors (e.g. MAX30102 Heart Rate, DHT11 Temperature, MQ-135 Gas sensors connected to ESP32 microcontrollers), program your ESP32 boards to connect to your Wi-Fi and publish JSON-formatted data as follows:

### 1. ⌚ Wearable Safety Bands
* **MQTT Sub-Topic**: `SAFET/band1/vitals` (or `SAFET/band2/vitals` depending on worker ID)
* **JSON Format**:
```json
{
  "heart_rate": 78,
  "spo2": 98,
  "bodyTemp": 36.6,
  "sos": false
}
```

### 2. 🏭 Environmental Sensors
* **MQTT Sub-Topic**: `SAFET/factory/vitals`
* **JSON Format**:
```json
{
  "Temperature": 24.5,
  "Humidity": 55.0,
  "AQI_Score": 42,
  "CO2_PPM": 400.0,
  "Benzene_PPM": 1.2,
  "Ammonia_PPM": 8.5,
  "Alcohol_PPM": 12.0
}
```

---

## ⚡ Bypassing Internet Port 1883 Blocks

Many residential networks, school/office Wi-Fi routers, and system firewalls block outgoing traffic on MQTT **Port 1883**, which causes standard connections to public brokers like `test.mosquitto.org` to fail.

To resolve this when deploying physical ESP32 hardware, developers can choose between two methods:

### Method A: Mobile Hotspot (Easiest & Portable)
1. Turn on your smartphone's **Mobile Hotspot**.
2. Connect your PC and all ESP32 boards to this hotspot.
3. Cellular networks **do not block Port 1883**, allowing the boards to connect immediately to `test.mosquitto.org` without any local network configuration!

### Method B: Local MQTT Broker (Offline Localhost)
1. Download and run a local MQTT broker (e.g., [Eclipse Mosquitto](https://mosquitto.org/download/)) on your PC.
2. Find your PC's local IP address (e.g., `192.168.1.5`).
3. Point both your ESP32 boards and the Python script [onefilerunner.py](file:///c:/Users/satwi/OneDrive/Desktop/Safet/Safe-T/AI/TwoBandIteration/onefilerunner.py) (line 337) to your PC's local IP on Port `1883`. This runs the entire system locally without requiring an internet connection!

---

## 🛠️ Step-by-Step Execution Guide (Start to End)

To get the entire platform up, running, and displaying live data from scratch, follow these instructions:

### Step 1: Start the Central Backend
Compile and spin up the Spring Boot server. This starts the GraphQL API engine, auto-wires endpoints, and sets up WebSocket publishers on port `8080`.
```powershell
cd spring_backend
.\mvnw.cmd spring-boot:run
```
*(Wait until the terminal prints `Tomcat started on port 8080 (http)` and `Started NirmanDemoApplication`)*.

### Step 2: Configure and Start the AI Edge Gateway
Select your desired mode (Simulation or Real Hardware) and start the Python ML evaluator.
1. Open [onefilerunner.py](file:///c:/Users/satwi/OneDrive/Desktop/Safet/Safe-T/AI/TwoBandIteration/onefilerunner.py).
2. Set your toggle: `SIMULATION_MODE = True` (Simulation) or `SIMULATION_MODE = False` (Real Hardware).
3. Run the script:
   ```powershell
   cd AI\TwoBandIteration
   C:\Python313\python.exe onefilerunner.py
   ```
*(You will see the console start running and printing `📡 [GraphQL Push] Live vitals updated...` or `🔌 Real Hardware Mode active! Waiting...`)*.

### Step 3: Run the Web Dashboard Frontend
Compile and serve the responsive dark-mode React interface.
```powershell
cd frontend
npm run dev
```
*(Vite will serve the app on `http://localhost:5173/`)*.

### Step 4: Access the Dashboard
Open your browser and navigate to:
👉 **`http://localhost:5173/dashboard`**

*Your dashboard will instantly light up, displaying live active bands, chemical exposure charts, and dynamic health alerts generated by your real ESP32 sensors or the software simulator!*
