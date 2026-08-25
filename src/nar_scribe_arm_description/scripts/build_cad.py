#!/usr/bin/env python3
"""부품 → 조립품 → 링크 메시 → BOM → URDF 관성 → 검증.

  python3 build_cad.py            # 전부
  python3 build_cad.py --no-scad  # OpenSCAD 재렌더 건너뛰고 조립만
  python3 build_cad.py --sweep    # 간섭 스윕까지
  python3 build_cad.py --asm      # 링크 메시를 한 파일로 합친다

설계 흐름이 한 방향이다. cad/params.scad 가 치수 정본이고, cad/*.scad 가
부품 하나하나를, 이 파일의 ASM 표가 조립을 정한다. 질량·관성은 손으로 적지
않고 CGAL 이 만든 부품 솔리드의 부피에서 계산한다 — 원통 근사가 아니라
실제 형상의 관성 텐서다.

FARO 구조 재현 (US 6,904,691 · US 7,032,321):
  · 관절 7개 전부 모듈형 베어링/인코더 카트리지 (사이즈 A/B/C/D)
  · 듀얼 소켓 조인트가 카트리지 두 개의 하우징을 함께 문다 (S1/S2/S3)
  · 튜브는 카트리지 샤프트에 자기잠금 테이퍼 슬리브로 물린다
  · 롤 축에 슬립링, 리드헤드 2개 180° 대향, 관절마다 온도센서
  · 프리로드는 내측 슬리브를 0.0127 mm 짧게 깎아 너트 조임으로 만든다
  · J6 카운터밸런스는 통쇠 절삭 머신드 코일 스프링 (특허 그대로)
바뀐 것 하나: J2·J4 는 캠+케이블+인장 스프링이다. 이유는 counterbalance.scad.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PKG))
CAD = os.path.join(PKG, "cad")
MESH = os.path.join(PKG, "meshes")
PARTS = os.path.join(MESH, "parts")
ASMD = os.path.join(MESH, "assembly")
DOCS = os.path.join(WS, "docs")
sys.path.insert(0, HERE)


# ── params.scad 를 읽는다 (치수 정본은 하나) ──────────────────────
def load_params():
    txt = open(os.path.join(CAD, "params.scad"), encoding="utf-8").read()
    txt = re.sub(r"//.*", "", txt)
    P = {}
    for m in re.finditer(r"(\w+)\s*=\s*(\[[^\]]*\]|[-\d.]+)\s*;", txt):
        k, v = m.group(1), m.group(2).strip()
        P[k] = [float(x) for x in v[1:-1].split(",")] if v.startswith("[") else float(v)
    return P


P = load_params()
CARTS = {"A": P["CART_A"], "B": P["CART_B"], "C": P["CART_C"], "D": P["CART_D"]}
L1, L2, L3 = P["L1"], P["L2"], P["L3"]
J3_Z, J5_Z, J7_Z = P["J3_Z"], P["J5_Z"], P["J7_Z"]
END_Z = P["END_Z"]
GUN_OFF = P["GUN_OFF"]

# ── 재료 [g/cm^3] ────────────────────────────────────────────────
RHO = {"al7075": 2.81, "al6061": 2.70, "steel": 7.85, "17-4ph": 7.80,
       "cr-si": 7.85, "cfrp": 1.58, "g10": 1.85, "glass": 2.51, "fr4": 1.90,
       "brass": 8.40, "nbr": 1.30, "torch": 0.0}

# ── 부품표: id → (모듈 사이즈, 재료, 이름) ───────────────────────
# 카트리지 부품은 사이즈별로 따로 렌더한다.
CART_PARTS = [
    ("C1",  "al7075", "카트리지 하우징 (특허 64)"),
    ("C2L", "steel",  "카트리지 샤프트 · 중공 (60) — 롤"),
    ("C2S", "steel",  "카트리지 샤프트 · 중공 (60) — 피치"),
    ("C3",  "steel",  "앵귤러 콘택트 볼베어링 (듀플렉스)"),
    ("C4",  "al6061", "내측 프리로드 슬리브 (54)"),
    ("C5",  "al6061", "외측 프리로드 슬리브 (56)"),
    ("C6",  "steel",  "내측 너트 (66)"),
    ("C7",  "steel",  "외측 너트 (68)"),
    ("C8",  "nbr",    "시일 (58)"),
    ("C9",  "glass",  "인코더 그레이팅 디스크 (94)"),
    ("C10", "fr4",    "리드헤드 기판 + 리드헤드 2개 (96·92)"),
    ("C11", "al6061", "리드헤드 마운팅 플레이트 (100)"),
    ("C12", "brass",  "슬립링 (롤 축 무한 회전)"),
    ("C13", "nbr",    "배선 커버 (88)"),
]
BODY_PARTS = [
    ("S1", None, "al7075", "어깨 듀얼 소켓 조인트 (J1 요 + J2 피치)"),
    ("S2", None, "al7075", "팔꿈치 듀얼 소켓 조인트 (J3 롤 + J4 피치)"),
    ("S3", None, "al7075", "손목 듀얼 소켓 조인트 (J5 롤 + J6 피치)"),
    ("S4", None, "al7075", "손목 출력 + J7 롤 소켓"),
    ("A1", None, "al7075", "J2 피치 출력 요크"),
    ("A2", None, "al7075", "J4 피치 출력 요크"),
    ("B1", None, "al6061", "베이스 마운트 플레이트 (3점 키네마틱)"),
    ("B2", None, "steel",  "키네마틱 V 시트"),
    ("B3", None, "al7075", "J1 샤프트 어댑터"),
    ("T1", None, "cfrp",   "상완 CFRP 튜브 Ø85 × t3"),
    ("T2", None, "al7075", "상완 하단 테이퍼 슬리브"),
    ("T3", None, "al7075", "상완 상단 테이퍼 슬리브"),
    ("T4", None, "cfrp",   "전완 CFRP 튜브 Ø75 × t3"),
    ("T5", None, "al7075", "전완 하단 테이퍼 슬리브"),
    ("T6", None, "al7075", "전완 상단 테이퍼 슬리브"),
    ("G1", None, "cr-si",  "J2 무영장력 인장 코일 (치수는 _cam.json)"),
    ("G2", None, "al7075", "J2 스프링 팩 브래킷 (접힘 요크 포함)"),
    ("G3", None, "al7075", "J2 시브 암 — 축 뒤 b 지점"),
    ("G4", None, "cr-si",  "J4 무영장력 인장 코일 (치수는 _cam.json)"),
    ("G5", None, "al7075", "J4 스프링 팩 브래킷"),
    ("G6", None, "al7075", "J4 시브 암 — 축 뒤 b 지점"),
    ("G7", None, "17-4ph", "머신드 코일 스프링 (FARO 방식 · 미장착)"),
    ("G8", None, "steel",  "케이블 시브 Ø16 (벡트란 Ø3)"),
    ("G9", None, "al7075", "J2 케이블 앵커 클레비스 + 턴버클 — 고정측 A"),
    ("GA", None, "al7075", "J4 케이블 앵커 클레비스 + 턴버클 — 고정측 A"),
    ("E1", None, "al7075", "J7 플랜지 + 페디스털"),
    ("E8", None, "g10",    "G10 절연 블록"),
    ("E9", None, "al7075", "오프셋 브래킷 (Z 형) + 칼라 반쪽"),
    ("E10", None, "al7075", "클램프 캡"),
    ("E12", None, "al6061", "IMU 하우징"),
]

# 카트리지 내부 Z 좌표 (cartridge.scad 와 같아야 한다)
def cz(s):
    c = CARTS[s]
    b1, b2, B = 12.0, 12.0 + c[7], c[6]
    return dict(disk=4.0, b1=b1, b2=b2, sl=b1 + B, nut_i=b2 + B,
                nut_o=b2 + B + 7, seal_lo=b1 - 2, seal_hi=b2 + B + 13,
                board=4.0 + 2.0 + 0.8, plate=4.0 + 2.0 + 0.8 + 1.6 + 5,
                sring=14.0, H=c[1])


def stator(s):
    z = cz(s)
    return [("C1", s, [0, 0, 0]), ("C3", s, [0, 0, z["b1"]]), ("C3", s, [0, 0, z["b2"]]),
            ("C5", s, [0, 0, z["sl"]]), ("C7", s, [0, 0, z["nut_o"]]),
            ("C8", s, [0, 0, z["seal_lo"]]), ("C8", s, [0, 0, z["seal_hi"]]),
            ("C10", s, [0, 0, z["board"]]), ("C11", s, [0, 0, z["plate"]]),
            ("C13", s, [0, 0, 0])]


def rotor(s, long):
    z = cz(s)
    out = [("C2L" if long else "C2S", s, [0, 0, 0]), ("C4", s, [0, 0, z["sl"]]),
           ("C6", s, [0, 0, z["nut_i"]]), ("C9", s, [0, 0, z["disk"]])]
    if long:
        out.append(("C12", s, [0, 0, z["sring"]]))
    return out


# ── 변환 유틸 (OpenSCAD 의미: rotate([x,y,z]) = Rz·Ry·Rx) ────────
def rot_xyz(a):
    ax, ay, az = [math.radians(v) for v in a]
    cx, sx = math.cos(ax), math.sin(ax)
    cy, sy = math.cos(ay), math.sin(ay)
    cz_, sz = math.cos(az), math.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz_, -sz, 0], [sz, cz_, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def compose(ops):
    """ops = [('t',[..]), ('r',[..]), ('m',3x3)] 를 소스 순서로 중첩 적용."""
    R, t = np.eye(3), np.zeros(3)
    for kind, v in ops:
        if kind == "t":
            t = t + R @ np.asarray(v, float)
        elif kind == "r":
            R = R @ rot_xyz(v)
        else:
            R = R @ np.asarray(v, float)
    return R, t


# ── 조립 스택 (mm) ───────────────────────────────────────────────
cA, cB, cC, cD = CARTS["A"], CARTS["B"], CARTS["C"], CARTS["D"]
SH_A, SH_B = cA[1] + 18, cB[1] + 18            # 샤프트 전장 (H+10+8)
SH_C, SH_D = cC[1] + 18, cD[1] + 18
UP_SL, FO_SL = 30.0, 26.0                      # tube.scad 와 같아야 한다
UP_H, FO_H = UP_SL + 14, FO_SL + 14

# 상완: A1 요크(reach 62) → T2(뒤집힘) → T1 튜브 → T3 → J3 샤프트
A1_REACH, A2_REACH = 62.0, 54.0
T2_TOP = A1_REACH - 12 + UP_H                  # 테이퍼가 요크 보스에 물린다
T1_LO = T2_TOP - UP_SL * 0.62
J3_SHAFT_TIP = (L2 - J3_Z) - SH_B              # 샤프트 끝 (아래로 매달림)
T3_LO = J3_SHAFT_TIP - UP_SL * 0.62
T1_LEN = T3_LO + UP_SL * 0.62 - T1_LO
GS_OFF2 = P["D2"] / 2 + 30 + 6          # 스프링 팩 축 — 상완 튜브 옆
GS_OFF4 = P["D3"] / 2 + 30 + 6          # 전완 튜브 옆
# 전완
T5_TOP = A2_REACH - 12 + FO_H
T4_LO = T5_TOP - FO_SL * 0.62
J5_SHAFT_TIP = (L3 - J5_Z) - SH_C
T6_LO = J5_SHAFT_TIP - FO_H
T4_LEN = T6_LO + FO_SL * 0.62 - T4_LO

# 토치: 건 프레임 → torch_mount 프레임. y_g→−z_a, z_g→x_a, x_g→−y_a
GUN_R = np.array([[0., 0., 1.], [-1., 0., 0.], [0., -1., 0.]])

ASM = []


def put(part, size, link, ops, note=""):
    ASM.append(dict(part=part, size=size, link=link, ops=ops, note=note))


def put_group(group, link, base_ops):
    for pid, s, off in group:
        put(pid, s, link, base_ops + [("t", off)])


# base ─────────────────────────────────────────────────────────
put("B1", None, "base", [("t", [0, 0, -26])])
for i in range(3):
    put("B2", None, "base", [("r", [0, 0, 60 + 120 * i]), ("t", [78, 0, -36])])
put("B3", None, "base", [("t", [0, 0, -26])])
put_group(rotor("A", True), "base", [("t", [0, 0, cA[1]]), ("r", [180, 0, 0])])

# link1 ────────────────────────────────────────────────────────
put("S1", None, "link1", [])
put_group(stator("A"), "link1", [("t", [0, 0, cA[1]]), ("r", [180, 0, 0])])
put_group(stator("A"), "link1", [("t", [0, -cA[1] / 2, L1]), ("r", [-90, 0, 0])])
# 무영장력의 A 점 — 관절축에서 연직 아래로 a. 실제 a 는 해가 정하므로
# 여기서는 자리만 잡아 두고 4단계에서 z 를 다시 쓴다.
put("G9", None, "link1", [("t", [0, 0, L1 - 80]), ("r", [180, 0, 0])])

# link2 (상완) ─────────────────────────────────────────────────
put_group(rotor("A", False), "link2", [("t", [0, -cA[1] / 2, 0]), ("r", [-90, 0, 0])])
# 스프링 팩은 튜브 *옆* 이다. 코일은 소모품이 아니라 튜브 안에 묻어도
# 되지만, 접힘 요크와 턴버클을 손볼 자리가 필요해 밖에 둔다.
GS_ANC2 = T1_LO + T1_LEN - 34      # 클램프 윗면이 튜브 끝과 나란하다
put("G2", None, "link2", [("t", [0, 0, GS_ANC2])])
put("G1", None, "link2", [("t", [0, 0, GS_ANC2 - 20]), ("r", [180, 0, 0])])
# 시브 암 — J2 축에서 링크 *뒤* 로 b. z 는 4단계에서 해가 정한다.
put("G3", None, "link2", [("t", [0, 0, 0]), ("r", [180, 0, 0])])
put("A1", None, "link2", [])
put("T2", None, "link2", [("t", [0, 0, T2_TOP]), ("r", [180, 0, 0])])
put("T1", None, "link2", [("t", [0, 0, T1_LO])])
put("T3", None, "link2", [("t", [0, 0, T3_LO])])
put_group(rotor("B", True), "link2",
          [("t", [0, 0, L2 - J3_Z]), ("r", [180, 0, 0])])

# link3 (팔꿈치) ───────────────────────────────────────────────
put("S2", None, "link3", [])
put_group(stator("B"), "link3", [("r", [180, 0, 0])])
put_group(stator("B"), "link3", [("t", [0, -cB[1] / 2, J3_Z]), ("r", [-90, 0, 0])])
put("GA", None, "link3", [("t", [0, 0, J3_Z - 80]), ("r", [180, 0, 0])])

# link4 (전완) ─────────────────────────────────────────────────
put_group(rotor("B", False), "link4", [("t", [0, -cB[1] / 2, 0]), ("r", [-90, 0, 0])])
GS_ANC4 = T4_LO + T4_LEN - 34
put("G5", None, "link4", [("t", [0, 0, GS_ANC4])])
put("G4", None, "link4", [("t", [0, 0, GS_ANC4 - 20]), ("r", [180, 0, 0])])
put("G6", None, "link4", [("t", [0, 0, 0]), ("r", [180, 0, 0])])
put("A2", None, "link4", [])
put("T5", None, "link4", [("t", [0, 0, T5_TOP]), ("r", [180, 0, 0])])
put("T4", None, "link4", [("t", [0, 0, T4_LO])])
put("T6", None, "link4", [("t", [0, 0, T6_LO])])
put_group(rotor("C", True), "link4",
          [("t", [0, 0, L3 - J5_Z]), ("r", [180, 0, 0])])

# link5 (손목) ─────────────────────────────────────────────────
put("S3", None, "link5", [])
put_group(stator("C"), "link5", [("r", [180, 0, 0])])
put_group(stator("C"), "link5", [("t", [0, -cC[1] / 2, J5_Z]), ("r", [-90, 0, 0])])
# G7 머신드 코일 스프링은 부품으로 설계했지만 조립에 넣지 않는다 — 위 주석 참조.
# cad/counterbalance.scad 에 남아 있고 도면 AC 가 형상을 싣는다.

# link6 (손목 출력 + J7 소켓) ──────────────────────────────────
put("S4", None, "link6", [])
put_group(rotor("C", False), "link6", [("t", [0, -cC[1] / 2, 0]), ("r", [-90, 0, 0])])
put_group(stator("D"), "link6", [("t", [0, 0, J7_Z - cD[1]])])

# link7 (J7 출력) ────────────────────────────────────────────
put_group(rotor("D", True), "link7", [("t", [0, 0, -cD[1]])])
put("E1", None, "link7", [])

# torch_mount (link7 에 END_Z 로 고정 · 원점 = 배럴 축) ───────────
# 예전 micro_y 프레임과 같은 자리다. 스테이지를 빼면서 그 39 mm 를 E1
# 페디스털이 채웠으므로 토치는 한 밀리도 움직이지 않았다.
put("E8", None, "torch_mount", [])
put("E9", None, "torch_mount", [])
put("E10", None, "torch_mount", [])
put("E12", None, "torch_mount", [("t", [6, 0, 30])])   # 베이스판 위

LINKS = ["base", "link1", "link2", "link3", "link4", "link5", "link6", "link7",
         "torch_mount"]

# URDF 체인 (관절 오프셋). 롤 축 방향 재분할은 기구학을 바꾸지 않는다.
CHAIN = [("base", None, [0, 0, 0]),
         ("link1", ("z",), [0, 0, 0]),
         ("link2", ("y",), [0, 0, L1]),
         ("link3", ("z",), [0, 0, L2 - J3_Z]),
         ("link4", ("y",), [0, 0, J3_Z]),
         ("link5", ("z",), [0, 0, L3 - J5_Z]),
         ("link6", ("y",), [0, 0, J5_Z]),
         ("link7", ("z",), [0, 0, J7_Z]),
         ("torch_mount", None, [0, 0, END_Z])]


# ── STL 입출력 ───────────────────────────────────────────────────
import struct  # noqa: E402


def read_stl(path):
    b = open(path, "rb").read()
    if b[:5] == b"solid" and b"facet" in b[:4096]:
        v = re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", b)
        return np.array([[float(x) for x in t] for t in v], float).reshape(-1, 3, 3)
    n = struct.unpack("<I", b[80:84])[0]
    d = np.frombuffer(b[84:84 + 50 * n], dtype=np.uint8).reshape(n, 50)
    return d[:, 12:48].copy().view("<f4").reshape(n, 3, 3).astype(float)


def write_stl(path, tris, header=b"nar_scribe_arm"):
    v = np.asarray(tris, dtype="<f4")
    nn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    ln = np.linalg.norm(nn, axis=1, keepdims=True)
    nn = np.divide(nn, ln, out=np.zeros_like(nn), where=ln > 0).astype("<f4")
    with open(path, "wb") as f:
        f.write(header.ljust(80, b" ")[:80])
        f.write(struct.pack("<I", len(v)))
        for k in range(len(v)):
            f.write(nn[k].tobytes() + v[k].tobytes() + b"\x00\x00")
    return len(v)


# ── 질량 특성 — 닫힌 삼각형 메시의 정확한 관성 텐서 ──────────────
def mass_props(tris):
    """(부피 mm^3, 중심 mm, 원점 기준 관성 mm^5) — 사면체 분해."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    det = np.einsum("ij,ij->i", a, np.cross(b, c))
    vol = det.sum() / 6.0
    cen = (det[:, None] * (a + b + c) / 4.0).sum(0) / (6.0 * vol) if vol else np.zeros(3)
    K = np.array([[2., 1., 1.], [1., 2., 1.], [1., 1., 2.]])
    C = np.zeros((3, 3))
    for i in range(len(tris)):
        A = np.array([a[i], b[i], c[i]])
        C += det[i] / 120.0 * (A.T @ K @ A)
    return vol, cen, np.trace(C) * np.eye(3) - C


