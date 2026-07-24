"""위빙 파라미터 실시간 추출 노드 (W4 07.24).

tf에서 workpiece→TCP 변환을 일정 주기로 받아 슬라이딩 윈도우에 쌓고,
주기적으로 위빙 진폭·주파수·이송속도를 추정해 로그+토픽으로 낸다. 추정
알고리즘은 weave_params.extract_arrays (ROS 비의존, 별도 검증됨) 그대로다.

W3 trajectory_tf_publisher가 발행하는 workpiece→tcp_target 프레임을 그대로
구독하므로, 재생 궤적(W5)이든 실측 캡처(W8)든 같은 노드로 특성을 볼 수 있다.

  ros2 run mycobot_280_lfd_dmp weave_param_monitor --ros-args \
      -p tcp_frame:=tcp_target -p window_s:=8.0

Gazebo와 함께면 -p use_sim_time:=true 를 줄 것 (tf 스탬프 시간축 일치).
발행: ~/params (Float64MultiArray: [amplitude_m, frequency_hz,
travel_speed_mps, n_extrema]).

주의(윈도우 vs 되감기): 이송속도는 윈도우 전체의 평균 속도(최소자승)라
윈도우가 재생 루프의 되감기 지점을 걸치면 전진분이 되감김과 상쇄돼 0에
가까워진다. 그러니 window_s는 한 번의 위빙 패스보다 짧게 잡을 것. 진폭·
주파수는 극값 기반이라 되감기 점프 하나쯤엔 흔들리지 않는다(검증됨).
"""
from collections import deque

import numpy as np
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray
from tf2_ros import Buffer, TransformListener, LookupException, \
    ConnectivityException, ExtrapolationException

from .weave_params import extract_arrays


class WeaveParamMonitor(Node):
    """tf의 TCP 모션을 모아 위빙 파라미터를 주기적으로 추정·발행한다."""

    def __init__(self):
        super().__init__('weave_param_monitor')
        self.declare_parameter('workpiece_frame', 'workpiece')
        self.declare_parameter('tcp_frame', 'tcp_target')
        self.declare_parameter('sample_rate_hz', 50.0)   # tf 샘플링 주기
        self.declare_parameter('report_rate_hz', 2.0)    # 추정·발행 주기
        self.declare_parameter('window_s', 8.0)          # 슬라이딩 윈도우 길이

        self.workpiece_frame = self.get_parameter('workpiece_frame').value
        self.tcp_frame = self.get_parameter('tcp_frame').value
        sample_rate = float(self.get_parameter('sample_rate_hz').value)
        report_rate = float(self.get_parameter('report_rate_hz').value)
        self.window_s = float(self.get_parameter('window_s').value)

        # 윈도우를 채울 최대 표본 수 (여유 10%)
        self.buf = deque(maxlen=int(self.window_s * sample_rate * 1.1))

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.pub = self.create_publisher(Float64MultiArray, '~/params', 10)

        self.create_timer(1.0 / sample_rate, self.on_sample)
        self.create_timer(1.0 / report_rate, self.on_report)
        self.get_logger().info(
            f'위빙 파라미터 모니터: {self.workpiece_frame} → {self.tcp_frame}, '
            f'윈도우 {self.window_s:.1f}s @ {sample_rate:.0f}Hz 샘플, '
            f'{report_rate:.0f}Hz 보고')

    def on_sample(self):
        """현재 TCP 위치를 workpiece 프레임에서 조회해 버퍼에 쌓는다."""
        try:
            tf = self.tf_buffer.lookup_transform(
                self.workpiece_frame, self.tcp_frame, rclpy.time.Time())
        except (LookupException, ConnectivityException,
                ExtrapolationException):
            return  # 아직 프레임이 없거나 시간축이 안 맞음 — 다음 틱에 재시도
        t = rclpy.time.Time.from_msg(tf.header.stamp).nanoseconds * 1e-9
        p = tf.transform.translation
        self.buf.append((t, p.x, p.y, p.z))

    def on_report(self):
        """윈도우가 충분히 차면 파라미터를 추정해 로그+발행한다."""
        if not self.buf:
            return
        data = np.array(self.buf)
        span = data[-1, 0] - data[0, 0]
        if span < 0.75 * self.window_s:
            return  # 아직 윈도우가 덜 참 — 조용히 축적

        try:
            # 실시간 모션이라 리드인 메타가 없다 → 자동 검출에 맡긴다(None).
            wp = extract_arrays(data[:, 0], data[:, 1:4], lead_in_s=None)
        except ValueError as e:
            self.get_logger().warn(f'추정 보류: {e}', throttle_duration_sec=5.0)
            return

        self.pub.publish(Float64MultiArray(data=[
            wp.amplitude_m, wp.frequency_hz, wp.travel_speed_mps,
            float(wp.n_extrema)]))
        self.get_logger().info(
            f'A={wp.amplitude_m * 1000:6.3f} mm  '
            f'f={wp.frequency_hz:5.3f} Hz  '
            f'v={wp.travel_speed_mps * 1000:6.3f} mm/s  '
            f'(극값 {wp.n_extrema}, 윈도우 {span:.1f}s)',
            throttle_duration_sec=1.0)


def main(args=None):
    rclpy.init(args=args)
    node = WeaveParamMonitor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
