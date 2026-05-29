"""Hybrid PQC + QKD key derivation.

Combines a QKD-derived key with a PQC-derived key (ML-KEM, here represented
by an opaque 32-byte secret since the real Kyber accelerator lives in the
sister repo `pqc-riscv-system`). HKDF over the concatenation yields the
session key consumed by IPsec / MACsec / TLS.

The whole point of the overlay: if either the QKD layer is broken
(implementation attack) OR the PQC layer is broken (quantum computer
breaks Kyber), the session is still confidential as long as the OTHER
layer holds. See docs/threat-model.md.

This follows NIST SP 800-56C Rev. 2 §4.1: combination of two key-
derivation inputs via concatenation followed by an approved KDF.
"""

from __future__ import annotations
import hashlib
import hmac


def _hkdf_extract(salt: bytes, ikm: bytes) -> bytes:
    if not salt:
        salt = b"\x00" * hashlib.sha256().digest_size
    return hmac.new(salt, ikm, hashlib.sha256).digest()


def _hkdf_expand(prk: bytes, info: bytes, length: int) -> bytes:
    blocks = b""
    t_prev = b""
    counter = 1
    while len(blocks) < length:
        t_prev = hmac.new(prk, t_prev + info + bytes([counter]), hashlib.sha256).digest()
        blocks += t_prev
        counter += 1
    return blocks[:length]


def hkdf_sha256(ikm: bytes, salt: bytes, info: bytes, length: int) -> bytes:
    prk = _hkdf_extract(salt, ikm)
    return _hkdf_expand(prk, info, length)


def combine_qkd_and_pqc(
    qkd_key: bytes,
    pqc_key: bytes,
    *,
    context_info: bytes = b"cvqkd-network/hybrid/v1",
    out_length: int = 32,
) -> bytes:
    """Return HKDF-SHA256(qkd_key || pqc_key, info=context).

    Salt is fixed to all zeros (HKDF default). Context_info carries the
    protocol+version so future revisions don't accidentally produce the
    same output from the same inputs.
    """
    if not qkd_key:
        raise ValueError("qkd_key must be non-empty")
    if not pqc_key:
        raise ValueError("pqc_key must be non-empty")
    if out_length <= 0 or out_length > 255 * 32:
        raise ValueError("out_length out of range for HKDF-SHA256")

    ikm = qkd_key + pqc_key
    return hkdf_sha256(ikm, salt=b"", info=context_info, length=out_length)
