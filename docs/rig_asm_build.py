#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""양단 지지 캡처 리그 REV 5 — 분해 조립도 생성기.

docs/asm_viewer.html (팔 단품 분해도) 과 같은 형식·같은 셸을 쓴다.
치수는 docs/capture_rig_design.html REV 5 에서 그대로 가져왔고, 팔의
자세는 순기구학으로 풀어 TCP 가 모재 표면 6 mm 위에 오게 맞췄다.

  python3 docs/rig_asm_build.py       →  docs/rig_asm_viewer.html
"""
import base64, io, json, math, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "asm_viewer.html")   # CSS 를 여기서 가져온다
OUT = os.path.join(HERE, "rig_asm_viewer.html")

# ── 벡터 ─────────────────────────────────────────────────────────
def add(a, b):  return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def sub(a, b):  return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def mul(a, s):  return (a[0]*s, a[1]*s, a[2]*s)
def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def norm(v):
    l = math.hypot(*v) or 1.0
    return (v[0]/l, v[1]/l, v[2]/l)

def basis(d):
    """국소 +Z 가 d 를 향하는 열우선 3x3 (열 = 국소축의 월드 상)."""
    z = norm(d)
    ref = (0.0, 1.0, 0.0) if abs(z[1]) < 0.9 else (1.0, 0.0, 0.0)
    x = norm(cross(ref, z)); y = cross(z, x)
    return [x[0], x[1], x[2], y[0], y[1], y[2], z[0], z[1], z[2]]

I3 = [1.0,0,0, 0,1.0,0, 0,0,1.0]

# ── 메시 프리미티브 ──────────────────────────────────────────────
# 삼각형 하나 = 정점 3개, 정점 = (위치, 법선). 원통 옆면만 매끈 법선.
def _quad(m, p0, n0, p1, n1, p2, n2, p3, n3):
    m += [(p0,n0),(p1,n1),(p2,n2), (p0,n0),(p2,n2),(p3,n3)]

def box(sx, sy, sz):
    hx, hy, hz = sx/2, sy/2, sz/2
    c = [(-hx,-hy,-hz),(hx,-hy,-hz),(hx,hy,-hz),(-hx,hy,-hz),
         (-hx,-hy, hz),(hx,-hy, hz),(hx,hy, hz),(-hx,hy, hz)]
    F = [((4,5,6,7),(0,0,1)), ((1,0,3,2),(0,0,-1)), ((0,1,5,4),(0,-1,0)),
         ((2,3,7,6),(0,1,0)), ((1,2,6,5),(1,0,0)),  ((3,0,4,7),(-1,0,0))]
    m = []
    for (a,b,cc,d), n in F:
        _quad(m, c[a],n, c[b],n, c[cc],n, c[d],n)
    return m

def _ring(r, z, seg):
    return [(r*math.cos(2*math.pi*i/seg), r*math.sin(2*math.pi*i/seg), z)
            for i in range(seg)]

def frustum(r0, r1, h, seg=40, cap0=True, cap1=True):
    """z=0 에서 반경 r0, z=h 에서 r1. 옆면 법선은 매끈하게."""
    m = []
    A, B = _ring(r0, 0.0, seg), _ring(r1, h, seg)
    slope = (r0 - r1) / h if h else 0.0
    for i in range(seg):
        j = (i+1) % seg
        for a, b in ((i, j),):
            na = norm((math.cos(2*math.pi*a/seg), math.sin(2*math.pi*a/seg), slope))
            nb = norm((math.cos(2*math.pi*b/seg), math.sin(2*math.pi*b/seg), slope))
            _quad(m, A[a],na, A[b],nb, B[b],nb, B[a],na)
    if cap0 and r0 > 0:
        n = (0,0,-1)
        for i in range(1, seg-1):
            m += [(A[0],n),(A[i+1],n),(A[i],n)]
    if cap1 and r1 > 0:
        n = (0,0,1)
        for i in range(1, seg-1):
            m += [(B[0],n),(B[i],n),(B[i+1],n)]
    return m

def cyl(r, h, seg=40):
    return frustum(r, r, h, seg)

def tube(ro, ri, h, seg=44):
    """관. z=0..h. 안팎 옆면 + 두 끝의 고리 단면."""
    m = []
    m += frustum(ro, ro, h, seg, cap0=False, cap1=False)
    Ai, Bi = _ring(ri, 0.0, seg), _ring(ri, h, seg)
    for i in range(seg):                                   # 안쪽 (법선 반전)
        j = (i+1) % seg
        na = norm((-math.cos(2*math.pi*i/seg), -math.sin(2*math.pi*i/seg), 0))
        nb = norm((-math.cos(2*math.pi*j/seg), -math.sin(2*math.pi*j/seg), 0))
        _quad(m, Ai[j],nb, Ai[i],na, Bi[i],na, Bi[j],nb)
    Ao, Bo = _ring(ro, 0.0, seg), _ring(ro, h, seg)
    for i in range(seg):                                   # 끝 고리
        j = (i+1) % seg
        n = (0,0,-1); _quad(m, Ao[i],n, Ao[j],n, Ai[j],n, Ai[i],n)
        n = (0,0, 1); _quad(m, Bo[j],n, Bo[i],n, Bi[i],n, Bi[j],n)
    return m

def wedge(lx, ly, lz):
    """직각 삼각 프리즘. 밑면 lx x ly, 높이 lz, +x 쪽에서 0 으로 수렴."""
    hy = ly/2
    a=(0,-hy,0); b=(lx,-hy,0); c=(0,-hy,lz)
    d=(0, hy,0); e=(lx, hy,0); f=(0, hy,lz)
    m = []
    n=(0,-1,0); m += [(a,n),(c,n),(b,n)]
    n=(0, 1,0); m += [(d,n),(e,n),(f,n)]
    n=(0,0,-1); _quad(m, a,n, b,n, e,n, d,n)
    n=(-1,0,0); _quad(m, a,n, d,n, f,n, c,n)
    n = norm((lz, 0, lx)); _quad(m, b,n, c,n, f,n, e,n)
    return m

def socket(r, h, rc, hc, zc):
    """듀얼 소켓 골격. 링크축(+Z) 보스 + 피치축(국소 +Y) 교차 보스.

    특허 US 7,032,321 의 "두 소켓이 90° 로 만나는 외부 골격" 을 두
    원통의 합으로 표현한다. 국소 +Y 는 리그 좌표의 Y — 팔이 XZ 평면
    에서 굽으므로 피치축은 Y 다."""
    m = cyl(r, h, 40)
    for pos, n in cyl(rc, hc, 36):                 # +Z → +Y (순환치환, det +1)
        m.append(((pos[1], pos[2] - hc/2, zc + pos[0]),
                  (n[1],   n[2],          n[0])))
    return m

def xlate(m, d):
    """메시를 평행이동. 프리미티브 몇 개를 한 부품으로 합칠 때 쓴다."""
    return [((p[0]+d[0], p[1]+d[1], p[2]+d[2]), n) for p, n in m]

def flip(m):
    """감김과 법선을 함께 뒤집는다 — 껍데기의 안쪽 면."""
    o = []
    for i in range(0, len(m), 3):
        a, b, c = m[i], m[i+1], m[i+2]
        o += [(a[0], mul(a[1], -1)), (c[0], mul(c[1], -1)), (b[0], mul(b[1], -1))]
    return o

def cone_shell(ro0, ri0, ro1, ri1, h, seg=32):
    """원추형 관. z=0 에서 (ro0, ri0), z=h 에서 (ro1, ri1). 가스 노즐·너트."""
    m  = frustum(ro0, ro1, h, seg, cap0=False, cap1=False)
    m += flip(frustum(ri0, ri1, h, seg, cap0=False, cap1=False))
    Ao, Ai = _ring(ro0, 0.0, seg), _ring(ri0, 0.0, seg)
    Bo, Bi = _ring(ro1, h,   seg), _ring(ri1, h,   seg)
    for i in range(seg):
        j = (i+1) % seg
        n = (0,0,-1); _quad(m, Ao[i],n, Ao[j],n, Ai[j],n, Ai[i],n)
        n = (0,0, 1); _quad(m, Bo[j],n, Bo[i],n, Bi[i],n, Bi[j],n)
    return m

def ring_seg(ro, ri, h, a0, a1, seg=20):
    """고리 부채꼴. z=0..h, 각 a0..a1 (+X 에서 +Y 로). 반분할 죠·트리거."""
    m = []
    ang = [a0 + (a1-a0)*i/seg for i in range(seg+1)]
    P = lambda r, a, z: (r*math.cos(a), r*math.sin(a), z)
    for i in range(seg):
        a, b = ang[i], ang[i+1]
        na = (math.cos(a), math.sin(a), 0.0); nb = (math.cos(b), math.sin(b), 0.0)
        _quad(m, P(ro,a,0),na, P(ro,b,0),nb, P(ro,b,h),nb, P(ro,a,h),na)
        _quad(m, P(ri,b,0),mul(nb,-1), P(ri,a,0),mul(na,-1),
                 P(ri,a,h),mul(na,-1), P(ri,b,h),mul(nb,-1))
        n = (0,0,-1); _quad(m, P(ro,a,0),n, P(ro,b,0),n, P(ri,b,0),n, P(ri,a,0),n)
        n = (0,0, 1); _quad(m, P(ro,b,h),n, P(ro,a,h),n, P(ri,a,h),n, P(ri,b,h),n)
    for a, sg in ((a0, -1.0), (a1, 1.0)):                   # 두 절단면
        t = (-math.sin(a)*sg, math.cos(a)*sg, 0.0)
        po, pi_ = P(ro,a,0), P(ri,a,0); qo, qi = P(ro,a,h), P(ri,a,h)
        if sg < 0: _quad(m, pi_,t, po,t, qo,t, qi,t)
        else:      _quad(m, po,t, pi_,t, qi,t, qo,t)
    return m

def half_shell(r, h, seg=24):
    """반원통. 재료는 국소 +Y 쪽 — 2 분할 토치 핸들 셸."""
    m = []
    A = [(r*math.cos(math.pi*i/seg), r*math.sin(math.pi*i/seg), 0.0)
         for i in range(seg+1)]
    B = [(p[0], p[1], h) for p in A]
    for i in range(seg):
        na = norm((A[i][0], A[i][1], 0)); nb = norm((A[i+1][0], A[i+1][1], 0))
        _quad(m, A[i],na, A[i+1],nb, B[i+1],nb, B[i],na)
    n = (0,0,-1)
    for i in range(1, seg): m += [(A[0],n),(A[i+1],n),(A[i],n)]
    n = (0,0, 1)
    for i in range(1, seg): m += [(B[0],n),(B[i],n),(B[i+1],n)]
    n = (0,-1,0)
    _quad(m, A[seg],n, A[0],n, B[0],n, B[seg],n)            # 분할면
    return m

def bent(r, R, sweep, l0=0.0, l1=0.0, seg_a=16, seg_c=18):
    """직선 l0 → 반경 R 로 sweep 만큼 굽힘 → 직선 l1. 스완넥·케이블.

    국소 원점에서 +Z 로 나가 +X 쪽으로 굽는다."""
    F = [((0.0,0.0,0.0), (0.0,0.0,1.0), (-1.0,0.0,0.0))]    # (점, 접선, 바깥)
    if l0 > 0: F.append(((0.0,0.0,l0), (0.0,0.0,1.0), (-1.0,0.0,0.0)))
    for i in range(1, seg_a+1):
        a = sweep * i / seg_a
        F.append(((R - R*math.cos(a), 0.0, l0 + R*math.sin(a)),
                  (math.sin(a), 0.0, math.cos(a)),
                  (-math.cos(a), 0.0, math.sin(a))))
    if l1 > 0:
        p, t, u = F[-1]; F.append((add(p, mul(t, l1)), t, u))
    rings = []
    for p, t, u in F:
        v = cross(t, u)
        rings.append([(add(p, add(mul(u, r*math.cos(th)), mul(v, r*math.sin(th)))),
                       add(mul(u, math.cos(th)), mul(v, math.sin(th))))
                      for th in [2*math.pi*k/seg_c for k in range(seg_c)]])
    m = []
    for k in range(len(rings)-1):
        A, B = rings[k], rings[k+1]
        for i in range(seg_c):
            j = (i+1) % seg_c
            _quad(m, A[i][0],A[i][1], A[j][0],A[j][1],
                     B[j][0],B[j][1], B[i][0],B[i][1])
    for ring, c, n, out in ((rings[0], F[0][0], mul(F[0][1], -1.0), False),
                            (rings[-1], F[-1][0], F[-1][1], True)):
        for i in range(seg_c):
            j = (i+1) % seg_c
            m += ([(c,n), (ring[i][0],n), (ring[j][0],n)] if out
                  else [(c,n), (ring[j][0],n), (ring[i][0],n)])
    return m

def jaw(ro, ri, h, ew, et):
    """반분할 클램프 죠 — 반고리 + 볼트 이어 둘. 재료는 국소 +Y 쪽."""
    m = ring_seg(ro, ri, h, 0.0, math.pi, 20)
    for sx in (-1, 1):
        m += xlate(box(ew, et, h*0.84), (sx*(ro + ew/2 - 0.002), et/2, h/2))
    return m

def bolt(rs, ls, rh, lh):
    """소켓 볼트. 자루 z=0..ls, 머리 그 위."""
    return cyl(rs, ls, 14) + xlate(cyl(rh, lh, 12), (0, 0, ls))

def frame(ex, ey, ez):
    """열우선 3x3. 열 = 국소 x·y·z 축의 월드 상."""
    return [ex[0],ex[1],ex[2], ey[0],ey[1],ey[2], ez[0],ez[1],ez[2]]

# ── 부품·인스턴스 등록 ───────────────────────────────────────────
GROUPS = [
    ("F", "강관 프레임"),
    ("B", "면외 대각 가새"),
    ("R", "r 주행계"),
    ("P", "에어 밸런서 · 공압"),
    ("Z", "Z 마스트계"),
    ("A", "7축 관절 암"),
    ("E", "말단 · 토치 홀더"),
    ("T", "실물 CO2 반자동 토치"),
    ("W", "모재 · 픽스처"),
]
GI = {k: i for i, (k, _) in enumerate(GROUPS)}

PARTS, INST, MESH = [], [], []
_by_id = {}

def part(pid, name, mat, grp, mesh):
    _by_id[pid] = len(PARTS)
    PARTS.append(dict(id=pid, name=name, mat=mat, g=GI[grp], qty=0, _mesh=mesh))
    return pid

def place(pid, t, e=(0,0,0), m=None, link="rig"):
    i = _by_id[pid]
    PARTS[i]["qty"] += 1
    INST.append(dict(p=i, l=link, m=(m or I3), t=list(t), e=list(e)))

# ══ 치수 (m) — capture_rig_design.html REV 5 ═════════════════════
COL_X, COL_RO, COL_RI, COL_H = 1.200, 0.075, 0.069, 2.200
BASE_T, BEAM_Z = 0.020, 2.145                      # 빔 축 높이 (상단 2.220)
BEAM_TOP = BEAM_Z + COL_RO
MAST_Y, MAST_RO, MAST_RI, MAST_L = -0.300, 0.075, 0.069, 1.500
MAST_TOP = BEAM_TOP + 0.590                        # 1G 자세 · 도면 H
MAST_BOT = MAST_TOP - MAST_L
FLANGE_T = 0.014
L1, L2, L3, L4 = 0.095, 0.175, 0.185, 0.225        # 팔 링크

# ── 팔 자세: 늘어진 형상. 순기구학으로 TCP 를 낸다 ───────────────
A2, A4, A6 = math.radians(18), math.radians(-30), math.radians(20)
def dir_at(a):  return (math.sin(a), 0.0, -math.cos(a))
D2 = dir_at(A2); D3 = dir_at(A2+A4); D4 = dir_at(A2+A4+A6)
P_FLANGE = (0.0, MAST_Y, MAST_BOT - FLANGE_T)
P_J2 = add(P_FLANGE, (0, 0, -L1))
P_J4 = add(P_J2, mul(D2, L2))
P_J6 = add(P_J4, mul(D3, L3))
P_TCP = add(P_J6, mul(D4, L4))
WORK_TOP = P_TCP[2] - 0.006                        # 아크 갭 6 mm

# ══ F · 강관 프레임 ══════════════════════════════════════════════
part("F1", "베이스 플레이트 t20 + 리브", "steel", "F", box(0.340, 0.340, BASE_T))
part("F2", "바닥 앵커 M16", "steel", "F", cyl(0.008, 0.075, 20))
part("F3", "강관 기둥 φ150 × t6 · H2200", "steel", "F", tube(COL_RO, COL_RI, COL_H))
part("F4", "상부 빔 φ150 × t6 · 스팬 2400", "steel", "F", tube(COL_RO, COL_RI, 2.400))
part("F5", "헌치 강접 거싯 t14", "steel", "F", wedge(0.300, 0.014, 0.240))

for sx in (-1, 1):
    x = sx * COL_X
    place("F1", (x, 0, BASE_T/2), (sx*0.12, 0, -0.20))
    for ax in (-1, 1):
        for ay in (-1, 1):
            place("F2", (x + ax*0.125, ay*0.125, BASE_T), (sx*0.12, 0, -0.38))
    place("F3", (x, 0, BASE_T), (sx*0.30, 0, 0))
    # 거싯의 넓은 변이 빔 밑면에 붙고 기둥에서 멀어질수록 얇아진다.
    # 프리미티브는 +z 로 서 있으므로 x축 180° 회전으로 뒤집고(det +1),
    # 오른쪽 기둥은 수렴 방향이 반대라 y축 180° 회전을 쓴다.
    mh = [1.0,0,0, 0,-1.0,0, 0,0,-1.0] if sx < 0 else [-1.0,0,0, 0,1.0,0, 0,0,-1.0]
    for sy in (-1, 1):
        place("F5", (x - sx*0.075, sy*0.0765, BEAM_Z - COL_RO),
              (0, sy*0.24, 0.16), mh)
place("F4", (-1.200, 0, BEAM_Z), (0, 0, 0.32), basis((1, 0, 0)))

# ══ B · 면외 대각 가새 ═══════════════════════════════════════════
part("B1", "면외 대각 가새 φ60 × t4", "steel", "B", tube(0.030, 0.026, 1.0, 32))
part("B2", "가새 베이스 플레이트 t16", "steel", "B", box(0.200, 0.200, 0.016))
BR_TOP = 1.650
for sx in (-1, 1):
    for sy in (-1, 1):
        foot = (sx*COL_X, sy*0.800, 0.016)
        head = (sx*COL_X, 0.0, BR_TOP)
        d = sub(head, foot); L = math.hypot(*d)
        mm = basis(d)
        mm = [mm[0]*1, mm[1], mm[2], mm[3], mm[4], mm[5],
              mm[6]*L, mm[7]*L, mm[8]*L]                   # 길이를 Z 스케일로
        place("B1", foot, (sx*0.12, sy*0.34, 0), mm)
        place("B2", (sx*COL_X, sy*0.800, 0.008), (sx*0.12, sy*0.40, -0.18))

# ══ R · r 주행계 ═════════════════════════════════════════════════
RAIL_Z0 = BEAM_TOP + 0.012
part("R1", "빔 상부 마운트 플레이트 t12", "steel", "R", box(2.400, 0.220, 0.012))
part("R2", "r 프로파일 레일 · 스트로크 2000", "steel", "R", box(2.400, 0.034, 0.026))
part("R3", "r 자성 스케일 1 µm", "misc", "R", box(2.000, 0.022, 0.007))
part("R4", "r 가이드 블록", "steel", "R", box(0.090, 0.062, 0.048))
part("R5", "트롤리 캐리지 플레이트 t18", "steel", "R", box(0.400, 0.300, 0.018))
part("R6", "트롤리 브래킷 웹 t20", "steel", "R", box(0.320, 0.020, 0.568))

place("R1", (0, 0, BEAM_TOP + 0.006), (0, 0, 0.34))
for sy in (-1, 1):
    place("R2", (0, sy*0.075, RAIL_Z0 + 0.013), (0, sy*0.18, 0.42))
place("R3", (0, 0, RAIL_Z0 + 0.0035), (0, 0, 0.38))
CAR_Z = RAIL_Z0 + 0.026 + 0.030
for ax in (-1, 1):
    for sy in (-1, 1):
        place("R4", (ax*0.130, sy*0.075, RAIL_Z0 + 0.032), (ax*0.18, sy*0.18, 0.50))
place("R5", (0, -0.035, CAR_Z + 0.009), (0, 0, 0.58))
place("R6", (0, -0.161, CAR_Z - 0.275), (0, -0.26, 0.30))

# ══ P · 에어 밸런서 · 공압 ═══════════════════════════════════════
BAL_Z0 = CAR_Z + 0.018
part("P1", "에어 밸런서 실린더 (롤링 다이어프램)", "steel", "P", cyl(0.048, 0.280, 36))
part("P2", "밸런서 로드", "steel", "P", cyl(0.012, 0.212, 20))
part("P3", "로드-마스트 요크 t16", "steel", "P", box(0.140, 0.300, 0.016))
part("P4", "정밀 레귤레이터 + 필터·드라이어", "misc", "P", box(0.190, 0.130, 0.260))
part("P5", "밸런서 마운트 브래킷 t14", "steel", "P", box(0.200, 0.180, 0.014))
place("P5", (0, -0.035, BAL_Z0 + 0.007), (0, 0, 0.66))
place("P1", (0, -0.035, BAL_Z0 + 0.014), (0, 0, 0.76))
place("P2", (0, -0.035, BAL_Z0 + 0.294), (0, 0, 0.88))
place("P3", (0, -0.168, MAST_TOP + 0.008), (0, -0.12, 0.96))
place("P4", (COL_X - 0.14, 0.140, 1.200), (0.34, 0.30, 0))

# ══ Z · Z 마스트계 ═══════════════════════════════════════════════
part("Z1", "Z 마스트 φ150 × t6 · 1500", "steel", "Z", tube(MAST_RO, MAST_RI, MAST_L))
part("Z2", "Z 프로파일 레일 (무씰) · 1500", "steel", "Z", box(0.034, 0.024, 1.500))
part("Z3", "Z 가이드 블록", "steel", "Z", box(0.076, 0.048, 0.056))
part("Z4", "Z 자성 스케일 · 스트로크 1100", "misc", "Z", box(0.007, 0.022, 1.100))
part("Z5", "마스트 하단 플랜지 φ220 × t14", "steel", "Z", cyl(0.110, FLANGE_T, 40))
part("Z6", "벨로즈 커버", "misc", "Z", box(0.150, 0.030, 0.260))
place("Z1", (0, MAST_Y, MAST_BOT), (0, -0.40, -0.26))
for ax in (-1, 1):
    place("Z2", (ax*0.050, MAST_Y + 0.087, MAST_BOT + 0.750), (ax*0.18, -0.20, -0.14))
for ax in (-1, 1):
    for zz in (CAR_Z - 0.500, CAR_Z - 0.150):
        place("Z3", (ax*0.050, MAST_Y + 0.105, zz), (ax*0.20, 0.10, 0.10))
place("Z4", (MAST_RO + 0.0035, MAST_Y, MAST_BOT + 0.560), (0.22, -0.40, -0.26))
place("Z5", (0, MAST_Y, MAST_BOT - FLANGE_T), (0, -0.40, -0.42))
place("Z6", (0, MAST_Y + 0.100, CAR_Z - 0.640), (0, 0.20, -0.08))

# ══ A · 7축 관절 암 ══════════════════════════════════════════════
part("A1", "어깨 듀얼 소켓 (J1 요 + J2 피치)", "al7075", "A",
     socket(0.054, 0.108, 0.054, 0.132, 0.012))
part("A2", "카트리지 A φ88 — J1 요", "al7075", "A", cyl(0.044, 0.066, 36))
part("A3", "카트리지 A φ88 — J2 어깨 피치", "al7075", "A", cyl(0.044, 0.066, 36))
part("A4", "L2 상완 CFRP φ85 × t3 · 175", "cfrp", "A", tube(0.0425, 0.0395, L2, 40))
part("A5", "팔꿈치 듀얼 소켓 (J3 롤 + J4 피치)", "al7075", "A",
     socket(0.045, 0.090, 0.045, 0.112, 0.045))
part("A6", "카트리지 B φ72 — J3 상완 롤", "al7075", "A", cyl(0.036, 0.060, 32))
part("A7", "카트리지 B φ72 — J4 팔꿈치 피치", "al7075", "A", cyl(0.036, 0.060, 32))
part("A8", "L3 전완 CFRP φ75 × t3 · 185", "cfrp", "A", tube(0.0375, 0.0345, L3, 40))
part("A9", "손목 듀얼 소켓 (J5 롤 + J6 피치)", "al7075", "A",
     socket(0.035, 0.070, 0.035, 0.088, 0.035))
part("AA", "카트리지 C φ56 — J5 전완 롤", "al7075", "A", cyl(0.028, 0.048, 28))
part("AB", "카트리지 C φ56 — J6 손목 피치", "al7075", "A", cyl(0.028, 0.048, 28))
part("AC", "카트리지 D φ56 단축 — J7 토치 롤", "al7075", "A", cyl(0.028, 0.040, 28))
part("AD", "J7 출력 플랜지 φ62 × t10", "al7075", "A", cyl(0.0310, 0.010, 32))

# 팔은 XZ 평면에서 굽는다 → 피치축(J2·J4·J6)은 월드 Y, 롤축은 링크축.
MZ2, MZ3, MZ4 = basis(D2), basis(D3), basis(D4)
MY = basis((0, 1, 0))
E_SH, E_EL = mul(D2, 0.13), mul(D2, 0.29)
E_WR = add(E_EL, mul(D3, 0.24))

place("A1", add(P_FLANGE, (0, 0, -0.108)), mul(D2, 0.04))
place("A2", add(P_FLANGE, (0,0,-0.070)), (0, 0, 0.10))
place("A3", add(P_J2, (0, -0.033, 0)), (0, 0.13, 0), MY)
place("A4", P_J2, E_SH, MZ2)
place("A5", add(P_J4, mul(D2, -0.045)), E_EL, MZ2)
place("A6", add(P_J4, mul(D2, -0.075)), add(E_EL, mul(D2, -0.09)), MZ2)
place("A7", add(P_J4, (0, -0.030, 0)), add(E_EL, (0, 0.13, 0)), MY)
place("A8", P_J4, add(E_EL, mul(D3, 0.10)), MZ3)
place("A9", add(P_J6, mul(D3, -0.035)), E_WR, MZ3)
place("AA", add(P_J6, mul(D3, -0.058)), add(E_WR, mul(D3, -0.07)), MZ3)
place("AB", add(P_J6, (0, -0.024, 0)), add(E_WR, (0, 0.13, 0)), MY)
place("AC", add(P_J6, mul(D4, 0.010)), add(E_WR, mul(D4, 0.08)), MZ4)
place("AD", add(P_J6, mul(D4, 0.050)), add(E_WR, mul(D4, 0.14)), MZ4)

# ══ E · 말단 · 토치 홀더 ═════════════════════════════════════════
# 토치는 사는 물건이고 홀더는 만드는 물건이다 — 그래서 군을 갈랐다.
# 클램프는 노즐 바로 뒤의 곧은 목을 문다. 인코더에서 아크까지의
# 컴플라이언스가 가장 짧아지는 자리이고, 도면 J 의 "토치 클램프를
# 짧게 잡는다" 가 이 뜻이다. 스완넥이 45° 로 꺾여 플랜지 위를 되짚어
# 오므로 G10 블록과 리브는 굽힘 바깥쪽으로 비켜 앉는다.
NECK_R, NECK_BEND = 0.045, math.radians(45)        # 스완넥 굽힘 반경 · 각
A_TIP  = A2 + A4 + A6                              # 노즐 축 = D4
# J7 은 토치 롤이다. 굽힘 평면을 팔의 굽힘 평면(XZ)에서 70° 돌려 놓는다 —
# 용접사의 손이 팔의 스윙 평면 밖으로 나가고, 손목과 핸들이 겹쳐 보이지
# 않는다. 관절값 하나를 고른 것이지 형상을 바꾼 것이 아니다.
J7_ROLL = math.radians(70)
D_PERP = (math.cos(A_TIP), 0.0, math.sin(A_TIP))   # D4 에 수직 · 팔 평면 안
RU  = add(mul(D_PERP, math.cos(J7_ROLL)), (0.0, math.sin(J7_ROLL), 0.0))
WN  = cross(D4, RU)                                # 굽힘 평면의 법선
cb, sb = math.cos(NECK_BEND), math.sin(NECK_BEND)
D_BAR  = sub(mul(D4, cb), mul(RU, sb))             # 굽힘 상류 배럴 축
D_BACK = mul(D_BAR, -1.0)
D_PB   = add(mul(RU, cb), mul(D4, sb))             # D_BAR 에 수직 · 곡률 중심 쪽
FT  = frame(RU,           WN,            D4)       # 노즐 축 · 재료 -WN 쪽
FT2 = frame(mul(RU,-1),   mul(WN,-1),    D4)       # 같은 축 · 180° 롤
FB  = frame(D_PB,         WN,            D_BAR)    # 배럴 축
FB2 = frame(mul(D_PB,-1), mul(WN,-1),    D_BAR)
FR  = frame(D_PB,         mul(WN,-1),    D_BACK)   # 배럴 축 · 뒤 방향
FC  = frame(mul(D_PB,-1), WN,            D_BACK)   # 케이블 — 전완 쪽으로 감김
FI  = frame(D4,           mul(WN,-1),    RU)       # IMU 보드 면이 리브에

S_ARC  = 0.130                                     # 굽힘이 노즐 축에 합류하는 곳
P_ARC1 = add(P_J6, mul(D4, S_ARC))
P_ARC0 = add(P_ARC1, mul(sub(RU, D_PB), NECK_R))
def tip(t):  return add(P_J6, mul(D4, t))          # 노즐 축 위의 점
def bar(u):  return add(P_ARC0, mul(D_BACK, u))    # 배럴 축 위 · 뒤로 u
def off(p, d):  return add(p, mul(RU, d))          # 굽힘 바깥으로 d

E_END = add(E_WR, mul(D4, 0.26))                   # 홀더 폭발 기준
E_TOR = add(E_WR, mul(D4, 0.30))                   # 토치 폭발 기준

part("E1", "G10 절연 블록 60 × 46 × 28", "g10", "E", box(0.046, 0.060, 0.028))
part("E2", "홀더 스탠드오프 리브 t14", "al6061", "E", box(0.014, 0.044, 0.068))
part("E3", "토치 클램프 죠 Ø19 (반분할)", "al6061", "E",
     jaw(0.020, 0.0110, 0.024, 0.016, 0.007))
part("E4", "클램프 라이너 (네오프렌 t1.5)", "rubber", "E",
     ring_seg(0.0110, 0.0095, 0.022, 0.0, math.pi, 18))
part("E5", "M5 × 30 소켓 볼트", "steel", "E", bolt(0.0025, 0.030, 0.0045, 0.005))
part("E6", "IMU ICM-42688-P 보드", "misc", "E", box(0.026, 0.018, 0.008))
part("E7", "전완 케이블 새들 칼라 (Ø75)", "al6061", "E",
     ring_seg(0.048, 0.0378, 0.026, 0.30, 2*math.pi - 0.30, 30)
     + xlate(box(0.020, 0.026, 0.026), (0.058, 0.0, 0.013)))

place("E1", off(tip(0.074), -0.034), add(E_END, mul(RU, -0.10)), FT)
place("E2", off(tip(0.122), -0.040), add(E_END, mul(RU, -0.19)), FT)
place("E3", tip(0.131), add(E_END, mul(WN,  0.15)), FT)
place("E3", tip(0.131), add(E_END, mul(WN, -0.15)), FT2)
place("E4", tip(0.132), add(E_END, mul(WN,  0.09)), FT)
place("E4", tip(0.132), add(E_END, mul(WN, -0.09)), FT2)
FBOLT = basis(mul(WN, -1))
for d in (-0.028, 0.028):                          # 죠 이어를 관통하는 볼트 둘
    place("E5", add(off(tip(0.143), d), mul(WN, 0.012)),
          add(E_END, mul(WN, 0.27)), FBOLT)
place("E6", off(tip(0.121), -0.051), add(E_END, mul(RU, -0.30)), FI)
place("E7", add(P_J4, mul(D3, 0.075)), add(E_EL, (0, 0.16, 0.06)), MZ3)

# ══ T · 실물 CO2 반자동 토치 ═════════════════════════════════════
# 350 A 공랭 · 스완넥 45°. 치수를 우리가 정하지 않는 유일한 덩어리이고,
# 도면 O 의 중력 장부에서 "고를 여지가 없는" 1.05 kg 이 바로 이것이다.
# 핸들은 굽힘 상류로 뻗어 전완 옆에 오고, 케이블은 거기서 서비스 루프를
# 그리며 전완 클램프로 돌아간다 — 위빙 자유도에서 드래그를 빼는 배치.
part("T1", "토치 핸들 셸 (2 분할)", "abs", "T", half_shell(0.021, 0.190, 26))
part("T2", "트리거 스위치 레버", "abs", "T",
     ring_seg(0.0255, 0.0215, 0.042, -0.52, 0.52, 14))
part("T3", "넥 유니온 너트 (널링)", "brass", "T",
     cone_shell(0.0145, 0.0100, 0.0145, 0.0100, 0.020, 12))
part("T4", "스완넥 Ø19 · 굽힘 45° R55", "steel", "T",
     bent(0.0095, NECK_R, NECK_BEND, 0.111, 0.028))
part("T5", "넥 절연 슬리브", "rubber", "T", tube(0.0128, 0.0100, 0.050, 28))
part("T6", "가스 디퓨저", "brass", "T", cyl(0.0080, 0.022, 24))
part("T7", "콘택트 팁 M6 · Ø1.2", "copper", "T",
     frustum(0.0040, 0.0031, 0.034, 20))
part("T8", "노즐 절연체", "misc", "T", tube(0.0094, 0.0085, 0.013, 24))
part("T9", "가스 노즐 Ø19 원추형 · L46", "steel", "T",
     cone_shell(0.0115, 0.0100, 0.0095, 0.0080, 0.046, 28))
part("TA", "케이블 스트레인 릴리프 부트", "rubber", "T",
     frustum(0.020, 0.013, 0.045, 24))
part("TB", "파워 케이블 컨딧 (서비스 루프 · 일부)", "rubber", "T",
     bent(0.011, 0.070, math.radians(150), 0.025, 0.030, 20, 16))
part("TC", "용접 와이어 Ø1.2 · 스틱아웃 15 (TCP)", "copper", "T",
     cyl(0.0006, 0.015, 10))

place("T1", bar(0.295), add(add(E_TOR, mul(D_BACK, 0.36)), mul(WN,  0.16)), FB)
place("T1", bar(0.295), add(add(E_TOR, mul(D_BACK, 0.36)), mul(WN, -0.16)), FB2)
place("T2", bar(0.168), add(add(E_TOR, mul(D_BACK, 0.36)), mul(D_PB, 0.17)), FB)
place("T3", bar(0.105), add(E_TOR, mul(D_BACK, 0.26)), FB)
place("T4", bar(0.111), add(E_TOR, mul(D4, 0.06)), FB)
place("T5", bar(0.070), add(E_TOR, mul(D_BACK, 0.16)), FB)
place("T6", tip(0.158), add(E_TOR, mul(D4, 0.20)), FT)
place("T7", tip(0.176), add(E_TOR, mul(D4, 0.46)), FT)
place("T8", tip(0.160), add(E_TOR, mul(D4, 0.28)), FT)
place("T9", tip(0.164), add(E_TOR, mul(D4, 0.36)), FT)
place("TA", bar(0.295), add(E_TOR, mul(D_BACK, 0.50)), FR)
place("TB", bar(0.338), add(E_TOR, mul(D_BACK, 0.62)), FC)
place("TC", tip(0.210), add(E_TOR, mul(D4, 0.56)), FT)

# ══ W · 모재 · 픽스처 ════════════════════════════════════════════
TAB_T, TAB_Z = 0.030, WORK_TOP - 0.012
part("W1", "모재 1200 × 200 × t12", "steel", "W", box(1.200, 0.200, 0.012))
part("W2", "작업대 상판 t30", "steel", "W", box(1.400, 0.500, TAB_T))
part("W3", "회전 클램프 (수평·수직 2자세)", "steel", "W", box(0.100, 0.100, 0.090))
part("W4", "픽스처 다리 (높이 3단 600/1000/1400)", "steel", "W",
     box(0.060, 0.060, TAB_Z - TAB_T))
part("W5", "접지 클램프", "misc", "W", box(0.050, 0.040, 0.052))
part("W6", "4G 스패터 실드 (1분할)", "steel", "W", box(0.320, 0.260, 0.008))
place("W1", (0, MAST_Y, WORK_TOP - 0.006), (0, -0.55, 0.10))
place("W2", (0, MAST_Y, TAB_Z - TAB_T/2), (0, -0.55, -0.02))
for ax in (-1, 1):
    place("W3", (ax*0.520, MAST_Y, TAB_Z + 0.045), (ax*0.24, -0.55, 0.20))
for ax in (-1, 1):
    for sy in (-1, 1):
        place("W4", (ax*0.620, MAST_Y + sy*0.200, (TAB_Z - TAB_T)/2),
              (ax*0.20, -0.55 + sy*0.20, -0.10))
place("W5", (0.470, MAST_Y + 0.070, WORK_TOP + 0.026), (0.26, -0.60, 0.16))
place("W6", (0, MAST_Y, TAB_Z - 0.140), (0, -0.78, -0.16))

# ══ 인코딩 ═══════════════════════════════════════════════════════
buf, first = io.BytesIO(), 0
for p in PARTS:
    m = p.pop("_mesh")
    xs = [v[0][0] for v in m]; ys = [v[0][1] for v in m]; zs = [v[0][2] for v in m]
    lo = [min(xs), min(ys), min(zs)]
    sz = [max(1e-6, max(xs)-lo[0]), max(1e-6, max(ys)-lo[1]), max(1e-6, max(zs)-lo[2])]
    for pos, n in m:
        q = []
        for k in range(3):
            v = (pos[k] - lo[k]) / sz[k] * 65535.0 - 32768.0
            q.append(max(-32768, min(32767, int(round(v)))))
        nn = norm(n)
        buf.write(struct.pack("<hhh2xbbbx", q[0], q[1], q[2],
                              max(-127, min(127, int(round(nn[0]*127)))),
                              max(-127, min(127, int(round(nn[1]*127)))),
                              max(-127, min(127, int(round(nn[2]*127))))))
    p.update(first=first, count=len(m), lo=[round(v, 6) for v in lo],
             sz=[round(v, 6) for v in sz], tri=len(m)//3, n0=len(m)//3)
    first += len(m)

lo3 = [ 1e9]*3; hi3 = [-1e9]*3
for it in INST:
    p = PARTS[it["p"]]; m = it["m"]; t = it["t"]
    for cx in (0, 1):
        for cy in (0, 1):
            for cz in (0, 1):
                L = [p["lo"][0] + cx*p["sz"][0], p["lo"][1] + cy*p["sz"][1],
                     p["lo"][2] + cz*p["sz"][2]]
                w = [t[k] + m[0+k]*L[0] + m[3+k]*L[1] + m[6+k]*L[2] for k in range(3)]
                for k in range(3):
                    lo3[k] = min(lo3[k], w[k]); hi3[k] = max(hi3[k], w[k])

for it in INST:
    it["m"] = [round(v, 6) for v in it["m"]]
    it["t"] = [round(v, 5) for v in it["t"]]
    it["e"] = [round(v, 5) for v in it["e"]]

TRI = sum(PARTS[i["p"]]["tri"] for i in INST)
D = dict(groups=[dict(k=k, n=n) for k, n in GROUPS], parts=PARTS, inst=INST,
         bbox=[[round(v, 4) for v in lo3], [round(v, 4) for v in hi3]],
         tri=TRI, tri0=TRI,
         geom=base64.b64encode(buf.getvalue()).decode("ascii"))

# ══ HTML ═════════════════════════════════════════════════════════
JSPATH = os.path.join(HERE, "rig_asm_viewer.js")
for f in (TEMPLATE, JSPATH):
    if not os.path.exists(f):
        sys.exit("필요한 파일이 없다: %s" % f)
src = io.open(TEMPLATE, encoding="utf-8").read()
CSS = src[src.index("<style>")+7 : src.index("</style>")]

JS = io.open(JSPATH, encoding="utf-8").read()

BODY = u"""<div class="app">
  <aside class="rail">
    <div class="rail-h">
      <p class="eyebrow">양단 지지 캡처 리그 · REV 5</p>
      <h1>분해 조립도</h1>
      <p>체크를 끄면 그 부품이 사라진다. 분해 슬라이더는 부품을 조립 순서의
         바깥쪽으로 민다 — 기둥이 벌어지고 마스트가 내려가며 팔이 체인을
         따라 풀린다. <b>구동축은 하나도 없다.</b></p>
      <p>말단은 <b>사는 토치</b>와 <b>그것을 물어 팔에 얹는 홀더</b>로 갈린다.
         스완넥이 45°로 꺾여 J7 플랜지 위를 되짚어 오므로, 클램프는 노즐
         바로 뒤의 곧은 목을 물고 G10 블록은 굽힘 바깥으로 비켜 앉는다.</p>
    </div>
    <div class="tree" id="tree"></div>
    <div class="rail-f">
      <button class="btn" id="all">전부</button>
      <button class="btn" id="none">없음</button>
      <button class="btn" id="macro">매크로만</button>
      <button class="btn" id="arm">팔만</button>
      <button class="btn" id="torch">토치만</button>
    </div>
  </aside>

  <main class="stage">
    <canvas id="cv"></canvas>
    <p class="note">끌어서 회전 · 휠로 확대 · Shift+끌기로 이동<br>
       계측축 9 — r 2000 · Z 1100 · 관절 7. 구동축 0</p>
    <div class="hud" id="hud"></div>
    <div class="dock">
      <span class="cap">분해</span>
      <input type="range" id="ex" min="0" max="100" value="0">
      <span class="val" id="exv">0.00</span>
      <span class="sep"></span>
      <span class="cap">시점</span>
      <button class="btn" data-view="iso">등각</button>
      <button class="btn" data-view="front">정면</button>
      <button class="btn" data-view="side">측면</button>
      <button class="btn" data-view="top">평면</button>
      <span class="grow"></span>
      <button class="btn" id="reset">초기화</button>
    </div>
  </main>
</div>"""

html = (u'<title>캡처 리그 분해도</title>\n'
        u'<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        u'<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        u'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
        u'family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans+KR:'
        u'wght@400;500;600;700&display=swap">\n'
        u'<style>' + CSS + u'</style>\n' + BODY + u'\n'
        u'<script id="asm" type="application/json">'
        + json.dumps(D, ensure_ascii=False, separators=(",", ":"))
        + u'</script>\n<script>\n' + JS + u'\n</script>\n')

io.open(OUT, "w", encoding="utf-8").write(html)
print(u"부품 %d 종 · 인스턴스 %d 점 · 삼각형 %s" % (len(PARTS), len(INST), f"{TRI:,}"))
print(u"bbox  %s → %s" % (D["bbox"][0], D["bbox"][1]))
print(u"TCP   (%.3f, %.3f, %.3f)  모재 상면 %.3f" % (P_TCP + (WORK_TOP,)))
print(u"%s  %.0f KB" % (OUT, os.path.getsize(OUT)/1024))
