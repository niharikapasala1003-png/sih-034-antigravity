"""
Tests for deterministic field extraction of Legal Metrology declarations.
"""

import pytest
from ocr.extraction.field_extractor import FieldExtractor


@pytest.fixture
def extractor():
    return FieldExtractor()


def test_extract_mrp_various_formats(extractor):
    samples = [
        ("MRP Rs. 149.00", "149.00"),
        ("M.R.P.: 299", "299"),
        ("MAXIMUM RETAIL PRICE ₹ 50", "50"),
        ("Rs. 45.50 (incl. of all taxes)", "45.50"),
        ("₹ 99 incl of taxes", "99"),
    ]
    for text, expected in samples:
        res = extractor.extract_from_lines([(text, 0.95)])
        assert "mrp" in res, f"Failed to extract MRP from: {text}"
        assert res["mrp"].value == expected


def test_extract_net_quantity_formats(extractor):
    samples = [
        ("Net Qty: 500 g", "500 g"),
        ("Net Weight: 1 kg", "1 kg"),
        ("Net Content: 200 ml", "200 ml"),
        ("1.5 L", "1.5 L"),
        ("10 N", "10 N"),
        ("500g", "500 g"),
        ("Net Vol: 1000 ml", "1000 ml"),
    ]
    for text, expected in samples:
        res = extractor.extract_from_lines([(text, 0.92)])
        assert "net_quantity" in res, f"Failed to extract QTY from: {text}"
        assert res["net_quantity"].value == expected


def test_extract_packing_date_formats(extractor):
    samples = [
        ("MFD: 08/2026", "08/2026"),
        ("PKD: 08/2026", "08/2026"),
        ("Date of Mfg: Aug 2026", "Aug 2026"),
        ("Packed: 15/08/2026", "15/08/2026"),
        ("Month & Year: 09/2026", "09/2026"),
    ]
    for text, expected in samples:
        res = extractor.extract_from_lines([(text, 0.90)])
        assert "packing_date" in res, f"Failed to extract DATE from: {text}"
        assert res["packing_date"].value == expected


def test_extract_manufacturer_formats(extractor):
    samples = [
        ("Manufactured by ABC Foods Pvt Ltd", "ABC Foods Pvt Ltd"),
        ("Mfg by: Tasty Snacks Ltd", "Tasty Snacks Ltd"),
        ("Packed & Marketed by Prime Industries", "Prime Industries"),
    ]
    for text, expected in samples:
        res = extractor.extract_from_lines([(text, 0.94)])
        assert "manufacturer" in res, f"Failed to extract MFR from: {text}"
        assert expected in res["manufacturer"].value


def test_extract_consumer_care_formats(extractor):
    samples = [
        ("Consumer Care: 1800-123-4567", "1800-123-4567"),
        ("Customer Care: care@abcfoods.com", "care@abcfoods.com"),
        ("Toll Free Helpline: 1800-222-3333", "1800-222-3333"),
    ]
    for text, expected in samples:
        res = extractor.extract_from_lines([(text, 0.88)])
        assert "consumer_care" in res, f"Failed to extract CARE from: {text}"
        assert expected in res["consumer_care"].value


def test_full_ocr_contract_generation(extractor):
    ocr_lines = [
        ("Delicious Potato Chips", 0.99),
        ("Net Qty: 100 g", 0.94),
        ("MRP Rs. 30.00 (Incl. of all taxes)", 0.96),
        ("Mfg by Tasty Foods Pvt Ltd", 0.91),
        ("PKD: 08/2026", 0.89),
        ("Consumer Care: 1800-123-4567", 0.87),
    ]
    extracted = extractor.extract_from_lines(ocr_lines)
    contract = extractor.to_ocr_input_dict(extracted)

    assert "fields" in contract
    fields = contract["fields"]
    assert set(fields.keys()) == {"mrp", "net_quantity", "manufacturer", "packing_date", "consumer_care"}
    assert fields["mrp"]["value"] == "30.00"
    assert fields["mrp"]["confidence"] == 0.96
    assert fields["net_quantity"]["value"] == "100 g"
    assert fields["packing_date"]["value"] == "08/2026"
    assert "Tasty Foods Pvt Ltd" in fields["manufacturer"]["value"]
    assert fields["consumer_care"]["value"] == "1800-123-4567"
