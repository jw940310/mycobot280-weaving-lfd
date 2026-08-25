"""토치 계측 암을 RViz2에 표시하는 launch.

  ros2 launch nar_scribe_arm_description display.launch.py
  ros2 launch nar_scribe_arm_description display.launch.py gui:=false  # 슬라이더 GUI 없이

관절 슬라이더 9개(J1~J7 + 마이크로 X·Y)가 뜬다. 영점은 팔이 연직으로
완전히 신장한 자세이고, 도면 W 의 작업 자세는 J2 56° · J4 67° · J6 29° 다.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_share = get_package_share_directory('nar_scribe_arm_description')
    xacro_file = os.path.join(pkg_share, 'urdf', 'nar_scribe_arm.urdf.xacro')
    rviz_config = os.path.join(pkg_share, 'rviz', 'display.rviz')

    gui = LaunchConfiguration('gui')

    robot_description = ParameterValue(
        Command(['xacro ', xacro_file]), value_type=str)

    return LaunchDescription([
        DeclareLaunchArgument(
            'gui', default_value='true',
            description='joint_state_publisher 슬라이더 GUI 사용 여부'),

        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': robot_description}],
        ),
        Node(
            package='joint_state_publisher_gui',
            executable='joint_state_publisher_gui',
            condition=IfCondition(gui),
        ),
        Node(
            package='joint_state_publisher',
            executable='joint_state_publisher',
            condition=UnlessCondition(gui),
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', rviz_config],
        ),
    ])
