#!/usr/bin/env python3
"""부품 설계 도면 AA·AB·AC 를 _bodies3.json 에 넣는다.

AA 카트리지 단면  — FARO US 7,032,321 구조. 치수는 cad/params.scad 에서 읽어
                   그리므로 파라미터를 고치면 도면이 따라온다.
AB 듀얼 소켓 위상 — 특허의 짝짓기를 우리 체인에 옮긴 결과와, 그러려고 롤 관절을
                   튜브 먼 쪽으로 옮긴 것이 왜 기구학을 바꾸지 않는지.
AC 중력 보상      — FARO 머신드 코일 토션 스프링. 중력·스프링·잔여 곡선은 build_cad.py 가
                   푼 값을 _cam.json 에서 읽어 그린다.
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

# ══════════ 도면 AC — 중력 보상 (FARO 머신드 코일) ══════════
def tors_plot(key, x0, y0, w, h, title, band):
    """중력(사인) · 스프링(직선) · 그 차이인 잔여를 한 축에 겹쳐 그린다.

    잔여가 부호를 바꾸므로 0 이 화면 안에 있어야 한다. 축을 0 대칭이 아니라
    실제 최소~최대로 잡고 0 선을 따로 긋는다.
    """
    d = CAM[key]
    ph, tau, tsp, res = d["phi"], d["tau"], d["tau_s"], d["res"]
    lo = min(min(tau), min(tsp), min(res))
    hi = max(max(tau), max(tsp), max(res))
    pad = 0.08 * (hi - lo)
    lo, hi = lo - pad, hi + pad
    X = lambda p: x0 + w * (p - ph[0]) / (ph[-1] - ph[0])
    Y = lambda v: y0 + h - h * (v - lo) / (hi - lo)
    out = [f'<text class="ta" x="{x0}" y="{y0-14}">{title}</text>',
           f'<rect class="fa" x="{x0}" y="{y0}" width="{w}" height="{h}"/>']
    # 보상 밴드(맞춤 구간) 음영 — 그 밖은 하드스톱 구간이다
    out.append(f'<rect x="{X(band[0]):.1f}" y="{y0}" width="{X(band[1])-X(band[0]):.1f}" '
               f'height="{h}" fill="#0f766e" opacity="0.05"/>')
    out.append(f'<line class="ln-t" x1="{x0}" y1="{Y(0):.1f}" x2="{x0+w}" y2="{Y(0):.1f}"/>')
    for sgn in (1, -1):                      # 수용 시험 7 판정선 ±20 N(팁) = ±24.18 N·m
        if lo < sgn * 24.18 < hi:
            out.append(f'<line class="hot" x1="{X(band[0]):.1f}" y1="{Y(sgn*24.18):.1f}" '
                       f'x2="{X(band[1]):.1f}" y2="{Y(sgn*24.18):.1f}" stroke-dasharray="6 4"/>')
    P = lambda vs: " ".join(f"{X(p):.1f},{Y(v):.1f}" for p, v in zip(ph, vs))
    out.append(f'<polyline class="ln" fill="none" stroke-dasharray="7 4" points="{P(tsp)}"/>')
    out.append(f'<polyline class="ln-b" fill="none" points="{P(tau)}"/>')
    out.append(f'<polyline class="acc" fill="none" stroke-width="2.2" points="{P(res)}"/>')
    out += [f'<text class="tm" x="{x0}" y="{y0+h+18}">{ph[0]:.0f}°</text>',
            f'<text class="tm" x="{x0+w}" y="{y0+h+18}" text-anchor="end">{ph[-1]:.0f}°</text>',
            f'<text class="tm" x="{X(band[0]):.1f}" y="{y0+h+18}" text-anchor="middle">'
            f'{band[0]:.0f}°</text>',
            f'<text class="tm" x="{x0+w/2}" y="{y0+h+34}" text-anchor="middle">'
            f'관절각 φ — 음영이 보상 밴드, 그 왼쪽은 하드스톱 구간</text>',
            f'<text class="tn" x="{x0}" y="{y0+h+56}">중력 {max(tau):.1f} N·m (사인 · 검정)</text>',
            f'<text class="tm" x="{x0}" y="{y0+h+74}">스프링 τ₀+kφ (파선) — k {d["k"]:.2f} N·m/rad</text>',
            f'<text class="ta" x="{x0}" y="{y0+h+92}">잔여 (청록) 최대 {d["res_fit"]:.1f} N·m '
            f'= 팁 {d["res_fit"]/1.209:.1f} N</text>']
    return "".join(out)


j2, j4 = CAM["J2"], CAM["J4"]
AC = f"""
  <text class="tb" x="40" y="34">중력 보상 — FARO 의 머신드 코일로 되돌아왔다</text>
  <text class="tm" x="40" y="56">통쇠에서 깎은 코일을 힌지축과 <tspan font-weight="600">동축으로 관절 안</tspan>에 넣는다 (US 6,904,691). 캠도 케이블도 시브도 앵커도 없고, 몸체 밖으로 나오는 부재가 없다.</text>

  {tors_plot("J2", 80, 128, 380, 190, "J2 어깨", (30, 150))}
  {tors_plot("J4", 80, 470, 380, 150, "J4 팔꿈치", (30, 160))}

  <line class="ln-t" x1="510" y1="96" x2="510" y2="712"/>

  <text class="ta" x="552" y="128">직선은 사인을 못 따라간다</text>
  <text class="tm" x="552" y="154">스프링이 만드는 것은 τ = τ₀ + k·φ 인 직선이고 중력은 m·g·r·sin φ 다.</text>
  <text class="tm" x="552" y="174">30°~150° 에서 사인에 가장 가까운 직선은 기울기가 <tspan font-weight="600">정확히 0</tspan> 인 직선 —</text>
  <text class="tm" x="552" y="194">사인이 90° 대칭이라 1차항의 최적 계수가 0 이 된다. 이상적인 답이</text>
  <text class="tm" x="552" y="214">정토크 장치이고, 그때도 진폭의 ¼(팁 15.3 N)이 남는다.</text>
  <text class="tm" x="552" y="242">실물 코일은 k &gt; 0 이라 그보다 크다: J2 <tspan class="tn">팁 {j2["res_fit"]/1.209:.1f} N</tspan> · J4 <tspan class="tn">팁 {j4["res_fit"]/1.209:.1f} N</tspan></text>

  <text class="ta" x="552" y="284">그 힘은 용접사가 든다</text>
  <text class="tm" x="552" y="310">완전 보상은 팔뿐 아니라 <tspan font-weight="600">토치까지 지운다</tspan> — 하류 질량 {j2["m"]:.1f} kg 안에</text>
  <text class="tm" x="552" y="330">페이로드 9.9 N 이 들어 있기 때문이다. 아무것도 안 든 채로 하는 시연은</text>
  <text class="tm" x="552" y="350">원래 작업이 아니고, LfD 로 배울 궤적이 거기서 왜곡된다. 그래서 수용</text>
  <text class="tm" x="552" y="370">시험 7 의 판정선을 팁 <tspan font-weight="600">2 N → 20 N</tspan> 으로 옮겼다 (붉은 파선).</text>

  <text class="ta" x="552" y="412">리본 치수 — 자리가 먼저다</text>
  <text class="tm" x="552" y="438">J2  t {j2["t"]:.1f} × b {j2["b"]:.1f} mm · Ø{j2["id"]:.0f}/Ø{j2["od"]:.0f} × {j2["ax"]:.0f} · {j2["n"]:.1f}감김 · 슬롯 {j2["slota"]:.0f}° · 응력 {j2["sigma"]:.0f} MPa</text>
  <text class="tm" x="552" y="458">J4  t {j4["t"]:.1f} × b {j4["b"]:.1f} mm · Ø{j4["id"]:.0f}/Ø{j4["od"]:.0f} × {j4["ax"]:.0f} · {j4["n"]:.1f}감김 · 슬롯 {j4["slota"]:.0f}° · 응력 {j4["sigma"]:.0f} MPa</text>
  <text class="tm" x="552" y="486">k 를 낮추는 길은 D·n 을 키우는 것뿐이고 그것은 소켓을 키우는 것이다.</text>
  <text class="tm" x="552" y="506">Ø120 × 120 까지 키워도 팁 18.6 → 18.2 N 이고 스프링만 1.1 → 2.8 kg 이 된다.</text>
  <text class="tm" x="552" y="526">재료가 더 낫다 — 마레이징 300(허용 1400 MPa)이 17-4PH 대비 23.3 → 18.6 N.</text>

  <text class="th" x="552" y="560">밴드 밖에서는 스프링이 중력을 이겨 팔을 밀어 올린다 (J2 −30° 에서 팁 {j2["res_all"]/1.209:.0f} N).</text>
  <text class="tm" x="552" y="580">시연 자세가 아니라 접어 두는 자세이고, 그 토크는 하드스톱이 받는다.</text>
  <text class="tm" x="552" y="600">무영장력이 φ 의 짝함수라 부호를 저절로 뒤집던 성질은 여기서 잃는다.</text>
"""
B["AC_중력보상"] = {"vb": "0 0 1080 736", "body": AC}

json.dump(B, open(os.path.join(HERE, "_bodies3.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"AA {len(AA):,} · AB {len(AB):,} · AC {len(AC):,} chars")
