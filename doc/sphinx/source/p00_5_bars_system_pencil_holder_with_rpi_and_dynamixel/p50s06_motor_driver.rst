##############################
Pilotage des moteurs avec ROS2
##############################

Cette page décrit le nœud ``motor_node`` du paquet ``five_bars_driver``. Il fait
le lien entre le logiciel de dessin et les deux servomoteurs de la maquette :
il écoute les angles voulus, les transmet aux moteurs en appliquant les
protections nécessaires, puis publie les angles réellement mesurés. Il joue pour
le vrai robot le rôle que ``sim_node`` joue dans la simulation : les topics de
consigne et de mesure sont les mêmes.

Rôle dans la chaîne
===================

.. graphviz::
   :caption: Place du nœud de pilotage dans la chaîne de dessin
   :align: center

   digraph chaine {
       rankdir=LR;
       bgcolor="transparent";
       node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11];
       edge [fontname="Helvetica", fontsize=10];

       dessin [label="five_bars_drawing\n(points + MGI)", fillcolor="#cfe8ff"];
       moteur [label="motor_node\n(Raspberry Pi)", fillcolor="#ffe9b3"];
       servos [label="2 x AX-12A", fillcolor="#d5f0d0"];
       etat   [label="state_updater\n(état complet + stylo)", fillcolor="#cfe8ff"];
       rviz   [label="RViz", fillcolor="#cfe8ff"];

       dessin -> moteur [label="/five_bars/joint_commands\nangles voulus (rad)"];
       moteur -> servos [label="positions cibles"];
       servos -> moteur [label="positions mesurées"];
       moteur -> etat   [label="/five_bars/actuated_joint_states\nq1, q4 mesurés (rad)"];
       etat   -> rviz   [label="/joint_states\n+ position du stylo"];
   }

La comparaison entre les angles voulus et les angles mesurés permet de voir, dans
RViz, l'écart entre le tracé demandé et le tracé réellement exécuté.

Interfaces ROS2
===============

.. list-table::
   :header-rows: 1
   :widths: 25 25 50

   * - Topic
     - Sens
     - Contenu
   * - ``/five_bars/joint_commands``
     - entrée
     - ``std_msgs/Float64MultiArray``, ``data = [q1, q4]`` : angles voulus en
       radians, publiés par le nœud ``draw`` de ``five_bars_drawing`` (un point
       toutes les 0,05 s par défaut).
   * - ``/five_bars/actuated_joint_states``
     - sortie
     - ``sensor_msgs/JointState`` : angles mesurés ``joint_q1`` et ``joint_q4``
       en radians, publiés à 50 Hz par défaut. C'est l'entrée de ``state_updater``.

Les angles ``q1`` et ``q4`` sont **absolus** : ils sont mesurés par rapport à
l'axe x du repère R0 du cours (A1 à l'origine), comme dans ``five_bars_kinematics``.
``q1`` commande le moteur gauche et ``q4`` le moteur droit. Le message n'a pas de
noms : l'ordre des articulations dans ``motors.yaml`` doit donc être
``[joint_q1, joint_q4]``.

Le nœud ne publie pas sur ``/joint_states`` : c'est ``state_updater`` qui le fait,
après avoir reconstruit l'état complet du mécanisme (avec les pivots passifs) à
partir des deux angles moteurs. Il doit donc être lancé avec ``input_topic`` égal
au topic de mesure :

.. code-block:: bash

   ros2 run five_bars_mujoco state_updater --ros-args \
     -p input_topic:=/five_bars/actuated_joint_states

Conversion angle et position moteur
===================================

Le servo AX-12A se positionne par un entier de 0 à 1023 sur une plage de 300°.
Le zéro du moteur ne coïncide pas avec l'axe x du mécanisme : la conversion
utilise donc un **offset de calibration** et un **sens de rotation**.

.. code-block:: text

   ticks = offset + direction * q / résolution

- ``offset_ticks`` : position du moteur quand l'angle du mécanisme vaut 0. Cette
  valeur peut sortir de 0..1023, car l'angle 0 n'est pas forcément atteignable
  par le mécanisme : on la calcule à partir d'une pose de référence.
- ``direction`` : +1, ou -1 si le moteur est monté en sens inverse.

Protections
===========

Le mécanisme peut être abîmé par une consigne trop large. Trois protections se
cumulent :

