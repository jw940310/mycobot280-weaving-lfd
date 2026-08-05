"""위빙 궤적 Cartesian 재생 + Planning 성공률 분석 (W5 07.30).

07.29 변환기가 만든 g_base 웨이포인트를 MoveIt `/compute_cartesian_path`에
넣어 관절 궤적으로 풀고, 도달 비율(fraction)을 보고한다. 원하면 결과를
`/execute_trajectory`로 (가상)로봇에 재생한다.

핵심: Cartesian path는 start_state에서 웨이포인트를 '따라간다'. 시작 상태가
첫 웨이포인트와 다르면 fraction이 곧장 떨어지므로, 첫 웨이포인트를
`/compute_ik`로 풀어 start_state로 넣는다.

move_group이 떠 있어야 한다:
  ros2 launch mycobot_280_lfd_moveit_config demo.launch.py        # fake 컨트롤러
  ros2 launch mycobot_280_lfd_moveit_config gazebo_demo.launch.py # Gazebo 물리

  # 단일 재생 (라이브러리 line, 진폭 7mm)
  ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args \
      -p library_shape:=line -p amplitude_mm:=7.0 -p execute:=true
  # 성공률 분석 (여러 shape·진폭, 실행 없이 계획만)
  ros2 run mycobot_280_lfd_replay cartesian_replay --ros-args -p analyze:=true
"""
import sys

import rclpy
from moveit_msgs.srv import GetCartesianPath, GetPositionFK, GetPositionIK
from rclpy.node import Node

from mycobot_280_lfd_data.schema import load_csv, quat_wxyz_to_msg
from .moveit_convert import trajectory_to_base

SUCCESS = 1  # MoveItErrorCodes.SUCCESS


