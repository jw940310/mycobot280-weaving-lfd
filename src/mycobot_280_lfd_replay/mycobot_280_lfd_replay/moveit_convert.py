"""DMP 궤적 → MoveIt2 웨이포인트 변환기 (W5 07.29).

스킬 라이브러리/CSV의 위빙 궤적은 TCP 포즈를 **workpiece 기준**으로 담는다.
MoveIt은 계획 좌표계(이 로봇은 planning group 'arm'의 base_link = g_base)의
포즈를 쓰므로, 여기서 workpiece→g_base로 옮기고 쿼터니언 순서를 ROS 규약
(x,y,z,w)으로 바꿔 geometry_msgs/Pose 리스트를 만든다. 이 포즈열이 07.30
Cartesian 재생(/compute_cartesian_path)의 입력이 된다.

변환 수식 (workpiece가 parent=g_base에 xyz/rpy로 놓임):
  위치   p_base = wp_xyz + R(wp_rpy) · p_wp
  자세   q_base = q(wp_rpy) ⊗ q_wp        (w-first 쿼터니언 곱)
ik_check(W3)는 workpiece.rpy≠0을 건너뛰었지만, 여기선 회전까지 합성한다.

순수 변환부(pose_*/trajectory_to_base)는 ROS 비의존이라 단독 검증된다.
"""
import numpy as np

from mycobot_280_lfd_data.schema import rpy_to_quat_wxyz


def rot_from_rpy(rpy):
    """고정축 RPY → 3×3 회전행렬 R = Rz(yaw)·Ry(pitch)·Rx(roll) (URDF/SDF 규약)."""
    r, p, y = rpy
    cr, sr = np.cos(r), np.sin(r)
    cp, sp = np.cos(p), np.sin(p)
    cy, sy = np.cos(y), np.sin(y)
    rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    return rz @ ry @ rx


def quat_mul_wxyz(q1, q2):
    """w-first 쿼터니언 곱 q1⊗q2 (단일 (4,) 벡터)."""
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return np.array([
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
    ])


def pose_workpiece_to_base(pos, quat_wxyz, wp_xyz, wp_rpy):
    """workpiece 기준 TCP 포즈 → (xyz, quat_wxyz) in parent(g_base)."""
    rpy = np.asarray(wp_rpy, float)
    xyz = np.asarray(wp_xyz, float) + rot_from_rpy(rpy) @ np.asarray(pos, float)
    quat = quat_mul_wxyz(rpy_to_quat_wxyz(rpy), np.asarray(quat_wxyz, float))
    return xyz, quat


def trajectory_to_base(traj, stride=1):
    """Trajectory → (frame_id, xyz (M×3), quat_wxyz (M×4)) in g_base.

    stride>1이면 waypoint를 솎는다 — Cartesian path는 eef_step으로 보간하므로
    100Hz 원본을 다 넘길 필요는 없다. 끝점은 항상 포함한다(재생 도달 보장).
    """
    wp = traj.meta['workpiece']
    idx = list(range(0, len(traj.data), stride))
    if idx[-1] != len(traj.data) - 1:
        idx.append(len(traj.data) - 1)
    xyz, quat = [], []
    for i in idx:
        x, q = pose_workpiece_to_base(traj.positions[i],
                                      traj.quaternions_wxyz[i],
                                      wp['xyz'], wp['rpy'])
        xyz.append(x)
        quat.append(q)
    return wp['parent'], np.array(xyz), np.array(quat)


# --- ROS 경계 (geometry_msgs/rclpy는 노드에서만 필요하므로 지연 임포트) ---

def to_pose_array(traj, stride=1):
    """Trajectory → geometry_msgs/PoseArray (g_base 프레임). MoveIt 웨이포인트."""
    from geometry_msgs.msg import Pose, PoseArray
    from mycobot_280_lfd_data.schema import quat_wxyz_to_msg

    frame, xyz, quat = trajectory_to_base(traj, stride)
    msg = PoseArray()
    msg.header.frame_id = frame
    for p, q in zip(xyz, quat):
        pose = Pose()
        pose.position.x, pose.position.y, pose.position.z = (float(v) for v in p)
        qx, qy, qz, qw = quat_wxyz_to_msg(q)
        pose.orientation.x = float(qx)
        pose.orientation.y = float(qy)
        pose.orientation.z = float(qz)
        pose.orientation.w = float(qw)
        msg.poses.append(pose)
    return msg


def _load_trajectory(node):
    """노드 파라미터(csv 또는 library_shape)로 Trajectory를 얻는다."""
    from mycobot_280_lfd_data.schema import load_csv

    csv = node.get_parameter('csv').value
    shape = node.get_parameter('library_shape').value
    if csv:
        return load_csv(csv)
    if shape:
        from mycobot_280_lfd_dmp.library import SkillLibrary
        root = node.get_parameter('library_root').value
        lib = SkillLibrary.load(root) if root else SkillLibrary.load()
        amp_mm = node.get_parameter('amplitude_mm').value
        amp_m = amp_mm / 1000.0 if amp_mm > 0 else None
        return lib.trajectory(shape, amplitude_m=amp_m)
    raise RuntimeError('csv 또는 library_shape 파라미터가 필요합니다')


def main(args=None):
    import rclpy
    from geometry_msgs.msg import PoseArray
    from rclpy.node import Node

    rclpy.init(args=args)
    node = Node('waypoint_converter')
    node.declare_parameter('csv', '')
    node.declare_parameter('library_shape', '')
    node.declare_parameter('library_root', '')
    node.declare_parameter('amplitude_mm', 0.0)
    node.declare_parameter('stride', 1)

    traj = _load_trajectory(node)
    stride = node.get_parameter('stride').value
    msg = to_pose_array(traj, stride)

    xyz = np.array([[p.position.x, p.position.y, p.position.z]
                    for p in msg.poses])
    node.get_logger().info(
        f"'{traj.meta.get('trial_id')}' → {len(msg.poses)} 웨이포인트 "
        f"(frame={msg.header.frame_id}, stride={stride})")
    node.get_logger().info(
        f'  범위[m] x[{xyz[:,0].min():.3f},{xyz[:,0].max():.3f}] '
        f'y[{xyz[:,1].min():.3f},{xyz[:,1].max():.3f}] '
        f'z[{xyz[:,2].min():.3f},{xyz[:,2].max():.3f}]')

    pub = node.create_publisher(PoseArray, '~/waypoints', 1)

    def republish():
        msg.header.stamp = node.get_clock().now().to_msg()
        pub.publish(msg)

    republish()
    node.create_timer(1.0, republish)  # RViz 늦은 구독 대비 저주기 재발행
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