1. **Limites logicielles** : chaque angle est borné à ``[q_min, q_max]`` avant
   d'être converti, et un avertissement est écrit dans le journal. Ces valeurs
   reprennent celles de ``five_bars_description/config/geometry.yaml``. Le nœud de
   dessin refuse déjà un dessin qui sort de ces limites ; celles du pilote sont
   une seconde barrière.
2. **Limites matérielles** : les mêmes limites sont écrites dans les registres
   *CW/CCW Angle Limit* de chaque servo. Même si le logiciel avait un défaut, le
   moteur refuserait de dépasser la butée.
3. **Consignes invalides refusées** : un angle non fini (``NaN``), un nombre
   d'angles incorrect ou des noms d'articulations inconnus sont rejetés au lieu
   d'être devinés.

Au démarrage, le nœud relit la position actuelle des moteurs et la prend comme
cible *avant* d'activer le couple : le mécanisme ne saute pas vers une ancienne
consigne mémorisée par le servo.

.. warning::

   Au premier essai sur le matériel, travailler à vide (sans stylo), à vitesse
   réduite, avec une main près de l'alimentation.

Calibration de l'offset
=======================

L'angle q = 0 (bras alignés sur l'axe x) n'est en général pas atteignable par le
mécanisme. On calibre donc sur une **pose de référence connue**.

1. Choisir un point de la zone de dessin, par exemple le premier point d'une
   forme, et le marquer sur la maquette.
2. Calculer les angles ``(q1, q4)`` de ce point avec le modèle inverse
   (``inverse_kinematics`` de ``five_bars_kinematics``) et la géométrie de
   ``geometry.yaml``.
3. Moteurs sans couple, placer le stylo sur ce point à la main.
4. Lire la position présente de chaque moteur (Dynamixel Wizard 2.0), soit
   ``ticks_ref``.
5. Calculer l'offset de chaque moteur :

   .. code-block:: bash

      python3 -c "from five_bars_driver.conversion import offset_from_reference as o; print(o(<ticks_ref>, <q_ref>, <direction>))"

6. Reporter les valeurs dans ``offsets_ticks`` de ``motors.yaml``.
7. Vérifier le sens : en commandant un petit déplacement de ``q1`` (par exemple
   +0,1 rad), le bras gauche doit tourner dans le sens de l'angle croissant.
   Sinon, passer ``direction`` à -1 pour ce moteur et recalculer l'offset.
8. Mesurer les butées mécaniques à la main et vérifier que ``q_min`` et ``q_max``
   gardent une marge avant elles.

Paramètres
==========

Les paramètres se règlent dans ``config/motors.yaml``.

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Paramètre
     - Rôle
   * - ``use_fake``
     - ``true`` : simulation sans moteur, ``false`` : matériel réel
   * - ``port``, ``baudrate``
     - liaison avec l'interface USB des moteurs
   * - ``joint_names``, ``ids``
     - nom (identique à l'URDF) et identifiant de chaque moteur
   * - ``offsets_ticks``, ``directions``
     - calibration de chaque articulation
   * - ``q_min``, ``q_max``
     - limites d'angle en radians
   * - ``moving_speed``
     - vitesse du servo (1 à 1023, 0 = vitesse maximale, à éviter)

Lancement
=========

.. code-block:: bash

   # simulation, sans moteur (mode par défaut)
   ros2 launch five_bars_driver driver.launch.py

   # moteurs réels
   ros2 launch five_bars_driver driver.launch.py use_fake:=false

Tests
=====

La logique de conversion et de sécurité est isolée de ROS : elle se teste sur
n'importe quelle machine, sans matériel.

.. code-block:: bash

   cd five_bars_driver
   python3 -m pytest -v

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Test
     - Ce qu'il garantit
   * - Aller-retour angle, position, angle
     - la conversion ne déforme pas les angles (à un pas moteur près)
   * - Sens de rotation inversé
     - un moteur monté à l'envers est bien pris en compte
   * - Consigne hors limites
     - l'angle est bien coupé, et la cible ne sort jamais des limites
   * - Angle ``NaN`` ou hors plage
     - la consigne est refusée, jamais envoyée au moteur
   * - Taille de la consigne
     - un message qui n'a pas exactement ``[q1, q4]`` est refusé
   * - Calibration sur pose de référence
     - le moteur lu dans la pose connue est bien reconverti en l'angle attendu,
       même quand l'offset sort de 0..1023
   * - Pilote simulé
     - un moteur sans couple ne bouge pas, la butée matérielle bloque la cible

Un test est pertinent s'il échoue quand le code est cassé : en supprimant le
bornage des consignes, deux de ces tests échouent.
