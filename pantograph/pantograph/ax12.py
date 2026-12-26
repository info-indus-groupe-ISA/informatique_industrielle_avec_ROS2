"""Communication avec les servomoteurs Dynamixel AX-12A (protocole 1.0).

Positions moteur : 0 à 1023 pour 0° à 300° (environ 0,29° par unité).
"""
import time

# Adresses de la table de contrôle de l'AX-12A
CW_ANGLE_LIMIT = 6        # limites d'angle : si les deux valent 0, le moteur est en mode roue
CCW_ANGLE_LIMIT = 8
TORQUE_ENABLE = 24
GOAL_POSITION = 30
MOVING_SPEED = 32
TORQUE_LIMIT = 34         # couple maximal autorisé (0..1023), remis à sa valeur d'usine à la mise sous tension
PRESENT_POSITION = 36
MOVING = 46
STATUS_RETURN_LEVEL = 16  # 1 : le moteur ne répond qu'aux lectures ; 2 : il répond à tout


class AX12Bus:
    """Bus réel : la carte d'interface Dynamixel branchée au Raspberry Pi."""

    def __init__(self, port, baudrate):
        # Importé ici pour que le mode --simu marche sans le SDK installé
        from dynamixel_sdk import PacketHandler, PortHandler

        self.port = PortHandler(port)
        self.packet = PacketHandler(1.0)
        try:
            opened = self.port.openPort()
        except Exception as e:
            opened, reason = False, e
        else:
            reason = "refusé"
        if not opened:
            raise RuntimeError(f"Impossible d'ouvrir {port} ({reason}) : carte branchée ? "
                               "bon nom de port ? groupe dialout ?")
        if not self.port.setBaudRate(baudrate):
            raise RuntimeError(f"Vitesse {baudrate} refusée par le port")
        self.answers_writes = {}  # pour chaque moteur : répond-il aux écritures ?

    def _check(self, result, error, action):
        from dynamixel_sdk import COMM_SUCCESS

        if result != COMM_SUCCESS:
            raise RuntimeError(f"{action} : {self.packet.getTxRxResult(result)}")
        if error:
            raise RuntimeError(f"{action} : {self.packet.getRxPacketError(error)}")

    def ping(self, dxl_id):
        from dynamixel_sdk import COMM_SUCCESS

        _, result, _ = self.packet.ping(self.port, dxl_id)
        return result == COMM_SUCCESS

    def _write(self, dxl_id, address, value, size, action):
        """Écrit 1 ou 2 octets. N'attend une réponse que si le moteur est réglé pour en envoyer."""
        if dxl_id not in self.answers_writes:
            level, result, error = self.packet.read1ByteTxRx(self.port, dxl_id, STATUS_RETURN_LEVEL)
            self._check(result, error, f"Lecture du moteur {dxl_id}")
            self.answers_writes[dxl_id] = level >= 2
        if self.answers_writes[dxl_id]:
            write = self.packet.write1ByteTxRx if size == 1 else self.packet.write2ByteTxRx
            self._check(*write(self.port, dxl_id, address, value), action)
        else:
            write = self.packet.write1ByteTxOnly if size == 1 else self.packet.write2ByteTxOnly
            self._check(write(self.port, dxl_id, address, value), 0, action)

    def torque(self, dxl_id, on):
        self._write(dxl_id, TORQUE_ENABLE, int(on), 1, f"Couple du moteur {dxl_id}")

    def set_speed(self, dxl_id, speed):
        """Vitesse de 1 (très lent) à 1023. 0 voudrait dire « vitesse maximale » : interdit ici."""
        if not 1 <= speed <= 1023:
            raise ValueError("La vitesse doit être entre 1 et 1023")
        self._write(dxl_id, MOVING_SPEED, speed, 2, f"Vitesse du moteur {dxl_id}")

    def _read2(self, dxl_id, address):
        value, result, error = self.packet.read2ByteTxRx(self.port, dxl_id, address)
        self._check(result, error, f"Lecture du moteur {dxl_id}")
        return value

    def read_position(self, dxl_id):
        return self._read2(dxl_id, PRESENT_POSITION)

    def read_speed(self, dxl_id):
        """Vitesse de consigne enregistrée dans le moteur (pour vérifier qu'une écriture est passée)."""
        return self._read2(dxl_id, MOVING_SPEED)

    def read_goal(self, dxl_id):
        return self._read2(dxl_id, GOAL_POSITION)

    def read_angle_limits(self, dxl_id):
        return self._read2(dxl_id, CW_ANGLE_LIMIT), self._read2(dxl_id, CCW_ANGLE_LIMIT)

    def set_torque_limit(self, dxl_id, value):
        """Couple maximal de 1 à 1023 (1023 = couple de blocage). Réglage perdu à la mise hors tension."""
        if not 1 <= value <= 1023:
            raise ValueError("Le couple maximal doit être entre 1 et 1023")
        self._write(dxl_id, TORQUE_LIMIT, value, 2, f"Couple maximal du moteur {dxl_id}")

    def write_position(self, dxl_id, pos):
        if not 0 <= pos <= 1023:
            raise ValueError(f"Position {pos} hors de 0..1023")
        self._write(dxl_id, GOAL_POSITION, pos, 2, f"Consigne du moteur {dxl_id}")

    def is_moving(self, dxl_id):
        moving, result, error = self.packet.read1ByteTxRx(self.port, dxl_id, MOVING)
        self._check(result, error, f"État du moteur {dxl_id}")
        return bool(moving)

    def close(self):
        self.port.closePort()


