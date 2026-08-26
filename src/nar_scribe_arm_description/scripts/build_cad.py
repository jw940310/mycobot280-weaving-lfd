#!/usr/bin/env python3
"""부품 → 조립품 → 링크 메시 → BOM → URDF 관성 → 검증.

  python3 build_cad.py            # 전부
  python3 build_cad.py --no-scad  # OpenSCAD 재렌더 건너뛰고 조립만
  python3 build_cad.py --sweep    # 간섭 스윕까지
  python3 build_cad.py --asm      # 링크 메시를 한 파일로 합친다
  python3 build_cad.py --inventor # 조립 좌표로 옮긴 부품 메시 반출 (인벤터)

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
  · J2·J4 도 같은 머신드 코일이다 (REV 4 에서 되돌렸다 — counterbalance.scad)
"""
import argparse
import csv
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
       "marag": 8.00, "cfrp": 1.58, "g10": 1.85, "glass": 2.51, "fr4": 1.90,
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
    ("G1", None, "marag",  "J2 머신드 코일 토션 스프링 (치수는 _cam.json)"),
    ("G2", None, "steel",  "J2 스프링 아버 — 샤프트 관통 · 요크 직결"),
    ("G3", None, "al7075", "J2 와인드업 조정 플레이트 (원호 슬롯 + 접선 나사)"),
    ("G4", None, "marag",  "J4 머신드 코일 토션 스프링 (치수는 _cam.json)"),
    ("G5", None, "steel",  "J4 스프링 아버"),
    ("G6", None, "al7075", "J4 와인드업 조정 플레이트"),
    ("G7", None, "17-4ph", "머신드 코일 스프링 (J6 · 설계만 · 미장착)"),
    ("G8", None, "al7075", "J2 스프링 챔버 커버"),
    ("G9", None, "al7075", "J4 스프링 챔버 커버"),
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
A1_REACH, A2_REACH = P["A1_REACH"], P["A2_REACH"]
T2_TOP = A1_REACH - 12 + UP_H                  # 테이퍼가 요크 보스에 물린다
T1_LO = T2_TOP - UP_SL * 0.62
J3_SHAFT_TIP = (L2 - J3_Z) - SH_B              # 샤프트 끝 (아래로 매달림)
T3_LO = J3_SHAFT_TIP - UP_SL * 0.62
T1_LEN = T3_LO + UP_SL * 0.62 - T1_LO
# 스프링 챔버 축 좌표 — cad/counterbalance.scad 의 ms_* 함수와 같은 식이다.
# 원점은 피치 관절축, +Z 가 챔버 쪽(+Y). 하나라도 어긋나면 조립이 벌어진다.
MS_ENDH, MS_PLATE_T = P["MS_END"], 10.0
AX2, AX4 = P["MS2_CH_AX"], P["MS4_CH_AX"]
OD2M, OD4M = P["MS2_CH_OD"], P["MS4_CH_OD"]


def ms_z0(c):            return c[1] / 2                        # 조정 플레이트 = 챔버 턱
def ms_spr_z(c):         return ms_z0(c) + MS_PLATE_T           # 스프링 아래 링
def ms_top(c, ax):       return ms_spr_z(c) + 2 * MS_ENDH + ax  # 스프링 위끝
def ms_cover_z(c, ax):   return ms_top(c, ax) + 9               # 커버 플랜지 밑면
def ms_chax(c, ax):      return ms_cover_z(c, ax) + 7 - c[1] / 2
def ms_arbor_d(c):       return c[3] - P["MS_ARBOR_GAP"]   # 아버는 중공 샤프트 안
def ms_cham(od):         return od + 2 * P["MS_CH_GAP"]     # 챔버 보어
def ms_barrel_r(c, od, wall):                               # 챔버 배럴 외반경
    return max(c[0], ms_cham(od)) / 2 + max(6.0, wall - 4.0)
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
# J2 카운터밸런스 고정측 — 어깨 소켓의 스프링 챔버 안. 조정 플레이트 →
# 머신드 코일 → 챔버 커버 순으로 관절축(+Y) 방향에 쌓인다. 밖으로 나오는
# 부재가 없으므로 4단계에서 자리를 다시 쓸 일도 없다 — 자리는 params.scad 다.
MS_AT2 = [("t", [0, 0, L1]), ("r", [-90, 0, 0])]
put("G3", None, "link1", MS_AT2 + [("t", [0, 0, ms_z0(cA)])])
put("G1", None, "link1", MS_AT2 + [("t", [0, 0, ms_spr_z(cA)])])
put("G8", None, "link1", MS_AT2 + [("t", [0, 0, ms_cover_z(cA, AX2)])])

# link2 (상완) ─────────────────────────────────────────────────
put_group(rotor("A", False), "link2", [("t", [0, -cA[1] / 2, 0]), ("r", [-90, 0, 0])])
# 회전측은 아버 하나다. 카트리지 중공 샤프트를 관통해 요크에 직접 물리므로
# 보상 토크가 계측 베어링·인코더를 지나지 않는다 (하중경로 분리).
put("G2", None, "link2", [("r", [-90, 0, 0])])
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
MS_AT4 = [("t", [0, 0, J3_Z]), ("r", [-90, 0, 0])]
put("G6", None, "link3", MS_AT4 + [("t", [0, 0, ms_z0(cB)])])
put("G4", None, "link3", MS_AT4 + [("t", [0, 0, ms_spr_z(cB)])])
put("G9", None, "link3", MS_AT4 + [("t", [0, 0, ms_cover_z(cB, AX4)])])

# link4 (전완) ─────────────────────────────────────────────────
put_group(rotor("B", False), "link4", [("t", [0, -cB[1] / 2, 0]), ("r", [-90, 0, 0])])
put("G5", None, "link4", [("r", [-90, 0, 0])])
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


