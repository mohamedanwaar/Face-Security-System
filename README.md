# clowns.

**A friendly eye on what matters — AI-powered home surveillance.**
*(formerly Falcon Eye Security System)*

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![YOLOv8](https://img.shields.io/badge/AI-YOLOv8-green)
![OpenCV](https://img.shields.io/badge/Vision-OpenCV-red)
![Telegram](https://img.shields.io/badge/Alerts-Telegram-blue)

## 📋 Overview

**Falcon Eye Security System (FESS)** is an advanced, real-time security application that
transforms a standard webcam into an intelligent guardian. Unlike passive CCTV, FESS actively
monitors your environment using Computer Vision to detect threats and notify you instantly.

It combines **YOLOv8** for human detection, **Face Recognition** for authentication, and
**Telegram** for instant mobile alerts.

## ✨ Key Features

* **👁️ Real-Time Detection** — YOLOv8-pose detects people *and* their key joints (face, wrists).
* **🚷 ROI Breach Logic** — A configurable restricted zone; entering it elevates threat level to CRITICAL.
* **🤖 Smart Authentication** — Distinguish "Authorized" vs "Intruder" via face recognition (`known_faces/`).
* **📱 Instant Alerts** — Telegram photo alerts within seconds. Built-in cooldown + dedup.
* **🖥️ Professional Dashboard** — Dark-themed CustomTkinter GUI with statistics, gallery and live controls.
* **📸 Evidence Gallery & 🎥 Video Recording** — Snapshots + AVI clips of every breach.
* **🚨 Sound Alarm** — Toggleable WAV siren on CRITICAL.

## 🏗️ Architecture (v2 — Clean Architecture)

```
src/fess/
├── domain/          # pure types — entities, enums, threat-level rules
├── application/     # use-cases + Protocol ports (camera, detector, notifier, …)
├── infrastructure/  # concrete adapters: opencv, ultralytics, dlib, telegram, winsound
├── presentation/    # CustomTkinter GUI — views, widgets, view_models
├── config/          # one typed Settings object loaded from .env
├── container.py     # composition root — the only file that imports every layer
└── logging_setup.py # one logging config; replaces ad-hoc loguru calls
```

Dependency rule: **inner layers never import outer layers**. The
GUI does not import `cv2`, `ultralytics`, `face_recognition`, or
`telegram` directly — everything is hidden behind ports.

See `MIGRATION.md` for a complete v1→v2 file-movement map.

## 🚀 Installation

### Prerequisites
* Python 3.10 or higher
* A webcam (or video file)
* (Optional) C++ Build Tools — required only for `dlib` / face recognition.

### Setup

```bash
git clone https://github.com/yourusername/FESS.git
cd FESS

python -m venv .venv
.venv\Scripts\activate           # Windows
# source .venv/bin/activate      # macOS / Linux

pip install -r requirements.txt
# or:
pip install -e ".[face]"          # uses pyproject.toml
```

> If `dlib` fails to install, comment out the three face-recognition
> lines in `requirements.txt`. The app will run in "Object Detection
> Only" mode with a visible status warning.

### Configure environment

Copy `.env.example` to `.env` and edit:

```env
TELEGRAM_TOKEN=your_telegram_bot_token
CHAT_ID=your_telegram_chat_id
CAMERA_INDEX=0
```

All other settings (resolution, ROI points, cooldown, PIN, etc.) have
sensible defaults — see `.env.example` for the full list.

## 🎮 Usage

### Running the App
```bash
python main.py
# or:
python -m fess
```

### Dashboard Controls
* **🔴 ARM SYSTEM** — Activates threat detection and alerts.
* **🟢 DISARM** — Pauses alerts (passive monitoring only).
* **🚪 EXIT APP** — Safely shuts down the system and releases the camera.
* **Gallery Tab** — View photos of past alerts.
* **Settings Tab** — Toggle siren, adjust sensitivity, capture a new authorized face.

### Adding Known Faces
1. Place `Name.jpg` in `known_faces/`, or
2. Use the **Settings** tab → "Capture & Add" button.

## 🧪 Tests

```bash
pip install pytest
pytest tests/unit -v
```

The unit tests use only fakes — no webcam, no GPU, no internet, no
disk writes — and finish in well under five seconds. The integration
test under `tests/integration/` is auto-skipped when the model
weights are missing.

## 🧠 Model Information

This project uses **YOLOv8-pose Nano (`yolov8n-pose.pt`)** by default
for keypoint detection. Replace `MODEL_PATH` in `.env` to use a
larger model.

* **[YOLOv8n-pose](https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n-pose.pt)** — Fastest, recommended for laptops.

## 🛠️ Troubleshooting

* **"Face recognition unavailable — using null recognizer"** — `dlib`
  is not installed. The app still detects intruders; it just treats
  everyone as "Unknown".
* **Telegram Bot offline** — Check internet and `TELEGRAM_TOKEN`. The
  app keeps running and skips Telegram dispatch.
* **Camera Error** — Try `CAMERA_INDEX=1` or `2` in `.env`.

## 📜 License
This project is for educational purposes.
