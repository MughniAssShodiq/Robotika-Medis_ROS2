#!/usr/bin/env bash
# ==============================================================================
# Skrip Build & Verifikasi Package ROS 2 med_endo_teleop
# Jalankan dari root folder proyek: bash scripts/build_and_check.sh
# ==============================================================================
set -e

if [ -f "/opt/ros/lyrical/setup.bash" ]; then
  source /opt/ros/lyrical/setup.bash
elif [ -f "/opt/ros/kilted/setup.bash" ]; then
  source /opt/ros/kilted/setup.bash
elif [ -f "/opt/ros/jazzy/setup.bash" ]; then
  source /opt/ros/jazzy/setup.bash
elif [ -f "/opt/ros/humble/setup.bash" ]; then
  source /opt/ros/humble/setup.bash
else
  echo "[ERROR] ROS 2 (lyrical/kilted/jazzy/humble) belum ditemukan di /opt/ros/."
  echo "Jalankan 'bash scripts/install_ros2_lyrical.sh' (Ubuntu 26.04) atau 'bash scripts/install_ros2_humble.sh' (Ubuntu 22.04)."
  exit 1
fi

echo "[1/3] Membangun package med_endo_teleop dengan colcon..."
colcon build --packages-select med_endo_teleop --symlink-install

echo "[2/3] Sourcing workspace overlay..."
source install/setup.bash

echo "[3/3] Memverifikasi struktur tree package & daftar executable..."
tree src/med_endo_teleop -I "__pycache__|*.pyc" || find src/med_endo_teleop -maxdepth 3
echo ""
echo "Executable tersedia pada med_endo_teleop:"
ros2 pkg executables med_endo_teleop
echo ""
echo "Siap dijalankan! Buka 3 terminal terpisah:"
echo "  Terminal 1: source install/setup.bash && ros2 launch med_endo_teleop endo_teleop.launch.py"
echo "  Terminal 2: source install/setup.bash && ros2 run med_endo_teleop surgeon_console"
echo "  Terminal 3: ros2 run rqt_graph rqt_graph"
