"""Air Piano ki libraries install karta hai. Sirf aik dafa chalana hai.
Yeh piano ke code ko nahi chherta."""
import struct
import subprocess
import sys

PACKAGES = [
    "mediapipe==0.10.21",
    "numpy==1.26.4",
    "opencv-contrib-python==4.10.0.84",
    "pygame==2.6.1",
]
CHECK = ("import cv2, numpy, pygame, mediapipe as mp; mp.solutions.hands; "
         "print('cv2', cv2.__version__, '| numpy', numpy.__version__, "
         "'| mediapipe', mp.__version__)")

print("Python:", sys.version.split()[0], struct.calcsize("P") * 8, "bit")
print("Path:", sys.executable, flush=True)

if not ((3, 9) <= sys.version_info[:2] <= (3, 12)) or struct.calcsize("P") != 8:
    sys.exit("ERROR: Python 3.12 (64-bit) chahiye. Kuch install nahi kiya gaya.")

code = subprocess.call([sys.executable, "-m", "pip", "install", *PACKAGES])
if code:
    sys.exit("ERROR: install nahi hua. Upar wala message dekhein.")

if subprocess.call([sys.executable, "-c", CHECK]):
    sys.exit("ERROR: install hua lekin import nahi ho raha. Upar wala message dekhein.")
print("SAB THEEK HAI: ab piano.py chalayein.")
