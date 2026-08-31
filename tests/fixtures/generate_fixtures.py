"""
Generate sample packaged commodity label images for SIH 26034 demo and integration tests.

Generated scenarios:
1. sample_compliant.jpg -> Fully compliant product (COMPLIANT, 100)
2. sample_missing_mrp.jpg -> Product missing MRP (NON_COMPLIANT, MRP_001)
3. sample_multiple_violations.jpg -> Missing MRP and Manufacturer (NON_COMPLIANT)
4. sample_blurry_unreadable.jpg -> Blurry / degraded image (REVIEW_REQUIRED)
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


FIXTURES_DIR = Path(__file__).parent
FIXTURES_DIR.mkdir(parents=True, exist_ok=True)


def _draw_label(
    text_lines,
    output_path: Path,
    apply_blur: bool = False,
    bg_color=(250, 250, 245),
    text_color=(20, 20, 20),
):
    width, height = 750, 480
    img = Image.new("RGB", (width, height), color=bg_color)
    draw = ImageDraw.Draw(img)

    # Draw border simulating packaging box
    draw.rectangle([(20, 20), (width - 20, height - 20)], outline=(80, 80, 80), width=3)
    draw.rectangle([(26, 26), (width - 26, height - 26)], outline=(200, 200, 200), width=1)

    # Header bar
    draw.rectangle([(20, 20), (width - 20, 75)], fill=(25, 40, 65))
    draw.text((40, 35), "PREMIUM PACKAGED COMMODITY", fill=(255, 255, 255))

    y = 95
    for line in text_lines:
        draw.text((45, y), line, fill=text_color)
        y += 42

    # Footer
    draw.line([(20, height - 60), (width - 20, height - 60)], fill=(180, 180, 180), width=1)
    draw.text((45, height - 48), "Legal Metrology Verified Declaration Panel", fill=(100, 100, 100))

    if apply_blur:
        # Apply heavy Gaussian blur to simulate poor camera quality / unreadable text
        img = img.filter(ImageFilter.GaussianBlur(radius=6))

    img.save(output_path, "JPEG", quality=95)
    print(f"Generated fixture: {output_path}")


def generate_all_fixtures():
    # 1. Compliant Label
    compliant_lines = [
        "Product: Organic Roasted Almonds",
        "Net Qty: 500 g",
        "MRP Rs. 350.00 (Incl. of all taxes)",
        "Manufactured by ABC Natural Foods Pvt Ltd",
        "PKD: 08/2026",
        "Consumer Care: 1800-123-4567 | care@abcfoods.com",
    ]
    _draw_label(compliant_lines, FIXTURES_DIR / "sample_compliant.jpg")

    # 2. Missing MRP Label
    missing_mrp_lines = [
        "Product: Organic Roasted Almonds",
        "Net Qty: 500 g",
        # MRP missing
        "Manufactured by ABC Natural Foods Pvt Ltd",
        "PKD: 08/2026",
        "Consumer Care: 1800-123-4567 | care@abcfoods.com",
    ]
    _draw_label(missing_mrp_lines, FIXTURES_DIR / "sample_missing_mrp.jpg")

    # 3. Multiple Violations Label (Missing MRP and Manufacturer)
    multi_viol_lines = [
        "Product: Organic Roasted Almonds",
        "Net Qty: 500 g",
        # MRP missing
        # Manufacturer missing
        "PKD: 08/2026",
        "Consumer Care: 1800-123-4567",
    ]
    _draw_label(multi_viol_lines, FIXTURES_DIR / "sample_multiple_violations.jpg")

    # 4. Blurry / Low Confidence Label
    blurry_lines = [
        "Product: Blurry Label",
        "Net Qty: 200 ml",
        "MRP Rs. 85.00",
        "Manufactured by XYZ Ltd",
        "PKD: 05/2026",
        "Consumer Care: 1800-000-0000",
    ]
    _draw_label(blurry_lines, FIXTURES_DIR / "sample_blurry_unreadable.jpg", apply_blur=True)


if __name__ == "__main__":
    generate_all_fixtures()
