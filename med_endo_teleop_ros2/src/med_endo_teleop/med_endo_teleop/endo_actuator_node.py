"""Node Subscriber & Safety Controller ROS 2: Endoscopy Actuator & Monitor.

Node ini menerima perintah dari `/endo_teleop/command` (Publisher: surgeon_console_node),
memantau posisi real-time endoskopi dari `/turtle1/pose`, menerapkan pengaman
Virtual Fixture (Active Constraints), mengirimkan perintah gerak ke output
device `turtlesim` (`/turtle1/cmd_vel`), serta menampilkan Dashboard Telemetri
Medis secara real-time di layar terminal.
"""

import math
import os

from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import Empty
try:
    # ROS 2 Kilted / Lyrical memisahkan interface ke paket turtlesim_msgs
    from turtlesim_msgs.msg import Pose
    from turtlesim_msgs.srv import SetPen, TeleportAbsolute
except ImportError:
    # Fallback untuk ROS 2 Humble / Jazzy
    from turtlesim.msg import Pose
    from turtlesim.srv import SetPen, TeleportAbsolute

from med_endo_teleop.safety_controller import (
    SAFE_MAX,
    SAFE_MIN,
    SURGICAL_MODES,
    SafetyEvaluation,
    TeleopCommand,
    evaluate_virtual_fixture,
)


