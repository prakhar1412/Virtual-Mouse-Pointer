# 🖱️ Virtual Mouse Pointer

Control your computer's mouse cursor entirely with hand gestures — no hardware needed beyond your webcam. Built with Python, OpenCV, and Google's MediaPipe for real-time hand landmark detection.

---

## ✨ Features

- **Real-time Hand Tracking** — Detects 21 hand landmarks at high speed using MediaPipe
- **Cursor Movement** — Maps your index finger position to full screen coordinates
- **Click Stabilization** — Cursor freezes automatically when a click gesture is detected, preventing drift
- **Smooth Motion** — Weighted-average smoothing removes jitter for natural cursor feel
- **Active Zone** — A visible bounding box defines the gesture area, making edge-of-screen control easy
- **Visual Feedback** — Color-coded indicators show current gesture mode on-screen
- **FPS Display** — Live frames-per-second counter overlaid on the webcam feed

---

## 🖐️ Gesture Controls

| Gesture | Action |
|---|---|
| ☝️ Index finger up only | **Move cursor** |
| 🤏 Pinch Index + Thumb (quick) | **Left click** |
| 🤏 Pinch Index + Thumb (hold 0.3s) | **Drag & drop** |
| 🤏 Pinch Middle + Thumb | **Right click** |
| ✌️ Index + Middle fingers together → move up/down | **Scroll** |
| `ESC` key | **Quit** |

> 💡 **Tip:** Keep your hand inside the **purple rectangle** on screen. Your finger movement within that box maps to your entire screen.

---

## 📁 Project Structure

```
VIRTUAL MOUSE POINTER/
├── virtual_mouse.py          # Main app — MediaPipe-based (recommended)
├── virtual_mouse_simple.py   # Fallback app — OpenCV color-detection only
├── requirements.txt          # Python dependencies
├── install.bat               # One-click dependency installer (Windows)
├── run.bat                   # Launch main app (Windows)
├── run_simple.bat            # Launch fallback app (Windows)
├── test_installation.py      # Verify your setup before running
└── README.md
```

---

## ⚙️ Requirements

- **Python** 3.8 or higher (3.12 recommended)
- **Webcam** (built-in or USB)
- **Good lighting** for reliable hand detection
- **OS:** Windows (primary), Linux/macOS also supported via command line

---

## 🚀 Installation

### Step 1 — Install dependencies

```bash
pip install -r requirements.txt
```

Or use the one-click installer on Windows:
```
Double-click install.bat
```

### Step 2 — Verify setup

```bash
python test_installation.py
```

This checks that all packages import correctly and your webcam is accessible.

### Step 3 — Run

```bash
python virtual_mouse.py
```

Or on Windows, just double-click **`run.bat`**.

---

## 🔧 Customization

All tunable parameters are in the `__init__` method of `virtual_mouse.py`:

| Parameter | Default | Effect |
|---|---|---|
| `frame_reduction` | `100` | Size of the active gesture zone (smaller = more precision) |
| `smoothening` | `5` | Cursor smoothing strength (higher = smoother but more lag) |
| `min_detection_confidence` | `0.7` | Hand detection sensitivity |
| `min_tracking_confidence` | `0.5` | Hand tracking sensitivity |
| Pinch threshold (`< 40`) | `40 px` | How close fingers must be to trigger a click |
| Drag hold time (`> 0.3`) | `0.3 s` | How long to hold a pinch before drag starts |
| Right-click cooldown (`> 0.5`) | `0.5 s` | Minimum time between right-clicks |

---

## 🛠️ Troubleshooting

**Webcam not detected**
- Make sure no other app (Teams, Zoom, etc.) is using the camera
- Try a different camera index: change `cv2.VideoCapture(0)` → `cv2.VideoCapture(1)`

**Hand not detected / poor tracking**
- Improve room lighting — avoid backlighting
- Keep your hand within 30–60 cm of the camera
- Lower `min_detection_confidence` to `0.5` if detection is spotty

**Cursor feels laggy**
- Decrease `smoothening` from `5` to `3`

**Accidental clicks while moving**
- Increase the pinch threshold from `40` to `50` so clicks require a tighter pinch

**MediaPipe not installing**
- Use the simple fallback: `python virtual_mouse_simple.py` (uses OpenCV color detection, no MediaPipe required)

---

## 🧠 How It Works

```
Webcam Frame
    │
    ▼
MediaPipe Hands  ──→  21 Landmark (x, y) coordinates
    │
    ▼
Gesture Engine
    ├── fingers_up()        → which fingers are raised
    ├── calculate_distance() → pinch distance between fingertips
    └── Mode logic:
          Index only        → moveTo(screen_x, screen_y)
          Pinch quick       → click()
          Pinch hold        → mouseDown() / mouseUp()
          Middle+Thumb      → rightClick()
          Two fingers close → scroll()
    │
    ▼
PyAutoGUI  ──→  System mouse events
```

**Coordinate mapping:** The index fingertip position within the active zone (frame minus `frame_reduction` padding) is linearly interpolated (`np.interp`) to full screen resolution.

**Smoothing:** Each new cursor position is blended with the previous one:
```python
curr_x = prev_x + (target_x - prev_x) / smoothening
```

---

## 📦 Dependencies

| Library | Purpose |
|---|---|
| `opencv-python` | Webcam capture, image display, drawing overlays |
| `mediapipe` | Google's hand landmark ML model |
| `pyautogui` | Cross-platform mouse & keyboard control |
| `numpy` | Coordinate interpolation and math |

---

## 📄 License

MIT License — free to use, modify, and distribute.
