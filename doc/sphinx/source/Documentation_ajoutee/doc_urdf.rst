URDF et affichage dans RViz
===========================

L'URDF décrit le robot pour ROS 2 : ses liens, les liaisons qui les relient et leurs
maillages. ``robot_state_publisher`` s'en sert pour calculer la position de chaque
lien (les repères TF) à partir des angles des pivots, et RViz pour afficher le robot.
Le simulateur MuJoCo utilise son propre modèle, le MJCF. Les deux modèles sont
générés à partir des mêmes fichiers.

.. figure:: urdf_rviz.png
   :width: 85%
   :align: center
   :alt: Le pantographe affiché dans RViz

   Le pantographe dans RViz, en configuration de référence (bouton *Home*). Le cylindre
   rouge est la pointe du stylo, les deux petits plots orange sont les butées.

Une seule source pour la géométrie
----------------------------------

Toutes les cotes sont dans ``five_bars_description/config/geometry.yaml`` (voir
:doc:`doc_mecanique`). Aucun autre fichier ne les répète. Les fichiers du paquet
``five_bars_description`` :

``config/geometry.yaml``
   Longueurs, décalage du stylo, bornes des moteurs, configuration de référence, butées.

``urdf/five_bars.urdf.xacro``
   Modèle URDF paramétré, qui lit ``geometry.yaml`` (``xacro.load_yaml``). Le fichier
   de lancement le convertit en URDF au démarrage.

``tools/generate_models.py``
   Écrit le modèle MuJoCo ``mjcf/five_bars.xml`` à partir de ``geometry.yaml``. Il faut
   le relancer après chaque modification de la géométrie.

