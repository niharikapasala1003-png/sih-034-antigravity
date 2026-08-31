# SIH 26034 — API Contract Specification

## Base URL
Default: `http://localhost:8000` (or `http://10.0.2.2:8000` on Android Emulator)

---

### 1. Health Check
* **Endpoint**: `GET /health` (also `GET /api/v1/health`)
* **Response (200 OK)**:
```json
{
  "status": "healthy",
  "service": "Legal Metrology Compliance Verification System",
  "version": "1.0.0",
  "timestamp": "2026-08-31T10:00:00Z"
}
```

---

### 2. Verify Commodity Label
* **Endpoint**: `POST /verify-label` (also `POST /api/v1/verify-label`)
* **Content-Type**: `multipart/form-data`
* **Parameters**:
  - `file`: Image file (JPEG, PNG, WEBP, BMP; max 15 MB)
* **Response (200 OK)**:
```json
{
  "id": "7b0a8e12-4c21-4f11-8f3a-32d84711a123",
  "status": "NON_COMPLIANT",
  "score": 80,
  "violations": [
    {
      "rule_id": "MRP_001",
      "field": "mrp",
      "detected_value": "",
      "severity": "HIGH",
      "reason": "MRP declaration is missing."
    }
  ],
  "passed_rules": [
    "QTY_001",
    "MFR_001",
    "DATE_001",
    "CARE_001"
  ],
  "unreadable_fields": [],
  "fields_detected": {
    "net_quantity": {
      "value": "500 g",
      "confidence": 0.94,
      "status": "PASS"
    },
    "manufacturer": {
      "value": "ABC Natural Foods Pvt Ltd",
      "confidence": 0.91,
      "status": "PASS"
    },
    "packing_date": {
      "value": "08/2026",
      "confidence": 0.88,
      "status": "PASS"
    },
    "consumer_care": {
      "value": "1800-123-4567",
      "confidence": 0.83,
      "status": "PASS"
    }
  },
  "filename": "label.jpg",
  "created_at": "2026-08-31T10:05:00Z",
  "summary": "Non-compliance detected. Missing/invalid mandatory declarations: MRP (MRP_001)."
}
```

---

### 3. Get Verification Record by ID
* **Endpoint**: `GET /verification/{id}` (also `GET /api/v1/verification/{id}`)
* **Response (200 OK)**: Full `VerificationResponse` object.
* **Error (404 Not Found)**: `{"detail": "Verification audit record with ID '...' not found."}`

---

### 4. Get Verification History
* **Endpoint**: `GET /verifications` (also `GET /api/v1/verifications`)
* **Query Parameters**:
  - `limit`: int (default: 20, max: 100)
  - `offset`: int (default: 0)
* **Response (200 OK)**:
```json
{
  "total": 1,
  "items": [
    {
      "id": "7b0a8e12-4c21-4f11-8f3a-32d84711a123",
      "created_at": "2026-08-31T10:05:00Z",
      "filename": "label.jpg",
      "status": "NON_COMPLIANT",
      "score": 80,
      "violations_count": 1,
      "unreadable_count": 0
    }
  ]
}
```
