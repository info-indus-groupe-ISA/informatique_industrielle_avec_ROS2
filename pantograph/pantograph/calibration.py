"""Réglages mesurés sur la maquette (séance du 16 décembre 2026).

Tant que CALIBRE vaut False, pilotage.py refuse de piloter la vraie maquette
(le mode --simu marche quand même).

Méthode : les références à 90° tombaient dans la zone sans mesure des moteurs. On a donc
relevé la position de chaque bras aligné vers l'extérieur sur la ligne des deux moteurs
(q1 = 180°, q4 = 0°), avec releve.py. Les limites gardent une marge d'environ 30 unités
par rapport à 0 et à 1023, les bords de la plage de mesure.
"""
import math

PORT = "/dev/ttyUSB0"  # le vrai nom se trouve avec : ls /dev/ttyUSB* /dev/serial*
BAUDRATE = 115_200     # trouvé par scan.py (1 000 000 est la valeur d'usine de l'AX-12A)
VITESSE = 40           # de 1 (très lent) à 1023, environ 0,11 tr/min par unité. Jamais 0 : 0 = vitesse maximale
VITESSE_MAX = 100      # pilotage.py refuse une vitesse plus grande
COUPLE_MAX = 512       # couple autorisé, de 1 à 1023 (1023 = couple de blocage, 1,5 N.m)

CALIBRE = True         # valeurs ci-dessous mesurées le 16/12/2026

# Un dictionnaire par moteur.
#   id           : ID Dynamixel du moteur (donné par scan.py)
#   pos_ref      : position lue quand le bras est à l'angle q_ref
#   q_ref        : angle connu du bras, en degrés depuis l'axe x (sens trigonométrique)
#   sens         : +1 si la position augmente quand q augmente, sinon -1
#   q_min, q_max : angles extrêmes atteignables sans collision, en degrés
# Les limites vues le 16/12 allaient jusqu'à q1 = 180° et q4 = 0° (bras alignés vers l'extérieur).
# On les resserre à q1 <= 165° et q4 >= 8° : bras presque tendus, le mécanisme est proche de sa
# singularité et peut basculer dans l'autre mode d'assemblage ; et la butée stopper_01 de la CAO
# arrête le bras droit vers q4 = 6°.
MOTEUR_Q1 = dict(id=1, pos_ref=255, q_ref=180.0, sens=1, q_min=114.0, q_max=165.0)  # moteur A1 : pos 30 à 204
MOTEUR_Q4 = dict(id=2, pos_ref=880, q_ref=0.0, sens=1, q_min=8.0, q_max=33.0)       # moteur A5 : pos 907 à 993

# Positions moteur dans lesquelles la mesure est fiable : hors de cette plage, le bras est
# trop près de la zone sans mesure (les valeurs lues sautent entre 0 et 1023).
POS_FIABLE = (30, 993)

UNITES_PAR_DEGRE = 1023 / 300


def angle_vers_position(m, q):
    """Angle q du modèle (rad) -> position moteur (0..1023). Refuse un angle hors limites."""
    q_deg = math.degrees(q)
    if not m["q_min"] <= q_deg <= m["q_max"]:
        raise ValueError(f"Moteur {m['id']} : {q_deg:.1f}° hors des limites [{m['q_min']}, {m['q_max']}]")
    pos = round(m["pos_ref"] + m["sens"] * (q_deg - m["q_ref"]) * UNITES_PAR_DEGRE)
    if not 0 <= pos <= 1023:
        raise ValueError(f"Moteur {m['id']} : position {pos} hors de 0..1023")
    return pos


def position_vers_angle(m, pos):
    """Position moteur -> angle q du modèle (rad)."""
    return math.radians(m["q_ref"] + m["sens"] * (pos - m["pos_ref"]) / UNITES_PAR_DEGRE)
