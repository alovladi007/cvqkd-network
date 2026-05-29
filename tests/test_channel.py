import math
import pytest

from sim.channel import FibreChannel


class TestFibre:
    def test_zero_length(self):
        c = FibreChannel(length_km=0)
        assert c.transmittance == 1.0
        assert c.total_loss_db == 0.0

    @pytest.mark.parametrize("L,expected_db", [(10, 2.0), (50, 10.0), (100, 20.0)])
    def test_loss_db_linear(self, L, expected_db):
        c = FibreChannel(length_km=L, loss_db_per_km=0.2)
        assert c.total_loss_db == pytest.approx(expected_db)

    def test_transmittance_at_50km(self):
        c = FibreChannel(length_km=50, loss_db_per_km=0.2)
        # 10 dB loss -> T = 0.1
        assert c.transmittance == pytest.approx(0.1, rel=1e-9)

    def test_transmittance_monotone(self):
        Ts = [FibreChannel(length_km=L).transmittance for L in range(0, 200, 10)]
        for a, b in zip(Ts, Ts[1:]):
            assert a > b

    @pytest.mark.parametrize("bad", [-1.0, -0.01])
    def test_negative_length_rejected(self, bad):
        with pytest.raises(ValueError):
            FibreChannel(length_km=bad)

    def test_negative_excess_noise_rejected(self):
        with pytest.raises(ValueError):
            FibreChannel(length_km=10, excess_noise_snu=-0.01)
