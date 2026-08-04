"""TCP(도구 끝) 궤적을 Path로 그리는 트레이스 노드 (W5 재생 뷰).

tf에서 base→tcp를 주기적으로 조회해, 도구가 지나간 자리를 nav_msgs/Path로
누적 발행한다. 재생 중 로봇이 위빙을 '그리는' 펜 트레이스처럼 보인다
(W8 실물 종이 위 Pen Trace의 시뮬레이션 예고편).

  ros2 run mycobot_280_lfd_replay tcp_trace --ros-args \
      -p base_frame:=g_base -p tcp_frame:=joint6_flange
"""
import rclpy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Path
from rclpy.node import Node
from tf2_ros import (Buffer, TransformListener, LookupException,
                     ConnectivityException, ExtrapolationException)


class TcpTrace(Node):
    """base→tcp 변환을 모아 도구 궤적을 Path로 발행한다."""

    def __init__(self):
        super().__init__('tcp_trace')
        self.declare_parameter('base_frame', 'g_base')
        self.declare_parameter('tcp_frame', 'joint6_flange')
        self.declare_parameter('rate_hz', 30.0)
        self.declare_parameter('min_step_m', 0.0005)   # 이만큼 움직여야 점 추가
        self.declare_parameter('max_points', 4000)     # 넘으면 오래된 점 제거

        self.base = self.get_parameter('base_frame').value
        self.tcp = self.get_parameter('tcp_frame').value
        self.min_step = self.get_parameter('min_step_m').value
        self.max_points = self.get_parameter('max_points').value

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.path = Path()
        self.path.header.frame_id = self.base
        self.pub = self.create_publisher(Path, '~/trace', 1)
        self.create_timer(1.0 / self.get_parameter('rate_hz').value, self.tick)
        self.get_logger().info(
            f'TCP 트레이스: {self.base} → {self.tcp}')

    def tick(self):
        try:
            tf = self.tf_buffer.lookup_transform(
                self.base, self.tcp, rclpy.time.Time())
        except (LookupException, ConnectivityException,
                ExtrapolationException):
            return
        t = tf.transform.translation
        if self.path.poses:
            last = self.path.poses[-1].pose.position
            if ((t.x - last.x) ** 2 + (t.y - last.y) ** 2
                    + (t.z - last.z) ** 2) < self.min_step ** 2:
                return
        ps = PoseStamped()
        ps.header.frame_id = self.base
        ps.pose.position.x, ps.pose.position.y, ps.pose.position.z = (
            t.x, t.y, t.z)
        ps.pose.orientation = tf.transform.rotation
        self.path.poses.append(ps)
        if len(self.path.poses) > self.max_points:
            self.path.poses.pop(0)
        self.path.header.stamp = self.get_clock().now().to_msg()
        self.pub.publish(self.path)


def main(args=None):
    rclpy.init(args=args)
    node = TcpTrace()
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
