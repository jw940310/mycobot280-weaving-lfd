#!/usr/bin/env python3
"""토치 계측 암 문서용 도면 U·V·W·X·Y 를 _bodies3.json 에 만든다.

도면 V(공진 포락선)의 곡선은 그림용 근사가 아니라 본문 계산과 같은
캔틸레버 식에서 그대로 뽑는다. 숫자를 고치려면 stiff() 를 고친다.
"""
import json, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
B = {}


# ── 공용 프리미티브 (기존 도면 스크립트와 같은 어휘) ──────────────────
def dimh(x1, x2, y, label, cls="ln-d"):
    return (f'<line class="{cls}" x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" '
            f'marker-start="url(#am)" marker-end="url(#am)"/>'
            f'<line class="ln-t" x1="{x1}" y1="{y-9}" x2="{x1}" y2="{y+9}"/>'
            f'<line class="ln-t" x1="{x2}" y1="{y-9}" x2="{x2}" y2="{y+9}"/>'
            f'<text class="tm" x="{(x1+x2)/2}" y="{y-8}" text-anchor="middle">{label}</text>')


def bar(x1, y1, x2, y2, w=18):
    return (f'<line class="bar-o" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke-width="{w+4}"/>'
            f'<line class="bar-i" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke-width="{w}"/>')


def pitch(x, y, r=13):
    """축이 링크에 수직인 관절 — 피치·요."""
    return (f'<circle class="ln-b fp" cx="{x}" cy="{y}" r="{r}"/>'
            f'<circle class="acc fa" cx="{x}" cy="{y}" r="{r-6}"/>')


