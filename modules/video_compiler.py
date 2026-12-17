"""Module 3: MoviePy compiler. Each image's duration == its audio duration."""
from moviepy import AudioFileClip, CompositeVideoClip, ImageClip, concatenate_videoclips, vfx

from .config import FPS, OUTPUT_DIR, VIDEO_H, VIDEO_W

FADE = 0.3  # seconds, fade in/out transition between scenes


class RenderError(Exception):
    pass


def _build_scene(image_path: str, audio: AudioFileClip):
    dur = audio.duration  # exact audio length drives visual length
    base = ImageClip(image_path).with_duration(dur).resized((VIDEO_W, VIDEO_H))
    # Subtle Ken Burns zoom, composited on a fixed canvas so the frame size never changes
    zoomed = base.with_effects([vfx.Resize(lambda t: 1 + 0.06 * (t / dur))]).with_position("center")
    scene = CompositeVideoClip([zoomed], size=(VIDEO_W, VIDEO_H)).with_duration(dur)
    fade = min(FADE, dur / 3)
    scene = scene.with_effects([vfx.FadeIn(fade), vfx.FadeOut(fade)])
    return scene.with_audio(audio)


def compile_video(scene_assets: list[dict], run_id: str) -> str:
    """scene_assets: [{'image': path, 'audio': path}, ...] in scene order."""
    if not scene_assets:
        raise RenderError("No scenes to render.")

    audios, final = [], None
    try:
        scenes = []
        for a in scene_assets:
            audio = AudioFileClip(a["audio"])
            audios.append(audio)
            scenes.append(_build_scene(a["image"], audio))

        final = concatenate_videoclips(scenes, method="compose")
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
        raise RenderError(f"Video rendering failed: {e}")
    finally:
        if final is not None:
            try:
                final.close()
            except Exception:
                pass
        for au in audios:
            try:
                au.close()
            except Exception:
                pass
