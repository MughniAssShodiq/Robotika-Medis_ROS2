"""Unit test untuk logika Virtual Fixture dan protokol perintah med_endo_teleop."""

import math
import unittest

from med_endo_teleop.safety_controller import (
    SAFE_MAX,
    SAFE_MIN,
    TeleopCommand,
    compute_wall_distance,
    evaluate_virtual_fixture,
    key_to_base_velocity,
)


class TestSafetyController(unittest.TestCase):
    """Pengujian deterministik tanpa memerlukan runtime ROS 2."""

    def test_command_json_roundtrip(self) -> None:
        cmd = TeleopCommand(
            linear_x=1.5,
            angular_z=-0.75,
            mode='MICRO',
            estop=False,
            action='MOVE',
            seq=42,
        )
        encoded = cmd.to_json()
        decoded = TeleopCommand.from_json(encoded)
        self.assertEqual(decoded.linear_x, 1.5)
        self.assertEqual(decoded.angular_z, -0.75)
        self.assertEqual(decoded.mode, 'MICRO')
        self.assertFalse(decoded.estop)
        self.assertEqual(decoded.action, 'MOVE')
        self.assertEqual(decoded.seq, 42)

    def test_safe_zone_mode_scaling(self) -> None:
        cmd = TeleopCommand(linear_x=1.5, angular_z=1.0, mode='MICRO')
        res = evaluate_virtual_fixture(cmd, pose_x=5.5, pose_y=5.5, pose_theta=0.0)
        self.assertEqual(res.status, 'SAFE')
        self.assertAlmostEqual(res.safe_linear_x, 0.6, places=4)
        self.assertAlmostEqual(res.safe_angular_z, 0.45, places=4)

    def test_estop_locks_all_motion(self) -> None:
        cmd = TeleopCommand(linear_x=2.0, angular_z=1.5, mode='RAPID', estop=True)
        res = evaluate_virtual_fixture(cmd, pose_x=5.5, pose_y=5.5, pose_theta=0.0)
        self.assertEqual(res.status, 'ESTOP_ACTIVE')
        self.assertEqual(res.safe_linear_x, 0.0)
        self.assertEqual(res.safe_angular_z, 0.0)

    def test_warning_zone_damps_velocity(self) -> None:
        # Jarak 0.5 unit dari batas kanan SAFE_MAX (9.5) -> dalam WARN_MARGIN (0.7)
        cmd = TeleopCommand(linear_x=1.0, angular_z=0.0, mode='STANDARD')
        res = evaluate_virtual_fixture(
            cmd, pose_x=SAFE_MAX - 0.5, pose_y=5.5, pose_theta=0.0
        )
        self.assertEqual(res.status, 'WARNING')
        self.assertAlmostEqual(res.safe_linear_x, 0.5, places=4)

    def test_boundary_clamps_outward_motion_but_allows_retract(self) -> None:
        # Di dekat dinding kanan menghadap kanan (theta = 0): maju harus diblokir
        cmd_forward = TeleopCommand(linear_x=1.5, angular_z=0.5, mode='STANDARD')
        res_block = evaluate_virtual_fixture(
            cmd_forward, pose_x=SAFE_MAX - 0.05, pose_y=5.5, pose_theta=0.0
        )
        self.assertEqual(res_block.status, 'BOUNDARY_CLAMPED')
        self.assertEqual(res_block.safe_linear_x, 0.0)
        self.assertAlmostEqual(res_block.safe_angular_z, 0.5, places=4)

        # Mundur menjauhi dinding harus tetap diperbolehkan (status WARNING, linier != 0)
        cmd_retract = TeleopCommand(linear_x=-1.5, angular_z=0.0, mode='STANDARD')
        res_retract = evaluate_virtual_fixture(
            cmd_retract, pose_x=SAFE_MAX - 0.05, pose_y=5.5, pose_theta=0.0
        )
        self.assertNotEqual(res_retract.status, 'BOUNDARY_CLAMPED')
        self.assertLess(res_retract.safe_linear_x, 0.0)

    def test_wall_distance_and_key_mapping(self) -> None:
        self.assertAlmostEqual(compute_wall_distance(SAFE_MIN + 0.2, 5.5), 0.2, places=4)
        lin, ang, desc = key_to_base_velocity('W')
        self.assertGreater(lin, 0.0)
        self.assertEqual(ang, 0.0)
        self.assertIn('Maju', desc)
        self.assertTrue(math.isfinite(lin))


if __name__ == '__main__':
    unittest.main()
