# SIH 26034 — Legal Metrology Compliance Verification System for Packaged Commodities

[![Python 3.10](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com)
[![Flutter](https://img.shields.io/badge/Flutter-3.41+-02569B.svg)](https://flutter.dev)
[![EasyOCR](https://img.shields.io/badge/EasyOCR-1.7+-green.svg)](https://github.com/JaidedAI/EasyOCR)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0+-red.svg)](https://www.sqlalchemy.org/)

---

## 1. Problem Statement & Background
Under the **Legal Metrology (Packaged Commodities) Rules, 2011 (Rule 6)**, every packaged commodity distributed or sold in India must visibly display mandatory declarations including:
1. **Maximum Retail Price (MRP)** — inclusive of all taxes (`₹` / `Rs.`)
2. **Net Quantity** — standard units of weight, measure, or number (`g`, `kg`, `ml`, `l`, `N`, `units`)
3. **Name and Address of Manufacturer / Packer / Importer**
4. **Month and Year of Manufacture / Packaging / Import**
5. **Consumer Care Details** — contact email, helpline telephone / toll-free number

Manual inspection by field officers is labor-intensive, error-prone, and slow. **SIH 26034** builds a software system that allows an inspector or consumer to scan/upload a packaged commodity label and automatically verify whether the visible mandatory declarations comply with the applicable Legal Metrology Rules.

---

## 2. Architecture & Dataflow

```
              ┌─────────────────────────────────────────┐
              │           Flutter Mobile App            │
              │  • Camera Capture   • Image Preview     │
              │  • Pipeline Status  • Violation Report  │
              └────────────────────┬────────────────────┘
                                   │
                                   │ HTTP POST /verify-label (Multipart)
                                   ▼
              ┌─────────────────────────────────────────┐
              │             FastAPI Backend             │
              │  • Payload Security & Sanitization      │
              │  • Storage & Orchestration              │
              └─────────┬─────────────────────┬─────────┘
                        │                     │
                        ▼                     ▼
              ┌──────────────────┐   ┌──────────────────┐
              │ Image Processing │   │ PostgreSQL / DB  │
              │  & EasyOCR Engine│   │ (SQLAlchemy ORM) │
              └─────────┬────────┘   └──────────────────┘
                        │
                        ▼
              ┌──────────────────┐
              │ Structured       │
              │ OCRInput (JSON)  │
              └─────────┬────────┘
                        │
                        ▼
              ┌──────────────────┐
              │   Rule Engine    │
              │  • PASS / FAIL   │
              │  • UNREADABLE    │
              │  • Scoring Logic │
              └─────────┬────────┘
                        │
                        ▼
              ┌──────────────────┐
              │ ComplianceResult │
              │   (JSON Audit)   │
              └─────────┬────────┘
                        │
                        ▼
              Flutter UI Audit Screen
```

---

## 3. Technology Stack

* **Mobile App**: Flutter + Dart (Material3 Government Inspection Theme)
* **Backend API**: Python 3.10 + FastAPI + Uvicorn + Pydantic v2
* **OCR & Computer Vision**: OpenCV + Pillow + EasyOCR
* **Rule Engine**: Deterministic rule-based validator + Pydantic models
* **Database & ORM**: PostgreSQL / SQLite + SQLAlchemy 2.0
* **Testing**: `pytest` (Rule Engine, OCR, Backend, E2E) + `flutter_test`
* **Containerization**: Docker + Docker Compose

---

## 4. Key Architectural Principles

1. **Deterministic Rule Engine**: Compliance evaluation uses auditable, deterministic rule logic (`rule_engine/rules.json`) rather than opaque LLM approximations.
2. **Safe OCR Confidence Handling**: OCR confidence threshold is enforced at `0.60`. Fields recognized below 0.60 are classified as `UNREADABLE` (never falsely marked as a legal violation).
3. **Transparent Scoring**:
   $$\text{Compliance Score} = \left(\frac{\text{Passed Rules}}{\text{Applicable Checked Rules}}\right) \times 100$$
   *Unreadable fields are excluded from the scoring denominator to prevent unfair penalization of blurry photos.*
4. **Three Distinct Outcome States**:
   * **`COMPLIANT`**: Zero violations and zero unreadable required declarations.
   * **`NON_COMPLIANT`**: One or more verified declaration violations detected.
   * **`REVIEW_REQUIRED`**: No violations detected, but one or more mandatory fields were inconclusive due to image quality (triggers manual inspector review/rescan).

---

## 5. Repository Structure

```
SIH_034/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # Health, verification, and history routers
│   │   ├── db/                  # SQLAlchemy models and session engine
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── services/            # Image, OCR, and Verification orchestrators
│   │   ├── config.py            # Environment configuration
│   │   └── main.py              # FastAPI application entrypoint
│   ├── tests/                   # API, DB, and End-to-End integration tests
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
│
├── ocr/
│   ├── preprocessing/           # OpenCV CLAHE contrast & bilateral filtering
│   ├── extraction/              # Deterministic regex field extractors
│   ├── service/                 # EasyOCR engine wrapper
│   └── tests/                   # OCR unit tests
│
├── rule_engine/
│   ├── engine.py                # Main rule engine orchestrator
│   ├── models.py                # Pydantic data contracts (OCRField, OCRInput, etc.)
│   ├── rules.json               # Configurable Legal Metrology rules
│   ├── scorer.py                # Score calculation logic
│   ├── validator.py             # Presence validation & confidence checking
│   └── test_engine.py           # 8 core rule engine test cases
│
├── frontend/                    # Flutter mobile application
│   ├── lib/
│   │   ├── core/                # Colors, theme, API constants
│   │   ├── models/              # VerificationResult, Violation, History models
│   │   ├── services/            # HTTP ApiService client
│   │   ├── screens/             # Home, Scan, Processing, Result, History
│   │   ├── widgets/             # StatusBadge, ScoreIndicator, FieldChecklist
│   │   └── main.dart            # Flutter entrypoint
│   └── test/                    # Flutter unit & widget tests
│
├── database/                    # Database documentation and migrations
├── docs/                        # Architecture, API contract, and dev guides
├── tests/fixtures/              # Sample test fixture images
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 6. Quick Start & Setup

### Prerequisites
- Python 3.10+
- Flutter SDK 3.41+
- Git

### 1. Install Backend Dependencies
```bash
pip install -r backend/requirements.txt
```

### 2. Run Backend API Server
```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
* Interactive Swagger API Documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
* Health Check: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

### 3. Run Flutter Mobile Application
```bash
cd frontend
flutter pub get
flutter run
```

### 4. Run with Docker Compose
```bash
docker-compose up --build
```

---

## 7. Verification & Automated Test Suites

The codebase includes comprehensive automated test suites across all modules:

### Run All Python Test Suites (28 Tests)
```bash
python -m pytest rule_engine/test_engine.py ocr/tests/ backend/tests/ -v
```

### Run Flutter Unit & Widget Test Suites (10 Tests)
```bash
cd frontend
flutter test
```

**Total Automated Tests**: **38 tests across Python and Flutter — all passing.**

---

## 8. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | System health check and metadata |
| `POST` | `/verify-label` | Upload label image & execute verification pipeline |
| `GET` | `/verification/{id}` | Fetch previous verification record by ID |
| `GET` | `/verifications` | Fetch paginated historical verification logs |

---

## 9. OCR Contract Specification

The OCR service extracts detected text into the structured format consumed by the Rule Engine:

```json
{
  "fields": {
    "mrp": {
      "value": "350.00",
      "confidence": 0.96
    },
    "net_quantity": {
      "value": "500 g",
      "confidence": 0.94
    },
    "manufacturer": {
      "value": "ABC Natural Foods Pvt Ltd",
      "confidence": 0.91
    },
    "packing_date": {
      "value": "08/2026",
      "confidence": 0.88
    },
    "consumer_care": {
      "value": "1800-123-4567",
      "confidence": 0.83
    }
  }
}
```

---

## 10. Demo Workflow with Fixtures

Pre-generated test label fixtures are available in `tests/fixtures/`:
1. `sample_compliant.jpg` — All 5 declarations present -> `COMPLIANT (100%)`
2. `sample_missing_mrp.jpg` — Missing MRP declaration -> `NON_COMPLIANT (80%, MRP_001 violation)`
3. `sample_multiple_violations.jpg` — Missing MRP and Manufacturer -> `NON_COMPLIANT (60%, 2 violations)`
4. `sample_blurry_unreadable.jpg` — Low confidence blurred text -> `REVIEW_REQUIRED`

To regenerate fixtures at any time:
```bash
python tests/fixtures/generate_fixtures.py
```