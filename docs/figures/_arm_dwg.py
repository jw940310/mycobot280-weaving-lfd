#!/usr/bin/env python3
"""토치 계측 암 문서용 도면 U·V·W·X·Y 를 _bodies3.json 에 만든다.

도면 X(힌지 안 머신드 코일)의 치수는 _cam.json 에서 읽는다 — 스프링 리본은
build_cad.py 가 중력 토크에서 역산하므로 도면에 손으로 적지 않는다.

도면 V(공진 포락선)의 곡선은 그림용 근사가 아니라 본문 계산과 같은
캔틸레버 식에서 그대로 뽑는다. 숫자를 고치려면 stiff() 를 고친다.
"""
import json, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
CAM = json.load(open(os.path.join(HERE, "_cam.json"), encoding="utf-8"))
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
L1, L2, L3, L4 = 200*S, 430*S, 455*S, 408.3*S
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
E, K_j, m_tip = 70e3, 2.2e4, 3.70   # 보수 모델 — 손목 이후 질량 전체를 TCP 에 집중
LL2, LL3, LL4 = 430., 455., 408.3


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
  <text class="tm" x="40" y="56">손목 이후 질량 예산 3.70 kg — FARO 표준 프로브 0.2 kg 자리에 Lincoln Magnum PRO 550(K2655-2)이 들어간 값이다. REV 2 실측은 2.70 kg 이라 여유가 있다.</text>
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

  <circle class="fhot" cx="{px(1246.)}" cy="{py(fn(1246., 85., 75.))}" r="7"/>
  <text class="ta" x="{px(1235.)-16}" y="{py(fn(1246., 85., 75.))-38}" text-anchor="end">사용 반경 1,246 mm · 21.0 Hz</text>
  <line class="acc-t" x1="{px(1235.)-8}" y1="{py(fn(1246., 85., 75.))-32}" x2="{px(1235.)-2}" y2="{py(fn(1246., 85., 75.))-10}"/>

  <circle class="fhot" cx="{px(1246.)}" cy="{py(fn(1246., 60., 55.))}" r="7"/>
  <text class="th" x="{px(1235.)-16}" y="{py(fn(1246., 60., 55.))-16}" text-anchor="end">12.4 Hz · 실격</text>

  <text class="ta" x="40" y="486">FARO 의 단면은 정확도가 정했고, 우리 단면은 위빙 대역이 정한다.</text>
  <text class="tm" x="40" y="508">벽두께를 t3 으로 통일해 지름만 비교했다. FARO 비율 Ø60 은 12.4 Hz — 3 Hz 위빙의 4배가 채 안 된다. Ø85 라야 기준선에 닿고, 그 교점 1,246 mm 가 곧 사용 반경이다(기계적 도달은 1,293).</text>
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
# 건튜브 중심선 (그룹 로컬) — R136.5 × 60° + 직선 114.7 을 S2 로 축소
_wp = [(-27.0, 93.0)]
for _k in range(1, 13):
    _a = math.radians(60)*_k/12
    _wp.append((14.0-41.0*math.cos(_a), 93.0+41.0*math.sin(_a)))
_wp.append((_wp[-1][0]+34.0*math.sin(math.radians(60)),
            _wp[-1][1]+34.0*math.cos(math.radians(60))))
_wneck = " ".join(f"{x:.1f},{y:.1f}" for x, y in _wp)
_ca, _sa = math.cos(math.radians(-28)), math.sin(math.radians(-28))
bT = (b6[0]+_wp[-1][0]*_ca-_wp[-1][1]*_sa,       # 노즐 팁 = 실제 TCP
      b6[1]+_wp[-1][0]*_sa+_wp[-1][1]*_ca)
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
    <rect class="ln-b fp" x="-33" y="21" width="12" height="72"/>
    <rect class="ln-b fp" x="-35" y="56" width="16" height="32"/>
    <polyline class="tb-o" points="{_wneck}" stroke-width="6"/>
    <polyline class="tb-i" points="{_wneck}" stroke-width="3.4"/>
    <rect class="ln-b fp" x="-31" y="8" width="62" height="17"/>
    <rect class="acc-t fn" x="-25" y="19" width="50" height="5"/>
    <rect class="ln-b fp" x="-28" y="25" width="56" height="16"/>
    <rect class="acc-t fn" x="-22" y="36" width="44" height="5"/>
    <rect class="hot" x="-17" y="41" width="34" height="14" style="fill:url(#hxh);stroke-width:2.2"/>
    <rect class="ln-b fp" x="-31" y="55" width="35" height="8"/>
  </g>
  <circle class="fhot" cx="{bT[0]:.1f}" cy="{bT[1]:.1f}" r="6"/>
  <text class="tm" x="{b6[0]-46:.0f}" y="{b6[1]+66:.0f}" text-anchor="end">K2655-2</text>
  <text class="tm" x="{b6[0]-46:.0f}" y="{b6[1]+82:.0f}" text-anchor="end">오프셋 90</text>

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


