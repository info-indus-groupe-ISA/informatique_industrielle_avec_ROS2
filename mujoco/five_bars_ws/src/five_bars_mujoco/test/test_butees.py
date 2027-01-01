"""Tests des butées du bâti dans le modèle MuJoCo.

Les deux butées (section stoppers de geometry.yaml) arrêtent la tige du bras droit link4 :
stopper_01 autour de q4 = 0° et stopper_02 autour de q4 = 120°. D'après les maillages,
le contact a lieu pour q4 dans [-5,75° ; 5,75°] et dans [113,5° ; 126,5°].
stopper_02 peut aussi toucher la tige de l'avant-bras droit link3, bras presque tendus
(q1 > 162° et q4 < 13°). Les pièces de gauche (link1, link2) ne touchent jamais les butées.
"""
import math
import unittest

import mujoco

from five_bars_mujoco.sim import FiveBarsSim

GEOMS = ["stopper_01", "stopper_02", "stopper_01_collision", "stopper_02_collision",
         "link4_collision", "link3_collision"]


class TestButees(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.sim = FiveBarsSim()
        cls.m, cls.d = cls.sim.model, cls.sim.data
        q4 = mujoco.mj_name2id(cls.m, mujoco.mjtObj.mjOBJ_JOINT, "joint_q4")
        cls.adr_q4 = cls.m.jnt_qposadr[q4]

    def setUp(self):
        self.sim.reset()

    def contacts(self):
        """Paires de geoms en contact, par nom."""
        nom = lambda g: mujoco.mj_id2name(self.m, mujoco.mjtObj.mjOBJ_GEOM, g)  # noqa: E731
        return {frozenset((nom(c.geom1), nom(c.geom2))) for c in self.d.contact[:self.d.ncon]}

    def contacts_a(self, q4_deg):
        """Contacts quand on impose q4 (position seule, sans dynamique)."""
        self.sim.reset()
        self.d.qpos[self.adr_q4] = math.radians(q4_deg)
        mujoco.mj_forward(self.m, self.d)
        return self.contacts()

    def test_butees_presentes_dans_le_modele(self):
        for nom in GEOMS:
            self.assertGreaterEqual(mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_GEOM, nom), 0, nom)

    def test_zones_de_contact(self):
        self.assertEqual(self.contacts_a(0.0), {frozenset(("link4_collision", "stopper_01_collision"))})
        self.assertEqual(self.contacts_a(120.0), {frozenset(("link4_collision", "stopper_02_collision"))})
        for q4 in (10.0, 65.0, 110.0):
            self.assertEqual(self.contacts_a(q4), set(), f"contact inattendu à q4 = {q4}°")

    def test_le_bras_s_arrete_sur_la_butee(self):
        self.assertTrue(self.sim.settle(math.radians(90), math.radians(80)))
        self.sim.set_command(math.radians(90), math.radians(140))  # au-delà de la butée
        self.sim.step(3000)
        q4 = math.degrees(self.sim.actuated_positions()[1])
        self.assertTrue(112.0 < q4 < 116.0, f"q4 = {q4:.2f}° : le bras devrait être arrêté vers 114°")
        self.assertIn(frozenset(("link4_collision", "stopper_02_collision")), self.contacts())
        self.assertLess(self.sim.closure_error(), 1e-6)

    def test_avant_bras_droit_bras_tendus(self):
        self.assertTrue(self.sim.settle(math.radians(155), math.radians(20)))
        self.assertEqual(self.contacts(), set())
        self.sim.set_command(math.radians(170), math.radians(10))  # bras presque tendus
        self.sim.step(3000)
        self.assertIn(frozenset(("link3_collision", "stopper_02_collision")), self.contacts())
        q1, q4 = (math.degrees(q) for q in self.sim.actuated_positions())
        self.assertTrue(q1 < 169.5 and q4 > 10.5, f"q1 = {q1:.2f}°, q4 = {q4:.2f}° : consigne atteinte malgré la butée")

    def test_pas_de_contact_dans_la_zone_de_dessin(self):
        for q1 in (90.0, 110.0, 130.0, 150.0):
            for q4 in (20.0, 40.0, 60.0, 80.0):
                self.assertTrue(self.sim.settle(math.radians(q1), math.radians(q4)))
                self.assertEqual(self.contacts(), set(), f"contact à q1 = {q1}°, q4 = {q4}°")


if __name__ == "__main__":
    unittest.main()
