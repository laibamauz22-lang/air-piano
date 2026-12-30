# Air Piano 🎹

Play a piano in the air using only your webcam. The app tracks your hands, and when a fingertip moves onto an on-screen key, the key goes down and its note plays.

## Features

- Tracks up to two hands and all ten fingertips
- Eight keys, from C to the next C
- Piano-like sounds generated in code, with no audio files needed
- Fullscreen view with see-through keys over the camera picture

## Requirements

- Python 3.9 to 3.12 (64-bit)
- A webcam
- Made for Windows

## Install and run

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python piano.py
```

You can also run `python install_libraries.py`, which checks your Python version and installs the same libraries.

## Controls

| Key | Action |
| --- | --- |
| `q` or `Esc` | Quit |
| `f` | Turn fullscreen on or off |

Hold your hands up to the camera and move a fingertip into the keys at the bottom of the screen. To repeat a note, move all fingertips off the key and back on.

## How it works

1. OpenCV reads and mirrors the webcam picture.
2. MediaPipe finds the hands and the position of each fingertip.
3. The app checks which keys the fingertips are on.
4. Pygame plays the notes, which are generated with NumPy.

## Privacy

The app's code does not save or upload the camera picture. Frames are processed on your computer.