class EndoActuatorNode(Node):
    """Node Subscriber yang mengendalikan aktuator Turtlesim dan Layar Monitor."""

    def __init__(self) -> None:
        super().__init__('endo_actuator_node')

        # Subscriber 1: Menerima perintah dari Surgeon Console (Publisher)
        self.cmd_sub = self.create_subscription(
            String,
            '/endo_teleop/command',
            self._on_teleop_command,
            10,
        )

        # Subscriber 2: Umpan balik posisi ujung endoskopi dari Turtlesim
        self.pose_sub = self.create_subscription(
            Pose,
            '/turtle1/pose',
            self._on_pose_update,
            10,
        )

        # Publisher Output ke aktuator simulasi Turtlesim
        self.vel_pub = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)

        # Service clients untuk utilitas Turtlesim (warna lintasan, clear, reset)
        self.pen_client = self.create_client(SetPen, '/turtle1/set_pen')
        self.clear_client = self.create_client(Empty, '/clear')
        self.teleport_client = self.create_client(
            TeleportAbsolute, '/turtle1/teleport_absolute'
        )

        # State endoskopi saat ini
        self.pose_x = 5.544445
        self.pose_y = 5.544445
        self.pose_theta = 0.0
        self.last_cmd = TeleopCommand()
        self.last_eval = SafetyEvaluation(
            safe_linear_x=0.0,
            safe_angular_z=0.0,
            status='SAFE',
            message='Menunggu perintah dari /surgeon_console_node...',
            distance_to_wall=4.0,
        )
        self.last_pen_color = None
        self.command_count = 0

        # Timer untuk refresh dashboard layar monitor medis (5 Hz)
        self.display_timer = self.create_timer(0.2, self._render_screen_monitor)
        self.get_logger().info(
            'Endo Actuator Node aktif. Mendengarkan /endo_teleop/command -> /turtle1/cmd_vel'
        )

    def _on_pose_update(self, msg: Pose) -> None:
        self.pose_x = msg.x
        self.pose_y = msg.y
        self.pose_theta = msg.theta

    def _on_teleop_command(self, msg: String) -> None:
        try:
            cmd = TeleopCommand.from_json(msg.data)
        except Exception as exc:
            self.get_logger().error(f'Gagal mem-parsing perintah JSON: {exc}')
            return

        self.last_cmd = cmd
        self.command_count += 1

        # Tangani aksi utilitas terlebih dahulu
        if cmd.action == 'CLEAR_TRAIL':
            self._call_clear_service()
            return
        if cmd.action == 'RESET_POSE':
            self._call_reset_pose_service()
            return

        # Evaluasi keamanan Virtual Fixture (Active Constraints)
        evaluation = evaluate_virtual_fixture(
            cmd=cmd,
            pose_x=self.pose_x,
            pose_y=self.pose_y,
            pose_theta=self.pose_theta,
        )
        self.last_eval = evaluation

        # Update warna jejak endoskopi sesuai status keamanan & mode
        self._update_pen_visual(cmd.mode, evaluation.status)

        # Kirim perintah kecepatan ke Turtlesim
        twist = Twist()
        twist.linear.x = float(evaluation.safe_linear_x)
        twist.angular.z = float(evaluation.safe_angular_z)
        self.vel_pub.publish(twist)

    def _update_pen_visual(self, mode: str, status: str) -> None:
        if status in ('ESTOP_ACTIVE', 'BOUNDARY_CLAMPED'):
            rgb = (231, 76, 60)  # Merah bahaya
            width = 4
        elif status == 'WARNING':
            rgb = (241, 196, 15)  # Kuning peringatan
            width = 3
        else:
            cfg = SURGICAL_MODES.get(mode, SURGICAL_MODES['STANDARD'])
            rgb = cfg['pen_rgb']
            width = int(cfg['pen_width'])

        if self.last_pen_color == (rgb, width):
            return
        self.last_pen_color = (rgb, width)

        if self.pen_client.service_is_ready():
            req = SetPen.Request()
            req.r, req.g, req.b = int(rgb[0]), int(rgb[1]), int(rgb[2])
            req.width = width
            req.off = 0
            self.pen_client.call_async(req)

    def _call_clear_service(self) -> None:
        if self.clear_client.service_is_ready():
            self.clear_client.call_async(Empty.Request())

    def _call_reset_pose_service(self) -> None:
        if self.teleport_client.service_is_ready():
            req = TeleportAbsolute.Request()
            req.x = 5.544445
            req.y = 5.544445
            req.theta = 0.0
            self.teleport_client.call_async(req)

    def _render_screen_monitor(self) -> None:
        """Render tampilan Layar Monitor Telemetri Bedah di terminal."""
        os.system('cls' if os.name == 'nt' else 'clear')
        deg = math.degrees(self.pose_theta)
        status = self.last_eval.status

        if status == 'SAFE':
            status_bar = '[  OK  ] ZONA OPERASI AMAN'
        elif status == 'WARNING':
            status_bar = '[ WARN ] MENDEKATI DINDING ORGAN (REDAMAN 50%)'
        elif status == 'BOUNDARY_CLAMPED':
            status_bar = '[ STOP ] VIRTUAL FIXTURE AKTIF - DINDING ORGAN!'
        else:
            status_bar = '[ESTOP ] EMERGENCY STOP AKTIF - AKTUATOR TERKUNCI'

        print('======================================================================')
        print('   MEDICAL ENDOSCOPY TELEMETRY MONITOR - ROS 2 (Output Layar)')
        print('   Node Subscriber : /endo_actuator_node')
        print('   Input Topik     : /endo_teleop/command  &  /turtle1/pose')
        print('   Output Aktuator : /turtle1/cmd_vel (Turtlesim Endoscope Sim)')
        print('======================================================================')
        print(f'  STATUS KESELAMATAN : {status_bar}')
        print(f'  Detail Pesan       : {self.last_eval.message}')
        print('----------------------------------------------------------------------')
        print(f'  Posisi Ujung (X,Y) : X = {self.pose_x:6.2f}  |  Y = {self.pose_y:6.2f}')
        print(f'  Orientasi (Theta)  : {self.pose_theta:6.2f} rad ({deg:6.1f} deg)')
        print(f'  Batas Rongga Aman  : [{SAFE_MIN:.1f}, {SAFE_MAX:.1f}] pada sumbu X & Y')
        print(f'  Jarak ke Dinding   : {self.last_eval.distance_to_wall:6.2f} unit')
        print('----------------------------------------------------------------------')
        print(f'  Mode Bedah Aktif   : {self.last_cmd.mode}')
        print(f'  Vel Output Linier  : {self.last_eval.safe_linear_x:6.2f} unit/s')
        print(f'  Vel Output Angular : {self.last_eval.safe_angular_z:6.2f} rad/s')
        print(f'  Total Perintah     : {self.command_count} paket (Seq #{self.last_cmd.seq})')
        print('======================================================================')
        print('  Tekan Ctrl+C di terminal ini untuk menghentikan Monitor & Actuator.')


def main(args=None) -> None:
    rclpy.init(args=args)
    node = EndoActuatorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
