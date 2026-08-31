# SIH 26034 — Development Guide

## Environment Prerequisites
- Python 3.10+
- Flutter 3.41+ / Dart 3.11+
- Git

## 1. Backend Setup & Run

```bash
# 1. Install dependencies
pip install -r backend/requirements.txt

# 2. Run backend dev server
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
Swagger UI will be available at `http://127.0.0.1:8000/docs`.

## 2. Running Automated Tests

```bash
# Run all Python test suites (Rule Engine + OCR + Backend + E2E)
python -m pytest rule_engine/test_engine.py ocr/tests/ backend/tests/ -v

# Run Flutter mobile tests
cd frontend
flutter test
```

## 3. Running Flutter Mobile App

```bash
cd frontend
flutter pub get
flutter run
```

## 4. Running with Docker Compose

```bash
docker-compose up --build
```
