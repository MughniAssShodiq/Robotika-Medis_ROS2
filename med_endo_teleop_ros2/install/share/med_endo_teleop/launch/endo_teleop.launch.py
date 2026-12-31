"""Launch file untuk menjalankan Simulator Turtlesim & Endo Actuator Node.

Catatan:
Node publisher `surgeon_console` dijalankan di terminal terpisah agar dapat
membaca input keyboard secara interaktif (membutuhkan TTY aktif).
"""

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Bangun LaunchDescription untuk output simulator dan subscriber node."""
    turtlesim_node = Node(
        package='turtlesim',
        executable='turtlesim_node',
        name='turtlesim',
        output='screen',
        parameters=[
            {
                # Warna latar belakang biru-slate medis yang nyaman di mata
                'background_r': 18,
                'background_g': 38,
                'background_b': 58,
            }
        ],
    )

    endo_actuator_node = Node(
        package='med_endo_teleop',
        executable='endo_actuator',
        name='endo_actuator_node',
        output='screen',
    )

    return LaunchDescription([
        turtlesim_node,
        endo_actuator_node,
    ])
