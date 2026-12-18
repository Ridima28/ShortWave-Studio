
"""Pipeline: Gemini -> Magic Hour -> Edge-TTS -> MoviePy."""

from .script_gen import generate_storyboard
from .assets_gen import generate_visual, generate_audio
from .video_compiler import compile_video


def create_video(
    topic: str,
    run_id: str,
    num_scenes: int = 3,
    voice: str = "en-US-GuyNeural",
) -> str:

    # STEP 1: Generate structured scene JSON
    scenes = generate_storyboard(
        topic=topic,
        num_scenes=num_scenes,
    )

    scene_assets = []

    # STEP 2: Generate videos and narration for each scene
    for scene in scenes:

        number = scene["scene_number"]

        video_path = generate_visual(
            prompt=scene["visual_prompt"],
            run_id=run_id,
            scene_number=number,
        )

        audio_path = generate_audio(
            text=scene["narration"],
            voice=voice,
            run_id=run_id,
            scene_number=number,
        )

        scene_assets.append({
            "video": video_path,
            "audio": audio_path,
        })

    # STEP 3: Compile final MP4
    final_video = compile_video(
        scene_assets=scene_assets,
        run_id=run_id,
    )

    return final_video
