"""End-to-End 파이프라인 통합 확인 (W5 08.04).

W3~W5 전 과정을 새 seed 데이터로 처음부터 한 바퀴 돌려 단계 간 연결을
검증한다 — 어느 한 곳이 깨지면 여기서 잡힌다.

  데이터 생성(synth) → 라이브러리 학습(build_library) → 일반화(library)
  → 웨이포인트 변환(moveit_convert) → Cartesian 계획(compute_cartesian_path)

각 단계를 격리된 워크스페이스(data/e2e, gitignore)에서 실행하므로 정본
데이터셋(data/trajectories, data/models)을 건드리지 않는다. 계획 단계는
move_group이 떠 있어야 한다:

  ros2 launch mycobot_280_lfd_moveit_config demo.launch.py   # 또는 gazebo_demo
  ros2 run mycobot_280_lfd_replay e2e_check
"""
import sys
from pathlib import Path

import rclpy

from mycobot_280_lfd_data import synth
from mycobot_280_lfd_dmp import build_library
from mycobot_280_lfd_dmp.library import SkillLibrary


def stage_generate(traj_root, trials, seed):
    """합성 위빙 데이터 생성. (성공, 요약).

    main(argv)들은 argv[0]을 프로그램명으로 슬라이스하므로 더미를 앞에 둔다.
    """
    rc = synth.main(['synth', '--shape', 'all', '--trials', str(trials),
                     '--seed', str(seed), '--out-root', str(traj_root)])
    n = len(list((traj_root / 'synthetic').glob('*/*.csv')))
    return rc == 0 and n == 3 * trials, f'{n}개 trial (3 shape × {trials})'


def stage_train(traj_root, models_dir):
    """스킬 라이브러리 학습 + 품질 게이트. (성공, 요약)."""
    rc = build_library.main(['build', '--data-root', str(traj_root),
                             '--out-dir', str(models_dir)])
    return rc == 0, ('전 게이트 통과' if rc == 0 else '게이트 미달')


def stage_plan(node, models_dir):
    """라이브러리 로드 → shape별 일반화·변환·계획. (성공, shape별 상세)."""
    from .cartesian_replay import plan_one
    from .scene import apply_workpiece

    lib = SkillLibrary.load(models_dir)
    apply_workpiece(node)  # 충돌 회피 활성
    params = dict(csv='', library_shape='', amplitude_mm=0.0, stride=3,
                  eef_step=0.002, jump_threshold=0.0, avoid_collisions=True,
                  speed_scale=1.0)
    rows, all_ok = [], True
    for shape in lib.shapes:
        # 일반화: 진폭 6mm + 시작점 횡 5mm (실사용 변형)
        skill = lib.get(shape)
        import numpy as np
        u = skill.goal_y[:3] - skill.start_y[:3]
        u = u / np.linalg.norm(u)
        perp = np.array([-u[1], u[0], 0.0])
        traj = lib.trajectory(shape, start_xyz=skill.start_y[:3] + perp * 0.005,
                              amplitude_m=0.006)
        frac, sol, n_wp = plan_one(node, traj, params)
        ok = frac >= 0.99 and sol is not None
        all_ok = all_ok and ok
        rows.append((shape, n_wp, frac, ok))
    return all_ok, rows


def main(args=None):
    root = Path.home() / 'ros2_ws/data/e2e'
    traj_root = root / 'trajectories'
    models_dir = root / 'models'
    models_dir.mkdir(parents=True, exist_ok=True)

    print('[E2E 파이프라인 통합 확인] (격리 워크스페이스 data/e2e, seed 123)\n')
    results = []

    ok1, s1 = stage_generate(traj_root, trials=5, seed=123)
    print(f'  1. 데이터 생성 (synth)         : {"OK" if ok1 else "실패"}  {s1}')
    results.append(ok1)

    if ok1:
        ok2, s2 = stage_train(traj_root, models_dir)
        print(f'  2. 라이브러리 학습 (build)    : {"OK" if ok2 else "실패"}  {s2}')
        results.append(ok2)
    else:
        ok2 = False

    if ok1 and ok2:
        rclpy.init(args=args)
        from .cartesian_replay import CartesianReplay
        try:
            node = CartesianReplay('arm', 'joint6_flange')
            ok3, rows = stage_plan(node, models_dir)
            print(f'  3. 변환+계획 (per shape)      : '
                  f'{"OK" if ok3 else "실패"}')
            for shape, n_wp, frac, ok in rows:
                print(f'       {shape:9s} 웨이포인트 {n_wp:3d}, '
                      f'fraction {frac * 100:5.1f}%  {"OK" if ok else "실패"}')
            results.append(ok3)
            node.destroy_node()
        except RuntimeError as e:
            print(f'  3. 변환+계획                  : 건너뜀 — {e}')
            print('     (move_group 미실행 — demo.launch 또는 gazebo_demo 필요)')
        finally:
            if rclpy.ok():
                rclpy.shutdown()

    passed = all(results) and len(results) == 3
    print(f'\n{"=" * 40}')
    print('E2E 통합 확인 ' + ('전 단계 통과 ✓' if passed
                          else '미완(위 단계 확인)'))
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
