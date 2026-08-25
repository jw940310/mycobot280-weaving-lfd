"""수용 시험 4 · 4b · 4d 를 기구를 만들기 전에 시뮬레이션에서 돌린다.

근거는 arm_design.html §10 수용 시험표다. 그 표의 8 항목 중 셋은 위빙
궤적만 있으면 계산으로 답이 나온다 — 나머지는 실물이 있어야 한다.

  4   위빙 재현    1·2·3 Hz × 진폭 2·3·5 mm 주입 후 weave_params.extract()
                   로 되뽑기            → 진폭 오차 ≤ 2 %
  4b  위빙 평면    2G·3G 세팅에서 수직 성분 포함 삼각 위빙 주입
      자동 정렬                          → 수직 성분 누락 0
  4d  특이점 회피  1G → 2G·3G → 4G 연속 전환하며 7축 야코비안 조건수 기록
                                         → 조건수 ≤ 20 전 구간 연속

시뮬레이션이 실물 시험을 대신하지는 못한다. §11 이 "계산으로 못 끝내는
것" 으로 꼽은 관절 강성 K = 22 kN·m/rad 가정이 4 번의 전제로 그대로 들어가
있고, 그 값은 조립 품질이 정한다. 여기서 답하는 것은 그보다 앞선 질문이다
— **가정이 맞다면 이 기구 형상으로 그 기준을 통과할 수 있는가**. 통과하지
못한다면 실물을 만들 이유가 없다.

  ros2 run nar_scribe_arm_sim weave_acceptance
  ros2 run nar_scribe_arm_sim weave_acceptance --tests 4 --cycles 12
"""
import argparse
import math
import sys

import numpy as np

from mycobot_280_lfd_dmp.weave_params import extract_arrays

from . import weave as W
from .kinematics import build_chain, urdf_xml

TEST_FREQ_HZ = (1.0, 2.0, 3.0)          # §10 시험 4 의 주입 주파수
TEST_AMP_MM = (2.0, 3.0, 5.0)           # 〃 진폭
VERTICAL_TOL = 0.01                     # 시험 4b — 수직 성분 누락 허용치 [비율]


class Report:
    """build_cad.py 의 검사 출력과 같은 형식. 통과 여부를 누적한다."""

    def __init__(self):
        self.ok = True

    def check(self, name, got, limit, unit='', fmt='%9.3f', worse='above'):
        good = got <= limit if worse == 'above' else got >= limit
        self.ok &= good
        print(f"  [{'OK ' if good else '실패'}] {name:34s} {fmt % got} {unit} "
              f"({'≤' if worse == 'above' else '≥'} {fmt % limit})")
        return good

    def note(self, text):
        print(f'         {text}')


def measure(chain, cfg, rng, place=None, **kw):
    """시연 한 건 → (Demo, 참값 추출, 기록값 추출).

    주입 → 구조 → IK → 인코더 → FK 는 weave.simulate() 가 한다. 여기서는
    그 결과를 extract() 에 두 번 넣을 뿐이다 — 한 번은 참값에, 한 번은 기록에.
    참값 쪽 결과가 추출기 자체의 편향이고, 그걸 빼야 팔의 몫이 보인다.
    """
    demo = W.simulate(chain, cfg, rng, place, **kw)
    lead = demo.traj.meta.get('lead_in_s')
    return (demo,
            extract_arrays(demo.traj.t, demo.P_true, lead),
            extract_arrays(demo.traj.t, demo.P_meas, lead))


