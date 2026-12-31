"""Modul logika kendali dan pengaman Virtual Fixture untuk robot endoskopi.

Memisahkan logika encoding/decoding perintah teleoperasi dan perhitungan
geofencing (Active Constraints / Virtual Fixture) agar mudah diuji secara
independen dari runtime ROS 2.
"""

from dataclasses import dataclass
import json
import math
from typing import Dict, Tuple


# Profil kecepatan untuk mode operasi bedah (skala linier & angular)
SURGICAL_MODES: Dict[str, Dict[str, object]] = {
    'MICRO': {
        'label': 'Micro-Precision (0.4x)',
        'linear_scale': 0.4,
        'angular_scale': 0.45,
        'pen_rgb': (46, 204, 113),  # Hijau medis
        'pen_width': 2,
    },
    'STANDARD': {
        'label': 'Standard Endoscopy (1.0x)',
        'linear_scale': 1.0,
        'angular_scale': 1.0,
        'pen_rgb': (52, 152, 219),  # Biru klinis
        'pen_width': 3,
    },
    'RAPID': {
        'label': 'Rapid Reposition (1.8x)',
        'linear_scale': 1.8,
        'angular_scale': 1.6,
        'pen_rgb': (155, 89, 182),  # Ungu
        'pen_width': 3,
    },
}

# Batas kanvas turtlesim adalah [0.0, 11.0] pada sumbu X dan Y.
# Virtual Fixture membatasi ujung endoskopi di dalam rongga organ simulasi.
SAFE_MIN = 1.5
SAFE_MAX = 9.5
WARN_MARGIN = 0.7  # Zona peringatan dimulai 0.7 unit sebelum dinding organ


@dataclass
class TeleopCommand:
    """Representasi paket perintah yang dikirim dari konsol bedah."""

    linear_x: float = 0.0
    angular_z: float = 0.0
    mode: str = 'STANDARD'
    estop: bool = False
    action: str = 'MOVE'  # MOVE, STOP, CLEAR_TRAIL, RESET_POSE
    seq: int = 0

    def to_json(self) -> str:
        """Serialisasi perintah menjadi string JSON untuk topik ROS 2."""
        return json.dumps({
            'linear_x': round(float(self.linear_x), 4),
            'angular_z': round(float(self.angular_z), 4),
            'mode': self.mode,
            'estop': bool(self.estop),
            'action': self.action,
            'seq': int(self.seq),
        })

    @classmethod
    def from_json(cls, payload: str) -> 'TeleopCommand':
        """Deserialisasi string JSON dari topik ROS 2 menjadi TeleopCommand."""
        data = json.loads(payload)
        mode = str(data.get('mode', 'STANDARD')).upper()
        if mode not in SURGICAL_MODES:
            mode = 'STANDARD'
        return cls(
            linear_x=float(data.get('linear_x', 0.0)),
            angular_z=float(data.get('angular_z', 0.0)),
            mode=mode,
            estop=bool(data.get('estop', False)),
            action=str(data.get('action', 'MOVE')).upper(),
            seq=int(data.get('seq', 0)),
        )


@dataclass
class SafetyEvaluation:
    """Hasil evaluasi Virtual Fixture terhadap perintah teleoperasi."""

    safe_linear_x: float
    safe_angular_z: float
    status: str  # SAFE, WARNING, BOUNDARY_CLAMPED, ESTOP_ACTIVE
    message: str
    distance_to_wall: float


def compute_wall_distance(x: float, y: float,
                          safe_min: float = SAFE_MIN,
                          safe_max: float = SAFE_MAX) -> float:
    """Hitung jarak terdekat ujung endoskopi ke batas Virtual Fixture."""
    return min(x - safe_min, safe_max - x, y - safe_min, safe_max - y)


