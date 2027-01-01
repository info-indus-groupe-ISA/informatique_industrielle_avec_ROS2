"""Modèle géométrique du pantographe à 5 barres.

Repère : A1 (axe du moteur gauche) à l'origine, A5 (axe du moteur droit) en (L0, 0).
q1, q4 : angles des bras moteurs link1 et link4, en radians, mesurés depuis l'axe x.
Le crayon est fixé sur link2 (barre A2-A3). Longueurs en mm.
"""
import numpy as np

L0, L1, L2, L3, L4 = 137.98, 80.0, 157.0, 147.0, 79.0

# Position de la pointe du crayon dans le repère de link2 : origine en A3, axe x dans la
# direction A2 -> A3, axe y à gauche. Valeur de la CAO (pen_dx, pen_dy de geometry.yaml),
# à vérifier sur la maquette. Avec (0, 0), on piloterait l'axe A3 et non la pointe du crayon.
PEN = (-16.0, 21.0)

A1 = np.array([0.0, 0.0])
A5 = np.array([L0, 0.0])


def _u(q):
    """Vecteur unitaire d'angle q."""
    return np.array([np.cos(q), np.sin(q)])


def _angle(v):
    """Angle du vecteur v par rapport à l'axe x."""
    return np.arctan2(v[1], v[0])


def _intersection(c1, r1, c2, r2, side):
    """Point à distance r1 de c1 et r2 de c2, à gauche (side=+1) ou à droite (side=-1) de c1 -> c2."""
    v = c2 - c1
    d = np.linalg.norm(v)
    if not abs(r1 - r2) <= d <= r1 + r2:
        raise ValueError("Position inatteignable")
    a = (r1**2 - r2**2 + d**2) / (2 * d)
    h = np.sqrt(max(r1**2 - a**2, 0.0))
    u = v / d
    return c1 + a * u + side * h * np.array([-u[1], u[0]])


def articulations(q1, q4):
    """Positions des articulations A2, A3, A4 pour les angles moteurs (q1, q4)."""
    A2 = A1 + L1 * _u(q1)
    A4 = A5 + L4 * _u(q4)
    A3 = _intersection(A2, L2, A4, L3, +1)  # A3 au-dessus de la droite A2-A4
    return A2, A3, A4


def mgd(q1, q4, pen=PEN):
    """Modèle géométrique direct : angles moteurs (q1, q4) -> position (x, y) du crayon."""
    A2, A3, _ = articulations(q1, q4)
    q2 = _angle(A3 - A2)
    pen_x, pen_y = pen
    return A3 + pen_x * _u(q2) + pen_y * _u(q2 + np.pi / 2)


def mgi(x, y, pen=PEN):
    """Modèle géométrique inverse : position (x, y) du crayon -> angles moteurs (q1, q4)."""
    P = np.array([x, y], dtype=float)
    pen_from_A2 = np.array([L2 + pen[0], pen[1]])  # crayon vu depuis A2, dans le repère de link2
    A2 = _intersection(A1, L1, P, np.linalg.norm(pen_from_A2), +1)
    q2 = _angle(P - A2) - _angle(pen_from_A2)
    A3 = A2 + L2 * _u(q2)
    A4 = _intersection(A5, L4, A3, L3, -1)
    q1, q4 = _angle(A2 - A1), _angle(A4 - A5)
    # Ces angles peuvent correspondre à l'autre mode d'assemblage (A3 de l'autre côté de A2-A4) :
    # le mécanisme, monté coudes vers l'extérieur, mettrait alors le crayon ailleurs.
    if not np.allclose(mgd(q1, q4, pen), P, atol=1e-6):
        raise ValueError("Position atteignable seulement dans l'autre mode d'assemblage")
    return q1, q4
