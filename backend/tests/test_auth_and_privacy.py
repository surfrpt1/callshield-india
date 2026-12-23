"""Tests for authentication, strict private call log isolation, CSV import/export, and account deletion."""
from datetime import datetime, timezone


def _register_and_headers(client, username: str, password: str = "StrongPass123!"):
    res = client.post("/api/auth/register", json={"username": username, "password": password})
    assert res.status_code == 201, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_personal_call_records_strictly_isolated_between_users(client):
    # Unauthenticated access must be rejected
    unauth = client.get("/api/call-history")
    assert unauth.status_code == 401

    headers_a = _register_and_headers(client, "alice_india")
    headers_b = _register_and_headers(client, "bob_india")

    # Alice adds a private call record
    add_res = client.post(
        "/api/call-history",
        headers=headers_a,
        json={
            "phone_number": "9877788899",
            "call_timestamp": datetime.now(timezone.utc).isoformat(),
            "duration_seconds": 12,
            "category": "automated_silent",
            "notes": "Private note only Alice should see",
        },
    )
    assert add_res.status_code == 201
    record_id = add_res.json()["id"]

    # Alice sees her record
    list_a = client.get("/api/call-history", headers=headers_a)
    assert list_a.status_code == 200
    assert len(list_a.json()) == 1

    # Bob MUST NOT see Alice's private record or be able to delete it
    list_b = client.get("/api/call-history", headers=headers_b)
    assert list_b.status_code == 200
    assert len(list_b.json()) == 0

    del_b = client.delete(f"/api/call-history/{record_id}", headers=headers_b)
    assert del_b.status_code == 404

    # Public community lookup MUST NOT expose Alice's private call record
    pub = client.get("/api/numbers/lookup", params={"q": "9877788899"})
    assert pub.status_code == 200
    assert pub.json()["found"] is False


def test_csv_import_export_and_account_deletion(client):
    headers = _register_and_headers(client, "csv_tester")

    csv_content = (
        "phone_number,call_timestamp,duration_seconds,category,caller_id_label,notes\n"
        "9812345678,2026-12-20T10:30:00Z,5,automated_silent,AutoDial,Dropped quickly\n"
        "invalid_num,2026-12-20T11:00:00Z,0,unknown,,Should skip\n"
    )
    imp = client.post(
        "/api/call-history/import-csv",
        headers=headers,
        files={"file": ("calls.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    assert imp.status_code == 200
    assert imp.json()["imported"] == 1
    assert imp.json()["skipped"] == 1

    exp_csv = client.get("/api/call-history/export-csv", headers=headers)
    assert exp_csv.status_code == 200
    assert "+919812345678" in exp_csv.text

    # Full personal data export
    exp_json = client.get("/api/auth/export", headers=headers)
    assert exp_json.status_code == 200
    assert len(exp_json.json()["personal_call_records"]) == 1

    # Account deletion
    del_acc = client.delete("/api/auth/account", headers=headers)
    assert del_acc.status_code == 200

    # Token is no longer valid after deletion
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 401
