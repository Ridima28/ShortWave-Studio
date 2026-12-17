"""Module 2: Audio (edge-tts) and visual (Pollinations.ai) asset generation."""
import asyncio
import time
import urllib.parse
import uuid

import edge_tts
import requests
from PIL import Image

from .config import AUDIO_DIR, IMAGE_COOLDOWN, MAX_RETRIES, REQUEST_TIMEOUT, VIDEO_H, VIDEO_W, VISUAL_DIR


class AssetError(Exception):
    pass


# ---------- Audio ----------
async def _tts(text: str, voice: str, path: str):
    await edge_tts.Communicate(text, voice).save(path)


def generate_audio(text: str, voice: str, run_id: str, scene_number: int) -> str:
    path = AUDIO_DIR / f"{run_id}_scene{scene_number}.mp3"
    last_err = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            # asyncio.run is safe here: Streamlit runs scripts in a worker thread
            asyncio.run(asyncio.wait_for(_tts(text, voice, str(path)), timeout=REQUEST_TIMEOUT))
            if path.exists() and path.stat().st_size > 0:
                return str(path)
            raise AssetError("empty audio file")
        except Exception as e:
            last_err = e
            time.sleep(1.5 * attempt)
    raise AssetError(f"Voiceover failed for scene {scene_number}: {last_err}")


# ---------- Visuals (Pollinations.ai, free, zero-key) ----------
_last_call = 0.0  # time the previous Pollinations request finished


def _cooldown(on_wait=None):
    """Block until IMAGE_COOLDOWN seconds have passed since the previous image request.
    The first call of a session does not wait. on_wait(seconds_left) is called every second."""
    if _last_call:
        while True:
            remaining = IMAGE_COOLDOWN - (time.time() - _last_call)
            if remaining <= 0:
                break
            if on_wait:
                on_wait(int(remaining) + 1)
            time.sleep(min(1.0, remaining))


def generate_visual(prompt: str, run_id: str, scene_number: int, seed: int | None = None, on_wait=None) -> str:
    global _last_call
    path = VISUAL_DIR / f"{run_id}_scene{scene_number}.jpg"
    seed = seed if seed is not None else uuid.uuid4().int % 1_000_000
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt)
        + f"?width={VIDEO_W}&height={VIDEO_H}&seed={seed}&nologo=true&model=flux"
    )
    last_err = None
    for attempt in range(1, MAX_RETRIES + 1):
        _cooldown(on_wait)  # also applies before retries, so a failure never triggers rate-limit spam
        try:
            r = requests.get(url, timeout=REQUEST_TIMEOUT * 2)
            _last_call = time.time()
            r.raise_for_status()
            if "image" not in r.headers.get("Content-Type", ""):
                raise AssetError("response was not an image")
            path.write_bytes(r.content)
            with Image.open(path) as im:       # validate the download
                im.verify()
            _normalize(path)
            return str(path)
        except Exception as e:
            _last_call = time.time()
            last_err = e
    raise AssetError(f"Image failed for scene {scene_number}: {last_err}")


def _normalize(path):
    """Force exactly 1280x720 RGB JPEG (center-crop) so MoviePy never sees mixed sizes."""
    with Image.open(path) as im:
        im = im.convert("RGB")
        target = VIDEO_W / VIDEO_H
        w, h = im.size
        if w / h > target:
            nw = int(h * target)
            im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else:
            nh = int(w / target)
            im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        im = im.resize((VIDEO_W, VIDEO_H), Image.LANCZOS)
        im.save(path, "JPEG", quality=92)
