"""Module 1: Gemini storyboard generator (structured JSON)."""
import json
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

MODEL = "gemini-3.5-flash-lite"

SCENE_SCHEMA = {
    "type": "ARRAY",
    "items": {
        "type": "OBJECT",
        "properties": {
            "scene_number": {"type": "INTEGER"},
            "narration": {"type": "STRING"},
            "visual_prompt": {"type": "STRING"},
        },
        "required": ["scene_number", "narration", "visual_prompt"],
    },
}


class StoryboardError(Exception):
    pass


def generate_storyboard(topic: str, num_scenes: int) -> list[dict]:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise StoryboardError("GEMINI_API_KEY missing. Add it to your backend .env file.")
    if not topic.strip():
        raise StoryboardError("Topic is empty.")

    # 15-30s total video -> ~6s narration per scene (~15 words).
    words_per_scene = 15 if num_scenes >= 4 else 20
    prompt = f"""You are a short-form video scriptwriter.
Create a storyboard for a narrated short video about: "{topic}".

Rules:
- Exactly {num_scenes} scenes, scene_number from 1 to {num_scenes}.
- narration: engaging spoken text, about {words_per_scene} words (max {words_per_scene + 5}), plain sentences, no emojis, no stage directions. Total video must be 15-30 seconds.
- visual_prompt: a detailed text-to-video prompt describing
  the subject, environment, camera movement, subject movement,
  lighting, atmosphere and cinematic style.
  Describe an actual moving scene, not a static photograph.
  Maintain visual continuity between adjacent scenes.
- Scene 1 is a hook, the last scene a strong closer."""

    client = genai.Client(api_key=api_key)
    try:
        resp = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=SCENE_SCHEMA,
                temperature=0.9,
            ),
        )
        scenes = json.loads(resp.text)
    except json.JSONDecodeError as e:
        raise StoryboardError(f"Gemini returned invalid JSON: {e}")
    except Exception as e:
        raise StoryboardError(f"Gemini API error: {e}")

    if not isinstance(scenes, list) or not scenes:
        raise StoryboardError("Gemini returned an empty storyboard.")

    scenes = scenes[:num_scenes]
    for i, s in enumerate(scenes, start=1):
        s["scene_number"] = i  # enforce sequential numbering
        s["narration"] = str(s.get("narration", "")).strip()
        s["visual_prompt"] = str(s.get("visual_prompt", "")).strip()
        if not s["narration"] or not s["visual_prompt"]:
            raise StoryboardError(f"Scene {i} is missing narration or visual prompt.")
    return scenes
