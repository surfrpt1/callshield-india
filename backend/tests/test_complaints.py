"""Tests for TRAI & Telecom Operator UCC Complaint Generator (JSON, CSV, PDF, 7-day window)."""
from datetime import datetime, timedelta, timezone


def test_generate_jio_complaint_and_window_assessment(client):
    now = datetime.now(timezone.utc)
    payload = {
        "operator": "jio",
        "complainant_name": "Test Subscriber",
        "complainant_number": "9810010010",
        "complainant_circle": "Rajasthan",
        "dnd_registered": True,
        "incidents": [
            {
                "phone_number": "9820020020",
                "call_timestamp": (now - timedelta(days=2)).isoformat(),
                "category": "telemarketing",
                "description": "Unsolicited personal loan offer from 10-digit mobile number.",
                "caller_id_label": "Loan Agent",
                "evidence_note": "Call screenshot saved",
            },
            {
                "phone_number": "1409123456",
                "call_timestamp": (now - timedelta(days=12)).isoformat(),
                "category": "telemarketing",
                "description": "Older promotional call beyond 7 days.",
            },
        ],
    }

    res = client.post("/api/complaints/generate", json=payload)
    assert res.status_code == 200, res.text
    data = res.json()
    assert "Reliance Jio" in data["operator_display_name"]
    assert len(data["window_assessments"]) == 2
    assert data["window_assessments"][0]["eligibility"] == "actionable_complaint"
    assert data["window_assessments"][1]["eligibility"] == "informational_report"
    assert "NEVER submits complaints automatically" in data["authorization_notice"]
    assert "+91 98200 20020" in data["email_body"]

    # CSV export
    csv_res = client.post("/api/complaints/export-csv", json=payload)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "+919820020020" in csv_res.text

    # PDF export
    pdf_res = client.post("/api/complaints/export-pdf", json=payload)
    assert pdf_res.status_code == 200
    assert "application/pdf" in pdf_res.headers["content-type"]
    assert pdf_res.content.startswith(b"%PDF-")