def roll(x, y, ang, r=14):
    """축이 링크와 평행한 관절 — 롤. 링크를 감는 호로 표시한다."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return (f'<g transform="translate({x},{y}) rotate({ang})">'
            f'<ellipse class="ln-b fp" cx="0" cy="0" rx="{r*0.42}" ry="{r}"/>'
            f'<path class="acc-t" d="M {-r*0.42} {-r*0.72} A {r*0.42} {r*0.72} 0 1 0 {r*0.1} {r*0.71}" '
            f'marker-end="url(#aa)"/></g>')


def balloon(bx, by, tx, ty, n):
    dx = 13 if tx > bx else -13
    return (f'<line class="ln-t" x1="{bx+dx}" y1="{by}" x2="{tx}" y2="{ty}"/>'
            f'<circle class="ln-t fp" cx="{bx}" cy="{by}" r="13"/>'
            f'<text class="tn" x="{bx}" y="{by+4}" text-anchor="middle">{n}</text>')


def ground(x1, x2, y):
    t = "".join(f'<line x1="{x}" y1="{y}" x2="{x-11}" y2="{y+12}"/>' for x in range(x1+16, x2, 26))
    return f'<line class="ln-b" x1="{x1}" y1="{y}" x2="{x2}" y2="{y}"/><g class="ln-t">{t}</g>'


# ══════════════ 도면 U — 7축 위상 (STL 벤치마크) ══════════════
# 축척 0.45 px/mm. 링크 길이는 FW-A1 확정치.
S = 0.45
L1, L2, L3, L4 = 200*S, 430*S, 455*S, 350*S
J1 = (168, 404)
J2 = (J1[0], J1[1]-L1)
a2, a3, a4 = 32, -35, -60                       # 상완 · 전완 · 토치 자세각
J4 = (J2[0]+L2*math.cos(math.radians(a2)), J2[1]-L2*math.sin(math.radians(a2)))
J6 = (J4[0]+L3*math.cos(math.radians(a3)), J4[1]-L3*math.sin(math.radians(a3)))
TCP = (J6[0]+L4*math.cos(math.radians(a4)), J6[1]-L4*math.sin(math.radians(a4)))
mid = lambda p, q, f=0.5: (p[0]+(q[0]-p[0])*f, p[1]+(q[1]-p[1])*f)
J3 = mid(J2, J4, 0.30)
J5 = mid(J4, J6, 0.32)
J7 = mid(J6, TCP, 0.34)

U = f'''
  <rect class="fa" x="60" y="96" width="516" height="150"/>
  <text class="ta" x="82" y="124">링크 비율은 가져오고, 단면 비율은 버린다</text>
  <text class="tm" x="82" y="150">                     STL 실측       FW-A1</text>
  <text class="tm" x="82" y="172">베이스/상완  L1/L2      0.460      200/430 = 0.465</text>
  <text class="tm" x="82" y="192">전완/상완    L3/L2      1.059      455/430 = 1.058</text>
  <text class="th" x="82" y="212">튜브경/상완  D/L2      0.111      085/430 = 0.198</text>
  <text class="tm" x="82" y="232">토치가 프로브 자리에 들어가면 단면 비율만 1.8배가 된다 — 도면 V.</text>
  <text class="tb" x="40" y="34">STL 에서 읽어낸 7축 위상 — 요·피치 │ 롤·피치 │ 롤·피치·롤</text>
  <text class="tm" x="40" y="56">솔리드 9개의 연결성과 접촉면 중심, 삼각형 법선 공분산의 최소 고유벡터로 축 방향을 추정했다. 2-2-3 배치가 그대로 나온다.</text>

  {ground(60, 300, 434)}
  <rect class="ln-b fp" x="{J1[0]-46}" y="404" width="92" height="30"/>
  <rect class="ln-b fp" x="{J1[0]-26}" y="{J1[1]-26}" width="52" height="26"/>
  <line class="ln-c" x1="{J1[0]}" y1="{J1[1]+34}" x2="{J1[0]}" y2="{J2[1]-30}"/>
  {roll(*J1, 0, 16)}
  <text class="ta" x="{J1[0]+34}" y="{J1[1]-2}">J1</text>
  <text class="tm" x="{J1[0]+34}" y="{J1[1]+14}">요 · 연직축</text>

  {bar(*J2, *J4, 20)}
  {bar(*J6, *J4, 17)}
  {bar(*J6, *TCP, 12)}
  {pitch(*J2, 15)}{pitch(*J4, 14)}{pitch(*J6, 12)}
  {roll(*J3, 90-a2)}{roll(*J5, 90-a3)}{roll(*J7, 90-a4)}

  <text class="ta" x="{J2[0]-26}" y="{J2[1]+5}" text-anchor="end">J2</text>
  <text class="tm" x="{J2[0]-26}" y="{J2[1]+21}" text-anchor="end">어깨 피치</text>
  <text class="ta" x="{J3[0]-34}" y="{J3[1]-4}" text-anchor="end">J3</text>
  <text class="tm" x="{J3[0]-34}" y="{J3[1]+12}" text-anchor="end">상완 롤</text>
  <text class="ta" x="{J4[0]-4}" y="{J4[1]-42}" text-anchor="middle">J4</text>
  <text class="tm" x="{J4[0]-4}" y="{J4[1]-26}" text-anchor="middle">팔꿈치 피치</text>
  <text class="ta" x="{J5[0]+30}" y="{J5[1]-14}">J5</text>
  <text class="tm" x="{J5[0]+30}" y="{J5[1]+2}">전완 롤</text>
  <text class="ta" x="{J6[0]+26}" y="{J6[1]-2}">J6</text>
  <text class="tm" x="{J6[0]+26}" y="{J6[1]+14}">손목 피치</text>
  <text class="ta" x="{J7[0]+24}" y="{J7[1]+2}">J7</text>
  <text class="tm" x="{J7[0]+24}" y="{J7[1]+18}">토치 롤</text>

  <circle class="fhot" cx="{TCP[0]}" cy="{TCP[1]}" r="7"/>
  <text class="th" x="{TCP[0]+14}" y="{TCP[1]+5}">TCP</text>

  <line class="ln-t" x1="640" y1="86" x2="640" y2="470"/>

  <text class="ta" x="686" y="106">2 — 위치를 만드는 축</text>
  <text class="tm" x="686" y="128">J1 요 + J2 피치. TCP 까지 레버가 1235 mm 로 가장 길다.</text>
  <text class="tm" x="686" y="146">각도 오차가 그대로 위치 오차가 되는 구간이라</text>
  <text class="tm" x="686" y="164">인코더 등급을 여기에 몰아준다.</text>

  <text class="ta" x="686" y="208">2 — 팔꿈치를 만드는 축</text>
  <text class="tm" x="686" y="230">J3 롤 + J4 피치. 상완 롤이 위빙 평면을 돌려주고,</text>
  <text class="tm" x="686" y="248">팔꿈치 피치가 도달거리를 접는다.</text>

  <text class="ta" x="686" y="292">3 — 자세를 만드는 손목</text>
  <text class="tm" x="686" y="314">J5 롤 + J6 피치 + J7 롤. 세 축이 한 점에서 만나는</text>
  <text class="tm" x="686" y="332">구면 손목이라 자세와 위치가 분리된다. 레버가 짧아</text>
  <text class="tm" x="686" y="350">싼 인코더를 써도 오차 기여가 작다.</text>

  <rect class="fa" x="686" y="376" width="374" height="76"/>
  <text class="ta" x="704" y="400">여유 1축이 4G 를 산다</text>
  <text class="tm" x="704" y="420">6축이면 하향→상향 전환 경로에 손목 특이점이 놓인다.</text>
  <text class="tm" x="704" y="438">7축은 그 경로를 우회할 여유를 남긴다 — 수용 시험 4d.</text>
'''
B["U_7축위상"] = {"vb": "0 0 1100 486", "body": U}


# ══════════════ 도면 V — 공진 포락선 ══════════════
E, K_j, m_tip = 70e3, 2.2e4, 3.70
LL2, LL3, LL4 = 430., 455., 350.


def I_(D, t):
    return math.pi/64*(D**4-(D-2*t)**4)


def stiff(a, D2, D3, t=3.):
    """어깨 기준 도달 a mm 에서의 TCP 횡강성 [N/mm]."""
    s = a/(LL2+LL3+LL4)
    x2, x3 = LL2*s, (LL2+LL3)*s
    c = (a**3-(a-x2)**3)/(3*E*I_(D2, t)) + ((a-x2)**3-(a-x3)**3)/(3*E*I_(D3, t))
    for x, K in ((0, K_j), (x2, K_j), (x3, K_j*0.6)):
        c += ((a-x)/1000.)**2/K/1000.
    return 1/c


def fn(a, D2, D3):
    return math.sqrt(stiff(a, D2, D3)*1000/m_tip)/(2*math.pi)


X0, X1, Y0, Y1 = 300, 1000, 150, 400          # 플롯 박스
RMIN, RMAX, FMIN, FMAX = 650., 1300., 8., 60.
px = lambda r: X0+(r-RMIN)/(RMAX-RMIN)*(X1-X0)
py = lambda f: Y1-(f-FMIN)/(FMAX-FMIN)*(Y1-Y0)

curves = [(60., 55., "hot", "Ø60/Ø55 — FARO 비율 그대로"),
          (70., 60., "ln", "Ø70/Ø60"),
          (80., 70., "ln", "Ø80/Ø70"),
          (85., 75., "acc", "Ø85/Ø75 — 채택")]
paths = []
for D2, D3, cls, lab in curves:
    pts = " ".join(f"{px(r):.1f},{py(fn(r, D2, D3)):.1f}"
                   for r in [650+i*32.5 for i in range(21)])
    w = 2.8 if cls == "acc" else (2.2 if cls == "hot" else 1.4)
    paths.append(f'<polyline class="{cls}" points="{pts}" stroke-width="{w}"/>')

LEGX, LEGY = 690, 172
for i, (D2, D3, cls, lab) in enumerate(curves):
    y = LEGY+i*24
    w = 2.8 if cls == "acc" else (2.2 if cls == "hot" else 1.4)
    tc = {"acc": "ta", "hot": "th"}.get(cls, "tm")
    paths.append(f'<line class="{cls}" x1="{LEGX}" y1="{y}" x2="{LEGX+34}" y2="{y}" stroke-width="{w}"/>'
                 f'<text class="{tc}" x="{LEGX+46}" y="{y+4}">{lab}</text>')

grid = "".join(f'<line class="ln-t" x1="{px(r)}" y1="{Y0}" x2="{px(r)}" y2="{Y1}"/>'
               f'<text class="tm" x="{px(r)}" y="{Y1+20}" text-anchor="middle">{int(r)}</text>'
               for r in [700, 800, 900, 1000, 1100, 1200, 1300])
grid += "".join(f'<line class="ln-t" x1="{X0}" y1="{py(f)}" x2="{X1}" y2="{py(f)}"/>'
                f'<text class="tm" x="{X0-10}" y="{py(f)+4}" text-anchor="end">{f}</text>'
                for f in [10, 20, 30, 40, 50])

V = f'''
  <text class="tb" x="40" y="34">위빙 대역 공진이 작업 반경을 자른다</text>
  <text class="tm" x="40" y="56">손목 이후 이동질량 3.70 kg — FARO 표준 프로브 0.2 kg 자리에 실물 CO2 토치와 마이크로 스테이지가 들어간 값이다.</text>
  <text class="tm" x="40" y="74">기준선 21 Hz 는 위빙 사양 0.5~3 Hz 에서 weave_params.extract() 진폭 오차 2 % 로 역산한 값 — 결정 근거 문서 §1.</text>

  <rect class="fh" x="{X0}" y="{py(21.)}" width="{X1-X0}" height="{Y1-py(21.)}" opacity="0.55"/>
  {grid}
  <line class="hot" x1="{X0}" y1="{py(21.)}" x2="{X1}" y2="{py(21.)}" stroke-dasharray="7 5"/>
  <text class="th" x="{X0+10}" y="{py(21.)-9}">수용 기준 21 Hz</text>
  <text class="th" x="{X0+10}" y="{py(21.)+20}">아래는 위빙 대역이 공진에 물린다</text>
  {"".join(paths)}
  <rect class="ln-t fn" x="{X0}" y="{Y0}" width="{X1-X0}" height="{Y1-Y0}"/>
  <text class="tm" x="{(X0+X1)/2}" y="{Y1+44}" text-anchor="middle">완전신장 도달거리 [mm] · 어깨 J2 기준</text>
  <text class="tm" x="{X0-10}" y="{Y0-14}" text-anchor="end">1차 공진 [Hz]</text>

  <circle class="fhot" cx="{px(1235.)}" cy="{py(fn(1235., 85., 75.))}" r="7"/>
  <text class="ta" x="{px(1235.)-16}" y="{py(fn(1235., 85., 75.))-38}" text-anchor="end">채택점 1235 mm · 21.3 Hz</text>
  <line class="acc-t" x1="{px(1235.)-8}" y1="{py(fn(1235., 85., 75.))-32}" x2="{px(1235.)-2}" y2="{py(fn(1235., 85., 75.))-10}"/>

  <circle class="fhot" cx="{px(1235.)}" cy="{py(fn(1235., 60., 55.))}" r="7"/>
  <text class="th" x="{px(1235.)-16}" y="{py(fn(1235., 60., 55.))-16}" text-anchor="end">12.6 Hz · 실격</text>

  <text class="ta" x="40" y="486">FARO 의 단면은 정확도가 정했고, 우리 단면은 위빙 대역이 정한다.</text>
  <text class="tm" x="40" y="508">벽두께를 t3 으로 통일해 지름만 비교했다. FARO 비율 Ø60 은 완전신장에서 12.6 Hz — 3 Hz 위빙의 4배가 채 안 된다. Ø85 라야 겨우 기준선에 닿는다.</text>
'''
B["V_공진포락선"] = {"vb": "0 0 1120 528", "body": V}


# ══════════════ 도면 W — 전체 조립 ══════════════
S2 = 0.30
FLOOR = 560
b1 = (250, 286)                                  # J1 · 삼각대 헤드
b2 = (b1[0], b1[1]-200*S2)
c2, c3, c4 = 34, -33, -62
b4 = (b2[0]+430*S2*math.cos(math.radians(c2)), b2[1]-430*S2*math.sin(math.radians(c2)))
b6 = (b4[0]+455*S2*math.cos(math.radians(c3)), b4[1]-455*S2*math.sin(math.radians(c3)))
bT = (b6[0]+350*S2*math.cos(math.radians(c4)), b6[1]-350*S2*math.sin(math.radians(c4)))
BENCH = round(bT[1])                             # 모재 상면 = TCP 높이

W = f'''
  <text class="tb" x="40" y="34">전체 조립 — 측면</text>
  <text class="tm" x="40" y="56">청록 = 계측 경로, 주황 = 용접 전류. 파워케이블은 암에 닿지 않고 별도 스탠드로 빠진다 — §6 의 실격 요인 1번.</text>

  {ground(60, 1010, FLOOR)}

  <line class="ln-b" x1="{b1[0]}" y1="{b1[1]+8}" x2="{b1[0]-88}" y2="{FLOOR}"/>
  <line class="ln-b" x1="{b1[0]}" y1="{b1[1]+8}" x2="{b1[0]+88}" y2="{FLOOR}"/>
  <line class="ln-d" x1="{b1[0]}" y1="{b1[1]+8}" x2="{b1[0]+34}" y2="{FLOOR}"/>
  <rect class="ln-b fp" x="{b1[0]-34}" y="{b1[1]-8}" width="68" height="22"/>
  {roll(*b1, 0, 15)}
  <line class="ln-c" x1="{b1[0]}" y1="{b1[1]-30}" x2="{b1[0]}" y2="{b2[1]-26}"/>

  {bar(*b2, *b4, 16)}{bar(*b6, *b4, 14)}
  {pitch(*b2, 14)}{pitch(*b4, 13)}{pitch(*b6, 11)}
  <path class="acc-t" d="M {b2[0]-34} {b2[1]-34} L {b2[0]-34} {b2[1]+14} L {b2[0]-4} {b2[1]+14}"/>
  <path class="acc-t" d="M {b4[0]-28} {b4[1]-30} L {b4[0]-28} {b4[1]+8}"/>

  <g transform="translate({b6[0]:.1f},{b6[1]:.1f}) rotate(-28)">
    <rect class="ln-b fp" x="-31" y="8" width="62" height="17"/>
    <rect class="acc-t fn" x="-25" y="19" width="50" height="5"/>
    <rect class="ln-b fp" x="-28" y="25" width="56" height="16"/>
    <rect class="acc-t fn" x="-22" y="36" width="44" height="5"/>
    <rect class="hot" x="-17" y="41" width="34" height="14" style="fill:url(#hxh);stroke-width:2.2"/>
    <rect class="ln-b fp" x="-12" y="55" width="24" height="34"/>
    <polygon class="ln-b fp" points="-12,89 12,89 8,103 -8,103"/>
  </g>
  <circle class="fhot" cx="{bT[0]:.1f}" cy="{bT[1]:.1f}" r="6"/>

  <rect class="ln-b" x="400" y="{BENCH}" width="260" height="13" style="fill:url(#hx)"/>
  <line class="ln-b" x1="420" y1="{BENCH+13}" x2="420" y2="{FLOOR}"/>
  <line class="ln-b" x1="640" y1="{BENCH+13}" x2="640" y2="{FLOOR}"/>
  <rect class="ln-b fp" x="634" y="{BENCH-13}" width="24" height="24"/>
  <line class="ln-b" x1="658" y1="{BENCH}" x2="724" y2="{BENCH}"/>
  <line class="ln-b" x1="724" y1="{BENCH}" x2="724" y2="{BENCH+9}"/>
  <g class="ln-b"><line x1="711" y1="{BENCH+9}" x2="737" y2="{BENCH+9}"/>
  <line x1="716" y1="{BENCH+17}" x2="732" y2="{BENCH+17}"/>
  <line x1="721" y1="{BENCH+25}" x2="727" y2="{BENCH+25}"/></g>

  <line class="ln-b" x1="900" y1="{FLOOR}" x2="900" y2="134"/>
  <line class="ln-b" x1="846" y1="134" x2="954" y2="134"/>
  <rect class="ln-b fp" x="876" y="134" width="48" height="34"/>
  <path class="hot-t" d="M 900 168 C 884 300 700 336 {b6[0]+18:.1f} {b6[1]+14:.1f}"/>
  <text class="th" x="856" y="212" text-anchor="end">파워케이블은 밸런서가 받는다</text>
  <text class="tm" x="856" y="230" text-anchor="end">팁 측력 10 N → TCP 152 µm</text>

  <text class="tm" x="{b2[0]-48}" y="{b2[1]+4}" text-anchor="end">J2</text>
  <text class="tm" x="{b4[0]-40}" y="{b4[1]-32}" text-anchor="end">J4</text>
  <text class="tm" x="{b6[0]-30:.1f}" y="{b6[1]+28:.1f}" text-anchor="end">J6·J7</text>
  <text class="tm" x="400" y="{FLOOR+34}">모재 상면 · 바닥에서 800</text>

  {balloon(120, 520, 186, 520, 1)}
  {balloon(120, 372, b1[0]-40, b1[1]+2, 2)}
  {balloon(120, 244, b2[0]-40, b2[1]-6, 3)}
  {balloon(256, 128, (b2[0]+b4[0])/2+4, (b2[1]+b4[1])/2-12, 4)}
  {balloon(404, 108, b4[0]+2, b4[1]-30, 5)}
  {balloon(560, 132, (b4[0]+b6[0])/2+2, (b4[1]+b6[1])/2-10, 6)}
  {balloon(604, 226, b6[0]+14, b6[1]-4, 7)}
  {balloon(626, 302, bT[0]+14, bT[1]-46, 8)}
  {balloon(1006, 150, 958, 146, 9)}
  {balloon(806, 470, 736, BENCH+18, 10)}
'''
B["W_전체조립"] = {"vb": "0 0 1060 620", "body": W}


# ══════════════ 도면 X — 무영장력 중력 보상 ══════════════
PX, PY, RL = 250, 330, 200                       # 피벗 · 링크 길이(px)
phi = 52
LX, LY = PX+RL*math.cos(math.radians(phi)), PY-RL*math.sin(math.radians(phi))
AX, AY = PX, PY-118                              # 앵커: 피벗 바로 위 a
BX, BY = PX+96*math.cos(math.radians(phi)), PY-96*math.sin(math.radians(phi))
coil = " ".join(f"{AX+(BX-AX)*i/14+(10 if i % 2 else -10)*math.cos(math.radians(phi)):.1f},"
                f"{AY+(BY-AY)*i/14+(10 if i % 2 else -10)*math.sin(math.radians(phi)):.1f}"
                for i in range(1, 14))

# 잔여 불균형 곡선
CX0, CX1, CY0, CY1 = 640, 1030, 150, 358
T = 50.4
qx = lambda d: CX0+(d-30)/120*(CX1-CX0)
qy = lambda t: CY1-t/T*(CY1-CY0)
none_ = " ".join(f"{qx(d):.1f},{qy(T*math.sin(math.radians(d))):.1f}" for d in range(30, 151, 5))
const = " ".join(f"{qx(d):.1f},{qy(abs(T*math.sin(math.radians(d))-0.75*T)):.1f}" for d in range(30, 151, 5))
zero_ = f"{qx(30)},{qy(0)} {qx(150)},{qy(0)}"

X = f'''
  <text class="tb" x="40" y="34">무영장력 기하 — sin 을 정확히 내는 유일한 스프링</text>
  <text class="tm" x="40" y="56">중력 토크는 m·g·L·sinφ 인데 선형 토션 스프링은 직선이라 한 점에서만 맞는다. 고정점을 피벗 바로 위에 두면 스프링 토크도 sinφ 가 된다.</text>

  {ground(140, 360, 400)}
  <rect class="ln-b fp" x="{PX-26}" y="330" width="52" height="70"/>
  <line class="ln-c" x1="{PX}" y1="{PY+40}" x2="{PX}" y2="{AY-40}"/>
  <line class="ln-c" x1="{PX-40}" y1="{PY}" x2="{PX+250}" y2="{PY}"/>
  {bar(PX, PY, LX, LY, 16)}
  {pitch(PX, PY, 14)}
  <circle class="ln-b fp" cx="{AX}" cy="{AY}" r="6"/>
  <circle class="ln-b fp" cx="{BX:.1f}" cy="{BY:.1f}" r="6"/>
  <polyline class="acc" points="{AX},{AY} {coil} {BX:.1f},{BY:.1f}"/>
  <path class="ln-d" d="M {PX+66} {PY} A 66 66 0 0 0 {PX+66*math.cos(math.radians(phi)):.1f} {PY-66*math.sin(math.radians(phi)):.1f}" marker-end="url(#am)"/>
  <text class="tm" x="{PX+76}" y="{PY-16}">φ</text>
  <line class="ln-d" x1="{PX-50}" y1="{PY}" x2="{PX-50}" y2="{AY}" marker-start="url(#am)" marker-end="url(#am)"/>
  <text class="tm" x="{PX-58}" y="{(PY+AY)/2+4}" text-anchor="end">a</text>
  <line class="ln-d" x1="{PX+20}" y1="{PY+22}" x2="{BX+20:.1f}" y2="{BY+22:.1f}" marker-start="url(#am)" marker-end="url(#am)"/>
  <text class="tm" x="{(PX+BX)/2+26:.1f}" y="{(PY+BY)/2+40:.1f}">b</text>
  <text class="tm" x="{(AX+BX)/2-16:.1f}" y="{(AY+BY)/2-14:.1f}" text-anchor="end">k</text>
  <circle class="fhot" cx="{LX:.1f}" cy="{LY:.1f}" r="7"/>
  <line class="hot" x1="{LX:.1f}" y1="{LY+8:.1f}" x2="{LX:.1f}" y2="{LY+66:.1f}" marker-end="url(#ah)"/>
  <text class="th" x="{LX+12:.1f}" y="{LY+48:.1f}">m·g</text>
  <text class="ta" x="40" y="446">τ_스프링 = k·a·b·sinφ   ≡   τ_중력 = m·g·L·sinφ</text>
  <text class="tm" x="40" y="466">자유장 0 인 스프링만 성립한다. 실물은 인장 스프링 + 케이블·풀리로 등가 무영장력을 만든다.</text>
  <rect class="fa" x="40" y="88" width="500" height="72"/>
  <text class="ta" x="62" y="112">J2 어깨  T = 50.4 N·m   a 150 · b 120 → k 2,800 N/m · 최대 538 N</text>
  <text class="ta" x="62" y="134">J4 팔꿈치 T = 22.8 N·m   a 90 · b 80 → k 3,163 N/m · 최대 381 N</text>
  <text class="tm" x="62" y="154">스프링 하중은 계측 베어링을 우회해 외측 슬리브로 흘린다 — §4.</text>

  <line class="ln-t" x1="580" y1="86" x2="580" y2="486"/>
  <text class="ta" x="{CX0}" y="112">작업 범위 φ = 30°~150° 잔여 불균형 [N·m]</text>
  <rect class="ln-t fn" x="{CX0}" y="{CY0}" width="{CX1-CX0}" height="{CY1-CY0}"/>
  <polyline class="hot" points="{none_}"/>
  <polyline class="ln" points="{const}" stroke-dasharray="7 4"/>
  <polyline class="acc" points="{zero_}" stroke-width="3"/>
  <text class="th" x="{qx(90)}" y="{qy(T)-12}" text-anchor="middle">보상 없음 · 최대 50.4</text>
  <text class="tm" x="{qx(90)}" y="{qy(0.25*T)-12}" text-anchor="middle">정력 장치 · 최대 12.6</text>
  <text class="ta" x="{qx(34)}" y="{qy(0)-12}">무영장력 · 0.0</text>
  <text class="tm" x="{CX0}" y="{CY1+22}">30°</text>
  <text class="tm" x="{(CX0+CX1)/2}" y="{CY1+22}" text-anchor="middle">90°</text>
  <text class="tm" x="{CX1}" y="{CY1+22}" text-anchor="end">150°</text>
  <text class="tm" x="{CX0}" y="{CY1+58}">잔여 불균형은 용접사의 손이 받는다. 12.6 N·m 는</text>
  <text class="tm" x="{CX0}" y="{CY1+76}">팁 환산 10.2 N — 시연 자세를 바꿀 만한 크기다.</text>
'''
B["X_무영장력"] = {"vb": "0 0 1080 500", "body": X}


# ══════════════ 도면 Y — 말단 상세 ══════════════
Y = '''
  <text class="tb" x="40" y="34">말단 상세 — 손목에서 아크까지</text>
  <text class="tm" x="40" y="56">Scale 1:2 · 단위 mm. 계측 경로(청록)와 용접 전류 경로(주황)가 G10 에서 완전히 끊긴다.</text>

  <rect class="ln-b fp" x="150" y="96" width="46" height="54"/>
  <text class="tm" x="206" y="118">전완 Ø75×t3</text>
  <circle class="ln-b fp" cx="173" cy="176" r="26"/>
  <circle class="acc fa" cx="173" cy="176" r="14"/>
  <text class="ta" x="120" y="180" text-anchor="end">J6</text>
  <circle class="ln-b fp" cx="173" cy="248" r="22"/>
  <circle class="acc fa" cx="173" cy="248" r="11"/>
  <text class="ta" x="126" y="252" text-anchor="end">J7</text>
  <line class="ln-b" x1="173" y1="202" x2="173" y2="226"/>

  <g transform="translate(173,270)">
    <rect class="ln-b fp" x="-72" y="0" width="144" height="34"/>
    <rect class="acc-t fn" x="-62" y="24" width="124" height="8"/>
    <text class="ta" x="86" y="22">마이크로 X</text>
    <rect class="ln-b fp" x="-64" y="34" width="128" height="32"/>
    <rect class="acc-t fn" x="-54" y="56" width="108" height="8"/>
    <text class="ta" x="86" y="58">마이크로 Y · 위빙 전담</text>
    <text class="tm" x="86" y="76">크로스롤러 ±30, 무씰, 마찰 ≤0.10 N</text>

    <rect class="hot" x="-44" y="66" width="88" height="38" style="fill:url(#hxh);stroke-width:2.8"/>
    <text class="th" x="86" y="94">G10 절연 블록</text>
    <text class="tm" x="86" y="112">100~300 A 를 여기서 끊는다</text>

    <rect class="ln-b fp" x="-30" y="104" width="60" height="42"/>
    <text class="tm" x="86" y="132">토치 클램프 · 슬립 방지 핀</text>
    <rect class="acc fa" x="30" y="140" width="52" height="22"/>
    <text class="ta" x="88" y="157">IMU · ICM-42688-P</text>

    <rect class="ln-b fp" x="-26" y="146" width="52" height="150"/>
    <polygon class="ln-b fp" points="-26,296 26,296 18,336 -18,336"/>
    <circle class="fhot" cx="0" cy="352" r="9"/>
    <text class="th" x="24" y="358">아크</text>
  </g>

  <line class="ln-b" x1="60" y1="640" x2="500" y2="640"/>
  <rect class="ln-b" x="60" y="640" width="440" height="16" style="fill:url(#hx)"/>
  <text class="tm" x="60" y="682">모재</text>
  <rect class="ln-b fp" x="430" y="628" width="26" height="26"/>
  <line class="ln-b" x1="456" y1="640" x2="530" y2="640"/>
  <line class="ln-b" x1="530" y1="640" x2="530" y2="650"/>
  <g class="ln-b"><line x1="516" y1="650" x2="544" y2="650"/>
  <line x1="521" y1="658" x2="539" y2="658"/><line x1="526" y1="666" x2="534" y2="666"/></g>
  <text class="tm" x="556" y="646">접지 클램프 — 반드시 모재에</text>

  <path class="hot-t" stroke-dasharray="7 5" d="M 443 632 L 200 632 L 180 630 L 176 570 L 176 420"
        marker-end="url(#ah)"/>
  <text class="th" x="250" y="676">전류는 모재로만 돌아간다</text>
  <line class="hot-x" x1="137" y1="340" x2="209" y2="370"/>
  <line class="hot-x" x1="209" y1="340" x2="137" y2="370"/>
  <text class="th" x="122" y="360" text-anchor="end">여기서 끊긴다</text>

  <line class="ln-t" x1="600" y1="86" x2="600" y2="700"/>
  <text class="ta" x="640" y="112">왜 마이크로 스테이지가 관절 암 안쪽이 아니라 끝에 붙나</text>
  <text class="tm" x="640" y="136">위빙 평면은 심에 수직인 평면인데, 손목 뒤에 달면 J5·J6·J7 자세에</text>
  <text class="tm" x="640" y="154">따라 스테이지 축이 그 평면을 벗어난다. 토치에 직결하면 손목이</text>
  <text class="tm" x="640" y="172">돌아갈 때 스테이지도 같이 돌아 평면이 자동으로 맞는다 —</text>
  <text class="tm" x="640" y="190">인덱싱 마운트가 필요 없다.</text>

  <text class="ta" x="640" y="236">왜 절연이 마이크로 스테이지 아래인가</text>
  <text class="tm" x="640" y="260">G10 을 손목 위에 두면 마이크로 스테이지의 크로스롤러가 전류</text>
  <text class="tm" x="640" y="278">경로에 남는다. 구름 접촉으로 흐르는 수백 A 는 레이스에 아크</text>
  <text class="tm" x="640" y="296">피팅을 만들고, 그러면 마찰 0.10 N 사양이 먼저 깨진다.</text>

  <text class="ta" x="640" y="342">스패터 · 복사열</text>
  <text class="tm" x="640" y="366">4G 상향에서만 스테이지가 아크 41° 원뿔 안에 들어온다. 실드는</text>
  <text class="tm" x="640" y="384">고정부에 붙여 이동질량 1.8 kg 에 아무것도 더하지 않는다.</text>
  <text class="tm" x="640" y="402">스케일 리드헤드는 세라믹 페이퍼로 감싸고 양압 퍼지를 건다.</text>

  <rect class="fa" x="640" y="436" width="400" height="112"/>
  <text class="ta" x="658" y="462">이동질량 예산 ≤ 1.8 kg</text>
  <text class="tm" x="658" y="484">토치 헤드 0.85~1.10 + 클램프·G10 0.30~0.45 + IMU 0.02</text>
  <text class="tm" x="658" y="502">+ 상부 테이블 0.25. 케이블은 J6 고정부에서 클램프하고</text>
  <text class="tm" x="658" y="520">서비스 루프를 남긴다 — 위빙축에서 드래그를 제거한다.</text>
'''
B["Y_말단상세"] = {"vb": "0 0 1080 706", "body": Y}


json.dump(B, open(os.path.join(HERE, "_bodies3.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("_bodies3.json:", ", ".join(B))
