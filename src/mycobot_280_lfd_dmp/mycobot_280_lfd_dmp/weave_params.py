"""위빙 파라미터(진폭·주파수·이송속도) 추출 (W4 07.24).

궤적에서 위빙의 물리 파라미터를 되뽑는다. 07.23에서 프로토타입 DMP는
'깨끗한 정본 위빙' 하나만 담고 시연 간 변이(진폭·주파수)는 파라미터로
다루기로 했는데, 그 파라미터를 여기서 만든다. 07.27 일반화(진폭 변경)와
W8 실측 데이터 특성 분석이 이걸 쓴다.

절차:
  1. 리드인(정지 구간) 제거 — 진동이 없어 추정을 망친다.
  2. 심(seam) 좌표계 추정: 최소자승 평균 속도 방향 u(이송), 그 XY 수직 v(위빙).
     시작→끝 벡터 대신 속도 적합을 쓰는 이유는 부분 주기가 남아도 편향이 작아서.
  3. 횡방향 성분 w를 선형 detrend (u 추정 오차가 남긴 기울기 제거).
  4. 진폭: 교대로 나오는 극값들의 **인접 차이 평균 / 2**.
     극대·극소를 각각 평균해 빼는 방식은 잔류 드리프트에 취약하다 — 이송축
     추정이 1~3° 기울면 40mm 이송이 횡방향으로 새고, 부분 주기 탓에 선형
     detrend가 그 기울기를 다 없애지 못한다. 그러면 극대·극소가 서로 다른
     시각에서 평균되어 드리프트가 그대로 편향으로 남는다(측정상 zigzag -3.7%).
     인접 차이는 반주기 h, 잔류 기울기 s에 대해 2A-s·h와 2A+s·h가 번갈아
     나오므로 평균하면 드리프트가 상쇄된다.
     정현파(line)·삼각파(zigzag)·코사인(crescent)에 같은 정의가 통한다
     (FFT/Hilbert는 삼각파의 고조파 때문에 진폭이 편향된다).
  5. 주파수: 같은 극값 열의 중앙값 간격 = 반주기.
     ~4주기짜리 짧은 신호라 FFT 분해능(0.25Hz)이 너무 거칠어 쓰지 않는다.

가정: 위빙은 workpiece XY 평면에서 일어나고 z는 스탠드오프(표면 법선)다 —
스키마 v1의 좌표계 정의와 같다.
"""
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

# 피크 검출 문턱: 신호 진폭 범위 대비 이 비율보다 작은 요철은 노이즈로 본다.
PEAK_PROMINENCE_RATIO = 0.25
# 진폭 범위 추정에 쓰는 백분위 (이상치 배제)
RANGE_PCTL = (2.5, 97.5)
MIN_EXTREMA = 4  # 이보다 극값이 적으면 주파수 추정 불가


@dataclass
class WeaveParams:
    """추출된 위빙 파라미터. 단위는 스키마와 같게 m / Hz / m·s^-1."""
    amplitude_m: float
    frequency_hz: float
    travel_speed_mps: float
    n_extrema: int          # 추정에 쓴 극값 개수 (신뢰도 가늠)
    weave_duration_s: float  # 리드인 제외한 위빙 구간 길이
    seam_dir_xy: tuple      # 추정한 이송 방향 (단위벡터, workpiece XY)

    def as_dict(self):
        d = asdict(self)
        d['seam_dir_xy'] = [round(float(v), 6) for v in self.seam_dir_xy]
        return d


def trim_lead_in(T, P, lead_in_s=None, move_frac=0.02):
    """정지 리드인 구간을 잘라낸 (T, P) 반환. T는 0부터 다시 센다.

    lead_in_s가 주어지면 그대로 쓰고(합성 데이터는 메타에 있음), 없으면
    시작점에서의 변위가 전체 이동량의 move_frac을 넘는 첫 시점으로 자동 검출
    한다 — 실측 데이터에는 메타가 없으므로.
    """
    if lead_in_s is not None and lead_in_s > 0.0:
        i0 = int(np.searchsorted(T, T[0] + lead_in_s))
    else:
        disp = np.linalg.norm(P - P[0], axis=1)
        total = disp.max()
        if total <= 0.0:
            return T, P
        moved = np.flatnonzero(disp > move_frac * total)
        i0 = int(moved[0]) if len(moved) else 0
    i0 = min(i0, len(T) - 2)
    return T[i0:] - T[i0], P[i0:]


