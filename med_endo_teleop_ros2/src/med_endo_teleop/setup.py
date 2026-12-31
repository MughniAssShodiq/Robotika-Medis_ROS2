import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'med_endo_teleop'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Kelompok Robotika Medis ITERA',
    maintainer_email='kelompok.robotika@student.itera.ac.id',
    description='ROS 2 Surgical/Endoscopy Teleoperation System with Virtual Fixture Safety',
    license='MIT',
    extras_require={
        'test': ['pytest'],
    },
    entry_points={
        'console_scripts': [
            'surgeon_console = med_endo_teleop.surgeon_console_node:main',
            'endo_actuator = med_endo_teleop.endo_actuator_node:main',
        ],
    },
)
