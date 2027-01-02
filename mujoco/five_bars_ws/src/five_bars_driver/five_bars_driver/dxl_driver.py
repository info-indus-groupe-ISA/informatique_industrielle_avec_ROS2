"""Pilotes du bus Dynamixel : un vrai (AX-12A, protocole 1.0) et un simulé.

Les deux classes ont la même interface (``BaseDriver``) : le nœud ROS2 ne sait
pas lequel il utilise, ce qui permet de tout tester sans moteur.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Sequence, Tuple

# Adresses de la table de contrôle de l'AX-12A (à recouper avec la fiche ROBOTIS).
ADDR_CW_ANGLE_LIMIT = 6
ADDR_CCW_ANGLE_LIMIT = 8
ADDR_TORQUE_ENABLE = 24
ADDR_GOAL_POSITION = 30  # suivi de Moving Speed à l'adresse 32
ADDR_PRESENT_POSITION = 36


class BaseDriver(ABC):
    """Interface commune aux pilotes."""

    @abstractmethod
    def open(self) -> None:
        """Ouvre la liaison avec les moteurs."""

    @abstractmethod
    def set_angle_limits(self, limits: Dict[int, Tuple[int, int]]) -> None:
        """Programme les limites d'angle (ticks) dans chaque servo."""

    @abstractmethod
    def enable_torque(self, ids: Sequence[int], enable: bool) -> None:
        """Active ou coupe le couple des moteurs."""

    @abstractmethod
    def write_goals(self, goals: Dict[int, int], speed: int) -> None:
        """Envoie les positions cibles (ticks) et la vitesse à tous les moteurs."""

    @abstractmethod
    def read_positions(self, ids: Sequence[int]) -> Dict[int, Optional[int]]:
        """Lit les positions présentes (ticks) ; ``None`` si une lecture échoue."""

    @abstractmethod
    def close(self) -> None:
        """Ferme la liaison."""


class FakeDriver(BaseDriver):
    """Pilote simulé : les moteurs atteignent leur cible instantanément.

    Un moteur sans couple ne bouge pas, comme un vrai servo.
    """

    def __init__(self, initial_ticks: int = 512):
        self.initial_ticks = initial_ticks
        self.positions: Dict[int, int] = {}
        self.torque: Dict[int, bool] = {}
        self.limits: Dict[int, Tuple[int, int]] = {}
        self.last_speed: Optional[int] = None
        self.fail_reads = False  # mettre à True pour simuler une panne de bus
        self.is_open = False

    def open(self) -> None:
        self.is_open = True

    def _pos(self, dxl_id: int) -> int:
        return self.positions.setdefault(dxl_id, self.initial_ticks)

    def set_angle_limits(self, limits: Dict[int, Tuple[int, int]]) -> None:
        self.limits.update(limits)

    def enable_torque(self, ids: Sequence[int], enable: bool) -> None:
        for dxl_id in ids:
            self.torque[dxl_id] = enable

    def write_goals(self, goals: Dict[int, int], speed: int) -> None:
        self.last_speed = speed
        for dxl_id, ticks in goals.items():
            low, high = self.limits.get(dxl_id, (0, 1023))
            if self.torque.get(dxl_id, False):
                # Comme le servo réel : la butée matérielle bloque la cible.
                self.positions[dxl_id] = max(low, min(high, ticks))

    def read_positions(self, ids: Sequence[int]) -> Dict[int, Optional[int]]:
        if self.fail_reads:
            return {dxl_id: None for dxl_id in ids}
        return {dxl_id: self._pos(dxl_id) for dxl_id in ids}

    def close(self) -> None:
        self.is_open = False


class DynamixelDriver(BaseDriver):
    """Pilote réel : Dynamixel SDK, protocole 1.0 (AX-12A)."""

    def __init__(self, port: str, baudrate: int = 1_000_000):
        # Import ici pour que les tests tournent sans le SDK installé.
        from dynamixel_sdk import GroupSyncWrite, PacketHandler, PortHandler

        self._port_name = port
        self._baudrate = baudrate
        self._port = PortHandler(port)
        self._packet = PacketHandler(1.0)
        self._sync_cls = GroupSyncWrite

    def _check(self, comm_result: int, error: int, action: str) -> None:
        if comm_result != 0:
            raise RuntimeError(
                f"{action} : {self._packet.getTxRxResult(comm_result)}"
            )
        if error != 0:
            raise RuntimeError(f"{action} : {self._packet.getRxPacketError(error)}")

    def open(self) -> None:
        if not self._port.openPort():
            raise RuntimeError(f"impossible d'ouvrir le port {self._port_name}")
        if not self._port.setBaudRate(self._baudrate):
            raise RuntimeError(f"baudrate {self._baudrate} refusé")

    def set_angle_limits(self, limits: Dict[int, Tuple[int, int]]) -> None:
        for dxl_id, (low, high) in limits.items():
            if not 0 <= low < high <= 1023:
                # low = high = 0 mettrait l'AX-12A en mode roue libre : on refuse.
                raise ValueError(f"limites invalides pour l'ID {dxl_id} : {low}, {high}")
            for addr, value in (
                (ADDR_CW_ANGLE_LIMIT, low),
                (ADDR_CCW_ANGLE_LIMIT, high),
            ):
                res, err = self._packet.write2ByteTxRx(self._port, dxl_id, addr, value)
                self._check(res, err, f"limite d'angle ID {dxl_id}")

    def enable_torque(self, ids: Sequence[int], enable: bool) -> None:
        for dxl_id in ids:
            res, err = self._packet.write1ByteTxRx(
                self._port, dxl_id, ADDR_TORQUE_ENABLE, 1 if enable else 0
            )
            self._check(res, err, f"couple ID {dxl_id}")

    def write_goals(self, goals: Dict[int, int], speed: int) -> None:
        # Position (2 octets) puis vitesse (2 octets), envoyées dans un seul
        # paquet pour que les deux moteurs démarrent en même temps.
        sync = self._sync_cls(self._port, self._packet, ADDR_GOAL_POSITION, 4)
        try:
            for dxl_id, ticks in goals.items():
                data = [ticks & 0xFF, (ticks >> 8) & 0xFF, speed & 0xFF, (speed >> 8) & 0xFF]
                if not sync.addParam(dxl_id, data):
                    raise RuntimeError(f"ajout de l'ID {dxl_id} impossible")
            res = sync.txPacket()
            if res != 0:
                raise RuntimeError(f"envoi des consignes : {self._packet.getTxRxResult(res)}")
        finally:
            sync.clearParam()

    def read_positions(self, ids: Sequence[int]) -> Dict[int, Optional[int]]:
        # Le protocole 1.0 n'a pas de lecture groupée : une lecture par moteur.
        result: Dict[int, Optional[int]] = {}
        for dxl_id in ids:
            value, res, err = self._packet.read2ByteTxRx(
                self._port, dxl_id, ADDR_PRESENT_POSITION
            )
            result[dxl_id] = value if (res == 0 and err == 0) else None
        return result

    def close(self) -> None:
        self._port.closePort()
