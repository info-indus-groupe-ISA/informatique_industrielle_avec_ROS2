Simulation et dessin
====================

Lors de la première séance sur la maquette réelle, le 16 décembre, un mouvement a
envoyé le bras rapidement vers l'espace entre les deux moteurs. Nous avons coupé
l'alimentation. Nous avons alors décidé de tout valider **en simulation** avant de
revenir sur la maquette : les consignes, les trajectoires et les limites. Cette page
décrit le simulateur, le programme de dessin que nous avons écrit et les résultats
obtenus.

Le simulateur
-------------

Le simulateur du cours (paquet ``five_bars_mujoco``) repose sur **MuJoCo**. Son modèle,
``five_bars_description/mjcf/five_bars.xml``, est généré à partir de ``geometry.yaml``
et des mêmes maillages que l'URDF (voir :doc:`doc_urdf`). Contrairement à l'URDF,
MuJoCo sait représenter une chaîne fermée : le pivot :math:`A_3` y est une contrainte
qui maintient ensemble les deux repères ``A3_link2`` et ``A3_link3``.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Élément du modèle
     - Valeur
   * - pas de temps
     - 1 ms
   * - moteurs :math:`q_1` et :math:`q_4`
     - asservissements de position, couple limité à ±1,5 N·m
   * - vitesse des consignes
     - 6 rad/s au plus (comme *Moving Speed*)
   * - bornes des consignes
     - :math:`q_1` de 30° à 170°, :math:`q_4` de 10° à 150°
   * - contacts
     - butées et tiges du côté droit seulement

Les asservissements ont une raideur de 8 N·m/rad et un amortissement de
0,16 N·m·s/rad. Le couple maximal et la limitation de vitesse reprennent ceux d'un
AX-12A. Les bornes sont celles de ``geometry.yaml``, et les contacts sont détaillés
dans :doc:`doc_mecanique`.

Le simulateur reçoit les consignes :math:`(q_1, q_4)` sur
``/five_bars/joint_commands`` et publie l'état des moteurs et la position du stylo. Le
vrai robot utilisera les mêmes topics. Un programme qui marche en simulation pourra
donc être lancé tel quel sur la maquette.

Pour lancer la simulation, dans un terminal de la machine, depuis
``mujoco/five_bars_ws`` :

.. code-block:: bash

   docker/start.sh ros2 launch five_bars_bringup sim_gui.launch.py rviz:=true

Trois fenêtres s'ouvrent : la vue MuJoCo, RViz et les curseurs, qui envoient des
consignes à la main.

Le programme de dessin
----------------------

Le paquet ``five_bars_drawing``, que nous avons ajouté, fait dessiner une forme au
pantographe. Il réutilise les fonctions d'Ilkan (``five_bars_kinematics``) : le modèle
géométrique inverse et les formes ``cercle``, ``carre`` et ``segment``. Trois formes
sont prêtes, dans la zone utilisée par les tests du cours. Leurs points sont espacés
d'environ 1 mm :

.. list-table::
   :header-rows: 1
   :widths: 20 40 15 25

   * - Forme
     - Position dans :math:`R_0`
     - Points
     - Angles nécessaires
   * - ``cercle``
     - centre (50 ; 150) mm, rayon 20 mm
     - 121
     - :math:`q_1` 121–150°, :math:`q_4` 29–60°
   * - ``carre``
     - coin (30 ; 130) mm, côté 40 mm
     - 161
     - :math:`q_1` 115–157°, :math:`q_4` 22–67°
   * - ``segment``
     - de (20 ; 150) à (80 ; 150) mm
     - 61
     - :math:`q_1` 119–151°, :math:`q_4` 27–64°

Le nœud ``five_bars_draw`` :

#. calcule les angles de chaque point avec le modèle géométrique inverse. Il **refuse
   le dessin** si un seul point est hors d'atteinte ou hors des bornes des moteurs :
   rien n'est envoyé ;
#. envoie le premier point pendant 2 s, pour que le stylo le rejoigne ;
#. envoie ensuite un point toutes les 0,05 s, et enregistre la position du stylo
   publiée sur ``/five_bars/pen_position`` ;
#. écrit le résultat dans ``src/resultats_dessin/`` : la position du stylo au cours du
   temps (``<forme>.csv``) et une image (``<forme>.svg``). Il affiche aussi l'écart
   maximal entre le dessin obtenu et le tracé voulu.

Avec la simulation lancée, dans un second terminal :

.. code-block:: bash

   docker/start.sh
   ros2 run five_bars_drawing draw --ros-args -p forme:=carre

Résultats
---------

Le nœud lancé avec la simulation donne les trois dessins ci-dessous. Le tracé voulu est
en bleu, avec un trait de 0,4 mm, et le dessin obtenu en rouge. Le trait rouge reste
dans le trait bleu.

.. list-table::
   :header-rows: 1
   :widths: 33 33 34

   * - Cercle
     - Carré
     - Segment
   * - .. image:: dessin_cercle.svg
          :width: 220px
     - .. image:: dessin_carre.svg
          :width: 220px
     - .. image:: dessin_segment.svg
          :width: 230px

Pour mesurer l'écart, le test automatique ``five_bars_drawing/test/test_dessin_simulation.py``
refait les trois dessins dans la simulation, sans affichage et à la même cadence. Il
relève la position du stylo toutes les 5 ms :

.. figure:: simulation_ecarts.png
   :width: 85%
   :align: center
   :alt: Écart entre le stylo et le tracé voulu pendant les trois dessins

   Écart entre la pointe du stylo et le tracé voulu, pendant chacun des trois dessins.

