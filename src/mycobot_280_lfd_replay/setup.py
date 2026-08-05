from glob import glob

from setuptools import setup

package_name = 'mycobot_280_lfd_replay'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
         ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/rviz', glob('rviz/*.rviz')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='jwkim',
    maintainer_email='jw940310@gmail.com',
    description='LfD 위빙 재생 계층 — DMP 궤적 → MoveIt2 웨이포인트 변환·재생',
    license='MIT',
    entry_points={
        'console_scripts': [
            'waypoint_converter = mycobot_280_lfd_replay.moveit_convert:main',
            'cartesian_replay = mycobot_280_lfd_replay.cartesian_replay:main',
            'tcp_trace = mycobot_280_lfd_replay.tcp_trace:main',
            'add_workpiece_scene = mycobot_280_lfd_replay.scene:main',
            'e2e_check = mycobot_280_lfd_replay.e2e:main',
            'evaluate_reproduction = mycobot_280_lfd_replay.evaluate:main',
        ],
    },
)
