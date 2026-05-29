import os
import pytest

from network.hybrid_kdf import combine_qkd_and_pqc, hkdf_sha256


class TestHybridKDF:
    def test_deterministic(self):
        q = b"\x11" * 32
        p = b"\x22" * 32
        a = combine_qkd_and_pqc(q, p)
        b = combine_qkd_and_pqc(q, p)
        assert a == b

    def test_different_inputs_produce_different_keys(self):
        a = combine_qkd_and_pqc(b"\x01" * 32, b"\x02" * 32)
        b = combine_qkd_and_pqc(b"\x01" * 32, b"\x03" * 32)
        c = combine_qkd_and_pqc(b"\xFF" * 32, b"\x02" * 32)
        assert len({a, b, c}) == 3

    def test_context_separation(self):
        """Different context_info MUST produce different outputs from the
        same (qkd, pqc) inputs — this is the protocol-versioning guarantee.
        """
        a = combine_qkd_and_pqc(b"\x11" * 32, b"\x22" * 32, context_info=b"v1")
        b = combine_qkd_and_pqc(b"\x11" * 32, b"\x22" * 32, context_info=b"v2")
        assert a != b

    @pytest.mark.parametrize("L", [16, 32, 64, 128])
    def test_length_param(self, L):
        out = combine_qkd_and_pqc(b"\xAA" * 32, b"\xBB" * 32, out_length=L)
        assert len(out) == L

    def test_empty_inputs_rejected(self):
        with pytest.raises(ValueError):
            combine_qkd_and_pqc(b"", b"\x22" * 32)
        with pytest.raises(ValueError):
            combine_qkd_and_pqc(b"\x11" * 32, b"")

    def test_out_length_bounds(self):
        with pytest.raises(ValueError):
            combine_qkd_and_pqc(b"\x11" * 32, b"\x22" * 32, out_length=0)
        with pytest.raises(ValueError):
            combine_qkd_and_pqc(b"\x11" * 32, b"\x22" * 32, out_length=10000)


class TestRawHKDF:
    """RFC 5869 test vector smoke test for HKDF-SHA256."""

    def test_rfc5869_test_case_1(self):
        # Test Case 1 from RFC 5869 §A.1
        ikm  = bytes.fromhex("0b" * 22)
        salt = bytes.fromhex("000102030405060708090a0b0c")
        info = bytes.fromhex("f0f1f2f3f4f5f6f7f8f9")
        out  = hkdf_sha256(ikm, salt, info, length=42)
        expected = bytes.fromhex(
            "3cb25f25faacd57a90434f64d0362f2a"
            "2d2d0a90cf1a5a4c5db02d56ecc4c5bf"
            "34007208d5b887185865"
        )
        assert out == expected
