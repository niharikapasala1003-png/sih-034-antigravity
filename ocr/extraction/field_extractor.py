"""
Deterministic Field Extractor for Legal Metrology Declarations.

Extracts structured declaration fields from OCR-recognized text lines
and associates each field with confidence metrics.

Target Declarations:
1. mrp (Maximum Retail Price)
2. net_quantity (Net Weight / Volume / Count)
3. manufacturer (Manufacturer / Packer / Marketer details)
4. packing_date (Month and Year of Packing/Manufacturing)
5. consumer_care (Consumer Care phone / email / contact)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass
class ExtractedField:
    """Represents an extracted declaration field with value, confidence, and source line."""
    name: str
    value: str
    confidence: float
    raw_match: str
    line_index: int = -1


class FieldExtractor:
    """Extracts Legal Metrology mandatory fields from a list of OCR (text, confidence) tuples."""

    # 1. MRP Patterns
    MRP_PATTERNS = [
        # MRP: Rs. 149.00 / MRP ₹ 149 / M.R.P. : 149
        re.compile(r"(?:M\.?R\.?P\.?|MAX(?:IMUM)?\s*RETAIL\s*PRICE|PRICE)\s*[:.\-]?\s*(?:RS\.?|INR|₹)?\s*([0-9]+(?:\.[0-9]{1,2})?)", re.IGNORECASE),
        # Rs. 149.00 / ₹ 149 (with or without 'incl of all taxes')
        re.compile(r"(?:RS\.?|₹|INR)\s*[:.\-]?\s*([0-9]+(?:\.[0-9]{1,2})?)\s*(?:\(?(?:INCL\.?|INCLUSIVE)\s*(?:OF\s*)?(?:ALL\s*)?TAXES\b)?", re.IGNORECASE),
        # 149.00 (Incl. of all taxes)
        re.compile(r"([0-9]+(?:\.[0-9]{1,2})?)\s*\(?(?:INCL\.?|INCLUSIVE)\s*(?:OF\s*)?(?:ALL\s*)?TAXES\b", re.IGNORECASE),
    ]

    # 2. Net Quantity Patterns
    QTY_PATTERNS = [
        # Net Qty / Net Weight / Net Vol: 500 g / 1 kg / 200 ml / 10 N
        re.compile(
            r"(?:NET\s*(?:QUANTITY|QTY\.?|WEIGHT|WT\.?|VOL\.?|VOLUME|CONTENT)?\s*[:.\-]?\s*)([0-9]+(?:\.[0-9]+)?\s*(?:KG|G|GM|GMS|GRAMS?|L|LT|LTR|LITRES?|LITERS?|ML|MILLILITRES?|UNITS?|PCS?|PIECES?|N)\b)",
            re.IGNORECASE,
        ),
        # Standalone quantity with unit e.g. "500 g", "1 kg", "200 ml", "100g", "1.5 L"
        re.compile(r"\b([0-9]+(?:\.[0-9]+)?\s*(?:KG|G|GM|GMS|GRAMS?|L|LT|LTR|LITRES?|LITERS?|ML|MILLILITRES?|UNITS?|PCS?|PIECES?|N)\b)", re.IGNORECASE),
    ]

    # 3. Packing / Manufacturing Date Patterns
    DATE_PATTERNS = [
        # Full date (15/08/2026 or 15-08-2026 or 15.08.2026) or month/year (08/2026 or Aug 2026)
        re.compile(
            r"(?:MFD\.?|MFG\.?|PKD\.?|PACKED|DATE\s*OF\s*(?:MFG|MFD|PACKING|PACKAGING)|MONTH\s*(?:&|AND)?\s*YEAR(?:\s*OF\s*MFG)?)\s*[:.\-]?\s*([0-9]{1,2}[\/\-\.][0-9]{1,2}[\/\-\.][0-9]{2,4}|[0-9]{1,2}[\/\-\.][0-9]{2,4}|[A-Za-z]{3,9}\s*[0-9]{2,4}|[0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{2,4})",
            re.IGNORECASE,
        ),
        # Standalone date e.g. "15/08/2026" or "08/2026"
        re.compile(r"\b([0-9]{1,2}[\/\-\.][0-9]{1,2}[\/\-\.][0-9]{2,4}|[0-9]{1,2}[\/\-\.][0-9]{4})\b"),
    ]

    # 4. Manufacturer Patterns
    MFR_PATTERNS = [
        # Manufactured by / Mfg by: / Packed by: ABC Foods Pvt Ltd
        re.compile(
            r"(?:MANUFACTURED\s*(?:AND|&)?\s*(?:PACKED\s*)?BY|MFD\.?\s*BY|MFG\.?\s*BY|PACKED\s*BY|MARKETED\s*BY|MANUFACTURER)\s*[:.\-]?\s*([A-Za-z0-9\s,\.\-\&]{3,80})",
            re.IGNORECASE,
        ),
    ]

    # 5. Consumer Care Patterns
    CARE_PATTERNS = [
        # Consumer Care / Toll Free / Helpline: 1800-123-4567 / care@brand.com
        re.compile(
            r"(?:CONSUMER\s*(?:CARE|CARE\s*CELL|FEEDBACK|HELPLINE)|CUSTOMER\s*(?:CARE|SERVICE|SUPPORT)|TOLL\s*FREE|HELPLINE|FEEDBACK|QUERIES)\s*[:.\-]?\s*([0-9\-\s]{8,18}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)",
            re.IGNORECASE,
        ),
        # Toll-free numbers e.g. 1800-xxx-xxxx or 1800 xxx xxxx
        re.compile(r"\b(1800[\s\-][0-9]{3}[\s\-][0-9]{3,4}|1800[0-9]{6,8})\b"),
        # Customer care email address
        re.compile(r"\b([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)\b"),
    ]

    def extract_from_lines(self, lines_with_confidence: List[Tuple[str, float]]) -> Dict[str, ExtractedField]:
        """
        Extract all five mandatory fields from a sequence of OCR text lines.

        Parameters:
            lines_with_confidence: List of (line_text, confidence_score) tuples

        Returns:
            Dict mapping field_name ('mrp', 'net_quantity', etc.) to ExtractedField
        """
        extracted: Dict[str, ExtractedField] = {}

        # Combine text for context-aware multiline matching where needed
        for idx, (raw_text, conf) in enumerate(lines_with_confidence):
            text = (raw_text or "").strip()
            if not text:
                continue

            # 1. MRP Extraction
            if "mrp" not in extracted:
                for pattern in self.MRP_PATTERNS:
                    match = pattern.search(text)
                    if match:
                        val = match.group(1).strip()
                        extracted["mrp"] = ExtractedField(
                            name="mrp",
                            value=val,
                            confidence=conf,
                            raw_match=text,
                            line_index=idx,
                        )
                        break

            # 2. Net Quantity Extraction
            if "net_quantity" not in extracted:
                for pattern in self.QTY_PATTERNS:
                    match = pattern.search(text)
                    if match:
                        val = match.group(1).strip()
                        # Normalise spacing e.g. "500g" -> "500 g"
                        norm_val = re.sub(r"([0-9]+)\s*([a-zA-Z]+)", r"\1 \2", val)
                        extracted["net_quantity"] = ExtractedField(
                            name="net_quantity",
                            value=norm_val,
                            confidence=conf,
                            raw_match=text,
                            line_index=idx,
                        )
                        break

            # 3. Packing Date Extraction
            if "packing_date" not in extracted:
                for pattern in self.DATE_PATTERNS:
                    match = pattern.search(text)
                    if match:
                        val = match.group(1).strip()
                        # Clean up date format e.g. "08 / 2026" -> "08/2026"
                        norm_date = re.sub(r"\s*[\/]\s*", "/", val)
                        extracted["packing_date"] = ExtractedField(
                            name="packing_date",
                            value=norm_date,
                            confidence=conf,
                            raw_match=text,
                            line_index=idx,
                        )
                        break

            # 4. Manufacturer Extraction
            if "manufacturer" not in extracted:
                for pattern in self.MFR_PATTERNS:
                    match = pattern.search(text)
                    if match:
                        val = match.group(1).strip().rstrip(",.-")
                        if len(val) > 2:
                            extracted["manufacturer"] = ExtractedField(
                                name="manufacturer",
                                value=val,
                                confidence=conf,
                                raw_match=text,
                                line_index=idx,
                            )
                            break

            # 5. Consumer Care Extraction
            if "consumer_care" not in extracted:
                for pattern in self.CARE_PATTERNS:
                    match = pattern.search(text)
                    if match:
                        val = match.group(1).strip().rstrip(",.-")
                        extracted["consumer_care"] = ExtractedField(
                            name="consumer_care",
                            value=val,
                            confidence=conf,
                            raw_match=text,
                            line_index=idx,
                        )
                        break

        return extracted

    def to_ocr_input_dict(self, extracted: Dict[str, ExtractedField]) -> Dict[str, Dict[str, Dict[str, any]]]:
        """
        Convert extracted fields into the exact OCR contract required by the Rule Engine:
        {
            "fields": {
                "mrp": {"value": "149", "confidence": 0.96},
                "net_quantity": {"value": "500 g", "confidence": 0.94},
                "manufacturer": {"value": "ABC Foods Pvt Ltd", "confidence": 0.91},
                "packing_date": {"value": "08/2026", "confidence": 0.88},
                "consumer_care": {"value": "1800-123-4567", "confidence": 0.83}
            }
        }
        """
        fields_dict = {}
        for name, field in extracted.items():
            fields_dict[name] = {
                "value": field.value,
                "confidence": round(float(field.confidence), 2),
            }
        return {"fields": fields_dict}
