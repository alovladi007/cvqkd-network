"""ETSI GS QKD 014 v1.1.1 — REST-based Key Delivery API for QKD.

Implements the three endpoints required by §6 of the standard:

  GET  /api/v1/keys/{slave_SAE_ID}/status
  POST /api/v1/keys/{slave_SAE_ID}/enc_keys
  POST /api/v1/keys/{slave_SAE_ID}/dec_keys

For demo / portfolio purposes this app is configured at startup with a
single backbone connecting two SAE (Secure Application Entity) IDs.

Run locally:
    uvicorn api.etsi_qkd_014:app --reload
"""

from __future__ import annotations
import base64
import secrets
from typing import List, Optional
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel, Field

from network.backbone import Backbone
from network.trusted_node import TrustedNode


# ---------------------------------------------------------------------------
# Standard-mandated payload schemas (ETSI GS QKD 014 §6.3)
# ---------------------------------------------------------------------------


class StatusResponse(BaseModel):
    """Per ETSI GS QKD 014 §6.3.1."""
    source_KME_ID: str
    target_KME_ID: str
    master_SAE_ID: str
    slave_SAE_ID: str
    key_size: int = Field(..., description="default key size in bits")
    stored_key_count: int
    max_key_count: int
    max_key_per_request: int
    max_key_size: int
    min_key_size: int
    max_SAE_ID_count: int


class KeyRequest(BaseModel):
    """Per ETSI GS QKD 014 §6.3.2 (get_key request body)."""
    number: int = Field(default=1, ge=1, le=10)
    size: int = Field(default=256, ge=64, le=1024)
    additional_slave_SAE_IDs: Optional[List[str]] = None


class Key(BaseModel):
    """Per ETSI GS QKD 014 §6.3.3."""
    key_ID: str
    key: str        # base64-encoded key material


class KeyContainer(BaseModel):
    keys: List[Key]


class KeyIDRequest(BaseModel):
    """Per ETSI GS QKD 014 §6.3.4 (get_key_with_key_ids request body)."""
    key_IDs: List[dict]   # list of {"key_ID": "..."} per the spec


# ---------------------------------------------------------------------------
# Demo configuration
# ---------------------------------------------------------------------------

MASTER_SAE_ID = "siteA-app-01"
SLAVE_SAE_ID  = "siteB-app-01"
SOURCE_KME_ID = "kme-siteA"
TARGET_KME_ID = "kme-siteB"

DEFAULT_KEY_SIZE_BITS = 256
MAX_KEY_COUNT         = 1000
MAX_KEYS_PER_REQUEST  = 10
MAX_KEY_SIZE_BITS     = 1024
MIN_KEY_SIZE_BITS     = 64

# Stand-in for "PQC key delivered by sister project". In production this
# would be the output of an ML-KEM-768 encapsulation on the trusted-node
# hardware (see github.com/alovladi007/pqc-riscv-system).
_PQC_OVERLAY_KEY = secrets.token_bytes(32)

# Backbone with two trusted nodes between Site A and Site B.
_BACKBONE = Backbone(
    site_a=MASTER_SAE_ID,
    site_b=SLAVE_SAE_ID,
    nodes=[
        TrustedNode(name="kme-hartford"),
        TrustedNode(name="kme-new-haven"),
    ],
)

# Server-side key store: key_ID -> raw key bytes
_DELIVERED_KEYS: dict[str, bytes] = {}


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------


app = FastAPI(
    title="CV-QKD Network — ETSI GS QKD 014 stub",
    version="0.1.0",
    description="Reference REST API for key delivery in a CV-QKD trusted-node "
                "network with hybrid PQC + QKD key management.",
)


def _validate_slave(slave_id: str) -> None:
    if slave_id != SLAVE_SAE_ID:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown slave_SAE_ID {slave_id!r}; this demo only knows "
                   f"{SLAVE_SAE_ID!r}.",
        )


@app.get("/api/v1/keys/{slave_SAE_ID}/status", response_model=StatusResponse)
async def get_status(slave_SAE_ID: str = Path(...)) -> StatusResponse:
    """ETSI GS QKD 014 §6.1 — Get_status."""
    _validate_slave(slave_SAE_ID)
    return StatusResponse(
        source_KME_ID=SOURCE_KME_ID,
        target_KME_ID=TARGET_KME_ID,
        master_SAE_ID=MASTER_SAE_ID,
        slave_SAE_ID=SLAVE_SAE_ID,
        key_size=DEFAULT_KEY_SIZE_BITS,
        stored_key_count=len(_DELIVERED_KEYS),
        max_key_count=MAX_KEY_COUNT,
        max_key_per_request=MAX_KEYS_PER_REQUEST,
        max_key_size=MAX_KEY_SIZE_BITS,
        min_key_size=MIN_KEY_SIZE_BITS,
        max_SAE_ID_count=1,
    )


@app.post("/api/v1/keys/{slave_SAE_ID}/enc_keys", response_model=KeyContainer)
async def get_key(slave_SAE_ID: str, request: KeyRequest) -> KeyContainer:
    """ETSI GS QKD 014 §6.2 — Get_key (master-side request)."""
    _validate_slave(slave_SAE_ID)
    if request.size > MAX_KEY_SIZE_BITS or request.size < MIN_KEY_SIZE_BITS:
        raise HTTPException(status_code=400, detail="size out of bounds")
    if request.size % 8:
        raise HTTPException(status_code=400, detail="size must be a multiple of 8")

    n_bytes = request.size // 8
    out: list[Key] = []
    for _ in range(request.number):
        e2e_key, _per_hop = _BACKBONE.derive_end_to_end_key(
            pqc_key=_PQC_OVERLAY_KEY, n_bytes=n_bytes,
        )
        key_id = str(uuid4())
        _DELIVERED_KEYS[key_id] = e2e_key
        out.append(Key(key_ID=key_id,
                       key=base64.standard_b64encode(e2e_key).decode("ascii")))
    return KeyContainer(keys=out)


@app.post("/api/v1/keys/{slave_SAE_ID}/dec_keys", response_model=KeyContainer)
async def get_key_with_key_ids(slave_SAE_ID: str,
                               request: KeyIDRequest) -> KeyContainer:
    """ETSI GS QKD 014 §6.3 — Get_key_with_key_IDs (slave-side request).

    In a real deployment this lets the slave SAE retrieve a key the master
    already requested by passing the key_ID. Here it looks up the previously-
    delivered key in the in-process store.
    """
    _validate_slave(slave_SAE_ID)
    out: list[Key] = []
    for spec in request.key_IDs:
        key_id = spec.get("key_ID")
        if not key_id:
            raise HTTPException(status_code=400,
                                detail="each key_IDs entry must carry key_ID")
        if key_id not in _DELIVERED_KEYS:
            raise HTTPException(status_code=404,
                                detail=f"unknown key_ID {key_id!r}")
        out.append(Key(key_ID=key_id,
                       key=base64.standard_b64encode(
                           _DELIVERED_KEYS[key_id]).decode("ascii")))
    return KeyContainer(keys=out)
