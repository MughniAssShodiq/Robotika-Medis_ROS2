"""Node Publisher ROS 2: Surgeon Console (Input Keyboard).

Node ini membaca perintah keyboard secara real-time dari operator/dokter bedah
dan mempublikasikannya ke topik `/endo_teleop/command` dalam format JSON.
"""

import os
import sys

if os.name == 'nt':
    import msvcrt
else:
    import select
    import termios
    import tty

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from med_endo_teleop.safety_controller import (
    SURGICAL_MODES,
    TeleopCommand,
    key_to_base_velocity,
)


BANNER = """
======================================================================
   SURGEON TELEOPERATION CONSOLE - ROS 2 (med_endo_teleop)
   Node Publisher : /surgeon_console_node
   Topik Publish  : /endo_teleop/command (std_msgs/String)
======================================================================
  KONTROL GERAK ENDOSKOPI:
    [W] Maju (Advance)     [S] Mundur (Retract)
    [A] Putar Kiri (CCW)   [D] Putar Kanan (CW)
    [Q] Kurva Maju Kiri    [E] Kurva Maju Kanan

  MODE PRESISI BEDAH:
    [1] Micro-Precision (0.4x) - Jahit/biopsi presisi tinggi
    [2] Standard (1.0x)        - Navigasi rongga normal
    [3] Rapid Reposition (1.8x)- Reposisi cepat

  KONTROL KESELAMATAN & UTILITAS:
    [SPACE] Toggle EMERGENCY STOP (E-Stop)
    [R]     Reset posisi endoskopi ke pusat rongga
    [K]     Hapus jejak lintasan (Clear Trail)
    [X]     Keluar dari konsol
======================================================================
"""


class SurgeonConsoleNode(Node):
    """Node Publisher yang membaca input keyboard untuk teleoperasi bedah."""

    def __init__(self) -> None:
        super().__init__('surgeon_console_node')
        self.publisher_ = self.create_publisher(String, '/endo_teleop/command', 10)
        self.current_mode = 'STANDARD'
        self.estop = False
        self.seq = 0
        self.get_logger().info(
            'Surgeon Console Node aktif. Mempublikasikan ke /endo_teleop/command'
        )

    def publish_command(self, cmd: TeleopCommand) -> None:
        """Kirim paket TeleopCommand ke topik ROS 2."""
        self.seq += 1
        cmd.seq = self.seq
        msg = String()
        msg.data = cmd.to_json()
        self.publisher_.publish(msg)

    def run_keyboard_loop(self) -> None:
        """Loop non-blocking untuk membaca tombol keyboard dari terminal."""
        if not sys.stdin.isatty():
            self.get_logger().error(
                'Terminal tidak interaktif (TTY tidak terdeteksi). '
                'Jalankan node ini langsung di terminal dengan: '
                'ros2 run med_endo_teleop surgeon_console'
            )
            return

        print(BANNER)
        self._print_prompt('Siap menerima input dokter bedah...')

        if os.name == 'nt':
            while rclpy.ok():
                rclpy.spin_once(self, timeout_sec=0.05)
                if not msvcrt.kbhit():
                    continue
                raw = msvcrt.getch()
                try:
                    key = raw.decode('utf-8')
                except UnicodeDecodeError:
                    continue
                if key == '\x03' or key.lower() == 'x':  # Ctrl+C atau X
                    self._send_stop()
                    print('\n[INFO] Menutup Surgeon Console Node...')
                    break
                self._handle_key(key)
            return

        old_settings = termios.tcgetattr(sys.stdin)
        try:
            tty.setcbreak(sys.stdin.fileno())
            while rclpy.ok():
                rclpy.spin_once(self, timeout_sec=0.05)
                ready, _, _ = select.select([sys.stdin], [], [], 0.05)
                if not ready:
                    continue

                key = sys.stdin.read(1)
                if key == '\x03' or key.lower() == 'x':  # Ctrl+C atau X
                    self._send_stop()
                    print('\n[INFO] Menutup Surgeon Console Node...')
                    break

                self._handle_key(key)
        finally:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)

    def _send_stop(self) -> None:
        cmd = TeleopCommand(
            linear_x=0.0,
            angular_z=0.0,
            mode=self.current_mode,
            estop=self.estop,
            action='STOP',
        )
        self.publish_command(cmd)

    def _handle_key(self, key: str) -> None:
        key_lower = key.lower()

        if key == ' ':
            self.estop = not self.estop
            cmd = TeleopCommand(
                linear_x=0.0,
                angular_z=0.0,
                mode=self.current_mode,
                estop=self.estop,
                action='STOP',
            )
            self.publish_command(cmd)
            state_txt = 'AKTIF (DIKUNCI)' if self.estop else 'NONAKTIF (SIAP)'
            self._print_prompt(f'EMERGENCY STOP -> {state_txt}')
            return

        if key == '1':
            self.current_mode = 'MICRO'
            self._send_stop()
            self._print_prompt(f'Mode diubah -> {SURGICAL_MODES["MICRO"]["label"]}')
            return
        if key == '2':
            self.current_mode = 'STANDARD'
            self._send_stop()
            self._print_prompt(f'Mode diubah -> {SURGICAL_MODES["STANDARD"]["label"]}')
            return
        if key == '3':
            self.current_mode = 'RAPID'
            self._send_stop()
            self._print_prompt(f'Mode diubah -> {SURGICAL_MODES["RAPID"]["label"]}')
            return

        if key_lower == 'k':
            cmd = TeleopCommand(
                mode=self.current_mode, estop=self.estop, action='CLEAR_TRAIL'
            )
            self.publish_command(cmd)
            self._print_prompt('Perintah CLEAR TRAIL dikirim.')
            return

        if key_lower == 'r':
            cmd = TeleopCommand(
                mode=self.current_mode, estop=self.estop, action='RESET_POSE'
            )
            self.publish_command(cmd)
            self._print_prompt('Perintah RESET POSE dikirim.')
            return

        if key_lower in ('w', 'a', 's', 'd', 'q', 'e', 'z', 'c'):
            lin_x, ang_z, desc = key_to_base_velocity(key_lower)
            cmd = TeleopCommand(
                linear_x=lin_x,
                angular_z=ang_z,
                mode=self.current_mode,
                estop=self.estop,
                action='MOVE',
            )
            self.publish_command(cmd)
            if self.estop:
                self._print_prompt(
                    f'DITAHAN (E-STOP AKTIF)! Tekan [SPACE] untuk melepas kunci.'
                )
            else:
                self._print_prompt(
                    f'Kirim [{desc}] | Mode: {self.current_mode} | Seq #{self.seq}'
                )

    def _print_prompt(self, status_text: str) -> None:
        estop_badge = '[E-STOP ON ]' if self.estop else '[E-STOP OFF]'
        sys.stdout.write(
            f'\r{estop_badge} [Mode: {self.current_mode:<8}] {status_text:<60}'
        )
        sys.stdout.flush()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = SurgeonConsoleNode()
    try:
        node.run_keyboard_loop()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
