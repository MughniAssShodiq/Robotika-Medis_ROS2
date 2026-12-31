#!/usr/bin/env bash
# ==============================================================================
# Skrip Instalasi Otomatis ROS 2 Lyrical Luth (Ubuntu 26.04 LTS / WSL2)
# Proyek: Sistem Teleoperasi Robot Bedah/Endoskopi (med_endo_teleop)
# ==============================================================================
set -e

echo "[1/6] Memeriksa locale UTF-8 & mengaktifkan repositori universe..."
sudo apt update && sudo apt install -y locales software-properties-common curl
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8
sudo add-apt-repository -y universe

echo "[2/6] Menambahkan repositori resmi ROS 2 via ros2-apt-source..."
ROS_APT_SOURCE_VERSION=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F "tag_name" | awk -F\" '{print $4}')
curl -L -o /tmp/ros2-apt-source.deb \
  "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo ${UBUNTU_CODENAME:-${VERSION_CODENAME}})_all.deb"
sudo dpkg -i /tmp/ros2-apt-source.deb

echo "[3/6] Memperbarui paket & menginstal ROS 2 Lyrical Desktop + Dev Tools..."
sudo apt update && sudo apt upgrade -y
sudo apt install -y ros-lyrical-desktop ros-dev-tools

echo "[4/6] Memastikan turtlesim, rqt_graph, dan tree terpasang..."
sudo apt install -y \
  ros-lyrical-turtlesim \
  ros-lyrical-rqt-graph \
  tree

echo "[5/6] Menambahkan source otomatis ke ~/.bashrc..."
if ! grep -q "/opt/ros/lyrical/setup.bash" ~/.bashrc; then
  echo "source /opt/ros/lyrical/setup.bash" >> ~/.bashrc
fi

echo "[6/6] Instalasi ROS 2 Lyrical selesai! Jalankan 'source ~/.bashrc' lalu verifikasi dengan 'ros2 --help'."
