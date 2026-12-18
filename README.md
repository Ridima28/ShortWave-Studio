# ShortWave Studio 🎬

An AI-powered text-to-video generator built with Python and Streamlit. Enter a topic, edit the AI-generated script, choose a narrator, and generate a narrated MP4 video.

**Pipeline:** Gemini → Magic Hour → Edge-TTS → MoviePy + FFmpeg

## Features

- AI storyboard generation using Gemini.
- Editable scene narration and visual prompts.
- AI video generation using Magic Hour.
- Neural voiceovers using Edge-TTS.
- Automatic video assembly with MoviePy.
- Scene duration synchronized with narration.
- 1280×720, 24 FPS MP4 output.
- Video preview and download.
- Sample Gallery with three save slots.
- Smart reuse of unchanged scene assets.
- Secure API key storage using `.env`.

## Requirements

- Python 3.10+
- FFmpeg
- Gemini API key
- Magic Hour API key

## Installation

**1. Create and activate a virtual environment**

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

**2. Install dependencies**

```bash
pip install -r requirements.txt
```

**3. Configure API keys**

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
MAGICHOUR_API_KEY=your_magic_hour_api_key
```

Get your keys:
- Gemini: https://aistudio.google.com/
- Magic Hour: https://magichour.ai/

**4. Run the application**

```bash
streamlit run app.py
```

## How It Works

1. Enter a topic and select 3, 4, or 5 scenes.
2. Gemini generates a structured storyboard.
3. Review and edit narration and visual prompts.
4. Click **Ready** to generate assets.
5. Edge-TTS creates scene voiceovers.
6. Magic Hour generates scene video clips.
7. MoviePy combines clips and narration into the final MP4.
8. Preview, download, or save your video to the Sample Gallery.

## Project Structure

```text
ShortWave-Studio/
├── app.py
├── requirements.txt
├── .env
├── modules/
│   ├── script_gen.py
│   ├── assets_gen.py
│   ├── video_compiler.py
│   ├── config.py
│   └── ui.py
├── assets/
│   ├── audio/
│   └── visuals/
├── outputs/
├── static/samples/
└── .streamlit/config.toml
```

## Configuration

- **Gemini model:** `modules/script_gen.py`
- **Magic Hour model:** `modules/assets_gen.py` (`ltx-2.5`)
- **Video resolution and FPS:** `modules/config.py`
- **Narrator voices:** `modules/config.py`
- **UI styling:** `modules/ui.py`

## Output Settings

- Resolution: 1280 × 720
- Aspect ratio: 16:9
- Frame rate: 24 FPS
- Video codec: H.264
- Audio codec: AAC

Magic Hour currently generates 3-second clips at 480p. MoviePy resizes and loops clips when needed to match narration duration.

## Troubleshooting

- **Gemini errors:** Check `GEMINI_API_KEY` and model availability.
- **Magic Hour errors:** Verify `MAGICHOUR_API_KEY` and API usage limits.
- **FFmpeg errors:** Ensure `ffmpeg -version` works in your terminal.
- **MoviePy errors:** Install a compatible MoviePy v2 version.

**Note:** Video generation time depends on the number of scenes and Magic Hour API processing time. Keep your `.env` file private.