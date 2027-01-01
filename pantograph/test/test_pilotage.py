"""Sécurités de pilotage.py, vérifiées avec le faux bus (sans la maquette)."""
import math

import pytest

from pantograph import calibration as cal
from pantograph import pilotage as pil
from pantograph.ax12 import FakeBus
from pantograph.kinematics import mgi
from pantograph.trajectoires import CERCLE, HOME, SEGMENT, cercle, segment

ID1, ID4 = cal.MOTEUR_Q1["id"], cal.MOTEUR_Q4["id"]
P1, P4 = pil.consignes([HOME])[0]       # positions moteur de la position de repos
PRES = {ID1: P1 + 10, ID4: P4 - 10}     # bras posés à la main près de la position de repos


def bus(**options):
    return FakeBus((ID1, ID4), start=dict(PRES), **options)


def actions(b, nom):
    return [entree for entree in b.log if entree[0] == nom]


@pytest.mark.parametrize("points", [[HOME], segment(*SEGMENT), cercle(*CERCLE)])
def test_les_trois_formes_passent(points):
    b = bus()
    assert pil.dessiner(b, points, vitesse=40) < 1.0   # mm, à la résolution des moteurs près
    assert b.log[-2:] == [("couple", ID1, False), ("couple", ID4, False)]  # couple coupé à la fin


def test_consigne_mise_a_la_position_actuelle_avant_le_couple():
    """Une ancienne consigne reste en mémoire dans le moteur : activer le couple ne doit pas y aller."""
    b = bus(goal={ID1: 40, ID4: 990})
    pil.dessiner(b, [HOME], vitesse=40)
    for i in (ID1, ID4):
        premiere_consigne = next(k for k, e in enumerate(b.log) if e[0] == "consigne" and e[1] == i)
        couple_on = next(k for k, e in enumerate(b.log) if e == ("couple", i, True))
        assert premiere_consigne < couple_on
        assert b.log[premiere_consigne][2] == PRES[i]   # la première consigne est la position actuelle


def test_vitesse_non_prise_en_compte_refusee():
    b = bus(perdus={"vitesse"})
    with pytest.raises(pil.Arret, match="vitesse relue"):
        pil.dessiner(b, [HOME], vitesse=40)
    assert ("couple", ID1, True) not in b.log and ("couple", ID4, True) not in b.log
    assert b.pos == PRES                                # rien n'a bougé


@pytest.mark.parametrize("pos", [10, 1010])
def test_bras_dans_la_zone_sans_mesure_refuse(pos):
    b = FakeBus((ID1, ID4), start={ID1: P1, ID4: pos})
    with pytest.raises(pil.Arret, match="zone sans mesure"):
        pil.dessiner(b, [HOME], vitesse=40)
    assert actions(b, "consigne") == []


def test_bras_hors_des_limites_refuse():
    b = FakeBus((ID1, ID4), start={ID1: P1, ID4: 870})  # q4 < 0° : sous la limite de calibration
    with pytest.raises(pil.Arret, match="hors des limites"):
        pil.dessiner(b, [HOME], vitesse=40)


def test_moteur_en_mode_roue_refuse():
    b = bus(limites=(0, 0))
    with pytest.raises(pil.Arret, match="mode roue"):
        pil.dessiner(b, [HOME], vitesse=40)


def test_approche_par_petits_pas():
    depart = (math.radians(160.0), math.radians(10.0))
    etapes = pil.approche(depart, mgi(*HOME))
    pas_max = math.ceil(pil.PAS_APPROCHE * cal.UNITES_PAR_DEGRE)
    precedent = (cal.angle_vers_position(cal.MOTEUR_Q1, depart[0]),
                 cal.angle_vers_position(cal.MOTEUR_Q4, depart[1]))
    for etape in etapes:
        assert all(abs(a - b) <= pas_max for a, b in zip(etape, precedent))
        precedent = etape
    assert etapes[-1] == (P1, P4)


def test_bras_bloque_coupe_le_couple():
    b = bus(bloque={ID4: P4 - 40})                      # le bras 2 ne peut pas atteindre la consigne
    with pytest.raises(pil.Arret, match="trop loin de la consigne"):
        pil.dessiner(b, segment(*SEGMENT), vitesse=40)
    assert b.log[-2:] == [("couple", ID1, False), ("couple", ID4, False)]


def test_dessin_hors_limites_refuse_avant_tout_mouvement():
    b = bus()
    with pytest.raises(ValueError):
        pil.dessiner(b, cercle(HOME, 40.0), vitesse=40)
    assert b.log == []
