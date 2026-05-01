from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def create_test_assets(testdata_dir: Path) -> dict[str, Path]:
    testdata_dir.mkdir(parents=True, exist_ok=True)
    wide_path = testdata_dir / "ocr_sample_wide.png"
    blank_path = testdata_dir / "blank_sample.png"
    invalid_path = testdata_dir / "invalid_file.txt"

    if not wide_path.exists():
        img = Image.new("RGB", (680, 240), "white")
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("DejaVuSans.ttf", 34)
        except Exception:
            font = ImageFont.load_default()
        draw.text((30, 45), "HELLO PIXELSSUITE", fill="black", font=font)
        draw.text((30, 105), "OCR SAMPLE 123", fill="black", font=font)
        draw.rectangle((20, 20, 660, 220), outline="black", width=2)
        img.save(wide_path)

    if not blank_path.exists():
        Image.new("RGB", (400, 200), "white").save(blank_path)

    invalid_path.write_text("This is not an image file.", encoding="utf-8")

    return {
        "valid_image": wide_path,
        "blank_image": blank_path,
        "invalid_file": invalid_path,
    }
