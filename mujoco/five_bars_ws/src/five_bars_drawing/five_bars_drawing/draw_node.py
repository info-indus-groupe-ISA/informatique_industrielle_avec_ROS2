"""Fait dessiner le 5 barres : envoie un dessin point par point sur /five_bars/joint_commands,
enregistre la position du stylo (/five_bars/pen_position), puis sauvegarde le résultat (CSV + SVG).

    ros2 run five_bars_drawing draw --ros-args -p forme:=cercle

Les topics sont les mêmes pour la simulation (sim_gui.launch.py) et pour le vrai robot.
"""
import csv
import os

import rclpy
from geometry_msgs.msg import PointStamped
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray

from five_bars_drawing.dessin import FORMES, angles_du_dessin, charger_geometrie, ecart_au_trace, enregistrer_svg

COMMAND_TOPIC = "/five_bars/joint_commands"
PEN_TOPIC = "/five_bars/pen_position"


class DrawNode(Node):

    def __init__(self):
        super().__init__("five_bars_draw")
        self.forme = self.declare_parameter("forme", "cercle").value
        self.periode = self.declare_parameter("periode", 0.05).value        # s entre deux points
        self.attente = self.declare_parameter("attente_depart", 2.0).value  # s pour rejoindre le 1er point
        self.dossier = self.declare_parameter("dossier", "/ws/src/resultats_dessin").value

        if self.forme not in FORMES:
            raise ValueError(f"Forme inconnue « {self.forme} » : choisir parmi {', '.join(FORMES)}")
        geometrie, limites = charger_geometrie()
        self.trace = FORMES[self.forme]()
        self.angles = angles_du_dessin(self.trace, geometrie, limites)

        self.k = 0             # indice du prochain point à envoyer
        self.dessin = []       # (t, x, y) du stylo pendant le dessin
        self.fini = False
        self.pub = self.create_publisher(Float64MultiArray, COMMAND_TOPIC, 10)
        self.create_subscription(PointStamped, PEN_TOPIC, self.on_pen, 10)
        self.t0 = self.get_clock().now()
        self.timer = self.create_timer(self.periode, self.on_timer)
        self.get_logger().info(f"Dessin « {self.forme} » : {len(self.angles)} points, "
                               f"départ dans {self.attente:.1f} s")

    def temps(self):
        return (self.get_clock().now() - self.t0).nanoseconds * 1e-9

    def envoyer(self, q1, q4):
        self.pub.publish(Float64MultiArray(data=[float(q1), float(q4)]))

    def on_timer(self):
        t = self.temps()
        if t < self.attente:                       # rejoindre le premier point
            self.envoyer(*self.angles[0])
        elif self.k < len(self.angles):            # dessiner, un point par période
            self.envoyer(*self.angles[self.k])
            self.k += 1
        elif t > self.attente + len(self.angles) * self.periode + 1.0:  # 1 s pour finir le mouvement
            self.terminer()

    def on_pen(self, msg):
        if self.attente <= self.temps() and not self.fini:
            self.dessin.append((self.temps(), msg.point.x, msg.point.y))

    def terminer(self):
        self.timer.cancel()
        self.fini = True
        os.makedirs(self.dossier, exist_ok=True)
        base = os.path.join(self.dossier, self.forme)
        with open(base + ".csv", "w", newline="") as f:
            ecrivain = csv.writer(f)
            ecrivain.writerow(["t_s", "x_m", "y_m"])
            ecrivain.writerows(self.dessin)
        points = [(x, y) for _, x, y in self.dessin]
        enregistrer_svg(self.trace, points, base + ".svg")
        if points:
            ecart = ecart_au_trace(points, self.trace)
            self.get_logger().info(f"Terminé : écart max au tracé voulu {ecart * 1000:.2f} mm. "
                                   f"Résultats : {base}.csv et {base}.svg")
        else:
            self.get_logger().warning(f"Aucune position du stylo reçue sur {PEN_TOPIC} : "
                                      "la simulation (ou le robot) est-elle lancée ?")


def main(args=None):
    rclpy.init(args=args)
    node = DrawNode()
    try:
        while rclpy.ok() and not node.fini:
            rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
