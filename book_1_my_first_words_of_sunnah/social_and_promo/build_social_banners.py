import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
BOOK_ROOT = HERE.parent
FONTS_DIR = BOOK_ROOT / "fonts"
COVERS_DIR = BOOK_ROOT / "covers"
COVERS_RAW = COVERS_DIR / "raw_art"
INTERIOR_DIR = BOOK_ROOT / "interior_images"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

W, H = 1080, 1350  # 4:5 portrait social promo standard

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
    html, body {{ width: {W}px; height: {H}px; overflow: hidden; }}
    """


def render_banner(html_str: str, out_png: Path, tmp_root: Path) -> None:
    tmp_dir = Path(tempfile.mkdtemp(dir=str(tmp_root)))
    env = os.environ.copy()
    env["TEMP"] = str(tmp_root)
    env["TMP"] = str(tmp_root)
    env["LOCALAPPDATA"] = str(tmp_root)
    try:
        html_file = tmp_dir / "banner.html"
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
            f"--user-data-dir={prof}",
            "--force-device-scale-factor=1",
            f"--window-size={W},{H}",
            f"--screenshot={shot}",
            html_file.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        im = Image.open(shot).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.Resampling.LANCZOS)
        im.save(out_png, "PNG", dpi=(300, 300))
        print(f"Saved {out_png.name} ({im.size})")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def build_promo_01_launch(tmp_root: Path) -> None:
    """Editorial launch banner featuring physical book mockup, botanical backdrop, and warm typography."""
    bg_uri = (COVERS_RAW / "back_cover_art.jpg").resolve().as_uri()
    fc_uri = (COVERS_DIR / "front_cover.png").resolve().as_uri()
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .canvas {{
      position: relative; width: {W}px; height: {H}px;
      background: url('{bg_uri}') center/cover no-repeat;
      display: flex; flex-direction: column; align-items: center;
      padding: 68px 72px 58px 72px;
      font-family: 'Nunito', sans-serif; color: #1D3557;
    }}
    .pill {{
      display: inline-flex; align-items: center; gap: 12px;
      background: rgba(255, 255, 255, 0.88);
      border: 2.5px solid #7FB069; border-radius: 999px;
      padding: 10px 26px;
      font-family: 'Fredoka', sans-serif; font-weight: 600; font-size: 22px; color: #3E6630;
      margin-bottom: 26px;
      box-shadow: 0 4px 12px rgba(29,53,87,0.06);
    }}
    .headline {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 62px; line-height: 1.08; text-align: center;
      color: #1D3557; margin-bottom: 16px;
    }}
    .headline span {{ color: #D97A2B; }}
    .sub {{
      font-size: 26px; font-weight: 700; font-style: italic;
      color: #4A5D73; text-align: center; margin-bottom: 42px;
    }}
    .stage {{
      position: relative;
      width: 590px; height: 598px;
      display: flex; align-items: center; justify-content: center;
      margin-bottom: 42px;
    }}
    .pedestal {{
      position: absolute; bottom: -16px; width: 520px; height: 42px;
      background: radial-gradient(ellipse at center, rgba(29,53,87,0.22) 0%, rgba(29,53,87,0) 70%);
    }}
    .book-mockup {{
      position: relative;
      width: 560px; height: 568px;
      border-radius: 8px 18px 18px 8px;
      overflow: hidden;
      transform: rotate(-1.5deg);
      box-shadow:
        -12px 0 0 #E5DCC8,
        -16px 2px 0 #C9BEA6,
        0 24px 48px rgba(29, 53, 87, 0.22);
      border: 2px solid rgba(29,53,87,0.12);
    }}
    .book-mockup::after {{
      content: ""; position: absolute; top: 0; bottom: 0; left: 0; width: 22px;
      background: linear-gradient(90deg, rgba(0,0,0,0.12) 0%, rgba(255,255,255,0.25) 45%, rgba(0,0,0,0) 100%);
    }}
    .book-mockup img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .chips {{
      display: flex; gap: 14px; justify-content: center; flex-wrap: wrap;
      margin-bottom: 34px;
    }}
    .chip {{
      background: rgba(255,255,255,0.85);
      border: 2px solid #F4A261; border-radius: 999px;
      padding: 10px 22px; font-size: 21px; font-weight: 800; color: #1D3557;
    }}
    .chip.sage {{ border-color: #7FB069; }}
    .chip.teal {{ border-color: #4EA8DE; }}
    .cta-box {{
      width: 100%;
      background: #1D3557; color: #FAF5E6;
      border-radius: 24px; padding: 22px 32px;
      display: flex; align-items: center; justify-content: space-between;
      box-shadow: 0 10px 24px rgba(29,53,87,0.15);
    }}
    .cta-left .t1 {{ font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 27px; color: #F4A261; }}
    .cta-left .t2 {{ font-size: 20px; font-weight: 700; color: #FAF5E6; opacity: 0.92; margin-top: 2px; }}
    .cta-right {{
      text-align: right; font-size: 18px; font-weight: 700; color: #CFE5C7;
    }}
    </style></head><body>
    <div class="canvas">
      <div class="pill">
        <div style="width:30px;height:30px;">{CRESCENT_SPROUT_SVG}</div>
        <span>Qamar Kids • Tiny Believers Series (Book 1)</span>
      </div>
      <div class="headline">Big Faith Begins With<br><span>Sweet Little Words</span></div>
      <div class="sub">Joyful morning-to-bedtime rhymes for toddlers</div>
      <div class="stage">
        <div class="pedestal"></div>
        <div class="book-mockup"><img src="{fc_uri}" alt="My First Words of Sunnah"/></div>
      </div>
      <div class="chips">
        <div class="chip sage">Ages 2–4 Years</div>
        <div class="chip">11 Essential Sunnah Words</div>
        <div class="chip teal">100% Halal Back-View Art</div>
      </div>
      <div class="cta-box">
        <div class="cta-left">
          <div class="t1">My First Words of Sunnah</div>
          <div class="t2">Available in Paperback &amp; eBook • Amazon KDP &amp; Google Play</div>
        </div>
        <div class="cta-right">
          <div>By Mohamed Ibrahim</div>
          <div>ISBN 978-93-346-6494-2</div>
        </div>
      </div>
    </div></body></html>"""
    render_banner(html_str, HERE / "promo_01_launch_announcement.png", tmp_root)


