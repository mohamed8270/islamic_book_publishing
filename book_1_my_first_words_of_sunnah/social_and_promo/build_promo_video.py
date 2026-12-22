import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.signal import butter, filtfilt, lfilter

HERE = Path(__file__).resolve().parent
BOOK_ROOT = HERE.parent
FONTS_DIR = BOOK_ROOT / "fonts"
COVERS_DIR = BOOK_ROOT / "covers"
COVERS_RAW = COVERS_DIR / "raw_art"
INTERIOR_RAW = BOOK_ROOT / "interior_images" / "raw_art"
TMP_ROOT = BOOK_ROOT / "_tmp_build"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

W, H = 1080, 1920
FPS = 30
DURATION = 60.0
TOTAL_FRAMES = int(FPS * DURATION)  # 1800 frames

OUT_MP4 = HERE / "promo_video_book_1_60s.mp4"

CRESCENT_SPROUT_SVG = """
<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
  <path d="M74 20 C46 20 26 42 26 68 C26 94 46 112 74 112 C56 104 48 88 48 66 C48 44 56 28 74 20 Z"
        fill="#F4A261" stroke="#1D3557" stroke-width="3" stroke-linejoin="round"/>
  <path d="M62 76 C62 58 76 46 94 46 C94 64 80 78 62 76 Z"
        fill="#7FB069" stroke="#1D3557" stroke-width="2.5" stroke-linejoin="round"/>
  <path d="M62 76 C70 64 82 56 90 50" fill="none" stroke="#1D3557" stroke-width="2" stroke-linecap="round"/>
  <path d="M62 76 L62 90" fill="none" stroke="#1D3557" stroke-width="2.5" stroke-linecap="round"/>
  <path d="M84 26 L86.5 31.5 L92 34 L86.5 36.5 L84 42 L81.5 36.5 L76 34 L81.5 31.5 Z" fill="#4EA8DE"/>
  <path d="M98 42 L99.8 45.5 L103.5 47.2 L99.8 49 L98 52.5 L96.2 49 L92.5 47.2 L96.2 45.5 Z" fill="#F4A261"/>
</svg>
"""

CHECK_SVG = """
<svg viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
  <circle cx="18" cy="18" r="17" fill="#7FB069"/>
  <path d="M10.5 18.5 L15.5 23.5 L25.5 13" fill="none" stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

AMAZON_SVG = """
<svg viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
  <circle cx="20" cy="20" r="19" fill="#FFFFFF"/>
  <text x="20" y="21" text-anchor="middle" font-family="Nunito,sans-serif" font-weight="800" font-size="16" fill="#1D3557">a</text>
  <path d="M10 25 Q20 31 30 24.5" fill="none" stroke="#F4A261" stroke-width="2.8" stroke-linecap="round"/>
  <path d="M27.5 23 L31 24.3 L29.2 27.5" fill="none" stroke="#F4A261" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

GPLAY_SVG = """
<svg viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
  <circle cx="20" cy="20" r="19" fill="#FFFFFF"/>
  <polygon points="15,11 30,20 15,29" fill="#4EA8DE"/>
  <polygon points="15,11 23,20 15,29" fill="#7FB069" opacity="0.88"/>
  <polygon points="23,20 30,20 15,29" fill="#F4A261" opacity="0.92"/>
</svg>
"""

INGRAM_SVG = """
<svg viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
  <circle cx="20" cy="20" r="19" fill="#FFFFFF"/>
  <path d="M20 8 L23 17 L32 20 L23 23 L20 32 L17 23 L8 20 L17 17 Z" fill="#E07A2E"/>
  <circle cx="20" cy="20" r="3.5" fill="#1D3557"/>
</svg>
"""


PHONE_SVG = """
<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
  <path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.24c1.1.36 2.3.56 3.6.56a1 1 0 0 1 1 1V20a1 1 0 0 1-1 1C10.6 21 3 13.4 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.3.2 2.5.56 3.6a1 1 0 0 1-.24 1L6.6 10.8z" fill="#F4A261"/>
</svg>
"""

MAIL_SVG = """
<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
  <rect x="2" y="4" width="20" height="16" rx="3" fill="none" stroke="#F4A261" stroke-width="2.2"/>
  <path d="M3 6l9 7 9-7" fill="none" stroke="#F4A261" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

SPARKLE_SVG = """
<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
  <path d="M12 2 L14.4 9.6 L22 12 L14.4 14.4 L12 22 L9.6 14.4 L2 12 L9.6 9.6 Z" fill="#F4A261"/>