class CartesianReplay(Node):
    """compute_ik + compute_cartesian_path (+ execute_trajectory) 클라이언트."""

    def __init__(self, group, ik_link):
        super().__init__('cartesian_replay')
        self.group = group
        self.ik_link = ik_link
        self.ik = self.create_client(GetPositionIK, '/compute_ik')
        self.cart = self.create_client(GetCartesianPath,
                                       '/compute_cartesian_path')
        self.fk = self.create_client(GetPositionFK, '/compute_fk')
        for cli, name in ((self.ik, '/compute_ik'),
                          (self.cart, '/compute_cartesian_path')):
            if not cli.wait_for_service(timeout_sec=30.0):
                raise RuntimeError(f'{name} 서비스 없음 — move_group이 떠 있나요?')

    def solve_fk(self, joint_names, positions, timeout=5.0):
        """관절값 → TCP(ik_link) 위치 xyz (계획 프레임). 실패면 None.

        재현율 평가에서 계획 해(관절 궤적)를 실제 TCP 경로로 되푼다.
        """
        if not self.fk.wait_for_service(timeout_sec=timeout):
            return None
        req = GetPositionFK.Request()
        req.fk_link_names = [self.ik_link]
        req.robot_state.joint_state.name = list(joint_names)
        req.robot_state.joint_state.position = list(positions)
        res = self._spin_until(self.fk.call_async(req), timeout)
        if res is None or res.error_code.val != SUCCESS or not res.pose_stamped:
            return None
        p = res.pose_stamped[0].pose.position
        return (p.x, p.y, p.z)

    def _spin_until(self, fut, timeout):
        rclpy.spin_until_future_complete(self, fut, timeout_sec=timeout)
        return fut.result() if fut.done() else None

    def solve_ik(self, frame, xyz, quat_wxyz, timeout=5.0):
        """첫 웨이포인트 IK → RobotState(start_state용) 또는 None."""
        req = GetPositionIK.Request()
        req.ik_request.group_name = self.group
        req.ik_request.ik_link_name = self.ik_link
        req.ik_request.pose_stamped.header.frame_id = frame
        p = req.ik_request.pose_stamped.pose
        p.position.x, p.position.y, p.position.z = (float(v) for v in xyz)
        qx, qy, qz, qw = quat_wxyz_to_msg(quat_wxyz)
        p.orientation.x, p.orientation.y, p.orientation.z, p.orientation.w = (
            float(qx), float(qy), float(qz), float(qw))
        req.ik_request.timeout.sec = 2
        res = self._spin_until(self.ik.call_async(req), timeout)
        if res is None or res.error_code.val != SUCCESS:
            return None
        return res.solution

    def plan_cartesian(self, frame, poses, start_state, eef_step,
                       jump_threshold, avoid_collisions, timeout=30.0):
        """compute_cartesian_path → (fraction, solution, error_code)."""
        req = GetCartesianPath.Request()
        req.header.frame_id = frame
        req.group_name = self.group
        req.link_name = self.ik_link
        req.waypoints = poses
        req.max_step = eef_step
        req.jump_threshold = jump_threshold
        req.avoid_collisions = avoid_collisions
        if start_state is not None:
            req.start_state = start_state
        res = self._spin_until(self.cart.call_async(req), timeout)
        if res is None:
            return 0.0, None, None
        return res.fraction, res.solution, res.error_code.val

    def current_joint_state(self, timeout=5.0):
        """/joint_states 한 개를 받아온다 (재생 시작점 램프용)."""
        from sensor_msgs.msg import JointState
        box = {}
        sub = self.create_subscription(
            JointState, '/joint_states', lambda m: box.setdefault('msg', m), 10)
        end = self.get_clock().now().nanoseconds * 1e-9 + timeout
        while 'msg' not in box and \
                self.get_clock().now().nanoseconds * 1e-9 < end:
            rclpy.spin_once(self, timeout_sec=0.1)
        self.destroy_subscription(sub)
        return box.get('msg')

    def execute(self, solution, controller_topic):
        """관절 궤적을 컨트롤러 토픽에 직접 발행해 재생. 성공 여부 반환.

        궤적은 첫 웨이포인트 q0에서 시작하는데 로봇은 보통 home에 있어, 현재
        상태를 궤적 앞에 램프로 이어붙인다. 리드인 덕에 q0 속도가 ≈0이라 램프
        이음매가 매끄럽다.

        move_group의 /execute_trajectory 액션은 이 mock_components 구성에서
        SUCCESS를 반환하면서도 실제로는 관절을 안 움직인다(컨트롤러가 goal
        도달을 보고하나 /joint_states 불변). 그래서 JointTrajectoryController의
        토픽 인터페이스(/<controller>/joint_trajectory)에 직접 발행한다 — 이
        경로는 mock 하드웨어 상태를 확실히 갱신함을 관절 기록으로 확인했다
        (베이스 관절이 ±0.13rad로 위빙 진동).
        """
        from trajectory_msgs.msg import JointTrajectory

        js = self.current_joint_state()
        if js is not None:
            prepend_current_state(solution, js)
        jt = solution.joint_trajectory

        pub = self.create_publisher(JointTrajectory, controller_topic, 10)
        for _ in range(50):                       # 컨트롤러 구독 붙을 때까지
            if pub.get_subscription_count() > 0:
                break
            rclpy.spin_once(self, timeout_sec=0.1)
        if pub.get_subscription_count() == 0:
            self.get_logger().warn(f'{controller_topic} 구독자 없음')
            return False
        pub.publish(jt)

        last = jt.points[-1].time_from_start
        end = self.get_clock().now().nanoseconds * 1e-9 + \
            last.sec + last.nanosec * 1e-9 + 0.5
        while self.get_clock().now().nanoseconds * 1e-9 < end:
            rclpy.spin_once(self, timeout_sec=0.05)
        return True


