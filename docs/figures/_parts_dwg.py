#!/usr/bin/env python3
"""부품 설계 도면 AA·AB·AC 를 _bodies3.json 에 넣는다.

AA 카트리지 단면  — FARO US 7,032,321 구조. 치수는 cad/params.scad 에서 읽어
                   그리므로 파라미터를 고치면 도면이 따라온다.
AB 듀얼 소켓 위상 — 특허의 짝짓기를 우리 체인에 옮긴 결과와, 그러려고 롤 관절을
                   튜브 먼 쪽으로 옮긴 것이 왜 기구학을 바꾸지 않는지.
AC 중력 보상      — 캠+케이블. 캠 프로파일은 build_cad.py 가 역산한 실제 곡선을
                   _cam.json 에서 읽어 그린다 (그림용 근사가 아니다).
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(WS, "src", "nar_scribe_arm_description", "scripts"))
import build_cad as BC                                            # noqa: E402

B = json.load(open(os.path.join(HERE, "_bodies3.json"), encoding="utf-8"))
CAM = json.load(open(os.path.join(HERE, "_cam.json"), encoding="utf-8"))


def dimv(y1, y2, x, label, anchor="start", dy=0):
    ax = x + (7 if anchor == "start" else -7)
    return (f'<line class="ln-d" x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" '
            f'marker-start="url(#am)" marker-end="url(#am)"/>'
            f'<line class="ln-t" x1="{x-8}" y1="{y1}" x2="{x+8}" y2="{y1}"/>'
            f'<line class="ln-t" x1="{x-8}" y1="{y2}" x2="{x+8}" y2="{y2}"/>'
            f'<text class="tm" x="{ax}" y="{(y1+y2)/2+4+dy}" '
            f'text-anchor="{anchor}">{label}</text>')


def dimh(x1, x2, y, label):
    return (f'<line class="ln-d" x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" '
            f'marker-start="url(#am)" marker-end="url(#am)"/>'
            f'<line class="ln-t" x1="{x1}" y1="{y-8}" x2="{x1}" y2="{y+8}"/>'
            f'<line class="ln-t" x1="{x2}" y1="{y-8}" x2="{x2}" y2="{y+8}"/>'
            f'<text class="tm" x="{(x1+x2)/2}" y="{y-8}" text-anchor="middle">{label}</text>')


def balloon(bx, by, tx, ty, n):
    dx = 12 if tx > bx else -12
    return (f'<line class="ln-t" x1="{bx+dx}" y1="{by}" x2="{tx}" y2="{ty}"/>'
            f'<circle class="ln-t fp" cx="{bx}" cy="{by}" r="12"/>'
            f'<text class="tn" x="{bx}" y="{by+4}" text-anchor="middle">{n}</text>')


# ══════════ 도면 AA — 베어링·인코더 카트리지 단면 ══════════
c = BC.CARTS["A"]
OD, H, SD, SB, bd, bD, bB, SP, ED, FD, FT = c
S = 3.15                                    # px/mm
CX, CY = 286.0, 452.0                       # 축 위치 · z=0


def P(r, z):
    return CX + r * S, CY - z * S


def sec(r0, r1, z0, z1, cls="fp"):
    """축 대칭 단면 — 좌우 양쪽에 같은 사각형을 놓는다."""
    out = []
    for sg in (+1, -1):
        x0, y0 = P(sg * r0, z0)
        x1, y1 = P(sg * r1, z1)
        out.append(f'<rect class="ln-b {cls}" x="{min(x0,x1):.1f}" y="{min(y0,y1):.1f}" '
                   f'width="{abs(x1-x0):.1f}" height="{abs(y1-y0):.1f}"/>')
    return "".join(out)


def hatch(r0, r1, z0, z1):
    return sec(r0, r1, z0, z1, "fh")


zb1, zb2 = 12.0, 12.0 + SP
ir = (bd + (bD - bd) * 0.28) / 2             # 내륜 외경/2
orr = (bD - (bD - bd) * 0.28) / 2            # 외륜 내경/2
pcd = (bD + bd) / 4
ball = (bD - bd) / 5.4

body = [
    # ── 하우징 64 ──
    hatch(ED / 2 + 4, OD / 2, 0, zb1),
    hatch(bD / 2, OD / 2, zb1, H),
    hatch(OD / 2, FD / 2, -FT, 0),
    # ── 샤프트 60 ──
    sec(SB / 2, bd / 2, 0, H + 10),
    sec(SB / 2, (SD + 14) / 2, H + 10, H + 18),
    sec(SB / 2, (ED - 8) / 2, 2, 4),
    # ── 베어링 (외륜·내륜·볼) ──
]
for zb in (zb1, zb2):
    body += [sec(orr, bD / 2, zb, zb + bB, "fa"), sec(bd / 2, ir, zb, zb + bB, "fa")]
    for sg in (+1, -1):
        x, y = P(sg * pcd, zb + bB / 2)
        body.append(f'<circle class="ln-b fp" cx="{x:.1f}" cy="{y:.1f}" r="{ball*S:.1f}"/>')
body += [
    sec(bd / 2, ir, zb1 + bB, zb2, "fp"),                     # 내측 슬리브 54
    sec(orr, bD / 2, zb1 + bB, zb2, "fp"),                    # 외측 슬리브 56
    sec(SB / 2 + 1, (bd + 9) / 2, zb2 + bB, zb2 + bB + 6),    # 내측 너트 66
    sec(bD / 2 - 4, bD / 2 + 1.1, zb2 + bB + 7, zb2 + bB + 13),  # 외측 너트 68
    sec(ir, orr, zb1 - 2, zb1, "facc"),                       # 시일 58
    sec(ir, orr, zb2 + bB + 13, zb2 + bB + 15, "facc"),
    sec((ED - 12) / 2, ED / 2, 4, 6, "facc"),                 # 그레이팅 디스크 94
    sec((ED - 26) / 2, (ED - 10) / 2, 6.8, 8.4, "fa"),        # 리드헤드 기판 96
    sec((ED - 14) / 2, (ED + 6) / 2, 13.4, 17.4, "fp"),       # 마운팅 플레이트 100
    sec((SB - 9) / 2, (SB - 1.5) / 2, 14, 14 + H * 0.6, "facc"),  # 슬립링
]
# 중심선
xa, ya0 = P(0, -FT - 14)
_, ya1 = P(0, H + 30)
body.append(f'<line class="ln-c" x1="{xa}" y1="{ya0}" x2="{xa}" y2="{ya1}"/>')

# 치수
body += [dimv(P(0, 0)[1], P(0, H)[1], 500, f"하우징 {H:.0f}"),
         dimv(P(0, zb1 + bB / 2)[1], P(0, zb2 + bB / 2)[1], 462,
              f"베어링 간격 {SP:.0f}", "end", 26),
         dimh(P(-OD / 2, 0)[0], P(OD / 2, 0)[0], P(0, -FT - 20)[1], f"Ø{OD:.0f}"),
         dimh(P(-ED / 2, 0)[0], P(ED / 2, 0)[0], P(0, -FT - 42)[1],
              f"인코더 링 Ø{ED:.0f}")]

# 풍선 번호 — 왼쪽/오른쪽으로 나누고 대상 높이 순으로 정렬해 지시선 교차를 줄인다.
CALL = [(1, ED / 2 + 10, H * 0.62, "L"), (2, SB / 2 + 5, H * 0.5, "L"),
        (3, pcd, zb2 + bB / 2, "R"), (4, ir + 1, (zb1 + bB + zb2) / 2, "L"),
        (5, orr + 3, (zb1 + bB + zb2) / 2, "R"),
        (6, (bd + 9) / 2 - 3, zb2 + bB + 3, "R"), (7, bD / 2 - 1, zb2 + bB + 10, "R"),
        (8, orr + 2, zb1 - 1, "L"), (9, ED / 2 - 3, 5, "R"),
        (10, (ED - 18) / 2, 7.6, "R"), (11, (ED - 4) / 2, 15.4, "L"),
        (12, (SB - 5) / 2, 14 + H * 0.3, "L")]
for side, tx in (("L", 118), ("R", 556)):
    grp = sorted([c for c in CALL if c[3] == side], key=lambda c: -c[2])
    for k, (num, r, z, _) in enumerate(grp):
        px, py = P(r, z)
        body.append(balloon(tx, 176 + k * 52, px, py, num))

AA = f'''
  <text class="tb" x="40" y="34">베어링·인코더 카트리지 — 사이즈 A (J1 요 · J2 피치)</text>
  <text class="tm" x="40" y="56">FARO US 7,032,321 구조를 그대로 따랐다. 정밀 가공면이 전부 이 원통 안에 있어 미리 프리로드까지 조립해 두고, 듀얼 소켓 조인트의 구멍에 접착으로 꽂는다. 사이즈 B·C·D 는 같은 설계를 축소한 것이다.</text>
  <text class="ta" x="40" y="92">단면 — 축척 3.15 px/mm</text>
  {"".join(body)}
  <rect class="fa" x="644" y="118" width="408" height="308"/>
  <text class="ta" x="666" y="146">프리로드는 슬리브 길이 차이로 만든다</text>
  <text class="tm" x="666" y="172">내측 슬리브를 외측보다 <tspan class="th">0.0127 mm</tspan> (0.0005 in) 짧게</text>
  <text class="tm" x="666" y="192">깎아 두고 너트를 조이면 듀플렉스 프리로드가</text>
  <text class="tm" x="666" y="212">저절로 생긴다. 특허가 지정한 값 그대로다.</text>
  <text class="tm" x="666" y="240">슬리브·하우징을 같은 알루미늄으로 맞춘 이유는</text>
  <text class="tm" x="666" y="260">열팽창 불일치가 프리로드를 흔들기 때문이다.</text>
  <text class="ta" x="666" y="300">리드헤드를 2개 쓰는 이유</text>
  <text class="tm" x="666" y="326">180° 대향 배치가 디스크 편심(런아웃)의 1차</text>
  <text class="tm" x="666" y="346">성분을 평균으로 지운다. 3개 120°, 4개 90° 도</text>
  <text class="tm" x="666" y="366">특허가 언급하지만 Ø{ED:.0f} 에서는 2개로 충분하다.</text>
  <text class="th" x="666" y="392">링을 Ø78 로 잡았다가 하우징 캐비티를 뚫었다 — 조립 검사가 잡았다.</text>
'''
B["AA_카트리지단면"] = {"vb": "0 0 1080 620", "body": AA}

# ══════════ 도면 AB — 듀얼 소켓 조인트 위상 ══════════
def joint_dot(x, y, kind, r=11):
    if kind == "p":
        return (f'<circle class="ln-b fp" cx="{x}" cy="{y}" r="{r}"/>'
                f'<circle class="acc fa" cx="{x}" cy="{y}" r="{r-5}"/>')
    return (f'<ellipse class="ln-b fp" cx="{x}" cy="{y}" rx="{r*0.4}" ry="{r}"/>')


def chain(x0, y0, rows, tag):
    out = [f'<text class="ta" x="{x0}" y="{y0-26}">{tag}</text>']
    y = y0
    for kind, lab, grp in rows:
        out.append(f'<line class="bar-o" x1="{x0}" y1="{y}" x2="{x0}" y2="{y+52}" stroke-width="17"/>'
                   f'<line class="bar-i" x1="{x0}" y1="{y}" x2="{x0}" y2="{y+52}" stroke-width="13"/>')
        out.append(joint_dot(x0, y, "p" if kind == "p" else "r"))
        out.append(f'<text class="tm" x="{x0+22}" y="{y+5}">{lab}</text>')
        if grp:
            out.append(f'<rect class="ln-d" x="{x0-34}" y="{y-16}" width="152" height="{grp}" '
                       f'fill="none" stroke-dasharray="4 3"/>')
        y += 52
    return "".join(out)


AB = f'''
  <text class="tb" x="40" y="34">듀얼 소켓 조인트 — 골격 하나가 카트리지 두 개를 문다</text>
  <text class="tm" x="40" y="56">특허의 핵심은 “두 소켓이 90° 로 만나는 외부 골격 부품”이다. 그 부품이 카트리지 두 개의 <tspan font-weight="600">하우징</tspan> 을 함께 물면 두 관절의 고정자가 되고,</text>
  <text class="tm" x="40" y="74">튜브는 양 끝에서 카트리지 <tspan font-weight="600">샤프트</tspan> 에 물린다. 정밀 가공면이 카트리지 안으로 몰리므로 골격 부품은 강성만 담당한다.</text>

  {chain(120, 150, [("r", "J1 베이스 요 (Z)", 90), ("p", "J2 어깨 피치 (Y)", 0),
                    ("r", "J3 상완 롤 (Z)", 90), ("p", "J4 팔꿈치 피치 (Y)", 0),
                    ("r", "J5 전완 롤 (Z)", 90), ("p", "J6 손목 피치 (Y)", 0),
                    ("r", "J7 토치 롤 (Z)", 0)], "우리 체인 2-2-3")}
  <text class="tm" x="86" y="544">점선이 소켓 하나를 공유하는 짝</text>

  <line class="ln-t" x1="330" y1="96" x2="330" y2="540"/>

  <text class="ta" x="372" y="104">롤 관절이 튜브의 어느 쪽 끝에 있어야 하나</text>
  <text class="tm" x="372" y="130">처음 설계는 롤을 튜브의 <tspan font-weight="600">가까운</tspan> 쪽(피치 바로 위)에 뒀다. 그러면 J3 는 어깨에, J4 는</text>
  <text class="tm" x="372" y="150">팔꿈치에 있어 소켓을 공유할 상대가 없다. FARO 는 롤을 튜브의 <tspan font-weight="600">먼</tspan> 쪽에 둬서 팔꿈치에서</text>
  <text class="tm" x="372" y="170">피치와 짝을 짓는다. 그래서 옮겼다.</text>
  <rect class="fa" x="372" y="196" width="640" height="112"/>
  <text class="ta" x="394" y="226">옮겨도 순기구학이 한 자도 안 바뀐다</text>
  <text class="tm" x="394" y="254">롤 축 <tspan font-weight="600">방향</tspan> 평행이동과 그 축 <tspan font-weight="600">회전</tspan> 은 교환된다 — Rot<tspan dy="4">z</tspan><tspan dy="-4">(θ)·Trans</tspan><tspan dy="4">z</tspan><tspan dy="-4">(d) = Trans</tspan><tspan dy="4">z</tspan><tspan dy="-4">(d)·Rot</tspan><tspan dy="4">z</tspan><tspan dy="-4">(θ).</tspan></text>
  <text class="tm" x="394" y="282">J3 오프셋을 45 → 385 로, J4 를 385 → 45 로 맞바꾸면 축선도 TCP 도 그대로다.</text>

  <text class="ta" x="372" y="348">소켓별 카트리지 사이즈</text>
  <text class="tm" x="372" y="374">S1 어깨    Ø{BC.CARTS["A"][0]:.0f} × 2 · 베어링 간격 {BC.CARTS["A"][7]:.0f} mm</text>
  <text class="tm" x="372" y="394">S2 팔꿈치  Ø{BC.CARTS["B"][0]:.0f} × 2 · {BC.CARTS["B"][7]:.0f} mm</text>
  <text class="tm" x="372" y="414">S3 손목    Ø{BC.CARTS["C"][0]:.0f} × 2 · {BC.CARTS["C"][7]:.0f} mm</text>
  <text class="tm" x="372" y="434">S4 손목출력 Ø{BC.CARTS["D"][0]:.0f} × 1 · {BC.CARTS["D"][7]:.0f} mm — J7 만 짧은 D 형이다</text>
  <text class="th" x="372" y="466">D 형을 새로 만든 이유: J6→J7 간격 58 mm 안에 C 형(48+6)이 안 들어간다.</text>
  <text class="tm" x="372" y="494">J7_Z 를 45 → 58 로, MX_Z 를 28 → 15 로 재분할했다. 합 73 은 그대로라 TCP 도 그대로다.</text>
'''
B["AB_듀얼소켓"] = {"vb": "0 0 1080 560", "body": AB}

# ══════════ 도면 AC — 중력 보상 (캠 + 케이블) ══════════
def cam_plot(key, x0, y0, w, h, title):
    d = CAM[key]
    ph, a, tau = d["phi"], d["a"], d["tau"]
    amax, tmax = max(a), max(tau)
    out = [f'<text class="ta" x="{x0}" y="{y0-14}">{title}</text>',
           f'<rect class="fa" x="{x0}" y="{y0}" width="{w}" height="{h}"/>']
    for frac, lab in ((0.0, "0"), (0.5, "½"), (1.0, "최대")):
        y = y0 + h - h * frac
        out.append(f'<line class="ln-t" x1="{x0}" y1="{y:.1f}" x2="{x0+w}" y2="{y:.1f}"/>')
    def pts(vals, vmax):
        return " ".join(f"{x0 + w*(p-ph[0])/(ph[-1]-ph[0]):.1f},"
                        f"{y0 + h - h*v/vmax:.1f}" for p, v in zip(ph, vals))
    out.append(f'<polyline class="ln-b" fill="none" points="{pts(tau, tmax)}"/>')
    out.append(f'<polyline class="acc" fill="none" stroke-width="2.2" '
               f'points="{pts(a, amax)}"/>')
    out += [f'<text class="tm" x="{x0}" y="{y0+h+18}">{ph[0]:.0f}°</text>',
            f'<text class="tm" x="{x0+w}" y="{y0+h+18}" text-anchor="end">{ph[-1]:.0f}°</text>',
            f'<text class="tm" x="{x0+w/2}" y="{y0+h+18}" text-anchor="middle">관절각 φ</text>',
            f'<text class="tn" x="{x0+10}" y="{y0+18}">중력 토크 최대 {tmax:.1f} N·m</text>',
            f'<text class="ta" x="{x0+10}" y="{y0+36}">캠 반경 최대 {amax:.0f} mm (φ→{ph[0]:.0f}° 에서 0 으로 수렴)</text>']
    return "".join(out)


j2, j4 = CAM["J2"], CAM["J4"]
AC = f'''
  <text class="tb" x="40" y="34">중력 보상 — FARO 는 통쇠 코일, 우리는 캠+케이블</text>
  <text class="tm" x="40" y="56">특허는 힌지 관절 안에 통쇠에서 깎은 머신드 코일 스프링을 축과 동축으로 넣는다. 우리도 그 부품을 만들었지만 <tspan font-weight="600">달 자리가 없었다</tspan> — 이유는 아래.</text>

  {cam_plot("J2", 80, 128, 380, 190, "J2 어깨")}
  {cam_plot("J4", 80, 400, 380, 150, "J4 팔꿈치")}

  <line class="ln-t" x1="510" y1="96" x2="510" y2="580"/>

  <text class="ta" x="552" y="128">비틀림 스프링은 sin 을 못 따라간다</text>
  <text class="tm" x="552" y="154">중력은 τ = m·g·L·sin φ 이고 비틀림 스프링은 τ = k·θ 다. 90° 에서</text>
  <text class="tm" x="552" y="174">맞추면 30° 에서 <tspan class="th">8.5 N·m</tspan> 가 남는다. FARO 는 프로브가 0.2 kg 이라</text>
  <text class="tm" x="552" y="194">그 잔차가 손에 안 느껴지지만, 우리는 손목 이후 3.2 kg 이다 — 용접사가</text>
  <text class="tm" x="552" y="214">시연 내내 팔과 싸우면 재현 정확도가 먼저 죽는다.</text>

  <text class="ta" x="552" y="256">제로 프리렝스 스프링도 못 쓴다</text>
  <text class="tm" x="552" y="282">τ = k·a·b·sin φ 는 정확하지만, a·b 와 √(a²+b²) 를 우리 토크에</text>
  <text class="tm" x="552" y="302">맞추면 a = 150 · b = 120 mm 가 나오고 스프링 길이가 30 → 261 mm</text>
  <text class="tm" x="552" y="322">로 <tspan class="th">8.7 : 1</tspan> 늘어야 한다. 실제 인장 스프링은 4~5 : 1 이 한계다.</text>

  <text class="ta" x="552" y="364">그래서 캠이 sin 을 만든다</text>
  <text class="tm" x="552" y="390">케이블 모멘트 팔 a(φ) = τ(φ)/F(x) 를 풀면 캠 반경이 스프링의</text>
  <text class="tm" x="552" y="410">힘 특성까지 흡수한다. 위 곡선이 그 해다 — 그림용 근사가 아니라</text>
  <text class="tm" x="552" y="430">build_cad.py 가 적분해 gen_cam.scad 로 내보내는 실제 프로파일이다.</text>
  <text class="tm" x="552" y="458">J2: 가스 {j2["F0"]:.0f}→{j2["F0"]*j2["k"]:.0f} N · 스트로크 {j2["stroke"]:.0f} · 전장 {2*j2["stroke"]+56:.0f} mm</text>
  <text class="tm" x="552" y="478">J4: 가스 {j4["F0"]:.0f}→{j4["F0"]*j4["k"]:.0f} N · 스트로크 {j4["stroke"]:.0f} · 전장 {2*j4["stroke"]+56:.0f} mm</text>
  <text class="th" x="552" y="510">유효 범위는 φ ≥ {j2["phi"][0]:.0f}° 다. 그 아래는 중력 토크가 부호를 바꿔</text>
  <text class="th" x="552" y="530">케이블로 받을 수 없다 — 스톱(−30°)까지 최대 잔차가 남는다.</text>
  <text class="tm" x="552" y="558">계측 베어링과 하중경로는 분리한다: 케이블 장력을 캠 전용 핀이 받아</text>
  <text class="tm" x="552" y="578">인코더·베어링을 지나지 않는다.</text>
  <text class="ta" x="80" y="606">머신드 코일 스프링은 손목에 못 단다</text>
  <text class="tm" x="80" y="632">J6 토크는 3.2 N·m 로 작아 통쇠 코일이 딱 맞는 크기였다. 그런데 페이로드가 J7 축 둘레로 반경 72 mm 를 쓸어서 피치 축 위에는 무엇도 놓을 수 없다 — 스프링을 밖에 달면 71 mm 튀어나와 부딪히고,</text>
  <text class="tm" x="80" y="652">주철로 감싸면 주철이 그 자리를 차지한다. 간섭 스윕이 두 번 다 잡았다. 특허를 다시 보면 FARO 도 카운터밸런스는 <tspan font-weight="600">어깨 힌지(short joint 18) 하나뿐</tspan>이다. 부품은 남기고 조립에서 뺐다.</text>
'''
B["AC_중력보상"] = {"vb": "0 0 1080 680", "body": AC}

json.dump(B, open(os.path.join(HERE, "_bodies3.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"AA {len(AA):,} · AB {len(AB):,} · AC {len(AC):,} chars")
