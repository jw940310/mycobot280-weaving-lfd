"""위빙 시연 시뮬레이션을 RViz 로 띄운다.

  ros2 launch nar_scribe_arm_sim weave_sim.launch.py
  ros2 launch nar_scribe_arm_sim weave_sim.launch.py position:=3G shape:=zigzag
  ros2 launch nar_scribe_arm_sim weave_sim.launch.py frequency:=3.0

joint_state_publisher 자리에 weave_sim 노드가 들어간다. 슬라이더로 관절을
흔드는 대신, 용접사가 그렸을 위빙을 IK 로 풀어 관절을 움직인다.

작업물은 노드가 스스로 배치한다 — 팔을 편한 자세에 두고 토치 축만 그 용접
자세가 요구하는 방향으로 돌린 뒤, TCP 가 간 자리에 모재를 놓는다. 어디에
놓았는지는 기동 로그에 반경·고도각·조건수와 함께 찍힌다.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

ARGS = (
    ('position', '1G', '용접 자세 — 1G 아래보기 · 2G 수평 · 3G 수직 · 4G 위보기'),
    ('shape', 'line', '위빙 파형 — line · zigzag · crescent'),
    ('amplitude', '4.0', '위빙 진폭 [mm]'),
    ('frequency', '1.5', '위빙 주파수 [Hz] — 사양 0.5~3'),
    ('speed', '5.0', '이송 속도 [mm/s]'),
    ('seam_length', '200.0', '용접선 길이 [mm]'),
    ('standoff', '20.0', 'CTWD [mm]'),
    ('drag', '15.0', '드래그(진행)각 [deg]'),
    ('work', '0.0', '작업각 [deg]'),
    ('max_radius', '0.0', '어깨→TCP 상한 [m] — 0 이면 사용 반경 1.246'),
    ('hand_noise', '0.0', '손떨림 위치 노이즈 표준편차 [mm]'),
    ('hand_wobble', '0.0', '손 자세 흔들림 표준편차 [deg]'),
    ('speed_scale', '1.0', '재생 배속 — 1 이면 실시간'),
    ('csv_out', '', '스키마 v1 CSV 저장 경로 (비우면 저장 안 함)'),
)


def generate_launch_description():
    desc_share = get_package_share_directory('nar_scribe_arm_description')
    sim_share = get_package_share_directory('nar_scribe_arm_sim')
    xacro_file = os.path.join(desc_share, 'urdf', 'nar_scribe_arm.urdf.xacro')

    robot_description = ParameterValue(
        Command(['xacro ', xacro_file]), value_type=str)
    lc = LaunchConfiguration

    return LaunchDescription([
        *[DeclareLaunchArgument(n, default_value=d, description=h)
          for n, d, h in ARGS],
        DeclareLaunchArgument('rviz', default_value='true',
                              description='RViz2 동시 실행 여부'),

        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': robot_description}],
        ),
        Node(
            package='nar_scribe_arm_sim',
            executable='weave_sim',
            name='weave_sim',
            output='screen',
            parameters=[{
                'weld_position': lc('position'),
                'shape': lc('shape'),
                'amplitude_mm': ParameterValue(lc('amplitude'),
                                               value_type=float),
                'frequency_hz': ParameterValue(lc('frequency'),
                                               value_type=float),
                'speed_mmps': ParameterValue(lc('speed'), value_type=float),
                'seam_length_mm': ParameterValue(lc('seam_length'),
                                                 value_type=float),
                'standoff_mm': ParameterValue(lc('standoff'),
                                              value_type=float),
                'drag_deg': ParameterValue(lc('drag'), value_type=float),
                'work_deg': ParameterValue(lc('work'), value_type=float),
                'max_radius_m': ParameterValue(lc('max_radius'),
                                               value_type=float),
                'hand_noise_mm': ParameterValue(lc('hand_noise'),
                                                value_type=float),
                'hand_wobble_deg': ParameterValue(lc('hand_wobble'),
                                                  value_type=float),
                'speed_scale': ParameterValue(lc('speed_scale'),
                                              value_type=float),
                'csv_out': lc('csv_out'),
            }],
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            condition=IfCondition(lc('rviz')),
            arguments=['-d', os.path.join(sim_share, 'rviz',
                                          'weave_sim.rviz')],
        ),
    ])
