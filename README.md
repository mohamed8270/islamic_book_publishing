# Qamar Kids — Tiny Believers Publishing Collection

Source manuscripts, Halal-compliant watercolor artwork, EAN-13 ISBN barcode assets, and automated 300 DPI print-build scripts for the **Qamar Kids — Tiny Believers** Islamic children's book series by **Mohamed Ibrahim**.

## Series Lineup

| Book | Title | Target Age | Format & Trim | Pages | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Book 1** | *My First Words of Sunnah* | Toddlers (2–4) | Full-Color Picture Book (`8.5" × 8.5"`) | 28 | Complete (`ISBN: 978-93-346-6494-2`, Google Play: `GGKEY:9GR4UBAK32P`) |
| **Book 2** | *Allah Made Everything Around Me* | Toddlers (2–5) | Full-Color Bedtime Book (`8.5" × 8.5"`) | 28 | Manuscript & scenic prompts ready |
| **Book 3** | *Alif Ba Ta & Good Manners Activity Book* | Kids (4–7) | B&W Activity Workbook (`8.5" × 11"`) | 72 | Planned |
| **Book 4** | *5-Minute Bedtime Stories of Good Character* | Kids (5–8) | Illustrated Storybook (`8" × 10"`) | 48 | Planned |

## Repository Structure

```text
islamic_book_publishing/
├── book_1_my_first_words_of_sunnah/
│   ├── build_book_1.py                 # 300 DPI compositor, EAN-13 barcode & KDP/RRRNA PDF builder
│   ├── covers/                         # Front, back, full-wrap, Kindle cover & ISBN barcode SVG/PNG
│   ├── interior_images/                # Rendered 300 DPI pages, spreads & raw watercolor art
│   ├── manuscript/                     # Complete 28-page manuscript & spread prompts
│   └── fonts/                          # Cached Amiri, Fredoka, and Nunito fonts
├── book_2_allah_made_everything_around_me/
│   ├── README.md
│   └── manuscript/book_2_manuscript.md # Complete 28-page pure-scenic bedtime manuscript
├── book_3_alif_ba_ta_good_manners_activity_book/
│   └── README.md
├── book_4_5_minute_bedtime_stories_of_good_character/
│   └── README.md
├── legal_and_acknowledgement/          # Official RRRNA ISBN acknowledgement & publishing IDs
└── gemini_publishing_islamic_books_on_amazon.pdf
```

> **Note:** Generated production-ready print PDFs (`**/print_ready/`) and private taxation filings (`foreign_taxation/`) are excluded via `.gitignore`.

## Halal & Publishing Standards
- **Halal-Compliant Art Direction:** Book 1 uses strictly back-view / over-the-shoulder characters with no visible faces; Book 2 uses 100% pure scenic nature with zero human figures or animals.
- **Authentic Sources:** Every storybook includes a dedicated **Note for Parents & Authentic Sources** page citing exact Quran Surah/Ayah numbers and *Sahih* Hadith references.
- **Multi-Platform Print Specs:** Formatted at `300 DPI` with `0.125"` bleed (`8.625" × 8.75"` single pages, `17.25" × 8.75"` double-page spreads) for **Amazon KDP**, **IngramSpark**, and **Google Play Books**.

## Rebuilding Book 1 Print PDFs Locally

Requires Python 3.10+, `Pillow`, `PyMuPDF` (`fitz`), and Google Chrome (for headless HTML/Arabic rendering):

```bash
pip install pillow pymupdf
python book_1_my_first_words_of_sunnah/build_book_1.py
```

Outputs are generated into `book_1_my_first_words_of_sunnah/print_ready/`:
- `book_1_interior_kdp_final.pdf` (28 pages, `8.625" × 8.75"`)
- `book_1_paperback_cover_kdp.pdf` (full-wrap cover with `978-93-346-6494-2` barcode)
- `book_1_final_verso_page_rrrna.pdf` (standalone Page 2 copyright/verso upload for RRRNA)

## License & Copyright

- **Build Scripts & Automation (`*.py`):** Licensed under the [Apache License 2.0](LICENSE).
- **Book Manuscripts, Illustrations, Covers & Brand Assets:** Copyright © 2026 **Mohamed Ibrahim / Qamar Kids**. All rights reserved. Commercial reproduction or republication of the books, artwork, or ISBNs is prohibited without written permission.
