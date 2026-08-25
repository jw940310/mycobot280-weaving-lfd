"""NAR Scribe Arm 순·역기구학 — URDF 하나에서 뽑아 쓰는 수치 IK.

계측 암에는 MoveIt 설정이 없다. 계획할 것이 없어서다 — 사람이 팔을 잡고
움직이고 인코더는 각도를 읽을 뿐이다. 그런데 위빙 시뮬레이션은 정확히 그
반대를 묻는다: "토치 끝이 이 궤적을 그렸다면 관절 7개는 어떻게 돌았는가."
그래서 IK 가 필요하고, move_group 을 띄우지 않고 여기서 직접 푼다.

체인은 URDF 에서 파싱한다. 치수를 손으로 옮기지 않는 것이 이 리그 코드의
규칙이고(cad/params.scad 가 정본, build_cad.py 가 URDF 를 만든다) 계측 쪽도
예외가 아니다. 이 파일이 쓰는 숫자는 xacro 산출물에서 읽은 origin·axis·limit
뿐이다.

푸는 방식은 감쇠최소자승(DLS) + 영공간 관절한계 회피다.
  * 7축인데 과제는 6 자유도라 여유가 1 남는다. 그 여유를 관절을 한계에서
    떼어놓는 데 쓴다 — 이 팔에서 먼저 한계에 닿는 것은 J6(±30°)이고 그
    ±30° 자체가 간섭 스윕이 잘라낸 값이다(arm_design.html §13).
  * 감쇠는 최소특이값에 연동해 특이점 근처에서만 켠다.
  * 조건수를 함께 돌려준다 — 수용 시험 4d 의 판정선(≤ 20)이 그 값이다.
    위치 행은 특성길이(기계적 도달 L4+L3+L2)로 나눠 무차원화한다. 안 그러면
    m 과 rad 를 한 행렬에 섞어 놓고 조건수를 재는 셈이 된다.
"""
import math
import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

import numpy as np

ROOT_LINK = 'base'
TIP_LINK = 'torch_tcp'
SHOULDER_LINK = 'link2'      # 도달 반경 기준점 — build_cad.py 검사와 같은 정의
DESCRIPTION_PKG = 'nar_scribe_arm_description'
XACRO_REL = os.path.join('urdf', 'nar_scribe_arm.urdf.xacro')

# 특이점 판정: 최소특이값이 이보다 작아지면 감쇠를 켠다 [무차원 야코비안 기준]
SIGMA_DAMP_ON = 0.05