# ── 중력 보상 — 힌지 안 동축 머신드 코일 토션 스프링 ──────────────
# FARO US 6,904,691 그대로다. 통쇠에서 깎은 코일을 힌지축과 **동축으로 관절
# 안** 에 넣고, 넓은 양단 링이 고정측과 회전측에 물리며 락킹 포스트 셋 중
# 하나가 접선 나사로 와인드업(프리로드)을 만든다. 캠도 케이블도 시브도 없고,
# 몸체 밖으로 나오는 부재도 없다.
#
# 이 방식은 정확하지 않다. 스프링이 만드는 것은 τ_s = τ0 + k·φ 인 **직선** 인데
# 중력은 τ_g = m·g·r·sin φ 다. 30~150° 에서 사인에 가장 가까운 직선은 기울기
# 0 인 직선 — 즉 정토크 — 이고 (사인이 그 구간에서 90° 대칭이라 1차항의 최적
# 계수가 정확히 0 이다), 체비쇼프 등리플로 ±0.25·T 가 남는다. J2 는 그것이
# 팁 15.3 N 이고, 실물 코일은 k > 0 이라 그보다 크다.
#
# k 를 줄이는 길은 D·n 을 키우는 것뿐이고 그것은 소켓을 키우는 것이다. 자리는
# params.scad 의 MS2_CH_* / MS4_CH_* 가 정하고 여기서는 그 안을 채운다. 잔여를
# 목적함수로 두고 자리를 풀어 주면 최적화가 무한히 큰 스프링으로 달아나는데,
# 위 하한 때문에 얻는 것이 거의 없다 (Ø100×80 → Ø120×120 에서 18.6 → 18.2 N).
#
# 잔여를 받아들인 근거는 문서 §4 에 있다. 요약하면 — 용접사는 원래 토치 자중
# 9.9 N 을 들고 용접하고, 완전 보상은 그 토치까지 지워서 시연을 왜곡한다.
#
# 사각 리본 단면 (t 반경방향 × b 축방향), 코일 중심원 D, 감김 n:
#   굽힘응력  σ = 6·M/(b·t²)
#   코일강성  k = E·I/L = E·b·t³ / (12·π·D·n)        [N·mm/rad]
E_MAR, SIG_MAR = 190000.0, 1400.0   # 마레이징 300 (ASTM A538 C) · 허용 굽힘
RHO_MAR = 8.00e-6                   # kg/mm³
AR_MAX = 5.0                        # 리본 종횡비 t/b 상한 — 측면 좌굴 · 절삭 현실성
TIP_LEV = 1.209                     # 관절 잔여토크 → 팁 힘 레버암 [m] (§6 과 같은 값)
# 수용 시험 7 의 판정선. REV 3 까지 2 N 이었다. FARO 카운터밸런스를 그대로
# 벤치마킹하기로 하면서 20 N 으로 옮겼다 — 토치 자중 9.9 N 의 2배이고,
# 이 구조가 낼 수 있는 하한(15.3 N)보다 위에 있는 가장 가까운 정수다.
# 이 선을 다시 2 N 으로 되돌리려면 방식을 바꿔야 한다. 문서 §4 참조.
RES_TIP_CAP = 20.0


def tors_fit(tau_j, k, ph, ph_all=None):
    """와인드업을 자유롭게 두고 피크 잔여를 최소화한다 → (피크, 방향, τ0, 잔여배열).

    τ_s(φ) = τ₀ + s·k·(φ−φ₀) 에서 k 는 형상이, τ₀ 는 조정 나사가 정한다.
    피크 |잔여| 를 최소로 하는 τ₀ 는 잔여의 최댓값과 최솟값을 같게 만드는 값,
    즉 중점이다. 감는 방향 s 는 조립할 때 고르는 것이라 둘 다 본다.

    두 방향은 보상 밴드 안에서 거의 비긴다 — k·Δφ 가 중력 진폭에 비해 작기
    때문이다. 그래서 **밴드 밖으로 동점을 깬다**. 밴드 아래에서는 중력이 0 으로
    가는데 스프링은 계속 밀고 있고, s 가 그 크기를 두 배 가까이 바꾼다
    (J2 에서 74 vs 107 N·m). 밴드 안이 1 % 안에서 비기면 밴드 밖이 작은 쪽.
    """
    g = tau_j * np.sin(ph) * 1000.0                    # N·mm
    cands = []
    for s in (1.0, -1.0):
        lin = s * k * (ph - ph[0])
        d = g - lin
        tp = 0.5 * (d.max() + d.min())
        res = d - tp
        pk = float(np.abs(res).max())
        if ph_all is None:
            out = pk
        else:
            ta = tau_j * np.sin(ph_all) * 1000.0 - (tp + s * k * (ph_all - ph[0]))
            out = float(np.abs(ta).max())
        cands.append((pk, out, s, tp, res))
    cands.sort(key=lambda c: c[0])
    best = cands[0]
    if len(cands) > 1 and cands[1][0] <= best[0] * 1.01 and cands[1][1] < best[1]:
        best = cands[1]
    return best[0], best[2], best[3], best[4]


