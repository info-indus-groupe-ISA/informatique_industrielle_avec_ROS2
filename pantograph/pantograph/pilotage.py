"""Fait dessiner la maquette.

python3 -m pantograph.pilotage [--simu] [--vitesse 40] {home,segment,cercle}
--simu : sans la maquette, avec un faux bus (pour tester le code chez soi).
Ctrl+C coupe le couple des moteurs.

Sécurités, ajoutées après l'incident du 16 décembre (bras parti vite entre les moteurs) :
  1. toutes les consignes sont calculées avant de bouger : un seul point hors limites, rien ne part ;
  2. chaque moteur doit être en mode position, et son bras dans la plage où la mesure est fiable
     et dans les limites de calibration ;
  3. la consigne de chaque moteur est mise à sa position actuelle AVANT d'activer le couple :
     activer le couple ne peut donc pas faire partir le bras vers une ancienne consigne ;
  4. la vitesse et le couple maximal sont écrits, puis la vitesse est relue : les moteurs ne
     confirmant pas les écritures, c'est le seul moyen de savoir qu'elle a été prise en compte ;
  5. le premier point est rejoint par petits pas, depuis la position actuelle ;
  6. après chaque point, la position relue est comparée à la consigne : trop loin, couple coupé.
"""
import argparse
import math
import time

from pantograph import calibration as cal
from pantograph.ax12 import AX12Bus, FakeBus, wait_until_stopped
from pantograph.kinematics import mgd, mgi
from pantograph.trajectoires import CERCLE, HOME, SEGMENT, cercle, segment

M1, M4 = cal.MOTEUR_Q1, cal.MOTEUR_Q4
PAS_APPROCHE = 2.0   # degrés au plus par moteur entre deux consignes de l'approche
ECART_MAX = 15       # unités moteur (environ 4,4°) entre la consigne et la position relue


class Arret(RuntimeError):
    """Condition de sécurité non remplie : on ne bouge pas, ou on coupe le couple."""


def consignes(points):
    """Positions moteur de tous les points, calculées AVANT de bouger :
    si un seul point est hors limites, rien ne part."""
    return [(cal.angle_vers_position(M1, q1), cal.angle_vers_position(M4, q4))
            for q1, q4 in (mgi(x, y) for x, y in points)]


def verifier_depart(bus):
    """Contrôle 2 : renvoie les angles actuels (q1, q4), ou lève Arret."""
    angles = []
    for m in (M1, M4):
        cw, ccw = bus.read_angle_limits(m["id"])
        if cw == 0 and ccw == 0:
            raise Arret(f"Moteur {m['id']} en mode roue (limites d'angle à 0) : il ne suivrait pas les positions.")
        pos = bus.read_position(m["id"])
        if not cal.POS_FIABLE[0] <= pos <= cal.POS_FIABLE[1]:
            raise Arret(f"Moteur {m['id']} à la position {pos}, trop près de sa zone sans mesure : "
                        "ramène le bras à la main dans la zone de dessin.")
        q = cal.position_vers_angle(m, pos)
        if not m["q_min"] <= math.degrees(q) <= m["q_max"]:
            raise Arret(f"Moteur {m['id']} à {math.degrees(q):.1f}°, hors des limites "
                        f"[{m['q_min']}, {m['q_max']}] : ramène le bras à la main dans la zone de dessin.")
        if not cw <= pos <= ccw:
            raise Arret(f"Moteur {m['id']} : position {pos} hors de ses limites d'angle [{cw}, {ccw}].")
        angles.append(q)
    try:
        mgd(*angles)
    except ValueError:
        raise Arret("La position actuelle des bras est impossible d'après le modèle : calibration fausse ?")
    return tuple(angles)


def demarrer(bus, vitesse):
    """Contrôles 3 et 4, puis activation du couple."""
    for m in (M1, M4):
        bus.write_position(m["id"], bus.read_position(m["id"]))  # consigne = position actuelle
        bus.set_torque_limit(m["id"], cal.COUPLE_MAX)
        bus.set_speed(m["id"], vitesse)
        lue = bus.read_speed(m["id"])
        if lue != vitesse:
            raise Arret(f"Moteur {m['id']} : vitesse relue {lue} au lieu de {vitesse}. "
                        "L'écriture n'est pas passée, on ne bouge pas.")
    for m in (M1, M4):
        bus.torque(m["id"], True)


