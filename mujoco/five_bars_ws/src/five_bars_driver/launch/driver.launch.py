"""Lance le nœud de pilotage des moteurs.

Par défaut le nœud est en SIMULATION. Pour piloter les vrais moteurs :
    ros2 launch five_bars_driver driver.launch.py use_fake:=false
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    config = os.path.join(
        get_package_share_directory('five_bars_driver'), 'config', 'motors.yaml'
    )
    use_fake = LaunchConfiguration('use_fake')
    return LaunchDescription([
        DeclareLaunchArgument(
            'use_fake',
            default_value='true',
            description='true : simulation sans moteur, false : matériel réel',
        ),
        Node(
            package='five_bars_driver',
            executable='motor_node',
            name='five_bars_motor_node',
            output='screen',
            parameters=[config, {'use_fake': ParameterValue(use_fake, value_type=bool)}],
        ),
    ])
