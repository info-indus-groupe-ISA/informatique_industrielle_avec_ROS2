# five_bars_drawing

Fait dessiner le système 5 barres (en simulation MuJoCo ou sur le vrai robot) avec les formes de
`five_bars_kinematics.drawing`, enregistre ce que le stylo a réellement tracé et le compare au tracé voulu.

## Utilisation

Dans un premier terminal, lancer la simulation :

```bash
ros2 launch five_bars_bringup sim_gui.launch.py rviz:=true
```

Dans un second terminal (même conteneur) :

```bash
ros2 run five_bars_drawing draw --ros-args -p forme:=cercle   # ou carre, segment, mecatronique
```

| Paramètre | Défaut | Rôle |
|---|---|---|
| `forme` | `cercle` | `cercle`, `carre`, `segment` ou `mecatronique` |
| `periode` | `0.05` | secondes entre deux points envoyés (points espacés d'environ 1 mm) |
| `attente_depart` | `2.0` | secondes pour rejoindre le premier point avant de commencer |
| `dossier` | `/ws/src/resultats_dessin` | où écrire `<forme>.csv` (positions du stylo) et `<forme>.svg` |

À la fin, le nœud affiche l'écart maximal entre le dessin obtenu et le tracé voulu.

## Écrire un mot

`lettres.py` contient une police à un seul trait (lettres A C E I M N O Q R S T U). Le stylo ne
pouvant pas se lever, chaque mot est un seul chemin continu : une lettre repasse sur ses propres
traits quand il le faut, et les lettres sont reliées par la ligne de base. La forme `mecatronique`
écrit MECATRONIQUE en lettres de 12 mm (777 points, une quarantaine de secondes). Pour un autre mot :

```python
from five_bars_drawing.lettres import mot
points = mot("INSA", x0=0.03, y0=0.15, hauteur=0.02)   # coin bas-gauche et hauteur en mètres
```

Au départ, le stylo rejoint le premier point en traçant : sur le papier, ce trajet se voit.

## Topics

* publie `/five_bars/joint_commands` (`std_msgs/Float64MultiArray`, `[q1, q4]` en rad) ;
* écoute `/five_bars/pen_position` (`geometry_msgs/PointStamped`), publié par `state_updater`.

Ce sont les mêmes topics pour la simulation et pour le vrai robot.

## Tests

`test/test_dessin_simulation.py` dessine le cercle, le carré et le segment dans la simulation MuJoCo
headless, à la même cadence que le nœud, et vérifie que le stylo reste à moins de 1 mm du tracé voulu
(0,5 mm au dernier point). Il fait de même pour le mot MECATRONIQUE, vérifie que son chemin est
continu, et qu'un dessin hors de la zone atteignable est refusé.

```bash
colcon test --packages-select five_bars_drawing --event-handlers console_direct+
colcon test-result --verbose
```