# ── 정점 클러스터링 감축 (문서 도면용 저폴리) ────────────────────
def drop_internal_faces(tri):
    """두 부품이 맞닿아 생긴 내부 경계면을 지운다.

    같은 자리에 삼각형이 두 장 겹치면 어느 쪽을 그릴지가 픽셀·프레임마다
    갈린다 — RViz 깜빡임의 정체다. 법선이 반대인 짝은 솔리드 사이의 내부면
    이니 둘 다 지우고, 같은 방향이면 단순 중복이니 한 장만 남긴다.
    페이로드 STEP 처럼 맞닿은 솔리드가 면을 공유하는 경우가 여기 걸린다.
    """
    n0 = len(tri)
    if n0 == 0:
        return tri, 0

    # 면적 0 은 그려지지도 않고 법선도 못 낸다 — 테셀레이터 찌꺼기다.
    ar = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0],
                                       tri[:, 2] - tri[:, 0]), axis=1)
    tri = tri[ar > 1e-9]

    def prune(t, key, sgn, pairs_only=False):
        """같은 키에 모인 면들을 부호로 판정해 지운다.

        pairs_only 면 법선이 반대인 짝만 상쇄한다. 짝 제거는 발산정리 적분에
        영향이 없어 부피가 보존된다 — 같은 방향 중복까지 지우면 부피가 바뀌고,
        그게 정말 중복인지 아니면 서로 다른 면인지 좌표만으로는 못 가른다.
        """
        _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
        dup = np.flatnonzero(cnt > 1)
        if dup.size == 0:
            return t
        keep = np.ones(len(t), bool)
        order = np.argsort(inv, kind="stable")
        start = np.searchsorted(inv[order], np.arange(len(cnt)))
        for g in dup:
            mem = order[start[g]:start[g] + cnt[g]]
            sp = sgn[mem]
            pos, neg = mem[sp > 0], mem[sp < 0]
            if pairs_only:
                k = min(len(pos), len(neg))
                if k:
                    keep[pos[:k]] = keep[neg[:k]] = False
                continue
            keep[mem] = False
            if len(pos) != len(neg):       # 남는 쪽 한 장만 살린다
                keep[(pos if len(pos) > len(neg) else neg)[0]] = True
        return t[keep]

    # 1차 — 정점이 정확히 같은 면. 한 테셀레이션 안에서 생긴 중복이 여기 걸린다.
    n = len(tri)
    q = np.ascontiguousarray(np.round(tri * 1000.0).astype(np.int64))  # 1 µm 격자
    vk = q.view(np.dtype((np.void, 24))).reshape(n, 3)     # 정점 하나 = 키 하나
    srt = np.sort(vk, axis=1)                              # 방향 무관 지문
    j = (vk == srt[:, [0]]).argmax(axis=1)                 # 순환 순서 부호
    sgn = np.where(vk[np.arange(n), (j + 1) % 3] == srt[:, 1], 1, -1)
    tri = prune(tri, np.ascontiguousarray(srt).view(np.dtype((np.void, 72))).ravel(),
                sgn)

    # 2차 — 정점은 다르지만 같은 자리에 같은 방향으로 놓인 면. 맞닿은 두
    # 솔리드를 따로 테셀레이트하면 삼각형 분할이 달라 1차가 못 잡는다.
    n = len(tri)
    nm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nm /= np.linalg.norm(nm, axis=1, keepdims=True)
    cen = tri.mean(axis=1)
    k2 = np.ascontiguousarray(np.hstack([
        np.round(cen / 0.02), np.round(np.abs(nm) / 0.01)]).astype(np.int64))
    ref = np.where(np.abs(nm[:, 0]) > 1e-9, nm[:, 0],
                   np.where(np.abs(nm[:, 1]) > 1e-9, nm[:, 1], nm[:, 2]))
    tri = prune(tri, k2.view(np.dtype((np.void, 48))).ravel(),
                np.where(ref >= 0, 1, -1), pairs_only=True)
    return tri, int(n0 - len(tri))