def time_parameterize(solution, duration, min_dt=1e-3):
    """관절점에 시간·속도를 매긴다. compute_cartesian_path는 기하 경로만 주므로
    (전 점 t=0) 여기서 시간을 넣어야 컨트롤러가 받는다.

    관절공간 누적 호길이에 비례해 [0, duration]으로 시간을 분배한다 — 등속에
    가까워 위빙 속도를 대략 보존한다. 정지 구간(리드인 등 이동량 0)은 시간이
    안 늘어 min_dt로 강제 증가시킨다(엄격 증가 요구 충족, dwell은 압축됨).
    duration을 줄이면 전체가 빨라진다(속도 스케일). 관절 속도는 중앙차분으로
    넣고 양 끝은 0으로 둔다(부드러운 시작/정지).
    """
    import numpy as np
    from builtin_interfaces.msg import Duration

    pts = solution.joint_trajectory.points
    q = np.array([p.positions for p in pts])
    cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(q, axis=0),
                                                          axis=1))])
    times = (np.arange(len(pts)) * min_dt if cum[-1] < 1e-9
             else duration * cum / cum[-1])
    for i in range(1, len(times)):
        if times[i] <= times[i - 1]:
            times[i] = times[i - 1] + min_dt

    vel = np.zeros_like(q)
    if len(pts) > 2:
        dt2 = (times[2:] - times[:-2])[:, None]
        vel[1:-1] = (q[2:] - q[:-2]) / dt2   # 내부는 중앙차분, 양 끝은 0
    for p, t, v in zip(pts, times, vel):
        p.time_from_start = Duration(sec=int(t), nanosec=int((t % 1) * 1e9))
        p.velocities = list(v)
    return solution


def trajectory_dynamics(solution, dt=0.02):
    """궤적의 최대 관절속도[rad/s]·가속도[rad/s²]와 각각의 관절 인덱스.

    원 궤적은 아크길이로 시간을 매겨 dt가 불균일하다(리드인 구간은 아주 작음).
    그 위에서 바로 유한차분하면 작은 dt에서 가속도가 폭발하므로, 균일 시간
    격자로 리샘플링한 뒤 np.gradient로 잰다.
    """
    import numpy as np
    pts = solution.joint_trajectory.points
    q = np.array([p.positions for p in pts])
    ts = np.array([p.time_from_start.sec + p.time_from_start.nanosec * 1e-9
                   for p in pts])
    if ts[-1] <= ts[0] or len(pts) < 3:
        return 0.0, 0, 0.0, 0
    grid = np.arange(ts[0], ts[-1], dt)
    qi = np.column_stack([np.interp(grid, ts, q[:, j])
                          for j in range(q.shape[1])])
    v = np.gradient(qi, dt, axis=0)
    a = np.gradient(v, dt, axis=0)
    return (float(np.abs(v).max()), int(np.abs(v).max(axis=0).argmax()),
            float(np.abs(a).max()), int(np.abs(a).max(axis=0).argmax()))


def read_joint_limits():
    """joint_limits.yaml에서 (max_velocity, max_acceleration) 반환.

    전 관절 동일 값이라 스칼라로 돌린다. 파일이 없으면 URDF 관례 기본값.
    """
    import os
    import yaml
    from ament_index_python.packages import get_package_share_directory
    try:
        path = os.path.join(
            get_package_share_directory('mycobot_280_lfd_moveit_config'),
            'config', 'joint_limits.yaml')
        limits = yaml.safe_load(open(path, encoding='utf-8'))['joint_limits']
        j = next(iter(limits.values()))
        return float(j['max_velocity']), float(j['max_acceleration'])
    except (OSError, KeyError, StopIteration):
        return 2.0944, 2.5


def prepend_current_state(solution, current_js, ramp_s=2.0):
    """현재 관절상태를 궤적 맨 앞에 t=0으로 삽입하고 기존 점들을 ramp_s만큼 민다.

    home→q0 이동을 ramp_s초에 걸쳐 만들어 execute_trajectory의 시작점 검사를
    통과시킨다. 관절 순서는 이름으로 매핑한다(그리퍼 등 그룹 외 관절은 무시).
    """
    from builtin_interfaces.msg import Duration
    from trajectory_msgs.msg import JointTrajectoryPoint

    jt = solution.joint_trajectory
    pos = [current_js.position[current_js.name.index(n)] for n in jt.joint_names]
    for pt in jt.points:
        t = pt.time_from_start.sec + pt.time_from_start.nanosec * 1e-9 + ramp_s
        pt.time_from_start = Duration(sec=int(t), nanosec=int((t % 1) * 1e9))
    p0 = JointTrajectoryPoint()
    p0.positions = pos
    p0.velocities = [0.0] * len(jt.joint_names)
    p0.time_from_start = Duration(sec=0, nanosec=0)
    jt.points.insert(0, p0)
    return solution