</svg>
"""

# ---------------------------------------------------------------------------
# Easing & compositing helpers
# ---------------------------------------------------------------------------

def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_sine(t: float) -> float:
    t = clamp01(t)
    return 0.5 * (1.0 - math.cos(math.pi * t))


def ramp(t: float, t0: float, t1: float) -> float:
    if t1 <= t0:
        return 1.0 if t >= t0 else 0.0
    return ease_out_cubic((t - t0) / (t1 - t0))


def fade_out(t: float, t0: float, t1: float) -> float:
    return 1.0 - ease_in_out_sine((t - t0) / (t1 - t0))


def crop_sprite(rgba: np.ndarray) -> tuple[int, int, np.ndarray]:
    """Crop an RGBA array to its non-transparent bounding box for fast compositing."""
    ys, xs = np.nonzero(rgba[:, :, 3] > 0)
    if len(ys) == 0:
        return 0, 0, np.zeros((1, 1, 4), dtype=np.uint8)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    return x0, y0, np.ascontiguousarray(rgba[y0:y1, x0:x1])


def composite_sprite(dst: np.ndarray, sprite: tuple[int, int, np.ndarray], opacity: float = 1.0, dx: int = 0, dy: int = 0) -> None:
    """Alpha-composite a pre-cropped (ox, oy, rgba) sprite onto uint8 RGB `dst` in-place."""
    if opacity <= 0.002:
        return
    ox, oy, src = sprite
    px, py = ox + dx, oy + dy
    sh, sw = src.shape[:2]
    dh, dw = dst.shape[:2]

    x0 = max(0, px)
    y0 = max(0, py)
    x1 = min(dw, px + sw)
    y1 = min(dh, py + sh)
    if x1 <= x0 or y1 <= y0:
        return

    sx0, sy0 = x0 - px, y0 - py
    sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)

    src_crop = src[sy0:sy1, sx0:sx1]
    alpha = (src_crop[:, :, 3].astype(np.float32) * (opacity / 255.0))[:, :, None]
    dst_crop = dst[y0:y1, x0:x1].astype(np.float32)
    blended = src_crop[:, :, :3].astype(np.float32) * alpha + dst_crop * (1.0 - alpha)
    dst[y0:y1, x0:x1] = np.clip(blended, 0, 255).astype(np.uint8)


def ken_burns_crop(img_pil: Image.Image, target_w: int, target_h: int, progress: float,
                     zoom_start: float = 1.0, zoom_end: float = 1.08,
                     pan_x: tuple[float, float] = (0.35, 0.65),
                     pan_y: tuple[float, float] = (0.50, 0.50)) -> np.ndarray:
    """Crop & resize an illustration smoothly for Ken Burns pan/zoom."""
    iw, ih = img_pil.size
    p = ease_in_out_sine(progress)
    zoom = zoom_start + (zoom_end - zoom_start) * p

    # Fit target aspect ratio inside source image
    target_ar = target_w / target_h
    src_ar = iw / ih
    if src_ar > target_ar:
        base_ch = ih
        base_cw = ih * target_ar
    else:
        base_cw = iw
        base_ch = iw / target_ar

    cw = base_cw / zoom
    ch = base_ch / zoom
    avail_x = max(0.0, iw - cw)
    avail_y = max(0.0, ih - ch)

    px = pan_x[0] + (pan_x[1] - pan_x[0]) * p
    py = pan_y[0] + (pan_y[1] - pan_y[0]) * p
    left = avail_x * px
    top = avail_y * py

    crop = img_pil.crop((left, top, left + cw, top + ch)).resize((target_w, target_h), Image.Resampling.BILINEAR)
    return np.asarray(crop, dtype=np.uint8)


# ---------------------------------------------------------------------------
# Halal Audio Synthesis (Zero Instruments: Soft Vocal Hum + Chimes + ASMR)
# ---------------------------------------------------------------------------

def synthesize_vocal_hum(t: np.ndarray, freqs_hz: list[tuple[float, float, float]], sr: int) -> np.ndarray:
    """Formant-filtered gentle humming chords (vowel 'mmm/ooh' resonance, zero instruments)."""
    out = np.zeros_like(t, dtype=np.float64)
    # Slow breathing vibrato
    vib = 1.0 + 0.0025 * np.sin(2.0 * np.pi * 4.2 * t)
    for t_start, t_end, root_hz in freqs_hz:
        # Smooth bell envelope per chord phrase
        dur = t_end - t_start
        mask = (t >= t_start - 0.6) & (t <= t_end + 0.6)
        if not np.any(mask):
            continue
        local_t = t[mask]
        # Envelope with 1.2s soft crossfade
        fade = 1.2
        env = np.ones_like(local_t)
        in_mask = local_t < (t_start + fade)
        env[in_mask] = 0.5 * (1.0 - np.cos(np.pi * np.clip((local_t[in_mask] - (t_start - 0.6)) / (fade + 0.6), 0, 1)))
        out_mask = local_t > (t_end - fade)
        env[out_mask] *= 0.5 * (1.0 + np.cos(np.pi * np.clip((local_t[out_mask] - (t_end - fade)) / (fade + 0.6), 0, 1)))

        # Warm vocal-like harmonic stack (root + octave + gentle fifth)
        chord_sig = np.zeros_like(local_t)
        for mult, amp in [(1.0, 0.55), (1.5, 0.25), (2.0, 0.20), (3.0, 0.06)]:
            f = root_hz * mult * vib[mask]
            phase = 2.0 * np.pi * np.cumsum(f) / sr
            chord_sig += amp * np.sin(phase)
        out[mask] += chord_sig * env

    # Warm low-pass vocal hum formant (~550 Hz cutoff) so it sounds soft & pillowy
    b, a = butter(3, 520.0 / (0.5 * sr), btype="low")
    out = filtfilt(b, a, out)
    # Gentle breathing swell
    swell = 0.85 + 0.15 * np.sin(2.0 * np.pi * 0.18 * t)
    return out * swell


def add_chime(stereo: np.ndarray, t_sec: float, freq_hz: float, sr: int, gain: float = 0.075, pan: float = 0.0) -> None:
    """Add a delicate pure-harmonic nasheed bell-dew sparkle (no harsh attack)."""
    idx = int(t_sec * sr)
    dur_s = 2.6
    n = int(dur_s * sr)
    if idx >= stereo.shape[0]:
        return
    n = min(n, stereo.shape[0] - idx)
    lt = np.arange(n, dtype=np.float64) / sr
    # Soft 18ms attack + smooth exponential decay
    att = np.minimum(1.0, lt / 0.018)
    dec = np.exp(-lt * 2.2)
    tone = (
        0.72 * np.sin(2.0 * np.pi * freq_hz * lt)
        + 0.22 * np.sin(2.0 * np.pi * freq_hz * 2.0 * lt) * np.exp(-lt * 3.5)
        + 0.06 * np.sin(2.0 * np.pi * freq_hz * 3.0 * lt) * np.exp(-lt * 5.0)
    )
    sig = tone * att * dec * gain
    l_g = math.sqrt(0.5 * (1.0 - pan))
    r_g = math.sqrt(0.5 * (1.0 + pan))
    stereo[idx:idx + n, 0] += sig * l_g
    stereo[idx:idx + n, 1] += sig * r_g


def add_page_turn_asmr(stereo: np.ndarray, t_sec: float, sr: int, rng: np.random.Generator, gain: float = 0.06) -> None:
    """Synthesize a crisp yet delicate paper-page-turn ASMR swish."""
    idx = int(t_sec * sr)
    dur_s = 0.42
    n = int(dur_s * sr)
    if idx < 0 or idx >= stereo.shape[0]:
        return
    n = min(n, stereo.shape[0] - idx)
    lt = np.arange(n, dtype=np.float64) / sr

    noise = rng.normal(0.0, 1.0, n)
    # Two-stage paper crispness: warm body (800-2800 Hz) + gentle high paper air (3200-6500 Hz)
    b1, a1 = butter(2, [700.0 / (0.5 * sr), 2600.0 / (0.5 * sr)], btype="band")
    b2, a2 = butter(2, [3000.0 / (0.5 * sr), 6200.0 / (0.5 * sr)], btype="band")
    body = lfilter(b1, a1, noise)
    air = lfilter(b2, a2, noise)

    # Double-peak soft brush envelope (finger lift + page settle)
    env = (
        0.75 * np.exp(-((lt - 0.14) ** 2) / (2 * 0.055 ** 2))
        + 0.45 * np.exp(-((lt - 0.27) ** 2) / (2 * 0.045 ** 2))
    )
    sig = (0.68 * body + 0.32 * air) * env * gain
    # Subtle stereo sweep from right to left like turning a book page
    pan_l = np.linspace(0.45, 0.85, n)
    pan_r = np.linspace(0.85, 0.45, n)
    stereo[idx:idx + n, 0] += sig * pan_l
    stereo[idx:idx + n, 1] += sig * pan_r


def generate_halal_asmr_audio(out_wav: Path, duration: float = DURATION, sr: int = 48000) -> None:
    """Create 60s stereo Halal soundtrack: soft vocal hum + gentle chimes + page-turn ASMR."""
    rng = np.random.default_rng(42)
    n_samples = int(duration * sr)
    t = np.arange(n_samples, dtype=np.float64) / sr

    # Peaceful warm modal chord progression (D - A - G - Em - A - D, soft D3..A3 roots)
    chords = [
        (0.0, 8.5, 146.83),   # D3
        (8.5, 15.7, 164.81),  # E3
        (15.7, 22.9, 196.00), # G3
        (22.9, 30.0, 220.00), # A3
        (30.0, 38.0, 146.83), # D3
        (38.0, 43.0, 196.00), # G3
        (43.0, 49.0, 220.00), # A3
        (49.0, 60.0, 146.83), # D3 resolve
    ]
    hum_l = synthesize_vocal_hum(t, chords, sr)
    # Subtle stereo warmth via gentle complementary fifth/octave breath
    hum_r = synthesize_vocal_hum(t + 0.014, chords, sr)

    # Ultra-soft ASMR evening breeze / paper room tone
    breeze_raw = rng.normal(0.0, 1.0, n_samples)
    bb, ba = butter(2, [220.0 / (0.5 * sr), 950.0 / (0.5 * sr)], btype="band")
    breeze = lfilter(bb, ba, breeze_raw) * (0.010 + 0.004 * np.sin(2.0 * np.pi * 0.11 * t))

    stereo = np.zeros((n_samples, 2), dtype=np.float64)
    stereo[:, 0] = 0.22 * hum_l + breeze
    stereo[:, 1] = 0.22 * hum_r + breeze * 0.95

    # Gentle Nasheed-style pure bell chimes at key story transitions
    chime_events = [
        (0.35, 587.33, -0.25, 0.055),  # D5
        (1.20, 880.00, 0.25, 0.045),   # A5
        (3.55, 739.99, -0.15, 0.055),  # F#5 (book reveal)
        (8.55, 587.33, 0.0, 0.050),    # Story journey start
        (12.15, 659.25, -0.2, 0.042),  # E5
        (15.75, 739.99, 0.2, 0.042),   # F#5
        (19.35, 783.99, -0.2, 0.042),  # G5
        (22.95, 880.00, 0.2, 0.042),   # A5
        (26.55, 587.33, 0.0, 0.048),   # Bedtime warm D5
        (30.10, 880.00, -0.18, 0.055), # Features start
        (30.65, 1174.66, 0.18, 0.040), # D6
        (43.05, 739.99, -0.15, 0.055), # Pricing podium
        (49.05, 587.33, -0.2, 0.055),  # QR closing card
        (49.65, 880.00, 0.2, 0.050),
        (50.25, 1174.66, 0.0, 0.038),
    ]
    for ts, hz, pan, gn in chime_events:
        add_chime(stereo, ts, hz, sr, gain=gn, pan=pan)

    # Tactile page-turn ASMR on every story spread transition
    for ts in [8.42, 12.02, 15.62, 19.22, 22.82, 26.42, 29.92, 42.92, 48.92]:
        add_page_turn_asmr(stereo, ts, sr, rng, gain=0.14)

    # Master fade-in (1.4s) & fade-out (2.8s)
    fade_in_n = int(1.4 * sr)
    fade_out_n = int(2.8 * sr)
    stereo[:fade_in_n] *= np.linspace(0.0, 1.0, fade_in_n)[:, None]
    stereo[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n)[:, None]

    # Soft limiting & normalize cleanly to -2 dBFS peak
    peak = np.max(np.abs(stereo))
    if peak > 1e-6:
        stereo = stereo * (0.78 / peak)

    pcm16 = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())


# ---------------------------------------------------------------------------
# Chrome Headless Layer Renderer (Perfect Arabic shaping + Typography + QR)
# ---------------------------------------------------------------------------

def font_face_css() -> str:
    return f"""
    @font-face {{
      font-family: 'Amiri';
      src: url('{(FONTS_DIR / "Amiri-Bold.ttf").as_uri()}') format('truetype');
      font-weight: 700; font-style: normal;
    }}
    @font-face {{
      font-family: 'Fredoka';
      src: url('{(FONTS_DIR / "Fredoka-SemiBold.ttf").as_uri()}') format('truetype');
      font-weight: 600; font-style: normal;
    }}
    @font-face {{
      font-family: 'Fredoka';
      src: url('{(FONTS_DIR / "Fredoka-Bold.ttf").as_uri()}') format('truetype');
      font-weight: 700; font-style: normal;
    }}
    @font-face {{
      font-family: 'Nunito';
      src: url('{(FONTS_DIR / "Nunito-Medium.ttf").as_uri()}') format('truetype');
      font-weight: 500; font-style: normal;
    }}
    @font-face {{
      font-family: 'Nunito';
      src: url('{(FONTS_DIR / "Nunito-Bold.ttf").as_uri()}') format('truetype');
      font-weight: 700; font-style: normal;
    }}
    @font-face {{
      font-family: 'Nunito';
      src: url('{(FONTS_DIR / "Nunito-ExtraBold.ttf").as_uri()}') format('truetype');
      font-weight: 800; font-style: normal;
    }}
    @font-face {{
      font-family: 'Nunito';
      src: url('{(FONTS_DIR / "Nunito-BoldItalic.ttf").as_uri()}') format('truetype');
      font-weight: 700; font-style: italic;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: transparent; }}
    """


def render_chrome_rgba(html_body: str, extra_css: str = "") -> np.ndarray:
    """Render an HTML/CSS layer in headless Chrome with true alpha transparency."""
    tmp_dir = Path(tempfile.mkdtemp(dir=str(TMP_ROOT)))
    env = os.environ.copy()
    env["TEMP"] = str(TMP_ROOT)
    env["TMP"] = str(TMP_ROOT)
    env["LOCALAPPDATA"] = str(TMP_ROOT)
    html_str = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
{font_face_css()}
{extra_css}
</style></head><body>
{html_body}
</body></html>"""
    try:
        html_file = tmp_dir / "layer.html"
        shot = tmp_dir / "shot.png"
        prof = tmp_dir / "prof"
        html_file.write_text(html_str, encoding="utf-8")
        cmd = [
            CHROME_EXE,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-crash-reporter",
            "--hide-scrollbars",
            "--allow-file-access-from-files",
            "--default-background-color=00000000",
            f"--user-data-dir={prof}",
            "--force-device-scale-factor=1",
            f"--window-size={W},{H}",
            f"--screenshot={shot}",
            html_file.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        im = Image.open(shot).convert("RGBA")
        if im.size != (W, H):
            im = im.resize((W, H), Image.Resampling.LANCZOS)
        return crop_sprite(np.asarray(im, dtype=np.uint8))
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Pre-rendered Chrome Assets (Overlays, Cards, Podium, QR Closing Screen)
# ---------------------------------------------------------------------------

def build_pre_rendered_layers() -> dict:
    print("Rendering typography & illustration overlays via Chrome...")
    layers: dict = {}

    fc_uri = (COVERS_DIR / "front_cover.png").resolve().as_uri()
    qr_in_uri = (HERE / "qrcode_www.amazon.in.png").resolve().as_uri()
    qr_us_uri = (HERE / "qrcode_www.amazon.com.png").resolve().as_uri()

    # 1. Act 1 Top Hook
    layers["act1_brand"] = render_chrome_rgba(f"""
    <div style="width:1080px; padding-top:138px; display:flex; flex-direction:column; align-items:center; text-align:center;">
      <div style="display:inline-flex; align-items:center; gap:14px; background:rgba(255,248,231,0.94); border:2.5px solid #7FB069; border-radius:999px; padding:12px 30px; box-shadow:0 8px 24px rgba(29,53,87,0.10);">
        <div style="width:36px; height:36px;">{CRESCENT_SPROUT_SVG}</div>
        <span style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:28px; color:#1D3557;">Qamar Kids • Tiny Believers Series (Book 1)</span>
      </div>
    </div>
    """)

    layers["act1_headline"] = render_chrome_rgba("""
    <div style="width:1080px; padding-top:245px; display:flex; flex-direction:column; align-items:center; text-align:center; padding-left:64px; padding-right:64px;">
      <div style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:74px; line-height:1.08; color:#1D3557; text-shadow:0 2px 14px rgba(255,248,231,0.95);">
        Big Faith Begins With<br>
        <span style="color:#E07A2E;">Sweet Little Words</span>
      </div>
      <div style="margin-top:22px; font-family:'Nunito',sans-serif; font-weight:700; font-style:italic; font-size:32px; color:#4A627A; background:rgba(255,248,231,0.82); padding:8px 26px; border-radius:999px;">
        Joyful morning-to-bedtime rhymes for toddlers
      </div>
    </div>
    """)

    layers["act1_book_3d"] = render_chrome_rgba(f"""
    <div style="width:1080px; height:1920px; display:flex; flex-direction:column; align-items:center; justify-content:flex-start; padding-top:555px;">
      <div style="position:relative; width:720px; height:720px; transform:perspective(1400px) rotateY(-8deg) rotateX(2deg);">
        <div style="position:absolute; left:-20px; top:14px; width:28px; height:694px; background:linear-gradient(90deg, #CEC3AC, #EAE1CF 65%, #D3C8B2); border-radius:10px 0 0 10px; box-shadow:-12px 24px 48px rgba(29,53,87,0.28);"></div>
        <img src="{fc_uri}" style="width:720px; height:720px; object-fit:cover; border-radius:8px 22px 22px 8px; box-shadow:26px 32px 64px rgba(29,53,87,0.34), 0 0 0 2px rgba(29,53,87,0.08);">
      </div>
    </div>
    """)

    layers["act1_book_footer"] = render_chrome_rgba("""
    <div style="width:1080px; padding-top:1355px; display:flex; flex-direction:column; align-items:center; text-align:center;">
      <div style="background:#1D3557; color:#FFF8E7; border-radius:26px; padding:26px 40px; box-shadow:0 16px 36px rgba(29,53,87,0.26); border:2.5px solid rgba(244,162,97,0.65); max-width:960px;">
        <div style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:48px; color:#F9D29D;">My First Words of Sunnah</div>
        <div style="font-family:'Nunito',sans-serif; font-weight:700; font-size:24px; color:#E8F1F5; margin-top:8px; white-space:nowrap;">
          Ages 2–4 Years • 28 Full-Color Pages • 100% Halal Back-View Art
        </div>
      </div>
    </div>
    """)

    # 2. Act 2: 6 Story Spread Phrase Cards + Top Header
    spreads_meta = [
        ("spread_01_assalamu_alaikum.jpg", "01 • MORNING WAKEUP", "السَّلَامُ عَلَيْكُمْ", "Assalamu Alaikum", "As-sa-laa-mu A-lay-kum", "“Peace be upon you!”",
         "I wave to Mama, smile and say,<br><b>“Assalamu Alaikum!”</b> — what a happy day!"),
        ("spread_02_bismillah.jpg", "02 • BEFORE EATING", "بِسْمِ اللَّهِ", "Bismillah", "Bis-mil-laah", "“In the name of Allah”",
         "Before I take my very first bite,<br>I say <b>“Bismillah!”</b> and eat with my right!"),
        ("spread_03_alhamdulillah.jpg", "03 • GRATEFUL HEART", "الْحَمْدُ لِلَّهِ", "Alhamdulillah", "Al-ham-du-lil-laah", "“All praise and thanks to Allah”",
         "I pat my belly, glad and free,<br><b>“Alhamdulillah!”</b> — thank You, Allah, from me!"),
        ("spread_04_subhanallah.jpg", "04 • WONDERS OF NATURE", "سُبْحَانَ اللَّهِ", "SubhanAllah", "Sub-haa-nal-laah", "“Glory be to Allah”",
         "Bright yellow petals, tall green trees—<br><b>“SubhanAllah!”</b> Allah made all of these!"),
        ("spread_06_jazakallahu_khayran.jpg", "06 • KINDNESS & SHARING", "جَزَاكَ اللَّهُ خَيْرًا", "JazakAllahu Khayran", "Ja-zaa-kal-laa-hu Khay-ran", "“May Allah reward you with goodness”",
         "When someone helps or shares with me,<br><b>“JazakAllahu Khayran!”</b> — I say happily!"),
        ("spread_11_bedtime_dua.jpg", "11 • BEDTIME DUA", "اللَّهُمَّ بِاسْمِكَ أَمُوتُ وَأَحْيَا", "Allahumma Bismika Amutu wa Ahya", "Al-laa-hum-ma Bis-mi-ka A-muu-tu wa Ah-yaa", "“In Your name, O Allah, I sleep and I wake”",
         "I tuck in warm and softly say,<br><b>“Allahumma Bismika Amutu wa Ahya!”</b>"),
    ]

    layers["act2_header"] = render_chrome_rgba(f"""
    <div style="width:1080px; padding-top:124px; display:flex; flex-direction:column; align-items:center; text-align:center;">
      <div style="display:inline-flex; align-items:center; gap:12px; background:#1D3557; color:#FFF8E7; padding:10px 28px; border-radius:999px; font-family:'Fredoka',sans-serif; font-weight:600; font-size:25px; letter-spacing:0.6px; box-shadow:0 6px 18px rgba(29,53,87,0.18);">
        <div style="width:22px; height:22px;">{SPARKLE_SVG}</div>
        <span>INSIDE BOOK 1 • DAWN TO BEDTIME</span>
        <div style="width:22px; height:22px;">{SPARKLE_SVG}</div>
      </div>
      <div style="margin-top:14px; font-family:'Fredoka',sans-serif; font-weight:700; font-size:44px; color:#1D3557;">
        11 Essential Sunnah Words
      </div>
    </div>
    """)

    layers["act2_spreads"] = []
    for idx, (fname, badge, arabic, translit, phon, meaning, rhyme) in enumerate(spreads_meta):
        dots_html = "".join(
            f'<span style="display:inline-block;width:{26 if i==idx else 11}px;height:11px;border-radius:999px;background:{"#E07A2E" if i==idx else "#C9D6CE"};margin:0 5px;"></span>'
            for i in range(len(spreads_meta))
        )
        arabic_size = "56px" if len(arabic) > 22 else "76px"
        translit_size = "36px" if len(translit) > 24 else "48px"
        card_rgba = render_chrome_rgba(f"""
        <div style="width:1080px; height:1920px; position:relative;">
          <!-- Rounded frame outline & shadow around art window (art sits at y=300..1020, x=60..1020) -->
          <div style="position:absolute; left:52px; top:292px; width:976px; height:736px; border-radius:38px; border:8px solid #FFFDF7; box-shadow:0 18px 46px rgba(29,53,87,0.22); pointer-events:none;"></div>
          <div style="position:absolute; left:84px; top:318px; background:rgba(29,53,87,0.88); color:#F9D29D; padding:8px 22px; border-radius:999px; font-family:'Nunito',sans-serif; font-weight:800; font-size:21px; letter-spacing:1.1px; border:1.5px solid rgba(244,162,97,0.7);">
            {badge}
          </div>

          <!-- Lower Sunnah Phrase & Rhyme Card -->
          <div style="position:absolute; left:60px; top:1075px; width:960px; background:#FFFDF7; border-radius:34px; padding:34px 44px 36px; box-shadow:0 16px 42px rgba(29,53,87,0.12); border:2.5px solid rgba(127,176,105,0.42); text-align:center;">
            <div dir="rtl" style="font-family:'Amiri',serif; font-weight:700; font-size:{arabic_size}; line-height:1.35; color:#1D3557;">
              {arabic}
            </div>
            <div style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:{translit_size}; color:#E07A2E; margin-top:4px;">
              {translit}
            </div>
            <div style="font-family:'Nunito',sans-serif; font-weight:700; font-size:25px; color:#4E7A4E; margin-top:4px;">
              ({phon}) • <span style="color:#4A627A;">{meaning}</span>
            </div>
            <div style="width:140px; height:3px; background:linear-gradient(90deg, transparent, #F4A261, transparent); margin:18px auto;"></div>
            <div style="font-family:'Nunito',sans-serif; font-weight:700; font-size:28px; line-height:1.42; color:#1D3557;">
              {rhyme}
            </div>
          </div>

          <!-- Progress Dots -->
          <div style="position:absolute; left:0; top:1690px; width:1080px; text-align:center;">
            {dots_html}
          </div>
        </div>
        """)
        layers["act2_spreads"].append((fname, card_rgba))

    # 3. Act 3: Features (Promo-2 Split Card Aesthetic adapted to 9:16)
    layers["act3_base"] = render_chrome_rgba(f"""
    <div style="width:1080px; height:1920px; position:relative; background:#FAF5E6;">
      <div style="position:absolute; left:0; top:0; width:1080px; height:520px; background:#1D3557; border-bottom-left-radius:46px; border-bottom-right-radius:46px; box-shadow:0 14px 36px rgba(29,53,87,0.22);"></div>
      <div style="position:absolute; left:68px; top:142px; width:944px; text-align:center;">
        <div style="display:inline-flex; align-items:center; gap:10px; border:2px solid #F4A261; border-radius:999px; padding:9px 26px; font-family:'Nunito',sans-serif; font-weight:800; font-size:24px; color:#F9D29D;">
          <div style="width:28px; height:28px;">{CRESCENT_SPROUT_SVG}</div>
          <span>BUILT FOR MUSLIM FAMILIES</span>
        </div>
        <div style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:60px; line-height:1.10; color:#FFFFFF; margin-top:24px;">
          Thoughtfully Crafted<br><span style="color:#F4A261;">From Cover to Cover</span>
        </div>
        <div style="font-family:'Nunito',sans-serif; font-weight:700; font-size:27px; color:#DCE8F2; margin-top:16px;">
          Gentle faith habits from the first morning smile to bedtime dua
        </div>
      </div>
    </div>
    """)

    features = [
        ("#7FB069", "11 Essential Sunnah Words", "Morning-to-bedtime rhymes with phonetic guides for ages 2–4"),
        ("#F4A261", "28 Full-Color Watercolor Pages", "Warm hand-painted 8.5\" × 8.5\" picture book on buttercream paper"),
        ("#4EA8DE", "100% Halal-Compliant Artwork", "Strictly faceless / back-view characters — zero instruments"),
        ("#7FB069", "Authentic Quran & Sahih Hadith", "Dedicated Parent Notes (Page 27) & Page 26 Interactive Review"),
        ("#F4A261", "Paperback & Digital eBook", "Global print (ISBN 978-93-346-6494-2) & Kindle / Google Play"),
    ]
    layers["act3_cards"] = []
    for i, (accent, title, desc) in enumerate(features):
        y_top = 585 + i * 212
        card_rgba = render_chrome_rgba(f"""
        <div style="position:absolute; left:68px; top:{y_top}px; width:944px; height:180px; background:#FFFFFF; border-radius:28px; border:1.5px solid #E5DFCE; border-left:14px solid {accent}; box-shadow:0 12px 30px rgba(29,53,87,0.08); display:flex; align-items:center; gap:28px; padding:0 34px;">
          <div style="width:52px; height:52px; flex-shrink:0;">{CHECK_SVG}</div>
          <div>
            <div style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:35px; color:#1D3557; line-height:1.15;">{title}</div>
            <div style="font-family:'Nunito',sans-serif; font-weight:700; font-size:24px; color:#4A627A; margin-top:8px; line-height:1.3;">{desc}</div>
          </div>
        </div>
        """)
        layers["act3_cards"].append(card_rgba)

    # 4. Act 4: Pricing & Platform Availability (Sage Podium Aesthetic matching Promo 3!)
    layers["act4_podium"] = render_chrome_rgba(f"""
    <div style="width:1080px; height:1920px; position:relative; background:radial-gradient(circle at 50% 34%, #6D9B69 0%, #446E46 48%, #28462F 100%);">
      <!-- Subtle geometric ring watermark -->
      <svg viewBox="0 0 600 600" style="position:absolute; left:-180px; top:160px; width:620px; height:620px; opacity:0.08;">
        <circle cx="300" cy="300" r="220" fill="none" stroke="#FFF8E7" stroke-width="4"/>
        <polygon points="300,50 480,150 480,450 300,550 120,450 120,150" fill="none" stroke="#FFF8E7" stroke-width="4"/>
      </svg>

      <!-- Top Header -->
      <div style="position:absolute; left:0; top:130px; width:1080px; text-align:center;">
        <div style="display:inline-flex; align-items:center; gap:12px; font-family:'Fredoka',sans-serif; font-weight:700; font-size:32px; color:#FFF8E7;">
          <div style="width:42px; height:42px;">{CRESCENT_SPROUT_SVG}</div>
          <span>Qamar Kids • Tiny Believers</span>
        </div>
        <div style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:66px; line-height:1.06; color:#F9D29D; margin-top:16px; text-shadow:0 4px 18px rgba(0,0,0,0.22);">
          My First Words<br><span style="color:#FFFFFF;">of Sunnah</span>
        </div>
      </div>

      <!-- Book on 3D Sage Podium -->
      <div style="position:absolute; left:50%; top:430px; transform:translateX(-50%); width:460px; height:460px; z-index:5;">
        <img src="{fc_uri}" style="width:460px; height:460px; object-fit:cover; border-radius:10px 18px 18px 10px; box-shadow:22px 24px 48px rgba(0,0,0,0.40);">
      </div>

      <!-- Cylindrical Podium -->
      <div style="position:absolute; left:50%; top:845px; transform:translateX(-50%); width:900px; height:760px; border-radius:450px / 75px; background:linear-gradient(90deg, #2B4B31 0%, #568454 26%, #6B9A66 48%, #477149 76%, #24402A 100%); box-shadow:0 -8px 30px rgba(0,0,0,0.25), inset 0 10px 28px rgba(255,248,231,0.18); display:flex; flex-direction:column; align-items:center; padding-top:85px; text-align:center;">
        <div style="position:absolute; top:0; left:0; width:900px; height:140px; border-radius:50%; background:radial-gradient(ellipse at 50% 45%, #79AA72 0%, #578556 68%, #426B44 100%); border-bottom:2px solid rgba(255,248,231,0.25);"></div>

        <div style="position:relative; z-index:4; width:820px; display:flex; flex-direction:column; align-items:center;">
          <div style="background:#1D3557; color:#F9D29D; font-family:'Fredoka',sans-serif; font-weight:700; font-size:24px; padding:8px 26px; border-radius:999px; border:1.5px solid #F4A261;">
            PAPERBACK EDITION
          </div>
          <div style="display:flex; align-items:baseline; justify-content:center; gap:14px; margin-top:12px;">
            <span style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:108px; line-height:0.95; color:#FFFFFF; text-shadow:0 4px 16px rgba(0,0,0,0.22);">₹299</span>
            <span style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:52px; color:#FFF8E7;">/ $9.99 USD</span>
          </div>
          <div style="margin-top:14px; background:rgba(255,248,231,0.16); border:1.5px solid rgba(255,248,231,0.35); border-radius:999px; padding:10px 30px; font-family:'Nunito',sans-serif; font-weight:800; font-size:28px; color:#F9D29D;">
            Digital eBook: ₹149 / $2.99
          </div>

          <div style="margin-top:34px; font-family:'Nunito',sans-serif; font-weight:700; font-size:23px; color:#E4F0DF;">
            Written &amp; Published by J. Mohamed Ibrahim (Qamar Kids)
          </div>
          <div style="margin-top:6px; font-family:'Nunito',sans-serif; font-weight:700; font-style:italic; font-size:22px; color:#DCECD6;">
            ISBN 978-93-346-6494-2 • Available Worldwide
          </div>

          <div style="margin-top:32px; display:flex; flex-wrap:wrap; justify-content:center; gap:16px;">
            <div style="display:inline-flex; align-items:center; gap:10px; background:rgba(255,248,231,0.16); border:1.5px solid rgba(255,248,231,0.40); border-radius:999px; padding:12px 24px; font-family:'Fredoka',sans-serif; font-weight:600; font-size:24px; color:#FFFFFF;">
              <div style="width:32px; height:32px;">{AMAZON_SVG}</div><span>Amazon KDP</span>
            </div>
            <div style="display:inline-flex; align-items:center; gap:10px; background:rgba(255,248,231,0.16); border:1.5px solid rgba(255,248,231,0.40); border-radius:999px; padding:12px 24px; font-family:'Fredoka',sans-serif; font-weight:600; font-size:24px; color:#FFFFFF;">
              <div style="width:32px; height:32px;">{GPLAY_SVG}</div><span>Google Play Books</span>
            </div>
            <div style="display:inline-flex; align-items:center; gap:10px; background:rgba(255,248,231,0.16); border:1.5px solid rgba(255,248,231,0.40); border-radius:999px; padding:12px 24px; font-family:'Fredoka',sans-serif; font-weight:600; font-size:24px; color:#FFFFFF;">
              <div style="width:32px; height:32px;">{INGRAM_SVG}</div><span>IngramSpark</span>
            </div>
          </div>
        </div>
      </div>
    </div>
    """)

    # 5. Act 5: Closing QR Codes & Physical Order Contact (49s - 60s)
    layers["act5_closing"] = render_chrome_rgba(f"""
    <div style="width:1080px; height:1920px; position:relative; background:#FAF5E6;">
      <!-- Top Deep Navy Banner -->
      <div style="position:absolute; left:0; top:0; width:1080px; height:360px; background:#1D3557; border-bottom-left-radius:42px; border-bottom-right-radius:42px; display:flex; align-items:center; justify-content:center; gap:30px; padding:70px 64px 20px;">
        <img src="{fc_uri}" style="width:168px; height:168px; object-fit:cover; border-radius:14px; box-shadow:0 12px 28px rgba(0,0,0,0.35); border:2px solid rgba(255,248,231,0.4);">
        <div>
          <div style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:52px; color:#F9D29D; line-height:1.08;">Order Your Copy Today!</div>
          <div style="font-family:'Fredoka',sans-serif; font-weight:600; font-size:32px; color:#FFFFFF; margin-top:8px;">My First Words of Sunnah</div>
          <div style="font-family:'Nunito',sans-serif; font-weight:700; font-size:22px; color:#CFE0EE; margin-top:6px;">Scan to Order on Amazon • Ages 2–4 Years</div>
        </div>
      </div>

      <!-- Two Large Crisp QR Cards -->
      <div style="position:absolute; left:64px; top:410px; width:952px; display:flex; justify-content:space-between; gap:28px;">
        <!-- India Amazon.in QR -->
        <div style="width:462px; background:#FFFFFF; border-radius:32px; padding:28px 26px 30px; border:3px solid #F4A261; box-shadow:0 14px 36px rgba(29,53,87,0.10); display:flex; flex-direction:column; align-items:center; text-align:center;">
          <div style="background:#FFF3E2; border:1.5px solid #F4A261; color:#1D3557; font-family:'Fredoka',sans-serif; font-weight:700; font-size:25px; padding:8px 22px; border-radius:999px;">
            INDIA • KINDLE eBOOK
          </div>
          <div style="margin-top:20px; padding:16px; background:#FFFFFF; border-radius:20px; border:2px solid #EAE4D3;">
            <img src="{qr_in_uri}" style="width:330px; height:330px; image-rendering:pixelated; display:block;">
          </div>
          <div style="margin-top:18px; font-family:'Fredoka',sans-serif; font-weight:700; font-size:40px; color:#E07A2E;">₹149</div>
          <div style="margin-top:4px; font-family:'Nunito',sans-serif; font-weight:800; font-size:21px; color:#1D3557;">amazon.in/dp/B0HX4H6CPP</div>
        </div>

        <!-- US/Global Amazon.com QR -->
        <div style="width:462px; background:#FFFFFF; border-radius:32px; padding:28px 26px 30px; border:3px solid #7FB069; box-shadow:0 14px 36px rgba(29,53,87,0.10); display:flex; flex-direction:column; align-items:center; text-align:center;">
          <div style="background:#EBF5E6; border:1.5px solid #7FB069; color:#1D3557; font-family:'Fredoka',sans-serif; font-weight:700; font-size:25px; padding:8px 22px; border-radius:999px;">
            US / GLOBAL • PAPERBACK
          </div>
          <div style="margin-top:20px; padding:16px; background:#FFFFFF; border-radius:20px; border:2px solid #EAE4D3;">
            <img src="{qr_us_uri}" style="width:330px; height:330px; image-rendering:pixelated; display:block;">
          </div>
          <div style="margin-top:18px; font-family:'Fredoka',sans-serif; font-weight:700; font-size:40px; color:#4E7A4E;">$9.99 USD</div>
          <div style="margin-top:4px; font-family:'Nunito',sans-serif; font-weight:800; font-size:21px; color:#1D3557;">amazon.com/dp/9334664940</div>
        </div>
      </div>

      <!-- Direct Physical Order & Contact Card -->
      <div style="position:absolute; left:64px; top:1120px; width:952px; background:#1D3557; border-radius:34px; padding:34px 42px; border:3px solid #F4A261; box-shadow:0 18px 44px rgba(29,53,87,0.22); text-align:center;">
        <div style="font-family:'Nunito',sans-serif; font-weight:800; font-size:24px; letter-spacing:1.2px; color:#F4A261;">
          DIRECT PHYSICAL ORDERS • BULK &amp; GIFT INQUIRIES
        </div>
        <div style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:42px; color:#FFFFFF; margin-top:10px;">
          J. Mohamed Ibrahim (Author) — Qamar Kids
        </div>
        <div style="margin-top:24px; display:flex; flex-direction:column; align-items:center; gap:14px;">
          <div style="display:inline-flex; align-items:center; gap:14px; background:rgba(255,248,231,0.12); border:1.5px solid rgba(255,248,231,0.28); border-radius:999px; padding:12px 36px; font-family:'Fredoka',sans-serif; font-weight:700; font-size:36px; color:#F9D29D;">
            <div style="width:32px; height:32px; flex-shrink:0;">{PHONE_SVG}</div>
            <span>(+91) 6369718561</span>
          </div>
          <div style="display:inline-flex; align-items:center; gap:14px; background:rgba(255,248,231,0.12); border:1.5px solid rgba(255,248,231,0.28); border-radius:999px; padding:12px 36px; font-family:'Nunito',sans-serif; font-weight:800; font-size:32px; color:#FFFFFF;">
            <div style="width:32px; height:32px; flex-shrink:0;">{MAIL_SVG}</div>
            <span>ibrahimrasith@gmail.com</span>
          </div>
        </div>
        <div style="margin-top:22px; font-family:'Nunito',sans-serif; font-weight:700; font-size:23px; color:#CFE0EE;">
          Paperback Price (India Direct): ₹299 • ISBN 978-93-346-6494-2 • Madurai, TN
        </div>
      </div>

      <!-- Subtle Safe-Zone Tagline -->
      <div style="position:absolute; left:0; top:1675px; width:1080px; text-align:center; font-family:'Nunito',sans-serif; font-weight:700; font-style:italic; font-size:25px; color:#5A6F62;">
        Qamar Kids — Growing Little Hearts with Faith &amp; Joy
      </div>
    </div>
    """)

    return layers


# ---------------------------------------------------------------------------
# Frame-by-frame Video Streamer -> FFmpeg
# ---------------------------------------------------------------------------

def draw_sparkles(canvas: np.ndarray, t: float) -> None:
    """Overlay soft floating golden/cream light sparkles directly in small ROI patches."""
    seeds = [
        (130, 0.08, 13, (244, 162, 97)),
        (290, 0.12, 10, (127, 176, 105)),
        (460, 0.06, 15, (249, 210, 157)),
        (680, 0.10, 11, (78, 168, 222)),
        (860, 0.09, 14, (244, 162, 97)),
        (960, 0.07, 10, (255, 248, 231)),
    ]
    for idx, (bx, spd, rad, col) in enumerate(seeds):
        cy = int(1850 - ((t * 140 * (0.7 + spd * 4) + idx * 310) % 1750))
        cx = int(bx + 26 * math.sin(t * 1.4 + idx))
        y0, y1 = max(0, cy - rad), min(H, cy + rad + 1)
        x0, x1 = max(0, cx - rad), min(W, cx + rad + 1)
        if y1 <= y0 or x1 <= x0:
            continue
        yy, xx = np.ogrid[y0 - cy:y1 - cy, x0 - cx:x1 - cx]
        r2 = xx * xx + yy * yy
        glow = np.clip(1.0 - np.sqrt(r2) / rad, 0.0, 1.0) ** 1.6
        strength = (0.45 + 0.25 * math.sin(t * 2.5 + idx)) * glow[:, :, None]
        patch = canvas[y0:y1, x0:x1].astype(np.float32)
        c_arr = np.array(col, dtype=np.float32)[None, None, :]
        canvas[y0:y1, x0:x1] = np.clip(c_arr * strength + patch * (1.0 - strength), 0, 255).astype(np.uint8)


def build_video() -> None:
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    run_tmp = Path(tempfile.mkdtemp(dir=str(TMP_ROOT)))
    try:
        wav_path = run_tmp / "soundtrack.wav"
        print("Synthesizing 60s Halal ASMR & Nasheed-chime soundtrack...")
        generate_halal_asmr_audio(wav_path, duration=DURATION, sr=48000)

        layers = build_pre_rendered_layers()

        # Preload source illustrations
        bg_botanical = Image.open(COVERS_RAW / "back_cover_art.jpg").convert("RGB")
        spread_imgs = {}
        for fname, _ in layers["act2_spreads"]:
            spread_imgs[fname] = Image.open(INTERIOR_RAW / fname).convert("RGB")

        # Prepare rounded mask for Act 2 art window (960 x 720)
        art_w, art_h = 960, 720
        mask_pil = Image.new("L", (art_w, art_h), 0)
        ImageDraw.Draw(mask_pil).rounded_rectangle((0, 0, art_w - 1, art_h - 1), radius=34, fill=255)
        art_mask = (np.asarray(mask_pil, dtype=np.float32) / 255.0)[:, :, None]

        # Pre-extract full-screen RGB bases for Acts 3, 4, 5
        act3_base_rgb = np.ascontiguousarray(layers["act3_base"][2][:, :, :3])
        act4_podium_rgb = np.ascontiguousarray(layers["act4_podium"][2][:, :, :3])
        act5_closing_rgb = np.ascontiguousarray(layers["act5_closing"][2][:, :, :3])

        cream_base = np.full((H, W, 3), (250, 245, 230), dtype=np.uint8)

        print(f"Streaming {TOTAL_FRAMES} frames ({W}x{H} @ {FPS}fps) to FFmpeg...")
        ffmpeg_cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}",
            "-r", str(FPS),
            "-i", "pipe:0",
            "-i", str(wav_path),
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            str(OUT_MP4),
        ]
        ffmpeg_log = run_tmp / "ffmpeg.log"
        ffmpeg_err_f = open(ffmpeg_log, "wb")
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=ffmpeg_err_f)

        assert proc.stdin is not None
        spread_schedule = [
            (8.5, 12.1, 0),
            (12.1, 15.7, 1),
            (15.7, 19.3, 2),
            (19.3, 22.9, 3),
            (22.9, 26.5, 4),
            (26.5, 30.0, 5),
        ]

        # Static pre-bake for settled Act 3 (after all 5 cards settle) & Act 5
        act3_settled_rgb = act3_base_rgb.copy()
        for card in layers["act3_cards"]:
            composite_sprite(act3_settled_rgb, card, 1.0, 0, 0)
        act5_settled_bytes = act5_closing_rgb.tobytes()

        for fidx in range(TOTAL_FRAMES):
            t = fidx / FPS
            frame = cream_base.copy()

            # ---------------- ACT 1 (0.0s - 8.5s): Hook & Book Reveal ----------------
            if t < 9.1:
                act1_alpha = 1.0 if t < 8.4 else fade_out(t, 8.4, 9.1)
                bg_crop = ken_burns_crop(bg_botanical, W, H, t / 9.0, 1.0, 1.07, (0.5, 0.5), (0.45, 0.55))
                frame = (bg_crop.astype(np.float32) * 0.34 + cream_base.astype(np.float32) * 0.66).astype(np.uint8)
                draw_sparkles(frame, t)

                a_brand = ramp(t, 0.15, 0.75) * act1_alpha
                dy_brand = int((1.0 - ramp(t, 0.15, 0.75)) * -30)
                composite_sprite(frame, layers["act1_brand"], a_brand, 0, dy_brand)

                a_head = ramp(t, 0.45, 1.15) * act1_alpha
                dy_head = int((1.0 - ramp(t, 0.45, 1.15)) * 40)
                composite_sprite(frame, layers["act1_headline"], a_head, 0, dy_head)

                if t >= 2.8:
                    p_book = ramp(t, 2.8, 3.8)
                    hover_y = int(10.0 * math.sin((t - 2.8) * 1.9))
                    dy_book = int((1.0 - p_book) * 110) + hover_y
                    composite_sprite(frame, layers["act1_book_3d"], p_book * act1_alpha, 0, dy_book)

                    p_foot = ramp(t, 3.5, 4.3)
                    dy_foot = int((1.0 - p_foot) * 45)
                    composite_sprite(frame, layers["act1_book_footer"], p_foot * act1_alpha, 0, dy_foot)

            # ---------------- ACT 2 (8.5s - 30.0s): Illustrated Sunnah Journey ----------------
            if 8.4 <= t < 30.6:
                bg_crop2 = ken_burns_crop(bg_botanical, W, H, (t - 8.4) / 22.0, 1.02, 1.10, (0.4, 0.6), (0.5, 0.5))
                act2_layer = (bg_crop2.astype(np.float32) * 0.20 + cream_base.astype(np.float32) * 0.80).astype(np.uint8)
                draw_sparkles(act2_layer, t)
                composite_sprite(act2_layer, layers["act2_header"], ramp(t, 8.5, 9.0))

                for ts0, ts1, s_idx in spread_schedule:
                    if ts0 - 0.5 <= t <= ts1 + 0.5:
                        fname, card_sprite = layers["act2_spreads"][s_idx]
                        in_a = ramp(t, ts0 - 0.2, ts0 + 0.45)
                        out_a = 1.0 if t < ts1 - 0.35 else fade_out(t, ts1 - 0.35, ts1 + 0.35)
                        sa = in_a * out_a
                        if sa > 0.01:
                            prog = clamp01((t - ts0) / (ts1 - ts0))
                            pan_dir = (0.72, 0.98) if s_idx % 2 == 0 else (0.98, 0.72)
                            art_rgb = ken_burns_crop(spread_imgs[fname], art_w, art_h, prog, 1.24, 1.35, pan_dir, (0.45, 0.55))
                            roi = act2_layer[300:300 + art_h, 60:60 + art_w].astype(np.float32)
                            blended_art = art_rgb.astype(np.float32) * (art_mask * sa) + roi * (1.0 - art_mask * sa)
                            act2_layer[300:300 + art_h, 60:60 + art_w] = np.clip(blended_art, 0, 255).astype(np.uint8)
                            slide_y = int((1.0 - ramp(t, ts0 - 0.1, ts0 + 0.45)) * 28)
                            composite_sprite(act2_layer, card_sprite, sa, 0, slide_y)

                if t < 9.1:
                    blend = ramp(t, 8.4, 9.1)
                    frame = np.clip(act2_layer.astype(np.float32) * blend + frame.astype(np.float32) * (1.0 - blend), 0, 255).astype(np.uint8)
                else:
                    frame = act2_layer

            # ---------------- ACT 3 (30.0s - 43.0s): Book 1 Features ----------------
            if 29.8 <= t < 43.6:
                if t >= 33.1:
                    act3_layer = act3_settled_rgb
                else:
                    act3_layer = act3_base_rgb.copy()
                    for idx, card in enumerate(layers["act3_cards"]):
                        ct0 = 30.35 + idx * 0.55
                        if t >= ct0:
                            ca = ramp(t, ct0, ct0 + 0.50)
                            dx = int((1.0 - ca) * 70)
                            composite_sprite(act3_layer, card, ca, dx, 0)

                if t < 30.6:
                    blend = ramp(t, 29.8, 30.6)
                    frame = np.clip(act3_layer.astype(np.float32) * blend + frame.astype(np.float32) * (1.0 - blend), 0, 255).astype(np.uint8)
                else:
                    frame = act3_layer

            # ---------------- ACT 4 (43.0s - 49.0s): Pricing & Platforms Podium ----------------
            if 42.8 <= t < 49.6:
                act4_layer = act4_podium_rgb.copy()
                draw_sparkles(act4_layer, t)
                if t < 43.6:
                    blend = ramp(t, 42.8, 43.6)
                    frame = np.clip(act4_layer.astype(np.float32) * blend + frame.astype(np.float32) * (1.0 - blend), 0, 255).astype(np.uint8)
                else:
                    frame = act4_layer

            # ---------------- ACT 5 (49.0s - 60.0s): Closing QR Codes & Physical Order Contact ----------------
            if t >= 48.8:
                if 49.6 <= t < 59.3:
                    proc.stdin.write(act5_settled_bytes)
                    if fidx % 150 == 0:
                        print(f"  Rendered frame {fidx}/{TOTAL_FRAMES} ({t:.1f}s)")
                    continue
                act5_layer = act5_closing_rgb
                if t < 49.6:
                    blend = ramp(t, 48.8, 49.6)
                    frame = np.clip(act5_layer.astype(np.float32) * blend + frame.astype(np.float32) * (1.0 - blend), 0, 255).astype(np.uint8)
                else:
                    end_fade = fade_out(t, 59.3, 60.0)
                    frame = np.clip(act5_layer.astype(np.float32) * end_fade + cream_base.astype(np.float32) * (1.0 - end_fade), 0, 255).astype(np.uint8)

            proc.stdin.write(frame.tobytes())
            if fidx % 150 == 0:
                print(f"  Rendered frame {fidx}/{TOTAL_FRAMES} ({t:.1f}s)")

        proc.stdin.close()
        ret = proc.wait()
        ffmpeg_err_f.close()
        if ret != 0:
            stderr_out = ffmpeg_log.read_text(encoding="utf-8", errors="replace")
            raise RuntimeError(f"FFmpeg exited with code {ret}:\n{stderr_out}")
        print(f"Video saved successfully: {OUT_MP4} ({OUT_MP4.stat().st_size / (1024*1024):.2f} MB)")
    finally:
        shutil.rmtree(run_tmp, ignore_errors=True)


if __name__ == "__main__":
    build_video()
