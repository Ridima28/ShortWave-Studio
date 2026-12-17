# ShortWave Studio: AI Text-to-Video Generator

Text-to-video generator: enter a topic, review and edit the AI-written script, and get a narrated 15-30 second MP4.

**Pipeline:** Gemini (script as structured JSON) → Pollinations.ai (scene images, Cloudflare Workers AI as fallback) → edge-tts (neural voiceover) → MoviePy + FFmpeg (1280x720, 24 FPS, H.264/AAC MP4)

## Features
- Single-page dark Streamlit studio (custom CSS): topic input with live character counter, one-click example topics, scene selector (3 / 4 / 5) with runtime estimate, narrator voice dropdown
- **Script review step:** every scene shows its narration and visual prompt, editable before anything is generated
- **Ready button:** generates voiceover and visuals from your final text, then renders the MP4 (click it as is if you don't want to edit)
- Step progress: Generating Script → Generating Visuals & Voiceover → Rendering MP4, with a live countdown during the Pollinations wait
- Each scene's duration equals its exact audio duration, with fade transitions and a slow zoom
- Scene image previews, HTML5 video player, Download MP4 button
- **Sample Gallery:** cards (thumbnail, category badge, duration, topic, scene count, narrator) with click-to-play videos. The section stays hidden until you save your first video; save results into slot 1-3 from the "Add to Sample Gallery" panel
- **New video** button resets everything for a fresh topic
- Smart reuse: on re-runs, unchanged scenes keep their existing image and audio
- API keys live only in the backend `.env`

## Setup
1. Install Python 3.10+ and **FFmpeg** (`ffmpeg -version` must work).
2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Create your `.env`:
   ```bash
   cp .env.example .env            # Windows: copy .env.example .env
   ```
   | Variable | Required | Where to get it |
   |---|---|---|
   | `GEMINI_API_KEY` | Yes | Free key at https://aistudio.google.com |
   | `CLOUDFLARE_ACCOUNT_ID` | For image fallback | Cloudflare dashboard |
   | `CLOUDFLARE_API_TOKEN` | For image fallback | Cloudflare API token with the **Workers AI** permission |
4. Run:
   ```bash
   streamlit run app.py
   ```

## Usage
1. Enter a topic, choose the number of scenes and a voice, then click **Generate Script**.
2. Review the script. Edit any narration or visual prompt, or leave it unchanged.
3. Click **Ready**. Voiceovers are generated first, then the scene images, then the MP4 is rendered.
4. Preview the video and download it, or open **Add to Sample Gallery**, set a title and category badge, pick slot 1-3 and save.
5. Click **New video** to start over.

## How images are generated
1. **Pollinations.ai** (free, no key) is tried first. The app waits **46 seconds** between Pollinations requests to avoid rate limits (the first image does not wait), and a request that takes longer than 46s is abandoned.
2. If Pollinations fails (HTTP error such as 503, timeout, or invalid image), that scene falls back to **Cloudflare Workers AI** (FLUX schnell).
3. After a Pollinations failure, Pollinations is skipped for 2 minutes and remaining scenes go straight to Cloudflare.

A 4-scene video usually takes about 2.5-3 minutes when Pollinations is working. Cloudflare's FLUX output is square, so it is center-cropped to 16:9; keep the main subject in the middle of your visual prompts.

## Project structure
```
app.py                      Streamlit UI and workflow
modules/script_gen.py       Gemini storyboard (JSON schema); model set by MODEL
modules/assets_gen.py       edge-tts audio, Pollinations + Cloudflare images
modules/video_compiler.py   MoviePy assembly and MP4 export
modules/config.py           paths, resolution, FPS, voices, IMAGE_COOLDOWN
modules/ui.py               CSS theme, header/hero, stepper, Sample Gallery
.streamlit/config.toml      dark theme + static file serving
static/samples/             3 showcase videos, posters and meta.json (served at /app/static/samples)
```

## Configuration
- Gemini model: `MODEL` in `modules/script_gen.py` (currently `gemini-3.5-flash-lite`).
- Pollinations wait: `IMAGE_COOLDOWN` in `modules/config.py` (46 s).
- Cloudflare model: `CF_IMAGE_MODEL` in `modules/assets_gen.py`. Check that it is still on Cloudflare's free plan.
- Voices: `VOICES` in `modules/config.py` (label shown in the UI → edge-tts voice name).
- Colors and layout: `CSS` in `modules/ui.py` (accent color `--amber`).

## Troubleshooting
- **`503 Service Unavailable` from Pollinations:** the service is overloaded; the app falls back to Cloudflare automatically. If you see the error, check the Cloudflare keys in `.env`.
- **`GEMINI_API_KEY missing`:** `.env` must be in the project root, next to `app.py`.
- **Gemini 404 "model no longer available":** change `MODEL` in `modules/script_gen.py` to the model named in the error.
- **FFmpeg not found:** install FFmpeg and make sure `ffmpeg -version` works in the same terminal.
- Keep narration to about 15-20 words per scene to land in the 15-30 s range.

## Sample videos
Three original videos (15-30 s) are in `static/samples/`. Topics: 
1) Explain Photosynthesis
2) How James Web telescope sees infrared? 
3) A journey to Orion Nebula 

## Notes
- **Image generation costs and limits:** Pollinations.ai is free to use and is the primary image generator. Cloudflare Workers AI (FLUX schnell), used only as a fallback when Pollinations fails, has a limited free allowance of **10,000 neurons per day**. Once the daily allowance is exhausted, Cloudflare image generation may stop working until the quota resets or a higher allowance is available.