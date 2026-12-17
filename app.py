"""AI Short-Video Generator: script -> (optional edit) -> Ready -> visuals + voiceover -> MP4."""
import shutil
import uuid
from pathlib import Path

import streamlit as st

from modules.assets_gen import AssetError, generate_audio, generate_visual
from modules.config import SAMPLES_DIR, VOICES
from modules.script_gen import StoryboardError, generate_storyboard
from modules.video_compiler import RenderError, compile_video

st.set_page_config(page_title="AI Short-Video Studio", page_icon="🎬", layout="wide")

STEPS = ["Generating Script", "Generating Visuals & Voiceover", "Rendering MP4"]

defaults = {"scenes": None, "run_id": None, "video": None, "step": -1, "waiting": False,
            "images": {}, "audio": {}}  # caches: images[n]=(prompt, path), audio[n]=(text, voice, path)
for k, v in defaults.items():
    st.session_state.setdefault(k, v)


def new_video():
    """Reset everything so the user can start a fresh video (runs as a button callback)."""
    st.session_state.update(scenes=None, run_id=None, video=None, step=-1, waiting=False,
                            images={}, audio={}, topic="")


def render_progress(slot, active: int, failed: bool = False, waiting: bool = False):
    """active: running step index; 3 = all done; -1 = idle. waiting=True shows 'waiting for you'."""
    cols = slot.columns(len(STEPS))
    for i, (col, name) in enumerate(zip(cols, STEPS)):
        if active == -1 or i > active:
            icon, note = "⚪", "waiting"
        elif i < active:
            icon, note = "✅", "done"
        elif failed:
            icon, note = "❌", "failed"
        elif waiting:
            icon, note = "📝", "review script, then click Ready"
        else:
            icon, note = "⏳", "in progress"
        col.markdown(f"**{icon} {i + 1}. {name}**  \n<small>{note}</small>", unsafe_allow_html=True)


h1, h2 = st.columns([5, 1])
h1.title("🎬 AI Short-Video Studio")
h2.button("🆕 New video", on_click=new_video, use_container_width=True)
st.caption("Topic → Gemini script → you review/edit → Pollinations visuals + edge-tts voiceover → MoviePy MP4")

# ---------------- controls ----------------
c1, c2, c3 = st.columns([3, 1, 1.5])
topic = c1.text_input("Video topic / prompt", key="topic", placeholder="e.g. Why the James Webb telescope sees in infrared")
num_scenes = c2.selectbox("Scenes", [3, 4, 5], index=1)
voice_label = c3.selectbox("Narrator voice", list(VOICES.keys()))
voice = VOICES[voice_label]

progress_ph = st.empty()
render_progress(progress_ph, st.session_state.step, waiting=st.session_state.waiting)

# ---------------- Step 1: generate script ----------------
if st.button("1️⃣ Generate Script", type="primary", disabled=not topic.strip()):
    st.session_state.update(scenes=None, video=None, images={}, audio={}, waiting=False)
    st.session_state.run_id = uuid.uuid4().hex[:8]
    try:
        render_progress(progress_ph, 0)
        with st.spinner("Writing script with Gemini..."):
            st.session_state.scenes = generate_storyboard(topic, num_scenes)
        st.session_state.step, st.session_state.waiting = 1, True
        st.rerun()
    except StoryboardError as e:
        st.session_state.step = 0
        render_progress(progress_ph, 0, failed=True)
        st.error(str(e))

