Description mécanique
=====================

Le pantographe est un **mécanisme plan à cinq barres**. Deux moteurs fixés au bâti
entraînent chacun un bras ; les trois autres articulations sont libres. La pointe du
stylo, portée par l'avant-bras gauche, se déplace dans le plan de la feuille.

Cette page décrit les pièces, leurs dimensions, leur disposition en hauteur, les
actionneurs et les butées du bâti. Les équations du mécanisme sont dans la page
:doc:`doc_modele`.

.. figure:: ../p00_5_bars_system_pencil_holder_with_rpi_and_dynamixel/resources/img/real_system_photo.png
   :width: 75%
   :align: center
   :alt: Photo de la maquette réelle

   La maquette réelle (photo du cours) : les deux servomoteurs Dynamixel AX-12A sont en
   bas de la photo, avec leurs palonniers blancs. Les bras et les avant-bras sont des
   tiges de Ø 5 mm reliées par des moyeux.

Les pièces et leur nom dans le modèle
-------------------------------------

Le modèle CAO du cours (conçu par M. Olivier Piccin) comporte cinq sous-ensembles. Le
bâti est formé de deux plaques entretoisées qui portent les deux moteurs. Nous y
ajoutons les deux butées, fournies comme pièces séparées, et la pointe du stylo, qui
sert d'outil.

.. list-table::
   :header-rows: 1
   :widths: 22 18 60

   * - Pièce (CAO)
     - Nom (URDF, MJCF)
     - Rôle
   * - ``BATI_ASM``
     - ``base``
     - bâti et moteurs, porte le repère :math:`R_0`
   * - ``LINK1_ASM``
     - ``link1``
     - bras gauche :math:`A_1A_2`, moteur :math:`q_1`
   * - ``LINK2_ASM``
     - ``link2``
     - avant-bras gauche :math:`A_2A_3`, **porte le stylo**
   * - ``LINK3_ASM``
     - ``link3``
     - avant-bras droit :math:`A_4A_3`
   * - ``LINK4_ASM``
     - ``link4``
     - bras droit :math:`A_5A_4`, moteur :math:`q_4`
   * - ``stopper_01``, ``stopper_02``
     - ``stopper_01``, ``stopper_02``
     - butées fixées au bâti
   * - porte-stylo (partie de ``link2``)
     - ``pen_tip``
     - pointe du stylo : le point que l'on pilote

.. figure:: ../p00_5_bars_system_pencil_holder_with_rpi_and_dynamixel/resources/img/pantograph_step_model.png
   :width: 70%
   :align: center
   :alt: Modèle CAO du pantographe

   Modèle CAO de l'assemblage. L'avant-bras gauche ``link2``, en vert, porte le stylo.

Architecture
------------

Les cinq articulations sont des pivots d'axe vertical, parallèle à :math:`\vec z_0` :

- :math:`A_1` et :math:`A_5` sont fixés au bâti et **motorisés** (angles :math:`q_1` et
  :math:`q_4`, mesurés depuis :math:`\vec x_0`) ;
- :math:`A_2`, :math:`A_3` et :math:`A_4` sont **passifs**.

Les barres forment une chaîne fermée :math:`A_1 A_2 A_3 A_4 A_5`. Pour un mécanisme
plan de :math:`n = 5` solides (bâti compris) reliés par :math:`p = 5` pivots, la mobilité
vaut :math:`m = 3(n-1) - 2p = 2`. Les deux moteurs suffisent donc à fixer la position
du stylo dans le plan.

.. figure:: mecanique_vue_dessus.png
   :width: 85%
   :align: center
   :alt: Vue de dessus du mécanisme avec les butées

   Vue de dessus, tracée à partir des maillages du modèle dans la configuration de
   référence de la CAO. En orange : les butées et les secteurs de :math:`q_4` qu'elles
   interdisent. En pointillés : la zone où ont été faits les tests de dessin.

Dimensions
----------

Les longueurs ont été mesurées sur la CAO par ajustement de cercles sur les alésages des
pivots (script ``five_bars_description/tools/measure_cad.py``). Elles diffèrent de
celles du schéma cinématique du cours :

