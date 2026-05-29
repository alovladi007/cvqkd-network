"""ETSI GS QKD 014 conformance smoke tests.

These cover the three endpoints' happy paths plus the most common error
cases. Not a full conformance pack — that's Phase 3 — but enough to fail
the build if the response schema regresses.
"""

import base64
import pytest
from fastapi.testclient import TestClient

from api.etsi_qkd_014 import app, SLAVE_SAE_ID, MASTER_SAE_ID


@pytest.fixture
def client():
    return TestClient(app)


def test_get_status_happy(client):
    r = client.get(f"/api/v1/keys/{SLAVE_SAE_ID}/status")
    assert r.status_code == 200
    body = r.json()
    # Required fields per ETSI GS QKD 014 §6.3.1
    for k in ["source_KME_ID", "target_KME_ID", "master_SAE_ID",
              "slave_SAE_ID", "key_size", "stored_key_count",
              "max_key_count", "max_key_per_request",
              "max_key_size", "min_key_size", "max_SAE_ID_count"]:
        assert k in body
    assert body["master_SAE_ID"] == MASTER_SAE_ID
    assert body["slave_SAE_ID"]  == SLAVE_SAE_ID


def test_get_status_unknown_slave(client):
    r = client.get("/api/v1/keys/unknown-slave/status")
    assert r.status_code == 404


def test_get_key_single(client):
    r = client.post(f"/api/v1/keys/{SLAVE_SAE_ID}/enc_keys",
                    json={"number": 1, "size": 256})
    assert r.status_code == 200
    body = r.json()
    assert "keys" in body
    assert len(body["keys"]) == 1
    key0 = body["keys"][0]
    assert "key_ID" in key0
    assert "key" in key0
    # Key is base64 of 32 bytes for a 256-bit key
    raw = base64.standard_b64decode(key0["key"])
    assert len(raw) == 32


@pytest.mark.parametrize("n", [1, 2, 5, 10])
def test_get_key_multiple(client, n):
    r = client.post(f"/api/v1/keys/{SLAVE_SAE_ID}/enc_keys",
                    json={"number": n, "size": 128})
    assert r.status_code == 200
    body = r.json()
    assert len(body["keys"]) == n
    # All key_IDs unique
    ids = [k["key_ID"] for k in body["keys"]]
    assert len(set(ids)) == n


def test_get_key_size_out_of_bounds(client):
    r = client.post(f"/api/v1/keys/{SLAVE_SAE_ID}/enc_keys",
                    json={"number": 1, "size": 10000})
    assert r.status_code in (400, 422)


def test_get_key_size_not_multiple_of_8(client):
    r = client.post(f"/api/v1/keys/{SLAVE_SAE_ID}/enc_keys",
                    json={"number": 1, "size": 100})
    assert r.status_code == 400


def test_get_key_with_key_ids_roundtrip(client):
    """Request a key, then retrieve it by key_ID."""
    r = client.post(f"/api/v1/keys/{SLAVE_SAE_ID}/enc_keys",
                    json={"number": 1, "size": 256})
    assert r.status_code == 200
    key_id = r.json()["keys"][0]["key_ID"]
    original_key = r.json()["keys"][0]["key"]

    r2 = client.post(f"/api/v1/keys/{SLAVE_SAE_ID}/dec_keys",
                     json={"key_IDs": [{"key_ID": key_id}]})
    assert r2.status_code == 200
    assert r2.json()["keys"][0]["key_ID"] == key_id
    assert r2.json()["keys"][0]["key"] == original_key


def test_get_key_with_unknown_key_id(client):
    r = client.post(f"/api/v1/keys/{SLAVE_SAE_ID}/dec_keys",
                    json={"key_IDs": [{"key_ID": "deadbeef-not-a-real-id"}]})
    assert r.status_code == 404
