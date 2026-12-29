Modèle géométrique
==================

.. figure:: schema.png
   :width: 70%
   :align: center
   :alt: Schéma cinématique du pantographe

   Schéma cinématique du système 5 barres : :math:`A_1` et :math:`A_5` sont actifs,
   les autres articulations sont passives.

Notations : :math:`A_1=(0,0)`, :math:`A_5=(l_0,0)`, angles mesurés depuis :math:`\vec{x}_0`.

Fermeture de boucle
-------------------

.. math::

   \begin{cases}
   l_1\cos q_1 + l_2\cos q_2 + l_3\cos q_3 - l_4\cos q_4 - l_0 = 0 \qquad (1)\\
   l_1\sin q_1 + l_2\sin q_2 + l_3\sin q_3 - l_4\sin q_4 = 0 \qquad (2)
   \end{cases}

Modèle géométrique direct (MGD)
-------------------------------

Connaissant :math:`(q_1,q_4)` :

.. math::

   A_2 = (l_1\cos q_1, l_1\sin q_1),\qquad
   A_4 = (l_0 + l_4\cos q_4, l_4\sin q_4)

:math:`A_3` est à l'intersection des cercles de centres :math:`A_2`, :math:`A_4`
et de rayons :math:`l_2`, :math:`l_3`. Avec :math:`d=\|A_4-A_2\|`,
:math:`\vec u=(A_4-A_2)/d` et :math:`\vec n` le vecteur :math:`\vec u` tourné de 90° :

.. math::

   a=\frac{l_2^2-l_3^2+d^2}{2d},\qquad h=\sqrt{l_2^2-a^2},\qquad
   A_3 = A_2 + a\,\vec u + h\,\vec n

La solution existe si :math:`|l_2-l_3|\le d\le l_2+l_3`.

Position du stylo
-----------------

Le stylo n'est pas en :math:`A_3` : il est porté par la barre :math:`l_2`, décalé de
:math:`(p_x, p_y)=(-0{,}016\ \text{m},\ 0{,}021\ \text{m})` dans le repère de cette barre
(x le long de :math:`A_2\to A_3`, y à gauche). Avec :math:`\vec u=(A_3-A_2)/l_2` :

.. math::

   P = A_3 + p_x\,\vec u + p_y\,\vec u^{\perp}

Choix de la configuration
-------------------------

Chaque intersection de cercles a deux solutions. Le code retient celle du schéma
(coudes vers l'extérieur) : côté ``+1`` pour :math:`A_3` (MGD) et :math:`A_2` (MGI),
côté ``-1`` pour :math:`A_4`.

Modèle géométrique inverse (MGI)
--------------------------------

On connaît la position du stylo :math:`P=(x,y)`. Le stylo est solidaire de la barre
:math:`l_2` : dans le repère de cette barre (origine :math:`A_2`, axe x vers :math:`A_3`),
il est en :math:`(l_2+p_x,\ p_y)`. Sa distance à :math:`A_2` est donc constante :

.. math::

   r=\sqrt{(l_2+p_x)^2+p_y^2},\qquad \varphi=\operatorname{atan2}(p_y,\ l_2+p_x)

1. :math:`A_2` est l'intersection du cercle :math:`(A_1, l_1)` et du cercle :math:`(P, r)`.
2. L'angle de la barre est :math:`q_2=\operatorname{atan2}(y-y_{A_2},\ x-x_{A_2})-\varphi`.
3. :math:`A_3 = A_2 + l_2\,(\cos q_2,\ \sin q_2)`.
4. :math:`A_4` est l'intersection du cercle :math:`(A_5, l_4)` et du cercle :math:`(A_3, l_3)`.
5. :math:`q_1=\operatorname{atan2}(y_{A_2}, x_{A_2})` et
   :math:`q_4=\operatorname{atan2}(y_{A_4}, x_{A_4}-l_0)`.

Si l'une des deux intersections n'existe pas, le point n'est pas atteignable.

Implémentation
--------------
Dans l'objectif de créer le code kinematics.py, on écrit dans un premier temps une 
fonction _intersection_cercles qui permet de détecter s'il y a une intersection et 
de renvoyer les coordonnées des points concernés si c'est le cas.
---
En se fondant sur cette fonction, on remplit la fonction forward_kinematics de la 
manière suivante : on détermine la position des poins A2 et A4 à l'aide des équations 
(1) et (2) du MGD, puis on étudie l'intersection des cercles de centres A2 et A4 et 
de rayons les longueurs des bras. On détermine ainsi les coordonnées de A3, puis on 
ajoute l'offset lié à la position du stylo en se fondant sur la CAO fournie. On 
obtient ainsi les coordonnées modélisées du stylo en fonction de q1 et q4.
---
De la même manière, pour la fonction inverse_kinematics, on part des coordonnées 
finales et on remonte par intersection des cercles de centres A1 et stylo d'un côté, 
A3 et A4 de l'autre. Les données q1 et q4 sont alors obtenues en utilisant atan2.



.. automodule:: five_bars_kinematics.kinematics
   :members:
