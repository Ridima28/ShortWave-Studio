# 🎬 AI Short-Video Studio

Text-to-video generator: enter a topic and get a narrated 15-30 second MP4.

**Pipeline:** Gemini Flash-Lite (storyboard JSON) → Pollinations.ai (scene images) → edge-tts (neural voiceover) → MoviePy + FFmpeg (1280x720, 24 FPS, H.264/AAC MP4)

## Features
- Single-page Streamlit studio: topic, scene count (3-5), narrator voice
- Storyboard cards: scene number, narration, visual prompt, image preview
- **Edit narration/visual prompt before rendering**; regenerate any scene's image
- Step progress: Generating Script → Generating Visuals & Voiceover → Rendering MP4
- Each scene's duration is set to its exact audio duration, with fade transitions and a slow zoom
- HTML5 video player, Download MP4 button, Sample Gallery
- API keys live only in the backend `.env`

## Setup
1. Install Python 3.10+ and **FFmpeg** (`ffmpeg -version` must work).
2. Clone and create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Get a free Gemini key at https://aistudio.google.com and then:
   ```bash
   cp .env.example .env            # put your GEMINI_API_KEY inside
   ```
4. Run:
   ```bash
   streamlit run app.py
   ```

## Usage
1. Enter a topic, pick scenes and voice → **Generate Script**.
2. Review the script per scene. Edit narration/visual prompts, or leave as is.
3. Click **Ready**: visuals (Pollinations) and voiceover are generated from your final text, then the MP4 is rendered. Unchanged scenes are reused on re-runs.
4. Preview, download, or save to the gallery.

## Project structure
```
app.py                      Streamlit UI
modules/script_gen.py       Gemini storyboard (structured JSON schema)
modules/assets_gen.py       edge-tts audio + Pollinations images (retries, timeouts)
modules/video_compiler.py   MoviePy assembly and MP4 export
modules/config.py           paths, resolution, FPS, voice presets
samples/                    3 showcase videos (shown in the gallery)
```

## Sample videos
Three original videos are in `samples/` (topics: _add yours here_).

## Notes
- Pollinations is free but rate-limited: the app waits 46 s between image requests (`IMAGE_COOLDOWN` in `modules/config.py`), so a 4-scene video takes roughly 2.5-3 minutes. Unchanged scenes are reused on re-runs.
- Keep narration to ~15-20 words per scene to land in the 15-30 s range.
- `.env`, `assets/` and `outputs/` are git-ignored.