def approche(depart, cible, pas=PAS_APPROCHE):
    """Contrôle 5 : consignes intermédiaires (positions moteur) de depart à cible, angles en rad,
    au plus `pas` degrés par moteur entre deux consignes. Chacune est vérifiée."""
    ecart = max(abs(math.degrees(c - d)) for c, d in zip(cible, depart))
    n = max(1, math.ceil(ecart / pas))
    etapes = []
    for k in range(1, n + 1):
        q1 = depart[0] + (cible[0] - depart[0]) * k / n
        q4 = depart[1] + (cible[1] - depart[1]) * k / n
        mgd(q1, q4)  # lève ValueError si cette configuration n'est pas assemblable
        etapes.append((cal.angle_vers_position(M1, q1), cal.angle_vers_position(M4, q4)))
    return etapes


def aller(bus, p1, p4):
    """Envoie une consigne, attend l'arrêt, puis vérifie la position relue (contrôle 6)."""
    bus.write_position(M1["id"], p1)
    bus.write_position(M4["id"], p4)
    wait_until_stopped(bus, (M1["id"], M4["id"]))
    lu1, lu4 = bus.read_position(M1["id"]), bus.read_position(M4["id"])
    if abs(lu1 - p1) > ECART_MAX or abs(lu4 - p4) > ECART_MAX:
        raise Arret(f"Position relue ({lu1}, {lu4}) trop loin de la consigne ({p1}, {p4}) : "
                    "bras bloqué ou consigne mal reçue, couple coupé.")
    return lu1, lu4


def dessiner(bus, points, vitesse):
    """Toute la séquence. Renvoie l'écart max (mm) entre le crayon (d'après les positions relues)
    et le tracé voulu. Le couple est toujours coupé à la fin, même en cas d'erreur."""
    targets = consignes(points)                    # contrôle 1, avant tout accès aux moteurs
    try:
        depart = verifier_depart(bus)              # contrôle 2
        try:
            etapes = approche(depart, mgi(*points[0]))
        except ValueError as e:
            raise Arret(f"Chemin d'approche du premier point impossible : {e}")
        demarrer(bus, vitesse)                     # contrôles 3 et 4
        for p1, p4 in etapes:                      # contrôle 5
            aller(bus, p1, p4)
        worst = 0.0
        for (x, y), (p1, p4) in zip(points, targets):
            lu1, lu4 = aller(bus, p1, p4)          # contrôle 6
            xy = mgd(cal.position_vers_angle(M1, lu1), cal.position_vers_angle(M4, lu4))
            worst = max(worst, math.dist(xy, (x, y)))
        return worst
    finally:
        for m in (M1, M4):
            try:
                bus.torque(m["id"], False)
            except Exception:
                pass


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("forme", choices=["home", "segment", "cercle"])
    parser.add_argument("--simu", action="store_true")
    parser.add_argument("--vitesse", type=int, default=cal.VITESSE)
    args = parser.parse_args()
    if not 1 <= args.vitesse <= cal.VITESSE_MAX:
        raise SystemExit(f"Vitesse {args.vitesse} refusée : choisir entre 1 et {cal.VITESSE_MAX}.")

    points = {"home": [HOME], "segment": segment(*SEGMENT), "cercle": cercle(*CERCLE)}[args.forme]
    consignes(points)  # refuse un dessin hors limites avant même d'ouvrir le port
    if args.simu:
        # bras posés à la main dans la zone de dessin, un peu à côté de la position de repos
        p1, p4 = consignes([HOME])[0]
        bus = FakeBus((M1["id"], M4["id"]), start={M1["id"]: p1 + 10, M4["id"]: p4 - 10})
    elif not cal.CALIBRE:
        raise SystemExit("Calibration pas faite : remplis calibration.py et mets CALIBRE = True "
                         "(ou lance avec --simu).")
    else:
        bus = AX12Bus(cal.PORT, cal.BAUDRATE)
    debut = time.time()
    try:
        worst = dessiner(bus, points, args.vitesse)
        print(f"Terminé : {len(points)} points en {time.time() - debut:.1f} s, "
              f"écart max au tracé voulu {worst:.2f} mm (d'après les positions relues)")
    except (Arret, TimeoutError) as e:
        raise SystemExit(f"Arrêt de sécurité, couple coupé : {e}")
    except KeyboardInterrupt:
        print("\nArrêt demandé : couple coupé.")
    finally:
        bus.close()


if __name__ == "__main__":
    main()
