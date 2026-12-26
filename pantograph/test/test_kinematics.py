import numpy as np
import pytest

from pantograph.kinematics import L2, L3, articulations, mgd, mgi

# Quelques configurations de l'espace de travail : angles moteurs (q1, q4) en degrés
CONFIGS = [(95, 55), (110, 65), (125, 75), (100, 70)]


@pytest.mark.parametrize("q1, q4", CONFIGS)
def test_longueurs_des_barres(q1, q4):
    """Le MGD respecte les longueurs des barres A2-A3 et A3-A4."""
    A2, A3, A4 = articulations(*np.radians([q1, q4]))
    assert np.linalg.norm(A3 - A2) == pytest.approx(L2)
    assert np.linalg.norm(A4 - A3) == pytest.approx(L3)


@pytest.mark.parametrize("pen", [(0, 0), (-20, 10)])
@pytest.mark.parametrize("q1, q4", CONFIGS)
def test_mgi_inverse_le_mgd(q1, q4, pen):
    """MGI(MGD(q1, q4)) redonne (q1, q4), avec ou sans décalage du crayon."""
    q = np.radians([q1, q4])
    x, y = mgd(*q, pen=pen)
    assert mgi(x, y, pen=pen) == pytest.approx(q)


def test_position_inatteignable():
    with pytest.raises(ValueError):
        mgi(1000, 1000)


def test_point_entre_les_moteurs_refuse():
    """Entre les moteurs, le MGI trouverait des angles... qui, coudes vers l'extérieur,
    mettraient le crayon ailleurs (vers (52, 129) mm) : il doit refuser."""
    with pytest.raises(ValueError, match="autre mode"):
        mgi(70.0, 0.0)
