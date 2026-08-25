"""위빙 시연 궤적 — 작업물 프레임에서 만들고, 팔 앞에 놓고, 구조를 통과시킨다.

이 팔은 수동이다. 그러니 "위빙 시뮬레이션"은 구동 시뮬레이션이 아니라
**시연 시뮬레이션**이다 — 용접사가 토치 끝으로 이런 위빙을 그렸다면 관절
7개가 어떻게 돌고, 인코더가 그걸 얼마나 정확히 받아 적는가.

파형 정의(line/zigzag/crescent)와 손떨림 노이즈는 mycobot_280_lfd_data.synth
것을 그대로 쓴다. 한 워크스페이스에 위빙 파형 정의가 둘 있으면 언젠가
어긋나고, 어긋나는 순간 weave_params.extract() 의 비교가 무의미해진다.
결과물도 스키마 v1 Trajectory 라 캡처측·재생측이 같은 계약 위에 선다.

────────────────────────────────────────────────────────────────
좌표 규약 (스키마 v1 과 동일)
  작업물 프레임: +X = 용접선 진행, +Y = 위빙 횡방향, +Z = 모재 표면 법선
  TCP 는 표면에서 standoff 만큼 떠 있고 공구 +Z 는 −Z_w (노즐이 모재를 봄)

용접 자세 4종은 수용 시험 4b·4d 가 요구하는 것이다 (arm_design.html §10).
1G 는 아래보기, 2G 는 수평(위빙이 연직), 3G 는 수직상진(진행이 연직),
4G 는 위보기. 2G·3G 에서 위빙/진행이 중력축을 가지는 것이 시험 4b 의 요점.

진행 방향은 베이스 쪽을 향한다. 이 팔은 뻗으면 토치가 앞으로 기울기
때문에(J6=0 에서 공구축이 연직에서 +X 로 15° 남짓) 진행이 팔 바깥쪽이면
같은 각도가 푸시각이 되고 드래그를 만들려면 J6 을 −30° 스톱까지 꺾어야
한다. 진행을 뒤집으면 그 기울기가 그대로 드래그각이 된다 — 팔의 자연
자세와 GMAW 의 드래그 관례가 이 배치에서 일치한다.
"""
import math
from dataclasses import dataclass, field

import numpy as np

from mycobot_280_lfd_data.schema import Trajectory, with_lead_in
from mycobot_280_lfd_data.synth import band_noise, weave_xy

from .kinematics import matrix_to_quat_wxyz, quat_wxyz_to_matrix

# ── 설계 문서에서 상속한 값 ────────────────────────────────────────
# arm_design.html §7 오차 예산 — 관절별 인코더 등급 [arcsec]. 등급을 섞은 것이
# 그 표의 요점이라 균일값으로 뭉개면 안 된다 (레버가 긴 축에만 좋은 것을 쓴다).
ENCODER_ARCSEC = {
    'J1_base_yaw': 5.0, 'J2_shoulder_pitch': 5.0, 'J3_upperarm_roll': 10.0,
    'J4_elbow_pitch': 5.0, 'J5_forearm_roll': 10.0, 'J6_wrist_pitch': 10.0,
    'J7_torch_roll': 30.0,
}
# arm_design.html §2 도면 V — Ø85/Ø75 t3 채택안의 공진 포락선.
USABLE_RADIUS_M = 1.246      # 21 Hz 를 만족하는 최대 반경 = 사용 반경
F_N_AT_USABLE_HZ = 21.0
WEAVE_BAND_HZ = (0.5, 3.0)   # 확정 위빙 사양 (결정 근거 문서 §1)
AMPLITUDE_TOL = 0.02         # 수용 시험 4 합격선 — 진폭 오차 ≤ 2 %
COND_LIMIT = 20.0            # 수용 시험 4d 합격선 — 야코비안 조건수
ZETA = 0.02                  # 감쇠비 가정 — CFRP + 예압 베어링 구조의 통상값