# ══════════════ 도면 X — 힌지 안 머신드 코일 ══════════════
# 관절축을 따라 자른 반단면. 카운터밸런스가 어디까지 관절 안에 들어가는지가
# 이 도면의 전부다 — REV 2·3 이 밖에 매달았던 것을 여기 담았다.
J2C = CAM["J2"]
_cA = [88, 66, 50, 32]                        # CART_A [OD, L, 샤프트OD, 보어]
SS = 2.35                                     # px/mm
_z = lambda v: 128 + SS * (v + 47)            # 관절축 (+ = 챔버 쪽)
_r = lambda v: 356 - SS * v                   # 반경 (위쪽 반단면)


def _bx(z0, z1, r0, r1, cls="ln-b fp"):
    return (f'<rect class="{cls}" x="{_z(z0):.1f}" y="{_r(r1):.1f}" '
            f'width="{SS*(z1-z0):.1f}" height="{SS*(r1-r0):.1f}"/>')


def _lead(zt, rt, tx, ty, label, anchor="middle", cls="tm"):
    return (f'<line class="ln-t" x1="{_z(zt):.1f}" y1="{_r(rt):.1f}" x2="{tx}" y2="{ty+5}"/>'
            f'<circle class="fi" cx="{_z(zt):.1f}" cy="{_r(rt):.1f}" r="2.5"/>'
            f'<text class="{cls}" x="{tx}" y="{ty}" text-anchor="{anchor}">{label}</text>')


_ax, _od, _id = J2C["ax"], J2C["od"], J2C["id"]
_pl = _cA[1] / 2                                   # 조정 플레이트 밑면 = 챔버 턱
_sp = _pl + 10                                     # 스프링 아래 링 밑면
_tp = _sp + 16 + _ax                               # 스프링 위끝
_cv = _tp + 9                                      # 커버
_ar = _cA[3] - 2                                   # 아버 지름
_rib = "".join(_bx(_sp + 8 + i * (_ax / 9), _sp + 8 + i * (_ax / 9) + _ax / 20,
                   _id / 2, _od / 2, "ln facc") for i in range(9))

