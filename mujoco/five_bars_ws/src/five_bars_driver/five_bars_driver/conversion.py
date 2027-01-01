"""Conversion angle <-> position moteur et garde-fous de sécurité.

Ce module n'importe rien de ROS : il se teste avec pytest sur n'importe quelle
machine, sans matériel.

Repères utilisés
----------------
* q : angle de l'articulation du mécanisme, en radians, dans le repère du
  modèle (q = 0 quand le bras est aligné sur l'axe x).
* ticks : position du servo AX-12A, entier de 0 à 1023 sur une plage de 300°
  (512 correspond donc à 150°).
"""

import math
from dataclasses import dataclass
from typing import List, Sequence, Tuple

TICKS_MAX = 1023
ANGLE_RANGE_RAD = math.radians(300.0)
RAD_PER_TICK = ANGLE_RANGE_RAD / TICKS_MAX


def clamp(value: float, low: float, high: float) -> float:
    """Borne ``value`` à l'intervalle [low, high]."""
    return max(low, min(high, value))


def _raw_ticks(q: float, offset_ticks: int, direction: int) -> int:
    """Conversion sans contrôle de plage (usage interne)."""
    return int(round(offset_ticks + direction * q / RAD_PER_TICK))


def angle_to_ticks(q: float, offset_ticks: int, direction: int = 1) -> int:
    """Convertit un angle (rad) en position moteur (0..1023).

    ``offset_ticks`` est la position du moteur quand q = 0 (calibration).
    ``direction`` vaut +1, ou -1 si le moteur est monté en sens inverse.

    Lève ``ValueError`` si q n'est pas un nombre fini ou si le résultat sort
    de la plage du servo : on refuse plutôt que d'envoyer une consigne absurde.
    """
    if not math.isfinite(q):
        raise ValueError(f"angle non fini : {q}")
    ticks = _raw_ticks(q, offset_ticks, direction)
    if not 0 <= ticks <= TICKS_MAX:
        raise ValueError(f"position moteur hors plage (0..{TICKS_MAX}) : {ticks}")
    return ticks


def ticks_to_angle(ticks: int, offset_ticks: int, direction: int = 1) -> float:
    """Convertit une position moteur mesurée en angle (rad) du mécanisme."""
    return direction * (ticks - offset_ticks) * RAD_PER_TICK


def offset_from_reference(ticks_ref: int, q_ref: float, direction: int = 1) -> int:
    """Offset de calibration à partir d'une pose de référence connue.

    On place le mécanisme dans une pose dont on connaît l'angle ``q_ref`` (par
    exemple calculée avec le modèle inverse pour un point marqué sur la
    maquette), on lit la position ``ticks_ref`` du moteur, et on en déduit la
    position du moteur pour q = 0.
    """
    return int(round(ticks_ref - direction * q_ref / RAD_PER_TICK))


@dataclass(frozen=True)
class JointConfig:
    """Paramètres d'une articulation motorisée."""

    name: str
    dxl_id: int
    offset_ticks: int
    direction: int
    q_min: float
    q_max: float

    def __post_init__(self):
        if self.direction not in (1, -1):
            raise ValueError(f"{self.name} : direction doit valoir 1 ou -1")
        if not self.q_min < self.q_max:
            raise ValueError(f"{self.name} : q_min doit être inférieur à q_max")
        # L'offset (position du moteur pour q = 0) peut sortir de 0..1023 : q = 0
        # n'est pas forcément une pose atteignable. Ce qui compte, c'est que toute
        # la plage [q_min, q_max] tienne dans la plage du servo.
        ticks_limits(self)  # lève ValueError si les limites sortent de la plage


def ticks_limits(cfg: JointConfig) -> Tuple[int, int]:
    """Limites (basse, haute) en ticks correspondant à [q_min, q_max].

    Sert à programmer les registres CW/CCW Angle Limit du servo. Lève
    ``ValueError`` si ces limites sortent de 0..1023 ou se confondent.
    """
    a = _raw_ticks(cfg.q_min, cfg.offset_ticks, cfg.direction)
    b = _raw_ticks(cfg.q_max, cfg.offset_ticks, cfg.direction)
    low, high = sorted((a, b))
    if low < 0 or high > TICKS_MAX:
        raise ValueError(
            f"{cfg.name} : limites ({low}, {high}) hors plage 0..{TICKS_MAX}"
        )
    if high <= low:
        raise ValueError(f"{cfg.name} : limites moteur confondues")
    return low, high


def safe_goal_ticks(q: float, cfg: JointConfig) -> Tuple[int, float, bool]:
    """Consigne sûre pour une articulation.

    Retourne ``(ticks, q_appliqué, a_été_coupée)`` : l'angle est d'abord borné
    à [q_min, q_max], puis converti.
    """
    if not math.isfinite(q):
        raise ValueError(f"{cfg.name} : angle non fini ({q})")
    q_applied = clamp(q, cfg.q_min, cfg.q_max)
    ticks = angle_to_ticks(q_applied, cfg.offset_ticks, cfg.direction)
    return ticks, q_applied, q_applied != q


def validate_command(values: Sequence[float], n_joints: int) -> List[float]:
    """Vérifie une consigne ``[q1, q4]`` reçue sur le topic de commande.

    Le message ne porte pas de noms : l'ordre est celui des articulations du
    fichier de paramètres. On refuse tout message dont la taille est mauvaise
    plutôt que de deviner.
    """
    if len(values) != n_joints:
        raise ValueError(f"{len(values)} angle(s) reçu(s), {n_joints} attendu(s)")
    return [float(v) for v in values]