def to_ros_poses(frame, xyz, quat):
    """(xyz, quat_wxyz) 배열 → geometry_msgs/Pose 리스트."""
    from geometry_msgs.msg import Pose
    poses = []
    for p, q in zip(xyz, quat):
        pose = Pose()
        pose.position.x, pose.position.y, pose.position.z = (float(v) for v in p)
        qx, qy, qz, qw = quat_wxyz_to_msg(q)
        pose.orientation.x, pose.orientation.y = float(qx), float(qy)
        pose.orientation.z, pose.orientation.w = float(qz), float(qw)
        poses.append(pose)
    return poses


def load_trajectory(node, params):
    """csv 또는 library_shape 파라미터로 Trajectory를 얻는다."""
    if params['csv']:
        return load_csv(params['csv'])
    if params['library_shape']:
        from mycobot_280_lfd_dmp.library import SkillLibrary
        lib = SkillLibrary.load()
        amp = params['amplitude_mm']
        return lib.trajectory(params['library_shape'],
                              amplitude_m=amp / 1000.0 if amp > 0 else None)
    raise RuntimeError('csv 또는 library_shape 파라미터가 필요합니다')


def plan_one(node, traj, params):
    """한 궤적을 계획해 (fraction, solution, n_wp) 반환. 시작 IK 실패면 fraction<0."""
    frame, xyz, quat = trajectory_to_base(traj, params['stride'])
    start = node.solve_ik(frame, xyz[0], quat[0])
    if start is None:
        return -1.0, None, len(xyz)   # 첫 점 도달 불가
    poses = to_ros_poses(frame, xyz, quat)
    fraction, solution, _ = node.plan_cartesian(
        frame, poses, start, params['eef_step'], params['jump_threshold'],
        params['avoid_collisions'])
    if solution is not None and fraction > 0.0:
        # 속도 스케일: base 재생시간(위빙 원본 timing)을 speed_scale로 나눈다.
        # 1.0=원본, 2.0=2배 빠름, 0.5=절반 속도(검증용).
        speed_scale = params.get('speed_scale', 1.0) or 1.0
        time_parameterize(solution, float(traj.t[-1]) / speed_scale)
    return fraction, solution, len(poses)


def offset_traj(traj, dx=0.0, dz=0.0):
    """궤적 전체를 x/z로 평행이동한 사본 (충돌·도달성 실험용)."""
    from mycobot_280_lfd_data.schema import Trajectory
    d = traj.data.copy()
    d[:, 1] += dx   # x 컬럼
    d[:, 3] += dz   # z 컬럼
    return Trajectory(meta=dict(traj.meta), data=d)


def safety_demo(node, params):
    """충돌 회피 + IK/특이점 회피 전략을 실증한다.

    (A) 작업물 충돌객체를 씬에 넣고 위빙을 시편 속으로 낮추면 fraction이 0으로
        떨어진다(관통 궤적 거부). 작업물이 없으면 같은 궤적이 100%.
    (B) 심을 로봇에서 멀리 밀면 fraction<1(작업공간 경계·특이점) → 첫점 IK
        실패(도달 불가)로 이어진다 — 파이프라인이 감지해 실행을 거부한다.
    """
    from .scene import apply_workpiece
    from mycobot_280_lfd_dmp.library import SkillLibrary

    lib = SkillLibrary.load()
    base = lib.trajectory('line', amplitude_m=0.005)

    print('\n[A] 충돌 회피 — 위빙을 시편 속으로 낮출 때 (avoid_collisions=True)')
    print(f'{"TCP 시편위[mm]":>14s} {"작업물없음":>10s} {"작업물있음":>10s}')
    for dz_mm in (8, 4, 0, -4):
        traj = offset_traj(base, dz=(dz_mm - 8) / 1000.0)  # 0mm dz=8mm standoff
        apply_workpiece(node, add=False)
        f_no, _, _ = plan_one(node, traj, params)
        apply_workpiece(node, add=True)
        f_yes, _, _ = plan_one(node, traj, params)
        print(f'{dz_mm:>14d} {f_no * 100:>9.0f}% {f_yes * 100:>9.0f}%'
              + ('   <- 관통 거부' if f_no > 0.9 and f_yes < 0.1 else ''))

    print('\n[B] IK/특이점 회피 — 심을 +x로 밀 때 (도달성)')
    apply_workpiece(node, add=False)
    print(f'{"심 +x[mm]":>10s} {"fraction":>10s}   판정')
    for dx_mm in (0, 60, 120, 150, 180):
        traj = offset_traj(base, dx=dx_mm / 1000.0)
        frac, _, _ = plan_one(node, traj, params)
        if frac < 0:
            verdict = '첫점 IK 실패 → 실행 거부'
        elif frac < 0.99:
            verdict = '부분 도달(경계/특이점) → 실행 거부'
        else:
            verdict = '전구간 도달'
        cell = 'IK실패' if frac < 0 else f'{frac * 100:.1f}%'
        print(f'{dx_mm:>10d} {cell:>10s}   {verdict}')
    return 0


