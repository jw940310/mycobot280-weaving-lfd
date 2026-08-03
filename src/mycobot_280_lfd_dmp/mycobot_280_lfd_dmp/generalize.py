"""DMP 스킬 일반화: 시작/끝점·재생시간·위빙 진폭 변경 (W4 07.27).

07.23 프로토타입은 '정본 위빙' 하나만 담고, 인스턴스별 변이는 여기서 얹는다.

DMP가 자연스럽게 주는 독립 노브는 넷뿐이다 — 시작점, 끝점, execution_time,
진폭. 이송속도·위빙 주파수·피치는 이들에서 파생되는 값이라 따로 '고정'하려
들면 결합 방정식을 푸는 꼴이 된다. 그래서 이 모듈은 네 노브만 노출하고,
파생값은 호출부(CLI)가 weave_params로 측정해 보고한다.

실측으로 확인한 동작:

  시작/끝점   DMP 네이티브. configure(start_y, goal_y)로 새 끝점을 준다. start
              에서 정확히 출발하고 goal로 수렴하며, 사이의 위빙은 보존된다.
  경로 길이   goal을 멀리 옮기면 같은 위빙(진폭·주기 수)이 더 긴 거리에 퍼진다
              — 피치(주기당 이송거리)가 커지고 공간 주파수가 낮아진다. 주기
              '수'는 고정 forcing term에 박혀 있어 못 바꾼다(피치 유지 = 주파수
              변조 = 재학습 영역). 또한 먼 goal은 goal 항이 세져 시작 dwell
              (리드인)을 일부 갉아먹는다.
  재생 시간   execution_time을 바꾸면 위빙과 리드인이 함께 시간축으로 늘고 준다
              (주기 수 불변). 이송속도·주파수가 반비례로 함께 변한다 — 둘을
              따로 잡을 수는 없다.
  진폭        재현된 궤적의 심-수직(횡) 성분을 사후 스케일한다. forcing
              weights를 곱하는 방식은 못 쓴다 — 리드인 dwell은 forcing이 goal
              당김을 상쇄해 구현되는데(이송축으로 goal이 멀수록 이 상쇄가 크다),
              weights를 곱하면 그 균형이 깨져 시작에서 뒤로 튕긴다(목표 8mm에서
              -12.7mm 후진 관측). 반면 횡변위는 dwell 구간에서 ≈0이라 스케일
              해도 0으로 남아 dwell이 보존된다(후진 -0.045mm 유지). 끝점도
              심 위에 있어 횡변위 0 → 보존.
"""
import numpy as np

from .bridge import reproduce, to_trajectory
from .weave_params import extract_arrays


def _seam_perp(Y):
    """재현 궤적의 시작→끝을 잇는 XY 수직 단위벡터(3,). 이송이 없으면 None."""
    d = Y[-1, :3] - Y[0, :3]
    n = float(np.linalg.norm(d[:2]))
    if n < 1e-9:
        return None
    return np.array([-d[1], d[0], 0.0]) / n


def scale_lateral(Y, scale):
    """심-수직(횡) 성분을 scale배 한 궤적 사본. dwell·끝점은 횡변위≈0이라 보존.

    z와 자세는 건드리지 않는다(위빙은 workpiece XY 평면 가정, 스키마 v1).
    """
    v = _seam_perp(Y)
    if v is None or np.isclose(scale, 1.0):
        return Y
    w = (Y[:, :3] - Y[0, :3]) @ v
    out = Y.copy()
    out[:, :3] = Y[:, :3] + np.outer((float(scale) - 1.0) * w, v)
    return out


def generalize(skill, start_y=None, goal_y=None, execution_time=None,
               amplitude_scale=None, amplitude_m=None):
    """스킬을 새 조건으로 재현해 (T, Y) 반환. 파생값(속도·주파수) 보정은 안 한다.

    start_y/goal_y : (7,) w-first 포즈. None이면 모델 값을 그대로 쓴다.
    execution_time : 재생 시간[s]. None이면 모델 값.
    amplitude_m    : 목표 위빙 진폭[m]. 재현 후 실제 진폭을 재고 그 비율로 횡
                     스케일하므로, 시작/끝점 변경과 겹쳐도 목표를 정확히 맞춘다.
    amplitude_scale: 진폭 배율 직접 지정 (amplitude_m과 동시 사용 불가).
    """
    if amplitude_m is not None and amplitude_scale is not None:
        raise ValueError('amplitude_m과 amplitude_scale은 함께 줄 수 없다')

    dmp = skill.to_dmp()
    T, Y = reproduce(dmp, start_y=start_y, goal_y=goal_y,
                     execution_time=execution_time)

    if amplitude_m is not None:
        # current를 표준 추출기(weave_params, 07.24)로 잰다 — scale_lateral의
        # 축과 미세하게 다르지만 거의 평행이라, 결과를 같은 추출기로 재측정하면
        # 목표를 ~0.1% 오차로 맞춘다(측정·목표 정의가 일치). 백분위 방식으로
        # 재면 피크 기반 추출값과 ~7% 어긋난다.
        current = extract_arrays(T, Y[:, :3], lead_in_s=None).amplitude_m
        amplitude_scale = amplitude_m / current
    if amplitude_scale is not None:
        Y = scale_lateral(Y, amplitude_scale)
    return T, Y


