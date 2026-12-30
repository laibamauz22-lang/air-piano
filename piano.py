"""
AIR PIANO WITH SENSORS (FULLSCREEN)
-----------------------------------
Webcam = sensor. MediaPipe hand ko detect karta hai, aur jab fingertip
kisi virtual key ke andar aati hai to key neeche dab jati hai aur sound bajti hai.

Install (Python 3.12 venv):
    pip install -r requirements.txt

Run:
    python piano.py

Keys:  q ya ESC = quit   |   f = fullscreen on/off
"""

import ctypes
import time
import cv2
import mediapipe as mp
import numpy as np
import pygame

# ----------------------------------------------------------------------
# 1. SETTINGS
# ----------------------------------------------------------------------
WINDOW_NAME = "Air Piano with Sensors"
SAMPLE_RATE = 44100
NOTES = [
    ("C", 261.63),
    ("D", 293.66),
    ("E", 329.63),
    ("F", 349.23),
    ("G", 392.00),
    ("A", 440.00),
    ("B", 493.88),
    ("C", 523.25),
]
KEY_AREA_TOP = 0.55        # keys screen ke neeche 45% hisse mein hongi
COOLDOWN = 0.15            # ek key dobara 0.15 sec se pehle trigger nahi hogi
FINGERTIPS = [4, 8, 12, 16, 20]   # thumb, index, middle, ring, pinky tips
DETECT_WIDTH = 640         # hand detection chhoti image pe (fast), drawing full screen pe

# Colours (BGR format, OpenCV ka style)
WHITE = (255, 255, 255)
GREEN = (80, 220, 100)
BLACK = (30, 30, 30)


# ----------------------------------------------------------------------
# 2. SCREEN SIZE
# ----------------------------------------------------------------------
def get_screen_size():
    try:
        ctypes.windll.user32.SetProcessDPIAware()
        user32 = ctypes.windll.user32
        return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    except Exception:
        return 1280, 720


def fit_cover(frame, target_w, target_h):
    """Frame ko screen ke size pe laata hai (aspect ratio bigade bagair, center crop)."""
    h, w = frame.shape[:2]
    scale = max(target_w / w, target_h / h)
    new_w, new_h = int(w * scale) + 1, int(h * scale) + 1
    resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    x0 = (new_w - target_w) // 2
    y0 = (new_h - target_h) // 2
    return resized[y0:y0 + target_h, x0:x0 + target_w]


def set_fullscreen(on):
    mode = cv2.WINDOW_FULLSCREEN if on else cv2.WINDOW_NORMAL
    cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_FULLSCREEN, mode)


# ----------------------------------------------------------------------
# 3. SOUND: numpy se piano jaisi tone khud bana lete hain (koi file nahi chahiye)
# ----------------------------------------------------------------------
def make_tone(freq, duration=0.9):
    n = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    # Fundamental + harmonics = piano jaisi awaaz
    wave = (np.sin(2 * np.pi * freq * t)
            + 0.4 * np.sin(2 * np.pi * 2 * freq * t)
            + 0.2 * np.sin(2 * np.pi * 3 * freq * t))
    # Envelope: chhota attack + dheere dheere khatam
    envelope = np.exp(-3.0 * t)
    attack = np.minimum(t / 0.01, 1.0)
    wave = wave * envelope * attack
    wave = wave / np.max(np.abs(wave)) * 0.6
    samples = (wave * 32767).astype(np.int16)
    stereo = np.ascontiguousarray(np.column_stack((samples, samples)))
    return pygame.sndarray.make_sound(stereo)


def load_sounds():
    return [make_tone(freq) for _, freq in NOTES]


# ----------------------------------------------------------------------
# 4. KEYS DRAW KARNA
# ----------------------------------------------------------------------
def key_rects(width, height):
    """Har key ka (x1, y1, x2, y2) nikalta hai."""
    top = int(height * KEY_AREA_TOP)
    key_w = width // len(NOTES)
    rects = []
    for i in range(len(NOTES)):
        x1 = i * key_w
        x2 = width if i == len(NOTES) - 1 else x1 + key_w
        rects.append((x1, top, x2, height))
    return rects