def tuning_demo(node, params):
    """속도 스케일 튜닝 — 스케일별 재생시간·최대 관절속도를 관절 한계 대비 표시.

    위빙 timing(DMP 원본)을 speed_scale로 나눠 빠르게/느리게 만든다. 관절
    속도는 스케일에 비례하므로, 속도 한계를 지키는 최대 안전 스케일을 권고한다.
    (가속도는 성긴 기하 경로의 유한차분이라 스파이크가 커 신뢰 지표가 못 됨 —
    실효 가속도는 컨트롤러 보간과 eef_step 밀도에 달렸으므로 여기선 안 건다.)
    """
    from mycobot_280_lfd_dmp.library import SkillLibrary

    vlim, _ = read_joint_limits()
    lib = SkillLibrary.load()
    traj = lib.trajectory('line', amplitude_m=0.008)
    frac, sol, _ = plan_one(node, traj, {**params, 'speed_scale': 1.0})
    if frac < 0 or sol is None:
        node.get_logger().error('튜닝 기준 궤적 계획 실패')
        return 1
    base_dur = float(traj.t[-1])

    print(f'\n[속도 스케일 튜닝] 관절 속도 한계 {vlim:.3f} rad/s '
          f'(base 재생 {base_dur:.2f}s)')
    print(f'{"scale":>6s} {"재생[s]":>8s} {"최대관절속도":>16s}  판정')
    v1 = 0.0
    for scale in (0.5, 1.0, 2.0, 4.0, 6.0, 8.0):
        time_parameterize(sol, base_dur / scale)
        vmax, vj, _, _ = trajectory_dynamics(sol)
        if scale == 1.0:
            v1 = vmax
        vpc = vmax / vlim * 100
        print(f'{scale:>6.2f} {base_dur / scale:>8.2f} '
              f'{vmax:>8.3f} rad/s ({vpc:>4.0f}%)  '
              f'{"OK" if vpc <= 100 else "속도 한계 초과"}')

    s_vel = vlim / v1 if v1 > 0 else float('inf')  # v ∝ scale
    print(f'\n권고: 최대 안전 스케일 ≈ {s_vel:.1f}× (속도 한계). 검증엔 '
          f'0.5×(느림), 시연엔 1~2×. 원본(1×)은 한계의 {v1 / vlim * 100:.0f}%로 여유.')
    return 0


def run_analysis(node, params):
    """여러 shape·진폭으로 계획해 성공률(fraction) 표를 출력."""
    from mycobot_280_lfd_dmp.library import SkillLibrary
    lib = SkillLibrary.load()
    amps_mm = [0.0, 3.0, 5.0, 8.0]   # 0=정본 진폭
    print(f'\n[Planning 성공률] eef_step={params["eef_step"] * 1000:.0f}mm, '
          f'avoid_collisions={params["avoid_collisions"]}, group={node.group}')
    print(f'{"shape":10s} ' + ' '.join(f'A={a:g}mm' for a in amps_mm))
    all_ok = True
    for shape in lib.shapes:
        cells = []
        for amp in amps_mm:
            traj = lib.trajectory(shape, amplitude_m=amp / 1000.0 if amp else None)
            frac, _, _ = plan_one(node, traj, params)
            cells.append('IK실패' if frac < 0 else f'{frac * 100:5.1f}%')
            all_ok = all_ok and frac >= 0.99
        print(f'{shape:10s} ' + '  '.join(f'{c:>6s}' for c in cells))
    print('전 조건 fraction≥99% ' + ('통과' if all_ok else '일부 미달'))
    return 0 if all_ok else 1


