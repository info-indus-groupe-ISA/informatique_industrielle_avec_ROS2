# Génération de trajectoires de dessin pour le 5 barres
import math

from five_bars_kinematics.kinematics import inverse_kinematics


def cercle(cx, cy, rayon, n=60): # n=60 donne un point tous les 6 degrés
    # Points (x, y) d'un cercle fermé (le dernier point égale le premier)
    return [(cx + rayon * math.cos(2 * math.pi * k / n),
             cy + rayon * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]


def carre(x0, y0, cote, n_par_cote=10):
    # Points (x, y) d'un carré dont le coin bas-gauche est (x0, y0)
    coins = [(x0, y0), (x0 + cote, y0), (x0 + cote, y0 + cote), (x0, y0 + cote), (x0, y0)] # Quatre coins et on reboucle
    points = []
    for (xa, ya), (xb, yb) in zip(coins, coins[1:]): # On récupère les coordonnées d'un coin et du suivant
        for k in range(n_par_cote):
            t = k / n_par_cote
            points.append((xa + t * (xb - xa), ya + t * (yb - ya))) # On ajoute la distance t au point étudié pour arriver au coin suivant
    points.append(coins[-1])
    return points


def segment(xa, ya, xb, yb, n=20): # 20 points par segment
    # Points (x, y) d'un segment de A à B (extrémités incluses)
    return [(xa + (xb - xa) * k / n, ya + (yb - ya) * k / n) for k in range(n + 1)]


def trajectoire(points, geometry):
    # Convertit des points (x, y) en angles (q1, q4) via le MGI
    # Renvoie None si un point est hors de l'espace de travail
    
    angles = []
    for x, y in points:
        q = inverse_kinematics(x, y, geometry) # On appelle la fonction créée précédemment
        if q is None:
            return None
        angles.append(q)
    return angles
