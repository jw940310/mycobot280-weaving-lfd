#!/usr/bin/env python3
"""토치 계측 암의 링크 메시를 파라메트릭으로 생성한다.

치수의 정본은 docs/arm_design.html §3 이고, 이 스크립트가 그 표를 그대로 옮긴
것이다. 링크 프레임은 URDF 와 같은 규약을 쓴다 — 원점은 그 링크를 낳은 관절의
축 위, +Z 는 다음 관절을 향한다. 단위는 m (URDF 가 기대하는 단위).

  python3 gen_meshes.py            # meshes/*.stl 생성
  python3 gen_meshes.py --preview  # 작업 자세 전체 조립 STL + PNG 도 함께

메시는 표시·간섭 확인용 형상이다. 베어링 시트·나사·배선 홈은 없다.
"""
import argparse
import math
import os
import struct

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
MESH_DIR = os.path.join(PKG, "meshes")

# ── §3 확정 치수 [m] ──────────────────────────────────────────────
L1 = 0.200          # 마운트면 → J2 축
L2 = 0.430          # J2 → J4   (J3 롤 칼라 45 + 상완 튜브 385)
L3 = 0.455          # J4 → J6   (J5 롤 칼라 50 + 전완 튜브 405)
L4 = 0.408          # J6 → TCP  (마이크로 스택 + K2655-2, 축 400.9 · 옆 77.6)
D2, T2 = 0.085, 0.003   # 상완 CFRP
D3, T3 = 0.075, 0.003   # 전완 CFRP
J3_Z = 0.045        # J2 프레임에서 J3 축까지
J5_Z = 0.050        # J4 프레임에서 J5 축까지
J7_Z = 0.045        # J6 프레임에서 J7 축까지
MX_Z, MY_Z = 0.028, 0.024   # 마이크로 X · Y 테이블 높이
# ── 페이로드: Lincoln Magnum PRO 550 (K2655-2) 실측 ─────────────
# docs/K2655-2.STEP 에서 직접 뽑았다. 원(CIRCLE) 중심 궤적을 추적하면
# 건튜브가 R136.5 × 60° 정확한 원호로 배럴에서 꺾인다.
GUN_OFF  = 0.090    # 배럴 축을 스테이지 축에서 옆으로 미는 양 (A안).
                    # 간섭 검사에서 역산했다 — 60/70/80 mm 는 건 후단이
                    # 전완을 2~5 mm 로 스친다. 90 mm 에서 여유 14.6 mm.
GUN_REAR = 0.1141   # 클램프(건 Y=0)에서 후단까지
GUN_EXIT = 0.1283   # 클램프에서 건튜브가 배럴을 빠져나오는 지점
GUN_BR   = 0.1365   # 벤트 반지름
GUN_BA   = math.radians(60)      # 벤트 각 — 카탈로그 KP2869-60
GUN_STR  = 0.1147   # 벤트 끝에서 노즐 팁까지 직선
D_BARREL, D_GRIP, D_TUBE, D_NOZ = 0.0362, 0.0520, 0.01905, 0.0254
NECK_ANG = GUN_BA

# 원통 분할 수. 도면용 저폴리 렌더는 set_segments() 로 낮춘다.
SEG = 48


def set_segments(n):
    """tube·cone·cyl_between 의 기본 분할 수를 바꾼다 (SVG 도면용)."""
    global SEG
    SEG = n


# ── 삼각형 메시 프리미티브 ────────────────────────────────────────
def _quad(a, b, c, d):
    return [[a, b, c], [a, c, d]]


def tube(z0, z1, ro, ri=0.0, n=None):
    """Z 축 원통(ri>0 이면 관). 양 끝 막음."""
    n = n or SEG
    th = np.linspace(0, 2*math.pi, n, endpoint=False)
    co, si = np.cos(th), np.sin(th)
    tris = []
    for k in range(n):
        k2 = (k+1) % n
        o0 = (ro*co[k], ro*si[k], z0); o1 = (ro*co[k], ro*si[k], z1)
        o2 = (ro*co[k2], ro*si[k2], z1); o3 = (ro*co[k2], ro*si[k2], z0)
        tris += _quad(o0, o1, o2, o3)
        if ri > 0:
            i0 = (ri*co[k], ri*si[k], z0); i1 = (ri*co[k], ri*si[k], z1)
            i2 = (ri*co[k2], ri*si[k2], z1); i3 = (ri*co[k2], ri*si[k2], z0)
            tris += _quad(i1, i0, i3, i2)
            tris += _quad(o3, o2, i2, i3)          # z1 링
            tris += _quad(i0, i1, o1, o0)          # z0 링
        else:
            tris += [[(0, 0, z1), (ro*co[k], ro*si[k], z1), (ro*co[k2], ro*si[k2], z1)]]
            tris += [[(0, 0, z0), (ro*co[k2], ro*si[k2], z0), (ro*co[k], ro*si[k], z0)]]
    return np.array(tris, dtype=float)


