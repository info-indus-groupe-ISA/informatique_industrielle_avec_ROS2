# Dans ce code, on se fonde sur les méthodes utilisées dans test_kinematics pour tester les fonctions de dessin

import math
import unittest
from dataclasses import asdict

from five_bars_kinematics import Geometry, forward_kinematics
from five_bars_kinematics.drawing import carre, cercle, trajectoire, segment
from five_bars_mujoco.sim import FiveBarsSim

POS_TOL = 1e-4   # 0.1 mm, comme dans les tests du prof


class TestDrawing(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.geometry = Geometry(**asdict(FiveBarsSim().geometry)) # On récupère la géométrie

    def test_cercle_est_ferme(self):
        pts = cercle(0.05, 0.15, 0.01)
        self.assertAlmostEqual(math.dist(pts[0], pts[-1]), 0.0, delta=1e-12) # On vérifie la concordance entre le premier et le dernier point

    def test_points_du_cercle_a_bon_rayon(self):
        for x, y in cercle(0.05, 0.15, 0.01):
            self.assertAlmostEqual(math.hypot(x - 0.05, y - 0.15), 0.01, delta=1e-12)

    def test_trajectoire_reproduit_le_dessin(self):
        # MGI puis MGD doit retomber sur les points demandés.
        pts = cercle(0.05, 0.15, 0.01)
        angles = trajectoire(pts, self.geometry)
        self.assertIsNotNone(angles)
        for (x, y), (q1, q4) in zip(pts, angles):
            with self.subTest(x=x, y=y):
                rx, ry = forward_kinematics(q1, q4, self.geometry)
                self.assertLess(math.hypot(rx - x, ry - y), POS_TOL)

    def test_carre_dans_la_zone_de_dessin(self):
        self.assertIsNotNone(trajectoire(carre(0.03, 0.13, 0.04), self.geometry))

    def test_forme_hors_zone_renvoie_none(self):
        self.assertIsNotNone(trajectoire(cercle(0.05, 0.15, 0.01), self.geometry))  # cas valide
        self.assertIsNone(trajectoire(cercle(0.5, 0.5, 0.01), self.geometry))       # trop loin

    def test_segment_extremites_et_nombre_de_points(self):
        pts = segment(0.02, 0.13, 0.08, 0.17, n=10)
        self.assertEqual(len(pts), 11)
        self.assertEqual(pts[0], (0.02, 0.13))
        self.assertAlmostEqual(pts[-1][0], 0.08, delta=1e-12)
        self.assertAlmostEqual(pts[-1][1], 0.17, delta=1e-12)


if __name__ == "__main__":
    unittest.main(verbosity=2)