class FakeBus:
    """Faux bus pour tester sans la maquette.

    Il imite ce qui compte pour la sécurité : un moteur ne bouge que si son couple est activé,
    et il part alors vers la consigne enregistrée, même si elle est ancienne.
      start  : position de départ (un nombre pour tous les moteurs, ou un dict par ID)
      goal   : consigne déjà enregistrée dans les moteurs (par défaut la position de départ)
      perdus : registres dont les écritures se perdent, parmi "vitesse", "consigne", "couple"
      bloque : {ID: position maximale} pour simuler un bras bloqué
    """

    def __init__(self, ids, start=512, goal=None, perdus=(), bloque=None, limites=(0, 1023)):
        self.ids = list(ids)
        self.pos = dict(start) if isinstance(start, dict) else {i: start for i in self.ids}
        if goal is None:
            self.goal = dict(self.pos)
        else:
            self.goal = dict(goal) if isinstance(goal, dict) else {i: goal for i in self.ids}
        self.speed = {i: 0 for i in self.ids}           # 0 : vitesse maximale, comme à la mise sous tension
        self.torque_on = {i: False for i in self.ids}
        self.torque_max = {i: 1023 for i in self.ids}
        self.limites = {i: limites for i in self.ids}
        self.perdus = set(perdus)
        self.bloque = bloque or {}
        self.log = []                                    # (action, id, valeur), dans l'ordre

    def _bouger(self, dxl_id):
        if self.torque_on[dxl_id]:
            self.pos[dxl_id] = min(self.goal[dxl_id], self.bloque.get(dxl_id, 1023))

    def ping(self, dxl_id):
        return dxl_id in self.pos

    def torque(self, dxl_id, on):
        self.log.append(("couple", dxl_id, bool(on)))
        if "couple" not in self.perdus:
            self.torque_on[dxl_id] = bool(on)
            self._bouger(dxl_id)

    def set_speed(self, dxl_id, speed):
        if not 1 <= speed <= 1023:
            raise ValueError("La vitesse doit être entre 1 et 1023")
        self.log.append(("vitesse", dxl_id, speed))
        if "vitesse" not in self.perdus:
            self.speed[dxl_id] = speed

    def set_torque_limit(self, dxl_id, value):
        if not 1 <= value <= 1023:
            raise ValueError("Le couple maximal doit être entre 1 et 1023")
        self.log.append(("couple_max", dxl_id, value))
        self.torque_max[dxl_id] = value

    def read_position(self, dxl_id):
        return self.pos[dxl_id]

    def read_speed(self, dxl_id):
        return self.speed[dxl_id]

    def read_goal(self, dxl_id):
        return self.goal[dxl_id]

    def read_angle_limits(self, dxl_id):
        return self.limites[dxl_id]

    def write_position(self, dxl_id, pos):
        if not 0 <= pos <= 1023:
            raise ValueError(f"Position {pos} hors de 0..1023")
        self.log.append(("consigne", dxl_id, pos))
        if "consigne" not in self.perdus:
            self.goal[dxl_id] = pos
            self._bouger(dxl_id)

    def is_moving(self, dxl_id):
        return False

    def close(self):
        pass


def wait_until_stopped(bus, ids, timeout=5.0):
    """Attend que tous les moteurs aient atteint leur consigne."""
    start = time.time()
    time.sleep(0.02)
    while any(bus.is_moving(i) for i in ids):
        if time.time() - start > timeout:
            raise TimeoutError("Les moteurs n'atteignent pas la consigne : bras bloqué ?")
        time.sleep(0.01)