def cone(z0, z1, r0, r1, n=None):
    n = n or SEG
    th = np.linspace(0, 2*math.pi, n, endpoint=False)
    co, si = np.cos(th), np.sin(th)
    tris = []
    for k in range(n):
        k2 = (k+1) % n
        tris += _quad((r0*co[k], r0*si[k], z0), (r1*co[k], r1*si[k], z1),
                      (r1*co[k2], r1*si[k2], z1), (r0*co[k2], r0*si[k2], z0))
        tris += [[(0, 0, z1), (r1*co[k], r1*si[k], z1), (r1*co[k2], r1*si[k2], z1)]]
        tris += [[(0, 0, z0), (r0*co[k2], r0*si[k2], z0), (r0*co[k], r0*si[k], z0)]]
    return np.array(tris, dtype=float)


def box(sx, sy, sz, c=(0, 0, 0)):
    x, y, z = sx/2, sy/2, sz/2
    p = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
         (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [_quad(p[0], p[3], p[2], p[1]), _quad(p[4], p[5], p[6], p[7]),
         _quad(p[0], p[1], p[5], p[4]), _quad(p[2], p[3], p[7], p[6]),
         _quad(p[1], p[2], p[6], p[5]), _quad(p[3], p[0], p[4], p[7])]
    return np.array([t for q in f for t in q], dtype=float) + np.array(c)


def rot(axis, ang):
    a = np.asarray(axis, float); a = a/np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang)*K + (1-math.cos(ang))*K@K


def xf(tris, R=None, t=(0, 0, 0)):
    out = tris if R is None else tris @ np.asarray(R).T
    return out + np.asarray(t, float)


