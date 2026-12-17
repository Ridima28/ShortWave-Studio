"""ShortWave Studio: topic -> script -> (optional edit) -> Ready -> visuals + voiceover -> MP4."""
import uuid
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from modules.assets_gen import AssetError, generate_audio, generate_visual
from modules.config import VOICES
from modules.script_gen import StoryboardError, generate_storyboard
from modules.ui import (CSS, FOOT_INFO, GALLERY_HEADING, HEADER, SLOTS, TRY_TOPICS, gallery_html,
                        load_samples, save_sample, stepper_html)
from modules.video_compiler import RenderError, compile_video

st.set_page_config(page_title="ShortWave Studio", page_icon="🎬", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

STEPS = ["Generating Script", "Generating Visuals & Voiceover", "Rendering MP4"]

defaults = {"scenes": None, "run_id": None, "video": None, "step": -1, "waiting": False,
            "images": {}, "audio": {}, "topic": "", "try_pill": None, "saved_msg": None}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)


# ---------------- callbacks ----------------
def new_video():
    st.session_state.update(scenes=None, run_id=None, video=None, step=-1, waiting=False,
                            images={}, audio={}, topic="", try_pill=None, saved_msg=None)


def pick_try_topic():
    if st.session_state.try_pill:
        st.session_state.topic = st.session_state.try_pill
        st.session_state.try_pill = None


def show_progress(slot, active, failed=False, waiting=False):
    slot.markdown(stepper_html(STEPS, active, failed, waiting), unsafe_allow_html=True)


# ---------------- header + hero ----------------
st.markdown(HEADER, unsafe_allow_html=True)

# ---------------- studio card ----------------
with st.container(border=True, key="studio_card"):
    st.markdown(f'<div class="sw-lbl">Video topic or prompt<small>{len(st.session_state.topic)}/200</small></div>',
                unsafe_allow_html=True)
    topic = st.text_input("Video topic or prompt", key="topic", max_chars=200, label_visibility="collapsed",
                          placeholder="e.g. The hidden life of ocean waves")
    c_try1, c_try2 = st.columns([0.07, 0.93], vertical_alignment="top")
    c_try1.markdown('<div class="sw-try">Try:</div>', unsafe_allow_html=True)
    c_try2.pills("Try", TRY_TOPICS, key="try_pill", label_visibility="collapsed", on_change=pick_try_topic)

    st.markdown('<div class="sw-lbl">Scenes</div>', unsafe_allow_html=True)
    num_scenes = st.segmented_control("Scenes", [3, 4, 5], default=4, key="num_scenes",
                                      label_visibility="collapsed") or 4
    st.markdown(f'<div class="sw-hint">≈ 0:{int(num_scenes * 6.5):02d} runtime</div>', unsafe_allow_html=True)

    voice_label = st.selectbox("Narrator voice", list(VOICES.keys()))
    st.markdown('<div class="sw-hint">Neural TTS preview</div>', unsafe_allow_html=True)

    st.markdown('<hr class="sw-rule">', unsafe_allow_html=True)
    f1, f2 = st.columns([2.2, 1], vertical_alignment="center")
    f1.markdown(FOOT_INFO, unsafe_allow_html=True)
    generate_clicked = f2.button("Generate Video", type="primary", icon=":material/auto_awesome:",
                                 disabled=not topic.strip(), use_container_width=True)

voice = VOICES[voice_label]
progress_ph = st.empty()
if st.session_state.step != -1:
    show_progress(progress_ph, st.session_state.step, waiting=st.session_state.waiting)

# ---------------- step 1: script ----------------
if generate_clicked:
    st.session_state.update(scenes=None, video=None, images={}, audio={}, waiting=False, saved_msg=None)
    st.session_state.run_id = uuid.uuid4().hex[:8]
    try:
        show_progress(progress_ph, 0)
        with st.spinner("Writing script with Gemini..."):
            st.session_state.scenes = generate_storyboard(topic, num_scenes)
        st.session_state.step, st.session_state.waiting = 1, True
        st.rerun()
    except StoryboardError as e:
        st.session_state.step = 0
        show_progress(progress_ph, 0, failed=True)
        st.error(str(e))