WELD_POSITIONS = ('1G', '2G', '3G', '4G')


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def workpiece_rotation(position, azimuth=0.0):
    """용접 자세 → 작업물 프레임의 자세 (열 = 베이스 좌표로 본 X_w,Y_w,Z_w).

    네 자세 모두 진행(+X_w)이 베이스 쪽을 향하거나 연직이고, 법선(+Z_w)은
    토치가 들어오는 쪽을 본다.
    """
    ex, ey, ez = np.eye(3)
    if position == '1G':        # 아래보기 — 판 수평, 법선 위, 진행은 팔 쪽으로
        cols = (-ex, -ey, ez)
    elif position == '2G':      # 수평 — 판 연직, 용접선 수평, 위빙이 연직
        cols = (-ey, ez, -ex)
    elif position == '3G':      # 수직상진 — 판 연직, 진행이 연직(위로)
        cols = (ez, ey, -ex)
    elif position == '4G':      # 위보기 — 판 머리 위, 법선 아래
        cols = (-ex, ey, -ez)
    else:
        raise ValueError(f'용접 자세는 {WELD_POSITIONS} 중 하나여야 한다: '
                         f'{position!r}')
    return rot_z(azimuth) @ np.column_stack(cols)


def torch_attitude(work=0.0, drag=0.0):
    """작업물 프레임에서 본 토치 자세.

    기준은 스키마 v1 의 Q_BASE 와 같다 — X_w 뒤집기로 공구 Z 를 모재로 향하게
    한 뒤, 진행축(X_w) 둘레로 work 각, 위빙축(Y_w) 둘레로 drag 각을 준다.
    drag > 0 이면 노즐이 진행 반대쪽을 본다(백핸드).
    """
    return rot_x(work) @ rot_y(drag) @ rot_x(math.pi)


@dataclass
class WeaveConfig:
    """시연 한 건의 사양. 길이는 m, 각도는 rad, 주파수는 Hz."""
    shape: str = 'line'
    amplitude: float = 0.004          # 위빙 진폭 [m] — 폭 8 mm
    frequency: float = 1.5            # [Hz] — 위빙 사양 0.5~3 의 한가운데
    speed: float = 0.005              # 이송 [m/s] = 300 mm/min
    seam_length: float = 0.20         # [m]
    standoff: float = 0.020           # CTWD [m] — 550 A 건 통상값
    sample_rate: float = 100.0        # [Hz] — 인코더 카운터 보드 샘플링
    position: str = '1G'
    drag_deg: float = 15.0
    work_deg: float = 0.0
    azimuth_deg: float = 0.0
    max_radius: float = None          # 어깨→TCP 상한 [m]. None 이면 사용 반경
    lead_in: float = 0.5              # 아크 스타트 dwell [s]
    hand_noise_m: float = 0.0         # 손떨림 저주파 노이즈 표준편차
    hand_wobble_deg: float = 0.0      # 손 자세 흔들림 표준편차
    crescent_bulge: float = 0.5
    seed: int = 42

    @property
    def drag(self):
        return math.radians(self.drag_deg)

    @property
    def work(self):
        return math.radians(self.work_deg)

    @property
    def azimuth(self):
        return math.radians(self.azimuth_deg)


def generate(cfg, trial_id='weave_sim'):
    """WeaveConfig → 작업물 프레임의 스키마 v1 Trajectory (토치 끝의 참값).

    이것이 '주입'하는 위빙이다 — 실제로 비드가 그려진 경로. 인코더가 받아
    적는 것은 이 뒤에 구조와 인코더를 통과한 값이고, 수용 시험 4 는 둘을
    비교한다.
    """
    duration = cfg.seam_length / cfg.speed
    n = int(round(duration * cfg.sample_rate)) + 1
    t = np.arange(n) / cfg.sample_rate
    rng = np.random.default_rng(cfg.seed)

    x, y = weave_xy(cfg.shape, t, cfg.amplitude, cfg.frequency, cfg.speed,
                    cfg.crescent_bulge)
    x = x - 0.5 * cfg.seam_length          # 용접선 중앙을 프레임 원점에
    z = np.full_like(t, cfg.standoff)
    if cfg.hand_noise_m > 0.0:
        x = x + band_noise(rng, t, cfg.hand_noise_m)
        y = y + band_noise(rng, t, cfg.hand_noise_m)
        z = z + band_noise(rng, t, 0.5 * cfg.hand_noise_m)

    R_tool = torch_attitude(cfg.work, cfg.drag)
    q0 = matrix_to_quat_wxyz(R_tool)
    quats = np.repeat(q0[None], n, axis=0)
    if cfg.hand_wobble_deg > 0.0:
        std = math.radians(cfg.hand_wobble_deg)
        rx, ry = band_noise(rng, t, std), band_noise(rng, t, std)
        for i in range(n):
            quats[i] = matrix_to_quat_wxyz(
                rot_x(rx[i]) @ rot_y(ry[i]) @ R_tool)

    meta = {
        'schema': 'mycobot_lfd_trajectory',
        'version': 1,
        'trial_id': trial_id,
        'shape': cfg.shape,
        'source': 'synthetic',
        'frames': {'reference': 'workpiece', 'tool': 'torch_tcp'},
        'workpiece': {'parent': 'base', 'xyz': [0.0, 0.0, 0.0],
                      'rpy': [0.0, 0.0, 0.0]},   # place_seam() 이 채운다
        'sample_rate_hz': float(cfg.sample_rate),
        'weaving': {'amplitude_m': round(float(cfg.amplitude), 6),
                    'frequency_hz': round(float(cfg.frequency), 4),
                    'travel_speed_mps': round(float(cfg.speed), 6)},
        'generator': {'tool': 'nar_scribe_arm_sim.weave',
                      'weld_position': cfg.position,
                      'drag_deg': cfg.drag_deg, 'work_deg': cfg.work_deg,
                      'standoff_m': cfg.standoff,
                      'seam_length_m': cfg.seam_length,
                      'base_seed': cfg.seed},
    }
    return with_lead_in(
        Trajectory(meta=meta, data=np.column_stack([t, x, y, z, quats])),
        cfg.lead_in)