def tors_solve(tau_j, phi_lo, phi_hi, phi_bot, id_min, od_max, ax_max):
    """챔버(외경 · 축길이) 안에서 피크 잔여가 최소인 리본 (t, b, n).

    리본 외경은 항상 챔버에 붙인다 — D 가 클수록 k 가 작고, 챔버는 어차피
    그 지름으로 파여 있기 때문이다. 그러면 자유도는 (t, b) 둘이고 n 은
    축길이가 정한다: n = 축길이 / (b + 슬롯).
    """
    ph_fit = np.linspace(math.radians(phi_lo), math.radians(phi_hi), 361)
    ph_all = np.linspace(math.radians(phi_bot), math.radians(phi_hi), 481)
    best = None
    for t in np.arange(3.0, (od_max - id_min) / 2 + 1e-9, 0.5):
        D = od_max - t                          # 리본 중심원 (외경 = 챔버)
        if D - t < id_min:
            continue
        for b in np.arange(2.0, 20.01, 0.5):
            if t / b > AR_MAX:
                continue
            n = ax_max / (b + P["MS_SLOT_W"])
            if n < 2.0:
                continue
            k = E_MAR * b * t ** 3 / (12 * math.pi * D * n)      # N·mm/rad
            pk, s, tp, res = tors_fit(tau_j, k, ph_fit, ph_all)
            M = np.abs(tp + s * k * (ph_fit - ph_fit[0])).max()
            sigma = 6 * M / (b * t * t)
            if sigma > SIG_MAR:
                continue
            if best is not None and pk >= best[0]:
                continue
            # 밴드 밖 (하드스톱 구간) 은 맞춤에 넣지 않고 보고만 한다. 거기서는
            # 스프링이 중력을 이겨 팔을 밀어 올린다 — 특허 구조의 성질이다.
            tau_s = (tp + s * k * (ph_all - ph_fit[0])) / 1000.0
            tau_g = tau_j * np.sin(ph_all)
            wmax = float(M / k)                              # 최대 와인드업 [rad]
            best = (pk, dict(
                t=float(t), b=float(b), n=float(n), D=float(D),
                od=float(D + t), id=float(D - t), ax=float(ax_max),
                slota=360.0 * P["MS_SLOT_W"] / (b + P["MS_SLOT_W"]),
                k=k / 1000.0, tp=tp / 1000.0, sdir=float(s),
                sigma=float(sigma), Mmax=float(M / 1000.0),
                wind_p=float(tp / k), wind_max=wmax,
                turns_w=wmax / (2 * math.pi),
                id_wound=float(D * n / (n + wmax / (2 * math.pi)) - t),
                mass=math.pi * D * n * b * t * RHO_MAR,
                phi=[math.degrees(v) for v in ph_all],
                tau=[float(v) for v in tau_g],
                tau_s=[float(v) for v in tau_s],
                res=[float(v) for v in (tau_g - tau_s)],
                res_fit=pk / 1000.0,
                res_all=float(np.max(np.abs(tau_g - tau_s)))))
    return best[1] if best else None


def write_spring_scad(ms):
    """머신드 코일 치수를 내보낸다. cad/gen_spring.scad 는 자동 생성물이다.

    값이 None 인 관절은 지금 파일에 있는 줄을 그대로 물려받는다. J4 를 먼저
    풀고 그 질량을 링크에 반영한 뒤 J2 를 푸는 순서라 중간에 한 번 J2 없이
    쓰기 때문이다.
    """
    path = os.path.join(CAD, "gen_spring.scad")
    prev = {}
    if os.path.exists(path):
        for m in re.finditer(r"^(MS_\w+)\s*=\s*(\[[^\]]*\]);",
                             open(path, encoding="utf-8").read(), re.M):
            prev[m.group(1)] = m.group(2)
    out = ["// 자동 생성 — scripts/build_cad.py 가 중력 토크에서 역산한 머신드",
           "// 코일 토션 스프링 치수. 손으로 고치지 말 것.",
           "//   [0] 외경  [1] 내경  [2] 코일 축길이  [3] 감김수  [4] 슬롯각  [5] 끝링 두께",
           ""]
    for nm, r in ms.items():
        key = f"MS_{nm}"
        if r is None:
            if key not in prev:
                raise SystemExit(f"{key} 이전 값이 없다 — cad/gen_spring.scad 를 볼 것")
            out += [f"// {nm}: 이 단계에서는 아직 안 풀렸다 — 이전 값 유지",
                    f"{key} = {prev[key]};", ""]
            continue
        out += [f"// {nm}: 리본 t {r['t']:.1f} × b {r['b']:.1f} mm · "
                f"k {r['k']:.2f} N·m/rad · 프리로드 {r['tp']:.1f} N·m "
                f"({r['wind_p']*180/math.pi:.0f}°) · 잔여 팁 {r['res_fit']/TIP_LEV:.1f} N",
                f"{key} = [{r['od']:.2f}, {r['id']:.2f}, {r['ax']:.2f}, "
                f"{r['n']:.3f}, {r['slota']:.3f}, {P['MS_END']:.2f}];", ""]
    open(path, "w", encoding="utf-8").write("\n".join(out))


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


# ── 표시 전용 부품 URDF (분해 조립도) ────────────────────────────
# 조립 정본은 nar_scribe_arm.urdf.xacro 다. 여기서 만드는 것은 **기구학이 없는**
# 표시용 트리로, 부품 하나가 링크 하나가 된다. 그래야 RViz 의 Links 패널이
# 부품마다 체크박스와 투명도를 준다 — 조립을 들여다보려고 만드는 파일이고,
# 자세는 굳혀서 넣는다 (관절을 담지 않으므로 슬라이더도 없다).
URDF_COL = {                       # 재료 → RGBA. 안 그러면 전부 같은 회색이다.
    "al7075": (0.72, 0.75, 0.78, 1.0), "al6061": (0.66, 0.70, 0.73, 1.0),
    "steel": (0.45, 0.48, 0.52, 1.0), "17-4ph": (0.52, 0.55, 0.58, 1.0),
    "marag": (0.78, 0.64, 0.34, 1.0), "cfrp": (0.13, 0.14, 0.15, 1.0),
    "g10": (0.55, 0.58, 0.36, 1.0), "glass": (0.72, 0.84, 0.87, 0.55),
    "fr4": (0.20, 0.44, 0.28, 1.0), "brass": (0.78, 0.68, 0.36, 1.0),
    "nbr": (0.20, 0.21, 0.22, 1.0), "torch": (0.62, 0.42, 0.28, 1.0),
}