def evaluate_virtual_fixture(
    cmd: TeleopCommand,
    pose_x: float,
    pose_y: float,
    pose_theta: float,
    dt_lookahead: float = 0.25,
) -> SafetyEvaluation:
    """Evaluasi keamanan gerak endoskopi berdasarkan posisi saat ini.

    Jika Emergency Stop aktif, semua gerak dihentikan seketika.
    Jika gerak linier yang diminta akan membawa ujung endoskopi melewati
    batas rongga organ (SAFE_MIN..SAFE_MAX), gerak linier yang mengarah
    ke luar zona aman akan ditahan (clamped) sambil tetap mengizinkan
    dokter memutar atau mundur menjauhi dinding organ.
    """
    dist = compute_wall_distance(pose_x, pose_y)

    if cmd.estop or cmd.action == 'STOP':
        return SafetyEvaluation(
            safe_linear_x=0.0,
            safe_angular_z=0.0,
            status='ESTOP_ACTIVE' if cmd.estop else 'SAFE',
            message='EMERGENCY STOP AKTIF - Semua aktuator dikunci!'
            if cmd.estop else 'Endoskopi standby (diam).',
            distance_to_wall=dist,
        )

    mode_cfg = SURGICAL_MODES.get(cmd.mode, SURGICAL_MODES['STANDARD'])
    scaled_lin = cmd.linear_x * float(mode_cfg['linear_scale'])
    scaled_ang = cmd.angular_z * float(mode_cfg['angular_scale'])

    # Prediksi posisi sesaat ke depan (lookahead)
    pred_x = pose_x + scaled_lin * math.cos(pose_theta) * dt_lookahead
    pred_y = pose_y + scaled_lin * math.sin(pose_theta) * dt_lookahead
    pred_dist = compute_wall_distance(pred_x, pred_y)

    # Jika di luar/tepat pada batas dan perintah justru memperburuk jarak dinding
    if pred_dist < 0.0 and pred_dist < dist:
        return SafetyEvaluation(
            safe_linear_x=0.0,
            safe_angular_z=scaled_ang,
            status='BOUNDARY_CLAMPED',
            message=(
                'VIRTUAL FIXTURE AKTIF: Gerak ke dinding organ diblokir! '
                'Putar arah atau mundur menuju zona aman.'
            ),
            distance_to_wall=dist,
        )

    # Jika berada pada zona peringatan (mendekati dinding organ)
    if dist < WARN_MARGIN:
        damping = 0.5  # Redam kecepatan 50% untuk keselamatan jaringan
        return SafetyEvaluation(
            safe_linear_x=scaled_lin * damping,
            safe_angular_z=scaled_ang,
            status='WARNING',
            message=(
                f'PERINGATAN: Mendekati dinding organ (jarak {dist:.2f} unit). '
                'Kecepatan diredam otomatis 50%.'
            ),
            distance_to_wall=dist,
        )

    return SafetyEvaluation(
        safe_linear_x=scaled_lin,
        safe_angular_z=scaled_ang,
        status='SAFE',
        message=f'Zona operasi aman ({mode_cfg["label"]}).',
        distance_to_wall=dist,
    )


def key_to_base_velocity(key: str) -> Tuple[float, float, str]:
    """Konversi tombol keyboard menjadi (linear_x, angular_z, deskripsi)."""
    mapping = {
        'w': (1.5, 0.0, 'Insersi Maju (Advance)'),
        's': (-1.5, 0.0, 'Retraksi Mundur (Retract)'),
        'a': (0.0, 1.5, 'Rotasi Kiri (CCW)'),
        'd': (0.0, -1.5, 'Rotasi Kanan (CW)'),
        'q': (1.0, 1.0, 'Kurva Kiri Maju'),
        'e': (1.0, -1.0, 'Kurva Kanan Maju'),
        'z': (-1.0, 1.0, 'Kurva Kiri Mundur'),
        'c': (-1.0, -1.0, 'Kurva Kanan Mundur'),
    }
    return mapping.get(key.lower(), (0.0, 0.0, 'Diam'))
