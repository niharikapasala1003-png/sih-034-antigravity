# SIH 26034 — Legal Metrology Compliance Verification System
## System Architecture Specification

### 1. High-Level Architecture

The system provides end-to-end automated compliance verification for packaged commodity labels under Rule 6 of the Legal Metrology (Packaged Commodities) Rules, 2011.

```
┌────────────────────────────────────────────────────────┐
│               FLUTTER MOBILE INSPECTOR APP             │
│   Dashboard  •  Camera / Gallery  •  Report View       │
└──────────────────────────┬─────────────────────────────┘
                           │ HTTP POST /verify-label (Multipart)
                           ▼
┌────────────────────────────────────────────────────────┐
│               FASTAPI BACKEND SERVICE                  │
│                                                        │
│  1. Image Validation & Storage                         │
│     (Format, size check, safe filename)                │
│                                                        │
│  2. Image Preprocessing & OCR Service                  │
│     (Grayscale, CLAHE contrast, bilateral filter,      │
│      EasyOCR text detection + bounding confidence)     │
│                                                        │
│  3. Deterministic Field Extractor                      │
│     (Regex heuristics for MRP, Net Qty, Mfg Date,      │
│      Manufacturer, Consumer Care details)              │
│                                                        │
│  4. Structured OCRInput Generation                     │
│     {"fields": {"mrp": {"value": "..", "confidence"}}} │
│                                                        │
│  5. Legal Metrology Rule Engine                        │
│     (Evaluates presence rules against OCRInput,        │
│      flags UNREADABLE if confidence < 0.60,            │
│      calculates compliance score, builds violations)   │
│                                                        │
│  6. Database Persistence Layer                         │
│     (Stores Verification, Fields, Violations, Raw OCR) │
└──────────────────────────┬─────────────────────────────┘
                           │
             ┌─────────────┴─────────────┐
             ▼                           ▼
┌────────────────────────┐  ┌────────────────────────┐
│   PostgreSQL / SQLite  │  │   Compliance JSON      │
│   Database Records     │  │   Response to Mobile   │
└────────────────────────┘  └────────────────────────┘
```

### 2. Core Modules

#### A. Mobile Application (`frontend/`)
* **Technology**: Flutter 3.41 + Dart 3.11
* **Role**: Primary inspector interface for camera capture, live preview, multi-stage pipeline status, audit results, and historical inspection tracking.
* **Theme**: Government regulatory authority aesthetic with clear status differentiation (Green COMPLIANT, Red NON_COMPLIANT, Amber REVIEW_REQUIRED).

#### B. API Backend (`backend/app/`)
* **Technology**: Python 3.10 + FastAPI + Pydantic + Uvicorn
* **Role**: Orchestrates file upload validation, image preprocessing, OCR execution, Rule Engine evaluation, and database persistence.

#### C. OCR & Image Preprocessing (`ocr/`)
* **Technology**: OpenCV + Pillow + EasyOCR
* **Preprocessing Pipeline**:
  - Resolution scaling (preserving aspect ratio)
  - Grayscale conversion
  - CLAHE (Contrast Limited Adaptive Histogram Equalization)
  - Bilateral noise filtering (edge-preserving)
* **Field Extraction**: Deterministic regex extraction matching Indian packaged commodity label standards.

#### D. Rule Engine (`rule_engine/`)
* **Technology**: Python + Pydantic + JSON Rules
* **Behavior**:
  - Deterministic evaluation of mandatory declaration presence.
  - OCR confidence threshold: `0.60`.
  - If confidence < 0.60: field marked `UNREADABLE`.
  - `UNREADABLE` fields are excluded from the score denominator and do NOT generate a false legal violation.
  - Overall status:
    - Verified violation -> `NON_COMPLIANT`
    - No violations + unreadable fields -> `REVIEW_REQUIRED`
    - No violations + all passed -> `COMPLIANT`

#### E. Persistence Layer (`backend/app/db/`)
* **Technology**: SQLAlchemy ORM
* **Database**: PostgreSQL (with SQLite fallback for offline development)
* **Tables**: `verifications`, `verification_fields`, `violations`