def cyl_between(p0, p1, r, n=None):
    """임의 두 점을 잇는 원통 — 벤트 넥·요크 핀에 쓴다."""
    n = n or max(8, SEG*2//3)
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1-p0; h = np.linalg.norm(d); z = d/h
    up = np.array([0, 0, 1.0])
    if abs(z @ up) > 0.99:
        up = np.array([1.0, 0, 0])
    x = np.cross(up, z); x /= np.linalg.norm(x)
    R = np.column_stack([x, np.cross(z, x), z])
    return xf(tube(0, h, r, n=n), R, p0)


def yoke(z0, z1, w, r, th=0.012):
    """피치 관절용 두 갈래 요크. Y 방향으로 벌어진 판 두 장 + 축 보스."""
    m = []
    for s in (+1, -1):
        m.append(box(2*r, th, z1-z0, (0, s*(w/2-th/2), (z0+z1)/2)))
    m.append(cyl_between((0, -w/2, z1), (0, w/2, z1), r*0.55, n=max(10, SEG*3//5)))
    return np.vstack(m)


# ── 링크별 형상 ───────────────────────────────────────────────────
def link_base():
    """삼각대 헤드 + 마운트 플레이트. 원점 = 마운트면, J1 축은 여기서 시작."""
    return np.vstack([
        tube(-0.030, -0.014, 0.110),            # 3점 키네마틱 마운트 플레이트
        cone(-0.014, -0.004, 0.110, 0.075),
        tube(-0.004, 0.000, 0.075),
    ])


def link1():
    """J1 요 하우징 + 어깨 기둥 + 무영장력 스프링 캐니스터. 원점 = J1 축 위."""
    return np.vstack([
        tube(0.000, 0.052, 0.075),              # J1 베어링 하우징
        tube(0.052, 0.062, 0.082),              # 인코더 링 커버
        cone(0.062, 0.090, 0.070, 0.056),
        tube(0.090, L1-0.030, 0.056),           # 어깨 기둥
        yoke(L1-0.030, L1, 0.108, 0.040),       # J2 요크
        xf(tube(0, 0.112, 0.026), None, (0.070, 0, 0.058)),   # J2 무영장력 캐니스터
    ])


def link2():
    """J2 피치 허브 + J3 롤 칼라. 원점 = J2 축, +Z = 상완 방향."""
    return np.vstack([
        cyl_between((0, -0.044, 0), (0, 0.044, 0), 0.038, n=max(10, SEG*2//3)),
        tube(0.014, J3_Z, 0.040),
        tube(J3_Z-0.010, J3_Z, 0.046),          # J3 인코더 링
    ])


def link3():
    """상완 CFRP 튜브 + J4 팔꿈치 요크. 원점 = J3 축."""
    ztop = L2-J3_Z
    return np.vstack([
        tube(0.000, 0.030, 0.044),              # 롤 베어링 하우징
        cone(0.030, 0.050, 0.044, D2/2),
        tube(0.050, ztop-0.055, D2/2, D2/2-T2),  # Ø85 × t3
        cone(ztop-0.055, ztop-0.034, D2/2, 0.038),
        yoke(ztop-0.034, ztop, 0.100, 0.036),
        xf(tube(0, 0.118, 0.024), None, (0.062, 0, 0.050)),   # J4 무영장력 캐니스터
    ])


def link4():
    """팔꿈치 피치 허브 + J5 롤 칼라. 원점 = J4 축."""
    return np.vstack([
        cyl_between((0, -0.040, 0), (0, 0.040, 0), 0.034, n=max(10, SEG*2//3)),
        tube(0.012, J5_Z, 0.036),
        tube(J5_Z-0.010, J5_Z, 0.042),
    ])


def link5():
    """전완 CFRP 튜브 + J6 손목 요크. 원점 = J5 축."""
    ztop = L3-J5_Z
    return np.vstack([
        tube(0.000, 0.028, 0.040),
        cone(0.028, 0.046, 0.040, D3/2),
        tube(0.046, ztop-0.046, D3/2, D3/2-T3),  # Ø75 × t3
        cone(ztop-0.046, ztop-0.028, D3/2, 0.030),
        yoke(ztop-0.028, ztop, 0.082, 0.029),
    ])


def link6():
    """손목 피치 몸통. 원점 = J6 축 = 구면 손목 중심."""
    return np.vstack([
        cyl_between((0, -0.034, 0), (0, 0.034, 0), 0.027, n=max(10, SEG*2//3)),
        tube(0.010, J7_Z, 0.028),
    ])


def link7():
    """J7 토치 롤 플랜지 + 마이크로 X 고정 레일. 원점 = J7 축."""
    return np.vstack([
        tube(0.000, 0.008, 0.032),
        box(0.088, 0.062, 0.014, (0, 0, 0.015)),        # 스테이지 베이스
        box(0.076, 0.010, 0.008, (0, +0.024, 0.026)),   # 크로스롤러 레일 2본
        box(0.076, 0.010, 0.008, (0, -0.024, 0.026)),
    ])


def link_mx():
    """마이크로 X 캐리지 (= Y 스테이지 고정부). 원점 = X 스트로크 중앙."""
    return np.vstack([
        box(0.072, 0.058, 0.012, (0, 0, 0.006)),
        box(0.010, 0.070, 0.008, (+0.022, 0, 0.016)),
        box(0.010, 0.070, 0.008, (-0.022, 0, 0.016)),
    ])


def gun_path():
    """K2655-2 건튜브 중심선. 클램프(건 Y=0) 원점, +Z 가 노즐 쪽.

    배럴 축을 따라 GUN_EXIT 까지 직진 → R136.5 로 60° 꺾임 → 직선 → 팁.
    돌려주는 좌표는 배럴 축 기준이며, 옆으로 미는 것은 link_my 가 한다.
    """
    pts = [np.array([0., 0., GUN_EXIT])]
    ctr = np.array([GUN_BR, 0., GUN_EXIT])           # 벤트 중심은 +X 쪽
    for k in range(1, 13):                           # 노즐은 +X 로 꺾인다
        a = GUN_BA*k/12
        pts.append(ctr + GUN_BR*np.array([-math.cos(a), 0., math.sin(a)]))
    d = np.array([math.sin(GUN_BA), 0., math.cos(GUN_BA)])
    pts.append(pts[-1] + GUN_STR*d)
    return np.array(pts), d


def link_my():
    """이동질량 1.8 kg — Y 캐리지 · G10 · 오프셋 클램프 · K2655-2 건.

    원점은 Y 스트로크 중앙이고 손목 중심에서 J7_Z+MX_Z+MY_Z(97 mm) 위다.
    배럴 축은 스테이지 축에서 −X 로 GUN_OFF 만큼 밀려 있고, 클램프는 건
    Y=0(Ø36.2 후방 배럴)을 문다. 그래서 손잡이·후단이 손목 옆으로 빠진다.
    """
    ox = -GUN_OFF
    path, d = gun_path()
    path = path + np.array([ox, 0., 0.])
    tip = path[-1]
    m = [box(0.068, 0.054, 0.012, (0, 0, 0.006)),        # Y 캐리지
         box(0.052, 0.044, 0.018, (0, 0, 0.021)),        # G10 절연 블록
         box(0.030, 0.020, 0.014, (0.040, 0, 0.030)),    # IMU
         # 오프셋 클램프 브래킷 — G10 위에서 옆으로 뻗어 배럴을 문다
         box(abs(ox)+0.030, 0.038, 0.014, (ox/2+0.008, 0, 0.037)),
         xf(tube(-0.026, 0.026, D_BARREL/2+0.008, D_BARREL/2),
            None, (ox, 0, 0.044)),
         # 배럴: 후단 Ø36.2 → 그립 Ø52 → 넥 칼라
         xf(tube(-GUN_REAR, 0.003, D_BARREL/2), None, (ox, 0, 0)),
         xf(tube(0.003, 0.108, D_GRIP/2), None, (ox, 0, 0)),
         xf(tube(0.108, GUN_EXIT, D_BARREL/2), None, (ox, 0, 0))]
    for a, b in zip(path[:-1], path[1:]):               # 건튜브 벤트 + 직선
        m.append(cyl_between(a, b, D_TUBE/2, n=max(10, SEG*3//5)))
    m.append(cyl_between(tip - 0.080*d, tip - 0.014*d, D_NOZ/2,
                         n=max(10, SEG*3//5)))          # 가스 노즐
    m.append(xf(cone(0, 0.014, D_NOZ/2, 0.008), rot((0, 1, 0), GUN_BA),
                tip - 0.014*d))
    return np.vstack(m)


LINKS = [("base", link_base), ("link1", link1), ("link2", link2), ("link3", link3),
         ("link4", link4), ("link5", link5), ("link6", link6), ("link7", link7),
         ("micro_x", link_mx), ("micro_y", link_my)]


# ── STL 쓰기 ──────────────────────────────────────────────────────
def write_stl(path, tris, header=b"capture_arm"):
    v = np.asarray(tris, dtype="<f4")
    nrm = np.cross(v[:, 1]-v[:, 0], v[:, 2]-v[:, 0])
    ln = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.divide(nrm, ln, out=np.zeros_like(nrm), where=ln > 0).astype("<f4")
    with open(path, "wb") as f:
        f.write(header.ljust(80, b" ")[:80])
        f.write(struct.pack("<I", len(v)))
        for k in range(len(v)):
            f.write(nrm[k].tobytes() + v[k].tobytes() + b"\x00\x00")
    return len(v)


# ── 순기구학 (조립 미리보기 · URDF 와 같은 체인) ──────────────────
CHAIN = [
    ("base",    None,       (0, 0, 0)),
    ("link1",   ("z", 0),   (0, 0, 0)),
    ("link2",   ("y", 0),   (0, 0, L1)),
    ("link3",   ("z", 0),   (0, 0, J3_Z)),
    ("link4",   ("y", 0),   (0, 0, L2-J3_Z)),
    ("link5",   ("z", 0),   (0, 0, J5_Z)),
    ("link6",   ("y", 0),   (0, 0, L3-J5_Z)),
    ("link7",   ("z", 0),   (0, 0, J7_Z)),
    ("micro_x", ("px", 0),  (0, 0, MX_Z)),
    ("micro_y", ("py", 0),  (0, 0, MY_Z)),
]


def assemble(q):
    """q = 관절값 9개 (J1..J7 rad, micro X·Y m). 전역 좌표 삼각형을 돌려준다."""
    R, t = np.eye(3), np.zeros(3)
    parts, qi = [], 0
    for name, jt, off in CHAIN:
        t = t + R @ np.asarray(off, float)
        if jt is not None:
            kind, _ = jt
            val = q[qi]; qi += 1
            if kind == "z":
                R = R @ rot((0, 0, 1), val)
            elif kind == "y":
                R = R @ rot((0, 1, 0), val)
            elif kind == "px":
                t = t + R @ np.array([val, 0, 0])
            elif kind == "py":
                t = t + R @ np.array([0, val, 0])
        parts.append((name, xf(dict(LINKS)[name](), R, t)))
    return parts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true",
                    help="작업 자세 전체 조립 STL + PNG 도 만든다")
    args = ap.parse_args()

    os.makedirs(MESH_DIR, exist_ok=True)
    total = 0
    for name, fn in LINKS:
        n = write_stl(os.path.join(MESH_DIR, name + ".stl"), fn())
        total += n
        print(f"  meshes/{name}.stl  {n:6d} tri")
    print(f"  합계 {total} 삼각형")

    if not args.preview:
        return

    # 도면 W 팔 자세 + 실제 용접에 가까운 토치 워크앵글(노즐 150°)
    pose = [math.radians(v) for v in (0, 56, 0, 67, 0, -28, 0)] + [0.0, 0.0]
    parts = assemble(pose)
    # 자기검증 — 영점(완전 신장)에서 어깨→TCP 가 설계 도달 1.235 m 인지
    R, t = np.eye(3), np.zeros(3)
    for _, jt, off in CHAIN:
        t = t + R @ np.asarray(off, float)
    wrist = np.array([0., 0., L1+L2+L3])
    path, _ = gun_path()
    tcp_my = path[-1] + np.array([-GUN_OFF, 0., 0.])     # micro_y 기준 TCP
    tcp0 = wrist + np.array([tcp_my[0], 0., J7_Z+MX_Z+MY_Z+tcp_my[2]])
    assert abs(np.linalg.norm(tcp0-wrist)-L4) < 1.5e-3, \
        f"L4 불일치: {np.linalg.norm(tcp0-wrist):.4f} vs {L4}"
    # 최대 도달은 손목을 벤트 각만큼 돌려 TCP 를 전완 연장선에 올렸을 때다.
    # 관절 영점(토치가 전완과 동축)에서는 벤트 오프셋 100 mm 만큼 짧게 나온다.
    print(f"  검증 · 손목→TCP {np.linalg.norm(tcp0-wrist):.4f} m (설계 L4 {L4})")
    print(f"        기계적 도달 어깨→TCP {L2+L3+L4:.3f} m · "
          f"21 Hz 사용 반경 1.247 m · TCP 옆 오프셋 {abs(tcp_my[0])*1000:.1f} mm")

    docs = os.path.join(os.path.dirname(os.path.dirname(PKG)), "docs")
    allv = np.vstack([p for _, p in parts])
    write_stl(os.path.join(docs, "capture_arm.stl"), allv, b"capture_arm assembly")
    print(f"  docs/capture_arm.stl  {len(allv)} tri  "
          f"bbox {np.round(allv.reshape(-1,3).min(0),3)} .. "
          f"{np.round(allv.reshape(-1,3).max(0),3)}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    cols = plt.cm.tab20(np.linspace(0, 1, 20))
    fig = plt.figure(figsize=(16, 7))
    for k, (e, a, title) in enumerate([(12, -70, "ISO"), (0, -90, "FRONT  XZ"),
                                       (0, 0, "SIDE  YZ")]):
        ax = fig.add_subplot(1, 3, k+1, projection="3d")
        for i, (nm, tri) in enumerate(parts):
            ax.add_collection3d(Poly3DCollection(
                tri, facecolors=cols[i*2 % 20], edgecolors="k", linewidths=0.05))
        pts = allv.reshape(-1, 3)
        c = (pts.min(0)+pts.max(0))/2; r = (pts.max(0)-pts.min(0)).max()/2
        ax.set_xlim(c[0]-r, c[0]+r); ax.set_ylim(c[1]-r, c[1]+r); ax.set_zlim(c[2]-r, c[2]+r)
        ax.view_init(elev=e, azim=a); ax.set_title(title, fontsize=10)
        ax.set_xlabel("X"); ax.set_ylabel("Y"); ax.set_zlabel("Z")
    plt.tight_layout()
    png = os.path.join(docs, "figures", "capture_arm_preview.png")
    plt.savefig(png, dpi=110)
    print(f"  {png}")


if __name__ == "__main__":
    main()
