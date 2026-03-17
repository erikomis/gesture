# Gesture Control System

Control your Mac with hand gestures — no keyboard or mouse needed.

Uses your webcam to detect hand landmarks in real time and translate gestures into system commands: media control, volume, lock screen, open apps, and more.

---

## Demo

```
Camera  →  MediaPipe  →  Classifier  →  Mapper  →  Executor  →  macOS
```

The preview window shows the detected gesture, the command that will fire, a live FPS counter, and a stability bar that fills up as you hold a gesture — the command fires when it's full.

---

## Gestures

| Gesture | Action |
|---|---|
| ✊ Fist | Pause music |
| 🖐 Open hand | Play music |
| 👍 Thumb up | Volume +10 |
| 👎 Thumb down | Volume -10 |
| 👉 Point right | Next track |
| 👈 Point left | Previous track |
| ✌️ Victory | Open Spotify |
| 🤘 Rock | Open default browser |
| 🤏 Pinch | Lock screen |

---

## Requirements

- macOS 11+ (Apple Silicon or Intel)
- Python 3.10+
- Webcam

---

## Setup

### 1. Clone

```bash
git clone <repo-url>
cd Gesture-Control-System
```

### 2. Create virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Camera permission

macOS requires explicit permission for camera access. Run the app once — a system dialog will appear. Grant access and restart if needed.

> **Accessibility permission** is also needed for `lock_screen` (System Preferences → Privacy & Security → Accessibility → allow Terminal / your Python binary).

---

## Run

```bash
source .venv/bin/activate
python main.py
```

Press **`q`** in the preview window to quit.

---

## Configuration

All settings live in [`config/gestures.yaml`](config/gestures.yaml).

```yaml
# Map gesture names → command names
gestures:
  fist:        pause_music
  open_hand:   play_music
  thumb_up:    volume_up
  thumb_down:  volume_down
  point_right: next_track
  point_left:  prev_track
  victory:     open_spotify
  rock:        open_browser
  pinch:       lock_screen

# Seconds to wait before the same gesture can fire again
cooldown: 1.5

# Frames that must show the same gesture before it triggers (anti-false-positive)
stability_frames: 8

camera:
  device_id: 0
  width: 640
  height: 480
  fps: 30

detection:
  min_detection_confidence: 0.7
  min_tracking_confidence: 0.7
  max_num_hands: 1
```

### Tuning tips

| Setting | Effect |
|---|---|
| `stability_frames` ↑ | Fewer false positives, slower response |
| `stability_frames` ↓ | Faster response, may trigger accidentally |
| `cooldown` ↑ | Prevents a held gesture from repeating too fast |
| `min_detection_confidence` ↑ | Only triggers in good lighting |

---

## Project Structure

```
Gesture-Control-System/
│
├── core/
│   ├── camera.py              # Webcam capture (OpenCV)
│   ├── gesture_detector.py    # Hand landmark detection (MediaPipe)
│   └── gesture_classifier.py  # Landmark geometry → gesture name
│
├── commands/
│   ├── command_executor.py    # Dispatches command name → function
│   ├── spotify_commands.py    # play, pause, next, prev, open Spotify
│   └── system_commands.py     # volume, browser, lock screen
│
├── gestures/
│   └── gesture_mapper.py      # gesture name → command name (via YAML)
│
├── services/
│   └── gesture_service.py     # Main loop + stability buffer + overlay
│
├── config/
│   └── gestures.yaml          # All user-facing settings
│
├── main.py                    # Entry point
└── requirements.txt
```

---

## Architecture

```
┌─────────────────────────────────────────────────┐
│                    main.py                       │
│  Reads config → wires all components → run()    │
└─────────────────────┬───────────────────────────┘
                       │
              ┌────────▼────────┐
              │  GestureService │  ← main loop
              └────────┬────────┘
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
   Camera          Detector      Classifier
  (OpenCV)       (MediaPipe)   (geometry rules)
                                      │
                               ┌──────▼──────┐
                               │ GestureMapper│  ← YAML lookup
                               └──────┬──────┘
                                      │
                            ┌─────────▼──────────┐
                            │  CommandExecutor    │
                            ├────────────────────┤
                            │ spotify_commands    │  osascript
                            │ system_commands     │  osascript / open
                            └────────────────────┘
```

---

## Adding a new gesture

**1.** Add the classifier logic in [`core/gesture_classifier.py`](core/gesture_classifier.py) inside `classify()`:

```python
# Example: index + middle + ring up, pinky down
if fingers_up == [True, True, True, False]:
    return "three_fingers"
```

**2.** Add (or reuse) a command function in `commands/spotify_commands.py` or `commands/system_commands.py`.

**3.** Register it in `commands/command_executor.py`:

```python
"my_command": my_module.my_function,
```

**4.** Map it in `config/gestures.yaml`:

```yaml
gestures:
  three_fingers: my_command
```

---

## Available commands

| Command | What it does |
|---|---|
| `play_music` | Spotify play |
| `pause_music` | Spotify pause |
| `next_track` | Spotify next track |
| `prev_track` | Spotify previous track |
| `open_spotify` | Launch Spotify |
| `volume_up` | System volume +10 |
| `volume_down` | System volume -10 |
| `open_browser` | Open default browser |
| `lock_screen` | Lock macOS screen |

---

## Troubleshooting

**Camera not opening**
- Check System Preferences → Privacy & Security → Camera → allow Terminal
- Try changing `device_id` to `1` or `2` in `gestures.yaml`

**Gestures triggering too easily / not triggering**
- Increase `stability_frames` (e.g. `12`) to require a more deliberate hold
- Decrease `min_detection_confidence` (e.g. `0.6`) in poor lighting

**Lock screen not working**
- System Preferences → Privacy & Security → Accessibility → add your Terminal / Python binary

**Spotify commands not working**
- Spotify must be open and running (it's controlled via AppleScript)

---

## Stack

| Library | Version | Purpose |
|---|---|---|
| OpenCV | 4.13 | Camera capture & image display |
| MediaPipe | 0.10 | Hand landmark detection (21 points) |
| PyAutoGUI | 0.9.54 | Fallback key presses (non-Mac) |
| PyYAML | 6.0 | Config file parsing |

---

## License

MIT