# ── 팔 앞에 놓기 ──────────────────────────────────────────────────
@dataclass
class Placement:
    """작업물 배치 결과 + 그 배치에서 고른 시작 자세."""
    origin: np.ndarray = field(repr=False)     # 작업물 원점 (베이스 좌표) [m]
    rotation: np.ndarray = field(repr=False)   # 작업물 자세 (베이스←작업물)
    radius: float                              # 어깨→TCP (용접선 중앙) [m]
    elevation_deg: float
    q_start: np.ndarray = field(repr=False)
    margin: float                              # 가동범위 여유 [0=한계, 1=중앙]
    cond: float                                # 야코비안 조건수 (시험 4d)

    def to_base(self, traj):
        """작업물 프레임 Trajectory → 베이스 좌표 (P (N×3), R (N×3×3))."""
        P = self.origin + traj.positions @ self.rotation.T
        R = np.array([self.rotation @ quat_wxyz_to_matrix(q)
                      for q in traj.quaternions_wxyz])
        return P, R

    def meta_patch(self):
        """스키마 메타의 workpiece 블록 — 배치를 CSV 에 남긴다."""
        r = self.rotation
        pitch = math.asin(-np.clip(r[2, 0], -1.0, 1.0))
        if abs(math.cos(pitch)) > 1e-9:
            roll = math.atan2(r[2, 1], r[2, 2])
            yaw = math.atan2(r[1, 0], r[0, 0])
        else:
            roll, yaw = math.atan2(-r[1, 2], r[1, 1]), 0.0
        return {'parent': 'base',
                'xyz': [round(float(v), 6) for v in self.origin],
                'rpy': [round(float(v), 6) for v in (roll, pitch, yaw)]}