def main(args=None):
    rclpy.init(args=args)
    node = Node('cartesian_replay_params')
    for name, default in (('csv', ''), ('library_shape', ''),
                          ('amplitude_mm', 0.0), ('stride', 4),
                          ('eef_step', 0.002), ('jump_threshold', 0.0),
                          ('avoid_collisions', True), ('execute', False),
                          ('analyze', False), ('safety_demo', False),
                          ('tuning_demo', False), ('speed_scale', 1.0),
                          ('add_workpiece', True), ('min_fraction', 0.99),
                          ('group', 'arm'), ('ik_link', 'joint6_flange'),
                          ('controller_topic',
                           '/arm_controller/joint_trajectory')):
        node.declare_parameter(name, default)
    params = {n: node.get_parameter(n).value for n in
              ('csv', 'library_shape', 'amplitude_mm', 'stride', 'eef_step',
               'jump_threshold', 'avoid_collisions', 'speed_scale')}
    group = node.get_parameter('group').value
    ik_link = node.get_parameter('ik_link').value
    do_exec = node.get_parameter('execute').value
    do_analyze = node.get_parameter('analyze').value
    do_safety = node.get_parameter('safety_demo').value
    do_tuning = node.get_parameter('tuning_demo').value
    add_workpiece = node.get_parameter('add_workpiece').value
    min_fraction = node.get_parameter('min_fraction').value
    controller_topic = node.get_parameter('controller_topic').value
    node.destroy_node()

    replay = CartesianReplay(group, ik_link)
    try:
        if do_tuning:
            return tuning_demo(replay, params)
        if do_safety:
            return safety_demo(replay, params)
        if do_analyze:
            return run_analysis(replay, params)

        # 충돌 회피: 작업물을 계획 씬에 넣어야 시편/작업대 충돌을 실제로 피한다
        if add_workpiece:
            from .scene import apply_workpiece
            apply_workpiece(replay)

        traj = load_trajectory(replay, params)
        frac, solution, n_wp = plan_one(replay, traj, params)
        # IK/특이점 회피: 첫점 도달 불가 또는 계획 미완이면 실행하지 않는다
        if frac < 0:
            replay.get_logger().error('첫 웨이포인트 IK 실패 — 도달 불가 배치, 실행 거부')
            return 1
        replay.get_logger().info(
            f"'{traj.meta.get('trial_id')}' {n_wp} 웨이포인트 → "
            f"fraction {frac * 100:.1f}%, solution "
            f"{len(solution.joint_trajectory.points)} 관절점")
        if frac < min_fraction:
            replay.get_logger().error(
                f'계획 미완({frac * 100:.1f}% < {min_fraction * 100:.0f}%) — '
                f'충돌/작업공간 경계/특이점 가능성, 실행 거부')
            return 1
        # 속도 스케일 튜닝: 최대 관절속도가 한계를 넘으면 실행 거부
        vmax, _, _, _ = trajectory_dynamics(solution)
        vlim, _ = read_joint_limits()
        replay.get_logger().info(
            f'speed_scale={params["speed_scale"]}: 최대 관절속도 {vmax:.3f} '
            f'rad/s ({vmax / vlim * 100:.0f}% 한계)')
        if vmax > vlim:
            replay.get_logger().error(
                'speed_scale이 관절 속도 한계 초과 — 낮추고 재시도 '
                '(tuning_demo로 안전 스케일 확인)')
            return 1
        if do_exec and solution is not None:
            ok = replay.execute(solution, controller_topic)
            replay.get_logger().info('재생 ' + ('완료' if ok else '실패'))
        return 0
    finally:
        replay.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    sys.exit(main())