def seam_axis(skill):
    """모델의 시작→끝을 잇는 이송 단위벡터(3,)와 심 길이[m]."""
    d = skill.goal_y[:3] - skill.start_y[:3]
    length = float(np.linalg.norm(d))
    if length < 1e-9:
        raise ValueError('시작=끝 — 이송 방향을 정의할 수 없다')
    return d / length, length


def retarget_seam(skill, start_xyz=None, goal_xyz=None, execution_time=None,
                  amplitude_m=None):
    """심 끝점을 workpiece 좌표로 새로 지정해 재현 (자세·위빙은 모델 유지).

    start_xyz/goal_xyz : (3,) 위치[m]. None이면 모델 값. 자세 쿼터니언은
                         모델의 것을 그대로 승계한다(위빙 평면 유지).
    execution_time     : 재생 시간[s]. None이면 모델 값(주의: 경로 길이가
                         바뀌어도 자동 보정하지 않는다 — 이송속도는 파생값이다).
    amplitude_m        : 목표 위빙 진폭[m].
    """
    start_y = skill.start_y.copy()
    goal_y = skill.goal_y.copy()
    if start_xyz is not None:
        start_y[:3] = np.asarray(start_xyz, float)
    if goal_xyz is not None:
        goal_y[:3] = np.asarray(goal_xyz, float)
    return generalize(skill, start_y=start_y, goal_y=goal_y,
                      execution_time=execution_time, amplitude_m=amplitude_m)


def skill_source_meta(skill):
    """스킬 메타 → to_trajectory용 source_meta (좌표계 승계). 프레임 없으면 에러."""
    if not skill.meta.get('frames') or not skill.meta.get('workpiece'):
        raise ValueError('모델에 frames/workpiece가 없다 — train_dmp 재실행 필요')
    return {'schema': 'mycobot_lfd_trajectory', 'version': 1,
            'shape': skill.shape, 'source': 'synthetic',
            'frames': skill.meta['frames'], 'workpiece': skill.meta['workpiece']}


def _report(skill, T, Y, intent):
    """파생값을 측정해 한 줄로. DMP는 파생값을 보정하지 않으므로 결과를 본다."""
    start_err = np.linalg.norm(Y[0, :3] - intent['start']) * 1000
    goal_err = np.linalg.norm(Y[-1, :3] - intent['goal']) * 1000
    travel = np.linalg.norm(Y[-1, :3] - Y[0, :3]) * 1000
    line = (f"  끝점오차 start {start_err:.2f}mm / goal {goal_err:.2f}mm  "
            f"이송 {travel:.1f}mm")
    try:
        w = extract_arrays(T, Y[:, :3], lead_in_s=None)
        cycles = w.n_extrema / 2.0
        pitch = travel / cycles if cycles else float('nan')
        line += (f"\n  파생값  A={w.amplitude_m * 1000:.2f}mm  "
                 f"f={w.frequency_hz:.3f}Hz  v={w.travel_speed_mps * 1000:.2f}mm/s  "
                 f"피치={pitch:.1f}mm/주기")
    except ValueError as e:
        line += f"\n  파생값 추출 실패: {e}"
    return line


def main(argv=None):
    """CLI: 모델을 일반화해 스키마 CSV로 내보내고 파생값을 리포트."""
    import argparse
    import sys
    from pathlib import Path

    from mycobot_280_lfd_data.schema import save_csv
    from .model import DMPSkill

    p = argparse.ArgumentParser(
        description='DMP 스킬 일반화 (시작/끝점·재생시간·진폭)')
    p.add_argument('model', type=Path, help='학습된 스킬 .npz')
    p.add_argument('-o', '--output', type=Path, required=True)
    p.add_argument('--start', type=float, nargs=3, metavar=('X', 'Y', 'Z'),
                   help='새 시작점 [m] (workpiece 좌표)')
    p.add_argument('--goal', type=float, nargs=3, metavar=('X', 'Y', 'Z'),
                   help='새 끝점 [m]')
    p.add_argument('--exec-time', type=float, help='재생 시간 [s]')
    p.add_argument('--amplitude-mm', type=float, help='목표 위빙 진폭 [mm]')
    args = p.parse_args((argv if argv is not None else sys.argv)[1:])

    skill = DMPSkill.load(args.model)
    amp_m = args.amplitude_mm / 1000.0 if args.amplitude_mm is not None else None
    T, Y = retarget_seam(skill, start_xyz=args.start, goal_xyz=args.goal,
                         execution_time=args.exec_time, amplitude_m=amp_m)

    dmp_meta = {'from_model': args.model.name, 'generalized': True}
    if args.amplitude_mm is not None:
        dmp_meta['target_amplitude_mm'] = args.amplitude_mm
    traj = to_trajectory(T, Y, args.output.stem, skill_source_meta(skill), dmp_meta)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    save_csv(traj, args.output)

    intent = {'start': (np.asarray(args.start, float) if args.start
                        else skill.start_y[:3]),
              'goal': (np.asarray(args.goal, float) if args.goal
                       else skill.goal_y[:3])}
    print(f'{args.output}  ({len(traj.data)}행)')
    print(_report(skill, T, Y, intent))
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())