def place_seam(chain, cfg, j2_grid=np.arange(-20.0, 141.0, 20.0),
               j4_grid=np.arange(0.0, 161.0, 20.0),
               j5_grid=np.arange(-135.0, 181.0, 45.0),
               max_radius=None, max_cond=COND_LIMIT):
    """작업물을 팔 앞 어디에 놓을지 정한다 — 정확히는 삼각대를 어디에 놓을지.

    이 리그는 바닥 앵커가 없고 삼각대/마그넷 베이스에 올라간다(§6). 그러니
    작업물과 팔의 상대 배치는 설계값이 아니라 용접사가 매번 정하는 값이고,
    위빙 시뮬레이션이 먼저 답해야 하는 것이 그 자리다.

    푸는 방향을 뒤집는다. 작업물 자리를 먼저 찍고 거기에 팔을 맞추는 대신,
    **팔을 편한 자세에 두고 토치 축만 그 용접 자세가 요구하는 방향으로
    돌린 뒤, 그 결과 TCP 가 간 자리에 작업물을 놓는다.** 용접 자세가 구속하는
    것은 중력에 대한 토치 축 방향뿐이고 작업대 위치는 자유값이기 때문이다.
    목표점을 격자로 훑는 방식은 대부분의 격자점이 애초에 도달 불가라 느리고
    (3G 에서 80 초), 4G 는 아예 못 찾았다.

    자세 후보는 J2·J4 격자에 J5 롤을 곁들인다. J2·J4 가 팔의 평면 자세(뻗은
    정도와 방향)를 다 정하고, J5 는 손목이 평면 밖으로 나가야 하는 2G·4G 를
    위한 것이다. 후보마다 위치 자유 IK 를 한 번 돌리고, 다음 셋을 통과한 것
    중 관절 여유가 가장 큰 자세를 고른다.
        · 사용 반경 1,246 mm 안 (그 너머는 위빙 대역이 공진에 물린다)
        · 야코비안 조건수 ≤ 20 (수용 시험 4d)
        · 관절 여유 최대 (위빙이 스톱에 닿지 않게)
    조건수를 넣는 것이 중요하다. 여유만 보고 고르면 2G 26.7 · 3G 45.7 ·
    4G 35.3 이 나와 네 자세 중 셋이 4d 에서 떨어진다. 조건수를 걸면 여유가
    0.80 → 0.25~0.44 로 줄지만 넷 다 통과한다 — 이 팔에서 용접 자세를
    바꾼다는 것은 배치를 다시 고른다는 뜻이고, 그 판단 근거가 이 셋이다.

    마지막에 방위각을 정규화한다 — 팔 전체를 J1 로 돌려 TCP 를 정면에 놓고
    작업물도 같은 각만큼 돌린다. 중력축 둘레 회전은 용접 자세를 바꾸지 않고
    (1G 는 어느 방향에서 봐도 1G 다) 팔은 J1 축 대칭이라, 같은 해를 보기 좋은
    방향으로 옮기는 것뿐이다.
    """
    max_radius = max_radius or cfg.max_radius or USABLE_RADIUS_M
    R_w0 = workpiece_rotation(cfg.position, 0.0)
    R_tool0 = R_w0 @ torch_attitude(cfg.work, cfg.drag)
    zeros = np.zeros(chain.n)
    shoulder = chain.frames(zeros)[0]['link2'][1]

    best = None
    for j2 in j2_grid:
        for j4 in j4_grid:
            for j5 in j5_grid:
                seed = np.clip(np.deg2rad([0.0, j2, 0.0, j4, j5, 0.0, 0.0]),
                               chain.lower, chain.upper)
                q, info = chain.ik(zeros, R_tool0, seed, with_position=False)
                if not info.converged:
                    continue
                radius = chain.reach(q)
                if radius > max_radius:
                    continue
                cond = chain.condition_number(q)
                if cond > max_cond:
                    continue
                margin = chain.limit_margin(q)
                # 여유가 같으면 가까운 쪽 — 강성이 1/L³ 이라 공진이 올라간다.
                score = margin - 0.02 * (radius / max_radius)
                if best is None or score > best[0]:
                    best = (score, margin, q, radius, cond)
    if best is None:
        raise ValueError(
            f'{cfg.position} 자세를 사용 반경 {max_radius * 1000:.0f} mm · '
            f'조건수 {max_cond:.0f} 안에서 만들 수 없다 — 토치 각도'
            f'(drag {cfg.drag_deg}° · work {cfg.work_deg}°)가 손목 가동범위'
            f' 밖이거나 팔이 너무 뻗어야 한다')

    _, margin, q, radius, cond = best
    p_tcp = chain.fk(q)[1]
    # 방위각 정규화: 팔을 돌려 TCP 를 정면(cfg.azimuth)으로 가져온다.
    phi = cfg.azimuth - math.atan2(p_tcp[1], p_tcp[0])
    q = q.copy()
    q[0] = np.clip(q[0] + phi, chain.lower[0], chain.upper[0])
    R_w = rot_z(phi) @ R_w0
    p_tcp = chain.fk(q)[1]

    d = p_tcp - shoulder
    elevation = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
    origin = p_tcp - cfg.standoff * R_w[:, 2]
    return Placement(origin, R_w, radius, elevation, q, margin, cond)


# ── 구조 응답 · 인코더 ────────────────────────────────────────────
def resonance_hz(radius_m):
    """반경별 1차 공진 [Hz]. arm_design.html §2 도면 V 의 곡선.

    캔틸레버 강성이 1/L³ 이므로 f_n ∝ L^-1.5 이고, 사용 반경 1,246 mm 에서
    21.0 Hz 를 지나간다. 문서가 본문에 적어 둔 두 점 — 1,000 mm 29 Hz,
    900 mm 34 Hz — 과 각각 0.7 %, 0.6 % 안에서 맞는다.
    """
    return F_N_AT_USABLE_HZ * (USABLE_RADIUS_M / np.asarray(radius_m)) ** 1.5