.. list-table::
   :header-rows: 1
   :widths: 40 20 20 20

   * - Longueur
     - Schéma du cours
     - CAO (utilisée)
     - Écart
   * - :math:`l_0 = A_1A_5` (bâti)
     - 137,98 mm
     - 137,98 mm
     - 0
   * - :math:`l_1 = A_1A_2` (bras gauche)
     - 80,0 mm
     - 80,0 mm
     - 0
   * - :math:`l_2 = A_2A_3` (avant-bras gauche)
     - 146,3 mm
     - 157,0 mm
     - **+10,7 mm**
   * - :math:`l_3 = A_4A_3` (avant-bras droit)
     - 146,3 mm
     - 147,0 mm
     - +0,7 mm
   * - :math:`l_4 = A_5A_4` (bras droit)
     - 80,0 mm
     - 79,0 mm
     - −1,0 mm

Le schéma du cours est symétrique, la CAO ne l'est pas. Les maillages ne referment la
chaîne en :math:`A_3` qu'avec les cotes de la CAO : ce sont donc elles que contient
``config/geometry.yaml``, la source unique de la géométrie pour l'URDF, le modèle
MuJoCo et le modèle géométrique. Les cotes de la maquette réelle n'ont pas encore été
relevées. Si un tracé réel s'écarte du tracé simulé, c'est la première chose à vérifier.

**Le stylo n'est pas en** :math:`A_3`. Il est tenu par un alésage de Ø 12 mm du
porte-stylo, sur ``link2``. Dans le repère de cette barre (origine :math:`A_3`, axe
:math:`x` de :math:`A_2` vers :math:`A_3`), il est en
:math:`(p_x, p_y) = (-16\ \text{mm},\ +21\ \text{mm})`, c'est-à-dire 16 mm avant
:math:`A_3` et 21 mm vers l'extérieur. Le modèle géométrique en tient compte.

Étagement en hauteur
--------------------

Le mécanisme est plan, mais ses pièces sont à des hauteurs différentes pour pouvoir se
croiser. Hauteurs relevées sur les maillages, dans :math:`R_0` :

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Élément
     - Hauteur :math:`z`
   * - dessus de la plaque supérieure du bâti
     - 56 mm
   * - tiges de ``link1`` et ``link3`` (Ø 5 mm)
     - axe à 68 mm (de 65,5 à 70,5 mm)
   * - tiges de ``link2`` et ``link4`` (Ø 5 mm)
     - axe à 82 mm (de 79,5 à 84,5 mm)
   * - butées (plots de 4 × 4 mm, enfoncés dans la plaque)
     - de 48 à 83 mm, soit 27 mm au-dessus de la plaque
   * - plan de référence des pivots dans le modèle
     - 85 mm

En :math:`A_2`, le bras gauche passe sous son avant-bras. En :math:`A_4`, c'est l'inverse
à droite : l'avant-bras passe sous le bras. Les deux niveaux de tiges sont à la hauteur
des butées : une butée peut donc arrêter n'importe quelle tige qui passe sur elle. Pour
cette raison, la vue de dessus suffit à savoir quelles pièces les butées peuvent toucher.

Actionneurs
-----------

Les deux moteurs sont des servomoteurs **Dynamixel AX-12A** de ROBOTIS. Ce ne sont pas
des moteurs pas à pas : chaque module regroupe un moteur à courant continu, un réducteur,
un capteur de position et une carte d'asservissement. On lui envoie une position à
atteindre, et il renvoie sa position mesurée.

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Caractéristique (documentation ROBOTIS)
     - Valeur
   * - course en mode position
     - 0 à 300°, codée sur 1024 positions (0,29° par pas)
   * - réduction
     - 254 : 1
   * - couple de blocage
     - 1,5 N·m (à 12 V, 1,5 A)
   * - vitesse à vide
     - 59 tr/min (à 12 V)
   * - alimentation
     - 9 à 12 V (11,1 V conseillés)
   * - liaison
     - bus série TTL *half-duplex* : un seul fil de données, moteurs chaînés
   * - retours disponibles
     - position, vitesse, charge, température, tension

Sur notre maquette (relevé du 16 décembre 2026), les moteurs répondent aux
identifiants **1** (:math:`q_1`) et **2** (:math:`q_4`), à **115 200 bauds**, via
l'adaptateur USB du Raspberry Pi 5 (``/dev/ttyUSB0``).

Points d'attention constatés :

- **Zone morte.** Sur les 360° d'un tour, 60° ne sont pas couverts par le capteur. Dans
  cette zone, la position lue saute entre 0 et 1023, et elle n'a pas de sens.
  L'orientation des palonniers au montage décide où tombe cette zone par rapport aux
  angles :math:`q_1` et :math:`q_4` utiles. La calibration sert à la repérer.