``meshes/*.stl``
   Maillages des pièces, partagés par l'URDF et le MJCF.

``tools/convert_cad.py`` et ``tools/check_meshes.py``
   Conversion des pièces de la CAO en maillages utilisables, puis vérification.

Les maillages doivent respecter trois règles, vérifiées par ``check_meshes.py`` :

- l'unité est le **mètre**, alors que la CAO exporte en millimètres ;
- chaque maillage est exprimé dans le **repère de son lien** : origine sur le pivot
  proximal, :math:`x` le long du bras, :math:`z` vers le haut. Le bâti et les butées
  sont exprimés dans :math:`R_0` ;
- un fichier STL a au plus **200 000 faces**, limite du lecteur STL de MuJoCo.

Le passage du repère de la CAO à :math:`R_0` ne comporte aucune translation verticale.
C'est pourquoi les axes des moteurs sont à :math:`z = 85` mm dans le modèle, et non
à :math:`z = 0`.

L'arbre des liens et des liaisons
---------------------------------

.. figure:: urdf_arbre.png
   :width: 85%
   :align: center
   :alt: Arbre des liens et des liaisons de l'URDF

   Arbre de l'URDF. Trait plein : pivot ; tirets : liaison fixe. Le pivot :math:`A_3`,
   en pointillés rouges, n'existe pas dans l'URDF.

.. list-table::
   :header-rows: 1
   :widths: 30 22 28 20

   * - Liaison
     - Type
     - Parent → enfant
     - Placée en
   * - ``joint_q1``
     - pivot actif
     - ``base`` → ``link1``
     - :math:`A_1`
   * - ``joint_A2``
     - pivot passif
     - ``link1`` → ``link2``
     - :math:`A_2`
   * - ``joint_q4``
     - pivot actif
     - ``base`` → ``link4``
     - :math:`A_5`
   * - ``joint_A4``
     - pivot passif
     - ``link4`` → ``link3``
     - :math:`A_4`
   * - ``pen_fixed``
     - fixe
     - ``link2`` → ``pen_tip``
     - stylo
   * - ``A3_link2_fixed``
     - fixe
     - ``link2`` → ``A3_link2``
     - :math:`A_3`
   * - ``A3_link3_fixed``
     - fixe
     - ``link3`` → ``A3_link3``
     - :math:`A_3`
   * - ``stopper_01_fixed``
     - fixe
     - ``base`` → ``stopper_01``
     - butée
   * - ``stopper_02_fixed``
     - fixe
     - ``base`` → ``stopper_02``
     - butée

Chaque liaison est placée par une origine dans le repère du parent :
:math:`(l_1, 0, 0)` pour :math:`A_2`, :math:`(l_0, 0, 0)` pour :math:`A_5`,
:math:`(l_4, 0, 0)` pour :math:`A_4`, et :math:`(l_2 + p_x,\ p_y,\ 48\ \text{mm})`
pour la pointe du stylo. Les pivots actifs sont bornés comme dans ``geometry.yaml`` :
:math:`q_1` de 30° à 170°, :math:`q_4` de 10° à 150°.

Les quatre pivots ont pour axe :math:`\vec z`. Les deux pivots actifs portent aussi les
caractéristiques des AX-12A : couple maximal 1,5 N·m et vitesse maximale 6 rad/s
(59 tr/min).

**Convention des angles.** Le repère de chaque lien a son origine sur le pivot proximal
et son axe :math:`x` le long du bras. Avec cette convention :

- les valeurs de ``joint_q1`` et ``joint_q4`` **sont** les angles absolus :math:`q_1`
  et :math:`q_4` du schéma, mesurés depuis :math:`\vec x_0` ;
- les valeurs de ``joint_A2`` et ``joint_A4`` sont des angles **relatifs**. Par
  exemple, l'angle absolu de ``link2`` vaut :math:`q_1 + q_{A2}`. Dans la configuration
  de référence, :math:`q_1 = 90°` et :math:`q_{A2} = -39{,}49°` : ``link2`` fait donc
  50,51° avec :math:`\vec x_0`.

La boucle fermée en A3
----------------------

Un URDF ne sait décrire qu'un **arbre** : chaque lien a un seul parent. Or le pantographe
est une chaîne fermée. Le pivot :math:`A_3` n'est donc pas déclaré : ``link3`` n'est pas
rattaché à ``link2``. Les repères vides ``A3_link2`` et ``A3_link3`` marquent
l'emplacement de :math:`A_3` sur chacun des deux avant-bras.

Pour publier les repères, ``robot_state_publisher`` a besoin des angles des **quatre**
pivots. Or seuls :math:`q_1` et :math:`q_4` sont mesurés, par les moteurs. Les angles
passifs sont calculés par le nœud ``five_bars_state_updater``. À chaque message
contenant :math:`(q_1, q_4)`, il :

#. impose :math:`q_1` et :math:`q_4` à sa propre copie du modèle MuJoCo ;
#. cherche les angles de :math:`A_2` et :math:`A_4` qui font coïncider les deux côtés
   de :math:`A_3` (méthode de Newton). Il part de la solution précédente, et reste
   ainsi dans la même configuration d'assemblage (coudes vers l'extérieur) ;
#. publie les quatre angles sur ``/joint_states``, et la position du stylo sur
   ``/five_bars/pen_position``.

Le même nœud fonctionne avec la simulation et avec le vrai robot, puisqu'il n'a besoin
que de :math:`q_1` et :math:`q_4`.

Nous avons vérifié la fermeture hors de ROS, en recalculant avec l'URDF la position des
deux repères :math:`A_3`. Le test couvre 169 configurations (:math:`q_1` de 90° à 150°,
:math:`q_4` de 20° à 80°, par pas de 5°), atteintes par un chemin continu depuis la
configuration de référence. L'écart maximal entre ``A3_link2`` et ``A3_link3`` est de
**0,09 nm** : c'est la précision du calcul. En revanche, une consigne qui saute d'un coup
loin de la position actuelle peut faire converger le calcul vers l'autre configuration
d'assemblage, avec les coudes inversés. En pratique, les angles varient continûment :
le simulateur limite la vitesse des moteurs à 6 rad/s, et les vrais moteurs ont eux aussi
une vitesse limitée.

Les butées, des liens à part
----------------------------

Chaque butée est un lien fixé à ``base``, avec son repère à son centre. Il porte deux
éléments :

- pour l'affichage, son maillage (orange) ;
- pour la collision, une boîte de 4 × 4 × 35 mm.

Nous avions d'abord ajouté les butées comme visuels supplémentaires de ``base``. Elles
apparaissaient alors en gris dans RViz. RViz affiche en effet tous les visuels d'un même
lien avec la couleur du premier : c'est le code de RViz, que nous avons vérifié. D'où un
lien par butée.

Les contacts avec les butées sont calculés par MuJoCo. Les boîtes de collision de l'URDF
ne servent ni à ``robot_state_publisher`` ni à RViz : elles ne s'affichent que si l'on
coche *Collision Enabled*.

Variante ros2_control
---------------------

L'argument ``ros2_control`` du fichier xacro, vrai par défaut, ajoute la balise
``<ros2_control>``. Elle ne déclare que ``joint_q1`` et ``joint_q4``, avec une commande
en position bornée par les limites de ``geometry.yaml``. Le *hardware interface*
``five_bars_hardware/MujocoTopicSystem`` communique avec le simulateur par les mêmes
topics que les curseurs. Le lancement ``sim_gui.launch.py`` utilisé ici passe
``ros2_control:=false``.

Affichage dans RViz
-------------------

Dans un terminal de la machine (hors du conteneur), depuis ``mujoco/five_bars_ws`` :

.. code-block:: bash

   docker/start.sh ros2 launch five_bars_bringup sim_gui.launch.py rviz:=true

.. figure:: ros_graphe.png
   :width: 80%
   :align: center
   :alt: Nœuds et topics qui alimentent RViz

   Les cinq nœuds lancés et les topics qui les relient. Ellipses : nœuds ;
   rectangles : topics ; note jaune : fichiers lus au lancement.

La configuration ``five_bars_bringup/rviz/five_bars.rviz`` utilise ``base`` comme repère
fixe et quatre affichages :

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Affichage
     - Contenu
   * - *Grid*
     - grille du plan :math:`(x_0, y_0)`
   * - *RobotModel*
     - le robot, d'après l'URDF publié sur ``/robot_description`` et les repères de
       ``/tf``
   * - *TF*
     - les repères de tous les liens, avec leur nom
   * - *Pen*
     - la position du stylo publiée sur ``/five_bars/pen_position`` (point rouge)

.. figure:: urdf_rviz_liens.png
   :width: 85%
   :align: center
   :alt: Liste des liens dans RViz

   Le panneau *RobotModel* liste les dix liens de l'URDF. ``A3_link2`` et ``A3_link3``
   sont grisés parce qu'ils n'ont pas de géométrie. Les repères TF sont affichés.

Topics présents pendant la simulation (``ros2 topic list``) :

.. code-block:: text

   /five_bars/joint_commands               consignes [q1, q4] (curseurs)
   /five_bars/pen_position                 position du stylo (state_updater)
   /five_bars/sim/actuated_joint_states    q1, q4 mesurés (simulateur)
   /five_bars/sim/joint_states             les 4 pivots, valeurs exactes du simulateur
   /five_bars/sim/pen_position             position du stylo selon le simulateur
   /joint_states                           les 4 pivots (state_updater)
   /robot_description                      l'URDF
   /tf, /tf_static                         repères des liens mobiles et fixes
   /parameter_events, /rosout              topics internes de ROS 2

Les topics ``/five_bars/sim/joint_states`` et ``/five_bars/sim/pen_position`` donnent
les valeurs exactes du simulateur. Ils ne servent pas à l'affichage, mais permettent de
contrôler le calcul de ``state_updater``.

Sources
-------

- Page du cours :doc:`../p00_5_bars_system_pencil_holder_with_rpi_and_dynamixel/p50s03_urdf`.
- Fichiers ``five_bars_description/urdf/five_bars.urdf.xacro``,
  ``five_bars_mujoco/five_bars_mujoco/state_updater_node.py`` et
  ``five_bars_bringup/launch/sim_gui.launch.py``.
