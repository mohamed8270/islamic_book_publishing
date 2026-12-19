import base64
import html
import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
FONTS_DIR = ROOT / "fonts"
COVERS_DIR = ROOT / "covers"
COVERS_RAW = COVERS_DIR / "raw_art"
INTERIOR_DIR = ROOT / "interior_images"
INTERIOR_RAW = INTERIOR_DIR / "raw_art"
PRINT_DIR = ROOT / "print_ready"

CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# Exact KDP 300 DPI dimensions for 8.5" x 8.5" trim + 0.125" bleed
PAGE_W = 2588  # 8.625" * 300
PAGE_H = 2625  # 8.75"  * 300
SPREAD_W = 5175  # 17.25" * 300
SPREAD_H = 2625  # 8.75"  * 300
SPINE_W = 19  # ~0.063" for 28 white-paper pages
FULL_WRAP_W = PAGE_W + SPINE_W + PAGE_W  # 5195 px (~17.316" * 300)

import re

GOOGLE_FONTS_CSS_URL = (
    "https://fonts.googleapis.com/css2?"
    "family=Fredoka:wght@600;700&"
    "family=Nunito:ital,wght@0,500;0,700;0,800;1,700&"
    "family=Amiri:wght@700&display=swap"
)

FONT_KEYS = [
    ("Amiri", "normal", "700", "Amiri-Bold.ttf"),
    ("Fredoka", "normal", "600", "Fredoka-SemiBold.ttf"),
    ("Fredoka", "normal", "700", "Fredoka-Bold.ttf"),
    ("Nunito", "normal", "500", "Nunito-Medium.ttf"),
    ("Nunito", "normal", "700", "Nunito-Bold.ttf"),
    ("Nunito", "normal", "800", "Nunito-ExtraBold.ttf"),
    ("Nunito", "italic", "700", "Nunito-BoldItalic.ttf"),
]

QURAN_CRESCENT_SPROUT_SVG = """
<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
  <!-- Crescent Moon -->
  <path d="M74 20 C46 20 26 42 26 68 C26 94 46 112 74 112 C56 104 48 88 48 66 C48 44 56 28 74 20 Z"
        fill="#F4A261" stroke="#1D3557" stroke-width="3" stroke-linejoin="round"/>
  <!-- Sprouting Leaf -->
  <path d="M62 76 C62 58 76 46 94 46 C94 64 80 78 62 76 Z"
        fill="#7FB069" stroke="#1D3557" stroke-width="2.5" stroke-linejoin="round"/>
  <path d="M62 76 C70 64 82 56 90 50" fill="none" stroke="#1D3557" stroke-width="2" stroke-linecap="round"/>
  <path d="M62 76 L62 90" fill="none" stroke="#1D3557" stroke-width="2.5" stroke-linecap="round"/>
  <!-- Two Tiny Stars -->
  <path d="M84 26 L86.5 31.5 L92 34 L86.5 36.5 L84 42 L81.5 36.5 L76 34 L81.5 31.5 Z" fill="#4EA8DE"/>
  <path d="M98 42 L99.8 45.5 L103.5 47.2 L99.8 49 L98 52.5 L96.2 49 L92.5 47.2 L96.2 45.5 Z" fill="#F4A261"/>
</svg>
"""

SPREADS = [
    {
        "num": 1,
        "slug": "spread_01_assalamu_alaikum",
        "pages": (4, 5),
        "title": "Assalamu Alaikum",
        "arabic": "السَّلَامُ عَلَيْكُمْ",
        "phonetic": "As-sa-laa-mu A-lay-kum",
        "meaning": '"Peace be upon you!"',
        "badge_color": "#E8F4F8",
        "badge_border": "#4EA8DE",
        "highlight_color": "#2A7FAF",
        "rhyme": [
            "I wake up early, stretch up tall,",
            "And pad-pad-pad right down the hall.",
            "I wave to Mama, smile and say,",
            '<strong>"Assalamu Alaikum!"</strong> — what a happy day!',
        ],
    },
    {
        "num": 2,
        "slug": "spread_02_bismillah",
        "pages": (6, 7),
        "title": "Bismillah",
        "arabic": "بِسْمِ اللَّهِ",
        "phonetic": "Bis-mil-laah",
        "meaning": '"In the name of Allah"',
        "badge_color": "#FFF2E2",
        "badge_border": "#F4A261",
        "highlight_color": "#D97A2B",
        "rhyme": [
            "Warm porridge steaming in my bowl,",
            "Sweet dates and fruit to make me whole.",
            "Before I take my very first bite,",
            'I say <strong>"Bismillah!"</strong> and eat with my right!',
        ],
    },
    {
        "num": 3,
        "slug": "spread_03_alhamdulillah",
        "pages": (8, 9),
        "title": "Alhamdulillah",
        "arabic": "الْحَمْدُ لِلَّهِ",
        "phonetic": "Al-ham-du-lil-laah",
        "meaning": '"All praise and thanks to Allah"',
        "badge_color": "#EDF6EA",
        "badge_border": "#7FB069",
        "highlight_color": "#4F8339",
        "rhyme": [
            "My tummy's full, my bowl is clean,",
            "The yummiest breakfast I have seen!",
            "I pat my belly, glad and free,",
            '<strong>"Alhamdulillah!"</strong> — thank You, Allah, from me!',
        ],
    },
    {
        "num": 4,
        "slug": "spread_04_subhanallah",
        "pages": (10, 11),
        "title": "SubhanAllah",
        "arabic": "سُبْحَانَ اللَّهِ",
        "phonetic": "Sub-haa-nal-laah",
        "meaning": '"Glory be to Allah"',
        "badge_color": "#E8F4F8",
        "badge_border": "#4EA8DE",
        "highlight_color": "#2A7FAF",
        "rhyme": [
            "Out in the garden, look up high!",
            "Fluffy white clouds drift through the sky.",
            "Bright yellow petals, tall green trees—",
            '<strong>"SubhanAllah!"</strong> Allah made all of these!',
        ],
    },
    {
        "num": 5,
        "slug": "spread_05_mashaallah",
        "pages": (12, 13),
        "title": "MashaAllah",
        "arabic": "مَا شَاءَ اللَّهُ",
        "phonetic": "Maa-shaa-Al-laah",
        "meaning": '"Allah has willed it!"',
        "badge_color": "#FFF2E2",
        "badge_border": "#F4A261",
        "highlight_color": "#D97A2B",
        "rhyme": [
            "My sister built a tower high,",
            "With wooden blocks that reach the sky!",
            "I clap my hands and cheer out loud,",
            '<strong>"MashaAllah!"</strong> — she stands so proud!',
        ],
    },
    {
        "num": 6,
        "slug": "spread_06_jazakallahu_khayran",
        "pages": (14, 15),
        "title": "JazakAllahu Khayran",
        "arabic": "جَزَاكَ اللَّهُ خَيْرًا",
        "phonetic": "Ja-zaa-kal-laa-hu Khay-ran",
        "meaning": '"May Allah reward you with goodness"',
        "badge_color": "#EDF6EA",
        "badge_border": "#7FB069",
        "highlight_color": "#4F8339",
        "rhyme": [
            "My friend shares crayons, red and blue,",
            "A sparkly green and yellow too.",
            "When someone helps or shares with me,",
            '<strong>"JazakAllahu Khayran!"</strong> — I say happily!',
        ],
    },
    {
        "num": 7,
        "slug": "spread_07_yarhamukallah",
        "pages": (16, 17),
        "title": "YarhamukAllah",
        "arabic": "يَرْحَمُكَ اللَّهُ",
        "phonetic": "Yar-ha-mu-kal-laah",
        "meaning": '"May Allah have mercy on you"',
        "badge_color": "#E8F4F8",
        "badge_border": "#4EA8DE",
        "highlight_color": "#2A7FAF",
        "rhyme": [
            "Ah-choo! A tickle in my nose!",
            "I cover up, and out it goes!",
            'I say <strong>"Alhamdulillah!"</strong> right away—',
            '<strong>"YarhamukAllah!"</strong> my parents say!',
        ],
    },
    {
        "num": 8,
        "slug": "spread_08_astaghfirullah",
        "pages": (18, 19),
        "title": "Astaghfirullah",
        "arabic": "أَسْتَغْفِرُ اللَّهَ",
        "phonetic": "As-tagh-fi-rul-laah",
        "meaning": '"I ask Allah for forgiveness"',
        "badge_color": "#FFF2E2",
        "badge_border": "#F4A261",
        "highlight_color": "#D97A2B",
        "rhyme": [
            "Oh no! I knocked my cup of juice,",
            "And let a grumpy grumble loose!",
            "I take a breath and grab a towel—",
            '<strong>"Astaghfirullah!"</strong> — goodbye, little scowl!',
        ],
    },
    {
        "num": 9,
        "slug": "spread_09_inshaallah",
        "pages": (20, 21),
        "title": "InshaAllah",
        "arabic": "إِنْ شَاءَ اللَّهُ",
        "phonetic": "In-shaa-Al-laah",
        "meaning": '"If Allah wills"',
        "badge_color": "#EDF6EA",
        "badge_border": "#7FB069",
        "highlight_color": "#4F8339",
        "rhyme": [
            '"Tomorrow, can we feed the ducks,',
            'And ride our bikes and play with trucks?"',
            "Baba hugs me tight and smiles my way:",
            '<strong>"InshaAllah!"</strong> — if Allah wills, we\'ll play!',
        ],
    },
    {
        "num": 10,
        "slug": "spread_10_allahu_akbar",
        "pages": (22, 23),
        "title": "Allahu Akbar",
        "arabic": "اللَّهُ أَكْبَرُ",
        "phonetic": "Al-laa-hu Ak-bar",
        "meaning": '"Allah is the Greatest"',
        "badge_color": "#FFF2E2",
        "badge_border": "#F4A261",
        "highlight_color": "#D97A2B",
        "rhyme": [
            "The evening Adhan softly sings,",
            "A peaceful hush the sunset brings.",
            "I unroll my tiny prayer mat near—",
            '<strong>"Allahu Akbar!"</strong> — Allah is always here!',
        ],
    },
    {
        "num": 11,
        "slug": "spread_11_bedtime_dua",
        "pages": (24, 25),
        "title": "Allahumma Bismika Amutu wa Ahya",
        "arabic": "اللَّهُمَّ بِاسْمِكَ أَمُوتُ وَأَحْيَا",
        "phonetic": "Al-laa-hum-ma Bis-mi-ka A-moo-tu wa Ah-yaa",
        "meaning": '"In Your name, O Allah, I sleep and I wake"',
        "badge_color": "#EAEFF7",
        "badge_border": "#1D3557",
        "highlight_color": "#1D3557",
        "rhyme": [
            "The silver crescent climbs the sky,",
            "While twinkling stars float gently by.",
            "I tuck in warm and softly say,",
            '<strong>"Allahumma Bismika Amutu wa Ahya!"</strong>',
        ],
    },
]


