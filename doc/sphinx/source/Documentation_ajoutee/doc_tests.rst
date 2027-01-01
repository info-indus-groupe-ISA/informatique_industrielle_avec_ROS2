Tests
=====

Cette page décrit comment le code du paquet ``five_bars_kinematics`` est vérifié :
le principe, les tolérances, chaque test, et comment les lancer.

Principe : une simulation comme référence
-----------------------------------------

Pour savoir si un modèle géométrique est juste, il faut une valeur attendue obtenue
**sans utiliser le code testé**. Ici, la référence (l'« oracle ») est une simulation
MuJoCo sans affichage : on impose :math:`(q_1, q_4)` à deux servos simulés, on attend
l'équilibre, puis on lit la position de la pointe du stylo.

Les deux calculs sont indépendants :

.. list-table::
   :header-rows: 1

   * - Code testé
     - Simulation (référence)
   * - Formules analytiques (intersection de cercles)
     - Résolution numérique de la contrainte de fermeture
   * - Calcule la position directement
     - Laisse le mécanisme atteindre son équilibre
   * - Géométrie : objet ``Geometry``
     - Géométrie : fichier MJCF

Une erreur de signe, de convention d'angle ou d'oubli du décalage du stylo n'a aucune
raison de se produire à l'identique des deux côtés.

Avant de juger le code, on vérifie la référence elle-même (classe
``TestSimulationHarness``) : la position du stylo à l'assemblage correspond à la mesure
faite sur la CAO, et la simulation suit bien les consignes. Si ces tests échouent,
le problème vient de l'environnement et non du modèle.

Un test automatique n'a pas besoin du robot réel : celui-ci est lent, non reproductible
et risque d'être endommagé par une consigne aberrante sur ce mécanisme à chaîne fermée.
Les tests sur le robot réel sont des tests de validation, faits à la main.

Tolérances
----------

Les valeurs sont définies en tête du fichier de test et justifiées :

.. list-table::
   :header-rows: 1

   * - Constante
     - Valeur
     - Ce qu'elle doit absorber
   * - ``POS_TOL``
     - 0,1 mm (:math:`10^{-4}` m)
     - résidu numérique entre le modèle et la simulation, qui calculent la même position
   * - ``ANGLE_TOL``
     - :math:`10^{-3}` rad
     - erreurs de position propagées dans le MGI
   * - ``REACH_TOL``
     - 0,5 mm (:math:`5\times10^{-4}` m)
     - erreur statique de l'asservissement des servos simulés
   * - identité MGI∘MGD
     - :math:`10^{-9}` rad
     - deux calculs analytiques enchaînés, seul l'arrondi est admissible

Une tolérance trop large ne détecte plus les vraies erreurs. Une tolérance trop serrée
rend le test instable. Chaque valeur correspond donc à une exigence précise.

Tests du modèle géométrique
---------------------------

Fichier ``test/test_kinematics.py``. Les configurations testées sont une grille de 16
couples :math:`(q_1, q_4)` avec :math:`q_1\in\{90, 110, 130, 150\}^\circ` et
:math:`q_4\in\{20, 40, 60, 80\}^\circ`, loin des singularités. 
Les configurations inverses testées sont une grille de 12
couples :math:`(x, y)` avec :math:`x\in\{0.02, 0.04, 0.06, 0.08\}m` et
:math:`y\in\{0.13, 0.15, 0.17\}m`.

.. list-table::
   :header-rows: 1
   :widths: 35 50 15

   * - Test
     - Ce qu'il vérifie
     - Tolérance
   * - ``test_home_configuration``
     - le MGD retrouve la position du stylo à la configuration d'assemblage
     - ``POS_TOL``
   * - ``test_matches_mujoco_simulation`` (MGD)
     - le MGD concorde avec la simulation sur les 16 configurations
     - ``POS_TOL``
   * - ``test_pen_offset_is_taken_into_account``
     - le stylo est à 26,4 mm de :math:`A_3` : un modèle qui oublie le décalage échoue
     - ``POS_TOL``
   * - ``test_unassemblable_configuration_returns_none``
     - une configuration valide donne un résultat, des bras croisés donnent ``None``
     - sans objet
   * - ``test_matches_mujoco_simulation`` (MGI)
     - le MGI retrouve les angles imposés à la simulation, sur les 16 configurations
     - ``ANGLE_TOL``
   * - ``test_reaches_targets_in_simulation``
     - le MGI appliqué aux servos simulés amène le stylo sur 12 cibles de la zone de dessin
     - ``REACH_TOL``
   * - ``test_inverse_of_forward_is_identity``
     - MGI(MGD(q)) = q, sans simulation
     - :math:`10^{-9}` rad
   * - ``test_unreachable_point_returns_none``
     - un point valide est atteignable, un point trop loin ou sur l'axe moteur donne ``None``
     - sans objet

Les cas d'erreur commencent par un cas valide : sans cela, une fonction qui renverrait
toujours ``None`` passerait le test.

L'identité MGI∘MGD ne suffit pas seule : deux fonctions fausses mais réciproques la
passeraient. Elle est donc combinée avec la comparaison à la simulation.

Tests du code de dessin
-----------------------

Fichier ``test/test_drawing.py``. Le module ``drawing.py`` découpe une forme (segment,
cercle, carré) en points, puis fait passer chaque point dans le MGI pour obtenir une
suite d'angles :math:`(q_1, q_4)`.

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Test
     - Ce qu'il vérifie
   * - ``test_cercle_est_ferme``
     - le dernier point du cercle est égal au premier
   * - ``test_points_du_cercle_a_bon_rayon``
     - chaque point est à la distance voulue du centre
   * - ``test_trajectoire_reproduit_le_dessin``
     - MGI puis MGD retombe sur les points demandés, à 0,1 mm près
   * - ``test_carre_dans_la_zone_de_dessin``
     - un carré dans la zone de dessin est entièrement atteignable
   * - ``test_forme_hors_zone_renvoie_none``
     - une forme dans la zone passe, une forme trop loin donne ``None``
   * - ``test_segment_extremites_et_nombre_de_points``
     - le segment a le bon nombre de points et les bonnes extrémités

Tests en C++
------------

Les tests sont également écrits en C++. Il faut noter que les 10 tests du fichier test_kinematics.cpp sont l'équivalent 
exact des tests Python réalisés et décrits ci-dessus.

L'équivalence passe par SCOPED_TRACE (subTest en Python) et EXPECT_NEAR (assertAlmostEqual en Python).

Lancer les tests
----------------

Les tests ont besoin de ROS 2, de MuJoCo et de numpy, installés dans le conteneur
Docker du projet. Docker Desktop doit être lancé.

.. code-block:: bash

   cd mujoco/five_bars_ws
   docker/start.sh bash -c "cd /ws && export PYTHONPATH=/ws/src/five_bars_mujoco:/ws/src/five_bars_kinematics:\$PYTHONPATH && python3 -m unittest discover -s src/five_bars_kinematics/test -p 'test_*.py' -v"

Les tests C++ se lancent avec la commande suivante, sans exigence supplémentaire :

.. code-block:: bash
  cd mujoco/five_bars_ws
  docker/start.sh bash -c "cd /ws && source /opt/ros/jazzy/setup.bash && colcon build --packages-select five_bars_kinematics --cmake-args -DCMAKE_BUILD_TYPE=RelWithDebInfo && ./build/five_bars_kinematics/test_kinematics_cpp"

Le résultat attendu est ``Ran 15 tests ... OK``. Pour lancer l'ensemble des tests du
projet comme le fait l'intégration continue :

.. code-block:: bash

   docker/start.sh test

Vérifier qu'un test peut échouer
--------------------------------

Un test qui ne peut pas échouer ne prouve rien. On casse donc volontairement le code :
dans ``kinematics.py``, on renvoie ``A3`` au lieu de la position du stylo (oubli du
décalage). La plupart des tests échoue alors, dont par exemple ``test_pen_offset_is_taken_into_account`` avec un écart
de l'ordre de 26 mm pour une tolérance de 0,1 mm.

.. figure:: erreur.png
   :width: 70%
   :align: center
   :alt: Message d'erreur obtenu en cassant le code


Intégration continue
--------------------------------

Le dépôt contient des workflows GitHub Actions. Le workflow ``Documentation`` construit
cette documentation avec Sphinx et la publie sur GitHub Pages à chaque publication sur
la branche ``rolling``. Le workflow de test lance ``colcon test`` dans un conteneur
Docker : les tests sont donc exécutés dans un environnement propre, identique à celui
de développement.

Limites
-------

Des tests verts signifient que le modèle géométrique est cohérent avec la simulation.
Ils ne garantissent pas que le robot réel dessine correctement : jeux mécaniques,
écarts de fabrication, comportement des servos et unités du pilote restent à valider
sur la maquette.