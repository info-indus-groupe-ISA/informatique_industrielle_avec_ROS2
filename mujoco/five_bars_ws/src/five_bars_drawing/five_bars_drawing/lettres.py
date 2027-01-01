"""Police à un seul trait, pour faire écrire un mot au pantographe.

Le pantographe ne peut pas lever le stylo : tout le mot doit être un seul chemin continu.
Chaque lettre est donc un chemin qui commence en bas à gauche, en (0, 0), et finit sur la
ligne de base, à droite. Quand il le faut, le chemin repasse sur un trait déjà dessiné :
un trait repassé ne se voit pas. Les lettres sont reliées entre elles par la ligne de base,
si bien que le mot paraît souligné entre les lettres.

Coordonnées des lettres en hauteurs de lettre (la hauteur vaut 1).
"""
import math

ESPACE = 0.25  # écart entre deux lettres, en hauteurs de lettre


def _arc(cx, cy, rx, ry, a0, a1, n=24):
    """Points d'un arc d'ellipse, de l'angle a0 à l'angle a1 (degrés), extrémités comprises."""
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def _lettres():
    L = {}
    w = 0.8
    L["M"] = (w, [(0, 0), (0, 1), (w / 2, 0.35), (w, 1), (w, 0)])
    w = 0.55
    L["E"] = (w, [(0, 0), (0, 1), (w, 1), (0, 1), (0, 0.5), (0.8 * w, 0.5), (0, 0.5), (0, 0), (w, 0)])
    w = 0.6   # C : arc de 50° à 310°, parcouru depuis le bas
    rx, ry = w / 2, 0.5
    L["C"] = (w, [(0, 0)] + _arc(rx, ry, rx, ry, 270, 50, 40) + _arc(rx, ry, rx, ry, 50, 310, 44)
              + _arc(rx, ry, rx, ry, 310, 270, 8) + [(w, 0)])
    w = 0.7
    L["A"] = (w, [(0, 0), (w / 4, 0.5), (3 * w / 4, 0.5), (w / 4, 0.5), (w / 2, 1), (3 * w / 4, 0.5), (w, 0)])
    w = 0.6
    L["T"] = (w, [(0, 0), (w / 2, 0), (w / 2, 1), (0, 1), (w, 1), (w / 2, 1), (w / 2, 0), (w, 0)])
    w = 0.6
    L["R"] = (w, [(0, 0), (0, 1), (0.6 * w, 1)] + _arc(0.6 * w, 0.75, 0.4 * w, 0.25, 90, -90, 16)
              + [(0, 0.5), (0.35 * w, 0.5), (w, 0)])
    w = 0.7
    rx, ry = w / 2, 0.5
    L["O"] = (w, [(0, 0)] + _arc(rx, ry, rx, ry, 270, -90, 64) + [(w, 0)])
    w = 0.65
    L["N"] = (w, [(0, 0), (0, 1), (w, 0), (w, 1), (w, 0)])
    L["I"] = (0.0, [(0, 0), (0, 1), (0, 0)])
    w = 0.7
    rx, ry = w / 2, 0.5
    L["Q"] = (w, [(0, 0)] + _arc(rx, ry, rx, ry, 270, -90, 64) + _arc(rx, ry, rx, ry, 270, 315, 8)
              + [(0.6 * w, 0.28), (1.05 * w, -0.08)])
    w = 0.6   # U : deux montants et un fond arrondi de rayon w/2
    r = w / 2
    L["U"] = (w, [(0, 0), (r, 0)] + _arc(r, r, r, r, 270, 180, 12) + [(0, 1), (0, r)]
              + _arc(r, r, r, r, 180, 360, 24) + [(w, 1), (w, r)] + _arc(r, r, r, r, 0, -90, 12) + [(w, 0)])
    w = 0.6   # S : deux boucles d'un quart de hauteur de rayon vertical
    rx, ry = w / 2, 0.25
    bas = _arc(rx, ry, rx, ry, 270, 450, 32)          # du bas jusqu'au milieu, par la droite
    haut = _arc(rx, 0.75, rx, ry, 270, 20, 40)        # du milieu jusqu'en haut à droite, par la gauche
    queue = _arc(rx, ry, rx, ry, 270, 200, 10)        # extrémité basse, à gauche
    L["S"] = (w, [(0, 0)] + queue + queue[::-1] + bas + haut + haut[::-1] + bas[::-1] + [(w, 0)])
    return L


LETTRES = _lettres()


def chemin_du_mot(texte):
    """Chemin continu du mot, en hauteurs de lettre, origine en bas à gauche de la première lettre."""
    points, x = [], 0.0
    for c in texte.upper():
        if c not in LETTRES:
            raise ValueError(f"Lettre « {c} » absente de la police : {''.join(sorted(LETTRES))}")
        largeur, chemin = LETTRES[c]
        points += [(x + px, py) for px, py in chemin]
        x += largeur + ESPACE
    return points


def largeur_du_mot(texte):
    """Largeur du mot, en hauteurs de lettre."""
    return max(px for px, _ in chemin_du_mot(texte))


def mot(texte, x0, y0, hauteur, pas=0.001):
    """Points (x, y) du mot, en mètres : coin bas-gauche en (x0, y0), lettres de `hauteur` m.
    Deux points consécutifs sont espacés d'au plus `pas`, et chaque angle des lettres est gardé."""
    sommets = [(x0 + hauteur * px, y0 + hauteur * py) for px, py in chemin_du_mot(texte)]
    points = [sommets[0]]
    for (xa, ya), (xb, yb) in zip(sommets, sommets[1:]):
        n = math.ceil(math.hypot(xb - xa, yb - ya) / pas)
        points += [(xa + (xb - xa) * k / n, ya + (yb - ya) * k / n) for k in range(1, n + 1)]
    return points