def ensure_fonts() -> None:
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    missing = [item for item in FONT_KEYS if not (FONTS_DIR / item[3]).exists() or (FONTS_DIR / item[3]).stat().st_size < 1000]
    if not missing:
        return
    css = urllib.request.urlopen(GOOGLE_FONTS_CSS_URL, timeout=15).read().decode("utf-8")
    blocks = re.findall(r"@font-face\s*\{([^}]*)\}", css, flags=re.DOTALL)
    parsed = {}
    for blk in blocks:
        fam = re.search(r"font-family:\s*'([^']+)'", blk)
        sty = re.search(r"font-style:\s*(\w+)", blk)
        wgt = re.search(r"font-weight:\s*(\d+)", blk)
        src = re.search(r"src:\s*url\(([^)]+)\)", blk)
        if fam and sty and wgt and src:
            parsed[(fam.group(1), sty.group(1), wgt.group(1))] = src.group(1)
    for fam, sty, wgt, fname in missing:
        url = parsed[(fam, sty, wgt)]
        print(f"Downloading font {fname}...")
        urllib.request.urlretrieve(url, FONTS_DIR / fname)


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
    html, body {{ width: 100%; height: 100%; overflow: hidden; background: #FAF5E6; }}
    """


def img_data_uri(path: Path) -> str:
    return path.resolve().as_uri()


def render_html_to_png(html_body: str, width: int, height: int, out_path: Path, transparent: bool = False) -> None:
    import shutil
    import time

    TMP_BUILD_DIR = ROOT / "_tmp_build"
    TMP_BUILD_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["TEMP"] = str(TMP_BUILD_DIR)
    env["TMP"] = str(TMP_BUILD_DIR)
    env["LOCALAPPDATA"] = str(TMP_BUILD_DIR)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"  Rendering {out_path.name}...", flush=True)
    last_err = ""
    for attempt in range(3):
        tmp_dir = Path(tempfile.mkdtemp(dir=str(TMP_BUILD_DIR)))
        try:
            html_file = tmp_dir / "page.html"
            raw_shot = tmp_dir / "shot.png"
            profile_dir = tmp_dir / "chrome_profile"
            html_file.write_text(html_body, encoding="utf-8")
            exe = CHROME_EXE if attempt < 2 else r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
            cmd = [
                exe,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-crash-reporter",
                "--hide-scrollbars",
                "--allow-file-access-from-files",
                f"--user-data-dir={profile_dir}",
                "--force-device-scale-factor=1",
                f"--window-size={width},{height}",
                f"--screenshot={raw_shot}",
            ]
            if transparent:
                cmd.append("--default-background-color=00000000")
            cmd.append(html_file.as_uri())
            proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
            if proc.returncode == 0 and raw_shot.exists() and raw_shot.stat().st_size > 500:
                try:
                    im = Image.open(raw_shot).convert("RGBA" if transparent else "RGB")
                    if im.size != (width, height):
                        im = im.resize((width, height), Image.Resampling.LANCZOS)
                    im.save(out_path, "PNG", dpi=(300, 300))
                    return
                except Exception as exc:
                    last_err = repr(exc)
            else:
                last_err = f"rc={proc.returncode} size={raw_shot.stat().st_size if raw_shot.exists() else 0} stderr={proc.stderr[-250:]}"
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)
        time.sleep(1.0)
    raise RuntimeError(f"Failed to render {out_path} after 3 attempts: {last_err}")


def prepare_seamless_spread_bg(raw_jpg: Path) -> Image.Image:
    """
    Scale 1376x768 spread image proportionally to 4703x2625, align to right of 5175x2625
    buttercream canvas, preserve bottom-left leaf wisps cleanly, and blend any center hairline.
    """
    src = Image.open(raw_jpg).convert("RGB")
    scaled_w = round(src.width * (SPREAD_H / src.height))
    scaled = src.resize((scaled_w, SPREAD_H), Image.Resampling.LANCZOS)

    # Sample background buttercream color from upper-left clean area
    bg_sample = scaled.getpixel((120, 120))
    canvas = Image.new("RGB", (SPREAD_W, SPREAD_H), bg_sample)

    x_offset = SPREAD_W - scaled_w  # ~472 px

    # Create smooth alpha mask for scaled image so left edge blends seamlessly
    mask = Image.new("L", (scaled_w, SPREAD_H), 255)
    draw = ImageDraw.Draw(mask)
    fade_px = 180
    for x in range(fade_px):
        alpha = int(255 * (x / fade_px))
        draw.line([(x, 0), (x, SPREAD_H)], fill=alpha)
    canvas.paste(scaled, (x_offset, 0), mask)

    # Copy the tiny bottom-left leaf wisps cleanly to the true bottom-left corner
    # (from scaled x: 0..380, y: 2050..2625 -> canvas x: 0..380, y: 2050..2625)
    wisps = scaled.crop((0, 2020, 420, SPREAD_H))
    wisp_mask = Image.new("L", wisps.size, 255)
    wm_draw = ImageDraw.Draw(wisp_mask)
    for y in range(60):
        wm_draw.line([(0, y), (wisps.width, y)], fill=int(255 * (y / 60)))
    for x in range(wisps.width - 80, wisps.width):
        wm_draw.line([(x, 0), (x, wisps.height)], fill=int(255 * ((wisps.width - x) / 80)))
    canvas.paste(wisps, (0, 2020), wisp_mask)

    # Cover original wisps spot around x_offset..x_offset+620, y:2000..2625 with clean buttercream
    clean_patch = Image.new("RGB", (640, 625), bg_sample)
    patch_mask = Image.new("L", clean_patch.size, 255)
    pm_draw = ImageDraw.Draw(patch_mask)
    for x in range(90):
        pm_draw.line([(x, 0), (x, 625)], fill=int(255 * (x / 90)))
        pm_draw.line([(639 - x, 0), (639 - x, 625)], fill=int(255 * (x / 90)))
    for y in range(90):
        pm_draw.line([(0, y), (640, y)], fill=int(255 * (y / 90)))
    canvas.paste(clean_patch, (x_offset - 20, 2000), patch_mask)

    # Softly remove faint center vertical paper-fold line if present near x = 2500..2640
    # Sample clean buttercream just to the left of center gutter (x=2150) for top/bottom fade
    # Only touch x in [x_offset + scaled_w//2 - 22 .. x_offset + scaled_w//2 + 22] IF it's uniform cream
    # Actually: let's check pixel variance in that narrow strip; if variance is low (plain paper, not art), smooth it!
    strip_x0 = x_offset + scaled_w // 2 - 18
    strip_x1 = x_offset + scaled_w // 2 + 18
    for y in range(SPREAD_H):
        left_px = canvas.getpixel((strip_x0 - 8, y))
        right_px = canvas.getpixel((strip_x1 + 8, y))
        # Check if both sides are light buttercream (R>225, G>215, B>195)
        if min(left_px) > 195 and min(right_px) > 195 and abs(left_px[0] - right_px[0]) < 20:
            for x in range(strip_x0, strip_x1 + 1):
                t = (x - strip_x0) / (strip_x1 - strip_x0)
                r = round(left_px[0] * (1 - t) + right_px[0] * t)
                g = round(left_px[1] * (1 - t) + right_px[1] * t)
                b = round(left_px[2] * (1 - t) + right_px[2] * t)
                canvas.putpixel((x, y), (r, g, b))

    return canvas.convert("RGBA")


def build_front_cover(tmp_dir: Path) -> None:
    raw = COVERS_RAW / "front_cover_art.jpg"
    uri = img_data_uri(raw)
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .page {{
      position: relative; width: {PAGE_W}px; height: {PAGE_H}px;
      background: url('{uri}') center/cover no-repeat;
    }}
    .header-wrap {{
      position: absolute; top: 170px; left: 210px; right: 210px;
      display: flex; flex-direction: column; align-items: center; text-align: center;
    }}
    .series-pill {{
      display: inline-flex; align-items: center; gap: 22px;
      background: rgba(255, 248, 231, 0.92);
      border: 5px solid #7FB069;
      border-radius: 999px;
      padding: 18px 46px;
      font-family: 'Fredoka', sans-serif; font-weight: 600;
      font-size: 46px; color: #1D3557; letter-spacing: 0.5px;
      box-shadow: 0 8px 20px rgba(29,53,87,0.08);
      margin-bottom: 54px;
    }}
    .pill-icon {{ width: 54px; height: 54px; flex-shrink: 0; }}
    .title {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 164px; line-height: 1.06; color: #1D3557;
      text-shadow: 0 6px 0 rgba(255,248,231,0.95), 0 12px 28px rgba(29,53,87,0.10);
      margin-bottom: 34px;
    }}
    .title span {{ color: #D97A2B; }}
    .subtitle {{
      font-family: 'Nunito', sans-serif; font-weight: 700; font-style: italic;
      font-size: 62px; color: #4B6B46;
      background: rgba(255, 248, 231, 0.85);
      padding: 10px 34px; border-radius: 999px;
    }}
    .imprint {{
      position: absolute; bottom: 110px; left: 190px;
      display: inline-flex; align-items: center; gap: 18px;
      background: rgba(255,248,231,0.92);
      border: 4px solid #F4A261;
      border-radius: 999px;
      padding: 14px 36px;
      font-family: 'Fredoka', sans-serif; font-weight: 600;
      font-size: 46px; color: #1D3557;
    }}
    </style></head><body>
    <div class="page">
      <div class="header-wrap">
        <div class="series-pill">
          <div class="pill-icon">{QURAN_CRESCENT_SPROUT_SVG}</div>
          <span>A Qamar Kids • Tiny Believers Book</span>
        </div>
        <div class="title">My First Words<br>of <span>Sunnah</span></div>
        <div class="subtitle">Sweet Little Words to Say Every Day</div>
      </div>
      <div class="imprint">
        <div style="width:48px;height:48px;">{QURAN_CRESCENT_SPROUT_SVG}</div>
        <span>Qamar Kids</span>
      </div>
    </div></body></html>"""
    render_html_to_png(html_str, PAGE_W, PAGE_H, COVERS_DIR / "front_cover.png")


ISBN_HYPHENATED = "978-93-346-6494-2"
ISBN_DIGITS = "9789334664942"
GOOGLE_PLAY_ID = "GGKEY:9GR4UBAK32P"
AUTHOR_NAME = "Mohamed Ibrahim"

_EAN_L = {
    "0": "0001101", "1": "0011001", "2": "0010011", "3": "0111101", "4": "0100011",
    "5": "0110001", "6": "0101111", "7": "0111011", "8": "0110111", "9": "0001011",
}
_EAN_G = {
    "0": "0100111", "1": "0110011", "2": "0011011", "3": "0100001", "4": "0011101",
    "5": "0111001", "6": "0000101", "7": "0010001", "8": "0001001", "9": "0010111",
}
_EAN_R = {
    "0": "1110010", "1": "1100110", "2": "1101100", "3": "1000010", "4": "1011100",
    "5": "1001110", "6": "1010000", "7": "1000100", "8": "1001000", "9": "1110100",
}
_EAN_PARITY = {
    "0": "LLLLLL", "1": "LLGLGG", "2": "LLGGLG", "3": "LLGGGL", "4": "LGLLGG",
    "5": "LGGLLG", "6": "LGGGLL", "7": "LGLGLG", "8": "LGLGGL", "9": "LGGLGL",
}


def encode_ean13(digits: str) -> str:
    assert len(digits) == 13 and digits.isdigit()
    odd_sum = sum(int(digits[i]) for i in range(0, 12, 2))
    even_sum = sum(int(digits[i]) for i in range(1, 12, 2))
    chk = (10 - ((odd_sum + 3 * even_sum) % 10)) % 10
    assert chk == int(digits[12]), f"Invalid EAN-13 check digit: expected {chk}, got {digits[12]}"

    parity = _EAN_PARITY[digits[0]]
    left = "".join((_EAN_L if parity[i] == "L" else _EAN_G)[digits[i + 1]] for i in range(6))
    right = "".join(_EAN_R[digits[i + 7]] for i in range(6))
    return "101" + left + "01010" + right + "101"


def generate_isbn_barcode_assets() -> tuple[Path, Path]:
    """Generate standards-compliant 2.0\" x 1.2\" (600x360 @ 300 DPI) EAN-13 SVG and PNG."""
    bits = encode_ean13(ISBN_DIGITS)
    w, h = 600, 360
    mod_w = 4.5
    bars_w = len(bits) * mod_w  # 427.5 px
    x0 = (w - bars_w) / 2.0 + 10.0  # slight right shift for leading digit
    y_top = 74
    bar_h_short = 196
    bar_h_guard = 218

    rects = []
    # Merge consecutive '1' bits for crisp vector SVG bars
    i = 0
    while i < len(bits):
        if bits[i] == "1":
            j = i
            while j < len(bits) and bits[j] == "1":
                j += 1
            is_guard = (i < 3) or (45 <= i < 50) or (i >= 92)
            bh = bar_h_guard if is_guard else bar_h_short
            rx = x0 + i * mod_w
            rw = (j - i) * mod_w
            rects.append(f'<rect x="{rx:.2f}" y="{y_top}" width="{rw:.2f}" height="{bh}" fill="#000000"/>')
            i = j
        else:
            i += 1

    left_grp = ISBN_DIGITS[1:7]
    right_grp = ISBN_DIGITS[7:13]
    svg_str = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <rect x="0" y="0" width="{w}" height="{h}" rx="10" ry="10" fill="#FFFFFF"/>
  <text x="{w/2:.1f}" y="52" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="30" font-weight="700" fill="#000000">ISBN {ISBN_HYPHENATED}</text>
  {''.join(rects)}
  <text x="{x0 - 24:.1f}" y="{y_top + bar_h_guard + 10}" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="32" font-weight="700" fill="#000000">{ISBN_DIGITS[0]}</text>
  <text x="{x0 + 24 * mod_w:.1f}" y="{y_top + bar_h_guard + 10}" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="32" font-weight="700" letter-spacing="3" fill="#000000">{left_grp}</text>
  <text x="{x0 + 71 * mod_w:.1f}" y="{y_top + bar_h_guard + 10}" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="32" font-weight="700" letter-spacing="3" fill="#000000">{right_grp}</text>
</svg>"""

    svg_path = COVERS_DIR / f"isbn_barcode_{ISBN_DIGITS}.svg"
    png_path = COVERS_DIR / f"isbn_barcode_{ISBN_DIGITS}.png"
    svg_path.write_text(svg_str, encoding="utf-8")

    # Also render crisp 600x360 PNG via headless Chrome (or Pillow directly for instant zero-overhead)
    im = Image.new("RGB", (w, h), (255, 255, 255))
    from PIL import ImageFont

    dr = ImageDraw.Draw(im)
    i = 0
    while i < len(bits):
        if bits[i] == "1":
            j = i
            while j < len(bits) and bits[j] == "1":
                j += 1
            is_guard = (i < 3) or (45 <= i < 50) or (i >= 92)
            bh = bar_h_guard if is_guard else bar_h_short
            dr.rectangle([round(x0 + i * mod_w), y_top, round(x0 + j * mod_w) - 1, y_top + bh], fill=(0, 0, 0))
            i = j
        else:
            i += 1
    try:
        font_top = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 30)
        font_bot = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 32)
    except Exception:
        font_top = font_bot = ImageFont.load_default()
    dr.text((w / 2, 36), f"ISBN {ISBN_HYPHENATED}", fill=(0, 0, 0), font=font_top, anchor="mm")
    dr.text((x0 - 24, y_top + bar_h_guard + 2), ISBN_DIGITS[0], fill=(0, 0, 0), font=font_bot, anchor="mm")
    dr.text((x0 + 24 * mod_w, y_top + bar_h_guard + 2), " ".join(left_grp), fill=(0, 0, 0), font=font_bot, anchor="mm")
    dr.text((x0 + 71 * mod_w, y_top + bar_h_guard + 2), " ".join(right_grp), fill=(0, 0, 0), font=font_bot, anchor="mm")
    im.save(png_path, "PNG", dpi=(300, 300))
    return svg_path, png_path


def build_back_cover() -> None:
    _, barcode_png = generate_isbn_barcode_assets()
    raw = COVERS_RAW / "back_cover_art.jpg"
    uri = img_data_uri(raw)
    bc_uri = img_data_uri(barcode_png)
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .page {{
      position: relative; width: {PAGE_W}px; height: {PAGE_H}px;
      background: url('{uri}') center/cover no-repeat;
      display: flex; flex-direction: column; justify-content: space-between;
      padding: 460px 310px 180px 310px;
      font-family: 'Nunito', sans-serif; color: #1D3557;
    }}
    .content {{ margin-top: 10px; }}
    .headline {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 84px; line-height: 1.15; color: #D97A2B;
      margin-bottom: 42px;
    }}
    .blurb {{
      font-size: 48px; font-weight: 700; line-height: 1.48;
      margin-bottom: 50px; color: #1D3557;
    }}
    .bullets {{
      list-style: none; display: flex; flex-direction: column; gap: 32px;
      font-size: 44px; font-weight: 700; line-height: 1.4;
      background: rgba(255,255,255,0.68);
      border: 4px solid #7FB069; border-radius: 38px;
      padding: 42px 50px;
    }}
    .bullets li {{ display: flex; align-items: flex-start; gap: 26px; }}
    .dot {{
      width: 30px; height: 30px; border-radius: 50%;
      background: #F4A261; border: 4px solid #1D3557;
      margin-top: 16px; flex-shrink: 0;
    }}
    .footer-left {{
      display: flex; align-items: center; gap: 26px;
      margin-left: 480px;
      max-width: 980px;
    }}
    .brand-title {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 54px; color: #1D3557;
    }}
    .brand-sub {{
      font-size: 38px; font-weight: 700; color: #4F8339;
    }}
    .barcode-box {{
      position: absolute; right: 128px; bottom: 125px;
      width: 600px; height: 360px;
      border-radius: 14px; overflow: hidden;
      box-shadow: 0 4px 14px rgba(29,53,87,0.06);
    }}
    .barcode-box img {{ width: 100%; height: 100%; display: block; }}
    </style></head><body>
    <div class="page">
      <div class="content">
        <div class="headline">Big faith begins with<br>sweet little words!</div>
        <p class="blurb">
          From waking up with <em>"Assalamu Alaikum"</em> to saying <em>"Bismillah"</em> at breakfast
          and <em>"Allahu Akbar"</em> at sunset, <em>My First Words of Sunnah</em> gently guides
          toddlers through <strong>11 everyday Islamic phrases</strong> in joyful, easy-to-remember rhymes.
        </p>
        <ul class="bullets">
          <li><span class="dot"></span><span><strong>11 Essential Sunnah Phrases</strong> with Arabic script, easy pronunciation, and child-friendly meanings</span></li>
          <li><span class="dot"></span><span><strong>Strictly Halal-Compliant Watercolor Art</strong> designed with back-view characters and cozy, playful scenes</span></li>
          <li><span class="dot"></span><span><strong>Built for Growing Hearts</strong> — includes an interactive review page and authentic Quran &amp; Hadith references for parents</span></li>
        </ul>
      </div>
      <div class="footer-left">
        <div style="width:120px;height:120px;flex-shrink:0;">{QURAN_CRESCENT_SPROUT_SVG}</div>
        <div>
          <div class="brand-title">Qamar Kids</div>
          <div class="brand-sub">Tiny Believers Series • Ages 2–4</div>
        </div>
      </div>
      <div class="barcode-box"><img src="{bc_uri}" alt="ISBN {ISBN_HYPHENATED}"/></div>
    </div></body></html>"""
    render_html_to_png(html_str, PAGE_W, PAGE_H, COVERS_DIR / "back_cover.png")


def build_kindle_cover() -> None:
    """1600 x 2560 px (1:1.6 ratio) RGB JPG with clean warm buttercream top sky + front art."""
    raw = Image.open(COVERS_RAW / "front_cover_art.jpg").convert("RGB")
    kw, kh = 1600, 2560
    # Scale raw square art to width 1600 -> 1600x1600 at bottom
    art_sq = raw.resize((kw, kw), Image.Resampling.LANCZOS)
    sky_color = art_sq.getpixel((800, 30))
    canvas = Image.new("RGB", (kw, kh), sky_color)
    canvas.paste(art_sq, (0, kh - kw))
    # Smooth blend along top of art_sq (y = kh-kw .. kh-kw+140)
    for dy in range(120):
        t = dy / 120.0
        y = kh - kw + dy
        for x in range(kw):
            r0, g0, b0 = sky_color
            r1, g1, b1 = canvas.getpixel((x, y))
            canvas.putpixel(
                (x, y),
                (round(r0 * (1 - t) + r1 * t), round(g0 * (1 - t) + g1 * t), round(b0 * (1 - t) + b1 * t)),
            )

    with tempfile.TemporaryDirectory() as tmp:
        bg_path = Path(tmp) / "kindle_bg.png"
        out_png = Path(tmp) / "kindle.png"
        canvas.save(bg_path, "PNG")
        uri = img_data_uri(bg_path)
        html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
        {font_face_css()}
        .page {{
          position: relative; width: {kw}px; height: {kh}px;
          background: url('{uri}') center/cover no-repeat;
          border: 3px solid #CCCCCC;
        }}
        .header-wrap {{
          position: absolute; top: 150px; left: 95px; right: 95px;
          display: flex; flex-direction: column; align-items: center; text-align: center;
        }}
        .series-pill {{
          display: inline-flex; align-items: center; gap: 16px;
          background: rgba(255, 248, 231, 0.94);
          border: 4px solid #7FB069; border-radius: 999px;
          padding: 14px 36px;
          font-family: 'Fredoka', sans-serif; font-weight: 600;
          font-size: 36px; color: #1D3557; margin-bottom: 65px;
        }}
        .title {{
          font-family: 'Fredoka', sans-serif; font-weight: 700;
          font-size: 148px; line-height: 1.07; color: #1D3557;
          margin-bottom: 36px;
        }}
        .title span {{ color: #D97A2B; }}
        .subtitle {{
          font-family: 'Nunito', sans-serif; font-weight: 700; font-style: italic;
          font-size: 50px; color: #4B6B46;
          background: rgba(255, 248, 231, 0.88);
          padding: 10px 30px; border-radius: 999px;
        }}
        .imprint {{
          position: absolute; bottom: 56px; left: 60px;
          display: inline-flex; align-items: center; gap: 14px;
          background: rgba(255,248,231,0.94);
          border: 3px solid #F4A261; border-radius: 999px;
          padding: 10px 28px;
          font-family: 'Fredoka', sans-serif; font-weight: 600;
          font-size: 36px; color: #1D3557;
        }}
        </style></head><body>
        <div class="page">
          <div class="header-wrap">
            <div class="series-pill">
              <div style="width:42px;height:42px;">{QURAN_CRESCENT_SPROUT_SVG}</div>
              <span>A Qamar Kids • Tiny Believers Book</span>
            </div>
            <div class="title">My First<br>Words of<br><span>Sunnah</span></div>
            <div class="subtitle">Sweet Little Words to Say Every Day</div>
          </div>
          <div class="imprint">
            <div style="width:38px;height:38px;">{QURAN_CRESCENT_SPROUT_SVG}</div>
            <span>Qamar Kids</span>
          </div>
        </div></body></html>"""
        render_html_to_png(html_str, kw, kh, out_png)
        Image.open(out_png).convert("RGB").save(COVERS_DIR / "kindle_ebook_cover.jpg", "JPEG", quality=95)


def build_full_wrap_cover() -> None:
    back = Image.open(COVERS_DIR / "back_cover.png").convert("RGB")
    front = Image.open(COVERS_DIR / "front_cover.png").convert("RGB")
    spine_color = back.getpixel((PAGE_W - 20, PAGE_H // 2))
    wrap = Image.new("RGB", (FULL_WRAP_W, PAGE_H), spine_color)
    wrap.paste(back, (0, 0))
    wrap.paste(front, (PAGE_W + SPINE_W, 0))
    wrap.save(COVERS_DIR / "full_wrap_cover.png", "PNG", dpi=(300, 300))


def build_page_01_title() -> None:
    uri = img_data_uri(INTERIOR_RAW / "page_01_title_wreath.jpg")
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .page {{
      position: relative; width: {PAGE_W}px; height: {PAGE_H}px;
      background: url('{uri}') center/cover no-repeat;
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      text-align: center; padding: 340px 460px;
    }}
    .badge {{
      font-family: 'Fredoka', sans-serif; font-weight: 600;
      font-size: 42px; color: #4F8339;
      background: rgba(255,248,231,0.9);
      border: 3px solid #7FB069; border-radius: 999px;
      padding: 12px 34px; margin-bottom: 48px;
    }}
    .title {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 136px; line-height: 1.08; color: #1D3557;
      margin-bottom: 34px;
    }}
    .title span {{ color: #D97A2B; }}
    .sub {{
      font-family: 'Nunito', sans-serif; font-weight: 700; font-style: italic;
      font-size: 52px; color: #4B6B46; margin-bottom: 64px;
    }}
    .imprint {{
      display: inline-flex; align-items: center; gap: 18px;
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 52px; color: #1D3557;
    }}
    </style></head><body>
    <div class="page">
      <div class="badge">A Qamar Kids • Tiny Believers Book</div>
      <div class="title">My First Words<br>of <span>Sunnah</span></div>
      <div class="sub">Sweet Little Words to Say Every Day</div>
      <div class="imprint">
        <div style="width:68px;height:68px;">{QURAN_CRESCENT_SPROUT_SVG}</div>
        <span>Qamar Kids</span>
      </div>
    </div></body></html>"""
    render_html_to_png(html_str, PAGE_W, PAGE_H, INTERIOR_DIR / "page_01_title.png")


def build_page_02_copyright(include_google_play: bool = True) -> None:
    ggkey_line = f"<p><strong>Google Play eBook ID:</strong> {GOOGLE_PLAY_ID}</p>" if include_google_play else ""
    out_file = INTERIOR_DIR / ("page_02_copyright.png" if include_google_play else "page_02_copyright_kdp.png")
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .page {{
      position: relative; width: {PAGE_W}px; height: {PAGE_H}px;
      background: #FAF5E6;
      display: flex; flex-direction: column; justify-content: space-between;
      padding: 230px 260px 205px 240px;
      font-family: 'Nunito', sans-serif; color: #1D3557;
    }}
    .belongs-box {{
      border: 6px dashed #7FB069;
      background: rgba(255,255,255,0.65);
      border-radius: 44px;
      padding: 72px 70px;
      text-align: center;
      margin-top: 30px;
    }}
    .belongs-label {{
      font-family: 'Fredoka', sans-serif; font-weight: 600;
      font-size: 62px; color: #1D3557; margin-bottom: 70px;
    }}
    .belongs-line {{
      border-bottom: 5px solid #F4A261;
      height: 70px; width: 85%; margin: 0 auto 20px auto;
    }}
    .leaf-accent {{
      width: 96px; height: 96px; margin: 0 auto 30px auto;
    }}
    .copyright {{
      font-size: 34px; line-height: 1.56; color: #3D526E;
      border-top: 3px solid #E3DAC3; padding-top: 40px;
    }}
    .copyright strong {{ color: #1D3557; }}
    .copyright .gap {{ margin-top: 14px; }}
    .pnum {{
      position: absolute; bottom: 115px; left: 170px;
      font-family: 'Fredoka', sans-serif; font-size: 36px; color: #8A96A8;
    }}
    </style></head><body>
    <div class="page">
      <div class="belongs-box">
        <div class="leaf-accent">{QURAN_CRESCENT_SPROUT_SVG}</div>
        <div class="belongs-label">This book belongs to:</div>
        <div class="belongs-line"></div>
      </div>
      <div class="copyright">
        <p><strong>My First Words of Sunnah</strong></p>
        <p><em>Sweet Little Words to Say Every Day</em> • Tiny Believers Series, Book 1</p>
        <p class="gap"><strong>Author:</strong> {AUTHOR_NAME}</p>
        <p><strong>Published by:</strong> Qamar Kids</p>
        <p>Madurai, Tamil Nadu, India</p>
        <p class="gap">Copyright © 2026 {AUTHOR_NAME} (Qamar Kids). All rights reserved.</p>
        <p>No part of this book may be reproduced, stored in a retrieval system, or transmitted in any form or by any means without prior written permission.</p>
        <p class="gap"><strong>ISBN (Paperback):</strong> {ISBN_HYPHENATED}</p>
        {ggkey_line}
        <p>First Edition (2026) &nbsp;•&nbsp; Language: English &nbsp;•&nbsp; Paperback &amp; eBook</p>
      </div>
      <div class="pnum">2</div>
    </div></body></html>"""
    render_html_to_png(html_str, PAGE_W, PAGE_H, out_file)


def build_page_03_welcome() -> None:
    uri = img_data_uri(INTERIOR_RAW / "page_03_welcome_sunrise.jpg")
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .page {{
      position: relative; width: {PAGE_W}px; height: {PAGE_H}px;
      background: url('{uri}') center/cover no-repeat;
    }}
    .poem-box {{
      position: absolute; top: 240px; left: 220px; width: 1260px;
      font-family: 'Nunito', sans-serif; font-weight: 700;
      font-size: 66px; line-height: 1.52; color: #1D3557;
    }}
    .poem-title {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 76px; color: #D97A2B; margin-bottom: 34px;
    }}
    .pnum {{
      position: absolute; bottom: 130px; right: 170px;
      font-family: 'Fredoka', sans-serif; font-size: 36px; color: #7C6E58;
    }}
    </style></head><body>
    <div class="page">
      <div class="poem-box">
        <div class="poem-title">Good Morning, Little Believer!</div>
        <p>The sun peeks up, the sky turns bright,<br>
        A brand-new day of warmth and light!<br>
        Come walk with us from dawn till play—<br>
        Let's learn sweet words to say each day!</p>
      </div>
      <div class="pnum">3</div>
    </div></body></html>"""
    render_html_to_png(html_str, PAGE_W, PAGE_H, INTERIOR_DIR / "page_03_welcome.png")


def build_spread(spread: dict, tmp_dir: Path) -> Path:
    slug = spread["slug"]
    raw_candidates = [
        INTERIOR_RAW / f"{slug}.jpg",
        INTERIOR_RAW / f"{slug}.png",
    ]
    raw_file = next((p for p in raw_candidates if p.exists()), None)

    p_left, p_right = spread["pages"]
    rhyme_html = "<br>".join(spread["rhyme"])
    is_long_arabic = len(spread["arabic"]) > 22
    arabic_size = "102px" if is_long_arabic else "124px"
    title_size = "52px" if len(spread["title"]) > 22 else "64px"

    if raw_file:
        base_im = prepare_seamless_spread_bg(raw_file)
        out_path = INTERIOR_DIR / f"{slug}.png"
        left_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
        {font_face_css()}
        html, body {{ background: transparent !important; }}
        .left-page {{
          position: relative; width: {PAGE_W}px; height: {PAGE_H}px; background: transparent;
        }}
        .left-zone {{
          position: absolute; top: 200px; left: 190px; width: 2150px; height: 2225px;
          display: flex; flex-direction: column; justify-content: center; align-items: flex-start;
          padding: 40px 60px;
        }}
        .word-badge {{
          width: 100%;
          background: {spread['badge_color']};
          border: 6px solid {spread['badge_border']};
          border-radius: 56px;
          padding: 58px 72px;
          margin-bottom: 105px;
          box-shadow: 0 14px 36px rgba(29,53,87,0.07);
          text-align: center;
        }}
        .arabic {{
          font-family: 'Amiri', serif; font-weight: 700;
          font-size: {arabic_size}; line-height: 1.55;
          color: #1D3557; direction: rtl; unicode-bidi: embed;
          margin-bottom: 20px;
        }}
        .translit {{
          font-family: 'Fredoka', sans-serif; font-weight: 700;
          font-size: {title_size}; color: {spread['highlight_color']};
          margin-bottom: 12px;
        }}
        .phonetic {{
          font-family: 'Nunito', sans-serif; font-weight: 700; font-style: italic;
          font-size: 40px; color: #546A7B; margin-bottom: 18px;
        }}
        .meaning {{
          font-family: 'Nunito', sans-serif; font-weight: 800;
          font-size: 44px; color: #1D3557;
        }}
        .rhyme {{
          font-family: 'Nunito', sans-serif; font-weight: 700;
          font-size: 64px; line-height: 1.58; color: #1D3557;
          padding-left: 16px;
        }}
        .rhyme strong {{ color: {spread['highlight_color']}; font-weight: 800; }}
        .pnum-left {{
          position: absolute; bottom: 130px; left: 170px;
          font-family: 'Fredoka', sans-serif; font-size: 36px; color: #6E7B8C;
          background: rgba(255,248,231,0.88); padding: 4px 18px; border-radius: 999px;
        }}
        </style></head><body>
        <div class="left-page">
          <div class="left-zone">
            <div class="word-badge">
              <div class="arabic" dir="rtl" lang="ar">{html.escape(spread['arabic'])}</div>
              <div class="translit">{html.escape(spread['title'])}</div>
              <div class="phonetic">({html.escape(spread['phonetic'])})</div>
              <div class="meaning">{html.escape(spread['meaning'])}</div>
            </div>
            <div class="rhyme">{rhyme_html}</div>
          </div>
          <div class="pnum-left">{p_left}</div>
        </div></body></html>"""

        right_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
        {font_face_css()}
        html, body {{ background: transparent !important; }}
        .box {{ position: relative; width: 360px; height: 260px; background: transparent; }}
        .pnum-right {{
          position: absolute; bottom: 130px; right: 170px;
          font-family: 'Fredoka', sans-serif; font-size: 36px;
          color: rgba(29,53,87,0.65);
          background: rgba(255,248,231,0.75); padding: 4px 18px; border-radius: 999px;
        }}
        </style></head><body><div class="box"><div class="pnum-right">{p_right}</div></div></body></html>"""

        left_png = tmp_dir / f"{slug}_left_ov.png"
        right_png = tmp_dir / f"{slug}_right_ov.png"
        render_html_to_png(left_html, PAGE_W, PAGE_H, left_png, transparent=True)
        render_html_to_png(right_html, 360, 260, right_png, transparent=True)

        left_ov = Image.open(left_png).convert("RGBA")
        right_ov = Image.open(right_png).convert("RGBA")
        base_im.alpha_composite(left_ov, (0, 0))
        base_im.alpha_composite(right_ov, (SPREAD_W - 360, SPREAD_H - 260))
        base_im.convert("RGB").save(out_path, "PNG", dpi=(300, 300))
        left_png.unlink(missing_ok=True)
        right_png.unlink(missing_ok=True)
        return out_path

    bg_css = "background: #FAF5E6;"
    out_path = INTERIOR_DIR / f"DRAFT_{slug}.png"
    pending_overlay = f"""
        <div class="pending-card">
          <div style="width:120px;height:120px;margin-bottom:32px;">{QURAN_CRESCENT_SPROUT_SVG}</div>
          <div class="pending-title">Spread {spread['num']} Illustration Pending</div>
          <div class="pending-sub">Image quota limit (HTTP 429) reached.<br>
          Prompt saved in <code>manuscript/pending_spreads_7_to_11_prompts.md</code>.<br>
          Drop <code>{slug}.jpg</code> into <code>interior_images/raw_art/</code> and re-run <code>build_book_1.py</code>.</div>
        </div>
        """

    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .spread {{
      position: relative; width: {SPREAD_W}px; height: {SPREAD_H}px;
      {bg_css}
    }}
    .left-zone {{
      position: absolute; top: 200px; left: 190px; width: 2150px; height: 2225px;
      display: flex; flex-direction: column; justify-content: center; align-items: flex-start;
      padding: 40px 60px;
    }}
    .word-badge {{
      width: 100%;
      background: {spread['badge_color']};
      border: 6px solid {spread['badge_border']};
      border-radius: 56px;
      padding: 58px 72px;
      margin-bottom: 105px;
      box-shadow: 0 14px 36px rgba(29,53,87,0.07);
      text-align: center;
    }}
    .arabic {{
      font-family: 'Amiri', serif; font-weight: 700;
      font-size: {arabic_size}; line-height: 1.55;
      color: #1D3557; direction: rtl; unicode-bidi: embed;
      margin-bottom: 20px;
    }}
    .translit {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: {title_size}; color: {spread['highlight_color']};
      margin-bottom: 12px;
    }}
    .phonetic {{
      font-family: 'Nunito', sans-serif; font-weight: 700; font-style: italic;
      font-size: 40px; color: #546A7B; margin-bottom: 18px;
    }}
    .meaning {{
      font-family: 'Nunito', sans-serif; font-weight: 800;
      font-size: 44px; color: #1D3557;
    }}
    .rhyme {{
      font-family: 'Nunito', sans-serif; font-weight: 700;
      font-size: 64px; line-height: 1.58; color: #1D3557;
      padding-left: 16px;
    }}
    .rhyme strong {{ color: {spread['highlight_color']}; font-weight: 800; }}
    .pending-card {{
      position: absolute; top: 260px; right: 220px; width: 2120px; height: 2105px;
      border: 8px dashed #7FB069; border-radius: 64px;
      background: rgba(255,255,255,0.62);
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      text-align: center; padding: 120px;
      font-family: 'Nunito', sans-serif; color: #1D3557;
    }}
    .pending-title {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 68px; color: #D97A2B; margin-bottom: 30px;
    }}
    .pending-sub {{ font-size: 42px; line-height: 1.55; color: #4A5D73; }}
    .pending-sub code {{ background: #FFF2E2; padding: 4px 14px; border-radius: 12px; }}
    .pnum-left {{
      position: absolute; bottom: 130px; left: 170px;
      font-family: 'Fredoka', sans-serif; font-size: 36px; color: #6E7B8C;
      background: rgba(255,248,231,0.88); padding: 4px 18px; border-radius: 999px;
    }}
    .pnum-right {{
      position: absolute; bottom: 130px; right: 170px;
      font-family: 'Fredoka', sans-serif; font-size: 36px;
      color: rgba(29,53,87,0.65);
      background: rgba(255,248,231,0.75); padding: 4px 18px; border-radius: 999px;
    }}
    </style></head><body>
    <div class="spread">
      <div class="left-zone">
        <div class="word-badge">
          <div class="arabic" dir="rtl" lang="ar">{html.escape(spread['arabic'])}</div>
          <div class="translit">{html.escape(spread['title'])}</div>
          <div class="phonetic">({html.escape(spread['phonetic'])})</div>
          <div class="meaning">{html.escape(spread['meaning'])}</div>
        </div>
        <div class="rhyme">{rhyme_html}</div>
      </div>
      {pending_overlay}
      <div class="pnum-left">{p_left}</div>
      <div class="pnum-right">{p_right}</div>
    </div></body></html>"""
    render_html_to_png(html_str, SPREAD_W, SPREAD_H, out_path)
    return out_path


REVIEW_ITEMS = [
    ("Assalamu Alaikum", "When we meet", "#4EA8DE", "👋"),
    ("Bismillah", "Before we eat or start", "#F4A261", "🥣"),
    ("Alhamdulillah", "When we say thank You to Allah", "#7FB069", "✨"),
    ("SubhanAllah", "When we see Allah's creation", "#4EA8DE", "🌿"),
    ("MashaAllah", "When we see something wonderful", "#F4A261", "🧱"),
    ("JazakAllahu Khayran", "When someone is kind to us", "#7FB069", "🖍️"),
    ("YarhamukAllah", "When someone sneezes", "#4EA8DE", "🤧"),
    ("Astaghfirullah", "When we make a mistake", "#F4A261", "💧"),
    ("InshaAllah", "When we plan for tomorrow", "#7FB069", "🚲"),
    ("Allahu Akbar", "When we remember Allah is the Greatest", "#F4A261", "🕌"),
    ("Allahumma Bismika Amutu wa Ahya", "When we go to sleep", "#1D3557", "🌙"),
]


def build_page_26_review() -> None:
    cards = []
    for idx, (phrase, when, color, icon_char) in enumerate(REVIEW_ITEMS, start=1):
        # Use clean minimalist SVG badges rather than OS color emoji variance
        cards.append(f"""
        <div class="card" style="border-color:{color};">
          <div class="num" style="background:{color};">{idx}</div>
          <div class="txt">
            <div class="phrase">{html.escape(phrase)}</div>
            <div class="when">{html.escape(when)}</div>
          </div>
        </div>""")
    cards_html = "\n".join(cards)
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .page {{
      position: relative; width: {PAGE_W}px; height: {PAGE_H}px;
      background: #FAF5E6;
      padding: 185px 190px 180px 190px;
      font-family: 'Nunito', sans-serif; color: #1D3557;
    }}
    .hdr {{
      text-align: center; margin-bottom: 54px;
    }}
    .hdr h1 {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 86px; color: #1D3557; margin-bottom: 14px;
    }}
    .hdr h1 span {{ color: #D97A2B; }}
    .hdr p {{
      font-size: 42px; font-weight: 700; color: #4F8339;
    }}
    .grid {{
      display: grid; grid-template-columns: 1fr 1fr; gap: 34px 40px;
    }}
    .card {{
      display: flex; align-items: center; gap: 28px;
      background: rgba(255,255,255,0.78);
      border: 4px solid #7FB069; border-radius: 36px;
      padding: 28px 34px;
    }}
    .card:last-child {{
      grid-column: 1 / -1; max-width: 1220px; justify-self: center; width: 100%;
    }}
    .num {{
      width: 84px; height: 84px; border-radius: 50%;
      color: #FFFFFF; font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 44px; display: flex; align-items: center; justify-content: center;
      flex-shrink: 0;
    }}
    .phrase {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 40px; color: #1D3557; line-height: 1.15; margin-bottom: 6px;
    }}
    .when {{
      font-size: 32px; font-weight: 700; color: #4A5D73; line-height: 1.25;
    }}
    .pnum {{
      position: absolute; bottom: 110px; left: 170px;
      font-family: 'Fredoka', sans-serif; font-size: 36px; color: #8A96A8;
    }}
    </style></head><body>
    <div class="page">
      <div class="hdr">
        <h1>Can You Say Them <span>With Me?</span></h1>
        <p>Point to a circle and practice all 11 Sunnah words together!</p>
      </div>
      <div class="grid">{cards_html}</div>
      <div class="pnum">26</div>
    </div></body></html>"""
    render_html_to_png(html_str, PAGE_W, PAGE_H, INTERIOR_DIR / "page_26_review.png")


def build_page_27_parent_notes() -> None:
    refs = [
        ("Assalamu Alaikum", "Sahih Muslim (54) — Spreading peace builds love among believers."),
        ("Bismillah", "Sahih al-Bukhari (5376) — Mentioning Allah's name and eating with the right hand."),
        ("Alhamdulillah", "Sahih Muslim (2734) — Praising Allah after eating and drinking."),
        ("SubhanAllah & Allahu Akbar", "Sahih Muslim (223, 597a) & Sahih al-Bukhari (2993, 6406) — Glorifying and magnifying Allah."),
        ("MashaAllah", "Surah Al-Kahf (18:39) — Remembering Allah's blessing when admiring something good."),
        ("JazakAllahu Khayran", "Jami` at-Tirmidhi (2035 — Sahih per al-Albani / Hasan per Darussalam) — The best expression of gratitude."),
        ("YarhamukAllah", "Sahih al-Bukhari (6224) — Etiquette of sneezing and praying for mercy."),
        ("Astaghfirullah", "Sahih al-Bukhari (6307) — Seeking Allah's forgiveness regularly."),
        ("InshaAllah", "Surah Al-Kahf (18:23–24) — Connecting future plans to Allah's will."),
        ("Bedtime Dua", "Sahih al-Bukhari (6325) — Remembering Allah before going to sleep."),
    ]
    rows = "\n".join(
        f"<li><strong>{html.escape(k)}:</strong> {html.escape(v)}</li>" for k, v in refs
    )
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .page {{
      position: relative; width: {PAGE_W}px; height: {PAGE_H}px;
      background: #FAF5E6;
      padding: 210px 230px 190px 230px;
      font-family: 'Nunito', sans-serif; color: #1D3557;
    }}
    .top-box {{
      background: #EDF6EA; border: 5px solid #7FB069; border-radius: 44px;
      padding: 54px 66px; margin-bottom: 58px;
    }}
    h1 {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 76px; color: #1D3557; margin-bottom: 22px;
    }}
    .intro {{ font-size: 42px; font-weight: 700; line-height: 1.48; color: #2F4858; }}
    .ref-title {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 56px; color: #D97A2B; margin-bottom: 34px;
    }}
    ul {{
      list-style: none; display: flex; flex-direction: column; gap: 24px;
      font-size: 35px; line-height: 1.38;
    }}
    li {{
      padding-left: 34px; border-left: 8px solid #F4A261;
    }}
    .pnum {{
      position: absolute; bottom: 110px; right: 170px;
      font-family: 'Fredoka', sans-serif; font-size: 36px; color: #8A96A8;
    }}
    </style></head><body>
    <div class="page">
      <div class="top-box">
        <h1>A Note for Parents</h1>
        <p class="intro">Young children learn faith best through warmth, rhythm, and daily repetition. Try pausing right before each highlighted Sunnah word and letting your little one shout it out with you!</p>
      </div>
      <div class="ref-title">Authentic Quran &amp; Hadith References</div>
      <ul>{rows}</ul>
      <div class="pnum">27</div>
    </div></body></html>"""
    render_html_to_png(html_str, PAGE_W, PAGE_H, INTERIOR_DIR / "page_27_parent_notes.png")


def build_page_28_back_page() -> None:
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .page {{
      position: relative; width: {PAGE_W}px; height: {PAGE_H}px;
      background: #FAF5E6;
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      text-align: center; padding: 260px 280px;
      font-family: 'Nunito', sans-serif; color: #1D3557;
    }}
    .logo {{ width: 320px; height: 320px; margin-bottom: 42px; }}
    .brand {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 112px; color: #1D3557; margin-bottom: 18px;
    }}
    .tagline {{
      font-family: 'Nunito', sans-serif; font-weight: 700; font-style: italic;
      font-size: 54px; color: #4F8339; margin-bottom: 110px;
    }}
    .next-card {{
      background: rgba(255,255,255,0.75);
      border: 5px solid #F4A261; border-radius: 44px;
      padding: 58px 80px; max-width: 1650px;
    }}
    .next-label {{
      font-family: 'Fredoka', sans-serif; font-weight: 600;
      font-size: 44px; color: #D97A2B; margin-bottom: 18px;
    }}
    .next-book {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 62px; color: #1D3557;
    }}
    .pnum {{
      position: absolute; bottom: 110px; left: 170px;
      font-family: 'Fredoka', sans-serif; font-size: 36px; color: #8A96A8;
    }}
    </style></head><body>
    <div class="page">
      <div class="logo">{QURAN_CRESCENT_SPROUT_SVG}</div>
      <div class="brand">Qamar Kids</div>
      <div class="tagline">Growing Little Hearts with Faith &amp; Joy</div>
      <div class="next-card">
        <div class="next-label">Coming Next in the Tiny Believers Series</div>
        <div class="next-book">Book 2: Allah Made Everything Around Me</div>
      </div>
      <div class="pnum">28</div>
    </div></body></html>"""
    render_html_to_png(html_str, PAGE_W, PAGE_H, INTERIOR_DIR / "page_28_back_page.png")


def assemble_pdfs(spread_paths: list[Path], all_real: bool) -> None:
    PRINT_DIR.mkdir(parents=True, exist_ok=True)
    # 1. Interior 28-page KDP PDF (8.625" x 8.75" = 621 x 630 pt)
    pt_w = 8.625 * 72
    pt_h = 8.75 * 72
    doc = fitz.open()

    def add_single_page(img_path: Path) -> None:
        page = doc.new_page(width=pt_w, height=pt_h)
        page.insert_image(fitz.Rect(0, 0, pt_w, pt_h), filename=str(img_path))

    add_single_page(INTERIOR_DIR / "page_01_title.png")
    kdp_p2 = INTERIOR_DIR / "page_02_copyright_kdp.png"
    add_single_page(kdp_p2 if kdp_p2.exists() else INTERIOR_DIR / "page_02_copyright.png")
    add_single_page(INTERIOR_DIR / "page_03_welcome.png")

    import io

    for sp in spread_paths:
        im = Image.open(sp).convert("RGB")
        left_im = im.crop((0, 0, PAGE_W, PAGE_H))
        right_im = im.crop((SPREAD_W - PAGE_W, 0, SPREAD_W, PAGE_H))
        for half_im in (left_im, right_im):
            buf = io.BytesIO()
            half_im.save(buf, format="PNG", dpi=(300, 300))
            page = doc.new_page(width=pt_w, height=pt_h)
            page.insert_image(fitz.Rect(0, 0, pt_w, pt_h), stream=buf.getvalue())

    add_single_page(INTERIOR_DIR / "page_26_review.png")
    add_single_page(INTERIOR_DIR / "page_27_parent_notes.png")
    add_single_page(INTERIOR_DIR / "page_28_back_page.png")

    interior_pdf_name = (
        "book_1_interior_kdp_final.pdf" if all_real else "book_1_interior_kdp_draft_spreads_1_to_6.pdf"
    )
    doc.save(PRINT_DIR / interior_pdf_name, deflate=True)
    doc.close()

    # 2. Full-wrap Paperback Cover PDF (17.316" x 8.75")
    wrap_pt_w = (FULL_WRAP_W / 300.0) * 72
    cdoc = fitz.open()
    cpage = cdoc.new_page(width=wrap_pt_w, height=pt_h)
    cpage.insert_image(fitz.Rect(0, 0, wrap_pt_w, pt_h), filename=str(COVERS_DIR / "full_wrap_cover.png"))
    cdoc.save(PRINT_DIR / "book_1_paperback_cover_kdp.pdf", deflate=True)
    cdoc.close()
    # 3. Standalone RRRNA Final Verso Page (Page 2 Copyright PDF + JPG under 500 KB for isbn.gov.in)
    verso_png = INTERIOR_DIR / "page_02_copyright.png"
    verso_im = Image.open(verso_png).convert("RGB")
    verso_jpg_path = INTERIOR_DIR / "page_02_copyright_rrrna.jpg"
    verso_jpg_path.unlink(missing_ok=True)
    # Save crisp JPG guaranteed under 450 KB for RRRNA upload limits
    verso_im.save(verso_jpg_path, "JPEG", quality=85, optimize=True, dpi=(300, 300))
    if verso_jpg_path.stat().st_size > 460 * 1024:
        verso_im.resize((1725, 1750), Image.Resampling.LANCZOS).save(
            verso_jpg_path, "JPEG", quality=85, optimize=True, dpi=(200, 200)
        )
    vdoc = fitz.open()
    vpage = vdoc.new_page(width=pt_w, height=pt_h)
    vpage.insert_image(fitz.Rect(0, 0, pt_w, pt_h), filename=str(verso_jpg_path))
    vdoc.save(PRINT_DIR / "book_1_final_verso_page_rrrna.pdf", deflate=True)
    vdoc.close()

    # 4. Digital No-Bleed 8.5" x 8.5" (612 x 612 pt) PDF for Google Play Books & Kindle Create
    if all_real:
        dig_pt = 8.5 * 72  # 612 pt
        ddoc = fitz.open()
        ordered_pages = [
            (INTERIOR_DIR / "page_01_title.png", True),
            (INTERIOR_DIR / "page_02_copyright.png", False),
            (INTERIOR_DIR / "page_03_welcome.png", True),
        ]
        # Build from spreads in memory
        def add_trimmed(im_obj: Image.Image, is_right: bool) -> None:
            # Trim 0.125" (38 px) outer/top/bottom bleed while keeping gutter intact
            crop_box = (0, 38, 2550, 2588) if is_right else (38, 38, 2588, 2588)
            trimmed = im_obj.crop(crop_box)
            buf = io.BytesIO()
            trimmed.save(buf, format="JPEG", quality=92, dpi=(300, 300))
            p = ddoc.new_page(width=dig_pt, height=dig_pt)
            p.insert_image(fitz.Rect(0, 0, dig_pt, dig_pt), stream=buf.getvalue())

        for ppath, is_r in ordered_pages:
            add_trimmed(Image.open(ppath).convert("RGB"), is_r)
        for sp in spread_paths:
            sp_im = Image.open(sp).convert("RGB")
            add_trimmed(sp_im.crop((0, 0, PAGE_W, PAGE_H)), False)
            add_trimmed(sp_im.crop((SPREAD_W - PAGE_W, 0, SPREAD_W, PAGE_H)), True)
        for ppath, is_r in [
            (INTERIOR_DIR / "page_26_review.png", False),
            (INTERIOR_DIR / "page_27_parent_notes.png", True),
            (INTERIOR_DIR / "page_28_back_page.png", False),
        ]:
            add_trimmed(Image.open(ppath).convert("RGB"), is_r)

        ddoc.save(PRINT_DIR / "GGKEY9GR4UBAK32P_digital_8.5x8.5_no_bleed.pdf", deflate=True)
        ddoc.close()

        # 5. Amazon KDP eBook / Kindle Create No-Bleed 8.5" x 8.5" PDF (NO GGKEY)
        if kdp_p2.exists():
            kdoc = fitz.open()

            def add_trimmed_kdp(im_obj: Image.Image, is_right: bool) -> None:
                crop_box = (0, 38, 2550, 2588) if is_right else (38, 38, 2588, 2588)
                trimmed = im_obj.crop(crop_box)
                buf = io.BytesIO()
                trimmed.save(buf, format="JPEG", quality=92, dpi=(300, 300))
                p = kdoc.new_page(width=dig_pt, height=dig_pt)
                p.insert_image(fitz.Rect(0, 0, dig_pt, dig_pt), stream=buf.getvalue())

            for ppath, is_r in [
                (INTERIOR_DIR / "page_01_title.png", True),
                (kdp_p2, False),
                (INTERIOR_DIR / "page_03_welcome.png", True),
            ]:
                add_trimmed_kdp(Image.open(ppath).convert("RGB"), is_r)
            for sp in spread_paths:
                sp_im = Image.open(sp).convert("RGB")
                add_trimmed_kdp(sp_im.crop((0, 0, PAGE_W, PAGE_H)), False)
                add_trimmed_kdp(sp_im.crop((SPREAD_W - PAGE_W, 0, SPREAD_W, PAGE_H)), True)
            for ppath, is_r in [
                (INTERIOR_DIR / "page_26_review.png", False),
                (INTERIOR_DIR / "page_27_parent_notes.png", True),
                (INTERIOR_DIR / "page_28_back_page.png", False),
            ]:
                add_trimmed_kdp(Image.open(ppath).convert("RGB"), is_r)
            kdoc.save(PRINT_DIR / "book_1_ebook_kdp_8.5x8.5_no_bleed.pdf", deflate=True)
            kdoc.close()

            # 6. Fixed-Layout EPUB 3 for Amazon KDP eBook direct upload (no GGKEY)
            build_kdp_fixed_layout_epub(spread_paths)
    print(f"Saved PDFs to {PRINT_DIR} (all_real={all_real})")


def build_kdp_fixed_layout_epub(spread_paths: list[Path]) -> Path:
    """Build an Amazon KDP-compatible Fixed-Layout EPUB 3 (1600x1600 px pre-paginated pages)."""
    import io
    import zipfile

    PRINT_DIR.mkdir(parents=True, exist_ok=True)
    epub_path = PRINT_DIR / "book_1_ebook_kdp_fixed_layout.epub"
    kdp_p2 = INTERIOR_DIR / "page_02_copyright_kdp.png"
    p2_src = kdp_p2 if kdp_p2.exists() else INTERIOR_DIR / "page_02_copyright.png"

    page_specs: list[tuple[int, Image.Image, str]] = []

    def trim_1600(im_obj: Image.Image, is_right: bool) -> Image.Image:
        crop_box = (0, 38, 2550, 2588) if is_right else (38, 38, 2588, 2588)
        return im_obj.crop(crop_box).resize((1600, 1600), Image.Resampling.LANCZOS)

    page_specs.append((1, trim_1600(Image.open(INTERIOR_DIR / "page_01_title.png").convert("RGB"), True), "Title Page"))
    page_specs.append((2, trim_1600(Image.open(p2_src).convert("RGB"), False), "Copyright & Dedication"))
    page_specs.append((3, trim_1600(Image.open(INTERIOR_DIR / "page_03_welcome.png").convert("RGB"), True), "Welcome"))

    pnum = 4
    for sp_idx, sp in enumerate(spread_paths):
        sp_im = Image.open(sp).convert("RGB")
        title = SPREADS[sp_idx]["title"]
        page_specs.append((pnum, trim_1600(sp_im.crop((0, 0, PAGE_W, PAGE_H)), False), f"{title} (Text)"))
        page_specs.append((pnum + 1, trim_1600(sp_im.crop((SPREAD_W - PAGE_W, 0, SPREAD_W, PAGE_H)), True), f"{title} (Art)"))
        pnum += 2

    page_specs.append((26, trim_1600(Image.open(INTERIOR_DIR / "page_26_review.png").convert("RGB"), False), "Interactive Review"))
    page_specs.append((27, trim_1600(Image.open(INTERIOR_DIR / "page_27_parent_notes.png").convert("RGB"), True), "Note for Parents & Sources"))
    page_specs.append((28, trim_1600(Image.open(INTERIOR_DIR / "page_28_back_page.png").convert("RGB"), False), "About Qamar Kids"))

    manifest_items = [
        '<item id="nav" href="toc.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="cover-img" href="images/cover.jpg" media-type="image/jpeg" properties="cover-image"/>',
    ]
    spine_items = []
    nav_links = [
        '<li><a href="xhtml/page_01.xhtml">Title Page</a></li>',
        '<li><a href="xhtml/page_03.xhtml">Good Morning, Little Believer!</a></li>',
    ]

    with zipfile.ZipFile(epub_path, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr(
            "META-INF/container.xml",
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
            '  <rootfiles>\n'
            '    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>\n'
            '  </rootfiles>\n'
            '</container>\n',
            compress_type=zipfile.ZIP_DEFLATED,
        )
        zf.writestr("OEBPS/images/cover.jpg", (COVERS_DIR / "kindle_ebook_cover.jpg").read_bytes(), compress_type=zipfile.ZIP_DEFLATED)

        for num, im_sq, label in page_specs:
            pid = f"{num:02d}"
            buf = io.BytesIO()
            im_sq.save(buf, format="JPEG", quality=90, optimize=True)
            zf.writestr(f"OEBPS/images/page_{pid}.jpg", buf.getvalue(), compress_type=zipfile.ZIP_DEFLATED)

            xhtml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<!DOCTYPE html>\n'
                '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="en" lang="en">\n'
                '<head>\n'
                '  <meta charset="utf-8"/>\n'
                f'  <title>{html.escape(label)}</title>\n'
                '  <meta name="viewport" content="width=1600, height=1600"/>\n'
                '  <style>html,body{margin:0;padding:0;width:1600px;height:1600px;overflow:hidden;background:#FAF5E6;}'
                'img{display:block;width:1600px;height:1600px;}</style>\n'
                '</head>\n'
                f'<body><img src="../images/page_{pid}.jpg" alt="{html.escape(label)}"/></body>\n'
                '</html>\n'
            )
            zf.writestr(f"OEBPS/xhtml/page_{pid}.xhtml", xhtml.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)

            manifest_items.append(f'<item id="img-{pid}" href="images/page_{pid}.jpg" media-type="image/jpeg"/>')
            manifest_items.append(f'<item id="page-{pid}" href="xhtml/page_{pid}.xhtml" media-type="application/xhtml+xml"/>')
            spread_side = "page-spread-right" if (num % 2 == 1) else "page-spread-left"
            spine_items.append(f'<itemref idref="page-{pid}" properties="{spread_side}"/>')
            if 4 <= num <= 24 and num % 2 == 0:
                nav_links.append(f'<li><a href="xhtml/page_{pid}.xhtml">{html.escape(label.replace(" (Text)", ""))}</a></li>')

        nav_links.append('<li><a href="xhtml/page_26.xhtml">Can You Say Them With Me?</a></li>')
        nav_links.append('<li><a href="xhtml/page_27.xhtml">A Note for Parents &amp; Authentic Sources</a></li>')

        toc_xhtml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">\n'
            '<head><meta charset="utf-8"/><title>Table of Contents</title></head>\n'
            '<body>\n'
            '  <nav epub:type="toc" id="toc">\n'
            '    <h1>My First Words of Sunnah</h1>\n'
            f'    <ol>\n      {"".join(nav_links)}\n    </ol>\n'
            '  </nav>\n'
            '</body>\n'
            '</html>\n'
        )
        zf.writestr("OEBPS/toc.xhtml", toc_xhtml.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)

        content_opf = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id" '
            'prefix="rendition: http://www.idpf.org/vocab/rendition/#">\n'
            '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
            '    <dc:identifier id="pub-id">urn:uuid:7c6d3c2e-8a39-4f7c-b8d9-978933466494</dc:identifier>\n'
            '    <dc:title>My First Words of Sunnah</dc:title>\n'
            '    <dc:creator>Mohamed Ibrahim</dc:creator>\n'
            '    <dc:publisher>Qamar Kids</dc:publisher>\n'
            '    <dc:language>en</dc:language>\n'
            '    <meta property="dcterms:modified">2026-12-19T10:15:00Z</meta>\n'
            '    <meta property="rendition:layout">pre-paginated</meta>\n'
            '    <meta property="rendition:orientation">auto</meta>\n'
            '    <meta property="rendition:spread">landscape</meta>\n'
            '    <meta name="cover" content="cover-img"/>\n'
            '  </metadata>\n'
            '  <manifest>\n    '
            + "\n    ".join(manifest_items)
            + '\n  </manifest>\n  <spine>\n    '
            + "\n    ".join(spine_items)
            + '\n  </spine>\n</package>\n'
        )
        zf.writestr("OEBPS/content.opf", content_opf.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
    print(f"Saved Fixed-Layout EPUB 3 to {epub_path}")
    return epub_path


def main() -> None:
    import shutil

    ensure_fonts()
    tmp_root = ROOT / "_tmp_build"
    if "--build-kdp-epub" in sys.argv:
        spread_paths = [INTERIOR_DIR / f"{sp['slug']}.png" for sp in SPREADS]
        build_kdp_fixed_layout_epub(spread_paths)
        return
    if "--kdp-no-ggkey" in sys.argv:
        print("Building KDP-only Page 2 (no GGKEY) and updating KDP Print & eBook PDFs...")
        tmp_root.mkdir(parents=True, exist_ok=True)
        tempfile.tempdir = str(tmp_root)
        try:
            build_page_02_copyright(include_google_play=False)
            spread_paths = [INTERIOR_DIR / f"{sp['slug']}.png" for sp in SPREADS]
            assemble_pdfs(spread_paths, all_real=True)
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)
        print("Done (--kdp-no-ggkey)!")
        return
    if "--update-review-fixes" in sys.argv:
        print("Updating Page 2 (Verso), Spread 11, Page 27, and Print/Digital PDFs...")
        tmp_root.mkdir(parents=True, exist_ok=True)
        tempfile.tempdir = str(tmp_root)
        try:
            build_page_02_copyright()
            build_page_27_parent_notes()
            build_spread(SPREADS[10], tmp_root)  # Spread 11 only
            spread_paths = [INTERIOR_DIR / f"{sp['slug']}.png" for sp in SPREADS]
            assemble_pdfs(spread_paths, all_real=True)
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)
        print("Done (--update-review-fixes)!")
        return
    if "--update-isbn-only" in sys.argv:
        print("Updating barcode, back cover, full-wrap cover, and Page 2 (Verso)...")
        try:
            build_back_cover()
            build_full_wrap_cover()
            build_page_02_copyright()
            spread_paths = [INTERIOR_DIR / f"{sp['slug']}.png" for sp in SPREADS]
            assemble_pdfs(spread_paths, all_real=True)
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)
        print("Done (--update-isbn-only)!")
        return
    if "--spreads-only" not in sys.argv:
        print("Building covers...")
        build_front_cover(ROOT)
        build_back_cover()
        build_kindle_cover()
        build_full_wrap_cover()

        print("Building front & back matter...")
        build_page_01_title()
        build_page_02_copyright(include_google_play=True)
        build_page_02_copyright(include_google_play=False)
        build_page_03_welcome()
        build_page_26_review()
        build_page_27_parent_notes()
        build_page_28_back_page()

    import shutil

    print("Building spreads 1..11...")
    spread_paths = []
    all_real = True
    tmp_root = ROOT / "_tmp_build"
    tmp_root.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(tmp_root)
    try:
        for sp in SPREADS:
            out = build_spread(sp, tmp_root)
            spread_paths.append(out)
            if out.name.startswith("DRAFT_"):
                all_real = False

        print("Assembling KDP PDFs...")
        assemble_pdfs(spread_paths, all_real)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)
    print("Done!")


if __name__ == "__main__":
    main()
