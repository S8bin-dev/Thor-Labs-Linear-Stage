# 🔬 Thorlabs KVS30/M Vertical Stage Controller

A Python-based control system for the **Thorlabs KVS30/M Vertical Linear Stage**, featuring a modern web-based interface and standalone utilities for stage homing and positioning.

![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Web_Server-000000?logo=flask&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Linux-FCC624?logo=linux&logoColor=black)

---

## ✨ Features

- **🌐 Web-Based Controller** – Sleek localhost interface with real-time position updates
- **⬆️⬇️ Precision Movement** – 0.5mm step adjustments via intuitive Up/Down buttons
- **🏠 Auto-Homing** – Automatic homing sequence on startup
- **🔒 Safe Limits** – Software-enforced travel limits to protect hardware
- **📡 REST API** – Full programmatic control via HTTP endpoints
- **🖥️ Standalone Utilities** – Command-line scripts for quick operations

---

## 📁 Project Structure

```
Thor Labs Linear Stage/
├── stage_server.py   # Main web server with UI and REST API
├── home.py           # Standalone homing utility
├── safe_max.py       # Move stage to safe maximum position
├── .gitignore        # Git ignore rules
└── README.md         # This file
```

---

## 🛠️ Hardware Requirements

| Component | Description |
|-----------|-------------|
| **Stage** | Thorlabs KVS30/M Vertical Translation Stage |
| **Controller** | Kinesis KDC101 or compatible motor controller |
| **Connection** | USB (appears as `/dev/ttyUSB0` on Linux) |

---

## 📦 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/Thor-Labs-Linear-Stage.git
cd Thor-Labs-Linear-Stage
```

### 2. Create Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install pylablib flask flask-cors
```

### 4. Setup USB Permissions (Linux)

```bash
# Temporary (until reboot)
sudo chmod 666 /dev/ttyUSB0

# Permanent (add user to dialout group)
sudo usermod -a -G dialout $USER
# Then log out and back in
```

---

## 🚀 Usage

### Web-Based Controller

Start the web server for full GUI control:

```bash
python stage_server.py
```

Then open **http://localhost:5000** in your browser.

**Features:**
- Real-time position display (mm from home)
- Move Up (+0.5mm) / Move Down (-0.5mm) buttons
- Go to Home button
- Connection status indicator
- Safe operating limits display (0 – 17.92 mm)

---

### Standalone Utilities

#### Home the Stage

Move the stage to its zero/home position:

```bash
python home.py
```

#### Move to Safe Maximum

Move the stage to its maximum safe travel position:

```bash
python safe_max.py
```

---

## 🔌 REST API Reference

The web server exposes the following endpoints:

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Web UI interface |
| `GET` | `/api/status` | Get current position and connection status |
| `POST` | `/api/initialize` | Initialize and home the stage |
| `POST` | `/api/move/up` | Move up by 0.5mm |
| `POST` | `/api/move/down` | Move down by 0.5mm |
| `POST` | `/api/move/home` | Move to home position (0mm) |

### Example API Responses

**GET `/api/status`**
```json
{
  "connected": true,
  "homed": true,
  "position_mm": 5.25,
  "position_steps": 180096
}
```

**POST `/api/move/up`**
```json
{
  "success": true,
  "position_mm": 5.75
}
```

---

## ⚙️ Configuration

Key parameters in `stage_server.py`:

```python
SERIAL_PORT = "/dev/ttyUSB0"    # USB port
STEPS_PER_MM = 34304            # Motor steps per millimeter
STEP_SIZE_MM = 0.5              # Movement per button press
SAFE_MIN_POSITION = 0           # Home position (steps)
SAFE_MAX_POSITION = 615000      # Safe maximum (~17.9mm)
```

---

## 🔧 Troubleshooting

| Issue | Solution |
|-------|----------|
| `Permission denied` on `/dev/ttyUSB0` | Run `sudo chmod 666 /dev/ttyUSB0` or add user to `dialout` group |
| `Device busy` error | Unplug and replug the USB cable |
| Stage not responding | Ensure Kinesis software is not running (conflicts with serial port) |
| Homing timeout | Check stage is free to move and not mechanically blocked |

---

## 📐 Stage Specifications

| Parameter | Value |
|-----------|-------|
| **Travel Range** | 30mm (hardware) |
| **Safe Operating Range** | 0 – 17.9mm (software limited) |
| **Resolution** | 34,304 steps/mm |
| **Step Size (UI)** | 0.5mm per click |
| **Hardware Limits** | -2,078 to 615,707 steps |

---

## 🔗 Dependencies

- **[pylablib](https://pylablib.readthedocs.io/)** – Thorlabs device communication
- **[Flask](https://flask.palletsprojects.com/)** – Web server framework
- **[Flask-CORS](https://flask-cors.readthedocs.io/)** – Cross-origin resource sharing

---

## 📜 License

This project is open source. Feel free to modify and distribute.

---

## 🙏 Acknowledgments

- Thorlabs for excellent documentation
- pylablib developers for the Python library
