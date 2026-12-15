<div align="center">

# Drowsiness Detection

**Real-time, non-intrusive driver fatigue detection from a webcam using facial landmarks.**

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)](https://github.com/datrisaladi/drowsiness_detection)
[![OpenCV](https://img.shields.io/badge/OpenCV-cv2-5C3EE8?logo=opencv&logoColor=white)](https://github.com/datrisaladi/drowsiness_detection)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10.14-0097A7?logo=google&logoColor=white)](https://github.com/datrisaladi/drowsiness_detection)
[![pySerial](https://img.shields.io/badge/pySerial-ESP%20alert-555555)](https://github.com/datrisaladi/drowsiness_detection)

</div>

---

## Overview

This project watches a driver through a standard webcam and flags fatigue in real time, with no wearable sensors. It uses **MediaPipe Face Mesh** to track facial landmarks and computes two geometric signals on every frame:

- **Eye Aspect Ratio (EAR)** detects prolonged eye closure.
- **Mouth Aspect Ratio (MAR)** plus a normalised **lip-gap ratio** detect yawning.

Thresholds are **calibrated to each driver** during a short baseline phase at startup. A fatigue event triggers an on-screen visual alert. If a microcontroller (for example an ESP board) is connected over serial, the program also sends it a signal so it can drive an external buzzer or LED.

## Features

- **Webcam-based and non-intrusive.** Only a camera is needed.
- **Facial landmark tracking** with MediaPipe Face Mesh. Face-mesh contours are drawn on the live feed.
- **Eye-closure detection** via the averaged left/right EAR.
- **Yawn detection** via MAR combined with a lip-gap threshold, which reduces false positives from talking.
- **Per-driver calibration.** The first 45 frames set the baseline EAR/MAR, and the thresholds are derived from it.
- **Temporal smoothing.** A 5-frame moving average on EAR/MAR plus consecutive-frame limits filter out normal blinks and brief mouth movements.
- **Fatigue reason reporting.** The overlay shows `EYE DROWSINESS`, `YAWNING` or `EYE DROWSINESS + YAWNING`.
- **Alert cooldown.** After an alert there is a 150-frame cooldown (about 5 seconds at 30 FPS) with an on-screen countdown.
- **Live HUD.** The overlay shows EAR, MAR, lip gap, the active thresholds and the status (`NORMAL` / `FATIGUE DETECTED`).
- **Optional hardware alert.** The program writes `'1'` (fatigue) or `'0'` (normal) to a serial device and only sends a value when the state changes.
- **Robust camera selection.** It tries several camera indices and OpenCV backends (DirectShow, MSMF, any) and rejects blank or flat frames.

## How It Works

```mermaid
flowchart TD
    A[Webcam frame] --> B[Mirror + convert to RGB]
    B --> C[MediaPipe Face Mesh<br/>facial landmarks]
    C --> D[Compute EAR, MAR, lip gap]
    D --> E[5-frame moving average]
    E --> F{Calibrated?<br/>45 baseline frames}
    F -- No --> G[Update baseline<br/>and thresholds]
    F -- Yes --> H{EAR below threshold?<br/>MAR and lip gap above threshold?}
    H --> I[Consecutive-frame counters]
    I --> J{Fatigue confirmed?}
    J -- Yes --> K[FATIGUE DETECTED overlay<br/>send '1' over serial<br/>start cooldown]
    J -- No --> L[NORMAL overlay<br/>send '0' over serial]
```

**Thresholds after calibration**

| Signal | Rule |
| --- | --- |
| Eye closure | `EAR < baseline_EAR × 0.72` for more than 10 consecutive frames |
| Yawn | `MAR > baseline_MAR × 1.65` **and** `lip_gap > 0.045` sustained for more than 8 frames (after a 3-frame candidate window) |
| Fatigue | Eye closure, yawn, or both conditions at once, held for more than 2 frames |

All constants are defined at the top of `drowsiness_detection.py` and can be tuned there.

## Tech Stack

| Area | Tools |
| --- | --- |
| Language | Python |
| Computer vision | OpenCV (`opencv-python`) |
| Facial landmarks | MediaPipe Face Mesh (`mediapipe==0.10.14`) |
| Hardware alert (optional) | pySerial |

## Project Structure

```text
drowsiness_detection/
├── drowsiness_detection.py   # Main application: camera, landmarks, detection logic, HUD, serial alert
├── requirements.txt          # Python dependencies
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.8 or newer, in a version supported by `mediapipe==0.10.14`
- A webcam
- Optional: a microcontroller (for example an ESP32 or ESP8266) on a serial port, flashed with firmware that reacts to the characters `'1'` and `'0'`

### Installation

```bash
git clone https://github.com/datrisaladi/drowsiness_detection.git
cd drowsiness_detection
python -m venv .venv
```

Activate the virtual environment:

```bash
# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

### Configuration

Edit the constants at the top of `drowsiness_detection.py`:

| Constant | Default | Purpose |
| --- | --- | --- |
| `SERIAL_PORT` | `'COM6'` | Serial port of the alert device. If it cannot be opened, the program runs without hardware alerts. |
| `SERIAL_BAUD_RATE` | `9600` | Serial baud rate |
| `CAMERA_INDEX_ORDER` | `[1, 2, 3, 0, 4, 5]` | Order in which camera indices are tried |
| `BASELINE_FRAMES` | `45` | Number of calibration frames |
| `EYE_FRAME_LIMIT` / `YAWN_FRAME_LIMIT` | `10` / `8` | Consecutive frames required before a signal counts |
| `FATIGUE_COOLDOWN_FRAMES` | `150` | Frames to wait after an alert before detecting again |

### Usage

```bash
python drowsiness_detection.py
```

1. A **Driver Monitoring** window opens with the live feed.
2. Look at the camera normally while the overlay shows `Calibrating... n/45`.
3. After calibration, the status reads `NORMAL` or `FATIGUE DETECTED` along with the reason.
4. Press **`q`** or **`Esc`** to quit. On exit the program sends a final `'0'` to the serial device and releases the camera.

> The camera search uses the DirectShow and MSMF backends, which are specific to Windows, and then falls back to OpenCV's default backend on other platforms.

## Roadmap

These items are planned and not implemented yet:

- [ ] Blink-frequency (blinks per minute) tracking as an additional fatigue signal
- [ ] Built-in audio alarm on the host machine
- [ ] Command-line options for the serial port, camera index and thresholds
- [ ] Head-pose / nodding detection
- [ ] Session logging of fatigue events

## Contributing

Contributions, issues and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "Add your feature"`
4. Push the branch: `git push origin feature/your-feature`
5. Open a pull request.

## License

No license has been chosen yet.

## Author

**Datri Saranya Saladi**, B.Tech CSE (AI/ML), VIT-AP University

- GitHub: [@datrisaladi](https://github.com/datrisaladi)
- Portfolio: [datri.dev](https://datri.dev)
- LinkedIn: [datri-saranya-saladi](https://www.linkedin.com/in/datri-saranya-saladi/)
