# ATMOQUANT - IoT Environmental & Geospatial Monitoring System

ATMOQUANT is an end-to-end IoT weather monitoring and geospatial mapping platform powered by an ESP32 microcontroller, SHT41 temperature & humidity sensor, and Neo-6M GPS module.

## 🚀 Live Demo & Features
- **Real-time Telemetry Dashboard:** Live temperature, humidity, date, time, and coordinates with real-time status monitoring.
- **Interactive Graphs:** Date-wise trends and time-wise continuous intraday curves powered by Chart.js.
- **Geospatial Mapping:** Coordinate clustering and popup cards powered by Leaflet.js and OpenStreetMap.
- **Class-wise Heat Map:** Dynamic color-coded thermal and humidity classification with dynamic legends.
- **CSV Data Export:** One-click download of all historical sensor telemetry.
- **High Responsiveness:** Sub-second connection detection and high-speed telemetry ingestion.

---

## 🛠️ Hardware Setup & Wiring

| Component | Pin | ESP32 Pin | Details |
|---|---|---|---|
| **SHT41** | VCC | **3.3V** | Power |
| **SHT41** | GND | **GND** | Ground |
| **SHT41** | SDA | **GPIO 21** | I2C Data |
| **SHT41** | SCL | **GPIO 22** | I2C Clock |
| **Neo-6M GPS** | VCC | **3.3V / 5V** | Power |
| **Neo-6M GPS** | GND | **GND** | Ground |
| **Neo-6M GPS** | TX | **GPIO 26** | Connects to ESP32 RX |
| **Neo-6M GPS** | RX | **GPIO 25** | Connects to ESP32 TX |

ESP32 Firmware sketch is provided in [`ATMOQUANT_ESP32.ino`](ATMOQUANT_ESP32.ino).

---

## 🌐 Deploy on Render (1-Click Setup)

This repository includes everything needed to run both the frontend and backend on Render as a single unified service:

1. Create a free account at [render.com](https://render.com).
2. Click **New +** $\to$ **Web Service**.
3. Select this repository: `https://github.com/himu2503/ATMOQUANT`.
4. Configure settings:
   - **Environment:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python server.py`
5. Click **Deploy Web Service**.
6. Once deployed, Render will provide a free HTTPS URL:
   `https://atmoquant.onrender.com`
7. Update `serverName` in `ATMOQUANT_ESP32.ino` with your Render URL:
   ```cpp
   String serverName = "https://your-app-name.onrender.com/default.php";
   ```

---

## 💻 Local Execution
To run locally on your PC:
- Double click `run.bat` or run:
  ```bash
  python server.py
  ```
- Open `http://localhost:8000/index.html` in your browser.
