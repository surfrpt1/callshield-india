"""API integration tests for spam reporting, duplicate detection, PII blocking, and lookup."""
from datetime import datetime, timedelta, timezone


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"


def test_submit_report_and_duplicate_detection(client):
    ts = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    payload = {
        "phone_number": "9844455566",
        "call_timestamp": ts,
        "category": "suspected_scam",
        "description": "Caller demanded urgent KYC update via suspicious link.",
        "caller_id_label": "Fake KYC Desk",
    }

    r1 = client.post("/api/reports", data=payload)
    assert r1.status_code == 201, r1.text
    data = r1.json()
    assert data["normalized_number"] == "+919844455566"
    assert data["is_demo"] is False

    # Same client submitting same number within 24h should trigger 409 duplicate detection
    r2 = client.post("/api/reports", data=payload)
    assert r2.status_code == 409
    assert "Duplicate report" in r2.json()["detail"]

    # Lookup should return normalized intelligence with caller-ID disclaimer
    lookup = client.get("/api/numbers/lookup", params={"q": "09844455566"})
    assert lookup.status_code == 200
    intel = lookup.json()
    assert intel["found"] is True
    assert intel["total_reports"] == 1
    assert intel["verification_status"] == "unverified_allegation"
    assert "spoofed" in intel["caller_id_disclaimer"].lower()


def test_pii_blocked_in_public_spam_report(client):
    ts = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    r = client.post(
        "/api/reports",
        data={
            "phone_number": "9855566677",
            "call_timestamp": ts,
            "category": "harassment",
            "description": "Caller email is person@example.com and harassed me repeatedly.",
        },
    )
    assert r.status_code == 400
    assert "personal identifying information" in r.json()["detail"].lower()


def test_invalid_evidence_upload_rejected(client):
    ts = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    r = client.post(
        "/api/reports",
        data={
            "phone_number": "9866677788",
            "call_timestamp": ts,
            "category": "telemarketing",
            "description": "Unsolicited promotional call selling credit cards.",
        },
        files={"evidence": ("malware.exe", b"MZ\x90\x00", "application/x-msdownload")},
    )
    assert r.status_code == 400
    assert "Unsupported evidence file type" in r.json()["detail"]
