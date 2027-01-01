"""Modèles géométriques DIRECT et INVERSE du système 5 barres — À IMPLÉMENTER.

Les tests test/test_kinematics.py comparent ces fonctions à la simulation MuJoCo
(headless). Ils ÉCHOUENT tant que les fonctions ne sont pas implémentées.

Conventions (schéma cinématique du cours, repère R0) :
  * A1 = (0, 0) : axe du moteur gauche ; A5 = (l0, 0) : axe du moteur droit ;
  * q1 : angle ABSOLU (par rapport à x0) du bras gauche A1A2  (|A1A2| = l1) ;
  * q4 : angle ABSOLU (par rapport à x0) du bras droit  A5A4  (|A5A4| = l4) ;
  * avant-bras gauche A2A3 (l2), avant-bras droit A4A3 (l3), fermés en A3 ;
  * le stylo est fixé sur l'avant-bras gauche (link2), DÉCALÉ par rapport à A3 :
        P = A3 + pen_dx * u2 + pen_dy * v2
    avec u2 = (A3 - A2) / l2 et v2 = u2 tourné de +90° (vers la gauche de A2->A3).
  * toutes les longueurs en mètres, les angles en radians.

Mode d'assemblage attendu (celui du robot, du schéma et de la simulation) :
  * modèle direct : A3 est à GAUCHE du vecteur A2->A4 (le coude A3 "vers le haut",
    loin du bâti) ;
  * modèle inverse : A2 est à GAUCHE du vecteur A1->P (bras gauche "coude à gauche")
    et A4 est à DROITE du vecteur A5->A3 (bras droit "coude à droite").
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple
import math


@dataclass(frozen=True)
class Geometry:
    """Paramètres géométriques (m). Voir five_bars_description/config/geometry.yaml."""

    l0: float
    l1: float
    l2: float
    l3: float
    l4: float
    pen_dx: float
    pen_dy: float

def _intersection_cercles(c1, r1, c2, r2, cote):
    """Intersection de deux cercles (centre, rayon). None s'il n'y en a pas.

    cote = +1 : solution à gauche de la droite c1 -> c2, cote = -1 : à droite.
    """
    dx = c2[0] - c1[0]
    dy = c2[1] - c1[1]
    d = math.hypot(dx, dy)                       # distance entre les centres
    if d == 0 or d > r1 + r2 or d < abs(r1 - r2):
        return None                              # pas d'intersection
    a = (r1**2 - r2**2 + d**2) / (2 * d)         # distance de c1 au milieu de la corde
    h = math.sqrt(max(r1**2 - a**2, 0.0))        # demi-longueur de la corde
    ux = dx / d
    uy = dy / d                      # direction c1 -> c2
    return (c1[0] + a * ux - cote * h * uy,
            c1[1] + a * uy + cote * h * ux)

def forward_kinematics(q1: float, q4: float, geometry: Geometry) -> Optional[Tuple[float, float]]:
    #Modèle géométrique direct.

    g = geometry
    # A2 et A4 se calculent directement avec les angles moteurs
    A2 = (g.l1 * math.cos(q1), g.l1 * math.sin(q1))
    A4 = (g.l0 + g.l4 * math.cos(q4), g.l4 * math.sin(q4))
    # A3 est à l'intersection des cercles (A2, l2) et (A4, l3), du côté "haut"
    A3 = _intersection_cercles(A2, g.l2, A4, g.l3, +1)
    if A3 is None:
        return None
    # u = direction unitaire A2 -> A3 (le stylo est lié à cette barre)
    ux = (A3[0] - A2[0]) / g.l2
    uy = (A3[1] - A2[1]) / g.l2
    # stylo = A3 + pen_dx le long de u + pen_dy à gauche de u
    # En ne récupérant que A3[0] et A3[1], on peut casser le code pour montrer le bon fonctionnement des tests
    x = A3[0] + g.pen_dx * ux - g.pen_dy * uy
    y = A3[1] + g.pen_dx * uy + g.pen_dy * ux
    return (x, y)


def inverse_kinematics(x: float, y: float, geometry: Geometry) -> Optional[Tuple[float, float]]:
    #Modèle géométrique inverse.

    g = geometry
    # Dans le repère de la barre l2 (origine A2, axe x vers A3), le stylo est en
    # (l2 + pen_dx, pen_dy) : sa distance à A2 est r, et l'angle décalé est phi
    r = math.hypot(g.l2 + g.pen_dx, g.pen_dy)
    phi = math.atan2(g.pen_dy, g.l2 + g.pen_dx)
    # A2 : sur le cercle (A1, l1) ET à distance r du stylo
    A2 = _intersection_cercles((0.0, 0.0), g.l1, (x, y), r, +1)
    if A2 is None:
        return None
    # Angle de la barre l2, puis position de A3
    q2 = math.atan2(y - A2[1], x - A2[0]) - phi
    A3 = (A2[0] + g.l2 * math.cos(q2), A2[1] + g.l2 * math.sin(q2))
    # A4 : sur le cercle (A5, l4) ET à distance l3 de A3
    A4 = _intersection_cercles((g.l0, 0.0), g.l4, A3, g.l3, -1)
    if A4 is None:
        return None
    # Angles moteurs, dans ]-pi, pi]
    q1 = math.atan2(A2[1], A2[0])
    q4 = math.atan2(A4[1], A4[0] - g.l0)
    return (q1, q4)
