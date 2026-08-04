"""DMP 궤적을 MoveIt 웨이포인트로 변환해 RViz에 표시 (W5 07.29).

로봇 모델(계획 좌표계 g_base 제공) + 변환기 노드 + RViz. 웨이포인트가
g_base 기준 PoseArray로 로봇 앞에 뜬다. move_group 실행 없이 변환만 본다
(실제 Cartesian 재생은 07.30).

  # 라이브러리 스킬을 진폭 7mm로 일반화해 변환
  ros2 launch mycobot_280_lfd_replay waypoint_view.launch.py \\
      library_shape:=line amplitude_mm:=7.0

  # 특정 CSV를 변환
  ros2 launch mycobot_280_lfd_replay waypoint_view.launch.py \\
      csv:=$HOME/ros2_ws/data/trajectories/synthetic/zigzag/zigzag_0001.csv
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    desc_share = get_package_share_directory('mycobot_280_lfd_description')
    replay_share = get_package_share_directory('mycobot_280_lfd_replay')
    xacro_file = os.path.join(desc_share, 'urdf', 'mycobot_280_m5.urdf.xacro')
    rviz_config = os.path.join(replay_share, 'rviz', 'waypoints.rviz')

    csv = LaunchConfiguration('csv')
    library_shape = LaunchConfiguration('library_shape')
    amplitude_mm = LaunchConfiguration('amplitude_mm')
    stride = LaunchConfiguration('stride')

    robot_description = ParameterValue(
        Command(['xacro ', xacro_file]), value_type=str)

    return LaunchDescription([
        DeclareLaunchArgument('csv', default_value=''),
        DeclareLaunchArgument('library_shape', default_value='line'),
        DeclareLaunchArgument('amplitude_mm', default_value='0.0'),
        DeclareLaunchArgument('stride', default_value='4'),

        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': robot_description}],
        ),
        Node(
            package='joint_state_publisher',
            executable='joint_state_publisher',
        ),
        Node(
            package='mycobot_280_lfd_replay',
            executable='waypoint_converter',
            name='waypoint_converter',
            parameters=[{'csv': csv,
                         'library_shape': library_shape,
                         'amplitude_mm': amplitude_mm,
                         'stride': stride}],
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', rviz_config],
        ),
    ])
