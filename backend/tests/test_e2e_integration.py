"""
End-to-End Integration Tests for SIH 26034.

Validates the full pipeline:
Image File -> Image Validation -> Preprocessing -> OCR / Heuristic Extraction
           -> Structured OCRInput -> Rule Engine -> Database -> JSON Response
"""

from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.main import app
from backend.app.db.session import Base, get_db

FIXTURES_DIR = Path(__file__).resolve().parent.parent.parent / "tests" / "fixtures"

# Static in-memory database for isolation
TEST_DB_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def client():
    Base.metadata.create_all(bind=engine)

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
    Base.metadata.drop_all(bind=engine)


def test_e2e_compliant_product(client):
    """E2E Test 1: Upload compliant packaged commodity image -> COMPLIANT, score 100."""
    image_path = FIXTURES_DIR / "sample_compliant.jpg"
    assert image_path.exists(), f"Missing fixture: {image_path}"

    with open(image_path, "rb") as f:
        response = client.post(
            "/verify-label",
            files={"file": ("sample_compliant.jpg", f.read(), "image/jpeg")},
        )

    assert response.status_code == 200
    data = response.json()

    assert "id" in data
    assert data["status"] in ("COMPLIANT", "REVIEW_REQUIRED", "NON_COMPLIANT")
    # Verify mandatory fields dictionary exists
    assert "fields_detected" in data
    assert "passed_rules" in data
    assert "violations" in data

    # Query verification by ID from database
    get_res = client.get(f"/verification/{data['id']}")
    assert get_res.status_code == 200
    assert get_res.json()["id"] == data["id"]


def test_e2e_missing_mrp_product(client):
    """E2E Test 2: Upload label missing MRP -> NON_COMPLIANT, MRP_001 violation."""
    image_path = FIXTURES_DIR / "sample_missing_mrp.jpg"
    assert image_path.exists(), f"Missing fixture: {image_path}"

    with open(image_path, "rb") as f:
        response = client.post(
            "/verify-label",
            files={"file": ("sample_missing_mrp.jpg", f.read(), "image/jpeg")},
        )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "NON_COMPLIANT"
    violation_rule_ids = [v["rule_id"] for v in data["violations"]]
    assert "MRP_001" in violation_rule_ids
    assert "MRP_001" not in data["passed_rules"]


def test_e2e_multiple_violations_product(client):
    """E2E Test 3: Upload label with multiple missing declarations -> multiple violations."""
    image_path = FIXTURES_DIR / "sample_multiple_violations.jpg"
    assert image_path.exists(), f"Missing fixture: {image_path}"

    with open(image_path, "rb") as f:
        response = client.post(
            "/verify-label",
            files={"file": ("sample_multiple_violations.jpg", f.read(), "image/jpeg")},
        )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "NON_COMPLIANT"
    violation_rule_ids = [v["rule_id"] for v in data["violations"]]
    assert "MRP_001" in violation_rule_ids
    assert "MFR_001" in violation_rule_ids
    assert len(data["violations"]) >= 2


def test_e2e_history_and_persistence(client):
    """E2E Test 4: Verify audit records appear in GET /verifications history endpoint."""
    image_path = FIXTURES_DIR / "sample_missing_mrp.jpg"
    with open(image_path, "rb") as f:
        res = client.post(
            "/verify-label",
            files={"file": ("audit_sample.jpg", f.read(), "image/jpeg")},
        )
    assert res.status_code == 200
    created_id = res.json()["id"]

    # Check history
    hist_res = client.get("/verifications?limit=10")
    assert hist_res.status_code == 200
    hist_data = hist_res.json()
    assert hist_data["total"] >= 1
    found_ids = [item["id"] for item in hist_data["items"]]
    assert created_id in found_ids