def decimate(tri, cell):
    v = tri.reshape(-1, 3)
    q = np.floor(v / cell).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    n = inv.max() + 1
    pts = np.zeros((n, 3))
    cnt = np.zeros(n)
    np.add.at(pts, inv, v)
    np.add.at(cnt, inv, 1)
    pts /= cnt[:, None]
    f = inv.reshape(-1, 3)
    keep = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    out = pts[f[keep]]
    if not len(out):
        return out
    a = np.linalg.norm(np.cross(out[:, 1] - out[:, 0], out[:, 2] - out[:, 0]), axis=1)
    return out[a > cell * cell * 0.06]


def decimate_to(tri, target):
    """삼각형 수가 target 근처가 되는 격자 크기를 이분법으로 찾는다."""
    lo, hi = 0.3, 60.0
    best = tri
    for _ in range(22):
        c = math.sqrt(lo * hi)
        out = decimate(tri, c)
        if len(out) > target:
            lo = c
        else:
            hi = c
            best = out
    return best if len(best) else decimate(tri, lo)


# ── 무영장력(zero free length) 중력 보상 ─────────────────────────
# τ_스프링 = k·a·b·sinφ 는 중력의 sin 을 정확히 따라간다. A 를 관절축에서
# 연직으로 a, B 를 링크 위로 b 잡고 그 사이를 강성 k 인 스프링으로 당기되
# **자유장이 0** 이면 F = k·|AB| 가 되고 위 식이 나온다. REV 2 초안은 이것을
# 버렸다 — |AB| 가 φ=0° 에서 30 mm, 150° 에서 261 mm 라 스프링이 8.7 배로
# 늘어야 한다고 봤기 때문이다.
#
# 그 계산이 틀렸다. 8.7 : 1 은 |AB| 의 비이지 **스프링 몸통의 비가 아니다**.
# 자유장 0 은 스프링 하나로 만드는 물건이 아니라 케이블로 만드는 것이다 —
# 스프링을 링크 안에 눕히고 케이블을 B 의 시브로 빼면, 케이블 길이를
# 턴버클로 맞춰 "|AB| = 0 일 때 스프링이 자유장" 이 되게 할 수 있다. 그러면
# 스프링 몸통은 L0 + |AB| 이고 신장비는 (L0+261)/(L0+30) — L0 = 130 이면
# 2.4 : 1 이다. 만들 수 있는 물건이 된다.
#
# 진짜 대가는 다른 데 있다. 케이블이 B 에서 **꺾여야** 하고, 시브를 감는
# 호의 길이가 φ 에 따라 변한다. 그 항이 무영장력을 깨뜨린다. 아래 zfl_path
# 는 그 감김까지 넣은 정확한 경로장이고, 잔여토크는 그것 때문에 0 이 아니다.
G_STEEL = 79300.0           # MPa — 강 전단탄성계수
SPR_A, SPR_M = 2005.0, 0.168    # 크롬-실리콘 ASTM A401: Sut = A/d^m (Shigley)
SPR_FRAC = 0.45             # 허용 전단응력 / Sut — 쇼트피닝 · 유한수명
SHEAVE_R = 8.0              # 시브 홈 반경 [mm] — Ø3 벡트란 로프 (D/d 5.3)
RHO_SPR = 7.85e-6           # kg/mm³ — 스프링강


