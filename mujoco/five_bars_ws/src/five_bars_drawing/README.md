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
ros2 run five_bars_drawing draw --ros-args -p forme:=cercle   # ou carre, segment
```

| Paramètre | Défaut | Rôle |
|---|---|---|
| `forme` | `cercle` | `cercle`, `carre` ou `segment` |
| `periode` | `0.05` | secondes entre deux points envoyés (points espacés d'environ 1 mm) |
| `attente_depart` | `2.0` | secondes pour rejoindre le premier point avant de commencer |
| `dossier` | `/ws/src/resultats_dessin` | où écrire `<forme>.csv` (positions du stylo) et `<forme>.svg` |

À la fin, le nœud affiche l'écart maximal entre le dessin obtenu et le tracé voulu.

## Topics

* publie `/five_bars/joint_commands` (`std_msgs/Float64MultiArray`, `[q1, q4]` en rad) ;
* écoute `/five_bars/pen_position` (`geometry_msgs/PointStamped`), publié par `state_updater`.

Ce sont les mêmes topics pour la simulation et pour le vrai robot.

## Tests

`test/test_dessin_simulation.py` dessine le cercle, le carré et le segment dans la simulation MuJoCo
headless, à la même cadence que le nœud, et vérifie que le stylo reste à moins de 1 mm du tracé voulu
(0,5 mm au dernier point). Il vérifie aussi qu'un dessin hors de la zone atteignable est refusé.

```bash
colcon test --packages-select five_bars_drawing --event-handlers console_direct+
colcon test-result --verbose
```