def build_promo_02_peek_inside(tmp_root: Path) -> None:
    """Editorial 'Peek Inside' banner showcasing a real open storybook spread + Arabic word badges."""
    sp1_uri = (INTERIOR_DIR / "spread_01_assalamu_alaikum.png").resolve().as_uri()
    fc_uri = (COVERS_DIR / "front_cover.png").resolve().as_uri()
    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .canvas {{
      position: relative; width: {W}px; height: {H}px;
      background: linear-gradient(180deg, #EDF6EA 0%, #FAF5E6 48%, #FAF5E6 100%);
      display: flex; flex-direction: column; align-items: center;
      padding: 62px 58px 52px 58px;
      font-family: 'Nunito', sans-serif; color: #1D3557;
    }}
    .eyebrow {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 21px; letter-spacing: 2.2px; text-transform: uppercase;
      color: #4F8339; background: #FFFFFF;
      border: 2px solid #7FB069; border-radius: 999px;
      padding: 8px 24px; margin-bottom: 22px;
    }}
    .headline {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 56px; line-height: 1.1; text-align: center;
      color: #1D3557; margin-bottom: 14px;
    }}
    .headline span {{ color: #D97A2B; }}
    .sub {{
      font-size: 24px; font-weight: 700; color: #4A5D73;
      text-align: center; margin-bottom: 36px;
    }}
    .book-open {{
      position: relative;
      width: 960px; height: 487px;
      border-radius: 14px; overflow: hidden;
      background: #FFFFFF;
      border: 3px solid #E2D9C5;
      box-shadow: 0 22px 44px rgba(29,53,87,0.18);
      margin-bottom: 38px;
    }}
    .book-open img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .gutter-shadow {{
      position: absolute; top: 0; bottom: 0; left: 50%; width: 34px;
      transform: translateX(-50%);
      background: linear-gradient(90deg, rgba(29,53,87,0) 0%, rgba(29,53,87,0.14) 50%, rgba(29,53,87,0) 100%);
      pointer-events: none;
    }}
    .words-title {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 26px; color: #1D3557; margin-bottom: 18px;
    }}
    .words-grid {{
      width: 100%;
      display: grid; grid-template-columns: 1fr 1fr; gap: 16px;
      margin-bottom: 36px;
    }}
    .wcard {{
      background: #FFFFFF; border-radius: 22px; padding: 16px 22px;
      border: 2.5px solid #4EA8DE;
      display: flex; align-items: center; justify-content: space-between;
      box-shadow: 0 4px 12px rgba(29,53,87,0.05);
    }}
    .wcard.marigold {{ border-color: #F4A261; }}
    .wcard.sage {{ border-color: #7FB069; }}
    .wcard .en {{ font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 24px; color: #1D3557; }}
    .wcard .mean {{ font-size: 17px; font-weight: 700; color: #546A7B; }}
    .wcard .ar {{ font-family: 'Amiri', serif; font-weight: 700; font-size: 36px; color: #2A7FAF; direction: rtl; }}
    .wcard.marigold .ar {{ color: #D97A2B; }}
    .wcard.sage .ar {{ color: #4F8339; }}
    .footer {{
      width: 100%; margin-top: auto;
      background: rgba(255,255,255,0.88);
      border: 2.5px solid #E2D9C5; border-radius: 24px;
      padding: 16px 24px;
      display: flex; align-items: center; justify-content: space-between;
    }}
    .f-left {{ display: flex; align-items: center; gap: 18px; }}
    .mini-cov {{
      width: 78px; height: 79px; border-radius: 8px; overflow: hidden;
      border: 1.5px solid #D3C8B2; box-shadow: 0 4px 10px rgba(0,0,0,0.12);
    }}
    .mini-cov img {{ width: 100%; height: 100%; object-fit: cover; }}
    .f-title {{ font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 25px; color: #1D3557; }}
    .f-sub {{ font-size: 18px; font-weight: 700; color: #4F8339; }}
    .f-badge {{
      display: inline-flex; align-items: center; gap: 10px;
      background: #FFF2E2; border: 2px solid #F4A261; border-radius: 999px;
      padding: 8px 20px; font-family: 'Fredoka', sans-serif; font-weight: 600; font-size: 20px; color: #1D3557;
    }}
    </style></head><body>
    <div class="canvas">
      <div class="eyebrow">Peek Inside the Book</div>
      <div class="headline">Arabic Phrases &amp; <span>Read-Aloud Rhymes</span></div>
      <div class="sub">Real double-page spreads painted in warm watercolor</div>
      <div class="book-open">
        <img src="{sp1_uri}" alt="Assalamu Alaikum Spread"/>
        <div class="gutter-shadow"></div>
      </div>
      <div class="words-title">Words your little one will practice every day:</div>
      <div class="words-grid">
        <div class="wcard marigold">
          <div><div class="en">Bismillah</div><div class="mean">Before eating or starting</div></div>
          <div class="ar" dir="rtl">بِسْمِ اللَّهِ</div>
        </div>
        <div class="wcard sage">
          <div><div class="en">Alhamdulillah</div><div class="mean">Saying thank You to Allah</div></div>
          <div class="ar" dir="rtl">الْحَمْدُ لِلَّهِ</div>
        </div>
        <div class="wcard">
          <div><div class="en">SubhanAllah</div><div class="mean">Admiring Allah's creation</div></div>
          <div class="ar" dir="rtl">سُبْحَانَ اللَّهِ</div>
        </div>
        <div class="wcard marigold">
          <div><div class="en">Allahu Akbar</div><div class="mean">Remembering Allah's greatness</div></div>
          <div class="ar" dir="rtl">اللَّهُ أَكْبَرُ</div>
        </div>
      </div>
      <div class="footer">
        <div class="f-left">
          <div class="mini-cov"><img src="{fc_uri}" alt="Cover"/></div>
          <div>
            <div class="f-title">My First Words of Sunnah</div>
            <div class="f-sub">28 Full-Color Pages • Ages 2–4 • Paperback &amp; eBook</div>
          </div>
        </div>
        <div class="f-badge">
          <div style="width:26px;height:26px;">{CRESCENT_SPROUT_SVG}</div>
          <span>Qamar Kids</span>
        </div>
      </div>
    </div></body></html>"""
    render_banner(html_str, HERE / "promo_02_inside_peek_spread.png", tmp_root)


def build_promo_03_parent_trust(tmp_root: Path) -> None:
    """Cozy bedtime mood & parent trust checklist featuring Spread 11 crescent bedroom scene."""
    # Crop right-half illustration of Spread 11 cleanly into a temporary image
    sp11 = Image.open(INTERIOR_DIR / "spread_11_bedtime_dua.png").convert("RGB")
    right_art = sp11.crop((sp11.width - 2588, 0, sp11.width, sp11.height))
    fc_uri = (COVERS_DIR / "front_cover.png").resolve().as_uri()

    crop_dir = Path(tempfile.mkdtemp(dir=str(tmp_root)))
    try:
        art_path = crop_dir / "sp11_right.jpg"
        right_art.save(art_path, "JPEG", quality=94)
        art_uri = art_path.resolve().as_uri()

        html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
        {font_face_css()}
        .canvas {{
          position: relative; width: {W}px; height: {H}px;
          background: #FAF5E6;
          font-family: 'Nunito', sans-serif; color: #1D3557;
          display: flex; flex-direction: column;
        }}
        .top-band {{
          position: relative; height: 590px; width: 100%;
          background: #1D3557;
          padding: 46px 64px 0 64px;
          display: flex; align-items: center; justify-content: space-between;
          overflow: hidden;
        }}
        .top-copy {{ width: 490px; z-index: 2; padding-bottom: 36px; }}
        .top-pill {{
          display: inline-flex; align-items: center; gap: 10px;
          background: rgba(250, 245, 230, 0.14);
          border: 1.5px solid #F4A261; border-radius: 999px;
          padding: 8px 20px; font-family: 'Fredoka', sans-serif; font-size: 20px;
          color: #F4A261; margin-bottom: 22px;
        }}
        .top-h {{
          font-family: 'Fredoka', sans-serif; font-weight: 700;
          font-size: 52px; line-height: 1.1; color: #FAF5E6; margin-bottom: 18px;
        }}
        .top-h span {{ color: #F4A261; }}
        .top-p {{
          font-size: 23px; font-weight: 600; line-height: 1.45; color: #D7E2EE;
        }}
        .arch-frame {{
          width: 420px; height: 500px;
          border-radius: 210px 210px 18px 18px;
          overflow: hidden;
          border: 6px solid #F4A261;
          box-shadow: 0 18px 38px rgba(0,0,0,0.32);
          align-self: flex-end;
          margin-bottom: -8px;
        }}
        .arch-frame img {{ width: 100%; height: 100%; object-fit: cover; object-position: center; }}
        .bottom-band {{
          flex: 1; padding: 46px 64px 48px 64px;
          display: flex; flex-direction: column; justify-content: space-between;
        }}
        .trust-title {{
          font-family: 'Fredoka', sans-serif; font-weight: 700;
          font-size: 32px; color: #1D3557; margin-bottom: 20px;
        }}
        .cards {{ display: flex; flex-direction: column; gap: 18px; margin-bottom: 28px; }}
        .tcard {{
          background: #FFFFFF;
          border: 2.5px solid #DCE7D6; border-left: 10px solid #7FB069;
          border-radius: 20px; padding: 20px 26px;
          display: flex; align-items: center; gap: 20px;
          box-shadow: 0 4px 12px rgba(29,53,87,0.05);
        }}
        .tcard.marigold {{ border-left-color: #F4A261; }}
        .tcard.teal {{ border-left-color: #4EA8DE; }}
        .chk {{ width: 38px; height: 38px; flex-shrink: 0; }}
        .th {{ font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 25px; color: #1D3557; }}
        .tp {{ font-size: 19px; font-weight: 700; color: #546A7B; margin-top: 2px; }}
        .footer {{
          display: flex; align-items: center; justify-content: space-between;
          border-top: 2px solid #E3DAC3; padding-top: 24px;
        }}
        .f-left {{ display: flex; align-items: center; gap: 16px; }}
        .mini-cov {{
          width: 74px; height: 75px; border-radius: 8px; overflow: hidden;
          border: 1.5px solid #D3C8B2; box-shadow: 0 4px 10px rgba(0,0,0,0.12);
        }}
        .mini-cov img {{ width: 100%; height: 100%; object-fit: cover; }}
        .f-brand {{ font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 24px; color: #1D3557; }}
        .f-meta {{ font-size: 18px; font-weight: 700; color: #4F8339; }}
        .f-right {{
          display: inline-flex; align-items: center; gap: 10px;
          background: #EDF6EA; border: 2px solid #7FB069; border-radius: 999px;
          padding: 10px 22px; font-family: 'Fredoka', sans-serif; font-weight: 600; font-size: 20px; color: #1D3557;
        }}
        </style></head><body>
        <div class="canvas">
          <div class="top-band">
            <div class="top-copy">
              <div class="top-pill">Built for Muslim Families</div>
              <div class="top-h">Why Parents<br>Trust <span>Qamar Kids</span></div>
              <div class="top-p">Gentle faith habits from the first morning smile to the bedtime dua.</div>
            </div>
            <div class="arch-frame"><img src="{art_uri}" alt="Bedtime Crescent Scene"/></div>
          </div>
          <div class="bottom-band">
            <div>
              <div class="trust-title">Thoughtfully Crafted From Cover to Cover</div>
              <div class="cards">
                <div class="tcard">
                  <div class="chk">{CHECK_SVG}</div>
                  <div>
                    <div class="th">Strictly Halal-Compliant Illustrations</div>
                    <div class="tp">Warm back-view watercolor characters — zero visible faces or instruments</div>
                  </div>
                </div>
                <div class="tcard marigold">
                  <div class="chk">{CHECK_SVG}</div>
                  <div>
                    <div class="th">Authentic Quran &amp; Sahih Hadith Sources</div>
                    <div class="tp">Includes a dedicated Parent Note citing every Surah &amp; Hadith narration</div>
                  </div>
                </div>
                <div class="tcard teal">
                  <div class="chk">{CHECK_SVG}</div>
                  <div>
                    <div class="th">Interactive Review for Toddlers (Ages 2–4)</div>
                    <div class="tp">Easy phonetic pronunciation guides + Page 26 point-and-say review</div>
                  </div>
                </div>
              </div>
            </div>
            <div class="footer">
              <div class="f-left">
                <div class="mini-cov"><img src="{fc_uri}" alt="Book 1"/></div>
                <div>
                  <div class="f-brand">My First Words of Sunnah</div>
                  <div class="f-meta">Amazon KDP &amp; Google Play Books • Tiny Believers Book 1</div>
                </div>
              </div>
              <div class="f-right">
                <div style="width:26px;height:26px;">{CRESCENT_SPROUT_SVG}</div>
                <span>Qamar Kids</span>
              </div>
            </div>
          </div>
        </div></body></html>"""
        render_banner(html_str, HERE / "promo_03_parent_trust_halal.png", tmp_root)
    finally:
        shutil.rmtree(crop_dir, ignore_errors=True)


def main() -> None:
    tmp_root = BOOK_ROOT / "_tmp_build"
    tmp_root.mkdir(parents=True, exist_ok=True)
    try:
        build_promo_01_launch(tmp_root)
        build_promo_02_peek_inside(tmp_root)
        build_promo_03_parent_trust(tmp_root)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


if __name__ == "__main__":
    main()
