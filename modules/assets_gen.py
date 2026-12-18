"""Module 2: Audio (edge-tts) and visual (Magic Hour API) asset generation."""
import asyncio
import os
import shutil
import time

import edge_tts
from dotenv import load_dotenv
from magic_hour import Client

from .config import AUDIO_DIR, MAX_RETRIES, REQUEST_TIMEOUT, VIDEO_H, VIDEO_W, VISUAL_DIR

load_dotenv()

MAGICHOUR_MODEL = "default"
MAGICHOUR_ATTEMPTS = 2        # each attempt that reaches the API can cost credits, so keep this low
MAGICHOUR_MAX_WAIT = 240      # seconds to wait for one image before giving up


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




# ---------- Visuals (Magic Hour Video) ----------

MAGICHOUR_MODEL = "ltx-2.5"
MAGICHOUR_ATTEMPTS = 2
MAGICHOUR_MAX_WAIT = 240


def generate_visual(prompt: str, run_id: str, scene_number: int) -> str:
    api_key = os.getenv("MAGIC_HOUR_API_KEY")

    if not api_key:
        raise AssetError("MAGIC_HOUR_API_KEY missing.")

    path = VISUAL_DIR / f"{run_id}_scene{scene_number}.mp4"
    VISUAL_DIR.mkdir(parents=True, exist_ok=True)

    client = Client(token=api_key)
    last_err = None

    for attempt in range(1, MAGICHOUR_ATTEMPTS + 1):
        try:
            # Submit individual scene to Magic Hour
            response = client.v1.text_to_video.create(
                end_seconds=3.0,
                style={"prompt": prompt},
                aspect_ratio="16:9",
                audio=True,
                model=MAGICHOUR_MODEL,
                name=f"{run_id}_scene{scene_number}",
                resolution="480p",
            )

            project_id = response.id

            if not project_id:
                raise AssetError("Magic Hour returned no project ID.")

            # Wait for generation and download
            result = client.v1.video_projects.check_result(
                id=project_id,
                wait_for_completion=True,
                download_outputs=True,
                download_directory=str(VISUAL_DIR),
            )

            files = getattr(result, "downloaded_paths", None) or []

            if not files:
                raise AssetError(
                    f"No video downloaded. Status: {result.status}"
                )

            shutil.copy2(files[0], path)

            if not path.exists() or path.stat().st_size == 0:
                raise AssetError("Downloaded video is empty.")

            return str(path)

        except Exception as e:
            last_err = e

            if attempt < MAGICHOUR_ATTEMPTS:
                time.sleep(2 * attempt)

    raise AssetError(
        f"Magic Hour failed for scene {scene_number}: {last_err}"
    )


# ---------- Multiple Scene Generation ----------

def generate_all_visuals(
    scenes: list,
    run_id: str,
) -> list:

    video_paths = []

    for scene in scenes:
        scene_number = scene["scene_number"]
        prompt = scene["visual_prompt"]

        video_path = generate_visual(
            prompt=prompt,
            run_id=run_id,
            scene_number=scene_number,
        )

        video_paths.append(video_path)

    return video_paths