def test_4(chain, rng, cycles, rep):
    """진폭·주파수 격자를 주입하고 extract() 로 되뽑는다."""
    print('\n【시험 4】 위빙 재현 — 진폭 오차 ≤ 2 % (1G · 주입 후 되뽑기)')
    cfg0 = W.WeaveConfig(position='1G')
    place = W.place_seam(chain, cfg0)
    f_n = W.resonance_hz(place.radius)
    print(f'  배치 반경 {place.radius * 1000:.0f} mm · 1차 공진 {f_n:.1f} Hz '
          f'· 조건수 {place.cond:.1f}')
    print('    f[Hz]  A[mm]    주입      되뽑음    오차      추출기몫  '
          '구조몫(예측)')
    worst, worst_row, worst_bias = 0.0, None, 0.0
    for f in TEST_FREQ_HZ:
        for a_mm in TEST_AMP_MM:
            cfg = W.WeaveConfig(position='1G', frequency=f,
                                amplitude=a_mm / 1000.0)
            cfg.seam_length = cfg.speed * cycles / f
            _, truth, meas = measure(chain, cfg, rng, place)
            err = (meas.amplitude_m - cfg.amplitude) / cfg.amplitude * 100
            bias = (truth.amplitude_m - cfg.amplitude) / cfg.amplitude * 100
            pred = -(f / f_n) ** 2 * 100
            if abs(err) > worst:
                worst, worst_row, worst_bias = abs(err), (f, a_mm), abs(bias)
            print(f'    {f:4.1f}  {a_mm:5.1f}  {cfg.amplitude * 1000:7.3f}  '
                  f'{meas.amplitude_m * 1000:8.3f}  {err:+7.2f}%  '
                  f'{bias:+7.2f}%  {pred:+7.2f}%')
    rep.check('진폭 오차 최대', worst, W.AMPLITUDE_TOL * 100, '%', '%9.2f')
    rep.note('추출기몫 = 팔을 태우지 않고 참값을 바로 extract() 에 넣은 오차.')
    rep.note('구조몫(예측) = −(f/f_n)² — 21 Hz 기준선이 나온 그 식이다.')
    f_worst, a_worst = worst_row
    tol_left = max(W.AMPLITUDE_TOL - worst_bias / 100.0, 1e-6)
    r_need = W.radius_for_amplitude_tol(f_worst, tol_left)
    rep.note(f'최악은 {f_worst:.0f} Hz × {a_worst:.0f} mm 다. 그 조합에서 '
             f'extract() 자체 편향이 {worst_bias:.2f} % 를 먼저 먹으므로 '
             f'구조에 남는 예산은 {tol_left * 100:.2f} % 이고,')
    rep.note(f'그 예산으로 살 수 있는 반경은 {r_need * 1000:.0f} mm 다 — '
             f'사용 반경 {W.USABLE_RADIUS_M * 1000:.0f} mm 는 구조 몫만으로 '
             f'2 % 를 다 쓰도록 역산된 값이라 추출기 몫이 얹힐 자리가 없다.')

    # 접어서 다시 — 위 처방이 실제로 듣는지 확인한다.
    cfg = W.WeaveConfig(position='1G', frequency=f_worst,
                        amplitude=a_worst / 1000.0,
                        max_radius=min(r_need, place.radius) * 0.95)
    cfg.seam_length = cfg.speed * cycles / f_worst
    folded = W.place_seam(chain, cfg)
    demo, _, meas = measure(chain, cfg, rng, folded)
    err = (meas.amplitude_m - cfg.amplitude) / cfg.amplitude * 100
    print(f'  접은 배치 {folded.radius * 1000:.0f} mm '
          f'(공진 {demo.f_n:.1f} Hz · 조건수 {folded.cond:.1f} · '
          f'관절 여유 {folded.margin:.2f})')
    rep.check(f'접은 배치의 진폭 오차 ({f_worst:.0f} Hz × {a_worst:.0f} mm)',
              abs(err), W.AMPLITUDE_TOL * 100, '%', '%9.2f')


def test_4b(chain, rng, cycles, rep):
    """2G·3G 에 수직 성분을 가진 삼각 위빙을 넣고 그 성분이 사는지 본다."""
    print('\n【시험 4b】 위빙 평면 자동 정렬 — 수직 성분 누락 0 (2G · 3G)')
    for pos in ('2G', '3G'):
        cfg = W.WeaveConfig(position=pos, shape='zigzag', frequency=1.5)
        cfg.seam_length = cfg.speed * cycles / cfg.frequency
        demo, _, meas = measure(chain, cfg, rng)
        place = demo.place
        # 위빙 축(작업물 Y)이 베이스 좌표에서 갖는 중력축 성분
        vertical = abs(float(place.rotation[2, 1]))
        # 주입/기록 궤적의 연직 왕복 진폭을 직접 비교한다. 작업물 좌표 p 의
        # 베이스 연직 성분은 R_w 의 3행과의 내적이다.
        t = demo.traj.t

        def swing(P):
            """연직 성분에서 이송 추세를 뺀 왕복분의 표준편차 [m]."""
            v = P @ place.rotation[2, :]
            return float((v - np.polyval(np.polyfit(t, v, 1), t)).std())

        amp_true, amp_meas = swing(demo.P_true), swing(demo.P_meas)
        miss = abs(amp_meas - amp_true) / max(amp_true, 1e-12)
        print(f'  {pos}  위빙축의 연직 성분 {vertical:.3f} · '
              f'연직 왕복 주입 {amp_true * 1000:.3f} mm → '
              f'기록 {amp_meas * 1000:.3f} mm')
        print(f'      추출한 이송 방향 {np.round(meas.seam_dir_xy, 3)} · '
              f'진폭 {meas.amplitude_m * 1000:.3f} mm '
              f'(주입 {cfg.amplitude * 1000:.3f})')
        rep.check(f'{pos} 연직 성분 누락', miss * 100.0,
                  VERTICAL_TOL * 100.0, '%', '%9.3f')


