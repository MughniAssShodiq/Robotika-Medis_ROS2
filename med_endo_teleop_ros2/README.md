# EndoTeleop-ROS2: Sistem Cerdas Teleoperasi Robot Bedah / Endoskopi Berbasis ROS 2

> **Ujian Akhir Semester (UAS) — BM25-41203 Robotika Medis**  
> Program Studi Teknik Biomedis, Institut Teknologi Sumatera (ITERA)  
> Dosen Penguji: Amir Faisal, Ph.D. | Ir. Yusuf Maulana, S.T., M.Sc. | Muhammad Wildan Gifari, Ph.D.

[![ROS 2](https://img.shields.io/badge/ROS%202-Lyrical%20Luth%20%7C%20Humble-22314E?logo=ros&logoColor=white)](https://docs.ros.org/)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-0D9488.svg)](LICENSE)

🌐 **Website Dokumentasi Interaktif:** Aktifkan GitHub Pages dari folder `/docs` pada repository ini (Settings → Pages → Branch `main` → Folder `/docs`).

---

## 1. Profil Anggota Kelompok

| No | Nama Lengkap | NIM | Peran dalam Proyek |
| :---: | :--- | :--- | :--- |
| 1 | **M. Mughni Ass Shodiq** | `123430059` | Arsitek Sistem ROS 2 & Node Publisher (`surgeon_console_node`) |
| 2 | **Fauzan Ihsan Rahardian** | `123430035` | Pengembang Node Subscriber & Virtual Fixture (`endo_actuator_node`) |
| 3 | **Ezekiel Locano Yovada** | `123430019` | Integrasi Simulasi Turtlesim, Pengujian, Troubleshooting & Dokumentasi Web |

---

## 2. Pendahuluan & Pengenalan Proyek

Bedah invasif minimal (*Minimally Invasive Surgery* / MIS) dan endoskopi robotik membutuhkan kendali teleoperasi yang **presisi**, **responsif**, dan **aman terhadap jaringan organ pasien**. Proyek **`med_endo_teleop`** mengimplementasikan prototipe sistem cerdas teleoperasi robot bedah/endoskopi berbasis **ROS 2** menggunakan arsitektur **Publisher–Subscriber** dengan fitur keamanan aktif ***Virtual Fixture (Active Constraints)***.

### Fitur Cerdas Utama
1. **Node Publisher (`/surgeon_console_node`)**: Membaca perintah operator dari **keyboard** secara real-time (`W/A/S/D/Q/E`), mendukung **3 mode skala presisi bedah** (*Micro-Precision 0.4x*, *Standard 1.0x*, *Rapid Reposition 1.8x*), serta tombol **Emergency Stop (`SPACE`)**, lalu mempublikasikannya ke topik `/endo_teleop/command`.
2. **Node Subscriber & Safety Controller (`/endo_actuator_node`)**: Berlangganan topik `/endo_teleop/command` dan umpan balik posisi `/turtle1/pose`. Menerapkan algoritma **Virtual Fixture** (batas aman rongga organ `1.5 ≤ X, Y ≤ 9.5`):
   - **Zona Aman (Hijau/Biru)**: Gerak berjalan sesuai skala mode bedah.
   - **Zona Peringatan (Kuning, jarak < 0.7 unit dari dinding)**: Kecepatan diredam otomatis 50% (*velocity damping*).
   - **Batas Kritis (Merah, Virtual Fixture Engaged)**: Gerak menuju dinding organ diblokir (*clamped*), tetapi dokter tetap bisa berputar atau mundur menjauhi dinding.
   - **Emergency Stop (Merah)**: Seluruh aktuator terkunci hingga E-Stop dilepas.
3. **Dual Output Device**: Menggerakkan visualisasi ujung endoskopi di **`turtlesim`** (`/turtle1/cmd_vel` + perubahan warna lintasan via `/turtle1/set_pen`) sekaligus menampilkan **Layar Monitor Telemetri Bedah Real-Time** di terminal.

![Arsitektur Sistem Teleoperasi Endoskopi](docs/assets/system_architecture.svg)

---

## 3. Struktur Package (`tree` Folder)

![Tree Folder Package med_endo_teleop](docs/assets/tree_package.svg)

```text
med_endo_teleop_ros2/
├── README.md
├── scripts/
│   ├── install_ros2_lyrical.sh
│   ├── install_ros2_humble.sh
│   └── build_and_check.sh
├── docs/                                # Website Dokumentasi (GitHub Pages)
│   ├── index.html
│   ├── styles.css
│   ├── script.js
│   └── assets/
└── src/
    └── med_endo_teleop/                 # ROS 2 Package (ament_python)
        ├── package.xml
        ├── setup.py
        ├── setup.cfg
        ├── resource/med_endo_teleop
        ├── launch/
        │   └── endo_teleop.launch.py
        ├── med_endo_teleop/
        │   ├── __init__.py
        │   ├── safety_controller.py     # Logika Virtual Fixture & protokol JSON
        │   ├── surgeon_console_node.py  # Node 1: Publisher (Keyboard)
        │   └── endo_actuator_node.py    # Node 2: Subscriber (Turtlesim + Layar)
        └── test/
            └── test_safety_logic.py
```

---

## 4. Panduan Instalasi & Menjalankan Sistem (Ringkas)

> Untuk panduan super rinci (termasuk instalasi WSL2 di Windows, pembuatan package dari nol, dan penjelasan kode baris demi baris), buka **Website Dokumentasi** di `docs/index.html`.

### A. Instalasi ROS 2 Lyrical Luth (Ubuntu 26.04 LTS / WSL2)
```bash
bash scripts/install_ros2_lyrical.sh
source ~/.bashrc
```
*(Untuk Ubuntu 22.04 LTS, gunakan `bash scripts/install_ros2_humble.sh`.)*

### B. Build Package dengan `colcon`
```bash
cd med_endo_teleop_ros2
bash scripts/build_and_check.sh
```

### C. Menjalankan Node (3 Terminal Terpisah)
- **Terminal 1 (Simulator Turtlesim + Node Subscriber & Monitor Layar):**
  ```bash
  source /opt/ros/lyrical/setup.bash
  source install/setup.bash
  ros2 launch med_endo_teleop endo_teleop.launch.py
  ```
- **Terminal 2 (Node Publisher — Konsol Keyboard Dokter Bedah):**
  ```bash
  source /opt/ros/lyrical/setup.bash
  source install/setup.bash
  ros2 run med_endo_teleop surgeon_console
  ```
- **Terminal 3 (Visualisasi RQT Graph):**
  ```bash
  source /opt/ros/lyrical/setup.bash
  ros2 run rqt_graph rqt_graph
  ```

---

## 5. RQT Graph

![RQT Graph med_endo_teleop](docs/assets/rqt_graph.svg)

| Node | Tipe | Topik Terhubung |
| :--- | :--- | :--- |
| `/surgeon_console_node` | **Publisher** (Input Keyboard) | Publish → `/endo_teleop/command` (`std_msgs/String`) |
| `/endo_actuator_node` | **Subscriber & Safety Controller** (Output Layar + Kontroler) | Subscribe ← `/endo_teleop/command`, `/turtle1/pose` <br> Publish → `/turtle1/cmd_vel` (`geometry_msgs/Twist`) |
| `/turtlesim` | **Output Simulator Device** | Subscribe ← `/turtle1/cmd_vel` <br> Publish → `/turtle1/pose` (`turtlesim/Pose`) |

> **Catatan Pengumpulan:** Setelah menjalankan sistem pada Ubuntu/WSL2 Anda, ambil screenshot asli jendela `rqt_graph` dan terminal `tree`, lalu simpan/timpa file di `docs/assets/` jika ingin menampilkan tangkapan layar langsung dari mesin Anda.

---

## 6. Menjalankan Unit Test (Bisa di Windows maupun Linux)

```bash
python -m unittest discover -s src/med_endo_teleop/test -p "test_*.py" -v
```
