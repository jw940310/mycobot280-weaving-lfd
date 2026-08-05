"""위빙 형태 재현율 정량 평가 (W6 08.05).

파이프라인 끝단이 의도한 위빙을 얼마나 충실히 재현하는지 잰다. 의도 위빙
(DMP 궤적)을 Cartesian으로 계획한 해(관절 궤적)를 FK로 되풀어 '실제 TCP
경로'를 얻고, 둘을 workpiece 프레임·심(seam) 좌표계에서 비교한다.

  ros2 launch mycobot_280_lfd_moveit_config demo.launch.py rviz:=false
  ros2 run mycobot_280_lfd_replay evaluate_reproduction

지표:
  진폭 재현율   실제 위빙 진폭 / 의도 진폭 [%]
  위치 RMSE     TCP 위치 오차 [mm] — 정규화 호길이로 정렬해 비교
  횡 RMSE       심-수직(위빙) 성분 오차 [mm] — 위빙 형태의 직접 오차

정렬은 정규화 누적 호길이로 한다(단조라 crescent의 비단조 travel에도 강건).
시간 기반 주파수는 안 쓴다 — FK 실제 경로엔 독립적 timing이 없어 아티팩트가
크고, 같은 심·웨이포인트를 따라가므로 주기 수는 정의상 보존된다.

계획 해는 웨이포인트(=의도 TCP)를 따라가므로 재현율은 변환·IK·Cartesian
보간의 기하 충실도를 반영한다(mock 하드웨어는 명령=상태라 실행오차 0).
"""
import sys

import numpy as np
import rclpy

from mycobot_280_lfd_dmp.library import SkillLibrary
from mycobot_280_lfd_dmp.weave_params import seam_frame
from .cartesian_replay import CartesianReplay, plan_one
from .moveit_convert import rot_from_rpy


def to_workpiece(xyz_base, wp):
    """g_base 위치 → workpiece 프레임 (R(rpy)ᵀ·(p - xyz))."""
    R = rot_from_rpy(np.asarray(wp['rpy'], float))
    return (np.asarray(xyz_base, float) - np.asarray(wp['xyz'], float)) @ R


def resample_arclength(xyz, n=200):
    """경로를 정규화 누적 호길이 [0,1] 격자 n점으로 리샘플 (단조 정렬)."""
    d = np.concatenate([[0.0], np.cumsum(
        np.linalg.norm(np.diff(xyz, axis=0), axis=1))])
    if d[-1] < 1e-12:
        return np.repeat(xyz[:1], n, axis=0)
    d /= d[-1]
    grid = np.linspace(0.0, 1.0, n)
    return np.column_stack([np.interp(grid, d, xyz[:, k]) for k in range(3)])


def lateral_amplitude_mm(xyz):
    """심-수직(위빙) 성분의 반진폭 [mm] (백분위 기반, 강건)."""
    u, v, _ = seam_frame(np.arange(len(xyz)), xyz)
    w = (xyz[:, :2] - xyz[0, :2]) @ v
    lo, hi = np.percentile(w, (2.5, 97.5))
    return (hi - lo) / 2.0 * 1000, u, v


def evaluate_shape(node, shape):
    """한 shape의 재현율 지표 dict. 계획 실패면 None."""
    lib = SkillLibrary.load()
    intended = lib.trajectory(shape)
    wp = intended.meta['workpiece']

    params = dict(csv='', library_shape='', amplitude_mm=0.0, stride=3,
                  eef_step=0.002, jump_threshold=0.0, avoid_collisions=False,
                  speed_scale=1.0)
    frac, sol, _ = plan_one(node, intended, params)
    if frac < 0.99 or sol is None:
        return None

    # 계획 해(관절) → FK → 실제 TCP(g_base) → workpiece 프레임
    jt = sol.joint_trajectory
    actual = np.array([xyz for pt in jt.points
                       if (xyz := node.solve_fk(jt.joint_names,
                                                pt.positions)) is not None])
    actual = np.array([to_workpiece(a, wp) for a in actual])
    ideal = intended.positions

    # 정규화 호길이로 정렬해 위치 RMSE (리드인은 호길이 0이라 자연 제거)
    ir = resample_arclength(ideal)
    ar = resample_arclength(actual)
    pos_rmse = float(np.sqrt(np.mean(np.sum((ar - ir) ** 2, axis=1)))) * 1000

    # 횡 RMSE: 의도 심 좌표계에서 위빙(수직) 성분 오차
    amp_i, u, v = lateral_amplitude_mm(ideal)
    amp_a, _, _ = lateral_amplitude_mm(actual)
    lateral_rmse = float(np.sqrt(np.mean(
        (((ar - ir)[:, :2]) @ v) ** 2))) * 1000

    return {
        'amp_pct': amp_a / amp_i * 100,
        'lateral_rmse_mm': lateral_rmse,
        'pos_rmse_mm': pos_rmse,
        'amp_i_mm': amp_i, 'amp_a_mm': amp_a,
    }


def main(args=None):
    rclpy.init(args=args)
    node = CartesianReplay('arm', 'joint6_flange')
    lib = SkillLibrary.load()
    try:
        print('\n[위빙 형태 재현율] 의도 DMP 위빙 vs 계획 해 FK(실제 TCP)')
        print(f'{"shape":9s} {"진폭재현":>8s} {"횡RMSE":>9s} {"위치RMSE":>9s}'
              f'   진폭(의도→실제)')
        ok = True
        for shape in lib.shapes:
            m = evaluate_shape(node, shape)
            if m is None:
                print(f'{shape:9s}  계획 실패')
                ok = False
                continue
            print(f'{shape:9s} {m["amp_pct"]:7.1f}% {m["lateral_rmse_mm"]:6.3f}mm '
                  f'{m["pos_rmse_mm"]:7.3f}mm   '
                  f'{m["amp_i_mm"]:.2f}→{m["amp_a_mm"]:.2f}mm')
        print('\n재현율: 계획 해가 의도 위빙을 따라가는 기하 충실도 '
              '(변환·IK·Cartesian 보간). mock 하드웨어는 명령=상태라 실행오차 0.')
        return 0 if ok else 1
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    sys.exit(main())
