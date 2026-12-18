
"""Module 3: MoviePy video compiler.
Each scene's visual duration is matched to its narration duration.
"""

from pathlib import Path

from moviepy import (
    AudioFileClip,
    VideoFileClip,
    concatenate_videoclips,
    vfx,
)

from .config import FPS, OUTPUT_DIR, VIDEO_H, VIDEO_W

FADE = 0.3


class RenderError(Exception):
    pass


def _build_scene(video_path: str, audio: AudioFileClip):
    dur = audio.duration

    if dur <= 0:
        raise RenderError("Audio duration must be positive.")

    # Load actual generated MP4
    video = VideoFileClip(video_path)

    # Remove Magic Hour audio; use Edge-TTS narration instead
    video = video.without_audio()

    # Extend short videos by looping; trim videos that are too long
    if video.duration < dur:
        video = video.with_effects([
            vfx.Loop(duration=dur)
        ])
    else:
        video = video.subclipped(0, dur)

    # Normalize dimensions and frame rate
    video = video.resized((VIDEO_W, VIDEO_H))
    video = video.with_fps(FPS)

    # Apply subtle scene transitions
    fade = min(FADE, dur / 3)

    video = video.with_effects([
        vfx.FadeIn(fade),
        vfx.FadeOut(fade),
    ])

    # Attach Edge-TTS narration
    return video.with_audio(audio)


def compile_video(scene_assets: list[dict], run_id: str) -> str:
    """
    scene_assets:
    [
        {"video": path, "audio": path},
        {"video": path, "audio": path}
    ]
    """

    if not scene_assets:
        raise RenderError("No scenes to render.")

    videos = []
    audios = []
    final = None

    try:
        scenes = []

        for asset in scene_assets:
            video_path = asset["video"]
            audio_path = asset["audio"]

            if not Path(video_path).is_file():
                raise RenderError(f"Video missing: {video_path}")

            if not Path(audio_path).is_file():
                raise RenderError(f"Audio missing: {audio_path}")

            audio = AudioFileClip(audio_path)
            audios.append(audio)

            scene = _build_scene(video_path, audio)
            videos.append(scene)

            scenes.append(scene)

        # Join all scenes in order
        final = concatenate_videoclips(
            scenes,
            method="compose",
        )

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        out = OUTPUT_DIR / f"{run_id}.mp4"

        final.write_videofile(
            str(out),
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            preset="medium",
            threads=4,
            logger=None,
        )

        return str(out)

    except Exception as e:
        raise RenderError(
            f"Video rendering failed: {e}"
        ) from e

    finally:
        if final is not None:
            final.close()

        for video in videos:
            try:
                video.close()
            except Exception:
                pass

        for audio in audios:
            try:
                audio.close()
            except Exception:
                pass