def draw_keys(frame, rects, pressed):
    h = frame.shape[0]
    shift = max(12, h // 60)                    # dabi hui key ka neeche shift
    font_scale = max(1.0, h / 540)
    thick = max(2, h // 400)

    overlay = frame.copy()
    for i, (x1, y1, x2, y2) in enumerate(rects):
        if i in pressed:
            cv2.rectangle(overlay, (x1, y1 + shift), (x2, y2), GREEN, -1)
        else:
            cv2.rectangle(overlay, (x1, y1), (x2, y2), WHITE, -1)
    # Halka transparent taake camera bhi nazar aaye
    frame = cv2.addWeighted(overlay, 0.55, frame, 0.45, 0)

    for i, (x1, y1, x2, y2) in enumerate(rects):
        offset = shift if i in pressed else 0
        cv2.rectangle(frame, (x1, y1 + offset), (x2, y2), BLACK, thick)
        label = NOTES[i][0]
        (tw, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thick)
        cv2.putText(frame, label, (x1 + (x2 - x1 - tw) // 2, y2 - int(h * 0.05)),
                    cv2.FONT_HERSHEY_SIMPLEX, font_scale, BLACK, thick, cv2.LINE_AA)
    return frame


# ----------------------------------------------------------------------
# 5. MAIN PROGRAM
# ----------------------------------------------------------------------
def main():
    pygame.mixer.pre_init(SAMPLE_RATE, -16, 2, 512)
    pygame.mixer.init()
    pygame.mixer.set_num_channels(16)
    sounds = load_sounds()

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Camera open nahi hua. Check karo ke koi aur app camera use to nahi kar rahi.")
        return
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    screen_w, screen_h = get_screen_size()

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    fullscreen = True
    set_fullscreen(True)

    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils
    hands = mp_hands.Hands(
        max_num_hands=2,
        model_complexity=0,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.6,
    )

    previously_pressed = set()
    last_played = [0.0] * len(NOTES)

    print("Air Piano chal raha hai. 'q' ya ESC = band, 'f' = fullscreen on/off.")

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Camera se frame nahi mila.")
            break

        frame = cv2.flip(frame, 1)                       # mirror: left-right natural lage
        frame = fit_cover(frame, screen_w, screen_h)     # poori screen bhar do
        h, w = frame.shape[:2]
        rects = key_rects(w, h)

        # Detection chhoti image pe (fast). Landmarks normalized hote hain,
        # isliye full-size frame pe seedha kaam karte hain.
        small_h = int(DETECT_WIDTH * h / w)
        small = cv2.resize(frame, (DETECT_WIDTH, small_h))
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)

        pressed = set()
        if result.multi_hand_landmarks:
            for hand in result.multi_hand_landmarks:
                mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
                for tip_id in FINGERTIPS:
                    lm = hand.landmark[tip_id]
                    px, py = int(lm.x * w), int(lm.y * h)
                    cv2.circle(frame, (px, py), max(8, h // 90), (0, 0, 255), -1)
                    for i, (x1, y1, x2, y2) in enumerate(rects):
                        if x1 <= px < x2 and y1 <= py <= y2:
                            pressed.add(i)

        # Sirf nayi dabi hui keys pe sound bajao (baar baar repeat na ho)
        now = time.time()
        for i in pressed - previously_pressed:
            if now - last_played[i] >= COOLDOWN:
                sounds[i].play()
                last_played[i] = now
        previously_pressed = pressed

        frame = draw_keys(frame, rects, pressed)
        cv2.putText(frame, "Air Piano with Sensors  |  q = quit  |  f = fullscreen",
                    (20, 45), cv2.FONT_HERSHEY_SIMPLEX, max(0.8, h / 900),
                    (0, 255, 255), 2, cv2.LINE_AA)
        cv2.imshow(WINDOW_NAME, frame)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        if key == ord("f"):
            fullscreen = not fullscreen
            set_fullscreen(fullscreen)

    hands.close()
    cap.release()
    cv2.destroyAllWindows()
    pygame.mixer.quit()


if __name__ == "__main__":
    main()