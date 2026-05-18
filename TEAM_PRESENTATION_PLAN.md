# 🦅 Falcon Eye Security System (FESS) — Team Presentation Plan

**Course:** Computer Vision & Pattern Recognition
**Team size:** 7 members
**Goal:** Each member owns one module, understands it deeply, and explains it to the section engineers.
**Reading level:** This document assumes **zero prior knowledge**. Every technical word is explained the first time it appears.

---

## 📖 Table of Contents

0. [What is this project? (in everyday language)](#0-what-is-this-project)
1. [Real-world analogy: think of FESS as a smart security guard](#1-real-world-analogy)
2. [The big picture: 4 layers, like an onion](#2-the-big-picture)
3. [Glossary — words you'll hear in the presentation](#3-glossary)
4. [Fair work distribution — 7 modules, 7 people](#4-fair-work-distribution)
5. [Module 1 — Project Overview & Entry Point](#-module-1)
6. [Module 2 — Domain Layer (Pure Rules)](#-module-2)
7. [Module 3 — Application Layer (Use Cases)](#-module-3)
8. [Module 4 — Object Detection (YOLOv8)](#-module-4)
9. [Module 5 — Face Recognition](#-module-5)
10. [Module 6 — Camera, Alarm, Recording, Persistence](#-module-6)
11. [Module 7 — Notifications & GUI](#-module-7)
12. [Live demo script](#12-live-demo-script)
13. [Final checklist for every team member](#13-final-checklist)

---

<a name="0-what-is-this-project"></a>
## 0. What is this project? (in everyday language)

Imagine you have a **regular webcam** plugged into your laptop. Normally, a webcam is "dumb" — it just shows you a picture. But what if you could make it **smart**? What if your webcam could:

- 👀 **See** when a person enters the room (not a cat, not a shadow — only a real human).
- 🚧 **Watch** a specific area you marked as "off-limits" — like the door of your bedroom or the area near a safe.
- 🧠 **Recognise** your face — so when *you* walk in, it stays quiet, but when a **stranger** walks in, it sounds the alarm.
- 📱 **Send a photo** of the stranger to **your phone** through **Telegram** (a free messaging app) within 2 seconds.
- 🎥 **Record a video** of the intrusion automatically and **save photos** to your computer for evidence later.
- 🔊 **Play a loud siren** to scare the intruder away.

**That is exactly what Falcon Eye Security System (FESS) does.**

It is a **Python desktop application** (a program that runs on Windows / Mac / Linux) that turns any cheap webcam into a smart, AI-powered security camera — without buying expensive hardware. It is the kind of project that could be sold to a small shop owner, a clinic, or a home owner who wants better security but cannot afford a $1000 system.

---

<a name="1-real-world-analogy"></a>
## 1. Real-world analogy — FESS is a smart security guard

To understand FESS, imagine **hiring a security guard** at a museum. A good guard does **5 jobs** at the same time:

| Real guard does this... | FESS does this... |
|---|---|
| 👁️ **Sees** every visitor walking in | The **camera** captures every frame of video |
| 🚧 Pays special attention to people approaching the **restricted area** (e.g. behind a rope) | The **ROI** (Region of Interest) — a virtual rectangle drawn on the screen |
| 🆔 Checks **ID cards** to tell staff from visitors | **Face recognition** compares the face to a folder of known photos |
| 📢 **Radios the police** when something bad happens | Sends a **Telegram message** with photo evidence |
| 📝 Writes everything in a **logbook** | Saves **JPEG photos, AVI videos, and a JSON log file** to disk |

So when we explain the project, we are explaining **how each part of this "digital security guard" works**.

A security guard's brain has different "departments":
- His **memory** (what counts as a threat) → that's the **Domain layer** (Module 2)
- His **decision-making** (what to do when he sees something) → that's the **Application layer** (Module 3)
- His **tools** (binoculars, walkie-talkie, notebook) → that's the **Infrastructure layer** (Modules 4, 5, 6 + part of 7)
- His **uniform and face** (what people see) → that's the **Presentation layer** (Module 7)

This way of splitting things up has an official name: **Clean Architecture**.

---

<a name="2-the-big-picture"></a>
## 2. The big picture — 4 layers, like an onion

Look at this diagram. The **inside** of the onion is the **rules** (what counts as a threat). The **outside** is the **tools** (cameras, screens, Telegram). The rule is: **inner layers do not know that outer layers exist**.

```
   ┌──────────────────────────────────────────────────────┐
   │ presentation/   ← the GUI (what the user clicks)      │
   │  ┌────────────────────────────────────────────────┐  │
   │  │ application/   ← use-cases ("what to do")      │  │
   │  │  ┌──────────────────────────────────────────┐  │  │
   │  │  │ domain/     ← pure rules (no libraries!) │  │  │
   │  │  └──────────────────────────────────────────┘  │  │
   │  │   ↑                                            │  │
   │  │   │ implemented by                             │  │
   │  └────────────────────────────────────────────────┘  │
   │  infrastructure/  ← real tools (cv2, YOLO, Telegram) │
   └──────────────────────────────────────────────────────┘
                          ↑
                          │ wired together by
                container.py (the "factory")
```

**Why split it like this?** Because if tomorrow we want to:
- Replace YOLOv8 with a different AI model → **change 1 file**.
- Replace Telegram with WhatsApp → **change 1 file**.
- Test the rules without a webcam → **completely possible** (the rules don't need a camera).

The 4 layers in plain English:

| Folder | Plain-English name | Contains | Example |
|---|---|---|---|
| `domain/` | **"The Rule Book"** | Pure rules with **zero** outside libraries | "If a wrist crosses the line, it is CRITICAL" |
| `application/` | **"The Operating Manual"** | Step-by-step procedures | "On each frame: read camera, run detection, decide threat, send alert" |
| `infrastructure/` | **"The Tool Shed"** | Real implementations using real libraries | YOLOv8, OpenCV camera, Telegram, dlib, etc. |
| `presentation/` | **"The User Interface"** | What the user sees and clicks | Dashboard, buttons, video panel, gallery |

And one **special file** called `container.py` is the **"assembly line"** — it is the only file allowed to **import from every layer** and connect them together (like an electrician connecting wires from every room to one fuse box).

---

<a name="3-glossary"></a>
## 3. Glossary — words you'll hear in the presentation

Print this and keep it with you. If an engineer asks "what is X?", you have the answer ready.

| Word | Plain-English meaning | Why it matters here |
|---|---|---|
| **Frame** | One single picture from the video. Like 1 page in a flipbook. | The camera gives us ~20 frames every second. |
| **FPS (frames per second)** | How many pictures per second we process. | Our system runs at ~15–30 FPS on a normal laptop. |
| **YOLOv8** | "You Only Look Once, version 8". A famous AI model that **finds objects** in pictures. | We use it to find **people**. |
| **YOLOv8-pose** | A special version of YOLOv8 that also finds **17 body joints** (eyes, nose, wrists, knees, etc.) for every person. | We use the **nose** and **2 wrists** to detect breaches. |
| **Bounding box (bbox)** | A **rectangle** drawn around an object found in the picture. Stored as `(x1, y1, x2, y2)` — the top-left and bottom-right pixel coordinates. | YOLO draws a box around every person. |
| **Keypoint** | A single body joint. Each keypoint has 3 numbers: `(x, y, confidence)`. | We watch nose + 2 wrists for "did they cross the line?" |
| **Confidence** | A number between 0 and 1 that says "how sure is the AI?". 0.9 = very sure. 0.3 = not sure. | We ignore detections below 0.6 (configurable). |
| **ROI (Region of Interest)** | A **polygon** (4 corners) drawn on the video. The "restricted area". | If a wrist enters this polygon, the system goes CRITICAL. |
| **CRITICAL / WARNING / SAFE** | The three "threat levels" of the system. | Drives the colour of the boxes, the siren, the alert. |
| **ARMED / DISARMED** | Like an alarm system in a house. ARMED = will send alerts. DISARMED = silent (camera still runs, just no alerts). | Default is ARMED on startup. |
| **Telegram** | A free messaging app (like WhatsApp) with a free API that lets programs send messages. | We use it to push alerts to the owner's phone. |
| **Bot** | A program that pretends to be a Telegram user. The owner chats with the bot. | Our bot can also receive `/arm` and `/disarm` commands. |
| **Cooldown** | The minimum time (in seconds) between two consecutive alerts. | Default = 30 s. Prevents the bot from spamming 600 alerts in 30 s. |
| **Thread** | A "lane" of execution inside the program. Programs can have multiple threads doing things at the same time. | We have 4 threads: GUI, camera, Telegram, main. |
| **Daemon thread** | A background thread that **dies automatically** when the main program ends. | Used for the camera reader and Telegram bot. |
| **Queue** | A list that one thread fills and another thread reads from. Like a conveyor belt. | The camera puts frames in a 2-slot queue; the GUI reads them out. |
| **Event bus** | A "broadcast system" — one part of the code publishes a message, many other parts listen. | Used to send "frame ready" / "alert sent" messages to the GUI. |
| **dlib** | A C++ machine-learning library used for face recognition. Hard to install on Windows because it needs C++ build tools. | If it fails to install, the app uses a "null recognizer" and still runs. |
| **Face encoding** | A list of **128 numbers** that uniquely identify a face (like a fingerprint, but for faces). | We compare encodings to decide if two faces are the same person. |
| **OpenCV (cv2)** | The most famous computer-vision library in the world. Reads cameras, draws on images, saves videos, etc. | Used in the camera, recorder, overlay, and detector. |
| **Composition root** | The one file that connects every layer together. We call ours `container.py`. | Like the **conductor** of an orchestra. |
| **Protocol** | A Python way of saying "any class with these methods is acceptable" — without using inheritance. | All our "ports" are Protocols (CameraPort, NotifierPort, etc.). |
| **Port / Adapter** | Names from Clean Architecture. **Port** = the interface (the shape). **Adapter** = the real implementation. | E.g. `CameraPort` (port) + `ThreadedOpenCVCamera` (adapter). |
| **JSONL** | "JSON Lines" — a file where each line is one JSON object. Easy to append, easy to parse line by line. | `logs/events.jsonl` stores one alert per line. |
| **`.env` file** | A text file with configuration values (Telegram token, camera index, etc.). Kept out of the code so secrets don't leak into git. | We have `.env.example` (a template) and you make a `.env` (your real one). |

---

<a name="4-fair-work-distribution"></a>
## 4. Fair work distribution — 7 modules, 7 people

| # | Module | Plain-English topic | Owner | Difficulty | Time on stage |
|---|---|---|---|---|---|
| 1 | **Project Overview & Entry Point** | "How does the program start, and why is the code split into folders?" | Member 1 | ⭐⭐ | ~5 min |
| 2 | **Domain Layer** | "Where are the rules of the security system written?" | Member 2 | ⭐⭐ | ~5 min |
| 3 | **Application Layer** | "What happens every time a new frame arrives?" | Member 3 | ⭐⭐⭐ | ~5 min |
| 4 | **Object Detection** | "How does the AI find people and decide they crossed a line?" | Member 4 | ⭐⭐⭐⭐ | ~6 min |
| 5 | **Face Recognition** | "How does it tell family from strangers?" | Member 5 | ⭐⭐⭐ | ~5 min |
| 6 | **Camera, Alarm, Recording, Saving** | "How does it talk to the webcam, save videos, and play the siren?" | Member 6 | ⭐⭐⭐ | ~5 min |
| 7 | **Telegram Bot + Dashboard GUI** | "How does the owner see and control the system from a phone or laptop?" | Member 7 | ⭐⭐⭐⭐ | ~6 min |

---

<a name="-module-1"></a>
## 🟦 MODULE 1 — Project Overview & Entry Point

**Owner:** Member 1
**The story you tell:** *"I'm going to introduce you to the whole project. I'll explain why we built it, how the folders are organised, what happens the moment you double-click `run.bat`, and how every piece is wired together."*

---

### 1.1 — Why this project exists (the "problem")

Traditional CCTV cameras have **3 big problems**:

1. **They are passive.** They only **record**. If a thief breaks in, you find out *after* he's gone, when you watch the tape. By then, your laptop is gone.
2. **They have stupid sensors.** Most cheap "motion-activated" cameras trigger on **anything that moves** — a cat, a leaf, a moving shadow. So you get **100 false alarms a day** and you stop trusting the system.
3. **They are slow to notify.** Most home cameras email you, and you might not check email for hours.

### 1.2 — Our solution

FESS fixes all 3 problems:

1. **Active, not passive.** It doesn't just record — it **decides** what is happening and **reacts** immediately.
2. **Smart sensors.** It uses **AI** to detect *only humans*, ignoring cats, shadows, and leaves.
3. **Instant.** It sends a photo to your **Telegram** in under 2 seconds.

### 1.3 — How the program starts up (step by step)

When you double-click `run.bat` (on Windows), this is what happens, in order:

```
Step 1: run.bat checks if Python is installed.
Step 2: run.bat creates a virtual environment (.venv) — a "private workspace"
        so that the packages we install don't mess up the system Python.
Step 3: run.bat installs every required library (YOLOv8, OpenCV, Telegram, etc.).
Step 4: run.bat copies .env.example → .env if it doesn't exist (template for config).
Step 5: run.bat runs `python main.py`.

Now we're inside Python:
Step 6: main.py builds the "container" (we'll explain this in a moment).
Step 7: main.py launches the GUI.
Step 8: A PIN dialog appears. Type 1234 + Enter.
Step 9: The dashboard appears. The camera turns on. AI is now watching.
```

### 1.4 — `main.py` (the entry point) explained line by line

`main.py` is **only 25 lines long**. Tiny, on purpose.

```python
# Adds the "src/" folder to Python's search path so it can find our package.
_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

# Import the two important functions.
from fess.container import build_container   # the "factory"
from fess.presentation.app import run_app    # the "GUI launcher"

def main() -> int:
    container = build_container()   # build everything
    try:
        run_app(container)          # show the GUI (blocks until user exits)
    finally:
        container.shutdown()        # clean up when the user closes the app
    return 0
```

**Plain-English summary:**
1. Tell Python where our code lives.
2. Build the "factory" that creates every component.
3. Launch the GUI.
4. When the user closes the window, clean up (release the camera, stop the bot, etc.).

### 1.5 — `container.py` (the composition root) explained

`container.py` is the **one and only file** that is allowed to import from every layer. Its job is to **build the object graph** — like a factory that builds every part and connects them with wires.

Why have a "factory" file?
- If the camera class needs a config object, the factory builds the config first, then the camera.
- If the surveillance service needs a camera, detector, notifier, alarm, recorder, dispatcher — the factory builds them all in the right order and **injects** them (passes them in).

This pattern is called **Dependency Injection**. The class doesn't go and find its dependencies — they are **handed to it** at construction time. This is *the* reason we can unit-test everything without a webcam: we hand the test a **fake camera** instead.

### 1.6 — `config/settings.py` and the `.env` file

Every configurable value — Telegram token, camera index, model path, ROI coordinates, cooldown, PIN — lives in **one Python dataclass** called `Settings`. The values are loaded from a `.env` file (text file) at startup.

Example `.env` file:
```env
TELEGRAM_TOKEN=123456:ABC-DEF...
CHAT_ID=987654321
CAMERA_INDEX=0
CONFIDENCE_THRESHOLD=0.6
ALERT_COOLDOWN=30
FESS_PIN=1234
```

**Why `.env` and not hardcoded?** Because you never commit secrets (like the Telegram token) to git. The `.env` file is in `.gitignore`. The team commits `.env.example` (a template with no real values) so others know which variables to set.

### 1.7 — `logging_setup.py` (where do error messages go?)

When the app runs, every important event is **logged**:
- INFO messages go to the **terminal** so you see them while running.
- DEBUG messages (more detailed) go to **`logs/fess.log`**.
- When `fess.log` grows past 10 MB, it is **rotated** (renamed to `fess.log.1` and a fresh `fess.log` is started). We keep 5 backups.

If something breaks, this log file is the **first thing to check**.

### 1.8 — Demo for Module 1

Open three windows side-by-side:
1. The file `main.py` — point out it's only 25 lines.
2. The file `container.py` — point at the constructor lines.
3. The folder `src/fess/domain/` — open `entities.py` and show it has **zero** `import cv2`, **zero** `import telegram`. Pure Python only.

Then say: *"This separation is what makes the project testable, maintainable, and easy to extend."*

### 1.9 — Likely engineer question

> **Q: "Isn't 30 small files just over-engineering? v1 was one big file and it worked."**
>
> **A:** v1 worked, but it was 800 lines in one file. You could not:
> - Test the rules without a real webcam.
> - Replace YOLOv8 with another model without rewriting the GUI.
> - Add a Discord notifier without touching 5 unrelated places.
> v2 has the same features but each piece can be **swapped, tested, and explained** independently. This is exactly why companies use Clean Architecture: large teams need clear seams between parts.

---

<a name="-module-2"></a>
## 🟩 MODULE 2 — Domain Layer (Pure Business Rules)

**Owner:** Member 2
**The story you tell:** *"My module is the **brain** of the security system. It defines what counts as a threat, what counts as a person, and what state transitions are allowed — and it does this in **pure Python**, without any AI library, without any camera. That's how we can test the rules in 0.25 seconds."*

---

### 2.1 — What is a "domain layer"?

In software engineering, the **domain** is the part of the code that captures the **rules of the business**. For an ATM, the domain rules are "you can't withdraw more than the balance". For a chess game, the domain rules are "knights move in an L-shape". For FESS, the domain rules are:

- *"If a person's wrist or nose is inside the restricted area, that frame is CRITICAL."*
- *"If a person is present but not breaching, the frame is WARNING."*
- *"If there are no people, the frame is SAFE."*

These rules are **not about cameras, not about AI, not about Telegram**. They are about the *logic of security*. Even if we replaced YOLOv8 with a quantum computer, these rules wouldn't change.

That's why the domain is **pure Python**, with no library imports except the standard library (`dataclasses`, `enum`, `datetime`, `typing`).

### 2.2 — The 4 files in `domain/`

```
src/fess/domain/
├── enums.py           ← the 3 categories: ThreatLevel, SystemMode, PersonStatus
├── value_objects.py   ← small "fact" objects: Confidence, BoundingBox, ROI
├── entities.py        ← bigger "thing" objects: Detection, Person, AlertEvent, SystemState
└── state_machine.py   ← 3 pure functions that compute threat level
```

### 2.3 — `enums.py` (the categories)

An **enum** is a closed list of allowed values. Like saying "a traffic light can only be red, yellow, or green — no other values are allowed".

```python
class ThreatLevel(str, Enum):
    SAFE = "SAFE"          # no people detected
    WARNING = "WARNING"    # people present but not breaching
    CRITICAL = "CRITICAL"  # at least one person breaching the ROI

class SystemMode(str, Enum):
    ARMED = "ARMED"        # alerts and siren are active
    DISARMED = "DISARMED"  # passive — camera runs, but no alerts

class PersonStatus(str, Enum):
    SAFE = "SAFE"              # detected, not breaching, unknown
    AUTHORIZED = "AUTHORIZED"  # recognised as a known face
    UNKNOWN = "UNKNOWN"        # face not recognised
    CRITICAL = "CRITICAL"      # unknown person breaching ROI
```

These are `str` enums so they can be saved to JSON files directly without conversion.

### 2.4 — `value_objects.py` (small fact objects)

A **value object** is a small immutable object that represents a value. Two value objects with the same data are considered equal.

#### `Confidence`

```python
@dataclass(frozen=True)
class Confidence:
    value: float

    def __post_init__(self):
        if not 0.0 <= self.value <= 1.0:
            raise ValueError("Confidence must be in [0, 1]")
```

In plain English: *"A confidence is a number between 0 and 1. If someone tries to create a Confidence(1.5), the code raises an error immediately — we never let bad data sneak through."*

#### `BoundingBox`

A rectangle. Has `.x1`, `.y1`, `.x2`, `.y2`. Provides `.width`, `.height`, and `.as_tuple()` helpers.

#### `ROI` (Region of Interest)

The polygon for the restricted area. Stored as **normalised** coordinates between 0 and 1, so it scales automatically with any camera resolution. For example, `(0.5, 0.2)` means "halfway across the screen, 20% from the top".

```python
default_roi = ROI.from_sequence([
    (0.50, 0.20),   # top-left corner of the polygon
    (0.90, 0.20),   # top-right corner
    (0.90, 0.85),   # bottom-right
    (0.50, 0.85),   # bottom-left
])
```

**Why normalised?** If we hard-coded `(640, 144)` for the top-left, the ROI would be wrong when the camera switches from 1280×720 to 1920×1080. With normalised coordinates, the ROI is **resolution-independent**.

### 2.5 — `entities.py` (bigger objects with identity)

#### `Person`

```python
@dataclass(frozen=True)
class Person:
    name: str = "Unknown"
    is_authorized: bool = False
```

#### `Detection`

The most important entity. One detection = one person found in one frame.

```python
@dataclass(frozen=True)
class Detection:
    bbox: BoundingBox            # rectangle around the person
    confidence: Confidence       # how sure we are this is a person
    track_id: int                # YOLO assigns the same id to the same person across frames
    person: Person               # name + authorisation
    status: PersonStatus         # SAFE / AUTHORIZED / CRITICAL
    is_breach: bool              # did any keypoint enter the ROI?
    breach_points: tuple         # which pixels breached, for drawing
```

#### `AlertEvent`

What gets sent to Telegram and saved to `events.jsonl`.

```python
@dataclass(frozen=True)
class AlertEvent:
    timestamp: datetime
    threat_level: ThreatLevel
    message: str                 # "🚨 SECURITY BREACH 🚨\nTime: ..."
    snapshot_path: str           # where the JPEG was saved
```

#### `SystemState`

A **single snapshot of the entire system** — what to display in the dashboard right now.

```python
@dataclass(frozen=True)
class SystemState:
    mode: SystemMode = ARMED
    threat_level: ThreatLevel = SAFE
    total_detections: int = 0
    authorized_count: int = 0
    intruder_count: int = 0
    alerts_sent: int = 0
    is_recording: bool = False
    telegram_online: bool = False
    recognizer_available: bool = True
```

**Why frozen (immutable)?** Because if we let any part of the code modify state directly, we'd get **race conditions** (two threads writing at once → corruption). Instead, every change creates a **new copy** via `dataclasses.replace(state, alerts_sent=state.alerts_sent + 1)`. The old state is left untouched.

### 2.6 — `state_machine.py` (the actual rules)

Just 3 pure functions:

```python
def evaluate_frame_threat(detections) -> ThreatLevel:
    """Decide the overall threat level for a frame."""
    has_any_breach = False
    has_any_person = False
    for det in detections:
        has_any_person = True
        if det.is_breach:
            has_any_breach = True
            break
    if has_any_breach:
        return ThreatLevel.CRITICAL
    if has_any_person:
        return ThreatLevel.WARNING
    return ThreatLevel.SAFE
```

**In plain English, line by line:**
1. Start by assuming no breach and no person.
2. Loop through every detection.
3. If we see anyone → mark "person present".
4. If anyone is breaching → mark "breach" and stop (no need to check the rest).
5. After the loop: breach wins → CRITICAL. Otherwise person → WARNING. Otherwise empty → SAFE.

```python
def next_state(current, incoming) -> ThreatLevel:
    """Take the previous threat level and the new one; decide what to display."""
    return incoming   # currently a pass-through
```

This is a **placeholder for the future**. Right now we just trust each frame independently. Later we could add **hysteresis** (require 3 SAFE frames before leaving CRITICAL, to avoid flickering). The whole point is: **the logic lives in this one function**, not scattered across the code.

```python
def status_for_detection(is_breach, is_authorized) -> PersonStatus:
    if is_breach and not is_authorized:
        return PersonStatus.CRITICAL
    if is_authorized:
        return PersonStatus.AUTHORIZED
    return PersonStatus.SAFE
```

This drives the **colour of the rectangle**: red for CRITICAL, green for AUTHORIZED, etc.

### 2.7 — Why pure functions are gold

Because these functions don't touch a camera, network, or file:
- We can call them with **fake** detections in a test.
- They run in **microseconds**.
- They are **deterministic** (same input → same output, always).

Open `tests/unit/test_state_machine.py` — it tests **all 9 transitions** in milliseconds.

### 2.8 — Demo for Module 2

1. Open `state_machine.py` on the projector. Show: zero `import cv2`, zero `import ultralytics`. Just stdlib.
2. Run `pytest tests/unit/test_state_machine.py -v`. Show 9 tests passing in under a second.
3. Modify `evaluate_frame_threat` to always return CRITICAL. Re-run tests — they fail. Revert.

### 2.9 — Likely engineer question

> **Q: "Why a separate domain layer? Couldn't this logic live inside the YOLO detector?"**
>
> **A:** Yes, but then the rules would be **trapped** inside the AI library. If we ever wanted to:
> - Replace YOLO with something else → we'd have to copy-paste the logic.
> - Test the rules without YOLO → impossible.
> - Reason about the rules independently of AI → impossible.
>
> Separating the rules makes them **portable, testable, and provably correct**. This is the heart of Clean Architecture.

---

<a name="-module-3"></a>
## 🟨 MODULE 3 — Application Layer (Use Cases & Ports)

**Owner:** Member 3
**The story you tell:** *"My module is the **heartbeat** of the system. Every 10 milliseconds, the GUI calls one function — `process_once()` — and that function runs the entire pipeline: read camera, detect people, evaluate threat, send alert, publish update. I'll walk you through that one function step by step."*

---

### 3.1 — What is a "port"? (interfaces explained)

A **port** is just a **contract**. It says: "any object that has these methods can be plugged in here". The actual class doing the work is called an **adapter**.

Think of it like an electrical socket:
- The **socket** in your wall is the **port**.
- The **plug** of any appliance (laptop charger, lamp, kettle) is the **adapter**.
- As long as the plug matches the socket shape, anything works.

In our code, `application/ports.py` defines all the sockets:

| Port | What it does | Real adapter |
|---|---|---|
| `CameraPort` | "I can give you the latest frame" | `ThreadedOpenCVCamera` |
| `DetectorPort` | "I can find people in a frame" | `YOLOv8Detector` |
| `FaceRecognizerPort` | "I can identify a face" | `DlibFaceRecognizer` |
| `NotifierPort` | "I can send an alert" | `TelegramNotifier` |
| `AlarmPort` | "I can play a siren" | `WinsoundAlarm` |
| `RecorderPort` | "I can save video clips" | `OpenCVRecorder` |
| `SnapshotStorePort` | "I can save a JPEG" | `SnapshotStore` |
| `EventLogPort` | "I can log an event to disk" | `JSONLEventLog` |
| `ClockPort` | "I can tell you the current time" | `SystemClock` |
| `EventBusPort` | "I can deliver messages between parts" | `EventBus` |

**Why Python `Protocol` and not abstract classes?**
- Adapters **don't need to inherit anything**. They just need to have the right methods.
- Test fakes are trivially compatible — you don't need a base class.
- Inner layers (application) define the shape; outer layers (infrastructure) implement it. The arrow points **inward**, as Clean Architecture demands.

### 3.2 — `surveillance_service.py` — the heartbeat function

This is the most important function in the whole application. **One call = one frame processed**.

```python
def process_once(self) -> Optional[np.ndarray]:
    # 1. Read a frame from the camera
    frame = self._camera.read()
    if frame is None:
        return None    # no frame ready yet, try again next tick

    # 2. Run AI detection on the frame
    annotated, detections = self._detector.detect(frame, self._roi)

    # 3. Compute the threat level (SAFE / WARNING / CRITICAL)
    incoming = evaluate_frame_threat(detections)
    new_level = next_state(self.state.threat_level, incoming)

    # 4. Update statistics in the SystemState
    total = len(detections)
    authorized = sum(1 for d in detections if d.person.is_authorized)
    critical = sum(1 for d in detections if d.is_breach)
    self._mutate_state(
        threat_level=new_level,
        total_detections=self.state.total_detections + total,
        authorized_count=self.state.authorized_count + authorized,
        intruder_count=self.state.intruder_count + critical,
        is_recording=self._recorder.is_recording,
    )

    # 5. If CRITICAL + ARMED → react!
    if new_level is ThreatLevel.CRITICAL and self.state.mode is SystemMode.ARMED:
        self._react_to_critical(annotated)

    # 6. Stop recording when safe again (after at least 5 seconds)
    if new_level is not ThreatLevel.CRITICAL and self._recorder.is_recording:
        elapsed = self._clock.now() - self._recorder.started_at
        if elapsed > RECORDING_MIN_SECONDS:
            self._recorder.stop()

    # 7. Write the frame to the video file if currently recording
    if self._recorder.is_recording:
        self._recorder.write(annotated)
        elapsed = self._clock.now() - self._recorder.started_at
        if elapsed > RECORDING_MAX_SECONDS:    # hard limit: 10 sec clips
            self._recorder.stop()

    # 8. Stamp the status banner (ARMED, REC, timestamp) on the frame
    annotated = self._overlay_renderer(annotated, armed=..., is_recording=...)

    # 9. Publish the frame for the GUI to display
    self._bus.publish(TOPIC_FRAME, (annotated, new_level))
    return annotated
```

### 3.3 — `_react_to_critical()` — what happens on a breach

```python
def _react_to_critical(self, frame):
    # 1. Play the siren (best effort — never crash if it fails)
    if self.sound_enabled:
        self._safe(self._alarm.play, "Alarm play failed")

    # 2. Start video recording if not already recording
    if not self._recorder.is_recording:
        self._safe(lambda: self._recorder.start(frame), "Recorder start failed")

    # 3. Save snapshot + send Telegram + write event log (respecting cooldown)
    decision = self._dispatcher.dispatch(ThreatLevel.CRITICAL, frame)
    if decision.sent:
        self._mutate_state(alerts_sent=self.state.alerts_sent + 1)
        self._bus.publish(TOPIC_LOG, ("🚨 Sending Telegram alert...", "critical"))
```

The key trick: `_safe(fn, message)` wraps every external call. If `_alarm.play()` raises an error (e.g. siren file missing), we **log it and continue**. We never crash the app — the user would rather have *partial* monitoring than *no* monitoring.

### 3.4 — `alert_dispatcher.py` — the cooldown gatekeeper

This is the single decision point for *"do we send an alert right now?"*. The whole class is ~120 lines.

```python
def dispatch(self, threat_level, frame) -> DispatchDecision:
    # Skip non-critical frames
    if threat_level is not ThreatLevel.CRITICAL:
        return DispatchDecision(sent=False, reason="not_critical")

    # Skip if disarmed
    if not self._notifier.is_armed:
        return DispatchDecision(sent=False, reason="disarmed")

    # Skip if too soon since the last alert
    now = self._clock.now()
    elapsed = now - self._last_alert_time
    if elapsed <= self.cooldown_seconds:
        return DispatchDecision(sent=False, reason="cooldown")

    # All checks passed — save the snapshot and send the alert
    snapshot_path = self._snapshot_store.save(frame, label="alert")
    event = AlertEvent(timestamp=datetime.now(), threat_level=threat_level,
                      message=..., snapshot_path=snapshot_path)
    self._notifier.send_alert(snapshot_path, event.message)
    self._event_log.append(event)
    self._last_alert_time = now
    return DispatchDecision(sent=True, reason="ok", event=event)
```

**Note the famous "negative-infinity" trick:**
```python
self._last_alert_time: float = float("-inf")
```
This makes the **very first alert** always pass the cooldown check, no matter what the current clock value is. (v1 accidentally relied on `time.time()` returning a huge number — works in production but fails in tests with a fake clock starting at zero.)

### 3.5 — `events.py` — the in-process pub/sub bus

```python
class EventBus:
    def publish(self, topic, payload):
        # call every subscriber for this topic
        for handler in self._subscribers.get(topic, []):
            try:
                handler(payload)
            except Exception:
                logger.exception("subscriber crashed; ignoring")

    def subscribe(self, topic, handler):
        with self._lock:
            self._subscribers.setdefault(topic, []).append(handler)
```

Topics:
- `TOPIC_FRAME` → a new frame is ready to be drawn
- `TOPIC_DETECTIONS` → list of detections in the current frame
- `TOPIC_STATE` → the SystemState changed
- `TOPIC_ALERT` → a Telegram alert was just sent
- `TOPIC_LOG` → a line of text to add to the activity log
- `TOPIC_ERROR` → something went wrong

**Why a bus?** Because the surveillance service shouldn't know that the GUI exists. It just *publishes events*. The GUI *subscribes* to them. If you remove the GUI and write a headless mode, the surveillance still works — it just publishes to nobody.

### 3.6 — Demo for Module 3

1. Open `surveillance_service.py`. Walk through `process_once()` line by line on the projector.
2. Run `pytest tests/unit/test_surveillance_service.py -v`. Show the 5 tests using `FakeCamera`, `FakeDetector`, etc. — no real camera anywhere.
3. The headline test verifies: *"an unknown person in ROI triggers exactly one Telegram alert per cooldown window."*

### 3.7 — Likely engineer question

> **Q: "Why a cooldown? Why not alert on every CRITICAL frame?"**
>
> **A:** At 20 FPS, a person standing in the ROI for 30 seconds would generate **600 Telegram messages**. That's spam. The cooldown collapses it into **one alert per intruder per window**, which is what the owner actually wants. The dispatcher is the **single decision point** so the rule lives in exactly one file. If we want to change cooldown logic to "exponential backoff" or "5 alerts then stop", it's one file to edit.

---

<a name="-module-4"></a>
## 🟥 MODULE 4 — Object Detection (YOLOv8 + ROI Breach)

**Owner:** Member 4 — *the AI / Computer Vision expert of the team*
**The story you tell:** *"My module is the **eyes** of the system. I take a raw frame from the camera and tell the rest of the code: 'here are the people I see, here are their body joints, and here are the ones who crossed the line.' I do this 20 times per second using YOLOv8 pose estimation."*

---

### 4.1 — What is YOLOv8? (in plain English)

**YOLO** stands for **"You Only Look Once"**. It is a family of AI models invented in 2016 that do **object detection** — finding objects in images. Other models (R-CNN, Fast R-CNN) look at the image in **multiple passes**, which is slow. YOLO looks at the image **once** in a single neural network pass, which is **very fast** — fast enough to run on a webcam in real time.

YOLOv8 is the **8th version**, released by a company called **Ultralytics** in 2023. It is the current state of the art for real-time detection on CPUs and laptops.

YOLOv8 comes in several sizes:
| Model | Size | Speed | Accuracy |
|---|---|---|---|
| `yolov8n` (nano) | 6 MB | Very fast | Good |
| `yolov8s` (small) | 22 MB | Fast | Better |
| `yolov8m` (medium) | 52 MB | Medium | Even better |
| `yolov8l` / `yolov8x` | 87 / 136 MB | Slow on CPU | Best |

We use **`yolov8n-pose.pt`** (the nano version, ~6 MB) because we run on **laptops without GPUs**.

### 4.2 — What is "pose estimation"?

Regular YOLOv8 gives you a **rectangle** around each object. The **pose** version gives you the rectangle **PLUS 17 body joints** (called "keypoints") for every person:

```
COCO 17 keypoints (the standard pose layout):
  0: Nose
  1: Left eye          2: Right eye
  3: Left ear          4: Right ear
  5: Left shoulder     6: Right shoulder
  7: Left elbow        8: Right elbow
  9: Left wrist       10: Right wrist
 11: Left hip         12: Right hip
 13: Left knee        14: Right knee
 15: Left ankle       16: Right ankle
```

Each keypoint is **3 numbers**: `(x, y, confidence)`. So for one person, the model returns 17×3 = 51 numbers.

### 4.3 — Why we use only 3 keypoints (nose + 2 wrists)

For an intrusion, what matters is **"did any body part actually cross the line?"**. We don't need to track every joint.

We pick **nose (0)**, **left wrist (9)**, **right wrist (10)** because:
- The **nose** is in the centre of the face. If a person leans their head into the area, we catch it.
- The **wrists** are the most likely to reach across a line (grabbing, pointing, breaking through).

If we used ankles, a person walking past the line at a distance would falsely trigger as they walked towards the camera. If we used the bounding box, the box has lots of empty space and a person *near* the line would trigger when they're not actually inside it. **Joint-based breach is much more accurate.**

### 4.4 — The YOLOv8 inference call

```python
results = self.model.track(
    frame,
    classes=[0],           # only "person" class (COCO id 0)
    conf=self.confidence_threshold,  # ignore weak detections (default 0.6)
    persist=True,          # keep the same track_id across frames
    verbose=False,         # silence YOLO's printed output
)
```

- `classes=[0]` → we tell YOLO "only return person detections, skip cars / dogs / chairs / etc."
- `conf=0.6` → if YOLO is less than 60% sure, ignore it.
- `persist=True` → enables the **tracker**, which assigns a **consistent ID** to each person across frames. So if person ID 5 walks past, the next frame the same person is still ID 5. Useful for "count unique intruders today".

### 4.5 — Drawing the ROI polygon

```python
# Convert normalised ROI coords → pixel coords for this frame
roi_pixel_cnt = np.array(
    [(int(x * width), int(y * height)) for (x, y) in roi.points],
    dtype=np.int32,
)
# Draw the polygon as a red outline
cv2.polylines(frame, [roi_pixel_cnt], isClosed=True,
              color=(255, 0, 0), thickness=2)
# Label it
cv2.putText(frame, "Restricted Area", (roi_pixel_cnt[0][0], roi_pixel_cnt[0][1] - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
```

Plain English: convert normalised ROI to pixels, draw a red outline, write "Restricted Area" above the first corner.

### 4.6 — The breach check (the heart of detection)

For each detected person, we get their 17 keypoints and check the 3 critical ones:

```python
critical_points = [
    ("Nose",    kpts[0]),
    ("L-Wrist", kpts[9]),
    ("R-Wrist", kpts[10]),
]

is_breach = False
breach_pts = []

for _, pt_data in critical_points:
    px, py, pt_conf = pt_data    # unpack (x, y, confidence)

    if pt_conf < 0.5:
        continue   # skip joints we can't see clearly

    px_i, py_i = int(px), int(py)

    # cv2.pointPolygonTest returns:
    #   +1 if inside the polygon
    #    0 if exactly on the edge
    #   -1 if outside
    if cv2.pointPolygonTest(roi_pixel_cnt, (px_i, py_i), False) >= 0:
        is_breach = True
        breach_pts.append((px_i, py_i))
```

**The mathematical core: `cv2.pointPolygonTest`** uses the **ray casting algorithm** to determine if a point is inside an arbitrary polygon. It draws an imaginary line from the point to infinity and counts how many polygon edges it crosses. **Odd = inside. Even = outside.** This is computer graphics 101 — the same algorithm used in painting tools to fill a shape with colour.

### 4.7 — Deriving the face box

Once we know a person is breaching (or just to identify them), we need a tight box around their **face** for face recognition.

```python
# Use face keypoints: nose, eyes, ears (indices 0-4)
face_kpts = kpts[0:5]
# Keep only the high-confidence ones
valid_face_pts = face_kpts[face_kpts[:, 2] > 0.5]
if len(valid_face_pts) >= 2:
    # Compute bounding rectangle of those keypoints
    bg_x1 = int(np.min(valid_face_pts[:, 0]))
    bg_y1 = int(np.min(valid_face_pts[:, 1]))
    bg_x2 = int(np.max(valid_face_pts[:, 0]))
    bg_y2 = int(np.max(valid_face_pts[:, 1]))

    # Make it square (face_recognition prefers square crops)
    cx, cy = (bg_x1 + bg_x2) // 2, (bg_y1 + bg_y2) // 2
    sq_size = max(bg_x2 - bg_x1, bg_y2 - bg_y1)
    # Add 80% padding so the chin and hair are included
    size = sq_size + int(sq_size * 0.8)
    half_size = size // 2

    # Clip to image boundaries
    fx1 = max(0, cx - half_size)
    fy1 = max(0, cy - half_size)
    fx2 = min(width, cx + half_size)
    fy2 = min(height, cy + half_size)
```

In words: find the box that encloses the face joints → make it square (because face recognisers expect squares) → pad it by 80% (so chin + hair are included) → clip to the screen.

### 4.8 — Drawing the result

```python
color = (0, 0, 255) if status is PersonStatus.CRITICAL else (0, 255, 0)
# (BGR format — OpenCV uses BGR, not RGB!)

label_text = "INTRUDER [BREACH]" if is_breach else name

cv2.putText(frame, label_text, (fx1, fy1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
cv2.rectangle(frame, (fx1, fy1), (fx2, fy2), color, 2)
```

Red box + "INTRUDER [BREACH]" for breaches. Green box + name for everyone else.

### 4.9 — Demo for Module 4

1. Open the GUI.
2. Stand outside the ROI → green box, label "Unknown".
3. Stand just outside, then **reach your hand across the line** → instant red box + "INTRUDER [BREACH]" + siren. Explain: *"That works because we tracked my wrist keypoint, not my bounding box."*
4. Stand inside the ROI but keep your hands out → still breach (because the nose is inside).

### 4.10 — Likely engineer question

> **Q: "Why YOLOv8-pose instead of regular YOLOv8?"**
>
> **A:** Regular YOLO gives only bounding boxes. The bbox is bigger than the actual person — there's empty space around the limbs. If we used bbox-vs-polygon overlap, a person *standing near* the ROI would trigger when only the **box** crosses, not the actual body. Pose gives us **real body joints**, so we can ask "did the wrist *actually* enter the area?". Much more accurate, almost zero false positives.
>
> Also: pose detection costs only ~10% more inference time than regular YOLO. Free lunch.

---

<a name="-module-5"></a>
## 🟪 MODULE 5 — Face Recognition (Biometric Authentication)

**Owner:** Member 5 — *the second AI / CV expert*
**The story you tell:** *"My module answers the question: 'is this person family or a stranger?'. I use the `dlib` library, which converts every face into a **128-number fingerprint**. By comparing fingerprints, I can recognise people I've seen before — and gracefully fall back to 'Unknown' if the dlib library isn't installed."*

---

### 5.1 — What is "face recognition"?

There are 3 different problems often confused:
1. **Face detection** = "is there a face in this image, and where?"
2. **Face recognition** = "*whose* face is this?"
3. **Face verification** = "is this the same person as in this other image?"

We do **face recognition**: we have a folder of known photos (`known_faces/`) and for every new face, we ask "is this any of them?".

### 5.2 — How face recognition works mathematically (in 3 steps)

1. **Detect the face** — find a rectangle around the face in the image.
2. **Encode it** — pass the face through a deep neural network that outputs a **128-dimensional vector** (a list of 128 numbers). This vector is the face's "fingerprint". Two photos of the **same person** produce *similar* vectors (close in 128-D space). Two **different people** produce vectors that are far apart.
3. **Compare** — compute the **Euclidean distance** between the new vector and every saved vector. If the distance is below a threshold (we use **0.5**), it's a match.

**Why 128 dimensions?** Because the network was trained with that architecture. It's enough to distinguish billions of faces with very low error rate (~99.38% accuracy on the LFW benchmark).

### 5.3 — The libraries we use

- **`dlib`** — a C++ machine learning library that includes the actual face recognition neural network. **Hard to install on Windows** because it needs Visual Studio Build Tools (C++ compiler).
- **`face_recognition`** — a friendly Python wrapper around dlib. The two go together.

### 5.4 — The 3 files

```
src/fess/infrastructure/face/
├── known_faces_repo.py    ← reads photos from disk, makes encodings
├── dlib_recognizer.py     ← real implementation (when dlib is installed)
└── null_recognizer.py     ← graceful fallback (when dlib is NOT installed)
```

### 5.5 — `known_faces_repo.py` — loading the database

```python
def load_all(self) -> tuple[list, list]:
    encodings = []
    names = []
    for path in self._known_dir.glob("*.jpg"):
        try:
            img = cv2.imread(str(path))               # load image (BGR)
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)  # convert to RGB
            encs = face_recognition.face_encodings(rgb)   # extract 128-D vector
            if encs:
                # Extract name from filename: john.jpg or john_1.jpg → "john"
                name = path.stem.split("_")[0]
                encodings.append(encs[0])
                names.append(name)
        except Exception:
            logger.warning("Failed to load %s", path)
    return encodings, names
```

**Filename convention:**
- `John.jpg` → name = `John`
- `john_1.jpg`, `john_2.jpg` → both resolve to `john`

The split-on-underscore trick lets you have **multiple photos per person** (different lighting / angles) under the same name — improves robustness.

### 5.6 — `dlib_recognizer.py` — the real implementation

```python
class DlibFaceRecognizer:
    def __init__(self, known_faces_dir):
        try:
            import face_recognition          # might fail!
            self._face_recognition = face_recognition
            self._available = True
        except ImportError:
            logger.error("face_recognition not installed")
            self._available = False
            return
        self._repo = KnownFacesRepo(known_faces_dir)
        self._encodings, self._names = self._repo.load_all()

    @property
    def is_available(self) -> bool:
        return self._available

    def identify(self, frame, bbox) -> str:
        # Crop the face from the frame
        x1, y1, x2, y2 = bbox.as_tuple()
        face_image = frame[y1:y2, x1:x2]
        rgb = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)

        # Encode it
        encs = self._face_recognition.face_encodings(rgb)
        if not encs:
            return "Unknown"

        # Compare against every saved encoding
        matches = self._face_recognition.compare_faces(
            self._encodings, encs[0], tolerance=0.5
        )
        if any(matches):
            return self._names[matches.index(True)]
        return "Unknown"

    def refresh(self):
        """Re-read known_faces/ from disk (call after capture)."""
        self._encodings, self._names = self._repo.load_all()

    def save_known_face(self, frame, name):
        """Save the current frame as a new known face and refresh."""
        path = self._repo.directory / f"{name}.jpg"
        cv2.imwrite(str(path), frame)
        self.refresh()
```

### 5.7 — `null_recognizer.py` — the graceful fallback

When dlib fails to install (common on Windows without C++ tools), the container hot-swaps in this class:

```python
class NullFaceRecognizer:
    @property
    def is_available(self) -> bool:
        return False

    def identify(self, frame, bbox) -> str:
        return "Unknown"

    def refresh(self):
        pass

    def save_known_face(self, frame, name):
        # Still save the file to disk so it works after installing dlib later
        path = Path("known_faces") / f"{name}.jpg"
        cv2.imwrite(str(path), frame)
```

Key idea: **the null recognizer still saves photos to disk**. So if the user captures faces during null mode, then installs dlib later, those photos are already there ready to be loaded. This is graceful degradation — the app **never** crashes because of a missing dependency.

### 5.8 — Why the detector currently shows "Unknown" for everyone

In `yolov8_detector.py` there's this line:
```python
# Identity (kept disabled to mirror legacy behaviour)
name = "Unknown"
is_authorized = False
```

This is **intentional**. The v1 detector explicitly disabled per-frame face recognition (it was too slow, ~200ms per face). The v2 refactor **preserved this exact behaviour** — but the `face_recognizer` is already injected into the detector. To enable real recognition, replace those 2 lines with:

```python
name = self.face_recognizer.identify(frame, face_bbox)
is_authorized = name != "Unknown"
```

One commit, and the system tells your face from a stranger's. **Member 5 should demonstrate this on stage by editing those two lines live**, if you're feeling brave.

### 5.9 — Demo for Module 5

1. Drop your own photo as `name.jpg` into `known_faces/`.
2. Edit `yolov8_detector.py` lines 146-147 to call `face_recognizer.identify(...)`.
3. Run the app. Stand in the camera view. Your name appears in green.
4. Hold up a picture of someone else on your phone — label flips to "Unknown" in red.

### 5.10 — Likely engineer question

> **Q: "Can someone fool the system with a photo on a phone?"**
>
> **A:** Yes, in the current setup. We do **face recognition**, not **liveness detection** (which checks if it's a real, living face). For production-grade security, you'd add liveness detection (blink detection, depth from stereo camera, infrared). But for a college project demonstrating the AI pipeline, the current approach is correct. Liveness detection would be the natural next feature to add.

---

<a name="-module-6"></a>
## 🟫 MODULE 6 — Camera, Alarm, Recording, Persistence, Overlay

**Owner:** Member 6 — *the systems / I-O expert*
**The story you tell:** *"My module is everything that touches **hardware, disk, or pixels on the screen** — the unglamorous but essential plumbing. I make the camera non-blocking with a clever queue, save AVI videos with cv2.VideoWriter, write events to a JSONL log file, and paint the HUD overlay on every frame."*

---

### 6.1 — The threading problem with cameras

Imagine you write this naive code:
```python
while True:
    frame = camera.read()       # takes 30ms
    detections = detector.detect(frame)   # takes 40ms
    draw_on_screen(frame)       # takes 10ms
```

Every iteration takes **80ms**, so you get **12 FPS**. The camera was idle for 50ms each cycle. Worse: while the AI was running, **the GUI was frozen**. Buttons didn't respond.

**Solution:** put the camera in a **separate thread** so it reads frames **continuously**, regardless of what the main thread is doing.

### 6.2 — `ThreadedOpenCVCamera` — the non-blocking webcam

```python
class ThreadedOpenCVCamera:
    def __init__(self, src=0, width=1280, height=720):
        self.capture = cv2.VideoCapture(src)
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

        self._q = queue.Queue(maxsize=2)     # 2-slot buffer
        self._running = True
        self._thread = threading.Thread(target=self._reader, daemon=True)
        self._thread.start()

    def _reader(self):
        while self._running:
            ret, frame = self.capture.read()
            if not ret:
                time.sleep(0.1)
                continue
            # If queue is full, drop the oldest frame (keep only freshest)
            if not self._q.empty():
                try: self._q.get_nowait()
                except queue.Empty: pass
            self._q.put(frame)

    def read(self):
        return self._q.get_nowait() if not self._q.empty() else None

    def release(self):
        self._running = False
        self.capture.release()
```

**The magic insight:** the consumer (the main thread) should always see the **freshest** frame. If the consumer is slow and the camera produced 5 frames in the meantime, we don't want the consumer to process **stale** frames from 200ms ago. So we **drop old frames** when the queue is full and only keep the latest 2.

**Why a `Queue` and not a single variable?** Because Python's queue is **thread-safe** — two threads can read/write without colliding. A regular variable would need explicit locks.

**Why daemon=True?** A daemon thread dies automatically when the main program exits. If we forgot to clean it up, the program would still terminate cleanly.

### 6.3 — `WinsoundAlarm` — the siren

```python
import winsound   # only available on Windows!

class WinsoundAlarm:
    def __init__(self, siren_path):
        self._siren_path = siren_path

    def play(self):
        winsound.PlaySound(
            self._siren_path,
            winsound.SND_FILENAME | winsound.SND_ASYNC
        )

    def stop(self):
        winsound.PlaySound(None, winsound.SND_PURGE)
```

- `SND_FILENAME` → "treat the first argument as a filename, not a system sound name"
- `SND_ASYNC` → "don't block; play in the background"
- On non-Windows systems, `import winsound` fails → we set `_AVAILABLE = False` and every method becomes a no-op. **The app still runs**, just silently.

### 6.4 — `OpenCVRecorder` — saving AVI clips

```python
class OpenCVRecorder:
    def __init__(self, logs_dir, fps=20):
        self._logs_dir = logs_dir
        self._fps = fps
        self._writer = None
        self.started_at = 0.0

    @property
    def is_recording(self):
        return self._writer is not None

    def start(self, frame):
        h, w = frame.shape[:2]
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self._logs_dir / f"alert_{ts}.avi"
        fourcc = cv2.VideoWriter_fourcc(*"XVID")    # codec
        self._writer = cv2.VideoWriter(str(path), fourcc, self._fps, (w, h))
        self.started_at = time.time()

    def write(self, frame):
        if self._writer is not None:
            self._writer.write(frame)

    def stop(self):
        if self._writer is not None:
            self._writer.release()
            self._writer = None
```

**What is a "codec"?** A codec (Coder/Decoder) is the algorithm that compresses the video. **XVID** is open-source, royalty-free, and produces small files. We wrap it in an **AVI container** (the file format on disk). Together: `.avi` with XVID compression = compatible with VLC, Windows Media Player, and most video tools.

**Clip length policy** (enforced in the surveillance service):
- **Minimum 5 seconds** — even if the intruder leaves after 1 second, record for at least 5s so the clip has context.
- **Maximum 10 seconds** — never let a clip grow forever. If the intruder is still there, save the current clip and start a new one (the cooldown will throttle this).

### 6.5 — `SnapshotStore` — saving JPEG snapshots

```python
class SnapshotStore:
    def __init__(self, logs_dir):
        self._logs_dir = Path(logs_dir)

    def save(self, frame, label="alert") -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self._logs_dir / f"{label}_{ts}.jpg"
        ok = cv2.imwrite(str(path), frame)
        if not ok:
            raise IOError(f"Failed to write {path}")
        return str(path)
```

Filename format: `alert_20260518_153042.jpg`. Sortable by timestamp.

**Important:** `cv2.imwrite` returns `False` (not raises!) on failure (disk full, permission denied). We explicitly raise an IOError so the dispatcher can catch it and **skip the alert** rather than send a broken file.

### 6.6 — `JSONLEventLog` — append-only structured log

```python
class JSONLEventLog:
    def __init__(self, path):
        self._path = Path(path)
        self._lock = threading.Lock()

    def append(self, event: AlertEvent):
        record = {
            "timestamp": event.timestamp.isoformat(),
            "threat_level": event.threat_level.value,
            "message": event.message,
            "snapshot_path": event.snapshot_path,
        }
        line = json.dumps(record)
        with self._lock:
            with open(self._path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
```

**What is JSONL?** JSON Lines. One JSON object per line. Easy to **append** (just open in append mode). Easy to **parse** (one line = one record). Perfect for logs. Tools like Splunk, Elasticsearch, and `jq` can ingest JSONL directly.

Example `logs/events.jsonl`:
```
{"timestamp":"2026-05-18T15:30:42","threat_level":"CRITICAL","message":"...","snapshot_path":"logs/alert_20260518_153042.jpg"}
{"timestamp":"2026-05-18T15:31:18","threat_level":"CRITICAL","message":"...","snapshot_path":"logs/alert_20260518_153118.jpg"}
```

The `threading.Lock` ensures that if two threads try to write at the same time, they don't interleave.

### 6.7 — `overlay.py` — the HUD on the video

This file paints a status bar across the top of every frame:

```python
def draw_status_overlay(frame, *, armed, is_recording):
    h, w = frame.shape[:2]
    BAR_HEIGHT = 60

    # Semi-transparent dark bar at the top
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, BAR_HEIGHT), (20, 20, 20), -1)
    frame[:] = cv2.addWeighted(overlay, 0.6, frame, 0.4, 0)

    # Left: "● ARMED" green or "○ STANDBY" grey
    if armed:
        cv2.putText(frame, "● ARMED", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    else:
        cv2.putText(frame, "○ STANDBY", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (180, 180, 180), 2)

    # Middle: red REC circle when recording
    if is_recording:
        cv2.circle(frame, (w // 2 - 30, 30), 8, (0, 0, 255), -1)
        cv2.putText(frame, "REC", (w // 2 - 15, 38),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

    # Right: current timestamp
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cv2.putText(frame, ts, (w - 230, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)

    return frame
```

**What is `cv2.addWeighted`?** It blends two images: `0.6 × overlay + 0.4 × frame`. Used here to make the dark bar **semi-transparent** so the user can still see what's happening behind it.

**Why does this file live in `infrastructure/` and not `presentation/`?** Because it uses `cv2`, and `cv2` is forbidden in the presentation layer (Clean Architecture rule). The surveillance service injects this function as an `overlay_renderer` argument.

### 6.8 — `clock.py` — testable time

```python
class SystemClock:
    def now(self) -> float:
        return time.time()
```

Three lines. Exists because in tests we can substitute a `FakeClock`:
```python
class FakeClock:
    def __init__(self): self._t = 0.0
    def now(self): return self._t
    def advance(self, seconds): self._t += seconds
```

This makes cooldown tests **instant** instead of waiting 30 real seconds.

### 6.9 — Demo for Module 6

1. Run the app for 60 seconds, walk past the camera a few times.
2. Open the `logs/` folder. Show:
   - `alert_20260518_*.jpg` — snapshots
   - `alert_20260518_*.avi` — video clips (play one in VLC)
   - `events.jsonl` — open in a text editor, show one JSON object per line
   - `fess.log` — the verbose log file
3. Open the `events.jsonl` and run `python -c "import json; [print(json.loads(l)['timestamp']) for l in open('logs/events.jsonl')]"` to demonstrate structured-log usefulness.

### 6.10 — Likely engineer question

> **Q: "Why a 2-slot queue and not a 1-slot or 10-slot?"**
>
> **A:**
> - **1 slot** would block the camera thread every time the consumer was slow (cv2.VideoCapture has internal buffering that gets confused if we stall it).
> - **10 slots** would cause **lag** — consumers would process stale frames from 500ms ago.
> - **2 slots** is the sweet spot: 1 "current" frame + 1 "in-progress write" frame, with explicit drop-oldest policy. Worst-case latency is one frame (~50ms) which is imperceptible.

---

<a name="-module-7"></a>
## 🟧 MODULE 7 — Notifications + GUI (Telegram Bot + CustomTkinter Dashboard)

**Owner:** Member 7 — *the UI / network expert*
**The story you tell:** *"My module is the **face of the project**. I built the dashboard the user sees, the buttons they click, the activity log they read, the gallery of past alerts — and I built the Telegram bot that wakes them up at 3 AM. The hardest part was the threading: 4 different threads all wanting to update the GUI, and Tkinter not being thread-safe."*

---

### 7.1 — Part A: The Telegram Bot

**What is a Telegram bot?** A bot is a special kind of Telegram account that programs can control. Anyone with the bot's username can chat with it. Our bot:
- **Sends** photo alerts when a breach happens.
- **Receives** `/arm`, `/disarm`, `/start` commands so the owner can control the system from anywhere in the world.

**How to make a bot:**
1. Open Telegram, search `@BotFather`, type `/newbot`.
2. Pick a name. BotFather gives you a **token** (a long string like `123456:ABC-DEF...`).
3. Put that token in `.env` as `TELEGRAM_TOKEN`.

### 7.2 — The threading architecture of the Telegram bot

The python-telegram-bot library is **asynchronous** (uses `async`/`await`). But our main loop is **synchronous**. How do we mix them?

**Solution:** the `TelegramNotifier` runs the bot on a **dedicated daemon thread** with its own **asyncio event loop**.

```python
class TelegramNotifier:
    def __init__(self, token, chat_id, allowed_ids):
        self._token = token
        self._chat_id = chat_id
        self._allowed_ids = allowed_ids
        self.loop = None
        self.is_armed = True
        self.is_online = False

    def start(self):
        self.thread = threading.Thread(target=self._run_bot, daemon=True)
        self.thread.start()

    def _run_bot(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self._init_bot())
            self.loop.run_forever()
        except Exception:
            logger.exception("Bot thread crashed")
        finally:
            self.loop.close()

    async def _init_bot(self):
        from telegram.ext import Application, CommandHandler
        self._app = Application.builder().token(self._token).build()
        self._app.add_handler(CommandHandler("start", self._on_start))
        self._app.add_handler(CommandHandler("arm", self._on_arm))
        self._app.add_handler(CommandHandler("disarm", self._on_disarm))
        await self._app.initialize()
        await self._app.start()
        await self._app.updater.start_polling()
        self.is_online = True
```

**How does the main thread send a message?**
```python
def send_alert(self, image_path, message):
    if self.loop is None:
        return
    asyncio.run_coroutine_threadsafe(
        self._send_alert_coroutine(image_path, message),
        self.loop,
    )
```

`run_coroutine_threadsafe` schedules the coroutine on the bot's event loop **from a different thread**. The call returns immediately (fire-and-forget) so the GUI never blocks waiting for the network.

```python
async def _send_alert_coroutine(self, image_path, message):
    with open(image_path, "rb") as f:
        await self._app.bot.send_photo(
            chat_id=self._chat_id,
            photo=f,
            caption=message,
        )
```

### 7.3 — Authorization for bot commands

Anyone who knows the bot username can send `/arm` or `/disarm`. To prevent abuse, we check the sender's user ID:

```python
def _is_authorized(self, user_id):
    if not self._allowed_ids:
        return True   # empty list = allow anyone (with warning at startup)
    return user_id in self._allowed_ids
```

Set `ALLOWED_TELEGRAM_IDS=123456,789012` in `.env`.

### 7.4 — Part B: The GUI

We use **CustomTkinter** — a modern, dark-themed wrapper around Python's built-in `tkinter`. Pros:
- Ships with Python (zero install on Windows / Mac).
- Cross-platform (Windows / Linux / Mac all look the same).
- No need for a web browser or a GPU.

### 7.5 — Window layout

```
┌──────────────────────────────────────────────────────────────────┐
│  🦅 FALCON EYE SECURITY                  2026-05-18 15:30:42     │  ← header
├──────────────────────────────────┬───────────────────────────────┤
│                                  │ ┌─────────┬─────────┬───────┐ │
│                                  │ │Dashboard│ Gallery │Settings│ │  ← tabs
│                                  │ ├─────────┴─────────┴───────┤ │
│         [LIVE VIDEO]             │ │ System Status              │ │
│         with ROI polygon         │ │  ● ARMED       (badge)     │ │
│         and detection            │ │  ● TG ONLINE   (badge)     │ │
│         boxes                    │ │                            │ │
│                                  │ │ Statistics                 │ │
│                                  │ │  Total: 42   Auth: 0       │ │
│                                  │ │  Intr: 3    Alerts: 1      │ │
│                                  │ │                            │ │
│                                  │ │ Controls                   │ │
│                                  │ │  [ARM] [DISARM] [EXIT]     │ │
│                                  │ │                            │ │
│                                  │ │ Activity Log               │ │
│                                  │ │  15:30:42 ⚠️ Person...      │ │
│                                  │ │  15:30:45 🚨 INTRUDER...    │ │
│                                  │ │  ...                       │ │
│                                  │ └────────────────────────────┘ │
└──────────────────────────────────┴───────────────────────────────┘
```

### 7.6 — The PIN dialog (startup security)

On launch, the main window is **hidden** and a small modal dialog appears asking for a PIN (default `1234`, configurable via `FESS_PIN`). Only after the correct PIN is entered does the main window deiconify (un-hide).

This is a **simple but effective** safeguard so that someone with physical access to the laptop can't just open the app and view the camera feed.

### 7.7 — The heartbeat: `update_frame()`

This is the **single most important** function in the GUI:

```python
def update_frame(self):
    if not self.running:
        return
    frame = self.surveillance.process_once()    # one full pipeline run
    if frame is not None:
        self.video_panel.render(frame)
    self.after(10, self.update_frame)            # schedule next iteration
```

**`self.after(10, fn)`** is Tkinter's scheduler. It says: "in 10 milliseconds, call `fn` on the main thread". This is **not** a thread — it's a scheduler that runs `fn` between GUI event processing.

Why not a worker thread? Because **Tkinter is not thread-safe**. Touching widgets from a background thread → random crashes. By staying on the main thread, we have no race conditions, no locks, no headaches.

The effective FPS is `1 / (10ms + AI_inference_time)` ≈ **15–30 FPS** on a laptop CPU.

### 7.8 — The Tk event bridge — cross-thread updates

But wait — what about updates from **other threads**? E.g. the Telegram bot thread wants to update the badge to "ONLINE" when the bot connects. If it does `dashboard.badge.set("ONLINE")` directly → crash.

Solution: `TkEventBridge` wraps every event-bus subscription in `root.after(0, ...)`:

```python
class TkEventBridge:
    def __init__(self, root, event_bus):
        self._root = root
        self._bus = event_bus

    def on(self, topic, handler):
        def safe_handler(payload):
            # Schedule on main thread, never call directly
            self._root.after(0, lambda: handler(payload))
        self._bus.subscribe(topic, safe_handler)
```

Now, when **any** thread publishes to the bus, the handler runs on the **main Tk thread**. Safe.

### 7.9 — The 3 tabs

#### Dashboard tab
- **System Status** — 2 badges (ARMED/DISARMED, TG ONLINE/OFFLINE).
- **Statistics** — 4 cards (Total Detections, Authorized, Intruders, Alerts Sent).
- **Controls** — 3 buttons (ARM, DISARM, EXIT).
- **Activity Log** — scrolling text with timestamped, colour-coded entries.

#### Gallery tab
- Reads `logs/*.jpg`, takes the 20 newest, displays as thumbnails (250×200 px).
- Auto-refreshes when `alerts_sent` increments.

#### Settings tab
- **Siren switch** → `surveillance.set_sound_enabled(bool)`
- **Confidence slider** (0.3 → 0.9) → `surveillance.set_confidence_threshold(float)`
- **Cooldown slider** (5s → 120s) → `surveillance.set_cooldown(float)`
- **Add Authorized Person** — name field + Capture button → `camera.read()` + `face_recognizer.save_known_face(frame, name)` + log success.

### 7.10 — The 4 threads at runtime

| Thread | Role | Owns |
|---|---|---|
| **Main (Tk)** | GUI + per-frame loop. The **only** thread allowed to touch widgets. | `update_frame`, all `tk.Label`, `tk.Button`, `CTk*` objects |
| **Camera reader** | Daemon. Reads frames from cv2 into the 2-slot queue. | `cv2.VideoCapture`, the queue |
| **Telegram** | Daemon. Runs an asyncio event loop forever. | `telegram.ext.Application`, the bot |
| (Recorder writes happen inline on Tk — no separate thread.) | | |

Communication:
- **Camera → main**: `queue.Queue` (thread-safe by Python).
- **Surveillance → GUI**: event bus + TkEventBridge.
- **Main → Telegram**: `asyncio.run_coroutine_threadsafe(coro, loop)` — fire-and-forget.

### 7.11 — Demo for Module 7

Live, on the projector:
1. **Show the PIN dialog**. Type `1234` + Enter.
2. **Dashboard opens**. Point out badges, stat cards, log.
3. **Walk in front of the camera**. Watch the video panel update at ~25 FPS.
4. **Cross the ROI**. Watch:
   - Activity log → "🚨 INTRUDER ALERT..."
   - Intruders counter → +1
   - Alerts Sent counter → +1
   - **Your phone buzzes** with a Telegram photo. (Have it on the projector.)
5. **DM `/disarm` to the bot from your phone**. Watch the badge in the GUI flip in real time.
6. **Click DISARM in the GUI**. Walk into the ROI again — no alert. Tester logs show "Alert NOT sent: System is DISARMED".

This single demo proves: AI works, ROI works, Telegram works, threading works, GUI works.

### 7.12 — Likely engineer question

> **Q: "Why CustomTkinter and not a web frontend (React, Flask)?"**
>
> **A:** Two reasons:
> 1. **Zero install.** Tkinter ships with Python. A web frontend would need Node, npm, a build pipeline, and a separate browser to open. For a class project, that's overkill.
> 2. **Direct access to the camera and threads.** With a desktop app, the AI loop and the GUI share memory — no need for HTTP, WebSockets, or serialisation. Frames just pass as numpy arrays.
>
> If we ever wanted to add remote access (control from anywhere in the world), the **Telegram bot already does that** — without needing to host a web server.

---

<a name="12-live-demo-script"></a>
## 12. Live demo script (for presentation day)

A single 3-minute demo where every member narrates the step that maps to **their** module:

| # | Action | Module spotlighted | What member says |
|---|---|---|---|
| 1 | Double-click `run.bat`, wait for PIN dialog. | Module 1 | *"The launcher script set up the environment and ran main.py, which built the container — the factory that wires all the layers together."* |
| 2 | Type `1234` + Enter. Dashboard opens, badges green. | Module 7 | *"The PIN dialog uses a modal CTkToplevel that blocks the main window until I authenticate. Now the main loop is running at ~25 FPS."* |
| 3 | Empty room → status SAFE. | Module 2 | *"My state machine evaluates the threat: no detections means SAFE. Pure function, microseconds to compute."* |
| 4 | Walk into view, outside ROI → status WARNING, green box. | Module 4 | *"YOLOv8 detected me with 0.85 confidence. None of my watched keypoints — nose, left wrist, right wrist — entered the red polygon, so no breach."* |
| 5 | Reach hand across the line → CRITICAL, red box + siren. | Modules 4 + 6 | *"My wrist keypoint entered the ROI — `cv2.pointPolygonTest` returned +1. The alarm is playing via winsound, and the recorder started a new AVI file."* |
| 6 | Phone buzzes within 2 seconds. | Module 7 | *"The surveillance service called `dispatcher.dispatch`. Cooldown passed, snapshot saved, and the Telegram bot — on its own asyncio thread — sent the photo. Fire-and-forget; the GUI never blocked."* |
| 7 | Settings → "Add Person" → Capture your name. | Module 5 | *"That just called `face_recognizer.save_known_face(frame, 'mariam')` — saved the JPEG and refreshed the in-memory encodings."* |
| 8 | After enabling identity in the detector (1-line edit), stand in ROI again. Your name in green. | Module 5 | *"Face recognition compared the 128-D encoding to the saved one, distance was below 0.5, so it's a match — authorised, not an intruder."* |
| 9 | From phone, send `/disarm` to the bot. Badge flips. | Module 7 | *"The bot received the command, validated my user ID against ALLOWED_TELEGRAM_IDS, and set `notifier.is_armed = False`. The event bus propagated the change to the dashboard badge."* |
| 10 | Open `logs/` folder. Show JPEGs, AVIs, events.jsonl. | Module 6 | *"Every alert was persisted: a JPEG via SnapshotStore, an AVI via OpenCVRecorder, and a JSON line via JSONLEventLog. Forensic-quality evidence trail."* |
| 11 | Run `pytest tests/unit -v`. | Module 3 | *"20 tests, no real anything, runs in 0.25 seconds. That's the value of the ports-and-adapters architecture — every adapter has a fake."* |

The whole demo is **one application run**. It takes ~3 minutes if you've practised. The technical depth comes from each member's narration.

---

<a name="13-final-checklist"></a>
## 13. Final checklist for every team member

Before presentation day, every member should be able to:

- [ ] **Recite the elevator pitch** for their module in one sentence without notes.
- [ ] **Open their module's files** without using the file explorer (memorise paths).
- [ ] **Run `pytest tests/unit -v`** and explain at least one test that exercises their module.
- [ ] **Quote one specific number** from the project (e.g. cooldown = 30s, FPS = 15-30, keypoints = 17, face encoding = 128-D, ROI = 4 corners, model = 6 MB, etc.).
- [ ] **Answer the "likely engineer question"** in their module section.
- [ ] **Speak for 5–6 minutes** on their module without slides if asked.
- [ ] **Hand off cleanly** to the next member: *"...and the result of my detector is consumed by the surveillance service, which is Mariam's part next."*
- [ ] **Know one alternative implementation** the team could have chosen, and why we didn't (e.g. *"we could have used MediaPipe instead of YOLO, but YOLO is faster on CPU."*).

### Master elevator-pitch table

| # | Member | Elevator pitch (memorise!) |
|---|---|---|
| 1 | Project Overview | *"I designed how the program starts and how the four Clean Architecture layers stay independent — that's why we can swap any piece without breaking the rest."* |
| 2 | Domain | *"I wrote the pure rules — what counts as a threat, what a Detection is — in plain Python with no AI library, so they can be unit-tested in milliseconds."* |
| 3 | Application | *"I wrote the heartbeat — one call to `process_once()` runs detection, decides the threat level, fires the alert, and publishes to the GUI."* |
| 4 | Detection | *"I used YOLOv8-pose to find people and three body keypoints — nose, two wrists — and used `cv2.pointPolygonTest` to decide if any of them crossed the restricted line."* |
| 5 | Face Recognition | *"I used dlib's 128-D face encodings to tell family from strangers, with a graceful fallback to a null recognizer when dlib isn't installed."* |
| 6 | Infrastructure I/O | *"I made the camera non-blocking with a 2-slot queue, recorded AVI clips with `cv2.VideoWriter`, and persisted every alert as JPEG + JSONL for forensic review."* |
| 7 | GUI + Telegram | *"I built the dashboard in CustomTkinter and the Telegram bot on a daemon asyncio thread, with a Tk bridge so cross-thread events always update widgets safely."* |

---

## 🎯 Final advice

- **Practise the live demo at least 3 times** as a full team before the presentation. The handoffs need to feel natural.
- **Don't memorise word-for-word** — memorise the *flow*. If you forget the exact words, the architecture itself will guide you.
- **The 4-layer onion diagram is your friend** — when in doubt, point at it.
- **If an engineer asks a question you don't know**, say: *"That's the part [Member X] worked on — they'll cover it in detail."* Teamwork wins points.

**Good luck, Team Falcons. 🦅**

*"Code as if the next person to read it is a beginner. Because someday, that person will be you."*