.. list-table::
   :header-rows: 1
   :widths: 25 18 19 19 19

   * - Forme
     - Durée
     - Écart maximal
     - Écart moyen
     - Arrivée
   * - cercle
     - 6,05 s
     - 48 µm
     - 15 µm
     - exacte
   * - carré
     - 8,05 s
     - 93 µm
     - 6 µm
     - exacte
   * - segment
     - 3,05 s
     - 50 µm
     - 6 µm
     - exacte

Constats :

- le stylo ne s'écarte **jamais de plus de 0,1 mm** du tracé. Le test exige moins de
  1 mm pendant le dessin et moins de 0,5 mm à l'arrivée ;
- l'écart oscille à chaque nouveau point : les moteurs repartent, le stylo quitte un
  instant le tracé, puis y revient ;
- les plus grands écarts apparaissent au départ et dans les coins du carré, quand la
  direction change brusquement. Le plus grand est atteint au coin supérieur droit ;
- le stylo s'arrête exactement sur le dernier point, à moins d'un nanomètre.

Ces chiffres valent pour le robot simulé, dont la géométrie est parfaite et dont les
moteurs n'ont ni jeu ni zone morte. Ils montrent que la chaîne de calcul est juste :
modèle géométrique inverse, consignes et cadence. Ils ne disent rien de la précision
de la maquette réelle.

Écrire un mot
-------------

Un autre groupe a fait écrire INSA à son pantographe. Nous avons repris l'idée avec
MECATRONIQUE. La difficulté : le stylo ne peut pas se lever, donc tout le mot doit être
**un seul chemin continu**.

Nous avons écrit pour cela une police à un seul trait (``five_bars_drawing/lettres.py``,
lettres A C E I M N O Q R S T U) :

- chaque lettre est un chemin qui commence en bas à gauche et finit sur la ligne de base,
  à droite ;
- quand il le faut, le chemin repasse sur un trait déjà dessiné, ce qui ne se voit pas.
  Par exemple, le E monte, fait sa barre du haut, redescend, fait celle du milieu et
  revient ;
- les lettres sont reliées par la ligne de base : le mot paraît souligné entre les
  lettres.

Le mot mesure 9,8 hauteurs de lettre de long. Nous avons cherché la plus grande taille et
la meilleure position où tout le chemin reste atteignable : des lettres de **12 mm**, coin
bas-gauche en (2 ; 174) mm. À cette place, les angles restent à au moins 14° des bornes des
moteurs et des butées (:math:`q_1` de 66° à 143°, :math:`q_4` de 25° à 99°).

.. code-block:: bash

   ros2 run five_bars_drawing draw --ros-args -p forme:=mecatronique

.. figure:: mecatronique.svg
   :width: 100%
   :align: center
   :alt: Le mot MECATRONIQUE dessiné dans la simulation

   MECATRONIQUE dessiné dans la simulation : 777 points, 39 s. Écart au tracé voulu de
   0,11 mm au plus, et de 8 µm en moyenne.

Le test ``test_dessin_simulation.py`` dessine aussi ce mot et vérifie que son chemin est
continu, avec moins de 1 mm entre deux points. Sur la maquette réelle, le mot ne tient
pas encore dans la zone de dessin (voir :doc:`doc_maquette`). Le trajet du stylo vers le
premier point se verrait aussi sur le papier.

Le test des butées
------------------

Le test ``five_bars_mujoco/test/test_butees.py`` vérifie le comportement du modèle aux
butées (voir :doc:`doc_mecanique`) :

- les butées sont présentes dans le modèle ;
- elles touchent la tige du bras droit aux bons angles ;
- commandé à 140°, le bras droit s'arrête vers 114° ;
- l'avant-bras droit est arrêté, bras presque tendus ;
- aucun contact n'a lieu dans la zone de dessin.

.. figure:: butee_rviz.png
   :width: 70%
   :align: center
   :alt: Le bras arrêté par la butée, vu dans RViz

   Le même essai dans RViz : la consigne est de 140°, mais RViz montre le bras arrêté
   contre la butée. RViz affiche en effet l'état mesuré des moteurs, pas la consigne.

L'ensemble des tests se lance avec ``docker/start.sh test``. Tous les tests Python
passent. Les 9 échecs restants concernent tous la version C++ du modèle géométrique
(``five_bars_kinematics/src/kinematics.cpp``), qui n'est pas encore écrite.

Avant de revenir sur la maquette
--------------------------------

La simulation ne représente pas tout. Sur la maquette réelle, il faudra tenir compte :

- de la **zone morte** des capteurs AX-12A. Le 16 décembre, sur notre maquette, nous
  n'avons pu mesurer :math:`q_4` qu'entre 0° et 33° environ, à cause de l'orientation
  des palonniers. Or les trois formes demandent :math:`q_4` jusqu'à 60–67°. Il faudra
  réorienter les palonniers ou déplacer les dessins ;
- de la **vitesse** : il faut fixer une vitesse modérée sur les moteurs avant le
  premier mouvement, et rejoindre la position de départ en petits pas ;
- des **cotes réelles**, qui peuvent différer de la CAO, du jeu dans les pivots et du
  frottement du stylo sur le papier.

Sources
-------

- Paquets ``five_bars_mujoco`` (simulateur, cours) et ``five_bars_drawing`` (nœud de
  dessin et test, ajoutés par nous).
- Modèle MuJoCo : ``five_bars_description/mjcf/five_bars.xml``.
