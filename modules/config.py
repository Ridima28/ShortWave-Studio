"""Shared paths, constants and voice presets."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "assets" / "audio"
VISUAL_DIR = ROOT / "assets" / "visuals"
OUTPUT_DIR = ROOT / "outputs"
SAMPLES_DIR = ROOT / "static" / "samples"   # served by Streamlit at /app/static/samples

for d in (AUDIO_DIR, VISUAL_DIR, OUTPUT_DIR, SAMPLES_DIR):
    d.mkdir(parents=True, exist_ok=True)

VIDEO_W, VIDEO_H = 1280, 720
FPS = 24
REQUEST_TIMEOUT = 60          # seconds per HTTP request
MAX_RETRIES = 3
IMAGE_COOLDOWN = 46           # seconds Pollinations needs between image requests

VOICES = {
    "Andrew · Warm Narrator": "en-US-AndrewNeural",
    "Aria · Bright Documentary": "en-US-AriaNeural",
    "Jenny · Calm Explainer": "en-US-JennyNeural",
    "Guy · Deep Storyteller": "en-US-GuyNeural",
    "Ryan · British Trailer": "en-GB-RyanNeural",
    "Sonia · British Classic": "en-GB-SoniaNeural",
    "Neerja · Indian English": "en-IN-NeerjaNeural",
    "Prabhat · Indian English": "en-IN-PrabhatNeural",
}