def seam_frame(T, P):
    """이송 방향 u, 위빙 방향 v (workpiece XY 단위벡터)와 이송속도 [m/s].

    P(t) = P0 + V·t 를 최소자승으로 적합해 평균 속도 V의 XY 성분을 쓴다.
    속도를 양 끝점 차이로 재면 안 된다 — crescent는 이송 성분에
    bulge·A·|sin(위상)| 항이 있어 시작(위상 0)과 끝(임의 위상)의 값이 달라
    기울기가 최대 6%까지 왜곡된다. 최소자승은 전 구간을 쓰므로 그 항의
    기여가 대체로 상쇄된다.
    """
    A = np.column_stack([np.ones_like(T), T])
    coef, *_ = np.linalg.lstsq(A, P[:, :2], rcond=None)
    v_xy = coef[1]                       # 평균 속도의 XY 성분
    speed = float(np.linalg.norm(v_xy))
    if speed < 1e-12:                    # 이송이 거의 없으면 시작→끝으로 폴백
        v_xy = P[-1, :2] - P[0, :2]
        speed = float(np.linalg.norm(v_xy))
        if speed < 1e-12:
            raise ValueError('이송 방향을 추정할 수 없음 (움직임 없음)')
        speed /= max(T[-1] - T[0], 1e-12)
    u = v_xy / np.linalg.norm(v_xy)
    return u, np.array([-u[1], u[0]]), speed   # v = u를 XY에서 90° 회전


def alternating_extrema(T, w, i_max, i_min):
    """극대·극소를 시간순으로 합치되 반드시 교대하도록 정리해 (시각, 값) 반환.

    노이즈로 같은 종류가 연달아 잡히면 더 극단인 쪽만 남긴다. 교대가 보장돼야
    인접 차이가 곧 peak-to-trough(=2A)가 되고 드리프트 상쇄가 성립한다.
    """
    t = np.concatenate([T[i_max], T[i_min]])
    v = np.concatenate([w[i_max], w[i_min]])
    is_max = np.concatenate([np.ones(len(i_max), bool), np.zeros(len(i_min), bool)])
    order = np.argsort(t)
    t, v, is_max = t[order], v[order], is_max[order]

    keep = []
    for i in range(len(t)):
        if keep and is_max[i] == is_max[keep[-1]]:
            j = keep[-1]
            if (v[i] > v[j]) if is_max[i] else (v[i] < v[j]):
                keep[-1] = i          # 같은 종류가 연속 — 더 극단인 것으로 교체
        else:
            keep.append(i)
    keep = np.array(keep, dtype=int)
    return t[keep], v[keep]


def extract_arrays(T, P, lead_in_s=None):
    """(T, P) → WeaveParams. P는 (N×3) workpiece 좌표 [m]."""
    T, P = trim_lead_in(np.asarray(T, float), np.asarray(P, float), lead_in_s)
    if len(T) < MIN_EXTREMA:
        raise ValueError(f'표본이 너무 적음: {len(T)}')

    u, v, speed = seam_frame(T, P)
    rel = P[:, :2] - P[0, :2]
    w = rel @ v          # 위빙(횡) 방향 성분

    # u 추정 오차가 w에 남긴 선형 기울기 제거
    w = w - np.polyval(np.polyfit(T, w, 1), T)

    lo, hi = np.percentile(w, RANGE_PCTL)
    prominence = PEAK_PROMINENCE_RATIO * (hi - lo)
    i_max, _ = find_peaks(w, prominence=prominence)
    i_min, _ = find_peaks(-w, prominence=prominence)
    t_ext, v_ext = alternating_extrema(T, w, i_max, i_min)
    if len(t_ext) < MIN_EXTREMA:
        raise ValueError(f'극값 부족({len(t_ext)}) — 위빙이 없거나 노이즈 과다')

    # 인접 극값 차이의 평균 → 잔류 선형 드리프트가 상쇄된다 (모듈 docstring 4)
    amplitude = float(np.abs(np.diff(v_ext)).mean()) / 2.0
    half_period = float(np.median(np.diff(t_ext)))
    frequency = 1.0 / (2.0 * half_period)
    n_extrema = len(t_ext)

    duration = float(T[-1] - T[0])

    return WeaveParams(amplitude_m=float(amplitude),
                       frequency_hz=float(frequency),
                       travel_speed_mps=speed,
                       n_extrema=int(n_extrema),
                       weave_duration_s=duration,
                       seam_dir_xy=(float(u[0]), float(u[1])))


