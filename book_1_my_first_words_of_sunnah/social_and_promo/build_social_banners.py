import os
import shutil
import subprocess
import sys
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


def build_promo_02_book_selling(tmp_root: Path) -> None:
    """Combined Promo 1 + Promo 3 design: physical book mockup, price, features, platform badges & direct contact."""
    bg_uri = (COVERS_RAW / "back_cover_art.jpg").resolve().as_uri()
    fc_uri = (COVERS_DIR / "front_cover.png").resolve().as_uri()

    amazon_svg = """<svg viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
      <circle cx="18" cy="18" r="17" fill="#1D3557"/>
      <path d="M9 21 C14 25.5 22 25.5 27 20.5" fill="none" stroke="#F4A261" stroke-width="2.8" stroke-linecap="round"/>
      <path d="M24.5 19.8 L27.5 20.3 L26.6 23.3" fill="none" stroke="#F4A261" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
      <text x="18" y="17" text-anchor="middle" font-family="Arial,sans-serif" font-weight="800" font-size="13" fill="#FFFFFF">a</text>
    </svg>"""

    gplay_svg = """<svg viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
      <circle cx="18" cy="18" r="17" fill="#E8F4F8" stroke="#4EA8DE" stroke-width="1.5"/>
      <path d="M12 10 L26 18 L12 26 Z" fill="#4EA8DE"/>
      <path d="M12 10 L20 18 L12 26 Z" fill="#7FB069"/>
      <path d="M20 18 L26 18 L12 26 Z" fill="#F4A261"/>
    </svg>"""

    ingram_svg = """<svg viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
      <circle cx="18" cy="18" r="17" fill="#EDF6EA" stroke="#7FB069" stroke-width="1.5"/>
      <path d="M18 7 L20.4 15.6 L29 18 L20.4 20.4 L18 29 L15.6 20.4 L7 18 L15.6 15.6 Z" fill="#D97A2B"/>
      <circle cx="18" cy="18" r="3.2" fill="#1D3557"/>
    </svg>"""

    phone_svg = """<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
      <path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.24c1.12.37 2.33.57 3.6.57a1 1 0 0 1 1 1V20a1 1 0 0 1-1 1C10.6 21 3 13.4 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.27.2 2.48.57 3.6a1 1 0 0 1-.25 1L6.6 10.8z" fill="#4F8339"/>
    </svg>"""

    mail_svg = """<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
      <rect x="2" y="4" width="20" height="16" rx="3" fill="none" stroke="#D97A2B" stroke-width="2.2"/>
      <path d="M3 6 L12 13 L21 6" fill="none" stroke="#D97A2B" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>"""

    html_str = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    {font_face_css()}
    .canvas {{
      position: relative; width: {W}px; height: {H}px;
      background: url('{bg_uri}') center/cover no-repeat;
      display: flex; flex-direction: column;
      font-family: 'Nunito', sans-serif; color: #1D3557;
    }}
    .hero {{
      position: relative;
      height: 540px; width: 100%;
      background: #1D3557;
      padding: 46px 56px 40px 56px;
      display: flex; align-items: center; justify-content: space-between;
      border-bottom: 6px solid #F4A261;
    }}
    .hero-left {{
      width: 530px; z-index: 2;
      display: flex; flex-direction: column; align-items: flex-start;
    }}
    .eyebrow {{
      display: inline-flex; align-items: center; gap: 10px;
      background: rgba(250, 245, 230, 0.12);
      border: 1.5px solid #F4A261; border-radius: 999px;
      padding: 7px 18px;
      font-family: 'Fredoka', sans-serif; font-weight: 600; font-size: 18px;
      color: #F4A261; letter-spacing: 0.6px; margin-bottom: 18px;
    }}
    .hero-h {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 50px; line-height: 1.08; color: #FAF5E6; margin-bottom: 12px;
    }}
    .hero-h span {{ color: #F4A261; }}
    .hero-sub {{
      font-size: 21px; font-weight: 700; color: #D7E2EE; margin-bottom: 24px;
    }}
    .price-card {{
      width: 100%;
      background: #FFF8E7;
      border: 3px solid #F4A261; border-radius: 22px;
      padding: 16px 22px;
      display: flex; align-items: center; justify-content: space-between;
      box-shadow: 0 12px 28px rgba(0,0,0,0.22);
    }}
    .p-col {{ display: flex; flex-direction: column; }}
    .p-lbl {{
      font-family: 'Fredoka', sans-serif; font-weight: 600;
      font-size: 16px; text-transform: uppercase; letter-spacing: 0.8px; color: #4F8339;
    }}
    .p-val {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 34px; color: #1D3557; line-height: 1.15;
    }}
    .p-val span {{ color: #D97A2B; }}
    .p-div {{ width: 2px; height: 54px; background: #DFD5BC; }}
    .p-col.ebook .p-lbl {{ color: #2A7FAF; }}
    .p-col.ebook .p-val {{ font-size: 28px; }}
    .book-wrap {{
      position: relative; width: 410px; height: 416px;
      margin-top: 28px; z-index: 3;
    }}
    .book-shadow {{
      position: absolute; bottom: -20px; left: 18px; right: 8px; height: 34px;
      background: radial-gradient(ellipse at center, rgba(0,0,0,0.42) 0%, rgba(0,0,0,0) 72%);
    }}
    .book-mockup {{
      position: relative; width: 398px; height: 404px;
      border-radius: 8px 16px 16px 8px; overflow: hidden;
      transform: rotate(2deg);
      box-shadow:
        -10px 0 0 #E5DCC8,
        -14px 2px 0 #C5B99E,
        0 20px 42px rgba(0,0,0,0.34);
      border: 2px solid rgba(255,255,255,0.4);
    }}
    .book-mockup::after {{
      content: ""; position: absolute; top: 0; bottom: 0; left: 0; width: 18px;
      background: linear-gradient(90deg, rgba(0,0,0,0.14) 0%, rgba(255,255,255,0.24) 45%, rgba(0,0,0,0) 100%);
    }}
    .book-mockup img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .body-area {{
      flex: 1; padding: 34px 56px 40px 56px;
      display: flex; flex-direction: column; justify-content: space-between;
    }}
    .sec-hdr {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 26px; color: #1D3557; margin-bottom: 14px;
      display: flex; align-items: center; justify-content: space-between;
    }}
    .sec-hdr span.isbn {{ font-size: 18px; font-weight: 700; color: #4F8339; }}
    .feat-grid {{
      display: grid; grid-template-columns: 1fr 1fr; gap: 14px;
      margin-bottom: 22px;
    }}
    .fcard {{
      background: rgba(255, 255, 255, 0.90);
      border: 2px solid #DCE7D6; border-left: 7px solid #7FB069;
      border-radius: 18px; padding: 15px 18px;
      display: flex; align-items: center; gap: 14px;
      box-shadow: 0 4px 12px rgba(29,53,87,0.05);
    }}
    .fcard.marigold {{ border-color: #F4D8BE; border-left-color: #F4A261; }}
    .fcard.teal {{ border-color: #CBE5F4; border-left-color: #4EA8DE; }}
    .chk {{ width: 32px; height: 32px; flex-shrink: 0; }}
    .ft {{ font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 21px; color: #1D3557; line-height: 1.15; }}
    .fs {{ font-size: 16px; font-weight: 700; color: #546A7B; margin-top: 2px; }}
    .avail-box {{
      background: rgba(255,255,255,0.88);
      border: 2px solid #E2D9C5; border-radius: 20px;
      padding: 16px 22px; margin-bottom: 22px;
    }}
    .avail-lbl {{
      font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 19px; color: #4A5D73; margin-bottom: 12px;
      text-transform: uppercase; letter-spacing: 1px;
    }}
    .platforms {{
      display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 14px;
    }}
    .plat {{
      background: #FAF5E6; border: 2px solid #D9CEB8; border-radius: 14px;
      padding: 10px 14px;
      display: flex; align-items: center; gap: 11px;
    }}
    .plat-ico {{ width: 34px; height: 34px; flex-shrink: 0; }}
    .plat-name {{ font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 18px; color: #1D3557; line-height: 1.1; }}
    .plat-sub {{ font-size: 13.5px; font-weight: 700; color: #546A7B; }}
    .order-footer {{
      background: #EDF6EA;
      border: 2.5px solid #7FB069; border-radius: 22px;
      padding: 18px 24px;
      display: flex; align-items: center; justify-content: space-between;
      box-shadow: 0 6px 16px rgba(29,53,87,0.06);
    }}
    .of-left .tag {{
      display: inline-block;
      background: #7FB069; color: #FFFFFF;
      font-family: 'Fredoka', sans-serif; font-weight: 600; font-size: 15px;
      padding: 4px 14px; border-radius: 999px; margin-bottom: 6px;
    }}
    .of-left .auth {{
      font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 22px; color: #1D3557;
    }}
    .of-right {{
      display: flex; flex-direction: column; gap: 6px; align-items: flex-end;
    }}
    .c-row {{
      display: inline-flex; align-items: center; gap: 9px;
      font-size: 19px; font-weight: 800; color: #1D3557;
    }}
    .c-ico {{ width: 22px; height: 22px; flex-shrink: 0; }}
    </style></head><body>
    <div class="canvas">
      <div class="hero">
        <div class="hero-left">
          <div class="eyebrow">
            <div style="width:22px;height:22px;">{CRESCENT_SPROUT_SVG}</div>
            <span>Qamar Kids • Tiny Believers Book 1</span>
          </div>
          <div class="hero-h">My First Words<br>of <span>Sunnah</span></div>
          <div class="hero-sub">28-Page Full-Color Keepsake • Ages 2–4</div>
          <div class="price-card">
            <div class="p-col">
              <div class="p-lbl">Paperback</div>
              <div class="p-val"><span>₹299</span> / $9.99</div>
            </div>
            <div class="p-div"></div>
            <div class="p-col ebook">
              <div class="p-lbl">Digital eBook</div>
              <div class="p-val"><span>₹149</span> / $2.99</div>
            </div>
          </div>
        </div>
        <div class="book-wrap">
          <div class="book-shadow"></div>
          <div class="book-mockup"><img src="{fc_uri}" alt="My First Words of Sunnah Paperback"/></div>
        </div>
      </div>

      <div class="body-area">
        <div>
          <div class="sec-hdr">
            <span>Why Parents &amp; Toddlers Love It</span>
            <span class="isbn">ISBN 978-93-346-6494-2</span>
          </div>
          <div class="feat-grid">
            <div class="fcard marigold">
              <div class="chk">{CHECK_SVG}</div>
              <div><div class="ft">11 Sunnah Phrases</div><div class="fs">Arabic, phonetics &amp; rhymes</div></div>
            </div>
            <div class="fcard">
              <div class="chk">{CHECK_SVG}</div>
              <div><div class="ft">100% Halal Art</div><div class="fs">Back-view watercolor scenes</div></div>
            </div>
            <div class="fcard teal">
              <div class="chk">{CHECK_SVG}</div>
              <div><div class="ft">Authentic Sources</div><div class="fs">Quran &amp; Sahih Hadith notes</div></div>
            </div>
            <div class="fcard marigold">
              <div class="chk">{CHECK_SVG}</div>
              <div><div class="ft">8.5" × 8.5" Trim</div><div class="fs">Morning-to-bedtime routine</div></div>
            </div>
          </div>

          <div class="avail-box">
            <div class="avail-lbl">Available Online For Orders</div>
            <div class="platforms">
              <div class="plat">
                <div class="plat-ico">{amazon_svg}</div>
                <div><div class="plat-name">Amazon KDP</div><div class="plat-sub">Paperback &amp; Kindle</div></div>
              </div>
              <div class="plat">
                <div class="plat-ico">{gplay_svg}</div>
                <div><div class="plat-name">Google Play</div><div class="plat-sub">Books eBook</div></div>
              </div>
              <div class="plat">
                <div class="plat-ico">{ingram_svg}</div>
                <div><div class="plat-name">IngramSpark</div><div class="plat-sub">Global Print</div></div>
              </div>
            </div>
          </div>
        </div>

        <div class="order-footer">
          <div class="of-left">
            <div class="tag">Order Direct • Bulk &amp; Gift Inquiries</div>
            <div class="auth">J. Mohamed Ibrahim (Author) – Qamar Kids</div>
          </div>
          <div class="of-right">
            <div class="c-row"><div class="c-ico">{phone_svg}</div><span>(+91) 6369718561</span></div>
            <div class="c-row"><div class="c-ico">{mail_svg}</div><span>ibrahimrasith@gmail.com</span></div>
          </div>
        </div>
      </div>
    </div></body></html>"""
    render_banner(html_str, HERE / "promo_02_book_selling_promo.png", tmp_root)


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
        if "--only-p2" in sys.argv:
            build_promo_02_book_selling(tmp_root)
            return
        build_promo_01_launch(tmp_root)
        build_promo_02_book_selling(tmp_root)
        build_promo_03_parent_trust(tmp_root)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


if __name__ == "__main__":
    main()