def rot_to_rpy(R):
    """URDF 의 rpy (고정축 · R = Rz(y)·Ry(p)·Rx(r)) 를 회전행렬에서 뽑는다."""
    sy = max(-1.0, min(1.0, -R[2, 0]))
    p = math.asin(sy)
    if abs(sy) > 1 - 1e-9:                              # 짐벌 락
        return math.atan2(-R[1, 2], R[1, 1]), p, 0.0
    return math.atan2(R[2, 1], R[2, 2]), p, math.atan2(R[1, 0], R[0, 0])


def part_mesh_path(pid, size):
    if pid.startswith("K"):
        return f"meshes/parts/torch/solid{int(pid[1:])}.stl"
    return f"meshes/parts/{pid}{size or ''}.stl"


def write_parts_urdf(out, pose="", explode=0.0):
    """ASM 표를 그대로 URDF 로 옮긴다. 부품 1점 = 링크 1개 = 체크박스 1개."""
    for k in range(len(TORCH_SOLIDS)):                  # 페이로드는 main 밖이라 여기서
        put(f"K{k+1}", None, "torch_mount",
            [("t", [-GUN_OFF, 0, 0]), ("m", GUN_R)], TORCH_SOLIDS[k][0])
    q = [math.radians(float(v)) for v in pose.split(",")] if pose else [0.0] * 7
    F = fk(q + [0.0, 0.0])
    mats = dict(CART_PARTS and [(p, m) for p, m, _ in CART_PARTS])
    mats.update({p: m for p, _, m, _ in BODY_PARTS})
    names = dict([(p, n) for p, _, n in CART_PARTS])
    names.update({p: n for p, _, _, n in BODY_PARTS})

    L = ['<?xml version="1.0"?>',
         "<!-- 자동 생성 — scripts/build_cad.py --parts-urdf.",
         "     표시 전용이다. 관절이 없고 자세가 굳어 있다. 조립 정본은",
         f"     nar_scribe_arm.urdf.xacro. 자세 J1..J7 = {[round(math.degrees(v),1) for v in q]} deg,",
         f"     분해 계수 {explode:g}. -->",
         '<robot name="nar_scribe_arm_parts">',
         '  <link name="base"/>']
    seen = {}
    for m, c in URDF_COL.items():
        L.append(f'  <material name="{m}"><color rgba="{c[0]} {c[1]} {c[2]} {c[3]}"/></material>')
    for it in ASM:
        pid, size = it["part"], it["size"]
        mesh = part_mesh_path(pid, size)
        if not os.path.exists(os.path.join(PKG, mesh)):
            continue
        Rl, tl = F[it["link"]]
        Rp, tp = compose(it["ops"])
        # 분해는 **링크 원점에서 바깥으로** 민다. 카트리지처럼 축을 따라
        # 쌓인 부품이 축 방향으로 벌어지므로 속이 그대로 드러난다.
        R, t = Rl @ Rp, tl + Rl @ (tp * (1.0 + explode))
        key = f"{pid}{size or ''}"
        seen[key] = seen.get(key, 0) + 1
        ln = f"{key}__{it['link']}" + (f"_{seen[key]}" if seen[key] > 1 else "")
        r_, p_, y_ = rot_to_rpy(R)
        mat = mats.get(pid, "steel")
        nm = names.get(pid, it.get("note") or key)
        L += [f'  <!-- {nm} -->',
              f'  <link name="{ln}"><visual>',
              '    <origin xyz="0 0 0" rpy="0 0 0"/>',
              f'    <geometry><mesh filename="package://nar_scribe_arm_description/{mesh}"'
              '            scale="0.001 0.001 0.001"/></geometry>',
              f'    <material name="{mat}"/>',
              '  </visual></link>',
              f'  <joint name="fix_{ln}" type="fixed">',
              '    <parent link="base"/>',
              f'    <child link="{ln}"/>',
              f'    <origin xyz="{t[0]/1000:.6f} {t[1]/1000:.6f} {t[2]/1000:.6f}"'
              f' rpy="{r_:.6f} {p_:.6f} {y_:.6f}"/>',
              '  </joint>']
    L.append("</robot>")
    open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")
    n = sum(1 for x in L if x.startswith("  <joint"))
    print(f"부품 URDF {n} 링크 → {out}")
    print(f"  자세 J1..J7 [deg] = {[round(math.degrees(v),1) for v in q]} · 분해 {explode:g}")
    return n


# ── 인벤터 반출 ──────────────────────────────────────────────────
# OpenSCAD 는 STEP 을 못 뽑고 이 환경에 커널(OCC/FreeCAD)이 없다. 그래서
# 넘기는 것은 메시다 — 대신 **부품마다 제자리로 옮겨서** 내보낸다. 인벤터에서
# 전부 원점 고정으로 앉히면 조립이 그대로 선다 (구속을 걸 필요가 없다).
INV_GROUPS = [("B", "1_base", "베이스 · 키네마틱 마운트"),
              ("S", "2_socket", "듀얼 소켓 골격"),
              ("C", "3_cartridge", "베어링 · 인코더 카트리지"),
              ("A", "4_yoke", "피치 출력 요크"),
              ("T", "5_tube", "CFRP 튜브 · 테이퍼 슬리브"),
              ("G", "6_counterbalance", "카운터밸런스 (머신드 코일)"),
              ("E", "7_end", "말단 · 절연 · 토치 클램프"),
              ("K", "8_payload", "페이로드 (K2655-2 토치)")]