def spr_sut(d):
    return SPR_A / d ** SPR_M


def spr_kw(C):
    """Wahl 보정 — 코일 안쪽 곡률이 전단응력을 키운다."""
    return (4 * C - 1) / (4 * C - 4) + 0.615 / C


def zfl_path(a, b, rB, ph):
    """케이블 가변 경로장 P(φ) 와 |AB| [mm].

    A = (0, −a) 는 고정링크, B = −b·û(φ) 는 움직이는 링크. 케이블은 링크 축을
    타고 와 B 의 시브(반경 rB)를 감고 A 로 나간다. 감김각 θ 가 φ 와 함께
    변하므로 경로장은 |AB| 가 아니라 rB·θ + √(|AB|²−rB²) 다.
    """
    s, c = np.sin(ph), np.cos(ph)
    ABx, ABz = b * s, -a + b * c
    L = np.hypot(ABx, ABz)
    theta = np.pi - np.arccos(np.clip((s * ABx + c * ABz) / L, -1.0, 1.0))
    return rB * theta + np.sqrt(np.maximum(L * L - rB * rB, 1e-9)), L


_PATH = {}


def zfl_path_cached(a, b, rB, ph):
    """경로장 P(φ) 는 (a, b, 시브반경)만의 함수다 — 질량 고정점을 돌 때마다
    다시 풀면 빌드가 20분이 된다. 격자점마다 한 번만 풀고 재사용한다.

    키에 φ 구간이 들어가야 한다. J2 는 0~150°, J4 는 0~160° 라 점 개수가 같아도
    다른 곡선이다 — 이것을 빼먹으면 J4 가 J2 의 곡선을 물려받는다."""
    ck = (a, b, rB, float(ph[0]), float(ph[-1]), len(ph))
    if ck not in _PATH:
        P, L = zfl_path(a, b, rB, ph)
        _PATH[ck] = (P, L, np.gradient(P, ph))
    return _PATH[ck]


def zfl_layout(tau_j, a, b, rB, ph_all, ph_fit):
    """(a,b) 고정 → (k, P0) 를 최소자승으로.

    τ_s(φ) = −k·(P−P0)·dP/dφ 는 미지수 (k, k·P0) 에 대해 **선형**이라
    반복 없이 풀린다. P0 는 케이블 길이 — 실물에서는 턴버클로 맞추는 값이다.
    """
    P_a, L_a, dP_a = zfl_path_cached(a, b, rB, ph_all)
    P_f, _, dP_f = zfl_path_cached(a, b, rB, ph_fit)
    M = np.column_stack([P_f * dP_f, -dP_f])
    (k, kP0), *_ = np.linalg.lstsq(M, tau_j * np.sin(ph_fit) * 1000.0, rcond=None)
    if k <= 0:
        return None
    P0 = kP0 / k
    x = P_a - P0
    if x.min() < 5.0:                       # 케이블은 전 구간에서 팽팽해야 한다
        return None
    tau_s = k * x * dP_a / 1000.0                  # 스프링이 만드는 상쇄 토크
    tau_g = tau_j * np.sin(ph_all)
    return dict(k=float(k), P0=float(P0), xmin=float(x.min()), xmax=float(x.max()),
                Lmin=float(L_a.min()), Lmax=float(L_a.max()),
                phi=[math.degrees(v) for v in ph_all],
                tau=[float(v) for v in tau_g], tau_s=[float(v) for v in tau_s],
                res=[float(v) for v in (tau_g - tau_s)],
                res_fit=float(np.max(np.abs(tau_j * np.sin(ph_fit)
                                            - k * (P_f - P0) * dP_f / 1000.0))),
                res_all=float(np.max(np.abs(tau_g - tau_s))))


def spr_end_vol(d, D):
    """나사 플러그 한 개의 부피 [mm³] — cad/counterbalance.scad 의 plug 와 같은 식.

    끝단을 세지 않으면 최적화가 보어만 넓은(C 가 큰) 코일을 고른다. 그런 코일은
    선재는 가볍지만 플러그 8개가 코일만큼 무거워지고, 그 무게가 중력 토크로
    돌아온다. J4 에서 실제로 코일 335 g 에 끝단 256 g 이 붙었다.
    """
    ro, rim, h = (D - d) / 2.0, 1.6 * d, 2.2 * d
    return (math.pi * (ro ** 2 - max(ro - rim, 0.0) ** 2) * h      # 림
            + 3 * (1.8 * d) * max(ro - rim, 0.0) * (0.6 * h)       # 스포크
            + math.pi / 4 * (3 * d) ** 2 * h                       # 허브
            + 3.5 * d ** 3)                                        # 아이렛


def spr_wire(F, k, C):
    """최대힘 F [N] · 강성 k [N/mm] · 지수 C=D/d → (d, D, n).

    선경은 응력이 정한다: τ = Kw·8·F·C/(π d²) = SPR_FRAC·Sut(d). Sut 가 d 에
    딸려 있어 고정점 반복으로 푼다.
    """
    d = 5.0
    for _ in range(14):                     # 고정점이라 열 번 안쪽에서 수렴한다
        d = math.sqrt(spr_kw(C) * 8 * F * C / (math.pi * SPR_FRAC * spr_sut(d)))
    return d, C * d, G_STEEL * d / (8 * C ** 3 * k)


def zfl_solve(tau_j, phi_hi, fit_lo, bay, od_max, cfgs, arange, brange,
              res_cap=1.8, gap=28, endf=1.2):
    """자리(베이 길이·OD)를 지키면서 잔여토크가 최소인 (a, b, 스프링).

    순서는 가스 스프링 때와 같다 — **링크가 내주는 자리가 먼저**다. 다만
    이번에는 잔여토크가 0 이 아니다. 그렇다고 잔여를 목적함수로 두면 안 된다 —
    소수점 셋째 자리를 좇는 순간 a 가 b 의 1/3 로 밀려 스프링이 배로 무거워지고
    (강재 부피 ∝ a/b + b/a + 1.732 라 a = b 에서 최소다), 그 무게가 다시
    중력 토크로 돌아온다. 그래서 **잔여는 제약(수용 시험 7 의 판정선), 질량이
    목적**이다. res_cap 이 그 판정선이다.
    cfgs 는 (좌우 대칭 가닥 수, 접는 횟수) 후보다. 대칭은 링크 중심선을 벗어난
    하중이 관절에 모멘트를 만들지 않게 하고, 접기는 베이보다 긴 스프링을 반으로
    눕힌다. 접을지 말지는 정하지 않고 **질량이 고르게** 둔다 — 접으면 코일은
    짧아지지만 접힘 요크가 붙는다.
    """
    ph_all = np.linspace(0.0, math.radians(phi_hi), 361)
    ph_fit = np.linspace(math.radians(fit_lo), math.radians(phi_hi), 361)
    best = None
    for a in arange:
        for b in brange:
            if abs(a - b) < gap:            # φ=0 에서 A 와 B 가 부딪힌다
                continue
            lay = zfl_layout(tau_j, a, b, SHEAVE_R, ph_all, ph_fit)
            if lay is None:
                continue
            F = lay["k"] * lay["xmax"]
            for npar, nser in cfgs:
              for C in range(5, 13):
                  d, D, n = spr_wire(F / npar, lay["k"] / npar * nser, C)
                  if n < 4:
                      continue
                  L0, od = n * d, d * (C + 1)
                  seg = L0 + lay["xmax"] / nser + endf * D
                  hel = math.degrees(math.atan((d + (lay["xmax"] / nser) / n)
                                               / (math.pi * D)))
                  if od > od_max or seg > bay or hel > 10.0:
                      continue
                  if lay["res_fit"] > res_cap:
                      continue
                  m_coil = math.pi / 4 * d * d * math.pi * D * n * npar * nser * RHO_SPR
                  m_end = 2 * npar * nser * spr_end_vol(d, D) * RHO_SPR
                  mass = m_coil + m_end
                  key = (mass,)
                  if best is None or key < best[0]:
                      r = dict(lay)
                      r.update(a=float(a), b=float(b), rB=SHEAVE_R, C=C, d=d, D=D, n=n,
                               L0=L0, od=od, seg=seg, helix=hel, npar=npar, nser=nser,
                               F2=F, F1=lay["k"] * lay["xmin"],
                               sigma=spr_kw(C) * 8 * (F / npar) * C / (math.pi * d * d),
                               sut=spr_sut(d), mass=mass, m_coil=m_coil, m_end=m_end)
                      best = (key, r)
    return best[1] if best else None


