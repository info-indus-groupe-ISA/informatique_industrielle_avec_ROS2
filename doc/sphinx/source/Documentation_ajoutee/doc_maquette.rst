Essais sur la maquette réelle
=============================

Cette page rend compte de la première séance sur la maquette, le 16 décembre 2026, et
de ce que nous en avons tiré : un incident, une analyse et des sécurités ajoutées au
programme de pilotage.

Le matériel et les programmes
-----------------------------

Les deux AX-12A sont reliés au Raspberry Pi 5 par un adaptateur USB, vu par le système
comme ``/dev/ttyUSB0``. Le SDK Dynamixel est déjà installé sur le Pi avec ROS 2 Jazzy.
Pour avoir le droit d'utiliser le port série, l'utilisateur doit être dans le groupe
``dialout`` (``sudo usermod -aG dialout $USER``, puis ``newgrp dialout``).

Pour cette première prise en main, nous avons écrit de petits programmes Python sans
ROS, dans le dossier ``pantograph/`` du dépôt :

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Programme
     - Rôle
   * - ``scan.py``
     - cherche les moteurs branchés (identifiant et vitesse du bus)
   * - ``releve.py``
     - couple coupé, affiche en direct les positions quand on bouge les bras à la main
   * - ``calibration.py``
     - réglages mesurés : lien entre position moteur et angle, limites
   * - ``kinematics.py``
     - modèle géométrique direct et inverse, en mm
   * - ``trajectoires.py``
     - position de repos, segment et cercle
   * - ``pilotage.py``
     - fait dessiner la maquette ; ``--simu`` remplace les moteurs par un faux bus
   * - ``ax12.py``
     - communication avec les AX-12A (protocole 1.0)

Déroulement de la séance
------------------------

