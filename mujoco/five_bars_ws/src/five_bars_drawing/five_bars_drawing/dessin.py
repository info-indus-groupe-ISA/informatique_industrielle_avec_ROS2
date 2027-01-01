"""Outils de dessin du 5 barres : formes prêtes à l'emploi, vérifications, écart au tracé, image SVG.

Les formes viennent de five_bars_kinematics.drawing (cercle, carré, segment).
Longueurs en mètres, angles en radians, dans le repère R0 du cours (A1 à l'origine).
"""
import math
import os

import yaml

from five_bars_kinematics import Geometry
from five_bars_kinematics.drawing import carre, cercle, segment, trajectoire

from five_bars_drawing.lettres import mot

# Formes par défaut, placées dans la zone de dessin utilisée par les tests du cours.
# Les points sont espacés d'environ 1 mm.
FORMES = {
    "cercle": lambda: cercle(0.05, 0.15, 0.02, n=120),
    "carre": lambda: carre(0.03, 0.13, 0.04, n_par_cote=40),
    "segment": lambda: segment(0.02, 0.15, 0.08, 0.15, n=60),
    # Lettres de 12 mm, coin bas-gauche en (2, 174) mm : c'est la place où tout le mot reste
    # le plus loin des bornes des moteurs et des butées (au moins 14° de marge).
    "mecatronique": lambda: mot("MECATRONIQUE", 0.002, 0.174, 0.012),
}


def chemin_geometrie():
    """Chemin de geometry.yaml : celui installé par five_bars_description, sinon celui des sources."""
    try:
        from ament_index_python.packages import get_package_share_directory
        return os.path.join(get_package_share_directory("five_bars_description"), "config", "geometry.yaml")
    except Exception:
        ici = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(ici, "..", "..", "five_bars_description", "config", "geometry.yaml")


def charger_geometrie(chemin=None):
    """Lit geometry.yaml. Renvoie (Geometry, limites) avec limites = {"q1": [min, max], "q4": [min, max]}."""
    with open(chemin or chemin_geometrie()) as f:
        data = yaml.safe_load(f)
    g = data["geometry"]
    geometrie = Geometry(**{k: g[k] for k in ("l0", "l1", "l2", "l3", "l4", "pen_dx", "pen_dy")})
    return geometrie, data["limits"]


def angles_du_dessin(points, geometrie, limites):
    """Angles (q1, q4) de chaque point. Lève ValueError si un point est inatteignable ou hors limites."""
    angles = trajectoire(points, geometrie)
    if angles is None:
        raise ValueError("Un point du dessin est hors de l'espace de travail")
    for q1, q4 in angles:
        if not (limites["q1"][0] <= q1 <= limites["q1"][1] and limites["q4"][0] <= q4 <= limites["q4"][1]):
            raise ValueError(f"Angles hors limites : q1 = {math.degrees(q1):.1f}°, q4 = {math.degrees(q4):.1f}°")
    return angles


def _distance_au_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    longueur2 = dx * dx + dy * dy
    t = 0.0 if longueur2 == 0 else ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / longueur2
    t = max(0.0, min(1.0, t))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))


def ecart_au_trace(points_reels, trace):
    """Plus grande distance entre un point réellement dessiné et le tracé voulu (ligne brisée)."""
    morceaux = list(zip(trace, trace[1:])) or [(trace[0], trace[0])]
    return max(min(_distance_au_segment(p, a, b) for a, b in morceaux) for p in points_reels)


def enregistrer_svg(trace, points_reels, chemin, marge=0.005):
    """Image SVG : tracé voulu en bleu, dessin obtenu en rouge (1 mm = 10 px)."""
    tous = list(trace) + list(points_reels)
    xmin, xmax = min(p[0] for p in tous) - marge, max(p[0] for p in tous) + marge
    ymin, ymax = min(p[1] for p in tous) - marge, max(p[1] for p in tous) + marge
    echelle = 10_000  # px par mètre
    largeur, hauteur = (xmax - xmin) * echelle, (ymax - ymin) * echelle

    def ligne(points, couleur, epaisseur):
        coords = " ".join(f"{(x - xmin) * echelle:.1f},{(ymax - y) * echelle:.1f}" for x, y in points)
        return f'<polyline points="{coords}" fill="none" stroke="{couleur}" stroke-width="{epaisseur}"/>'

    contenu = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largeur:.0f}" height="{hauteur:.0f}" '
        f'viewBox="0 0 {largeur:.1f} {hauteur:.1f}">'
        '<rect width="100%" height="100%" fill="white"/>'
        + ligne(trace, "#1f77b4", 4)
        + (ligne(points_reels, "#d62728", 1.5) if points_reels else "")
        + '<text x="8" y="18" font-family="sans-serif" font-size="13" fill="#1f77b4">bleu : tracé voulu</text>'
        + '<text x="8" y="36" font-family="sans-serif" font-size="13" fill="#d62728">rouge : dessin obtenu</text>'
        + "</svg>"
    )
    with open(chemin, "w") as f:
        f.write(contenu)
