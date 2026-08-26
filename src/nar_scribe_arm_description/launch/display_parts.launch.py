"""분해 조립도 — 부품 하나가 링크 하나인 표시 전용 모델을 RViz2 에 띄운다.

  ros2 launch nar_scribe_arm_description display_parts.launch.py

RViz 왼쪽 Displays → RobotModel → Links 를 펼치면 **부품 138점이 각각
체크박스와 Alpha 를 갖는다**. 체크를 끄면 그 부품만 사라지고, Alpha 를
낮추면 반투명해져 속이 비친다. 이름은 `부품ID__링크` 라서 알파벳 순이
곧 소분류 순이다 (A 요크 · B 베이스 · C 카트리지 · E 말단 · G 카운터밸런스
· K 페이로드 · S 소켓 · T 튜브).

관절은 없다. 자세와 분해 계수는 URDF 를 만들 때 굳는다:

    python3 scripts/build_cad.py --parts-urdf                       # 조립 상태
    python3 scripts/build_cad.py --parts-urdf --explode 0.4         # 분해도
    python3 scripts/build_cad.py --parts-urdf --pose "0,-35,0,70,0,25,0"

자세를 슬라이더로 움직이며 보려면 이쪽이 아니라 display.launch.py 다.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('nar_scribe_arm_description')
    default_urdf = os.path.join(pkg_share, 'urdf', 'nar_scribe_arm_parts.urdf')
    rviz_config = os.path.join(pkg_share, 'rviz', 'display.rviz')

    urdf = LaunchConfiguration('urdf')

    def read(context):
        return open(context.perform_substitution(urdf), encoding='utf-8').read()

    from launch.actions import OpaqueFunction

    def launch_setup(context, *_):
        return [
            Node(package='robot_state_publisher',
                 executable='robot_state_publisher',
                 parameters=[{'robot_description': read(context)}]),
            Node(package='rviz2', executable='rviz2',
                 arguments=['-d', rviz_config]),
        ]

    return LaunchDescription([
        DeclareLaunchArgument('urdf', default_value=default_urdf,
                              description='표시할 부품 URDF 경로'),
        OpaqueFunction(function=launch_setup),
    ])
