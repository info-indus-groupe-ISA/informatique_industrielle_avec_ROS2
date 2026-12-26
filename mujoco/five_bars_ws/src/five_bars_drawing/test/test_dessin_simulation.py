"""Dessine les formes dans la simulation MuJoCo headless et vérifie que le stylo suit le tracé voulu.

Même cadence que le nœud draw : un point envoyé toutes les 0,05 s.
"""
import unittest
from dataclasses import asdict

from five_bars_drawing.dessin import FORMES, angles_du_dessin, charger_geometrie, ecart_au_trace
from five_bars_kinematics import Geometry
from five_bars_kinematics.drawing import cercle
from five_bars_mujoco.sim import FiveBarsSim

PERIODE = 0.05        # s entre deux points
ECART_MAX = 1e-3      # 1 mm entre le dessin et le tracé voulu, pendant le mouvement
ECART_FINAL = 5e-4    # 0,5 mm au dernier point, une fois arrêté


class TestDessinEnSimulation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.sim = FiveBarsSim()
        cls.geometrie = Geometry(**asdict(cls.sim.geometry))  # géométrie du modèle simulé
        _, cls.limites = charger_geometrie()

    def dessiner(self, forme):
        """Dessine la forme dans la simulation ; renvoie (tracé voulu, positions du stylo)."""
        trace = FORMES[forme]()
        angles = angles_du_dessin(trace, self.geometrie, self.limites)
        self.sim.reset()
        self.assertTrue(self.sim.settle(*angles[0]), "la simulation n'a pas rejoint le premier point")
        pas = int(round(PERIODE / self.sim.timestep))
        dessin = []
        for q1, q4 in angles:
            self.sim.set_command(q1, q4)
            for _ in range(pas // 5):
                self.sim.step(5)
                dessin.append(tuple(self.sim.pen_position()[:2]))
        self.sim.step(int(1.0 / self.sim.timestep))  # laisser finir le mouvement
        return trace, dessin

    def verifier(self, forme):
        trace, dessin = self.dessiner(forme)
        self.assertLess(ecart_au_trace(dessin, trace), ECART_MAX)
        fin = self.sim.pen_position()[:2]
        self.assertLess(ecart_au_trace([fin], trace[-1:]), ECART_FINAL)

    def test_cercle(self):
        self.verifier("cercle")

    def test_carre(self):
        self.verifier("carre")

    def test_segment(self):
        self.verifier("segment")

    def test_mot_mecatronique(self):
        self.verifier("mecatronique")

    def test_mot_continu(self):
        """Le stylo ne se lève pas : deux points consécutifs du mot sont à moins de 1 mm."""
        points = FORMES["mecatronique"]()
        sauts = [((xb - xa) ** 2 + (yb - ya) ** 2) ** 0.5 for (xa, ya), (xb, yb) in zip(points, points[1:])]
        self.assertLessEqual(max(sauts), 1e-3 + 1e-9)

    def test_dessin_hors_zone_refuse(self):
        with self.assertRaises(ValueError):
            angles_du_dessin(cercle(0.5, 0.5, 0.01), self.geometrie, self.limites)


if __name__ == "__main__":
    unittest.main()
