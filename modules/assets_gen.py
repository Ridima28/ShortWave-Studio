"""Module 2: Audio (edge-tts) and visual (Pollinations.ai) asset generation."""
import asyncio
import base64
import os
import time
import urllib.parse
import uuid

import edge_tts
import requests
from dotenv import load_dotenv
from PIL import Image

from .config import AUDIO_DIR, IMAGE_COOLDOWN, MAX_RETRIES, REQUEST_TIMEOUT, VIDEO_H, VIDEO_W, VISUAL_DIR


load_dotenv()

# Cloudflare Workers AI fallback. Check the model is still on the free plan: https://developers.cloudflare.com/workers-ai/models/
CF_IMAGE_MODEL = "@cf/black-forest-labs/flux-1-schnell"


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


# ---------- Visuals: Pollinations.ai first, Cloudflare Workers AI as fallback ----------
_last_call = 0.0              # when the previous Pollinations request finished
_skip_pollinations_until = 0.0  # after a failure, go straight to Cloudflare for a while


def _cooldown(on_wait=None):
    """Block until IMAGE_COOLDOWN seconds have passed since the previous Pollinations request.
    The first call does not wait. on_wait(seconds_left) is called every second."""
    if _last_call:
        while True:
            remaining = IMAGE_COOLDOWN - (time.time() - _last_call)
            if remaining <= 0:
                break
            if on_wait:
                on_wait(int(remaining) + 1)
            time.sleep(min(1.0, remaining))


def _pollinations(prompt: str, seed: int, path) -> None:
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt)
        + f"?width={VIDEO_W}&height={VIDEO_H}&seed={seed}&nologo=true&model=flux"
    )
    # If no image arrives within IMAGE_COOLDOWN (46s), give up and let the caller fall back.
    r = requests.get(url, timeout=IMAGE_COOLDOWN)
    r.raise_for_status()
    if "image" not in r.headers.get("Content-Type", ""):
        raise AssetError("response was not an image")
    path.write_bytes(r.content)


def _cloudflare(prompt: str, path) -> None:
    account = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    token = os.getenv("CLOUDFLARE_API_TOKEN")
    if not account or not token:
        raise AssetError("CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN missing in .env")
    r = requests.post(
        f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{CF_IMAGE_MODEL}",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": prompt, "steps": 4},
        timeout=REQUEST_TIMEOUT,
    )
    r.raise_for_status()
    if "image" in r.headers.get("Content-Type", ""):      # some models return raw image bytes
        path.write_bytes(r.content)
        return
    data = r.json()                                        # FLUX returns {"result": {"image": "<base64>"}}
    b64 = (data.get("result") or {}).get("image")
    if not b64:
        raise AssetError(f"Cloudflare returned no image: {data.get('errors')}")
    path.write_bytes(base64.b64decode(b64))


def _validate(path) -> None:
    with Image.open(path) as im:
        im.verify()
    _normalize(path)


def generate_visual(prompt: str, run_id: str, scene_number: int, seed: int | None = None,
                    on_wait=None, on_fallback=None) -> str:
    """Pollinations first (one attempt, 46s timeout). Any failure -> Cloudflare Workers AI."""
    global _last_call, _skip_pollinations_until
    path = VISUAL_DIR / f"{run_id}_scene{scene_number}.jpg"
    seed = seed if seed is not None else uuid.uuid4().int % 1_000_000

    poll_err = "skipped (recent failure)"
    if time.time() >= _skip_pollinations_until:
        _cooldown(on_wait)
        try:
            _pollinations(prompt, seed, path)
            _last_call = time.time()
            _validate(path)
            return str(path)
        except Exception as e:
            _last_call = time.time()
            _skip_pollinations_until = time.time() + 120   # don't waste 46s per scene while it is down
            poll_err = str(e)

    if on_fallback:
        on_fallback(poll_err)
    try:
        _cloudflare(prompt, path)
        _validate(path)
        return str(path)
    except Exception as e:
        raise AssetError(
            f"Image failed for scene {scene_number}. Pollinations: {poll_err} | Cloudflare: {e}"
        )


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