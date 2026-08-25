"""위빙 시연 시뮬레이션 노드 — RViz 에서 팔이 위빙하는 것을 본다.

  ros2 launch nar_scribe_arm_sim weave_sim.launch.py
  ros2 launch nar_scribe_arm_sim weave_sim.launch.py position:=3G shape:=zigzag

하는 일은 넷이다.
  1. 작업물 프레임에서 위빙 궤적을 만든다 (weave.generate — 스키마 v1).
  2. 작업물을 팔 앞 어디에 놓을지 정한다 (weave.place_seam).
  3. 궤적 전체를 IK 로 풀어 관절 궤적을 만든다.
  4. /joint_states 로 재생하고, 작업물과 궤적을 마커로 그린다.

이 팔은 수동이므로 이것은 구동 시뮬레이션이 아니다. "용접사가 이렇게
위빙했다면 관절 7개가 어떻게 돌았겠는가" 를 그리는 것이고, 그래서 컨트롤러도
Gazebo 도 없이 joint_state_publisher 자리에 이 노드가 들어간다.

기동할 때 관절 여유·조건수·공진 여유를 요약해 찍는다. 그 숫자들이 수용
시험 4·4d 의 판정 대상이고, 전수 판정은 다음으로 따로 돈다:
  ros2 run nar_scribe_arm_sim weave_acceptance
"""
import math
import sys
from pathlib import Path

import numpy as np
import rclpy
from geometry_msgs.msg import Point, PoseStamped, TransformStamped
from nav_msgs.msg import Path as PathMsg
from rclpy.node import Node
from rclpy.qos import QoSDurabilityPolicy, QoSProfile
from sensor_msgs.msg import JointState
from std_msgs.msg import ColorRGBA
from tf2_ros import StaticTransformBroadcaster
from visualization_msgs.msg import Marker, MarkerArray

from mycobot_280_lfd_data.schema import save_csv

from . import weave as W
from .kinematics import build_chain, matrix_to_quat_wxyz

WORKPIECE_FRAME = 'weld_workpiece'
BASE_FRAME = 'base'
LATCH = QoSProfile(depth=1, durability=QoSDurabilityPolicy.TRANSIENT_LOCAL)


