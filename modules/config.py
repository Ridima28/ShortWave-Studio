"""Shared paths, constants and voice presets."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "assets" / "audio"
VISUAL_DIR = ROOT / "assets" / "visuals"
OUTPUT_DIR = ROOT / "outputs"
SAMPLES_DIR = ROOT / "samples"

for d in (AUDIO_DIR, VISUAL_DIR, OUTPUT_DIR, SAMPLES_DIR):
    d.mkdir(parents=True, exist_ok=True)

VIDEO_W, VIDEO_H = 1280, 720
FPS = 24
REQUEST_TIMEOUT = 60          # seconds per HTTP request
MAX_RETRIES = 3
IMAGE_COOLDOWN = 46           # seconds Pollinations needs between image requests

VOICES = {
    "Aria (US, Female)": "en-US-AriaNeural",
    "Guy (US, Male)": "en-US-GuyNeural",
    "Jenny (US, Female)": "en-US-JennyNeural",
    "Ryan (UK, Male)": "en-GB-RyanNeural",
    "Sonia (UK, Female)": "en-GB-SoniaNeural",
    "Neerja (India, Female)": "en-IN-NeerjaNeural",
    "Prabhat (India, Male)": "en-IN-PrabhatNeural",
}
