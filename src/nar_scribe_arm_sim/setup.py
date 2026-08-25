from glob import glob

from setuptools import setup

package_name = 'nar_scribe_arm_sim'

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
    description='NAR Scribe Arm 위빙 시연 시뮬레이션 (IK 재생 + 수용 시험 4·4b·4d)',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'weave_sim = nar_scribe_arm_sim.weave_sim:main',
            'weave_acceptance = nar_scribe_arm_sim.acceptance:main',
        ],
    },
)