class WeaveSim(Node):
    """위빙 시연을 풀어 /joint_states 로 재생한다."""

    def __init__(self):
        super().__init__('weave_sim')
        p = self.declare_parameter
        p('shape', 'line')
        p('weld_position', '1G')
        p('amplitude_mm', 4.0)
        p('frequency_hz', 1.5)
        p('speed_mmps', 5.0)
        p('seam_length_mm', 200.0)
        p('standoff_mm', 20.0)
        p('drag_deg', 15.0)
        p('work_deg', 0.0)
        p('azimuth_deg', 0.0)
        p('max_radius_m', 0.0)         # 0 이면 사용 반경(1,246 mm)
        p('sample_rate_hz', 100.0)
        p('lead_in_s', 0.5)
        p('hand_noise_mm', 0.0)
        p('hand_wobble_deg', 0.0)
        p('seed', 42)
        p('flex', True)                # 링크 휨(구조 응답) 반영
        p('encoder', True)             # 인코더 등급 오차 반영
        p('rate_hz', 50.0)             # 재생 발행 주기
        p('speed_scale', 1.0)          # 1 이면 실시간
        p('loop', True)
        p('csv_out', '')               # 비우면 저장 안 함

        g = self.get_parameter
        self.cfg = W.WeaveConfig(
            shape=g('shape').value,
            position=g('weld_position').value,
            amplitude=g('amplitude_mm').value / 1000.0,
            frequency=g('frequency_hz').value,
            speed=g('speed_mmps').value / 1000.0,
            seam_length=g('seam_length_mm').value / 1000.0,
            standoff=g('standoff_mm').value / 1000.0,
            sample_rate=g('sample_rate_hz').value,
            drag_deg=g('drag_deg').value,
            work_deg=g('work_deg').value,
            azimuth_deg=g('azimuth_deg').value,
            max_radius=(g('max_radius_m').value or None),
            lead_in=g('lead_in_s').value,
            hand_noise_m=g('hand_noise_mm').value / 1000.0,
            hand_wobble_deg=g('hand_wobble_deg').value,
            seed=g('seed').value)

        self.chain = build_chain()
        self.get_logger().info(
            f'{self.cfg.position} · {self.cfg.shape} · '
            f'A {self.cfg.amplitude * 1000:.1f} mm · '
            f'f {self.cfg.frequency:.2f} Hz — 작업물 배치와 관절 궤적을 푸는 중')
        self.demo = W.simulate(
            self.chain, self.cfg, np.random.default_rng(g('seed').value),
            flex=g('flex').value, encoder=g('encoder').value)
        self.place = self.demo.place
        self.traj = self.demo.traj
        self.Q = self.demo.Q_read
        self.diag = self.demo.diag
        R_w = self.place.rotation
        self.P_cmd = self.place.origin + self.traj.positions @ R_w.T
        self.P_fk = self.place.origin + self.demo.P_meas @ R_w.T
        self._report()
        self._save_csv()

        self.js_pub = self.create_publisher(JointState, '/joint_states', 10)
        self.mark_pub = self.create_publisher(
            MarkerArray, '~/workpiece', LATCH)
        self.cmd_pub = self.create_publisher(PathMsg, '~/weave_path', LATCH)
        self.trace_pub = self.create_publisher(PathMsg, '~/torch_trace', 10)
        self.static_tf = StaticTransformBroadcaster(self)
        self._publish_scene()

        self.t0 = self.get_clock().now()
        self.trace = PathMsg()
        self.trace.header.frame_id = BASE_FRAME
        self.loop = g('loop').value
        self.scale = max(g('speed_scale').value, 1e-3)
        self.create_timer(1.0 / g('rate_hz').value, self.tick)

    # ── 보고 ────────────────────────────────────────────────────
    def _report(self):
        d, ch, log = self.diag, self.chain, self.get_logger()
        pl = self.place
        f_n = W.resonance_hz(pl.radius)
        log.info(
            f'작업물 배치 — 반경 {pl.radius * 1000:.0f} mm · '
            f'고도각 {pl.elevation_deg:+.0f}° · 조건수 {pl.cond:.1f} · 원점 '
            f'({pl.origin[0]:.3f}, {pl.origin[1]:.3f}, {pl.origin[2]:.3f}) m')
        log.info(
            f'IK — 실패 {d["n_fail"]}/{len(self.Q)} · '
            f'위치 잔차 최대 {d["err_p"].max() * 1e6:.1f} µm · '
            f'공구축 잔차 최대 {math.degrees(d["err_r"].max()) * 3600:.0f}″')
        worst = np.inf
        for i, name in enumerate(ch.joint_names):
            gap = math.degrees(min((self.Q[:, i] - ch.lower[i]).min(),
                                   (ch.upper[i] - self.Q[:, i]).min()))
            worst = min(worst, gap)
            log.info(
                f'  {name:20s} {math.degrees(self.Q[:, i].min()):+7.1f} ~ '
                f'{math.degrees(self.Q[:, i].max()):+7.1f}°  '
                f'한계까지 {gap:6.1f}°')
        log.info(
            f'조건수 {d["cond"].min():.1f}~{d["cond"].max():.1f} '
            f'(수용 시험 4d 합격선 {W.COND_LIMIT:.0f}) · '
            f'1차 공진 {f_n:.1f} Hz = 위빙의 {f_n / self.cfg.frequency:.1f}배')
        try:
            from mycobot_280_lfd_dmp.weave_params import extract_arrays
            lead = self.traj.meta.get('lead_in_s')
            got = extract_arrays(self.traj.t, self.demo.P_meas, lead)
            err = ((got.amplitude_m - self.cfg.amplitude)
                   / self.cfg.amplitude * 100.0)
            log.info(
                f'되뽑은 위빙 — A {got.amplitude_m * 1000:.3f} mm '
                f'(주입 {self.cfg.amplitude * 1000:.3f}, 오차 {err:+.2f} % · '
                f'수용 시험 4 합격선 {W.AMPLITUDE_TOL * 100:.0f} %) · '
                f'f {got.frequency_hz:.3f} Hz')
        except (ImportError, ValueError) as e:
            log.warn(f'위빙 파라미터를 되뽑지 못했다: {e}')
        if pl.radius > W.USABLE_RADIUS_M:
            log.warn(f'반경이 사용 반경 {W.USABLE_RADIUS_M * 1000:.0f} mm 를 '
                     f'넘는다 — 위빙 대역이 공진에 물린다')
        if d['cond'].max() > W.COND_LIMIT:
            log.warn('조건수가 4d 합격선을 넘는 구간이 있다')
        if worst < 1.0:
            log.warn('한계에서 1° 안으로 붙는 관절이 있다 — 배치를 바꿀 것')

    def _save_csv(self):
        """인코더가 기록했을 궤적을 스키마 v1 로 남긴다 — 참값이 아니라.

        캡처 리그가 실제로 내놓을 파일이 그것이고, 그래야 재생측 파이프라인
        (DMP 학습 · extract_weave_params)이 이 팔을 실제로 태워 본 셈이 된다.
        """
        out = self.get_parameter('csv_out').value
        if not out:
            return
        path = Path(out).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        save_csv(W.recorded_trajectory(self.demo, trial_id=path.stem), path)
        self.get_logger().info(f'기록 궤적 저장: {path}')

    # ── 씬 ──────────────────────────────────────────────────────
    def _publish_scene(self):
        tf = TransformStamped()
        tf.header.stamp = self.get_clock().now().to_msg()
        tf.header.frame_id = BASE_FRAME
        tf.child_frame_id = WORKPIECE_FRAME
        tf.transform.translation.x = float(self.place.origin[0])
        tf.transform.translation.y = float(self.place.origin[1])
        tf.transform.translation.z = float(self.place.origin[2])
        qw, qx, qy, qz = matrix_to_quat_wxyz(self.place.rotation)
        tf.transform.rotation.w = float(qw)
        tf.transform.rotation.x = float(qx)
        tf.transform.rotation.y = float(qy)
        tf.transform.rotation.z = float(qz)
        self.static_tf.sendTransform(tf)

        L = self.cfg.seam_length
        plate = Marker()
        plate.header.frame_id = WORKPIECE_FRAME
        plate.ns, plate.id, plate.type = 'workpiece', 0, Marker.CUBE
        plate.action = Marker.ADD
        plate.scale.x, plate.scale.y, plate.scale.z = L * 1.4, 0.12, 0.012
        plate.pose.position.z = -0.006      # 상면이 z=0 이 되도록 내린다
        plate.pose.orientation.w = 1.0
        plate.color = ColorRGBA(r=0.42, g=0.45, b=0.48, a=1.0)

        seam = Marker()
        seam.header.frame_id = WORKPIECE_FRAME
        seam.ns, seam.id, seam.type = 'workpiece', 1, Marker.LINE_STRIP
        seam.action = Marker.ADD
        seam.scale.x = 0.002
        seam.pose.orientation.w = 1.0
        seam.color = ColorRGBA(r=0.95, g=0.62, b=0.15, a=1.0)
        for x in (-L / 2.0, L / 2.0):
            seam.points.append(Point(x=x, y=0.0, z=0.0005))
        self.mark_pub.publish(MarkerArray(markers=[plate, seam]))

        cmd = PathMsg()
        cmd.header.frame_id = BASE_FRAME
        cmd.header.stamp = self.get_clock().now().to_msg()
        for xyz in self.P_cmd:
            ps = PoseStamped()
            ps.header.frame_id = BASE_FRAME
            ps.pose.position.x, ps.pose.position.y, ps.pose.position.z = (
                float(xyz[0]), float(xyz[1]), float(xyz[2]))
            ps.pose.orientation.w = 1.0
            cmd.poses.append(ps)
        self.cmd_pub.publish(cmd)

    # ── 재생 ────────────────────────────────────────────────────
    def tick(self):
        now = self.get_clock().now()
        elapsed = (now - self.t0).nanoseconds * 1e-9 * self.scale
        t_end = float(self.traj.t[-1])
        if elapsed > t_end:
            if not self.loop:
                elapsed = t_end
            else:
                self.t0 = now
                elapsed = 0.0
                self.trace.poses.clear()
        i = int(np.searchsorted(self.traj.t, elapsed))
        i = min(max(i, 0), len(self.Q) - 1)

        js = JointState()
        js.header.stamp = now.to_msg()
        js.name = list(self.chain.joint_names)
        js.position = [float(v) for v in self.Q[i]]
        self.js_pub.publish(js)

        ps = PoseStamped()
        ps.header.frame_id = BASE_FRAME
        ps.header.stamp = js.header.stamp
        ps.pose.position.x = float(self.P_fk[i][0])
        ps.pose.position.y = float(self.P_fk[i][1])
        ps.pose.position.z = float(self.P_fk[i][2])
        ps.pose.orientation.w = 1.0
        self.trace.header.stamp = js.header.stamp
        self.trace.poses.append(ps)
        self.trace_pub.publish(self.trace)


def main(args=None):
    rclpy.init(args=args)
    try:
        node = WeaveSim()
    except (ValueError, RuntimeError) as e:
        print(f'위빙 시뮬레이션을 시작할 수 없다: {e}', file=sys.stderr)
        rclpy.shutdown()
        return 1
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