def rpy_matrix(rpy):
    """URDF 고정축 RPY [rad] → 회전행렬 R = Rz(yaw)·Ry(pitch)·Rx(roll)."""
    cr, sr = math.cos(rpy[0]), math.sin(rpy[0])
    cp, sp = math.cos(rpy[1]), math.sin(rpy[1])
    cy, sy = math.cos(rpy[2]), math.sin(rpy[2])
    return np.array([
        [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
        [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
        [-sp, cp * sr, cp * cr],
    ])


def axis_matrix(axis, theta):
    """축·각 → 회전행렬 (로드리게스). axis 는 단위벡터여야 한다."""
    k = np.asarray(axis, float)
    K = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return np.eye(3) + math.sin(theta) * K + (1.0 - math.cos(theta)) * (K @ K)


def so3_log(R):
    """회전행렬 → 회전벡터(축×각). IK 의 자세 오차항이 이것이다."""
    c = np.clip((np.trace(R) - 1.0) * 0.5, -1.0, 1.0)
    theta = math.acos(c)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if theta < 1e-8:
        return 0.5 * w                      # sin θ ≈ θ — 소각도 안전
    if theta > math.pi - 1e-6:
        # θ≈π 에서는 위 식의 분모가 0 이라 대각선에서 축을 뽑는다.
        A = (R + np.eye(3)) * 0.5
        axis = np.sqrt(np.clip(np.diag(A), 0.0, None))
        i = int(np.argmax(axis))
        axis = A[:, i] / max(axis[i], 1e-12)
        axis = axis / np.linalg.norm(axis)
        if np.dot(axis, w) < 0:
            axis = -axis
        return axis * theta
    return w * (theta / (2.0 * math.sin(theta)))


def quat_wxyz_to_matrix(q):
    """w-first 쿼터니언 → 회전행렬 (스키마 v1 이 w-first 라 경계가 여기다)."""
    w, x, y, z = (float(v) for v in q)
    n = math.sqrt(w * w + x * x + y * y + z * z)
    w, x, y, z = w / n, x / n, y / n, z / n
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def matrix_to_quat_wxyz(R):
    """회전행렬 → w-first 쿼터니언 (Shepperd — 가장 큰 성분에서 뽑는다)."""
    tr = R[0, 0] + R[1, 1] + R[2, 2]
    if tr > 0.0:
        s = math.sqrt(tr + 1.0) * 2.0
        q = [0.25 * s, (R[2, 1] - R[1, 2]) / s,
             (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2.0
        q = [(R[2, 1] - R[1, 2]) / s, 0.25 * s,
             (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s]
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2.0
        q = [(R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s,
             0.25 * s, (R[1, 2] + R[2, 1]) / s]
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2.0
        q = [(R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s,
             (R[1, 2] + R[2, 1]) / s, 0.25 * s]
    q = np.array(q)
    q = q / np.linalg.norm(q)
    return q if q[0] >= 0.0 else -q          # 반구 고정 — 부호 뒤집힘 방지


def _perp(v):
    """v 에 수직인 단위벡터 하나. 공구축이 정확히 반대일 때만 쓰인다."""
    a = (np.array([1.0, 0.0, 0.0]) if abs(v[0]) < 0.9
         else np.array([0.0, 1.0, 0.0]))
    w = np.cross(v, a)
    return w / np.linalg.norm(w)


@dataclass
class Segment:
    """체인 한 마디: 고정 오프셋 뒤에 (있으면) 회전관절 하나."""
    link: str
    R_off: np.ndarray = field(repr=False)
    p_off: np.ndarray = field(repr=False)
    joint: str = None
    axis: np.ndarray = field(default=None, repr=False)
    lower: float = 0.0
    upper: float = 0.0


@dataclass
class IkInfo:
    """IK 한 번의 결과 요약."""
    converged: bool
    iters: int
    err_p: float          # 위치 잔차 [m]
    err_r: float          # 자세(공구축) 잔차 [rad]
    cond: float           # 과제 야코비안 조건수 — 감쇠 판단용 내부값
    # 수용 시험 4d 가 기록하는 조건수는 이것이 아니라
    # Chain.condition_number(q) 쪽이다 (전 6행 무차원 야코비안 기준).
    sigma_min: float


class Chain:
    """root→tip 직렬 체인의 FK / 야코비안 / DLS IK."""

    def __init__(self, segments, char_length=None):
        self.segments = list(segments)
        movable = [s for s in self.segments if s.joint is not None]
        self.joint_names = [s.joint for s in movable]
        self.lower = np.array([s.lower for s in movable])
        self.upper = np.array([s.upper for s in movable])
        self.n = len(movable)
        self.center = 0.5 * (self.lower + self.upper)
        self.half_range = 0.5 * (self.upper - self.lower)
        self.tip = self.segments[-1].link
        # 조건수 무차원화용 특성길이 — 영점 자세의 어깨→TCP 거리. 최대 도달
        # 1,293 mm 와 0.4 % 밖에 차이 나지 않고, 어차피 정규화 상수다.
        self.char_length = char_length or self.reach(np.zeros(self.n))

    # ── 순기구학 ────────────────────────────────────────────────
    def frames(self, q):
        """링크별 (R, p) dict. 야코비안이 쓰는 관절 축/원점도 같이 만든다."""
        R, p = np.eye(3), np.zeros(3)
        out, axes, origins, k = {}, [], [], 0
        for seg in self.segments:
            p = p + R @ seg.p_off
            R = R @ seg.R_off
            if seg.joint is not None:
                axes.append(R @ seg.axis)
                origins.append(p.copy())
                R = R @ axis_matrix(seg.axis, q[k])
                k += 1
            out[seg.link] = (R.copy(), p.copy())
        return out, np.array(axes), np.array(origins)

    def fk(self, q):
        """tip 링크의 (R, p) — 자세와 위치 [m]. frames() 와 순서를 맞췄다."""
        out, _, _ = self.frames(q)
        return out[self.segments[-1].link]

    def reach(self, q):
        """어깨(J2 축)에서 TCP 까지의 거리 [m] — 사용 반경의 정의."""
        out, _, _ = self.frames(q)
        return float(np.linalg.norm(out[self.segments[-1].link][1]
                                    - out[SHOULDER_LINK][1]))

    def jacobian(self, q):
        """기하 야코비안 (6×n). 상단 3행 = 선속도, 하단 3행 = 각속도."""
        out, axes, origins = self.frames(q)
        p_tip = out[self.segments[-1].link][1]
        J = np.empty((6, self.n))
        J[:3] = np.cross(axes, p_tip - origins).T
        J[3:] = axes.T
        return J

    def scaled_jacobian(self, q):
        """무차원 야코비안 — 위치 행을 특성길이로 나눈다 (조건수용).

        수용 시험 4d 가 "7축 야코비안 조건수 ≤ 20" 을 요구하는데, 무차원화
        없이 m 과 rad 를 한 행렬에 두고 조건수를 재면 그 값이 길이 단위에
        따라 달라진다. 특성길이로 나눠 두 블록을 같은 저울에 올린다.
        """
        J = self.jacobian(q)
        return np.vstack([J[:3] / self.char_length, J[3:]])

    def condition_number(self, q):
        """무차원 야코비안 조건수 — 수용 시험 4d 의 기록값."""
        sv = np.linalg.svd(self.scaled_jacobian(q), compute_uv=False)
        return float(sv[0] / max(sv[-1], 1e-12))

    # ── 역기구학 ────────────────────────────────────────────────
    def _limit_gradient(self, q):
        """관절을 가동범위 중앙으로 당기는 기울기. 좁은 관절일수록 세다.

        1/r² 가중이 요점이다. J6 은 ±30°, J1 은 ±180° 라 같은 1° 이탈이라도
        J6 쪽이 36배 급하다 — 실제로 이 팔에서 한계에 닿는 것은 J6 뿐이다.
        """
        return (q - self.center) / self.half_range ** 2

    def _step(self, Js, es, q, free, lam, null_gain, rank_tol=1e-6):
        """자유 관절만으로 푼 DLS 스텝 + 영공간 한계회피 → (dq, 특이값).

        야코비안과 오차를 둘 다 특성길이로 무차원화한 뒤 푼다. m 와 rad 를
        한 최소자승에 섞어 넣으면 둘 사이 가중이 팔 길이에 따라 정해진다.

        영공간은 계수(rank)를 재서 잡는다. 축 정렬 과제는 행이 3 이어도
        계수가 2 라 (토치 자체축 둘레는 구속하지 않는다) 고정된 6 으로
        자르면 자유도 하나를 잃는다.
        """
        dq = np.zeros(self.n)
        U, sv, Vt = np.linalg.svd(Js[:, free], full_matrices=True)
        rank = int((sv > rank_tol * max(sv[0], 1e-30)).sum())
        proj = (U.T @ es)[:rank]
        dqf = Vt[:rank].T @ ((sv[:rank] / (sv[:rank] ** 2 + lam ** 2)) * proj)
        if Vt.shape[0] > rank:
            N = Vt[rank:].T
            g = self._limit_gradient(q)[free]
            dqf = dqf + N @ (N.T @ (-null_gain * g))
        dq[free] = dqf
        return dq, sv[:rank]

    def task(self, q, p_d, R_d, orientation='axis', with_position=True):
        """과제 오차와 야코비안 → (e, J, R, p).

        orientation='axis' 는 **공구축 방향만** 맞추는 5 자유도 과제다.
        용접에서 토치를 배럴축 둘레로 굴리는 것은 자유값이다 — 작업각과
        진행각이 자세를 다 정하고 나머지 하나는 아무 값이어도 같은 비드가
        나온다. 그걸 6 자유도로 묶으면 J7 이 실제로는 배럴축이 아니라
        전완축 둘레 회전(공구축과 60° 벌어져 있다)이라 손목이 금방 막힌다 —
        2G·4G 가 그래서 하나도 풀리지 않았다.
        'full' 은 자세 전부를 맞춘다. 캘리브레이션처럼 롤까지 정해야 하는
        과제에 쓴다.

        with_position=False 면 위치를 놓아준다 — "팔을 편한 자세에 두고 토치만
        필요한 방향으로 돌려라". 작업물을 어디에 놓을지 정할 때 쓴다(§배치).
        """
        out, axes, origins = self.frames(q)
        R, p = out[self.tip]
        J = np.empty((6, self.n))
        J[:3] = np.cross(axes, p - origins).T
        J[3:] = axes.T
        if orientation == 'full':
            e = np.concatenate([p_d - p, so3_log(R_d @ R.T)])
            return (e, J, R, p) if with_position else (e[3:], J[3:], R, p)
        z, z_d = R[:, 2], R_d[:, 2]
        cross = np.cross(z, z_d)
        angle = math.atan2(float(np.linalg.norm(cross)), float(np.dot(z, z_d)))
        n = np.linalg.norm(cross)
        e_r = cross * (angle / n) if n > 1e-12 else (
            np.zeros(3) if angle < 1e-9 else _perp(z) * angle)
        # 공구축 둘레 성분을 과제에서 뺀다 — 그 방향은 구속하지 않는다.
        J_r = (np.eye(3) - np.outer(z, z)) @ J[3:]
        if not with_position:
            return e_r, J_r, R, p
        return np.concatenate([p_d - p, e_r]), np.vstack([J[:3], J_r]), R, p

    def ik(self, p_d, R_d, q_seed, tol_p=2e-5, tol_r=2e-4, max_iters=40,
           damping=0.05, step_max=0.15, null_gain=0.05, patience=6,
           orientation='axis', with_position=True):
        """포즈 하나를 푼다 → (q, IkInfo). q_seed 에서 출발하는 국소 해다.

        한계 처리는 클램핑 반복이다. 한계에 닿은 관절이 또 바깥으로 밀리면
        그 관절을 잠그고 나머지로 다시 푼다. 잘라내기만 하면 매 반복이 같은
        방향으로 밀다가 잘리기를 되풀이해 제자리에 선다 — J6(±30°)에서
        실제로 그렇게 막혔다.

        patience 회 동안 잔차가 줄지 않으면 못 푸는 포즈로 보고 접는다.
        자세 탐색이 IK 를 수십 번 부르므로 못 푸는 쪽이 빨리 끝나야 한다.
        """
        q = np.clip(np.asarray(q_seed, float).copy(), self.lower, self.upper)
        L = self.char_length
        best_err, stall = np.inf, 0
        info = None
        for it in range(1, max_iters + 1):
            e, J, _, _ = self.task(q, p_d, R_d, orientation, with_position)
            if with_position:
                err_p = float(np.linalg.norm(e[:3]))
                err_r = float(np.linalg.norm(e[3:]))
                Js = np.vstack([J[:3] / L, J[3:]])
                es = np.concatenate([e[:3] / L, e[3:]])
            else:
                err_p, err_r, Js, es = 0.0, float(np.linalg.norm(e)), J, e

            scale = err_p / L + err_r
            if scale < best_err * 0.99:
                best_err, stall = scale, 0
            else:
                stall += 1

            free = np.ones(self.n, dtype=bool)
            sv_full = None
            for _ in range(self.n):
                dq, sv = self._step(Js, es, q, free, 0.0, null_gain)
                if sv_full is None:
                    sv_full = sv          # 조건수는 전 관절 기준으로 잰다
                    lam = damping * max(
                        0.0, 1.0 - (sv[-1] / SIGMA_DAMP_ON) ** 2)
                    if lam > 0.0:
                        dq, _ = self._step(Js, es, q, free, lam, null_gain)
                stuck = (((q <= self.lower + 1e-12) & (dq < 0.0))
                         | ((q >= self.upper - 1e-12) & (dq > 0.0))) & free
                if not stuck.any() or free.sum() <= 1:
                    break
                free &= ~stuck                   # 잠그고 나머지로 다시
            info = IkInfo(err_p <= tol_p and err_r <= tol_r, it, err_p, err_r,
                          float(sv_full[0] / max(sv_full[-1], 1e-12)),
                          float(sv_full[-1]))
            if info.converged or stall >= patience:
                return q, info
            big = np.abs(dq).max()
            if big > step_max:
                dq *= step_max / big
            q = np.clip(q + dq, self.lower, self.upper)
        return q, info

    def limit_margin(self, q):
        """가동범위 대비 여유의 최솟값 [0=한계, 1=중앙]. 자세 고르기 점수."""
        return float(np.min(np.minimum(q - self.lower, self.upper - q)
                            / self.half_range))

    def find_posture(self, p_d, R_d, j2_grid=(-20.0, 20.0, 60.0, 100.0, 140.0),
                     j4_grid=(0.0, 40.0, 80.0, 120.0), good_enough=0.30, **kw):
        """포즈 하나를 여러 시드에서 풀어 관절 여유가 가장 큰 해를 고른다.

        여유 자유도가 1 이라 같은 TCP 포즈에 자세가 한 무리로 있다. 그 중
        관절이 한계에서 가장 먼 것을 고른다 — 되는 해가 아니라 견디는 해.

        시드 격자가 J2·J4 인 이유는 이 둘이 팔의 평면 자세를 다 정하기
        때문이다. J2 는 음수까지 훑는다 — 위보기(4G)·수평(2G)에서는 공구축이
        위나 옆을 향해야 해서 어깨가 뒤로 넘어간다.

        다만 이 팔에서 J6 을 정하는 것은 시드가 아니라 작업물 배치다. 토치
        자세와 도달 거리가 J2+J4 를 묶고 J6 은 그 나머지로 결정된다 — 도면 W
        의 작업 자세가 J6 29°/±30° 인 것이 그래서다. 여유가 안 나오면 여기가
        아니라 weave.place_seam() 이 답을 갖고 있다.
        """
        yaw = math.atan2(p_d[1], p_d[0])
        best, best_score = None, -np.inf
        for j2 in j2_grid:
            for j4 in j4_grid:
                seed = np.clip(np.array([yaw, math.radians(j2), 0.0,
                                         math.radians(j4), 0.0, 0.0, 0.0]),
                               self.lower, self.upper)
                q, info = self.ik(p_d, R_d, seed, **kw)
                if not info.converged:
                    continue
                score = self.limit_margin(q)
                if score > best_score:
                    best, best_score = (q, info), score
                if best_score >= good_enough:
                    return best
        if best is None:
            raise ValueError('첫 포즈를 어느 자세에서도 풀지 못했다 — '
                             '작업물이 작업역 밖이거나 토치 각도가 과하다')
        return best

    def solve_path(self, positions, rotations, q_seed=None, null_gain=0.0,
                   **kw):
        """포즈열을 순서대로 푼다 (직전 해로 웜스타트) → (Q, 진단 dict).

        웜스타트가 핵심이다. 매 표본을 독립으로 풀면 여유 자유도가 표본마다
        다른 해로 튀어 관절 궤적이 불연속이 된다 — 인코더 스트림을 흉내 내는
        것이 목적인데 그러면 미분값이 전부 쓰레기가 된다.

        경로 추종에서는 영공간 한계회피를 끈다(null_gain=0). 켜 두면 여유
        자유도가 표본마다 조금씩 밀려 궤적 위에서 적분된다 — 3G 위빙에서
        J5 가 63° 흘러가 조건수가 17 → 320 이 됐다. 사람은 자세를 잡고
        위빙만 하지 팔을 재구성하지 않으므로, 자세를 고르는 것은 시작할 때
        한 번(place_seam)이고 그 다음은 붙들고 있는 것이 맞다.
        """
        n = len(positions)
        Q = np.empty((n, self.n))
        err_p = np.empty(n)
        err_r = np.empty(n)
        cond = np.empty(n)
        sigma = np.empty(n)
        iters = np.empty(n, dtype=int)
        fail = 0
        if q_seed is None:
            q, _ = self.find_posture(positions[0], rotations[0], **kw)
        else:
            q = np.asarray(q_seed, float)
        for i in range(n):
            q, info = self.ik(positions[i], rotations[i], q,
                              null_gain=null_gain, **kw)
            Q[i] = q
            err_p[i], err_r[i] = info.err_p, info.err_r
            cond[i] = self.condition_number(q)     # 수용 시험 4d 의 정의
            sigma[i], iters[i] = info.sigma_min, info.iters
            fail += not info.converged
        return Q, {'err_p': err_p, 'err_r': err_r, 'cond': cond,
                   'sigma_min': sigma, 'iters': iters, 'n_fail': fail}

    def fk_path(self, Q):
        """관절 궤적 → TCP 위치 (N×3) · 자세 (N×3×3). 인코더 → TCP 되풀기."""
        P = np.empty((len(Q), 3))
        R = np.empty((len(Q), 3, 3))
        for i, q in enumerate(Q):
            R[i], P[i] = self.fk(q)
        return P, R


def urdf_xml(path=None):
    """URDF XML 문자열. path 가 없으면 description 패키지의 xacro 를 편다."""
    if path is None:
        from ament_index_python.packages import get_package_share_directory
        path = os.path.join(get_package_share_directory(DESCRIPTION_PKG),
                            XACRO_REL)
    path = str(path)
    if path.endswith(('.xacro', '.xml')):
        import xacro
        return xacro.process_file(path).toxml()
    with open(path, encoding='utf-8') as f:
        return f.read()


def build_chain(xml_text=None, root=ROOT_LINK, tip=TIP_LINK):
    """URDF → Chain. root→tip 사이의 관절만 담는다 (고정관절도 포함)."""
    robot = ET.fromstring(xml_text if xml_text is not None else urdf_xml())
    by_child = {}
    for j in robot.findall('joint'):
        origin = j.find('origin')
        xyz = np.array([float(v) for v in
                        (origin.get('xyz', '0 0 0') if origin is not None
                         else '0 0 0').split()])
        rpy = np.array([float(v) for v in
                        (origin.get('rpy', '0 0 0') if origin is not None
                         else '0 0 0').split()])
        axis_el = j.find('axis')
        axis = (np.array([float(v) for v in axis_el.get('xyz').split()])
                if axis_el is not None else None)
        if axis is not None:
            axis = axis / np.linalg.norm(axis)
        limit = j.find('limit')
        lo, up = (0.0, 0.0)
        if limit is not None:
            lo = float(limit.get('lower', 0.0))
            up = float(limit.get('upper', 0.0))
        by_child[j.find('child').get('link')] = (
            j.find('parent').get('link'), j.get('name'), j.get('type'),
            rpy_matrix(rpy), xyz, axis, lo, up)

    order, link = [], tip
    while link != root:
        if link not in by_child:
            raise ValueError(f'{root} → {tip} 체인이 끊겼다: {link} 의 부모 없음')
        parent, name, jtype, R_off, p_off, axis, lo, up = by_child[link]
        if jtype in ('revolute', 'continuous'):
            order.append(Segment(link, R_off, p_off, name, axis, lo, up))
        elif jtype == 'fixed':
            order.append(Segment(link, R_off, p_off))
        else:
            raise ValueError(f'지원하지 않는 관절 형식: {name} ({jtype})')
        link = parent
    order.reverse()
    return Chain(order)