def radius_for_amplitude_tol(frequency_hz, tol=AMPLITUDE_TOL):
    """그 주파수에서 진폭 오차 tol 을 만족하는 최대 반경 [m].

    구조 몫이 −(f/f_n)² 이므로 f_n ≥ f/√tol 이 필요하고, 공진이 L^-1.5 로
    올라가니 반경은 (21 Hz / f_n)^(2/3) 배까지다. 위빙 대역이 작업 반경을
    자른다는 §2 의 결론을 주파수 하나에 대해 되풀어 쓴 것이다.
    """
    if tol <= 0.0:
        return 0.0
    f_need = frequency_hz / math.sqrt(tol)
    return USABLE_RADIUS_M * (F_N_AT_USABLE_HZ / f_need) ** (2.0 / 3.0)


def frame_from_axis(z, hint=(1.0, 0.0, 0.0)):
    """단위벡터를 +Z 로 갖는 회전행렬 하나. 축만 구속하는 과제의 목표 자세용."""
    z = np.asarray(z, float) / np.linalg.norm(z)
    a = np.asarray(hint, float)
    if abs(float(np.dot(a, z))) > 0.95:
        a = np.array([0.0, 0.0, 1.0])
    x = a - np.dot(a, z) * z
    x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


def encoder_side(t, P, f_n, zeta=ZETA, valid_ratio=0.5):
    """토치 끝 참 경로 → 인코더 체인이 보는 강체 경로.

    링크가 휘므로 손잡이 쪽(=인코더가 재는 강체 운동)과 토치 끝은 같지 않다.
    1자유도 진동계로 보면 X_tip(f) = H(f)·X_handle(f),
        H(f) = 1 / (1 − (f/f_n)² + 2iζ(f/f_n))
    이라 인코더 쪽은 X_tip 에 H⁻¹ 을 건 것이다. 기본파에서 진폭 차이가
    (f/f_n)² 이고, 이 식에 3 Hz · 2 % 를 넣고 풀면 f_n = 21.4 Hz 가 나온다
    — 설계 문서의 21 Hz 기준선이 나온 자리가 여기다.

    직선 추세(이송)는 0 Hz 라 H 가 1 이므로 빼고 걸었다가 되돌린다. 모델이
    유효한 것은 공진 아래뿐이라 f_n·valid_ratio 위 성분은 손대지 않는다 —
    zigzag 의 모서리처럼 고차 성분이 (f/f_n)² 로 증폭되는 것은 이 모델이
    답할 수 있는 범위 밖이다.
    """
    t = np.asarray(t, float)
    P = np.asarray(P, float)
    dt = float(np.median(np.diff(t)))
    A = np.column_stack([np.ones_like(t), t])
    trend = A @ np.linalg.lstsq(A, P, rcond=None)[0]
    resid = P - trend

    f = np.fft.rfftfreq(len(t), dt)
    r = f / f_n
    h_inv = (1.0 - r ** 2) + 2j * zeta * r
    h_inv[r > valid_ratio] = 1.0
    return trend + np.fft.irfft(np.fft.rfft(resid, axis=0) * h_inv[:, None],
                                n=len(t), axis=0)


def encoder_readout(Q, joint_names, rng, harmonic_share=0.5, order=2,
                    grades=None):
    """관절 참값 → 인코더가 읽은 값. 등급 ±X″ 를 계통 반 · 랜덤 반으로 나눈다.

    계통 성분을 각도의 고조파로 두는 것이 요점이다. 링 인코더의 등급 오차는
    대부분 각도에 따라 반복되는 성분이라, 위빙처럼 몇 도만 왕복하는 운동에는
    거의 상수로 들어와 진폭 추정에서 상쇄된다. 백색으로만 모델링하면 그
    상쇄가 사라져 인코더가 실제보다 나빠 보인다. 차수를 2 로 두는 것은
    리드헤드 2개를 180° 대향시켜 1차(편심)를 상쇄했기 때문이다
    (params.scad HEADS = 2).
    """
    grades = grades or ENCODER_ARCSEC
    g = np.array([math.radians(grades[n] / 3600.0) for n in joint_names])
    phase = rng.uniform(0.0, 2.0 * np.pi, len(g))
    sysmatic = (harmonic_share * g) * np.sin(order * Q + phase)
    white = ((1.0 - harmonic_share) * g) * rng.uniform(-1.0, 1.0, Q.shape)
    return Q + sysmatic + white