# ---------------- Script editor ----------------
if st.session_state.scenes:
    rid = st.session_state.run_id
    st.subheader("Script (edit if you want, otherwise just click Ready)")
    for s in st.session_state.scenes:
        n = s["scene_number"]
        with st.container(border=True):
            st.markdown(f"**Scene {n}**")
            t1, t2 = st.columns(2)
            s["narration"] = t1.text_area("Narration (voiceover)", s["narration"], key=f"narr_{rid}_{n}", height=110)
            s["visual_prompt"] = t2.text_area("Visual prompt (image)", s["visual_prompt"], key=f"vp_{rid}_{n}", height=110)
            if n in st.session_state.images:
                st.image(st.session_state.images[n][1], caption=f"Scene {n} preview", width=360)

    # ---------------- Step 2+3: Ready -> voiceover, visuals, render ----------------
    if st.button("✅ Ready: generate voiceover & video", type="primary"):
        scenes = st.session_state.scenes
        if any(not s["narration"].strip() or not s["visual_prompt"].strip() for s in scenes):
            st.error("Every scene needs narration text and a visual prompt.")
        else:
            st.session_state.waiting = False
            st.session_state.video = None
            stage = 1
            try:
                render_progress(progress_ph, 1)
                bar = st.progress(0.0, text="Starting...")
                total, done = len(scenes) * 2, 0

                # 1) voiceovers first (fast). Cached if text + voice unchanged.
                for s in scenes:
                    n = s["scene_number"]
                    cached_aud = st.session_state.audio.get(n)
                    if not cached_aud or cached_aud[:2] != (s["narration"], voice):
                        bar.progress(done / total, text=f"Generating voiceover for scene {n}...")
                        apath = generate_audio(s["narration"], voice, rid, n)
                        st.session_state.audio[n] = (s["narration"], voice, apath)
                    done += 1

                # 2) visuals. Pollinations needs a 46s gap between requests; cached if prompt unchanged.
                assets = []
                for s in scenes:
                    n = s["scene_number"]
                    cached_img = st.session_state.images.get(n)
                    if not cached_img or cached_img[0] != s["visual_prompt"]:
                        bar.progress(done / total, text=f"Generating visual for scene {n}...")
                        path = generate_visual(
                            s["visual_prompt"], rid, n,
                            on_wait=lambda sec, n=n, d=done: bar.progress(
                                d / total, text=f"Waiting {sec}s before scene {n} image (Pollinations rate limit)..."),
                            on_fallback=lambda err, n=n, d=done: bar.progress(
                                d / total, text=f"Pollinations failed for scene {n}, using Cloudflare..."),
                        )
                        st.session_state.images[n] = (s["visual_prompt"], path)
                    done += 1
                    assets.append({"image": st.session_state.images[n][1], "audio": st.session_state.audio[n][2]})
                bar.progress(1.0, text="Visuals & voiceover ready.")

                stage = 2
                render_progress(progress_ph, 2)
                with st.spinner("Rendering MP4 (this can take a minute)..."):
                    st.session_state.video = compile_video(assets, rid)
                st.session_state.step = 3
                st.rerun()
            except (AssetError, RenderError) as e:
                st.session_state.step = stage
                render_progress(progress_ph, stage, failed=True)
                st.error(str(e))

# ---------------- Player + download ----------------
if st.session_state.video and Path(st.session_state.video).exists():
    st.subheader("Your video")
    data = Path(st.session_state.video).read_bytes()
    st.video(data, format="video/mp4")
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Download MP4", data, file_name="ai_short_video.mp4", mime="video/mp4")
    if d2.button("⭐ Save to Sample Gallery"):
        dest = SAMPLES_DIR / f"sample_{len(list(SAMPLES_DIR.glob('*.mp4'))) + 1}.mp4"
        shutil.copy(st.session_state.video, dest)
        st.success(f"Saved as {dest.name}")

# ---------------- Sample gallery ----------------
st.divider()
st.subheader("🎞️ Sample Gallery")
samples = sorted(SAMPLES_DIR.glob("*.mp4"))[:3]
if not samples:
    st.info("No samples yet. Generate a video and click 'Save to Sample Gallery' (or drop 3 MP4s in /samples).")
else:
    for col, f in zip(st.columns(3), samples):
        col.video(str(f))
        col.caption(f.stem.replace("_", " ").title()) 