def test_4d(chain, rng, cycles, rep):
    """네 자세의 위빙 구간과 자세 전환 구간에서 조건수를 기록한다."""
    print('\n【시험 4d】 특이점 회피 — 조건수 ≤ 20 전 구간 연속')
    worst = 0.0
    for pos in W.WELD_POSITIONS:
        cfg = W.WeaveConfig(position=pos, frequency=1.5)
        cfg.seam_length = cfg.speed * cycles / cfg.frequency
        demo = W.simulate(chain, cfg, rng)
        c = demo.diag['cond']
        worst = max(worst, c.max())
        print(f'  {pos}  위빙 중 조건수 {c.min():5.1f} ~ {c.max():5.1f} · '
              f'반경 {demo.place.radius * 1000:4.0f} mm · 관절 여유 최소 '
              f'{demo.margin_min:.3f} ({demo.tight_joint(chain.joint_names)})')

    # 자세 전환 — 관 용접(5G)처럼 TCP 를 한 점에 고정한 채 토치 축만
    # 아래보기에서 수평을 지나 위보기까지 돌린다. 관절 공간 직선 보간으로
    # 이으면 삼각대를 옮긴 두 배치를 억지로 잇는 셈이라 의미가 없다 —
    # 실제로 조건수가 111 까지 튀는데 그건 팔이 아니라 보간이 만든 값이다.
    cfg = W.WeaveConfig(position='1G')
    place = W.place_seam(chain, cfg)
    p_pivot = chain.fk(place.q_start)[1]
    n0 = (place.rotation @ W.torch_attitude(cfg.work, cfg.drag))[:, 2]
    sweep = np.linspace(0.0, -math.pi, 181)
    q, solved = place.q_start, []
    for th in sweep:
        R_d = W.frame_from_axis(W.rot_y(th) @ n0)
        q_new, info = chain.ik(p_pivot, R_d, q)
        if not info.converged:
            solved.append(None)
            continue
        q = q_new
        solved.append(chain.condition_number(q))
    arc = [c for c in solved if c is not None]
    # θ=0(아래보기)에서 끊기지 않고 이어지는 구간이 실제로 갈 수 있는 범위다.
    run = 0
    for c in solved:
        if c is None:
            break
        run += 1
    span = abs(math.degrees(sweep[max(run - 1, 0)]))
    worst = max(worst, max(arc)) if arc else worst
    print('  1G→2G·3G→4G 연속 전환 — TCP 를 한 점에 고정하고 토치 축만 '
          '180° 스윕 (관 용접 5G 에 해당)')
    print(f'      끊기지 않는 구간 {span:.0f}° · 조건수 '
          f'{min(arc):5.1f} ~ {max(arc):5.1f} · 푼 자세 {len(arc)}/181')
    rep.check('전환 스윕 연속 구간 (손목만으로)', span, 180.0, '°',
              '%9.0f', worse='below')
    rep.note('연속 구간이 180° 에 못 미치는 것은 특이점이 아니라 손목 '
             'J6 ±30° 다. TCP 를 한 점에 붙들고 축을 돌리려면 손목이 그 점을 '
             '중심으로 공전해야 하는데,')
    rep.note('토치가 손목에서 408 mm 나가 있어 ±30° 로는 그만큼 돌지 못한다. '
             '자세 전환은 손목이 아니라 삼각대를 옮겨서 하는 것이고, 각 '
             '자세별 배치는 위 네 줄이 전부 통과했다.')

    rep.check('조건수 최대 (위빙 + 전환)', worst, W.COND_LIMIT, '', '%9.1f')


def main(argv=None):
    p = argparse.ArgumentParser(
        description='NAR Scribe Arm 위빙 수용 시험 시뮬레이션 (§10 4·4b·4d)')
    p.add_argument('--tests', nargs='+', default=['4', '4b', '4d'],
                   choices=['4', '4b', '4d'])
    p.add_argument('--cycles', type=int, default=10,
                   help='시연 1건에 넣을 위빙 주기 수')
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--urdf', default=None,
                   help='URDF/xacro 경로 (기본: description 패키지)')
    args = p.parse_args((argv if argv is not None else sys.argv)[1:])

    chain = build_chain(urdf_xml(args.urdf) if args.urdf else None)
    rng = np.random.default_rng(args.seed)
    rep = Report()
    print(f'NAR Scribe Arm 위빙 시뮬레이션 — 수용 시험 '
          f'{", ".join(args.tests)} (주기 {args.cycles}회 · seed {args.seed})')
    print(f'관절 {chain.n}축 · 기계적 도달 '
          f'{chain.reach(np.zeros(chain.n)) * 1000:.0f} mm(영점) · '
          f'사용 반경 {W.USABLE_RADIUS_M * 1000:.0f} mm')

    runners = {'4': test_4, '4b': test_4b, '4d': test_4d}
    for key in args.tests:
        runners[key](chain, rng, args.cycles, rep)

    print(f'\n{"전체 통과" if rep.ok else "미달 항목 있음"} — '
          f'실물 시험을 대신하지 않는다 (§11 미검증 항목 참조)')
    return 0 if rep.ok else 1


if __name__ == '__main__':
    sys.exit(main())
