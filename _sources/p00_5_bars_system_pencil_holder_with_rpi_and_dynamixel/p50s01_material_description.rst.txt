#########################################################
Description du matériel de la plateforme système 5 barres
#########################################################

Vue d'ensemble
==============

La maquette est un mécanisme à cinq barres qui sert de traceur : un stylo,
fixé à l'extrémité du mécanisme, reproduit un dessin. Le mouvement est produit
par **deux servomoteurs** Dynamixel AX-12A, commandés par un **Raspberry Pi 5**
qui exécute ROS2.

Cette page présente chaque composant (rôle, caractéristiques, précautions,
documentation constructeur), puis l'alimentation et le câblage. Les angles des
articulations et leur conversion en commandes moteur sont traités dans la page
:doc:`p50s03_urdf` et dans la page consacrée au pilotage des moteurs.

.. figure:: resources/img/real_system_photo.png
   :width: 90%
   :alt: Photo générale de la maquette

   Maquette utilisée.

Raspberry Pi 5
==============

.. figure:: resources/img/rpi.png
   :width: 50%
   :alt: Carte Raspberry Pi 5 vue de dessus

   Raspberry Pi 5.

**Rôle** : calculateur embarqué qui exécute ROS2 et envoie les consignes aux
moteurs par le bus Dynamixel.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Caractéristique
     - Valeur
   * - Modèle
     - Raspberry Pi 5, [X] Go de RAM
   * - Système
     - Ubuntu [version], ROS2 [distribution]
   * - Alimentation
     - USB-C, [tension] V / [courant] A
   * - Liaison avec l'interface
     - Port USB, vu comme ``/dev/[ttyUSB0 ou ttyACM0]``

**Documentation** : `Raspberry Pi 5, fiche produit <https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-product-brief.pdf>`__

Interface USB ↔ bus Dynamixel
=============================

.. figure:: resources/img/interface.png
   :width: 50%
   :alt: Interface USB vers bus Dynamixel U2D2

   Interface entre le Raspberry Pi et le bus Dynamixel.

**Rôle** : convertir les signaux USB du Raspberry Pi en signaux compréhensibles
par le bus Dynamixel, qui est une liaison série **half-duplex** : une seule ligne
sert à l'émission et à la réception, le Raspberry Pi (maître) interroge les
moteurs (esclaves) l'un après l'autre.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Caractéristique
     - Valeur
   * - Modèle
     - [U2D2 ou autre, selon l'étiquette]
   * - Côté ordinateur
     - USB
   * - Côté moteurs
     - TTL, [débit configuré] bit/s

.. note::

   [Préciser si cette carte alimente les moteurs. Ce n'est en général pas le
   cas : l'alimentation des moteurs est fournie séparément.]

**Documentation** : `Interface U2D2, manuel ROBOTIS <https://docs.robotis.com/docs/parts/interface/u2d2/>`__

Servomoteurs Dynamixel AX-12A
=============================

.. figure:: resources/img/dynamixel.png
   :width: 50%
   :alt: Servomoteur Dynamixel AX-12A

   Servomoteur Dynamixel AX-12A.

**Rôle** : actionner les deux bras motorisés pour que le stylo suive la
trajectoire souhaitée.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Caractéristique
     - Valeur
   * - Alimentation
     - [9 à 12 V, à vérifier]
   * - Protocole
     - Dynamixel [1.0, à vérifier], bus TTL
   * - Plage angulaire et résolution
     - [300°, 10 bits, à vérifier]
   * - Identifiants sur la maquette
     - ID [1] : moteur [gauche], ID [2] : moteur [droit]

**Documentation** : `AX-12A, fiche de référence ROBOTIS <https://docs.robotis.com/docs/dxl/model_reference/ax_series/ax-12a/>`__

Alimentation
============

Les moteurs sont alimentés par [modèle d'alimentation], qui délivre [tension] V
et au plus [courant] A.

.. warning::

   Les moteurs ne s'alimentent jamais par l'USB du Raspberry Pi : ils
   consomment bien plus que ce qu'un port USB peut fournir.

Câblage
=======

.. figure:: resources/img/cablage.jpg
   :width: 70%
   :alt: Photo du câblage entre le Raspberry Pi, l'interface et les moteurs

   Câblage de la maquette.

Ordre de mise sous tension :

1. [Vérifier que le mécanisme est libre de ses mouvements.]
2. [Brancher l'alimentation des moteurs.]
3. [Démarrer le Raspberry Pi et lancer le nœud de commande.]

Ordre de mise hors tension : l'inverse.