def write_spring_scad(zfl):
    """무영장력 레이아웃과 코일 치수를 내보낸다. cad/gen_spring.scad 는 자동 생성물이다."""
    out = ["// 자동 생성 — scripts/build_cad.py 가 중력 토크에서 역산한 무영장력",
           "// 레이아웃과 인장 코일 치수. 손으로 고치지 말 것.", ""]
    for nm, r in zfl.items():
        out.append(f"// {nm}: a {r['a']:.0f} · b {r['b']:.0f} · k {r['k']:.3f} N/mm · "
                   f"케이블 {r['F1']:.0f}→{r['F2']:.0f} N · 잔여 {r['res_fit']:.2f} N·m")
        out.append(f"ZFL_{nm} = [{r['a']:.2f}, {r['b']:.2f}, {r['rB']:.2f}, "
                   f"{r['P0']:.3f}, {r['k']:.4f}];")
        out.append(f"SPR_{nm} = [{r['d']:.3f}, {r['D']:.3f}, {r['n']:.2f}, "
                   f"{r['L0']:.2f}, {r['seg']:.2f}, {r['nser']:d}, {r['npar']:d}];")
        out.append("")
    open(os.path.join(CAD, "gen_spring.scad"), "w", encoding="utf-8").write("\n".join(out))

# ── OpenSCAD 렌더 ────────────────────────────────────────────────
def render(pid, size, force=False):
    dst = os.path.join(PARTS, (pid + (size or "")) + ".stl")
    src = [os.path.join(CAD, f) for f in os.listdir(CAD) if f.endswith(".scad")]
    if not force and os.path.exists(dst) and \
            os.path.getmtime(dst) > max(os.path.getmtime(f) for f in src):
        return dst, False
    cmd = ["openscad", "--export-format", "binstl", "-D", f'PART="{pid}"']
    if size:
        cmd += ["-D", f'SZ="{size}"']
    cmd += ["-o", dst, os.path.join(CAD, "parts.scad")]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode or not os.path.exists(dst):
        raise RuntimeError(f"{pid}{size or ''} 렌더 실패\n{r.stderr[-1200:]}")
    bad = [ln for ln in r.stderr.splitlines() if "WARNING" in ln or "ERROR" in ln]
    if bad:
        print(f"    ! {pid}{size or ''}: {bad[0][:110]}")
    return dst, True


# ── 순기구학 ─────────────────────────────────────────────────────
def fk(q):
    """q = J1..J7 [rad]. 링크별 (R, t) [mm]."""
    R, t = np.eye(3), np.zeros(3)
    out, qi = {}, 0
    for name, jt, off in CHAIN:
        t = t + R @ np.asarray(off, float)
        if jt is not None:
            v = q[qi]
            qi += 1
            if jt[0] == "z":
                R = R @ rot_xyz([0, 0, math.degrees(v)])
            elif jt[0] == "y":
                R = R @ rot_xyz([0, math.degrees(v), 0])
            elif jt[0] == "px":
                t = t + R @ np.array([v, 0, 0])
            else:
                t = t + R @ np.array([0, v, 0])
        out[name] = (R.copy(), t.copy())
    return out


TCP_IN_MOUNT = np.array([77.6, 0.0, 303.9])    # K2655-2 실측 (docs/K2655-2.STEP)


