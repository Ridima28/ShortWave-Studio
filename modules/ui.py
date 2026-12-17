"""UI layer: dark 'ShortWave Studio' styling, header/hero HTML, and the Sample Gallery."""
import html
import json
import shutil

from .config import SAMPLES_DIR

META_FILE = SAMPLES_DIR / "meta.json"
SLOTS = (1, 2, 3)

TRY_TOPICS = [
    "The hidden life of ocean waves",
    "How cities light up after midnight",
    "A journey through the Orion Nebula",
    "The craft behind a perfect espresso",
]


def _flat(s: str) -> str:
    """Strip indentation so Markdown never treats the HTML as a code block."""
    return "".join(line.strip() for line in s.splitlines())


# ------------------------------------------------------------------ CSS
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root{--amber:#F5A524;--amber2:#FFC15A;--bg:#0a0a0d;--card:#111115;--field:#16161b;--line:rgba(255,255,255,.09);--muted:#8d8d99;--text:#f4f4f5}
html,body,[data-testid="stApp"]{font-family:'Inter',system-ui,sans-serif}
[data-testid="stApp"]{background:radial-gradient(900px 500px at 50% -80px,rgba(245,165,36,.10),transparent 70%),#0a0a0d}
[data-testid="stHeader"],[data-testid="stToolbar"],#MainMenu,footer,[data-testid="stDecoration"]{display:none!important}
.block-container{max-width:1060px;padding:1.2rem 1.2rem 4rem}
h1,h2,h3{font-family:'Space Grotesk',system-ui,sans-serif!important;letter-spacing:-.02em}
html{scroll-behavior:smooth}

/* header */
.sw-head{display:flex;align-items:center;justify-content:space-between;padding:.4rem 0 1.2rem}
.sw-brand{display:flex;align-items:center;gap:.7rem}
.sw-logo{width:42px;height:42px;border-radius:12px;background:linear-gradient(135deg,#FFB62E,#F08A00);display:flex;align-items:center;justify-content:center;box-shadow:0 6px 20px rgba(245,165,36,.35)}
.sw-name{font-family:'Space Grotesk',system-ui,sans-serif;font-weight:700;font-size:1.05rem;color:#fff;line-height:1.1}
.sw-name b{color:var(--amber)}
.sw-sub{font-size:.72rem;color:var(--muted)}
.sw-nav{display:flex;gap:1.4rem}
.sw-nav a{color:#b9b9c4!important;font-size:.85rem;text-decoration:none!important;display:flex;align-items:center;gap:.4rem}
.sw-nav a:hover{color:#fff!important}

/* hero */
.sw-hero{text-align:center;padding:2.4rem 0 1.6rem}
.sw-pill{display:inline-flex;align-items:center;gap:.45rem;padding:.4rem .9rem;border:1px solid rgba(245,165,36,.45);border-radius:999px;background:rgba(245,165,36,.07);color:var(--amber);font-size:.74rem;font-weight:500}
.sw-hero h1{font-size:clamp(2.2rem,5.4vw,3.6rem);line-height:1.08;color:#fff!important;margin:1.5rem auto .3rem;max-width:660px;font-weight:700;padding:0}
.sw-hero h1 .sw-hl{color:var(--amber)!important;text-shadow:0 0 40px rgba(245,165,36,.45)}
.sw-hero p{color:#9a9aa6;max-width:640px;margin:1rem auto 0;font-size:1rem;line-height:1.6}

/* studio card */
.st-key-studio_card{max-width:760px;margin:1.2rem auto 0;background:linear-gradient(180deg,#131318,#0f0f13);border:1px solid var(--line);border-radius:26px;padding:1.5rem 1.6rem 1.3rem;box-shadow:0 20px 60px rgba(0,0,0,.45)}
.st-key-studio_card label p,.st-key-studio_card label{font-size:.88rem!important;font-weight:600!important;color:#f4f4f5!important}
.st-key-topic input{background:var(--field)!important;border:1px solid var(--line)!important;border-radius:12px!important;height:48px;padding-left:2.5rem!important;color:#fff!important;
 background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%238d8d99' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m15 4 5 5L9 20l-5-5z'/%3E%3Cpath d='M18 2v3M20 4h-3M5 3v2M6 4H4'/%3E%3C/svg%3E")!important;background-repeat:no-repeat!important;background-position:14px center!important}
.st-key-topic input:focus{border-color:var(--amber)!important;box-shadow:0 0 0 2px rgba(245,165,36,.18)!important}
.st-key-topic input::placeholder{color:#6f6f7b}
[data-testid="stTextInput"] div[data-baseweb="input"]{background:transparent!important;border:none!important}

/* try chips (st.pills) */
.sw-try{color:var(--muted);font-size:.78rem;padding-top:.5rem}
.st-key-try_pill{width:100%!important}
.st-key-try_pill [role="radiogroup"]{flex-wrap:wrap!important;overflow:visible!important;gap:.4rem!important;mask-image:none!important;-webkit-mask-image:none!important}
.st-key-try_pill button{background:rgba(255,255,255,.04)!important;border:1px solid var(--line)!important;color:#c3c3cd!important;border-radius:999px!important;font-size:.74rem!important;padding:.2rem .8rem!important;min-height:0!important}
.st-key-try_pill button:hover{border-color:rgba(245,165,36,.5)!important;color:#fff!important}
.st-key-try_pill button[aria-checked="true"]{background:rgba(245,165,36,.15)!important;border-color:var(--amber)!important;color:#fff!important}

/* scenes: segmented control */
.st-key-num_scenes{width:100%!important}
.st-key-num_scenes [data-testid="stButtonGroup"]{width:100%!important}
.st-key-num_scenes [role="radiogroup"]{width:100%!important;min-width:100%!important;max-width:none!important;box-sizing:border-box!important;display:flex!important;background:var(--field);border:1px solid var(--line);border-radius:14px;padding:4px;gap:4px;flex-wrap:nowrap}
.st-key-num_scenes button{flex:1;background:transparent!important;border:none!important;border-radius:10px!important;color:#b0b0bb!important;font-weight:600!important;height:40px;box-shadow:none!important}
.st-key-num_scenes button[aria-checked="true"]{background:var(--amber)!important;color:#1a1204!important;box-shadow:0 4px 14px rgba(245,165,36,.3)!important}
.st-key-num_scenes button[aria-checked="true"] *{color:#1a1204!important}
.sw-hint{color:var(--muted);font-size:.74rem;margin:-.2rem 0 .4rem}
.sw-lbl{display:flex;justify-content:space-between;align-items:center;font-size:.88rem;font-weight:600;color:#f4f4f5;margin-bottom:.1rem}
.sw-lbl small{font-weight:400;color:var(--muted);font-size:.74rem}
.st-key-topic [data-testid="InputInstructions"]{display:none}

/* select */
[data-baseweb="select"]>div{background:var(--field)!important;border:1px solid var(--line)!important;border-radius:12px!important;min-height:48px}

/* buttons */
[data-testid="stBaseButton-primary"]{background:linear-gradient(180deg,#F8B03A,#EE9A10)!important;color:#1a1204!important;border:none!important;border-radius:14px!important;font-weight:700!important;min-height:52px;box-shadow:0 8px 24px rgba(245,165,36,.28)}
[data-testid="stBaseButton-primary"]:disabled{opacity:.45;box-shadow:none}
[data-testid="stBaseButton-secondary"]{background:rgba(255,255,255,.05)!important;border:1px solid var(--line)!important;border-radius:12px!important;color:#e8e8ee!important}
[data-testid="stBaseButton-secondary"]:hover{border-color:rgba(245,165,36,.5)!important}
.sw-foot{display:flex;gap:.55rem;align-items:flex-start;color:#8d8d99;font-size:.74rem;line-height:1.45;padding-top:.5rem}
.sw-rule{border:none;border-top:1px solid var(--line);margin:1.1rem 0 .9rem}

/* pipeline stepper */
.sw-steps{display:flex;gap:.8rem;max-width:760px;margin:1.4rem auto 0}
.sw-step{flex:1;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:.75rem .9rem;display:flex;gap:.6rem;align-items:center}
.sw-step i{font-style:normal;width:26px;height:26px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:.8rem;background:rgba(255,255,255,.07);color:#9a9aa6;flex:none}
.sw-step b{display:block;font-size:.8rem;color:#e8e8ee}
.sw-step small{color:var(--muted);font-size:.7rem}
.sw-step.done i{background:rgba(245,165,36,.2);color:var(--amber)}
.sw-step.active{border-color:rgba(245,165,36,.55);background:rgba(245,165,36,.06)}
.sw-step.active i{background:var(--amber);color:#1a1204}
.sw-step.fail{border-color:#e5484d}.sw-step.fail i{background:#e5484d;color:#fff}
@media(max-width:700px){.sw-steps{flex-direction:column}.sw-nav{gap:.9rem}}

/* script / result sections */
.sw-h2{font-family:'Space Grotesk',system-ui,sans-serif;font-size:1.5rem;font-weight:700;color:#fff;text-align:center;margin:2.2rem 0 .2rem}
.sw-p{color:#8d8d99;text-align:center;font-size:.9rem;margin-bottom:1rem}
.sw-badge{display:inline-flex;width:28px;height:28px;border-radius:9px;background:var(--amber);color:#1a1204;font-weight:700;align-items:center;justify-content:center;font-size:.85rem;margin-right:.5rem}
[class*="st-key-scene_"]{max-width:760px;margin:.8rem auto 0;background:var(--card);border:1px solid var(--line);border-radius:18px}
textarea{background:var(--field)!important;border-radius:12px!important}
.st-key-result_card,.st-key-ready_row{max-width:760px;margin:1rem auto 0}
[data-testid="stVideo"] video,video{border-radius:16px}
</style>
"""

LOGO = ('<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#1a1204" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="9" width="18" height="12" rx="2"/>'
        '<path d="m3 9 2.5-5 4 1.5L7 10.5M10.5 5.5l4 1.5-2.5 4.5M15 7l4 1.5L16.5 11.5"/></svg>')

HEADER = _flat(f"""
<div class="sw-head"><div class="sw-brand"><div class="sw-logo">{LOGO}</div>
<div><div class="sw-name">Short<b>Wave</b> Studio</div><div class="sw-sub">AI Text-to-Video Generator</div></div></div>
<div class="sw-nav"><a href="#studio">✦ <span>Studio</span></a><a href="#gallery">▦ <span>Sample Gallery</span></a></div></div>
<div id="studio"></div>
<div class="sw-hero"><div class="sw-pill">✦ Prompt → Storyboard → Voiceover → MP4</div>
<h1>Turn any idea into a narrated <span class="sw-hl">short video</span></h1>
<p>Describe your topic, pick a narrator, and the studio writes the script, generates scene visuals and voiceover, then renders a downloadable MP4.</p></div>
""")

FOOT_INFO = _flat("""<div class="sw-foot"><span>ⓘ</span><span>Pipeline runs server-side; your API keys stay in backend environment variables.</span></div>""")

GALLERY_HEADING = _flat("""<div id="gallery"></div><div class="sw-h2">Sample Gallery</div>
<div class="sw-p">Three original shorts generated end-to-end with this studio — each with its own topic, narrator, and visual theme.</div>""")


# ------------------------------------------------------------------ progress stepper
def stepper_html(steps, active, failed=False, waiting=False):
    out = []
    for i, name in enumerate(steps):
        if active == -1 or i > active:
            cls, icon, note = "", str(i + 1), "waiting"
        elif i < active:
            cls, icon, note = "done", "✓", "done"
        elif failed:
            cls, icon, note = "fail", "!", "failed"
        elif waiting:
            cls, icon, note = "active", "✎", "review script, then click Ready"
        else:
            cls, icon, note = "active", str(i + 1), "in progress"
        out.append(f'<div class="sw-step {cls}"><i>{icon}</i><div><b>{html.escape(name)}</b><small>{note}</small></div></div>')
    return _flat('<div class="sw-steps">' + "".join(out) + "</div>")


# ------------------------------------------------------------------ sample metadata
def load_samples() -> dict:
    try:
        return {int(k): v for k, v in json.loads(META_FILE.read_text()).items()}
    except Exception:
        return {}


def save_sample(slot, video_path, title, category, topic, scenes, voice_label):
    from moviepy import VideoFileClip
    dest = SAMPLES_DIR / f"sample_{slot}.mp4"
    poster = SAMPLES_DIR / f"sample_{slot}.jpg"
    shutil.copy(video_path, dest)
    with VideoFileClip(str(dest)) as clip:
        duration = clip.duration
        clip.save_frame(str(poster), t=min(1.0, duration / 2))
    data = load_samples()
    data[slot] = {"title": title, "category": category, "topic": topic, "scenes": scenes,
                  "voice": voice_label, "duration": round(duration), "v": int(dest.stat().st_mtime)}
    META_FILE.write_text(json.dumps(data, indent=2))


# ------------------------------------------------------------------ gallery (iframe, so it can use JS)
GALLERY_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap');
*{box-sizing:border-box}body{margin:0;font-family:Inter,system-ui,sans-serif;background:transparent;color:#f4f4f5}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:18px;padding:4px}
.card{background:#111115;border:1px solid rgba(255,255,255,.09);border-radius:18px;overflow:hidden}
.thumb{position:relative;aspect-ratio:16/9;background:#1a1a20;cursor:pointer;overflow:hidden}
.thumb video{width:100%;height:100%;object-fit:cover;display:block}
.thumb.empty{cursor:default;display:flex;align-items:center;justify-content:center;border-bottom:1px dashed rgba(255,255,255,.12);color:#6f6f7b;font-size:.8rem;text-align:center;padding:1rem}
.badge{position:absolute;top:10px;left:10px;background:#F5A524;color:#1a1204;font-size:.66rem;font-weight:700;padding:.22rem .6rem;border-radius:7px;z-index:2}
.play{position:absolute;left:50%;top:50%;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;background:rgba(20,20,24,.62);backdrop-filter:blur(6px);display:flex;align-items:center;justify-content:center;z-index:2;transition:.2s}
.play svg{margin-left:3px}.thumb:hover .play{background:rgba(245,165,36,.9)}
.dur{position:absolute;right:10px;bottom:10px;background:rgba(10,10,13,.75);color:#fff;font-size:.68rem;padding:.2rem .5rem;border-radius:7px;display:flex;gap:.3rem;align-items:center;z-index:2}
.thumb.playing .play,.thumb.playing .dur,.thumb.playing .badge{opacity:0;pointer-events:none}
.body{padding:14px 16px 16px}
.title{font-family:'Space Grotesk',system-ui,sans-serif;font-weight:700;font-size:1rem;margin:0 0 .45rem}
.topic{color:#9a9aa6;font-size:.82rem;line-height:1.45;min-height:2.4em}
.tags{display:flex;flex-wrap:wrap;gap:.4rem;margin-top:.7rem}
.tag{display:inline-flex;gap:.35rem;align-items:center;background:rgba(255,255,255,.06);border-radius:999px;padding:.28rem .65rem;font-size:.68rem;color:#b9b9c4}
"""

GALLERY_JS = """
const frame = window.frameElement;
function fit(){ if(frame){ frame.style.height = (document.documentElement.scrollHeight + 6) + 'px'; } }
new ResizeObserver(fit).observe(document.body); window.addEventListener('load', fit);
document.querySelectorAll('.thumb[data-src]').forEach(t=>{
  const v = t.querySelector('video');
  t.addEventListener('click', e=>{
    if (v.paused) { document.querySelectorAll('video').forEach(o=>{if(o!==v)o.pause()}); v.play(); } else if (e.target===v) { v.pause(); }
  });
  v.addEventListener('play', ()=>{ t.classList.add('playing'); v.controls = true; });
  v.addEventListener('pause', ()=>{ t.classList.remove('playing'); v.controls = false; });
  v.addEventListener('ended', ()=>{ t.classList.remove('playing'); v.controls = false; });
});
"""

_PLAY = '<svg width="16" height="16" viewBox="0 0 24 24" fill="#fff"><path d="M7 4.5v15a1 1 0 0 0 1.5.86l12-7.5a1 1 0 0 0 0-1.72l-12-7.5A1 1 0 0 0 7 4.5z"/></svg>'
_CLOCK = '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>'
_LAYERS = '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#b9b9c4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/></svg>'
_MIC = '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#b9b9c4" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>'


def gallery_html(samples: dict) -> str:
    cards = []
    for slot in SLOTS:
        m = samples.get(slot)
        if not m:
            cards.append(_flat(f"""<div class="card"><div class="thumb empty">Sample #{slot}<br>Generate a video, then use “Save to Sample Gallery”.</div>
            <div class="body"><div class="title">Your sample video #{slot}</div><div class="topic">Topic: not added yet</div></div></div>"""))
            continue
        e = html.escape
        mins, secs = divmod(int(m["duration"]), 60)
        src = f"/app/static/samples/sample_{slot}.mp4?v={m.get('v', 0)}"
        poster = f"/app/static/samples/sample_{slot}.jpg?v={m.get('v', 0)}"
        cards.append(_flat(f"""<div class="card"><div class="thumb" data-src="1">
            <video src="{src}" poster="{poster}" preload="none" playsinline></video>
            <span class="badge">{e(m['category'])}</span><span class="play">{_PLAY}</span>
            <span class="dur">{_CLOCK} {mins}:{secs:02d}</span></div>
            <div class="body"><div class="title">{e(m['title'])}</div><div class="topic">Topic: “{e(m['topic'])}”</div>
            <div class="tags"><span class="tag">{_LAYERS} {int(m['scenes'])} scenes</span><span class="tag">{_MIC} {e(m['voice'])}</span></div></div></div>"""))
    return f"<style>{GALLERY_CSS}</style><div class='grid'>{''.join(cards)}</div><script>{GALLERY_JS}</script>"
