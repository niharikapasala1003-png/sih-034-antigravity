"""
Automated API and database persistence tests for FastAPI backend.
"""

import io
from PIL import Image, ImageDraw
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from sqlalchemy.pool import StaticPool
from backend.app.main import app
from backend.app.db.session import Base, get_db
from backend.app.schemas.verification import VerificationResponse
from rule_engine.models import OCRInput, OCRField

# Test in-memory SQLite database using StaticPool so all threads/sessions share tables
TEST_DATABASE_URL = "sqlite:///:memory:"
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _create_sample_image_bytes(text_lines=None) -> bytes:
    """Generate a sample JPEG image in memory with optional text."""
    img = Image.new("RGB", (600, 400), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    if text_lines:
        y = 20
        for line in text_lines:
            draw.text((20, y), line, fill=(0, 0, 0))
            y += 40
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "service" in data


def test_invalid_extension_rejected(client):
    response = client.post(
        "/verify-label",
        files={"file": ("test.txt", b"plain text content", "text/plain")},
    )
    assert response.status_code == 400
    assert "Unsupported file extension" in response.json()["detail"]


def test_corrupt_image_rejected(client):
    response = client.post(
        "/verify-label",
        files={"file": ("test.jpg", b"corrupted bytes not an image", "image/jpeg")},
    )
    assert response.status_code == 400
    assert "not a valid or readable image" in response.json()["detail"]


def test_verify_label_with_image_upload(client, monkeypatch):
    """Test full verify-label endpoint with mocked OCR extraction."""
    from backend.app.services.ocr_service import BackendOCRService

    def mock_extract(self, image_bytes):
        ocr_input = OCRInput(
            fields={
                "mrp": OCRField(value="149.00", confidence=0.95),
                "net_quantity": OCRField(value="500 g", confidence=0.92),
                "manufacturer": OCRField(value="ABC Foods Pvt Ltd", confidence=0.90),
                "packing_date": OCRField(value="08/2026", confidence=0.88),
                "consumer_care": OCRField(value="1800-123-4567", confidence=0.85),
            }
        )
        return ocr_input, [], {}

    monkeypatch.setattr(BackendOCRService, "extract_from_image_bytes", mock_extract)

    img_bytes = _create_sample_image_bytes(["Label Sample"])
    response = client.post(
        "/verify-label",
        files={"file": ("label.jpg", img_bytes, "image/jpeg")},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "COMPLIANT"
    assert data["score"] == 100
    assert data["violations"] == []
    assert len(data["passed_rules"]) == 5
    assert data["unreadable_fields"] == []
    assert "id" in data
    assert "mrp" in data["fields_detected"]

    # Verify we can query this verification by ID
    v_id = data["id"]
    get_res = client.get(f"/verification/{v_id}")
    assert get_res.status_code == 200
    assert get_res.json()["id"] == v_id
    assert get_res.json()["status"] == "COMPLIANT"


def test_verifications_history(client, monkeypatch):
    from backend.app.services.ocr_service import BackendOCRService

    def mock_extract(self, image_bytes):
        # Missing MRP -> NON_COMPLIANT
        ocr_input = OCRInput(
            fields={
                "net_quantity": OCRField(value="500 g", confidence=0.92),
                "manufacturer": OCRField(value="ABC Foods Pvt Ltd", confidence=0.90),
                "packing_date": OCRField(value="08/2026", confidence=0.88),
                "consumer_care": OCRField(value="1800-123-4567", confidence=0.85),
            }
        )
        return ocr_input, [], {}

    monkeypatch.setattr(BackendOCRService, "extract_from_image_bytes", mock_extract)

    img_bytes = _create_sample_image_bytes()
    res1 = client.post("/verify-label", files={"file": ("test_missing_mrp.jpg", img_bytes, "image/jpeg")})
    assert res1.status_code == 200
    assert res1.json()["status"] == "NON_COMPLIANT"

    # Query history
    hist_res = client.get("/verifications")
    assert hist_res.status_code == 200
    hist_data = hist_res.json()
    assert hist_data["total"] >= 1
    assert hist_data["items"][0]["status"] == "NON_COMPLIANT"
    assert hist_data["items"][0]["violations_count"] == 1


def test_get_nonexistent_verification_returns_404(client):
    response = client.get("/verification/non-existent-uuid-12345")
    assert response.status_code == 404