**Communication.** ``scan.py`` a trouvé les moteurs d'identifiants **1** et **2** à
**115 200 bauds** (la valeur d'usine est 1 000 000). Dès la première écriture, le
programme s'est arrêté sur l'erreur *There is no status packet!* : les moteurs sont
réglés pour ne répondre qu'aux lectures (registre *Status Return Level* = 1). Nous
avons donc écrit sans attendre de réponse. Conséquence : **une écriture n'est jamais
confirmée par le moteur**.

**Repérage des moteurs.** Vu du côté des barres, le moteur d'identifiant 1 est bien
:math:`A_1`, celui de :math:`q_1`, comme dans le modèle.

**Zone sans mesure.** En tournant un bras à la main, la position lue saute d'un bord à
l'autre. Pour le moteur 2, nous avons relevé 290, 222, 154, 17, puis directement 1001.
Le bras traversait les 60° que le capteur ne mesure pas.

**Palonniers mal placés.** Au milieu de la zone où nous voulions dessiner, les moteurs
lisent **56** (moteur 1) et **1023** (moteur 2). Le moteur 2 est déjà au bord de sa plage
de mesure, et le moteur 1 presque à l'autre bord. Les positions mesurables ne forment
qu'un petit domaine : de 24 à 228 pour le moteur 1, de 821 à 1009 pour le moteur 2.

**Calibration.** Les références habituelles, bras à 90°, tombent dans la zone sans
mesure. Nous avons donc pris les bras alignés vers l'extérieur sur la ligne des
moteurs :

.. list-table::
   :header-rows: 1
   :widths: 30 35 35

   * -
     - Moteur 1 (:math:`q_1`)
     - Moteur 2 (:math:`q_4`)
   * - bras aligné vers l'extérieur
     - position 255, :math:`q_1 = 180°`
     - position 880, :math:`q_4 = 0°`
   * - sens
     - la position augmente avec :math:`q_1`
     - la position augmente avec :math:`q_4`
   * - limites retenues le 16/12
     - 114° à 180° (positions 30 à 255)
     - 0° à 33° (positions 880 à 993)

Vérification : la position du milieu (56 ; 1023) donne :math:`q_1 \approx 122°` et
:math:`q_4 \approx 42°`, ce qui correspond à la photo prise à ce moment.

**Essais.** La position de repos a été atteinte à chaque essai, avec moins de 1 mm
d'écart d'après les positions relues par les moteurs. À l'essai suivant, le bras est
parti **rapidement vers l'espace entre les deux moteurs**. Nous avons débranché
l'alimentation, puis décidé de tout valider en simulation avant de revenir sur la
maquette (voir :doc:`doc_simulation`).

Analyse de l'incident
---------------------

Nous n'avons pas pu établir la cause avec certitude. En reprenant le programme et la
maquette, nous avons trouvé cinq points faibles, qui suffisent chacun à expliquer un
mouvement rapide ou un crayon parti entre les moteurs :

#. **Une écriture perdue passe inaperçue.** À la mise sous tension, la vitesse
   enregistrée dans un AX-12A vaut 0, ce qui veut dire « vitesse maximale »
   (environ 350°/s). Si l'écriture de la vitesse est perdue, le moteur part à pleine
   vitesse, et rien ne le signale.
#. **Une ancienne consigne reste en mémoire.** Activer le couple envoie le moteur vers la
   consigne enregistrée dans son registre *Goal Position*. Elle peut dater d'un essai
   précédent, ou d'un autre groupe.
#. **Le changement de mode d'assemblage.** Bras presque tendus, le mécanisme est proche
   de sa singularité. Manipulé à la main, par exemple pendant la calibration, il peut
   basculer dans l'autre mode d'assemblage : :math:`A_3` passe alors de l'autre côté de
   la droite :math:`A_2A_4`, et le crayon se retrouve du côté des moteurs. Les capteurs
   des moteurs ne voient pas la différence. Or les limites du 16/12 autorisaient ces
   configurations (:math:`q_1` jusqu'à 180°, :math:`q_4` jusqu'à 0°).
#. **Le modèle inverse acceptait des points de l'autre mode.** Pour un point entre les
   moteurs, comme (70 ; 0) mm, il renvoyait des angles dans les limites. Mais avec ces
   angles, le mécanisme monté coudes vers l'extérieur met le crayon en (52 ; 129) mm. Le
   modèle géométrique d'Ilkan (``five_bars_kinematics``) se comporte de la même façon.
#. **Le décalage du crayon n'était pas pris en compte** : ``PEN`` valait (0 ; 0). Le
   programme pilotait donc l'axe :math:`A_3`, et non la pointe du crayon.

Les sécurités ajoutées
----------------------

``pilotage.py`` applique maintenant six contrôles, dans cet ordre. Le couple est coupé
dès que l'un d'eux échoue, et dans tous les cas à la fin du programme :

#. toutes les consignes sont calculées avant de bouger. Un seul point hors limites, et
   rien ne part ;
#. chaque moteur doit être en mode position (un moteur en mode roue est refusé), et son
   bras dans la plage où la mesure est fiable (positions 30 à 993) et dans les limites
   de calibration ;
#. la consigne de chaque moteur est mise à sa position actuelle **avant** d'activer le
   couple. Activer le couple ne fait donc plus bouger le bras (point faible 2) ;
#. la vitesse et le couple maximal sont écrits, puis la vitesse est **relue**. Si elle
   n'a pas été prise en compte, on s'arrête (point faible 1). Le couple est limité à la
   moitié du couple de blocage ;
#. le premier point est rejoint par petits pas, de 2° au plus par moteur, depuis la
   position actuelle ;
#. après chaque point, la position relue est comparée à la consigne. Au-delà de
   15 unités (environ 4,4°), on s'arrête : bras bloqué ou consigne mal reçue.

En plus de ces contrôles :

- les limites sont **resserrées** à :math:`q_1 \le 165°` et :math:`q_4 \ge 8°`. Les
  configurations proches de la singularité (point faible 3) et la butée ``stopper_01``
  (vers :math:`q_4 = 6°`, voir :doc:`doc_mecanique`) sont ainsi exclues ;
- le modèle inverse vérifie que les angles trouvés remettent bien le crayon au point
  demandé, dans le mode d'assemblage de la maquette (point faible 4) ;
- ``PEN`` vaut maintenant (−16 ; 21) mm, la valeur de la CAO (point faible 5) ;
- la vitesse est limitée à 100, et vaut 40 par défaut (environ 27°/s).

Ces sécurités sont vérifiées sans la maquette, avec un faux bus qui imite les points
faibles : ancienne consigne en mémoire, écriture de vitesse perdue, bras dans la zone
sans mesure, moteur en mode roue, bras bloqué. Il y a 12 tests dans
``pantograph/test/test_pilotage.py``. Avec ceux du modèle géométrique et de la
calibration, les 30 tests de ``pantograph/`` passent.

La zone de dessin réelle
------------------------

Avec cette calibration et ces limites, le crayon ne peut aller que dans une bande
étroite, en biais, d'environ 2 000 mm² :

.. figure:: maquette_zone.png
   :width: 70%
   :align: center
   :alt: Zone de dessin de la maquette comparée à celle des tests du cours

   Zone permise sur notre maquette (en bleu), comparée à la zone des tests du cours.
   La position de repos, le segment et le cercle sont exprimés pour la pointe du crayon.

Le plus grand cercle qui y tient a un rayon d'environ 14 mm. Nous avons placé la
position de repos en (76 ; 133) mm, un segment horizontal de 20 mm et un cercle de
9 mm de rayon, tous à au moins 3 mm du bord. Les formes des tests du cours, comme le
cercle de 20 mm de rayon, sont impossibles tant que les palonniers restent dans cette
orientation.

À faire à la prochaine séance
-----------------------------

#. **Mettre le Pi à jour.** Les modifications faites sur le Pi le 16/12 sont maintenant
   dans le dépôt. Il faut annuler celles du Pi (``git checkout -- .``), puis récupérer
   le dépôt (``git pull``).
#. **Vérifier le mode d'assemblage avant tout mouvement** : coudes vers l'extérieur,
   porte-crayon du côté de la feuille et non des moteurs.
#. **Contrôler le modèle à la règle.** Avec ``releve.py``, placer la pointe du crayon en
   quelques points, puis comparer les positions affichées et mesurées. Mesurer au
   passage le décalage réel du crayon.
#. **Voir avec l'enseignant l'orientation des palonniers.** Tourner celui du moteur 2 de
   60 à 90° sur son axe placerait la zone de dessin au milieu de la plage de mesure, et
   l'agrandirait nettement.
#. **Vérifier les butées.** Le bras droit a pu être aligné à :math:`q_4 = 0°` pour la
   calibration, alors que ``stopper_01`` l'aurait arrêté vers 6°. Cette butée n'est
   donc probablement pas montée sur notre maquette.
#. **Premiers mouvements sans crayon**, à la vitesse 40, une main près de l'alimentation.