# ---------------- script editor ----------------
if st.session_state.scenes:
    rid = st.session_state.run_id
    st.markdown('<div class="sw-h2">Your Script</div>'
                '<div class="sw-p">Edit any scene, or leave it as is and click Ready.</div>', unsafe_allow_html=True)
    for s in st.session_state.scenes:
        n = s["scene_number"]
        with st.container(border=True, key=f"scene_{n}"):
            st.markdown(f'<span class="sw-badge">{n}</span><b>Scene {n}</b>', unsafe_allow_html=True)
            t1, t2 = st.columns(2)
            s["narration"] = t1.text_area("Narration (voiceover)", s["narration"], key=f"narr_{rid}_{n}", height=110)
            s["visual_prompt"] = t2.text_area("Visual prompt (image)", s["visual_prompt"], key=f"vp_{rid}_{n}", height=110)
            if n in st.session_state.images:
                st.image(st.session_state.images[n][1], caption=f"Scene {n} preview", width=360)

    with st.container(key="ready_row"):
        r1, r2 = st.columns([3, 1])
        ready_clicked = r1.button("Ready: generate voiceover & video", type="primary",
                                  icon=":material/movie:", use_container_width=True)
        r2.button("New video", icon=":material/refresh:", on_click=new_video, use_container_width=True)

    # ---------------- steps 2+3 ----------------
    if ready_clicked:
        scenes = st.session_state.scenes
        if any(not s["narration"].strip() or not s["visual_prompt"].strip() for s in scenes):
            st.error("Every scene needs narration text and a visual prompt.")
        else:
            st.session_state.update(waiting=False, video=None, saved_msg=None)
            stage = 1
            try:
                show_progress(progress_ph, 1)
                bar = st.progress(0.0, text="Starting...")
                total, done = len(scenes) * 2, 0

                for s in scenes:  # voiceovers first (fast); cached if text + voice unchanged
                    n = s["scene_number"]
                    cached = st.session_state.audio.get(n)
                    if not cached or cached[:2] != (s["narration"], voice):
                        bar.progress(done / total, text=f"Generating voiceover for scene {n}...")
                        st.session_state.audio[n] = (s["narration"], voice, generate_audio(s["narration"], voice, rid, n))
                    done += 1

                assets = []
                for s in scenes:  # visuals: Pollinations (46s gap) -> Cloudflare fallback; cached if prompt unchanged
                    n = s["scene_number"]
                    cached = st.session_state.images.get(n)
                    if not cached or cached[0] != s["visual_prompt"]:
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
                show_progress(progress_ph, 2)
                with st.spinner("Rendering MP4 (this can take a minute)..."):
                    st.session_state.video = compile_video(assets, rid)
                st.session_state.step = 3
                st.rerun()
            except (AssetError, RenderError) as e:
                st.session_state.step = stage
                show_progress(progress_ph, stage, failed=True)
                st.error(str(e))

# ---------------- result ----------------
if st.session_state.video and Path(st.session_state.video).exists():
    st.markdown('<div class="sw-h2">Your Video</div>', unsafe_allow_html=True)
    with st.container(border=True, key="result_card"):
        data = Path(st.session_state.video).read_bytes()
        st.video(data, format="video/mp4")
        st.download_button("Download MP4", data, file_name="ai_short_video.mp4", mime="video/mp4",
                           icon=":material/download:", use_container_width=True)
        with st.expander("Add to Sample Gallery"):
            g1, g2, g3 = st.columns([2, 1.2, 0.8])
            title = g1.text_input("Title", value=topic.strip().title()[:40] if topic.strip() else "")
            category = g2.text_input("Category badge", value="Short")
            slot = g3.selectbox("Slot", SLOTS)
            if st.button("Save to Sample Gallery", icon=":material/star:"):
                save_sample(slot, st.session_state.video, title or "Untitled", category or "Short",
                            topic.strip(), len(st.session_state.scenes), voice_label)
                st.session_state.saved_msg = f"Saved to gallery slot #{slot}."
                st.rerun()
        if st.session_state.saved_msg:
            st.success(st.session_state.saved_msg)

# ---------------- sample gallery (hidden until at least one video is saved) ----------------
_samples = load_samples()
if _samples:
    st.markdown(GALLERY_HEADING, unsafe_allow_html=True)
    _gallery = gallery_html(_samples)
    if hasattr(st, "iframe"):          # newer Streamlit
        st.iframe(_gallery, height=440)
    else:                              # older Streamlit
        components.html(_gallery, height=440)