# ── 시연 한 건 ────────────────────────────────────────────────────
@dataclass
class Demo:
    """시연 하나를 끝까지 통과시킨 결과. 좌표는 따로 적은 것 말고 작업물 프레임."""
    cfg: WeaveConfig
    place: Placement
    traj: object = field(repr=False)          # 주입 궤적 (스키마 v1)
    f_n: float                                # 그 배치의 1차 공진 [Hz]
    P_true: np.ndarray = field(repr=False)    # 토치 끝 참값
    P_meas: np.ndarray = field(repr=False)    # 인코더가 기록한 TCP
    R_meas: np.ndarray = field(repr=False)
    Q: np.ndarray = field(repr=False)         # 관절 참값
    Q_read: np.ndarray = field(repr=False)    # 인코더 읽은 값
    diag: dict = field(repr=False)
    margins: np.ndarray = field(repr=False)   # 표본×관절, 가동범위 대비 여유

    @property
    def margin_min(self):
        return float(self.margins.min())

    def tight_joint(self, names):
        return names[int(self.margins.min(axis=0).argmin())]


def simulate(chain, cfg, rng=None, place=None, flex=True, encoder=True):
    """시연 한 건을 물리적 순서대로 통과시킨다 → Demo.

        주입(토치 끝 참값) → 구조(링크 휨) → IK → 인코더 → FK(기록)

    구조와 인코더를 각각 끌 수 있게 둔 것은 오차가 어디서 왔는지 가르기
    위해서다. 둘 다 끄면 남는 것은 IK 잔차와 extract() 자체 편향뿐이다.

    "인코더가 읽는 것은 손잡이 쪽" 이라는 것이 이 순서의 요점이다. 링크가
    휘므로 인코더가 재는 강체 운동과 토치 끝의 실제 운동이 다르고, 그 차이가
    바로 수용 시험 4 가 재는 값이다.
    """
    rng = rng if rng is not None else np.random.default_rng(0)
    place = place or place_seam(chain, cfg)
    traj = generate(cfg)
    f_n = float(resonance_hz(place.radius))

    P_true = traj.positions
    P_enc = encoder_side(traj.t, P_true, f_n) if flex else P_true
    P_base = place.origin + P_enc @ place.rotation.T
    R_base = np.array([place.rotation @ quat_wxyz_to_matrix(q)
                       for q in traj.quaternions_wxyz])

    Q, diag = chain.solve_path(P_base, R_base, q_seed=place.q_start)
    Q_read = (encoder_readout(Q, chain.joint_names, rng) if encoder else Q)
    P_fk, R_fk = chain.fk_path(Q_read)
    P_meas = (P_fk - place.origin) @ place.rotation
    R_meas = np.einsum('ji,njk->nik', place.rotation, R_fk)
    margins = np.minimum(Q - chain.lower, chain.upper - Q) / chain.half_range
    return Demo(cfg, place, traj, f_n, P_true, P_meas, R_meas, Q, Q_read,
                diag, margins)


def recorded_trajectory(demo, trial_id=None):
    """Demo → 인코더가 기록한 스키마 v1 Trajectory.

    캡처 리그가 실제로 내놓을 파일이 이것이다 — 참값이 아니라 구조와 인코더를
    통과한 값. 메타의 weaving 블록에는 주입값(정답)을 그대로 남긴다. 합성
    데이터에만 정답이 있다는 스키마 관례가 여기서도 성립하고,
    weave_params.compare_to_meta() 가 그걸 바로 읽는다.
    """
    from mycobot_280_lfd_data.schema import Trajectory

    meta = dict(demo.traj.meta)
    if trial_id:
        meta['trial_id'] = trial_id
    meta['workpiece'] = demo.place.meta_patch()
    meta['generator'] = dict(meta['generator'])
    meta['generator'].update({
        'recorded': True,
        'placement': {
            'radius_m': round(float(demo.place.radius), 4),
            'elevation_deg': round(float(demo.place.elevation_deg), 2),
            'condition_number': round(float(demo.place.cond), 2)},
        'first_resonance_hz': round(demo.f_n, 2),
        'encoder_grades_arcsec': dict(ENCODER_ARCSEC)})
    quats = np.array([matrix_to_quat_wxyz(R) for R in demo.R_meas])
    data = np.column_stack([demo.traj.t, demo.P_meas, quats])
    return Trajectory(meta=meta, data=data)
