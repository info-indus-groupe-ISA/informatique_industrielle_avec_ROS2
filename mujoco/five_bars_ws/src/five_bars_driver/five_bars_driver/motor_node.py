"""Nœud ROS2 : consignes d'angles -> moteurs, positions mesurées -> state_updater.

    draw (five_bars_drawing) --[command_topic : Float64MultiArray [q1, q4]]--> motor_node --> AX-12A
    state_updater <--[state_topic : JointState joint_q1, joint_q4]----------- motor_node <-- AX-12A

state_updater (five_bars_mujoco) reconstruit l'état complet du mécanisme, le publie
sur /joint_states et publie la position du stylo. Ce nœud ne publie donc PAS sur
/joint_states : il publie seulement les deux angles moteurs, et state_updater doit
être lancé avec input_topic = state_topic.

Les angles q1 et q4 sont absolus (par rapport à l'axe x0) dans le repère R0 du
cours, en radians : ce sont ceux de five_bars_kinematics.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64MultiArray

from .conversion import (
    JointConfig,
    safe_goal_ticks,
    ticks_limits,
    ticks_to_angle,
    validate_command,
)
from .dxl_driver import DynamixelDriver, FakeDriver


class MotorNode(Node):
    def __init__(self):
        super().__init__('five_bars_motor_node')

        # Valeurs par défaut prudentes ; les vraies valeurs sont dans motors.yaml.
        self.declare_parameter('use_fake', True)
        self.declare_parameter('port', '/dev/ttyUSB0')
        self.declare_parameter('baudrate', 1000000)
        self.declare_parameter('ids', [1, 2])
        self.declare_parameter('joint_names', ['joint_q1', 'joint_q4'])
        self.declare_parameter('offsets_ticks', [512, 512])
        self.declare_parameter('directions', [1, 1])
        self.declare_parameter('q_min', [-0.5, -0.5])
        self.declare_parameter('q_max', [0.5, 0.5])
        self.declare_parameter('moving_speed', 100)
        self.declare_parameter('publish_rate', 50.0)
        self.declare_parameter('command_timeout', 1.0)
        self.declare_parameter('disable_torque_on_exit', True)
        self.declare_parameter('command_topic', '/five_bars/joint_commands')
        self.declare_parameter('state_topic', '/five_bars/actuated_joint_states')

        p = self.get_parameter
        self.joint_names = list(p('joint_names').value)
        self.ids = [int(i) for i in p('ids').value]
        self.speed = int(p('moving_speed').value)
        self.command_timeout = float(p('command_timeout').value)
        self.disable_on_exit = bool(p('disable_torque_on_exit').value)
        use_fake = bool(p('use_fake').value)

        sizes = {
            len(self.joint_names), len(self.ids),
            len(p('offsets_ticks').value), len(p('directions').value),
            len(p('q_min').value), len(p('q_max').value),
        }
        if len(sizes) != 1:
            raise ValueError(
                'joint_names, ids, offsets_ticks, directions, q_min et q_max '
                'doivent avoir la même longueur'
            )
        if not 1 <= self.speed <= 1023:
            raise ValueError(
                'moving_speed doit être compris entre 1 et 1023 '
                '(0 = vitesse maximale, interdit ici)'
            )

        self.cfgs = [
            JointConfig(
                name=name,
                dxl_id=int(dxl_id),
                offset_ticks=int(offset),
                direction=int(direction),
                q_min=float(q_min),
                q_max=float(q_max),
            )
            for name, dxl_id, offset, direction, q_min, q_max in zip(
                self.joint_names, self.ids,
                p('offsets_ticks').value, p('directions').value,
                p('q_min').value, p('q_max').value,
            )
        ]

        self.driver = None
        self._start_hardware(use_fake)

        self.last_command_time = None
        self._stale_warned = False
        self.state_pub = self.create_publisher(
            JointState, p('state_topic').value, 10
        )
        self.create_subscription(
            Float64MultiArray, p('command_topic').value, self.on_command, 10
        )
        self.create_timer(1.0 / float(p('publish_rate').value), self.publish_state)
        self.get_logger().info(
            f"Prêt ({'SIMULATION' if use_fake else 'MATÉRIEL RÉEL'}) : "
            f"écoute {p('command_topic').value} [{', '.join(self.joint_names)}], "
            f"publie {p('state_topic').value}"
        )

    def _start_hardware(self, use_fake: bool) -> None:
        p = self.get_parameter
        if use_fake:
            self.driver = FakeDriver()
        else:
            self.driver = DynamixelDriver(p('port').value, int(p('baudrate').value))
        self.driver.open()

        # 1. Limites d'angle écrites dans les servos : dernière protection si le
        #    code a un défaut.
        self.driver.set_angle_limits({c.dxl_id: ticks_limits(c) for c in self.cfgs})

        # 2. Le servo garde en mémoire son ancienne cible : on la remplace par la
        #    position actuelle AVANT d'activer le couple, sinon il pourrait
        #    sauter brutalement vers une vieille consigne.
        present = self.driver.read_positions(self.ids)
        if any(v is None for v in present.values()):
            raise RuntimeError(
                'lecture impossible au démarrage : vérifier port, IDs, '
                'alimentation des moteurs'
            )
        self.driver.write_goals(present, self.speed)
        self.driver.enable_torque(self.ids, True)

    def on_command(self, msg: Float64MultiArray) -> None:
        try:
            angles = validate_command(msg.data, len(self.cfgs))
            goals = {}
            for cfg, q in zip(self.cfgs, angles):
                ticks, q_applied, clamped = safe_goal_ticks(q, cfg)
                if clamped:
                    self.get_logger().warn(
                        f'{cfg.name} : consigne {q:.3f} rad coupée à {q_applied:.3f} rad',
                        throttle_duration_sec=1.0,
                    )
                goals[cfg.dxl_id] = ticks
        except ValueError as exc:
            self.get_logger().error(
                f'Consigne rejetée : {exc}', throttle_duration_sec=1.0
            )
            return
        try:
            self.driver.write_goals(goals, self.speed)
        except RuntimeError as exc:
            self.get_logger().error(
                f'Envoi aux moteurs impossible : {exc}', throttle_duration_sec=1.0
            )
            return
        self.last_command_time = self.get_clock().now()
        self._stale_warned = False

    def publish_state(self) -> None:
        if self.last_command_time is not None and not self._stale_warned:
            age = (self.get_clock().now() - self.last_command_time).nanoseconds * 1e-9
            if age > self.command_timeout:
                self._stale_warned = True
                self.get_logger().info(
                    f'Aucune consigne depuis {age:.1f} s : les moteurs restent '
                    'à leur dernière position'
                )
        positions = self.driver.read_positions(self.ids)
        if any(v is None for v in positions.values()):
            self.get_logger().warn(
                'Lecture des moteurs impossible', throttle_duration_sec=2.0
            )
            return
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = list(self.joint_names)
        msg.position = [
            ticks_to_angle(positions[c.dxl_id], c.offset_ticks, c.direction)
            for c in self.cfgs
        ]
        self.state_pub.publish(msg)

    def shutdown_hardware(self) -> None:
        driver = getattr(self, 'driver', None)
        if driver is None:
            return
        try:
            if self.disable_on_exit:
                driver.enable_torque(self.ids, False)
        except Exception as exc:  # on ferme le port quoi qu'il arrive
            self.get_logger().error(f'Coupure du couple impossible : {exc}')
        finally:
            driver.close()


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = MotorNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.shutdown_hardware()
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