- **Vitesse.** Une consigne de vitesse nulle (registre *Moving Speed* = 0) signifie
  « vitesse maximale », soit environ 350°/s. Il faut toujours fixer une vitesse
  modérée avant d'envoyer une position.
- **Couple.** ROBOTIS conseille une charge inférieure au cinquième du couple de
  blocage, soit 0,3 N·m. Les bras ne pèsent que quelques dizaines de grammes : la marge
  est grande, mais un moteur qui force contre une butée chauffe.

Les butées du bâti
------------------

Le bâti porte deux plots, ``stopper_01`` et ``stopper_02``. Ils étaient absents de
l'URDF et du modèle MuJoCo du cours. Nous les avons ajoutés, en position mesurée sur
leurs maillages (section ``stoppers`` de ``geometry.yaml``) :

.. list-table::
   :header-rows: 1
   :widths: 25 35 40

   * - Butée
     - Centre dans :math:`R_0`
     - Position
   * - ``stopper_01``
     - (183,0 ; 0,0) mm
     - à 45 mm de :math:`A_5`, dans le prolongement de :math:`A_1A_5`
   * - ``stopper_02``
     - (115,5 ; 39,0) mm
     - à 45 mm de :math:`A_5`, côté intérieur, à 120° de :math:`\vec x_0`

Pour savoir ce qu'elles bloquent, nous avons balayé toutes les configurations
assemblables, par pas de 0,5°, en cherchant quelles tiges passent sur une butée. Les
résultats ont été vérifiés dans MuJoCo, où les butées sont déclarées en collision avec
les tiges du côté droit (test ``five_bars_mujoco/test/test_butees.py``) :

- **Le bras droit** ``link4`` touche ``stopper_01`` pour :math:`q_4` entre −5,75° et
  5,75°, et ``stopper_02`` pour :math:`q_4` entre 113,5° et 126,5°. C'est leur rôle
  normal : elles limitent la course de :math:`q_4`.
- **L'avant-bras droit** ``link3`` peut aussi toucher ``stopper_02``, mais seulement
  bras presque tendus (:math:`q_1 > 162°` et :math:`q_4 < 13°`), loin de la zone de
  dessin.
- **Les pièces de gauche** (``link1``, ``link2``) ne touchent jamais une butée. Dans
  toute la course permise, le stylo et les centres des pivots en restent à plus de
  34 mm. Aucune butée n'agit donc sur le bras gauche.

Comparaison avec les bornes logicielles de ``geometry.yaml`` :

.. list-table::
   :header-rows: 1
   :widths: 40 30 30

   * -
     - :math:`q_1`
     - :math:`q_4`
   * - bornes logicielles (cours)
     - 30° à 170°
     - 10° à 150°
   * - course permise par les butées
     - aucune limite (sauf bras tendus)
     - 5,75° à 113,5°

La borne basse de :math:`q_4` (10°) est atteinte avant la butée : ``stopper_01`` n'est
qu'une sécurité. En revanche, **la borne haute de 150° est physiquement inatteignable** :
le bras s'arrête contre ``stopper_02`` vers 114°. La simulation le confirme. Commandé à
140°, le bras reste à 114,0° :

.. figure:: butee_mujoco.png
   :width: 80%
   :align: center
   :alt: Bras droit arrêté par la butée dans MuJoCo

   Consigne :math:`q_1 = 90°`, :math:`q_4 = 140°` : la tige du bras droit (en bleu) est
   plaquée contre ``stopper_02`` (en orange).

.. figure:: butee_curseurs.png
   :width: 45%
   :align: center
   :alt: Consigne et mesure dans la fenêtre des curseurs

   La consigne de :math:`q_4` vaut 140,3°, mais la mesure reste à 114,01°.

Nous n'avons pas modifié la borne de 150°, qui vient du cours. Nous proposons de la
ramener vers 110°, pour qu'une consigne ne pousse jamais le bras contre la butée.

Sources
-------

- Pages du cours :doc:`../p00_5_bars_system_pencil_holder_with_rpi_and_dynamixel/p50s03_urdf`
  (pièces de la CAO, butées) et le fichier ``five_bars_description/config/geometry.yaml``.
- Documentation ROBOTIS de l'AX-12A : https://emanual.robotis.com/docs/en/dxl/ax/ax-12a/
