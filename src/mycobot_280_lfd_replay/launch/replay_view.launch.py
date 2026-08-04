"""위빙 재생 전용 깔끔한 RViz 뷰 (W5).

move_group 스택(demo.launch, MoveIt RViz는 끔) + 재생 전용 RViz + TCP 트레이스
노드를 함께 띄운다. MotionPlanning 유령 로봇 없이 로봇·도구 궤적·웨이포인트만
보인다. 재생은 별도 터미널에서:

  ros2 launch mycobot_280_lfd_replay replay_view.launch.py
  # (다른 터미널)
  ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args \\
      -p library_shape:=line -p amplitude_mm:=15.0 -p execute:=true

의도한 웨이포인트(파랑 축)도 함께 보려면 변환기를 같은 파라미터로 실행:
  ros2 run mycobot_280_lfd_replay waypoint_converter --ros-args \\
      -p library_shape:=line -p amplitude_mm:=15.0
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    cfg_pkg = get_package_share_directory('mycobot_280_lfd_moveit_config')
    replay_pkg = get_package_share_directory('mycobot_280_lfd_replay')
    rviz_config = os.path.join(replay_pkg, 'rviz', 'replay.rviz')

    # move_group + fake 컨트롤러 + robot_state_publisher (MoveIt RViz는 끔)
    move_group_stack = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(cfg_pkg, 'launch', 'demo.launch.py')),
        launch_arguments={'rviz': 'false'}.items(),
    )

    return LaunchDescription([
        move_group_stack,
        Node(
            package='mycobot_280_lfd_replay',
            executable='tcp_trace',
            name='tcp_trace',
            parameters=[{'base_frame': 'g_base',
                         'tcp_frame': 'joint6_flange'}],
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', rviz_config],
        ),
    ])