def extract(traj):
    """Trajectory → WeaveParams. 메타의 lead_in_s를 자동으로 활용한다."""
    return extract_arrays(traj.t, traj.positions, traj.meta.get('lead_in_s'))


def compare_to_meta(params, meta):
    """추출값과 메타의 정답(weaving 블록) 상대오차 [%]. 정답 없으면 None.

    합성 데이터에만 정답이 있다 — 실측 데이터에는 없으므로 None을 돌려준다.
    """
    gt = meta.get('weaving')
    if not gt:
        return None
    pairs = (('amplitude_m', params.amplitude_m),
             ('frequency_hz', params.frequency_hz),
             ('travel_speed_mps', params.travel_speed_mps))
    return {k: (v - gt[k]) / gt[k] * 100.0 for k, v in pairs if gt.get(k)}


def main(argv=None):
    """CLI: extract_weave_params <file.csv> [...] — 추출값(+정답 대비 오차) 출력."""
    import argparse

    from mycobot_280_lfd_data.schema import load_csv

    p = argparse.ArgumentParser(
        description='궤적에서 위빙 진폭·주파수·이송속도 추출')
    p.add_argument('files', nargs='+', type=Path, help='궤적 CSV')
    p.add_argument('--quiet', action='store_true',
                   help='파일별 줄 없이 요약만 출력')
    args = p.parse_args((argv if argv is not None else sys.argv)[1:])

    rows, errs, failed = [], [], 0
    for path in args.files:
        try:
            traj = load_csv(path)
            w = extract(traj)
        except (OSError, ValueError) as e:
            print(f'{path.name}: 실패 — {e}')
            failed += 1
            continue
        rows.append(w)
        err = compare_to_meta(w, traj.meta)
        if err:
            errs.append(err)
        if not args.quiet:
            line = (f'{path.name:24s} A {w.amplitude_m * 1000:6.3f} mm  '
                    f'f {w.frequency_hz:6.3f} Hz  '
                    f'v {w.travel_speed_mps * 1000:6.3f} mm/s  '
                    f'(극값 {w.n_extrema})')
            if err:
                line += (f'   오차 A {err["amplitude_m"]:+5.2f}% '
                         f'f {err["frequency_hz"]:+5.2f}% '
                         f'v {err["travel_speed_mps"]:+5.2f}%')
            print(line)

    if rows:
        A = np.array([r.amplitude_m for r in rows]) * 1000
        F = np.array([r.frequency_hz for r in rows])
        V = np.array([r.travel_speed_mps for r in rows]) * 1000
        print(f'\n{len(rows)}건 요약: A {A.mean():.3f} ± {A.std():.3f} mm  '
              f'f {F.mean():.3f} ± {F.std():.3f} Hz  '
              f'v {V.mean():.3f} ± {V.std():.3f} mm/s')
        if errs:
            for key, label in (('amplitude_m', '진폭'), ('frequency_hz', '주파수'),
                               ('travel_speed_mps', '속도')):
                e = np.array([x[key] for x in errs])
                print(f'  정답 대비 {label}: 평균 {e.mean():+.2f}% '
                      f'(|최대| {np.abs(e).max():.2f}%)')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