X = f"""
  <text class="tb" x="40" y="34">힌지 안 머신드 코일 — 몸체 밖으로 나오는 부재가 없다</text>
  <text class="tm" x="40" y="56">J2 관절축을 따라 자른 반단면. 스프링은 축과 <tspan font-weight="600">동축</tspan>으로 소켓 챔버 안에 있고, 토크는 중공 샤프트를 관통한 아버가 요크로 직접 넘긴다 (US 6,904,691).</text>

  {_bx(-47, -33, 0, 40)}
  {_bx(-33, 33, 0, _cA[0]/2)}
  {_bx(33, 141, 54, 60)}
  {_bx(141, 155, 54, 64)}
  {_bx(_pl, _pl+10, 35.5, 53.5)}
  {_bx(_sp, _sp+8, _id/2, _od/2, "ln-b facc")}
  {_bx(_tp-8, _tp, _id/2, _od/2, "ln-b facc")}
  {_rib}
  {_bx(-41, 51, _cA[3]/2, _cA[2]/2, "ln fm")}
  {_bx(-47, _tp+8, 0, _ar/2, "ln-b fp")}
  {_bx(_tp, _tp+8, 0, 50, "ln-b fp")}
  {_bx(_cv, _cv+7, 0, 62)}
  <line class="ln-c" x1="{_z(-58):.1f}" y1="{_r(0)}" x2="{_z(172):.1f}" y2="{_r(0)}"/>

  <line class="ln-d" x1="{_z(33):.1f}" y1="{_r(70):.1f}" x2="{_z(155):.1f}" y2="{_r(70):.1f}" marker-start="url(#am)" marker-end="url(#am)"/>
  <text class="tm" x="{_z(94):.1f}" y="{_r(73):.1f}" text-anchor="middle">스프링 챔버 122</text>

  {_lead(-40, 30, _z(-40), _r(90), "요크")}
  {_lead(0, 40, _z(6), _r(66), "카트리지")}
  {_lead(_sp+40, (_id+_od)/4, _z(_sp+40), _r(98), f'머신드 코일 · 리본 t {J2C["t"]:.1f} × b {J2C["b"]:.1f}', cls="ta")}
  <text class="tm" x="{_z(_sp+40):.1f}" y="{_r(90):.1f}" text-anchor="middle">Ø{_id:.0f}/Ø{_od:.0f} × {_ax:.0f} · {J2C["n"]:.1f}감김 · 마레이징 300</text>
  {_lead(_pl+5, 44, _z(_pl-10), 392, "조정 플레이트", anchor="end")}
  {_lead(24, 12, _z(30), 418, f"아버 Ø{_ar:.0f} — 중공 샤프트 안")}
  {_lead(_tp+4, 24, _z(_tp+6), 392, "구동 플랜지")}
  {_lead(_cv+3, 46, _z(_cv+14), 418, "커버", anchor="start")}

  <text class="ta" x="40" y="462">하중경로: 스프링 → 아버 → 요크. <tspan font-weight="600">계측 베어링과 인코더를 지나지 않는다.</tspan></text>
  <text class="tm" x="40" y="484">고정측 반력은 챔버 턱에 볼트로 앉은 조정 플레이트가 받고, 그 원호 슬롯 + 접선 나사가 와인드업 {J2C["wind_p"]*57.2958:.0f}° 를 만든다 — 특허가 남긴 유일한 조정 자유도다.</text>

  <line class="ln-t" x1="742" y1="86" x2="742" y2="424"/>
  <text class="ta" x="774" y="112">팔 단면 — 관절축에서 본 것</text>
  <circle class="ln-b fn" cx="852" cy="196" r="62"/>
  <circle class="ln-b facc" cx="852" cy="196" r="32"/>
  <text class="tm" x="852" y="278" text-anchor="middle">REV 2·3 — 팔 폭 165 mm</text>
  <text class="ta" x="948" y="188">REV 5</text>
  <text class="ta" x="948" y="208">Ø85 그대로</text>
  <text class="tm" x="774" y="312">시브 암(축 뒤 148) · 튜브 옆 스프링 팩 ·</text>
  <text class="tm" x="774" y="332">케이블 앵커가 모두 없어졌다. 어깨 소켓은</text>
  <text class="tm" x="774" y="352">축 방향으로 122 mm 자라지만, REV 5 에서</text>
  <text class="tm" x="774" y="372">챔버가 카트리지 Ø88 <tspan font-weight="600">안</tspan>으로 들어가</text>
  <text class="tm" x="774" y="392">소켓 지름이 128 → 108 mm 로 얇아졌다.</text>
  <text class="th" x="774" y="426">대가는 잔여 — 팁에 {J2C["res_fit"]/1.209:.1f} N 이 남는다 (§4).</text>
"""
B["X_힌지코일"] = {"vb": "0 0 1080 506", "body": X}


# ══════════════ 도면 Y — 말단 상세 (K2655-2) ══════════════
SY = 0.78                                  # px/mm
WX, WY = 372.0, 132.0                       # 손목 중심 (J6)
def gz(z):                                  # 토치 프레임 z → 도면 y
    return WY + (97.0 + z)*SY
BX = WX - 90.0*SY                           # 배럴 축 (오프셋 90)

# 건튜브 중심선 — R136.5 × 60° 원호 + 직선 114.7
_pts = [(0.0, 128.3)]
for k in range(1, 13):
    a = math.radians(60)*k/12
    _pts.append((136.5-136.5*math.cos(a), 128.3+136.5*math.sin(a)))
