import pytest

from network.backbone import Backbone, _xor_bytes
from network.trusted_node import TrustedNode


class TestBackbone:
    def test_direct_link_no_intermediate(self):
        bb = Backbone(site_a="A", site_b="B")
        assert bb.hop_count == 1
        e2e, per_hop = bb.derive_end_to_end_key(pqc_key=b"\xAA" * 32)
        assert len(e2e) == 32
        assert len(per_hop) == 1

    def test_three_hop_chain(self):
        bb = Backbone(site_a="A", site_b="B",
                      nodes=[TrustedNode("N1"), TrustedNode("N2")])
        assert bb.hop_count == 3
        e2e, per_hop = bb.derive_end_to_end_key(pqc_key=b"\xCC" * 32, n_bytes=32)
        assert len(e2e) == 32
        assert len(per_hop) == 3

    def test_keys_distributed_to_correct_nodes(self):
        n1 = TrustedNode("N1")
        n2 = TrustedNode("N2")
        bb = Backbone(site_a="A", site_b="B", nodes=[n1, n2])
        bb.derive_end_to_end_key(pqc_key=b"\xCC" * 32)

        # n1 should have outbound key to N2 (the hop in the middle) AND
        # inbound key from A
        assert n1.keys_available("A", "inbound") == 1
        assert n1.keys_available("N2", "outbound") == 1
        # n2 should have inbound from N1 and outbound to B
        assert n2.keys_available("N1", "inbound") == 1
        assert n2.keys_available("B", "outbound") == 1

    def test_different_pqc_changes_e2e_key(self):
        bb = Backbone(site_a="A", site_b="B",
                      nodes=[TrustedNode("N1")])
        k1, _ = bb.derive_end_to_end_key(pqc_key=b"\x01" * 32)
        # New backbone (so per-hop QKD is rerolled)
        bb2 = Backbone(site_a="A", site_b="B",
                       nodes=[TrustedNode("N1")])
        k2, _ = bb2.derive_end_to_end_key(pqc_key=b"\x02" * 32)
        assert k1 != k2

    def test_xor_bytes(self):
        assert _xor_bytes(b"\x01\x02\x03", b"\x10\x20\x30") == b"\x11\x22\x33"
        with pytest.raises(ValueError):
            _xor_bytes(b"\x01", b"\x01\x02")