# ── 조립품 단일 STL ──────────────────────────────────────────────
def write_assembly(out, pose="", coarse=False):
    """링크 메시 10 개를 한 자세로 놓고 한 파일에 합친다.

    조립 정본은 URDF 다 — STL 은 관절을 담지 못하니 이건 한 자세의 스냅샷일
    뿐이다. 그래도 CAD 뷰어·슬라이서·외부 공유처럼 URDF 를 못 읽는 쪽이
    있어서 meshes/assembly/ 에 커밋해 둔다. 자세를 바꾸면 다시 만들어야
    한다 — 파일이 스스로 움직이지 않는다.
    """
    q = [0.0] * 7
    if pose:
        v = [float(x) for x in pose.replace(" ", "").split(",") if x != ""]
        if len(v) != 7:
            raise SystemExit("--pose 는 값 7 개다: J1..J7 [deg]")
        q = [math.radians(x) for x in v]
    src = os.path.join(MESH, "collision") if coarse else MESH
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    F = fk(q)
    tris, per = [], []
    for lk in LINKS:
        t = read_stl(os.path.join(src, lk + ".stl")) * 1000.0      # m → mm
        R, o = F[lk]
        tris.append(t @ R.T + o)
        per.append((lk, len(t)))
    allt = np.vstack(tris)
    n = write_stl(out, allt / 1000.0, b"nar_scribe_arm assembly")
    R, o = F["torch_mount"]
    tcp = R @ TCP_IN_MOUNT + o
    print(f"조립품 {n} 삼각형 → {out}")
    print("  " + " · ".join(f"{k} {c}" for k, c in per))
    print(f"  자세 J1..J7 [deg] = {[round(math.degrees(x), 1) for x in q]}")
    print(f"  TCP  ({tcp[0]:+.1f}, {tcp[1]:+.1f}, {tcp[2]:+.1f}) mm  "
          f"단위 = m (URDF 와 동일)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-scad", action="store_true", help="부품 재렌더 생략")
    ap.add_argument("--force", action="store_true", help="전부 재렌더")
    ap.add_argument("--sweep", action="store_true", help="간섭 스윕")
    ap.add_argument("--asm", nargs="?", const="", metavar="OUT.stl",
                    help="링크 메시를 한 파일로 합친다 (기본 meshes/assembly/assembly.stl)")
    ap.add_argument("--pose", default="", metavar="J1..J7",
                    help="--asm 자세. 관절 7개 [deg]. 기본 전부 0")
    ap.add_argument("--coarse", action="store_true",
                    help="--asm 에 간이 메시를 쓴다 (6 천 삼각형, 뷰어용)")
    args = ap.parse_args()

    if args.asm is not None:
        write_assembly(args.asm or os.path.join(ASMD, "assembly.stl"),
                       args.pose, args.coarse)
        return
    os.makedirs(PARTS, exist_ok=True)

    # ── 1. 부품 렌더 ──────────────────────────────────────────────
    need = []
    for pid, mat, name in CART_PARTS:
        sizes = ["A", "B", "C", "D"] if pid != "C2S" else ["A", "B", "C"]
        for s in sizes:
            need.append((pid, s, mat, name))
    for pid, s, mat, name in BODY_PARTS:
        need.append((pid, None, mat, name))

    print("── 부품 렌더 ──")
    nre = 0
    if not args.no_scad:
        for pid, s, _, _ in need:
            _, did = render(pid, s, args.force)
            nre += did
    print(f"  부품 {len(need)}종 · 재렌더 {nre}")

    # ── 2. 부품별 질량 특성 ──────────────────────────────────────
    PROP = {}
    for pid, s, mat, name in need:
        f = os.path.join(PARTS, (pid + (s or "")) + ".stl")
        if not os.path.exists(f):
            continue
        tri, _ = drop_internal_faces(read_stl(f))
        vol, cen, I0 = mass_props(tri)
        PROP[(pid, s)] = dict(tri=tri, vol=vol, cen=cen, I0=I0, mat=mat, name=name,
                              mass=vol / 1000.0 * RHO[mat] / 1000.0)   # kg

    # ── 3. 페이로드 K2655-2 — 사용자 STEP 을 그대로 테셀레이트 ───
    tdir = os.path.join(PARTS, "torch")
    if not os.path.exists(os.path.join(tdir, "solid1.stl")):
        print("── K2655-2 테셀레이트 (몇 분 걸린다) ──")
        subprocess.run([sys.executable, os.path.join(HERE, "step_tess.py"),
                        os.path.join(DOCS, "K2655-2.STEP"),
                        os.path.join(tdir, "torch_all.stl"),
                        "--tol", "0.5", "--split", tdir], check=True)
    torch_parts = []
    for k, (nm, mat, kg) in enumerate(TORCH_SOLIDS):
        f = os.path.join(tdir, f"solid{k+1}.stl")
        # 테셀레이터가 같은 면을 두 번 낸 곳이 있다. 그대로 두면 발산정리
        # 적분이 그 면의 유량을 두 번 세서 부피가 부풀고, 유효밀도 = 질량/부피
        # 가 물리적이지 않은 값이 된다 (노즐이 구리인데 3.7 g/cm³ 로 나왔다).
        tri, _ = drop_internal_faces(read_stl(f))
        tri = tri @ GUN_R.T + np.array([-GUN_OFF, 0, 0])     # 건 → torch_mount 프레임
        vol, cen, I0 = mass_props(tri)
        PROP[(f"K{k+1}", None)] = dict(tri=tri, vol=vol, cen=cen, I0=I0, mat="torch",
                                       name=nm, mass=kg, note=mat)
        torch_parts.append(f"K{k+1}")
        put(f"K{k+1}", None, "torch_mount", [], nm)

    global TORCH_CG
    tm_, tc_ = 0.0, np.zeros(3)
    for pid in torch_parts:
        p_ = PROP[(pid, None)]
        tm_ += p_["mass"]; tc_ += p_["mass"] * p_["cen"]
    TORCH_CG = tc_ / tm_
    print(f"  페이로드 {tm_:.3f} kg · 중심 ({TORCH_CG[0]:+.0f},{TORCH_CG[1]:+.0f},"
          f"{TORCH_CG[2]:+.0f}) mm (토치 프레임) · 솔리드 {len(torch_parts)}개")

    # ── 4. 무영장력 레이아웃 역산 (질량이 정해진 뒤) ─────────────
    def beyond(links):
        m, s = 0.0, np.zeros(3)
        for it in ASM:
            if it["link"] not in links:
                continue
            p = PROP.get((it["part"], it["size"]))
            if p is None:
                continue
            R, t = compose(it["ops"])
            m += p["mass"]
            s += p["mass"] * (R @ p["cen"] + t + LINK_OFF[it["link"]])
        return m, (s / m if m else s)

    # 링크 프레임을 기준 링크 좌표로 옮기는 오프셋 (영점 자세)
    def offsets_from(root):
        F = fk([0.0] * 9)
        R0, t0 = F[root]
        return {k: R0.T @ (F[k][1] - t0) for k in F}

    LINK_OFF = offsets_from("link2")
    m2, c2 = beyond(["link2", "link3", "link4", "link5", "link6", "link7",
                     "torch_mount"])
    m2 += TORCH_KG
    c2 = (c2 * (m2 - TORCH_KG) + TORCH_KG * (LINK_OFF["torch_mount"] + TORCH_CG)) / m2
    LINK_OFF = offsets_from("link4")
    m4, c4 = beyond(["link4", "link5", "link6", "link7", "torch_mount"])
    m4 += TORCH_KG
    c4 = (c4 * (m4 - TORCH_KG) + TORCH_KG * (LINK_OFF["torch_mount"] + TORCH_CG)) / m4

    g = 9.80665

    def part_mc(pid, lk, off):
        """조립된 부품 하나의 (질량, 기준링크 좌표 중심)."""
        for it in ASM:
            if it["part"] == pid and it["link"] == lk:
                pp = PROP[(it["part"], it["size"])]
                R, t = compose(it["ops"])
                return pp["mass"], R @ pp["cen"] + t + off[lk]
        return 0.0, np.zeros(3)

    # 스프링 질량은 해가 정하는데 그 질량이 다시 중력 토크에 들어간다. 렌더된
    # 스프링을 일단 빼내고, 해가 내놓은 질량을 같은 자리에 도로 넣어 고정점을
    # 돌린다. 이것을 하지 않으면 빌드를 돌릴 때마다 스프링이 무거워진다 —
    # 실제로 16.6 → 18.6 → 20.5 kg 로 발산했다.
    def close_loop(pid, lk, off, m_all, c_all, phi_hi, bay, od_max, cfgs,
                   arange, brange):
        ms, cs = part_mc(pid, lk, off)
        mb = m_all - ms
        cb = (c_all * m_all - cs * ms) / mb
        cur, Z = ms, None
        for _ in range(20):
            mt = mb + cur
            ct = (cb * mb + cs * cur) / mt
            tj = mt * g * math.hypot(ct[0], ct[2]) / 1000.0
            Z = zfl_solve(tj, phi_hi, 30.0, bay, od_max, cfgs, arange, brange)
            if Z is None:
                raise SystemExit(f"무영장력 해 없음 ({pid}) — 베이/OD 제약을 다시 볼 것")
            if abs(Z["mass"] - cur) < 0.002:
                break
            cur = 0.5 * (cur + Z["mass"])          # 진동을 막는 완화
        return Z, tj, mt, ct

    # 스프링이 들어갈 자리는 여전히 협상 대상이 아니다. 다만 이번에는 소모품이
    # 아니라 반영구 부품이라 **튜브 옆이 아니라 안** 이어도 된다 — 그래도 지금은
    # 조립성 때문에 옆에 둔다. 베이는 가스 스프링이 쓰던 그 구간이다.
    BAY2 = L2 - J3_Z - 85.0
    BAY4 = L3 - J5_Z - 85.0
    # 앵커가 얹힐 수 있는 최대 깊이. link1 은 기둥 200 mm 를 내주지만 link3 은
    # 팔꿈치 소켓뿐이다. 탐색 상한과 규칙 상한이 갈라지지 않게 한 곳에서 낸다.
    AMAX2, AMAX4 = L1 - 30.0, J3_Z + 50.0
    LINK_OFF = offsets_from("link2")
    CFG = [(2, 1), (2, 2)]
    Z2, tau2, m2, c2 = close_loop("G1", "link2", LINK_OFF, m2, c2, 150.0, BAY2,
                                  62.0, CFG, range(40, int(AMAX2) + 1, 2), range(62, 149, 2))
    LINK_OFF = offsets_from("link4")
    Z4, tau4, m4, c4 = close_loop("G4", "link4", LINK_OFF, m4, c4, 160.0, BAY4,
                                  52.0, CFG, range(40, int(AMAX4) + 1, 2), range(50, 143, 2))
    write_spring_scad({"J2": Z2, "J4": Z4})
    json.dump({nm: dict(r, phi_hi=ph, tau_max=tj, m=mm, cg=list(cc))
               for nm, r, ph, tj, mm, cc in (("J2", Z2, 150.0, tau2, m2, c2),
                                             ("J4", Z4, 160.0, tau4, m4, c4))},
              open(os.path.join(DOCS, "figures", "_cam.json"), "w", encoding="utf-8"),
              ensure_ascii=False)

    print("── 중력 보상 (무영장력) ──")
    for nm, m, c, tj, ph_hi, r in (("J2", m2, c2, tau2, 150, Z2),
                                   ("J4", m4, c4, tau4, 160, Z4)):
        print(f"  {nm}: 하류질량 {m:5.2f} kg · 중심 ({c[0]:+.0f},{c[2]:+.0f}) mm · "
              f"최대토크 {tj:5.1f} N·m")
        print(f"      a {r['a']:.0f} · b {r['b']:.0f} mm · k {r['k']:.3f} N/mm · "
              f"|AB| {r['Lmin']:.0f}→{r['Lmax']:.0f} · 케이블 {r['F1']:.0f}→{r['F2']:.0f} N")
        print(f"      코일 Ø{r['od']:.0f} × {r['seg']:.0f} mm ×{r['npar']*r['nser']} "
              f"(d {r['d']:.1f} · C {r['C']} · n {r['n']:.0f}) · "
              f"응력 {r['sigma']:.0f}/{r['sut']:.0f} MPa · "
              f"{r['mass']*1000:.0f} g (선재 {r['m_coil']*1000:.0f} + 끝단 {r['m_end']*1000:.0f})")
        print(f"      잔여토크 30~{ph_hi}° {r['res_fit']:.2f} N·m "
              f"(팁 {r['res_fit']/1.209:.2f} N) · 전 구간 {r['res_all']:.2f} N·m")

    # 코일 지름·시브 위치는 해가 정하므로 배치는 여기서 확정한다. 부품 렌더
    # (1단계)는 gen_spring.scad 를 읽는데 그 파일은 방금 쓰였다 — 그래서
    # 스프링·시브암·앵커는 이 시점에 다시 렌더해야 한 빌드 뒤처지지 않는다.
    def move(pid, lk, xyz):
        for it in ASM:
            if it["part"] == pid and it["link"] == lk:
                it["ops"][0] = ("t", list(xyz))
    move("G1", "link2", [0, 0, GS_ANC2 - 20])
    move("G4", "link4", [0, 0, GS_ANC4 - 20])
    move("G9", "link1", [0, 0, L1 - Z2["a"]])
    move("GA", "link3", [0, 0, J3_Z - Z4["a"]])

    if not args.no_scad:                        # 치수가 바뀌었으니 다시
        gp = ("G1", "G2", "G3", "G4", "G5", "G6", "G9", "GA")
        for pid in gp:
            render(pid, None, True)
        for pid in gp:
            tri = read_stl(os.path.join(PARTS, pid + ".stl"))
            vol, cen, I0 = mass_props(tri)
            PROP[(pid, None)].update(
                tri=tri, vol=vol, cen=cen, I0=I0,
                mass=vol / 1000.0 * RHO[PROP[(pid, None)]["mat"]] / 1000.0)

    # ── 5. 링크 메시 + 질량 특성 ─────────────────────────────────
    print("── 링크 메시 ──")
    LINKM, ndrop = {}, 0
    for lk in LINKS:
        tris, M, Iorg, msum = [], np.zeros(3), np.zeros((3, 3)), 0.0
        for it in ASM:
            if it["link"] != lk:
                continue
            p = PROP.get((it["part"], it["size"]))
            if p is None:
                print(f"    ! 부품 없음 {it['part']}{it['size'] or ''}")
                continue
            R, t = compose(it["ops"])
            tris.append(p["tri"] @ R.T + t)
            m, c = p["mass"], p["cen"]
            if m <= 0:
                continue
            # 유효 밀도 = 질량/부피. 페이로드처럼 밀도가 아니라 질량으로 주어진
            # 부품이 있어서 RHO 를 그대로 쓰면 관성이 음수가 된다.
            rho = m / p["vol"] if p["vol"] > 0 else 0.0        # kg/mm^3
            Icg = p["I0"] * rho - m * (c @ c * np.eye(3) - np.outer(c, c))
            cp = R @ c + t
            Iorg += R @ Icg @ R.T + m * (cp @ cp * np.eye(3) - np.outer(cp, cp))
            M += m * cp
            msum += m
        allt = np.vstack(tris)
        allt, nfight = drop_internal_faces(allt)
        ndrop += nfight
        write_stl(os.path.join(MESH, lk + ".stl"), allt / 1000.0, lk.encode())
        C = M / msum if msum else np.zeros(3)
        Icg = Iorg - msum * (C @ C * np.eye(3) - np.outer(C, C))
        LINKM[lk] = dict(mass=msum, cg=C, I=Icg * 1e-6, tri=len(allt))
        print(f"  {lk:9s} {len(allt):7d} tri  {msum:6.3f} kg  "
              f"중심 ({C[0]:+6.1f},{C[1]:+6.1f},{C[2]:+6.1f}) mm")
    print(f"  내부 경계면 {ndrop} 장 제거 (맞닿은 솔리드 · z-fighting)")
    tot = sum(v["mass"] for v in LINKM.values())
    print(f"  합계 {tot:.3f} kg (페이로드 {TORCH_KG:.3f} 포함) · "
          f"{sum(v['tri'] for v in LINKM.values())} 삼각형")

    # ── 5b. 간이 메시 — URDF 충돌체 + 문서 도면 공용 ─────────────
    # 표시용 메시를 그대로 충돌체로 쓰면 38만 삼각형이 되고, 테마 토큰 SVG 는
    # 폴리곤 수가 곧 파일 크기다. 정점 클러스터링으로 한 번만 줄여 둘 다 쓴다.
    ddir = os.path.join(MESH, "collision")
    os.makedirs(ddir, exist_ok=True)
    dtot = 0
    budget = {"torch_mount": 2200, "link1": 700, "link2": 520, "link3": 620,
              "link4": 520, "link5": 620, "link6": 420, "link7": 420,
              "base": 480}
    for lk in LINKS:
        tri = read_stl(os.path.join(MESH, lk + ".stl")) * 1000.0
        d = decimate_to(tri, budget[lk])
        dtot += write_stl(os.path.join(ddir, lk + ".stl"), d / 1000.0, lk.encode())
    print(f"  간이 메시 합계 {dtot} 삼각형 (URDF collision + 도면)")

    # ── 5c. 설계 규칙 검사 ──────────────────────────────────────
    # 바운딩박스 교차는 동축 부품에서 정상이라 쓸모가 없었다. 대신 조립이
    # 불가능해지는 조건만 파라미터에서 직접 본다. 인코더 링이 하우징 캐비티를
    # 뚫고 나간 것을 이 규칙으로 잡는다.
    print("── 설계 규칙 ──")
    rules = []
    for s_, c_ in CARTS.items():
        rules += [
            (f"{s_} 인코더 링이 하우징 캐비티 안에", c_[8] + 8 <= c_[0] - 14,
             f"Ø{c_[8]:.0f}+8 vs Ø{c_[0]:.0f}−14"),
            (f"{s_} 베어링 보어가 하우징 안에", c_[5] + 12 <= c_[0], 
             f"Ø{c_[5]:.0f}+12 vs Ø{c_[0]:.0f}"),
            (f"{s_} 샤프트 보어 < 베어링 내경", c_[3] + 8 <= c_[4],
             f"Ø{c_[3]:.0f}+8 vs Ø{c_[4]:.0f}"),
            (f"{s_} 플랜지가 하우징보다 큰가", c_[9] > c_[0] + 8,
             f"Ø{c_[9]:.0f} vs Ø{c_[0]:.0f}"),
        ]
    rules += [
        ("J7 카트리지가 J7_Z 안에", cD[1] + cD[10] + 8 <= J7_Z,
         f"{cD[1]+cD[10]+8:.0f} vs {J7_Z:.0f} mm"),
        ("팔꿈치 두 보어가 서로 안 뚫는가", J3_Z >= cB[0] / 2 + 6,
         f"{J3_Z:.0f} vs {cB[0]/2+6:.0f} mm"),
        ("손목 두 보어가 서로 안 뚫는가", J5_Z >= cC[0] / 2 + 6,
         f"{J5_Z:.0f} vs {cC[0]/2+6:.0f} mm"),
        ("상완 튜브 자유장 > 0", T1_LEN > 40, f"{T1_LEN:.0f} mm"),
        ("전완 튜브 자유장 > 0", T4_LEN > 40, f"{T4_LEN:.0f} mm"),
        ("배럴이 페디스털을 안 문다", GUN_OFF - 18.1 > P["EP_W"] / 2,
         f"{GUN_OFF-18.1:.0f} vs {P['EP_W']/2:.0f} mm"),
        # 파지 — 용접사가 평소 파지법을 유지할 수 있어야 한다.
        ("클램프가 손자리를 안 문다", P["CLAMP_Z1"] <= P["GRIP_Z0"],
         f"칼라 끝 {P['CLAMP_Z1']:.0f} vs 손자리 시작 {P['GRIP_Z0']:.0f} mm"),
        ("클램프가 맨살 원통 안에 있다",
         P["CLAMP_Z0"] >= -75 and P["CLAMP_Z1"] <= -5,
         f"{P['CLAMP_Z0']:.0f}~{P['CLAMP_Z1']:.0f} vs 맨살 -75~-5 mm"),
        ("클램프 보어가 배럴보다 크다",
         P["D_BARREL_CAD"] + 2 * P["FIT_GAP"] > 36.33,
         f"보어 {P['D_BARREL_CAD']+2*P['FIT_GAP']:.2f} vs 배럴 36.33 mm"),
        ("칼라 길이가 배럴경 이상", P["CLAMP_Z1"] - P["CLAMP_Z0"] >= P["D_BARREL_CAD"],
         f"{P['CLAMP_Z1']-P['CLAMP_Z0']:.0f} vs {P['D_BARREL_CAD']:.0f} mm"),
    ]
    # 무영장력 — 해가 지켜야 하는 것을 해 밖에서 다시 본다.
    for nm, Z, sock, bay, amax in (("J2", Z2, cA[9], BAY2, AMAX2),
                                   ("J4", Z4, cB[9], BAY4, AMAX4)):
        rules += [
            (f"{nm} 잔여토크가 수용시험 7 안에", Z["res_fit"] / 1.209 <= 2.0,
             f"팁 {Z['res_fit']/1.209:.2f} vs 2.00 N"),
            (f"{nm} 케이블이 전 구간 팽팽", Z["xmin"] > 0.0,
             f"최소 신장 {Z['xmin']:.0f} mm"),
            (f"{nm} 코일 응력이 허용 안에", Z["sigma"] <= SPR_FRAC * Z["sut"] + 1.0,
             f"{Z['sigma']:.0f} vs {SPR_FRAC*Z['sut']:.0f} MPa"),
            (f"{nm} 나선각이 비틀림식 안에", Z["helix"] <= 10.0,
             f"{Z['helix']:.1f}° vs 10.0°"),
            (f"{nm} 스프링 팩이 베이 안에", Z["seg"] <= bay,
             f"{Z['seg']:.0f} vs {bay:.0f} mm"),
            # 시브 암은 관절을 돌며 고정측 소켓 플랜지를 스쳐 지나간다.
            (f"{nm} 시브 암이 소켓을 안 쓴다", Z["b"] - (Z["rB"] + 13) > sock / 2,
             f"b {Z['b']:.0f}−{Z['rB']+13:.0f} vs 플랜지 반경 {sock/2:.0f} mm"),
            # φ = 0 (팔 연직)에서 A 와 B 가 가장 가까워진다.
            (f"{nm} φ=0 에서 A·B 가 안 닿는다", abs(Z["a"] - Z["b"]) >= Z["rB"] + 18,
             f"|a−b| {abs(Z['a']-Z['b']):.0f} vs {Z['rB']+18:.0f} mm"),
            # 앵커는 고정측 구조 위에 있어야 한다. link3 은 팔꿈치 소켓뿐이라
            # 어깨 기둥(200 mm)과 달리 내줄 수 있는 길이가 짧다.
            (f"{nm} 앵커가 고정측 구조 안에", Z["a"] <= amax,
             f"a {Z['a']:.0f} vs {amax:.0f} mm"),
        ]
    nbad = 0
    for name, good, detail in rules:
        if not good:
            nbad += 1
            print(f"  [위반] {name:30s} {detail}")
    print(f"  규칙 {len(rules)}건 · 위반 {nbad}건")

    # ── 6. BOM ───────────────────────────────────────────────────
    cnt = {}
    for it in ASM:
        k = (it["part"], it["size"])
        cnt[k] = cnt.get(k, 0) + 1
    bom = []
    for (pid, s), n in sorted(cnt.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
        p = PROP.get((pid, s))
        if p is None:
            continue
        bom.append(dict(id=pid + (s or ""), name=p["name"], mat=p["mat"], qty=n,
                        vol=p["vol"] / 1000.0, mass=p["mass"], total=p["mass"] * n))
    json.dump(dict(bom=bom, links={k: dict(mass=v["mass"], cg=list(v["cg"]),
                                           tri=v["tri"]) for k, v in LINKM.items()},
                   total=tot),
              open(os.path.join(DOCS, "figures", "_bom.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"── BOM {len(bom)}행 · 총 부품 {sum(b['qty'] for b in bom)}점 ──")

    # ── 7. URDF 관성 (형상에서 계산 — 원통 근사 아님) ────────────
    lines = ['<?xml version="1.0"?>',
             '<!-- 자동 생성 — scripts/build_cad.py 가 부품 솔리드의 실제 관성',
             '     텐서를 적분해 만든다. 손으로 고치지 말 것. -->',
             '<robot xmlns:xacro="http://www.ros.org/wiki/xacro">']
    for lk in LINKS:
        v = LINKM[lk]
        c, I = v["cg"] / 1000.0, v["I"]
        lines += [f'  <xacro:macro name="inertial_{lk}">', '    <inertial>',
                  f'      <origin xyz="{c[0]:.5f} {c[1]:.5f} {c[2]:.5f}" rpy="0 0 0"/>',
                  f'      <mass value="{v["mass"]:.4f}"/>',
                  f'      <inertia ixx="{I[0,0]:.6e}" ixy="{I[0,1]:.6e}" '
                  f'ixz="{I[0,2]:.6e}" iyy="{I[1,1]:.6e}" iyz="{I[1,2]:.6e}" '
                  f'izz="{I[2,2]:.6e}"/>', '    </inertial>',
                  '  </xacro:macro>']
    lines.append("</robot>")
    open(os.path.join(PKG, "urdf", "generated_inertial.xacro"), "w",
         encoding="utf-8").write("\n".join(lines) + "\n")
    dims = ['<?xml version="1.0"?>',
            "<!-- 자동 생성 — cad/params.scad 의 값을 m 단위로 옮긴 것. -->",
            '<robot xmlns:xacro="http://www.ros.org/wiki/xacro">']
    for k in ("L1", "L2", "L3", "J3_Z", "J5_Z", "J7_Z", "END_Z"):
        dims.append(f'  <xacro:property name="{k}" value="{P[k]/1000:.4f}"/>')
    dims.append("</robot>")
    open(os.path.join(PKG, "urdf", "generated_dims.xacro"), "w",
         encoding="utf-8").write("\n".join(dims) + "\n")

    # ── 8. 검증 ──────────────────────────────────────────────────
    print("── 검증 ──")
    F = fk([0.0] * 7)
    Rm, tm = F["torch_mount"]
    tcp = tm + Rm @ TCP_IN_MOUNT
    wrist = F["link6"][1]
    L4 = np.linalg.norm(tcp - wrist)
    # 최대 도달은 손목을 돌려 TCP 를 전완 연장선에 올렸을 때다. 영점 자세는
    # 토치가 전완과 동축이라 옆 오프셋만큼 짧게 나온다.
    reach = max(np.linalg.norm(
        (lambda G: G["torch_mount"][1] + G["torch_mount"][0] @ TCP_IN_MOUNT
         - G["link2"][1])(fk([0, 0, 0, 0, 0, math.radians(a), 0])))
        for a in np.linspace(-30, 30, 601))
    reach0 = np.linalg.norm(tcp - F["link2"][1])
    ok = True

    def chk(name, got, want, tol, unit=""):
        nonlocal ok
        good = abs(got - want) <= tol
        ok &= good
        print(f"  [{'OK ' if good else '실패'}] {name:26s} {got:9.3f} {unit} "
              f"(기대 {want:.3f})")

    chk("손목→TCP (L4)", L4, 408.3, 1.5, "mm")
    chk("어깨→TCP 최대 도달", reach, 1293.3, 1.0, "mm")
    print(f"       (영점 자세에서는 {reach0:.1f} mm — 토치가 전완과 동축이라 짧다)")
    chk("TCP 옆 오프셋", tcp[0] - wrist[0], 77.6, 0.2, "mm")
    chk("J6→토치 마운트 스택", tm[2] - wrist[2], 97.0, 0.2, "mm")
    nbad_I = 0
    for lk in LINKS:
        w = np.linalg.eigvalsh(LINKM[lk]["I"])
        if (w <= 0).any() or w[0] + w[1] < w[2] - 1e-12:       # 삼각부등식
            nbad_I += 1
            print(f"  [실패] {lk} 관성 텐서 비물리 {np.round(w, 6)}")
    ok &= nbad_I == 0
    print(f"  [{'OK ' if not nbad_I else '실패'}] 관성 텐서 물리성          "
          f"{len(LINKS)}개 링크 · 비물리 {nbad_I}건")
    print(f"  참고 · 총질량 {tot:.2f} kg · 손목 이후 "
          f"{sum(LINKM[k]['mass'] for k in ('link6','link7','torch_mount')):.2f} kg")
    return 0 if ok else 1


# ── 페이로드 상수 ────────────────────────────────────────────────
# docs/K2655-2.STEP 는 벤더 단순화 솔리드다 — 보이드가 0.03 cm^3 핀홀 4개뿐이라
# 보어가 모델링되어 있지 않다. 그래서 CAD 부피로 질량을 낼 수 없고, 형상·재질에서
# 역산한 1.006 kg (§5 확정, 가정대역 0.85~1.10 안)을 솔리드별로 배분한다.
TORCH_KG = 1.006
TORCH_SOLIDS = [
    ("가스 노즐 (K2655-2)",            "구리 · 절연 슬리브", 0.050),
    ("건 튜브 스완넥 R136.5 × 60°",     "강 도관 + 라이너 + 자켓", 0.340),
    ("트리거",                          "폴리아미드", 0.005),
    ("트리거 레버",                     "폴리아미드", 0.003),
    ("배럴 + 핸들 (Ø36.2 × 243)",       "유리섬유 나일론 + 구리", 0.435),
    ("디퓨저 · 콘택트팁 홀더",           "황동", 0.173),
]
TORCH_CG = np.array([88.0, 0.0, 120.0])   # torch_mount 프레임 [mm] — 아래에서 갱신


def interference(step=10, jstep=20, sub=4):
    """J6 × J7 스윕에서 페이로드와 팔 링크 사이 최소 거리 [mm].

    인접 링크는 관절에서 당연히 맞닿으므로 대상은 페이로드(torch_mount)와
    떨어진 링크(상완·전완·손목 주철)뿐이다. 감축된 충돌 메시로 재면 정점
    클러스터링 오차 ±cell 이 그대로 섞이므로 표시용 원본 해상도를 쓴다.
    """
    import itertools
    from scipy.spatial import cKDTree

    def load(lk, st=1):
        v = read_stl(os.path.join(MESH, lk + ".stl")).reshape(-1, 3)*1000.0
        return np.unique(np.round(v, 2), axis=0)[::st]

    tg = ["link3", "link4", "link5"]
    V = {t: load(t) for t in tg}
    Pm = {"torch_mount": load("torch_mount", sub)}
    out, worst = [], (1e9, None, None)
    for j6 in range(-120, 121, step):
        d = {t: 1e9 for t in tg}
        for j7 in range(-180, 180, jstep):
            F = fk([0, 0, 0, 0, 0, math.radians(j6), math.radians(j7)])
            A = np.vstack([v @ F[k][0].T + F[k][1] for k, v in Pm.items()])
            for t in tg:
                q = cKDTree(V[t] @ F[t][0].T + F[t][1]).query(A, k=1)[0].min()
                if q < d[t]:
                    d[t] = float(q)
                if q < worst[0]:
                    worst = (float(q), t, (j6, j7))
        out.append((j6, d))
    return out, worst


if __name__ == "__main__":
    rc = main()
    if "--sweep" in sys.argv:
        rows, (d, t, at) = interference()
        print("── 간섭 스윕 (페이로드 ↔ 팔) ──")
        print("  J6      ↔상완   ↔전완  ↔손목주철")
        for j6, dd in rows:
            print(f"  {j6:+5d}° {dd['link3']:8.1f} {dd['link4']:7.1f} {dd['link5']:8.1f}")
        for lim in (25, 20, 15):
            g = [j for j, dd in rows if min(dd.values()) >= lim]
            print(f"  여유 {lim} mm 이상 J6: {min(g):+d}° ~ {max(g):+d}°" if g
                  else f"  {lim} mm 확보 구간 없음")
        print(f"  최소 {d:.1f} mm ↔ {t} @ J6 {at[0]}° J7 {at[1]}°")
    sys.exit(rc)