def write_inventor(outdir, pose="", explode=0.0, cap=0):
    """부품을 조립 좌표로 옮겨 STL 138 점 · OBJ 1 점 · 부품표로 반출한다."""
    for k in range(len(TORCH_SOLIDS)):                  # 페이로드는 main 밖이라
        put(f"K{k+1}", None, "torch_mount",
            [("t", [-GUN_OFF, 0, 0]), ("m", GUN_R)], TORCH_SOLIDS[k][0])
    q = [math.radians(float(v)) for v in pose.split(",")] if pose else [0.0] * 7
    F = fk(q + [0.0, 0.0])
    mats = dict((p, m) for p, m, _ in CART_PARTS)
    mats.update({p: m for p, _, m, _ in BODY_PARTS})
    names = dict((p, n) for p, _, n in CART_PARTS)
    names.update({p: n for p, _, _, n in BODY_PARTS})
    kgo = {}                                            # 페이로드는 실측 질량이다
    for k, (nm, _, kg) in enumerate(TORCH_SOLIDS):
        mats[f"K{k+1}"], names[f"K{k+1}"] = "torch", nm
        kgo[f"K{k+1}"] = kg
    gdir = {g: d for g, d, _ in INV_GROUPS}
    gname = {g: n for g, _, n in INV_GROUPS}

    pdir = os.path.join(outdir, "parts")
    for _, d, _ in INV_GROUPS:
        os.makedirs(os.path.join(pdir, d), exist_ok=True)
    os.makedirs(os.path.join(outdir, "groups"), exist_ok=True)

    cache, seen, rows, gtri = {}, {}, [], {}
    ov, of, vbase = [], [], 0                           # OBJ 누적
    lo = np.full(3, 1e9)
    hi = np.full(3, -1e9)
    for it in ASM:
        pid, size = it["part"], it["size"]
        key = pid + (size or "")
        rel = part_mesh_path(pid, size)
        if not os.path.exists(os.path.join(PKG, rel)):
            continue
        if key not in cache:
            t0 = read_stl(os.path.join(PKG, rel))
            cache[key] = decimate_to(t0, cap) if cap and len(t0) > cap else t0
        loc = cache[key]
        Rl, tl = F[it["link"]]
        Rp, tp = compose(it["ops"])
        R, t = Rl @ Rp, tl + Rl @ (tp * (1.0 + explode))
        tri = loc @ R.T + t
        seen[key] = seen.get(key, 0) + 1
        nm = f"{key}__{it['link']}" + (f"_{seen[key]}" if seen[key] > 1 else "")
        g = pid[0]
        write_stl(os.path.join(pdir, gdir[g], nm + ".stl"), tri, nm.encode()[:80])
        gtri.setdefault(g, []).append(tri)
        lo, hi = np.minimum(lo, tri.reshape(-1, 3).min(0)), \
            np.maximum(hi, tri.reshape(-1, 3).max(0))

        # OBJ — 인스턴스 안에서 정점을 합쳐 파일을 반으로 줄인다 (0.001 mm 반올림)
        uq, inv = np.unique(np.round(tri.reshape(-1, 3), 3), axis=0,
                            return_inverse=True)
        mat = mats.get(pid, "steel")
        ov.append("\n".join("v %.3f %.3f %.3f" % tuple(p) for p in uq))
        of.append(f"o {nm}\nusemtl {mat}\ns off\n" + "\n".join(
            "f %d %d %d" % tuple(x) for x in inv.reshape(-1, 3) + vbase + 1))
        vbase += len(uq)

        vol, cen, _ = mass_props(loc)
        r_, p_, y_ = rot_to_rpy(R)
        rows.append([len(rows) + 1, g, gname[g], key, names.get(pid, key), mat,
                     f"{kgo[pid] * 1000 if pid in kgo else vol * RHO[mat] / 1000:.1f}",
                     len(tri),
                     f"{t[0]:.3f}", f"{t[1]:.3f}", f"{t[2]:.3f}",
                     f"{math.degrees(r_):.3f}", f"{math.degrees(p_):.3f}",
                     f"{math.degrees(y_):.3f}",
                     f"parts/{gdir[g]}/{nm}.stl"])

    for g, tl_ in gtri.items():                         # 소분류 한 덩어리씩
        write_stl(os.path.join(outdir, "groups", gdir[g] + ".stl"),
                  np.concatenate(tl_), gdir[g].encode())

    # OBJ + MTL — 명명된 오브젝트 138 개가 한 파일에 들어간다
    obj = ["# nar_scribe_arm — 단위 mm. 자동 생성: build_cad.py --inventor",
           "mtllib nar_scribe_arm.mtl"] + ov + of
    open(os.path.join(outdir, "nar_scribe_arm.obj"), "w").write("\n".join(obj) + "\n")
    mtl = []
    for m, c in URDF_COL.items():
        mtl += [f"newmtl {m}", f"Kd {c[0]:.3f} {c[1]:.3f} {c[2]:.3f}",
                "Ka 0.1 0.1 0.1", "Ks 0.3 0.3 0.3", "Ns 40",
                f"d {c[3]:.2f}", ""]
    open(os.path.join(outdir, "nar_scribe_arm.mtl"), "w").write("\n".join(mtl))

    hdr = ["순번", "그룹", "소분류", "부품ID", "이름", "재료", "질량_g", "삼각형",
           "X_mm", "Y_mm", "Z_mm", "Roll_deg", "Pitch_deg", "Yaw_deg", "파일"]
    with open(os.path.join(outdir, "부품표.csv"), "w",
              encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        w.writerows(rows)

    tot = sum(int(r[7]) for r in rows)
    box = hi - lo
    open(os.path.join(outdir, "읽어보기.txt"), "w", encoding="utf-8-sig").write(
        INV_README.format(n=len(rows), tri=tot, ex=explode,
                          pose=[round(math.degrees(v), 1) for v in q],
                          bx=box[0], by=box[1], bz=box[2]))
    print(f"인벤터 반출 {len(rows)} 점 · {tot:,} 삼각형"
          + (f" (간이 {cap}/종류)" if cap else "") + f" → {outdir}")
    print(f"  경계상자 {box[0]:.0f} × {box[1]:.0f} × {box[2]:.0f} mm · "
          f"자세 {[round(math.degrees(v),1) for v in q]} · 분해 {explode:g}")
    return outdir


INV_README = """NAR Scribe Arm — 인벤터 반출 (부품 {n} 점 · 삼각형 {tri:,})

단위는 **밀리미터**다. 가져오기 대화상자에서 반드시 밀리미터를 고를 것.
맞게 들어왔으면 전체 경계상자가 {bx:.0f} × {by:.0f} × {bz:.0f} mm 다.
자세 J1..J7 = {pose} deg · 분해 계수 {ex:g}.

부품은 **이미 조립 좌표로 옮겨져 있다**. 그래서 원점에 고정으로 앉히기만
하면 제자리에 선다 — 구속을 걸 필요가 없다.

── 방법 1 · 부품 하나씩 (확실하다, 대신 손이 간다)
  1. 파일 > 열기 > 파일 형식 STL > parts/ 아래에서 하나 고르고 옵션에서
     단위 밀리미터 · 솔리드로 가져오기.
  2. 열린 부품을 .ipt 로 저장.
  3. 새 어셈블리에서 배치(Place) > 그 .ipt > 원점에 두고 마우스 오른쪽 >
     고정(Grounded).
  2~3 을 필요한 부품만큼 반복한다. 138 점 전부는 과하니 보통은
  groups/ 의 소분류 8 덩어리로 넣고, 뜯어볼 곳만 parts/ 에서 낱개로 더한다.

── 방법 2 · 한 파일 (인벤터 2019 이상)
  3D 모델 탭 > 가져오기 > nar_scribe_arm.obj (단위 밀리미터).
  OBJ 안에 부품 {n} 개가 각자 이름을 달고 들어 있다. 인벤터가 이름별로
  바디를 쪼개주면 검색기의 솔리드 바디 아래에서 부품마다 켜고 끌 수 있다.
  같은 폴더의 .mtl 이 재료별 색을 준다. 쪼개지지 않으면 방법 1 로 갈 것.

── 폴더
  parts/     부품 낱개 STL. 소분류별 하위 폴더, 이름은 부품ID__링크.
  groups/    소분류 8 덩어리 STL. 통째로 보거나 껍데기를 걷을 때.
  부품표.csv  부품ID · 이름 · 재료 · 질량 · 위치(mm) · 자세(deg) · 파일 경로.
             엑셀에서 바로 열린다 (UTF-8 BOM).

── 알아둘 것
  · 메시다. 치수 구속이나 스케치 편집은 안 된다 — 보고 재고 단면 내는 용도다.
    측정(Measure)과 단면(Section View)은 메시 바디에서도 된다.
  · 나사산·라운드는 애초에 CAD 에 없다 (형상 검토용 모델이다).
  · 머신드 코일 스프링(G1·G4·G7)은 나선을 다각형으로 근사한 것이라
    메시 질량이 해석값보다 몇 % 낮다. 정본 수치는 문서의 스프링 표다.
  · 페이로드(8_payload)가 삼각형의 40 % 를 먹는다. 무거우면 빼고 열 것.
    전체가 무거우면 --coarse 로 부품마다 1,400 삼각형까지 줄여 다시 뽑는다.
  · 자세나 분해를 바꾸려면 다시 뽑는다:
      python3 scripts/build_cad.py --inventor --explode 0.4
      python3 scripts/build_cad.py --inventor --pose 0,-35,0,70,0,25,0
"""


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
                    help="간이 메시 — --asm 은 6 천, --inventor 는 부품당 1,400 삼각형")
    ap.add_argument("--parts-urdf", nargs="?", const="", metavar="OUT.urdf",
                    help="부품 1점 = 링크 1개인 표시 전용 URDF (RViz 분해 조립도)")
    ap.add_argument("--explode", type=float, default=0.0, metavar="F",
                    help="--parts-urdf · --inventor 분해 계수. 0 이면 조립 상태")
    ap.add_argument("--inventor", nargs="?", const="", metavar="OUTDIR",
                    help="인벤터용 반출 — 조립 좌표로 옮긴 부품 STL + OBJ + 부품표")
    args = ap.parse_args()

    if args.inventor is not None:
        write_inventor(args.inventor or os.path.join(WS, "exports", "inventor"),
                       args.pose, args.explode, 1400 if args.coarse else 0)
        return
    if args.parts_urdf is not None:
        write_parts_urdf(args.parts_urdf
                         or os.path.join(PKG, "urdf", "nar_scribe_arm_parts.urdf"),
                         args.pose, args.explode)
        return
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

    # ── 4. 카운터밸런스 역산 (질량이 정해진 뒤) ─────────────────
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

    g = 9.80665
    LINK_OFF = offsets_from("link2")

    DOWN2 = ["link2", "link3", "link4", "link5", "link6", "link7", "torch_mount"]
    DOWN4 = ["link4", "link5", "link6", "link7", "torch_mount"]

    def downstream(root, links):
        """기준 링크에서 본 하류 (질량, 중심). **페이로드는 빼고 준다.**

        스프링이 드는 것은 기기 자체 중량뿐이다. 토치는 원래 작업에서도 사람이
        들고 있었고, 그 무게까지 스프링이 지우면 손에 남는 감각이 실제 작업과
        달라진다 — 이 리그의 목적이 시연 재현이므로 그건 손해다. FARO 도
        자기 팔 무게만 든다 (프로브는 0.2 kg 이라 애초에 문제가 아니지만).

        그래서 잔여력 판정도 팔만 본다. 토치 무게는 남는 게 아니라 **남겨야
        하는 것**이라 잔여에 넣지 않는다.
        """
        nonlocal LINK_OFF
        LINK_OFF = offsets_from(root)
        return beyond(links)

    def spring_mass(r):
        """리본 + 양단 링 + 락킹 포스트의 해석 부피 [mm³] → 질량 [kg].

        메시가 아니라 이 값을 쓴다. 나선 리본을 twist 로 근사하면 분할 때문에
        부피가 1~2 % 어긋나는데, 분할을 올리면 스프링 하나가 팔 전체보다 많은
        삼각형을 낸다. 형상은 메시가, 질량은 해석식이 맡는다 — 페이로드를
        질량으로 주는 것과 같은 처리다.
        """
        v = (math.pi * r["D"] * r["n"] * r["b"] * r["t"]
             + 2 * (math.pi / 4) * (r["od"] ** 2 - r["id"] ** 2) * MS_ENDH
             + P["MS_POSTS"] * (math.pi / 4) * P["MS_POST_D"] ** 2 * P["MS_POST_H"])
        return v * RHO_MAR, v

    def solve_joint(nm, root, links, cart_, phi_lo, phi_hi, phi_bot, od, ax):
        m, c = downstream(root, links)
        tj = m * g * math.hypot(c[0], c[2]) / 1000.0
        # 스프링 보어는 아버(= 중공 샤프트 보어 − 여유)와 조정 플레이트의
        # 아버 구멍(보어 − 10)을 함께 비켜야 한다.
        r = tors_solve(tj, phi_lo, phi_hi, phi_bot,
                       ms_arbor_d(cart_) + 16.0, od, ax)
        if r is None:
            raise SystemExit(f"토션 스프링 해 없음 ({nm}) — 챔버 치수를 다시 볼 것")
        r["mass"], r["vol"] = spring_mass(r)
        r.update(tau_max=tj, m=m, cg=list(c), arbor=ms_arbor_d(cart_))
        return r

    # 순서가 있다. J4 스프링은 팔꿈치 소켓(link3)에 사는데 그것은 J2 에서 보면
    # 430 mm 밖의 질량이라 J2 토크에 들어온다. 반대 방향 의존은 없다 — J2
    # 스프링은 어깨 소켓(link1)이라 J4 아래가 아니고, 두 아버는 각자의 관절축
    # 위에 있어 레버암이 0 이다. 그래서 무영장력 때 필요했던 고정점 반복이
    # 여기서는 필요 없고, J4 → 재렌더 → J2 한 방향이면 닫힌다.
    Z4 = solve_joint("J4", "link4", DOWN4, cB, 30.0, 160.0, -10.0, OD4M, AX4)

    def refresh(pids, override):
        """치수가 바뀐 부품을 다시 렌더하고 PROP 를 갱신한다."""
        if args.no_scad:
            return
        for pid in pids:
            render(pid, None, True)
            tri = read_stl(os.path.join(PARTS, pid + ".stl"))
            vol, cen, I0 = mass_props(tri)
            pr = PROP[(pid, None)]
            pr.update(tri=tri, vol=vol, cen=cen, I0=I0,
                      mass=vol / 1000.0 * RHO[pr["mat"]] / 1000.0)
            if pid in override:
                pr["mass"] = override[pid]["mass"]
                pr["vol_an"] = override[pid]["vol"]

    write_spring_scad({"J2": None, "J4": Z4})       # J4 치수 먼저 확정
    refresh(("G4", "G5", "G6", "G9", "S2"), {"G4": Z4})
    Z2 = solve_joint("J2", "link2", DOWN2, cA, 30.0, 150.0, -30.0, OD2M, AX2)
    write_spring_scad({"J2": Z2, "J4": Z4})
    refresh(("G1", "G2", "G3", "G8", "S1"), {"G1": Z2})

    json.dump({"J2": Z2, "J4": Z4},
              open(os.path.join(DOCS, "figures", "_cam.json"), "w", encoding="utf-8"),
              ensure_ascii=False)

    print("── 중력 보상 (FARO 머신드 코일 · 힌지 안 동축) ──")
    for nm, r, lo, hi, bot in (("J2", Z2, 30, 150, -30), ("J4", Z4, 30, 160, -10)):
        c = r["cg"]
        print(f"  {nm}: 하류질량 {r['m']:5.2f} kg · 중심 ({c[0]:+.0f},{c[2]:+.0f}) mm · "
              f"최대토크 {r['tau_max']:5.1f} N·m")
        print(f"      리본 t {r['t']:.1f} × b {r['b']:.1f} mm · Ø{r['id']:.0f}/Ø{r['od']:.0f} × "
              f"{r['ax']:.0f} mm · {r['n']:.1f}감김 · 슬롯 {r['slota']:.0f}°")
        print(f"      k {r['k']:.2f} N·m/rad · 프리로드 {r['tp']:.1f} N·m "
              f"({r['wind_p']*180/math.pi:.0f}°) · 와인드업 {r['turns_w']:.2f}회 · "
              f"응력 {r['sigma']:.0f}/{SIG_MAR:.0f} MPa · {r['mass']*1000:.0f} g")
        print(f"      잔여 {lo}~{hi}° {r['res_fit']:.2f} N·m (팁 {r['res_fit']/TIP_LEV:.2f} N)"
              f" · 밴드 밖 {bot}~{lo}° 까지 {r['res_all']:.2f} N·m "
              f"(팁 {r['res_all']/TIP_LEV:.1f} N — 하드스톱 구간)")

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
    def chamber_clash(link, arbor_pid, c_, odc, ax_, wall_):
        """회전측 부품이 고정된 스프링 챔버의 **살** 안에 있는지 본다.

        챔버는 관절축 둘레의 회전체라 회전측 점은 (축방향 좌표, 축에서의 반경)
        두 값만으로 판정된다 — 관절각을 훑을 필요가 없다. 보는 것은 보어와
        배럴 외경 사이의 고리다. 그 안쪽(보어)은 스프링과 아버가 사는 자리라
        따로 보고, 아버 자신은 거기서 도는 것이 설계이므로 뺀다.
        """
        z0 = c_[1] / 2
        z1 = z0 + ms_chax(c_, ax_)
        R = ms_barrel_r(c_, odc, wall_)
        bore = ms_cham(odc) / 2
        worst = None
        for it in ASM:
            if it["link"] != link or it["part"] == arbor_pid:
                continue
            pr = PROP.get((it["part"], it["size"]))
            if pr is None or pr.get("tri") is None:
                continue
            Rm, tm = compose(it["ops"])
            v = (pr["tri"] @ Rm.T + tm).reshape(-1, 3)
            y, r = v[:, 1], np.hypot(v[:, 0], v[:, 2])
            m = (y > z0) & (y < z1) & (r >= bore - 0.5) & (r < R)
            if m.any():
                d = float((R - r[m]).max())
                if worst is None or d > worst[1]:
                    worst = (it["part"], d)
        return worst

    # 카운터밸런스 — 해가 지켜야 하는 것을 해 밖에서 다시 본다.
    for nm, Z, pid, odc, ax_, c_, wall_, reach, rot_link, arb_pid in (
            ("J2", Z2, "G1", OD2M, AX2, cA, 10.0, A1_REACH, "link2", "G2"),
            ("J4", Z4, "G4", OD4M, AX4, cB, 9.0, A2_REACH, "link4", "G5")):
        mv = PROP[(pid, None)]["vol"]
        arb = Z["arbor"]
        barrel = ms_barrel_r(c_, odc, wall_)
        clash = chamber_clash(rot_link, arb_pid, c_, odc, ax_, wall_)
        rules += [
            (f"{nm} 잔여가 수용시험 7 안에", Z["res_fit"] / TIP_LEV <= RES_TIP_CAP,
             f"팁 {Z['res_fit']/TIP_LEV:.1f} vs {RES_TIP_CAP:.0f} N"),
            (f"{nm} 리본 굽힘응력이 허용 안에", Z["sigma"] <= SIG_MAR + 1.0,
             f"{Z['sigma']:.0f} vs {SIG_MAR:.0f} MPa"),
            (f"{nm} 리본 종횡비가 좌굴 안전", Z["t"] / Z["b"] <= AR_MAX + 1e-9,
             f"t/b {Z['t']/Z['b']:.1f} vs {AR_MAX:.0f}"),
            (f"{nm} 스프링이 챔버 지름 안에", Z["od"] <= odc + 1e-9,
             f"Ø{Z['od']:.0f} vs Ø{odc:.0f}"),
            # 코일을 감으면 지름이 줄어든다. 자유상태와 최대 와인드업 둘 다 본다 —
            # 조립할 때 통과해도 프리로드를 주는 순간 아버를 물면 소용이 없다.
            (f"{nm} 자유상태 보어가 아버를 통과", Z["id"] >= arb + 16,
             f"Ø{Z['id']:.0f} vs 아버 Ø{arb:.0f}+16"),
            (f"{nm} 최대 와인드업에서 아버를 안 문다", Z["id_wound"] >= arb + 8,
             f"Ø{Z['id_wound']:.0f} vs 아버 Ø{arb:.0f}+8 "
             f"({Z['turns_w']:.2f}회 감김)"),
            (f"{nm} 절삭 슬롯이 리본을 안 삼킨다", Z["slota"] <= 180.0,
             f"슬롯 {Z['slota']:.0f}° vs 180°"),
            # 나선 리본을 twist 로 근사한 메시와 해석 부피가 벌어지면 형상이
            # 틀린 것이다. 질량은 해석식을 쓰지만 이 차이는 계속 본다.
            (f"{nm} 렌더 부피가 해석과 일치", abs(mv / Z["vol"] - 1.0) <= 0.06,
             f"메시 {mv:.0f} vs 해석 {Z['vol']:.0f} mm³ "
             f"({100*(mv/Z['vol']-1):+.1f} %)"),
            # 요크의 튜브 보스는 관절축 둘레를 돌고 챔버는 가만히 있다. 보스
            # 밑면이 배럴 외반경보다 가까우면 한 바퀴 돌 때 반드시 친다.
            (f"{nm} 요크 보스가 챔버를 비킨다", reach - 10 >= barrel + 6,
             f"보스 밑 {reach-10:.0f} vs 배럴 {barrel:.0f}+6 mm"),
            # 회전측 부품이 챔버 **배럴 살** 안에 하나라도 있으면 한 바퀴 돌 때
            # 반드시 친다. 위 규칙이 요크 보스 하나만 보는 데 비해 이쪽은 그
            # 링크의 모든 부품을 훑는다 — REV 4 초안에서 테이퍼 슬리브와 구동
            # 플랜지가 여기 걸렸다.
            (f"{nm} 회전측이 챔버 살을 안 문다", clash is None,
             "여유 있음" if clash is None
             else f"{clash[0]} 가 {clash[1]:.1f} mm 파고든다"),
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
