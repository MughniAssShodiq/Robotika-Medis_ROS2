#!/usr/bin/env bash
# ==============================================================================
# Skrip Instalasi Otomatis ROS 2 Humble Hawksbill (Ubuntu 22.04 LTS / WSL2)
# Proyek: Sistem Teleoperasi Robot Bedah/Endoskopi (med_endo_teleop)
# ==============================================================================
set -e

echo "[1/6] Memeriksa locale UTF-8..."
sudo apt update && sudo apt install -y locales
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8

echo "[2/6] Menambahkan repositori ROS 2 Humble..."
sudo apt install -y software-properties-common curl gnupg lsb-release
sudo add-apt-repository -y universe
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
  -o /usr/share/keyrings/ros-archive-keyring.gpg

echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] \
http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | \
  sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

echo "[3/6] Memperbarui paket & menginstal ROS 2 Humble Desktop..."
sudo apt update
sudo apt install -y ros-humble-desktop

echo "[4/6] Menginstal colcon, turtlesim, rqt_graph, dan tree..."
sudo apt install -y \
  python3-colcon-common-extensions \
  ros-humble-turtlesim \
  ros-humble-rqt-graph \
  tree

echo "[5/6] Menambahkan source otomatis ke ~/.bashrc..."
if ! grep -q "/opt/ros/humble/setup.bash" ~/.bashrc; then
  echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
fi

echo "[6/6] Instalasi selesai! Jalankan 'source ~/.bashrc' lalu verifikasi dengan 'ros2 --help'."