_d = (math.sin(math.radians(60)), math.cos(math.radians(60)))
_pts.append((_pts[-1][0]+114.7*_d[0], _pts[-1][1]+114.7*_d[1]))
NECK = [(BX+x*SY, gz(z)) for x, z in _pts]
TIPX, TIPY = NECK[-1]
_neck_d = " ".join(f"{x:.1f},{y:.1f}" for x, y in NECK)

Y = f'''
  <text class="tb" x="40" y="34">말단 상세 — 손목에서 아크까지 · Lincoln Magnum PRO 550 (K2655-2)</text>
  <text class="tm" x="40" y="56">Scale 1:1.28 · 단위 mm. 형상은 docs/K2655-2.STEP 실측이다 — 배럴 Ø36.2, 건튜브 Ø19.05 가 R136.5 로 60° 꺾인다(KP2869-60).</text>
  <text class="tm" x="40" y="74">계측 경로(청록)와 용접 전류(주황)가 G10 에서 끊긴다. 배럴 축은 J7 축에서 90 mm 옆 — 그래야 손잡이·후단이 전완을 비껴간다.</text>
  <text class="tm" x="40" y="92">칼라는 손 <tspan font-weight="600">뒤</tspan> 맨살 원통(z −65~−15, Ø36.33)을 문다. 트리거 하우징 Ø62 를 무는 설계는 조립 자체가 불가능하다.</text>

  <rect class="ln-b fp" x="{WX-18:.0f}" y="{WY-56:.0f}" width="36" height="42"/>
  <text class="tm" x="{WX+30:.0f}" y="{WY-38:.0f}">전완 Ø75×t3</text>
  <circle class="ln-b fp" cx="{WX:.0f}" cy="{WY:.0f}" r="21"/>
  <circle class="acc fa" cx="{WX:.0f}" cy="{WY:.0f}" r="11"/>
  <text class="ta" x="{WX-30:.0f}" y="{WY+4:.0f}" text-anchor="end">J6</text>
  <circle class="ln-b fp" cx="{WX:.0f}" cy="{gz(-39):.0f}" r="17"/>
  <circle class="acc fa" cx="{WX:.0f}" cy="{gz(-39):.0f}" r="9"/>
  <text class="ta" x="{WX-26:.0f}" y="{gz(-39)+4:.0f}" text-anchor="end">J7</text>
  <line class="ln-c" x1="{WX:.0f}" y1="{WY-70:.0f}" x2="{WX:.0f}" y2="{gz(340):.0f}"/>

  <rect class="ln-b fp" x="{WX-23:.0f}" y="{gz(-32):.0f}" width="47" height="{32*SY:.0f}"/>
  <text class="ta" x="{WX+40:.0f}" y="{gz(-22):.0f}">E1 페디스털 (강체)</text>
  <text class="tm" x="{WX+40:.0f}" y="{gz(-6):.0f}">위빙 스테이지가 있던 39 mm. 위빙은</text>
  <text class="tm" x="{WX+40:.0f}" y="{gz(9):.0f}">재생 로봇이 만든다 — 여기선 재기만 한다.</text>

  <rect class="hot" x="{WX-26:.0f}" y="{gz(4):.0f}" width="52" height="15" style="fill:url(#hxh);stroke-width:2.4"/>
  <text class="th" x="{WX+58:.0f}" y="{gz(28):.0f}">G10 절연 블록 — 여기서 전류가 끊긴다</text>

  <rect class="fh" x="{BX-45*SY:.0f}" y="{gz(-5):.0f}" width="{90*SY:.0f}" height="{95*SY:.0f}" opacity="0.30"/>
  <text class="th" x="{BX-45*SY-10:.0f}" y="{gz(70):.0f}" text-anchor="end">손자리</text>
  <text class="tm" x="{BX-45*SY-10:.0f}" y="{gz(48):.0f}" text-anchor="end">트리거 하우징 Ø62</text>
  <text class="tm" x="{BX-45*SY-10:.0f}" y="{gz(26):.0f}" text-anchor="end">반경 45 · z −5~+90</text>
  <path class="ln-b fp" d="M{WX-24:.0f},{gz(30):.0f} L{WX-12:.0f},{gz(30):.0f}
     L{BX+27*SY:.0f},{gz(-15):.0f} L{BX+27*SY:.0f},{gz(-65):.0f}
     L{BX+17*SY:.0f},{gz(-65):.0f} L{BX-24:.0f},{gz(18):.0f} Z"/>
  <rect class="ln-b fp" x="{BX-27*SY:.0f}" y="{gz(-65):.0f}" width="{54*SY:.0f}" height="{50*SY:.0f}"/>
  <text class="ta" x="{BX-27*SY-10:.0f}" y="{gz(-58):.0f}" text-anchor="end">분할 클램프 칼라</text>
  <text class="tm" x="{BX-27*SY-10:.0f}" y="{gz(-42):.0f}" text-anchor="end">z −65~−15 · 맨살 Ø36.33</text>
  <text class="tm" x="{BX-27*SY-10:.0f}" y="{gz(-26):.0f}" text-anchor="end">손 뒤에서 문다</text>

  <rect class="ln-b fp" x="{BX-14:.0f}" y="{gz(-114):.0f}" width="28" height="{(114+3)*SY:.0f}"/>
  <rect class="ln-b fp" x="{BX-20:.0f}" y="{gz(3):.0f}" width="40" height="{105*SY:.0f}"/>
  <rect class="ln-b fp" x="{BX-14:.0f}" y="{gz(108):.0f}" width="28" height="{20*SY:.0f}"/>
  <text class="tm" x="{BX-34:.0f}" y="{gz(-100):.0f}" text-anchor="end">후단 · 케이블</text>
  <text class="tm" x="{BX-34:.0f}" y="{gz(-84):.0f}" text-anchor="end">손목보다 17 아래</text>
  <text class="tm" x="{WX-46:.0f}" y="{gz(150):.0f}" text-anchor="end">배럴 Ø36.33 (맨살)</text>

  <polyline class="tb-o" points="{_neck_d}" stroke-width="{19.05*SY:.1f}"/>
  <polyline class="tb-i" points="{_neck_d}" stroke-width="{13.5*SY:.1f}"/>
  <text class="tm" x="{NECK[6][0]-16:.0f}" y="{NECK[6][1]+4:.0f}" text-anchor="end">건튜브 Ø19.05</text>
  <text class="tm" x="{NECK[6][0]-16:.0f}" y="{NECK[6][1]+20:.0f}" text-anchor="end">R136.5 × 60°</text>
  <line class="tb-o" x1="{TIPX-56*_d[0]:.1f}" y1="{TIPY-56*_d[1]:.1f}" x2="{TIPX-10*_d[0]:.1f}" y2="{TIPY-10*_d[1]:.1f}" stroke-width="{25.4*SY:.1f}"/>
  <line class="tb-i" x1="{TIPX-52*_d[0]:.1f}" y1="{TIPY-52*_d[1]:.1f}" x2="{TIPX-12*_d[0]:.1f}" y2="{TIPY-12*_d[1]:.1f}" stroke-width="{18*SY:.1f}"/>
  <circle class="fhot" cx="{TIPX:.0f}" cy="{TIPY:.0f}" r="7"/>
  <text class="th" x="{TIPX+16:.0f}" y="{TIPY+5:.0f}">TCP · 아크</text>
  <text class="tm" x="{TIPX-64:.0f}" y="{TIPY-30:.0f}" text-anchor="end">노즐 Ø25.4</text>

  <rect class="acc fa" x="{WX-14:.0f}" y="{gz(30):.0f}" width="30" height="14"/>
  <text class="ta" x="{WX+24:.0f}" y="{gz(42):.0f}">IMU</text>

  <line class="ln-d" x1="{BX:.0f}" y1="{gz(-128):.0f}" x2="{WX:.0f}" y2="{gz(-128):.0f}" marker-start="url(#am)" marker-end="url(#am)"/>
  <text class="tm" x="{(BX+WX)/2:.0f}" y="{gz(-136):.0f}" text-anchor="middle">90</text>
  <line class="ln-d" x1="{WX:.0f}" y1="{TIPY-64:.0f}" x2="{TIPX:.0f}" y2="{TIPY-64:.0f}" marker-start="url(#am)" marker-end="url(#am)"/>
  <text class="tm" x="{(WX+TIPX)/2:.0f}" y="{TIPY-72:.0f}" text-anchor="middle">TCP 옆 오프셋 77.6</text>

  <rect class="ln-b" x="{TIPX-150:.0f}" y="{TIPY+14:.0f}" width="300" height="14" style="fill:url(#hx)"/>
  <path class="hot-t" stroke-dasharray="7 5" d="M {TIPX+140:.0f} {TIPY+21:.0f} L {TIPX+40:.0f} {TIPY+21:.0f} L {TIPX+6:.0f} {TIPY+10:.0f}" marker-end="url(#ah)"/>
  <text class="th" x="{TIPX+150:.0f}" y="{TIPY+54:.0f}" text-anchor="end">전류는 모재로만 돌아간다</text>
  <line class="hot-x" x1="{WX-30:.0f}" y1="{gz(2):.0f}" x2="{WX+30:.0f}" y2="{gz(21):.0f}"/>
  <line class="hot-x" x1="{WX+30:.0f}" y1="{gz(2):.0f}" x2="{WX-30:.0f}" y2="{gz(21):.0f}"/>

  <line class="ln-t" x1="660" y1="86" x2="660" y2="620"/>
  <text class="ta" x="700" y="112">왜 90 mm 인가 — 간섭 검사에서 역산했다</text>
  <text class="tm" x="700" y="136">배럴을 J7 축에 그대로 두면 손잡이 243 mm 와 후단이 손목·전완을</text>
  <text class="tm" x="700" y="154">관통한다. 옆으로 밀어야 하는데, J6·J7 을 전 범위로 훑으며 건과 전완·손목·</text>
  <text class="tm" x="700" y="172">페디스털의 최소 거리를 재면 이렇게 나온다.</text>
  <text class="tm" x="700" y="196">    60 mm → 1.9 · 70 mm → 1.5 · 80 mm → 5.1 · <tspan class="ta">90 mm → 14.6</tspan></text>
  <text class="tm" x="700" y="218">80 mm 까지는 스치고 90 mm 에서 처음 여유가 생긴다. 대신 브래킷이</text>
  <text class="tm" x="700" y="236">캔틸레버가 되어 페디스털 체결부에 1.43 N·m 편심 모멘트를 준다.</text>

  <text class="ta" x="700" y="282">쌓는 순서는 그대로다</text>
  <text class="tm" x="700" y="306">G10 이 페디스털과 브래킷 사이에 있어야 수백 A 가 J7 베어링과 엔코더를</text>
  <text class="tm" x="700" y="324">지나지 않는다. 절연체는 반드시 하중 경로 위에 있어야 하고, 페이로드가</text>
  <text class="tm" x="700" y="342">바뀌어도 이 순서는 바뀌지 않는다.</text>

  <text class="ta" x="700" y="388">550 A 건인데 헤드는 1 kg 이다</text>
  <text class="tm" x="700" y="412">Lincoln 은 건 단품 무게를 공개하지 않는다. 형상과 재질로 역산하면</text>
  <text class="tm" x="700" y="430">배럴 셸 91 + 도체관 108 + 건튜브 262 + 노즐 105 + 나머지 440 = 1,006 g.</text>
  <text class="tm" x="700" y="448">무게가 케이블에 있기 때문이고, 그 케이블은 §6 대로 외부 지지한다.</text>

  <rect class="fa" x="700" y="482" width="536" height="112"/>
  <text class="ta" x="718" y="508">이동질량 예산 ≤ 1.8 kg</text>
  <text class="tm" x="718" y="530">K2655-2 헤드 1.006 + G10 0.10 + 오프셋 브래킷·클램프 0.25</text>
  <text class="tm" x="718" y="548">+ IMU 0.02 + 상부 테이블 0.25 = <tspan class="ta">1.63 kg</tspan></text>
  <text class="tm" x="718" y="570">케이블은 클램프 뒤에서 잡고 서비스 루프를 남긴다 — 위빙축에서</text>
  <text class="tm" x="718" y="588">드래그를 제거한다.</text>
'''
B["Y_말단상세"] = {"vb": "0 0 1260 660", "body": Y}


json.dump(B, open(os.path.join(HERE, "_bodies3.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("_bodies3.json:", ", ".join(B))
