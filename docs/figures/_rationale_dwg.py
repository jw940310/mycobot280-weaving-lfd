#!/usr/bin/env python3
"""결정 근거 문서용 도면 P·T·Q·R 을 _bodies2.json 에 만든다."""
import json, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
B = {}

def dimh(x1, x2, y, label, cls="ln-d"):
    """수평 치수선."""
    return (f'<line class="{cls}" x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" '
            f'marker-start="url(#am)" marker-end="url(#am)"/>'
            f'<line class="ln-t" x1="{x1}" y1="{y-9}" x2="{x1}" y2="{y+9}"/>'
            f'<line class="ln-t" x1="{x2}" y1="{y-9}" x2="{x2}" y2="{y+9}"/>'
            f'<text class="tm" x="{(x1+x2)/2}" y="{y-8}" text-anchor="middle">{label}</text>')

def bar(x1, y1, x2, y2):
    return (f'<line class="bar-o" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>'
            f'<line class="bar-i" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')

def col(cx, cy, r=24):
    return (f'<circle class="ln-b fp" cx="{cx}" cy="{cy}" r="{r}"/>'
            f'<circle class="ln-t" cx="{cx}" cy="{cy}" r="{r-7}"/>')

def ground(x1, x2, y):
    t = "".join(f'<line x1="{x}" y1="{y}" x2="{x-11}" y2="{y+12}"/>' for x in range(x1+16, x2, 26))
    return f'<line class="ln-b" x1="{x1}" y1="{y}" x2="{x2}" y2="{y}"/><g class="ln-t">{t}</g>'


# ══════════ P — 하중선과 레버암 (평면도) ══════════
P = f'''
  <text class="tb" x="40" y="34">위빙 하중이 기둥에 도달하는 경로 — 평면도</text>

  <text class="ta" x="40" y="72">외팔 · 하중선이 기둥 축 밖에 있다</text>
  {col(110,250)}
  {bar(110,250,360,250)}
  <text class="tm" x="200" y="238">붐</text>
  <circle class="fhot" cx="360" cy="250" r="9"/>
  <line class="hot" x1="360" y1="242" x2="360" y2="172" marker-end="url(#ah)"/>
  <text class="th" x="372" y="182">F</text>
  <text class="tm" x="372" y="199">위빙 하중</text>
  <path class="hot-t" d="M 74 232 A 40 40 0 1 1 146 232" marker-end="url(#ah)"/>
  <text class="th" x="40" y="196">T = F·L</text>
  {dimh(110,360,306,"L")}
  <text class="tm" x="110" y="342">기둥이 단면의 GJ 만으로 버틴다.</text>
  <text class="tm" x="110" y="359">GJ 는 D³·t 로만 커져 사이징 효율이 나쁘다.</text>
  <text class="tm" x="110" y="376">→ φ318 (167 kg) 로도 28 Hz</text>

  <line class="ln-t" x1="470" y1="52" x2="470" y2="392"/>

  <text class="ta" x="510" y="72">문형 · 하중선이 두 기둥을 잇는 선 위에 있다</text>
  {col(560,250)}{col(880,250)}
  {bar(560,250,880,250)}
  <text class="tm" x="600" y="238">빔</text>
  <circle class="fhot" cx="720" cy="250" r="9"/>
  <line class="hot" x1="720" y1="242" x2="720" y2="172" marker-end="url(#ah)"/>
  <text class="th" x="732" y="182">F</text>
  <text class="tm" x="732" y="199">위빙 하중</text>
  <line class="ln-c" x1="530" y1="250" x2="912" y2="250"/>
  <text class="ta" x="510" y="196">레버암 = 0</text>
  {dimh(560,880,306,"스팬")}
  <text class="tm" x="510" y="342">비틀림 항이 존재하지 않는다.</text>
  <text class="tm" x="510" y="359">면외 저항은 기둥 2본의 굽힘 + 가새 축력뿐이다.</text>
  <text class="tm" x="510" y="376">→ 같은 강관으로 80 Hz</text>

  <rect class="ln-t fp" x="640" y="404" width="262" height="20"/>
  <text class="tn" x="652" y="419">DWG P · 하중선과 레버암</text>
'''
B["P_하중선"] = {"vb": "0 0 940 436", "body": P.strip()}


# ══════════ T — 마스트의 두 상태 ══════════
ang = math.radians(30)
mx, my = 612 + 300*math.sin(ang), 92 + 300*math.cos(ang)
T = f'''
  <text class="tb" x="40" y="34">Z 마스트가 받는 하중 — 매다는가, 세우는가</text>

  <text class="ta" x="40" y="72">현행 · 트롤리에 매단 수직 마스트</text>
  <rect class="ln-b" x="56" y="96" width="360" height="18" style="fill:url(#hx)"/>
  <text class="tm" x="60" y="90">빔</text>
  <rect class="ln-b fp" x="196" y="70" width="92" height="26"/>
  <text class="tm" x="242" y="62" text-anchor="middle">트롤리</text>
  <rect class="ln-b fp" x="228" y="114" width="28" height="286"/>
  <rect class="acc fa" x="214" y="118" width="56" height="26"/>
  <rect class="acc fa" x="214" y="156" width="56" height="26"/>
  <text class="ta" x="284" y="140">가이드 블록</text>
  <circle class="fhot" cx="242" cy="400" r="9"/>
  <text class="th" x="258" y="406">TCP</text>
  <line class="ln-c" x1="242" y1="60" x2="242" y2="418"/>
  <line class="ln-d" x1="300" y1="182" x2="300" y2="400" marker-start="url(#am)" marker-end="url(#am)"/>
  <line class="ln-t" x1="291" y1="182" x2="309" y2="182"/>
  <line class="ln-t" x1="291" y1="400" x2="309" y2="400"/>
  <text class="tm" x="310" y="292">돌출 1100</text>
  <text class="ta" x="56" y="446">하중선이 빔 위 · 경사 없음</text>
  <text class="tm" x="56" y="466">짧은 캔틸레버 k = 3EI/1100³ = 3,177 N/mm</text>
  <text class="tm" x="56" y="483">기둥·빔에 비틀림을 주지 않는다</text>

  <line class="ln-t" x1="470" y1="52" x2="470" y2="492"/>

  <text class="ta" x="510" y="72">인덱싱 힌지 · 클램프한 경사 마스트</text>
  <rect class="ln-b fp" x="600" y="104" width="26" height="326"/>
  <text class="tm" x="562" y="270" text-anchor="end">기둥</text>
  <circle class="ln-b fp" cx="613" cy="100" r="17"/>
  <circle class="hot fn" cx="613" cy="100" r="7"/>
  
  {bar(613,100,mx,my)}
  <circle class="fhot" cx="{mx:.0f}" cy="{my:.0f}" r="9"/>
  <text class="th" x="{mx+16:.0f}" y="{my+6:.0f}">TCP</text>
  <line class="ln-d" x1="{613+35:.0f}" y1="{100-20:.0f}" x2="{mx+35:.0f}" y2="{my-20:.0f}" marker-start="url(#am)" marker-end="url(#am)"/>
  <text class="tm" x="{(613+mx)/2+58:.0f}" y="{(100+my)/2-24:.0f}">외팔 1500</text>
  <path class="hot-t" d="M 583 128 A 34 34 0 1 1 643 128" marker-end="url(#ah)"/>
  <text class="th" x="505" y="150">클램프 힌지</text>
  <text class="th" x="505" y="178">T = F·L·sinθ</text>
  {ground(500,912,430)}
  {dimh(613,mx,462,"L·sinθ = 750")}
  <text class="ta" x="510" y="490">마스트가 인장재에서 굽힘재로 바뀐다</text>
  <text class="tm" x="510" y="510">긴 캔틸레버 k = 3EI/1500³ = 3,960 N/mm (φ200)</text>
  <text class="tm" x="510" y="527">+ 기둥 비틀림 + 클램프 관절 컴플라이언스</text>

  <rect class="ln-t fp" x="640" y="546" width="262" height="20"/>
  <text class="tn" x="652" y="561">DWG T · 마스트의 두 상태</text>
'''
B["T_마스트두상태"] = {"vb": "0 0 940 578", "body": T.strip()}
json.dump(B, open(os.path.join(HERE, "_bodies2.json"), "w"), ensure_ascii=False)
print("P, T 작도")


# ══════════ Q — 각도 증폭 ══════════
ARCSEC = math.pi/180/3600
PX_PER_UM = 34/233             # 오차는 레버와 별개 스케일 — 안 그러면 3 px 라 안 보인다
px_per_mm = 640/1600
def fan(px, py, L_mm, err_um, label, sub, y_lab):
    w = L_mm*px_per_mm
    h = err_um*PX_PER_UM
    x2 = px+w
    return f'''
  <polygon class="fh" points="{px},{py} {x2},{py-h:.1f} {x2},{py+h:.1f}"/>
  <line class="hot-t" x1="{px}" y1="{py}" x2="{x2}" y2="{py-h:.1f}"/>
  <line class="hot-t" x1="{px}" y1="{py}" x2="{x2}" y2="{py+h:.1f}"/>
  <line class="ln-b" x1="{px}" y1="{py}" x2="{x2}" y2="{py}"/>
  <circle class="ln-b fp" cx="{px}" cy="{py}" r="11"/>
  <circle class="acc fa" cx="{px}" cy="{py}" r="4"/>
  <line class="hot" x1="{x2+20}" y1="{py-h-6:.1f}" x2="{x2+20}" y2="{py+h+6:.1f}"/>
  <line class="hot-t" x1="{x2+14}" y1="{py-h:.1f}" x2="{x2+26}" y2="{py-h:.1f}"/>
  <line class="hot-t" x1="{x2+14}" y1="{py+h:.1f}" x2="{x2+26}" y2="{py+h:.1f}"/>
  <text class="th" x="{x2+36}" y="{py+5}">{err_um:.0f} µm</text>
  <text class="ta" x="{px}" y="{y_lab}">{label}</text>
  <text class="tm" x="{px}" y="{y_lab+17}">{sub}</text>'''

e1600 = 1600*30*ARCSEC*1000
e350  = 350*30*ARCSEC*1000
Q = f'''
  <text class="tb" x="40" y="34">같은 인코더, 다른 레버암</text>
  <text class="tm" x="40" y="56">±30″ 등급 로터리 인코더 하나를 두 위치에 놓았을 때. 오차는 레버와 다른 스케일로, 서로 간의 비율만 정확하게 그렸다.</text>
{fan(120,150,1600,e1600,"힌지 매크로 — 레버 1600 mm","피벗에서 TCP 까지",118)}
{fan(120,300,350,e350,"4축 관절 암 — 레버 350 mm","손목에서 토치 팁까지",268)}

  <line class="acc" x1="120" y1="392" x2="360" y2="392"/>
  <line class="acc-t" x1="120" y1="384" x2="120" y2="400"/>
  <line class="acc-t" x1="360" y1="384" x2="360" y2="400"/>
  <g class="acc-t">{"".join(f'<line x1="{x}" y1="386" x2="{x}" y2="398"/>' for x in range(140,360,20))}</g>
  <line class="acc" x1="380" y1="{392-25*PX_PER_UM-6:.1f}" x2="380" y2="{392+25*PX_PER_UM+6:.1f}"/>
  <line class="acc-t" x1="374" y1="{392-25*PX_PER_UM:.1f}" x2="386" y2="{392-25*PX_PER_UM:.1f}"/>
  <line class="acc-t" x1="374" y1="{392+25*PX_PER_UM:.1f}" x2="386" y2="{392+25*PX_PER_UM:.1f}"/>
  <text class="ta" x="396" y="397">25 µm</text>
  <text class="ta" x="120" y="360">리니어 스케일 — 스트로크 600 mm</text>
  <text class="tm" x="120" y="377">레버암이라는 개념 자체가 없다</text>

  <text class="tm" x="120" y="432">회전 계측은 오차가 레버암에 비례해 커진다. 직선 계측은 스트로크가 늘어도 정확도가 거의 변하지 않는다.</text>
  <text class="tm" x="120" y="449">이 문서의 매크로가 전부 직선축인 이유이고, 유일한 회전 연쇄인 4축 암을 짧게(350 mm) 유지하는 이유다.</text>

  <rect class="ln-t fp" x="640" y="470" width="262" height="20"/>
  <text class="tn" x="652" y="485">DWG Q · 각도 증폭</text>
'''
B["Q_각도증폭"] = {"vb": "0 0 940 502", "body": Q.strip()}


# ══════════ R — 공진과 위빙 재현 오차 ══════════
Q_, CUT_, MMOV_, MEFF_ = 15.0, 25.0, 1.8, 50.0
def _roll(fn): return 1.0 if fn <= CUT_ else (CUT_/fn)**2
def _err(fw, k, fn):
    """진폭·주파수 두 경로 중 큰 오차 [%]. 진폭 A 는 소거되므로 임의값."""
    A = 0.003
    ar = Q_*MMOV_*(2*math.pi*fw)**2*0.81*A*_roll(fn)/(k*1000)
    return max(ar/A*100, ar*(fn/fw)/(math.pi*A)*100)

X0, PXHZ, BH, XE3, XE5 = 300, 13.5, 22, 990, 1078
ROWS = [("붐 외팔 · 기둥 φ150 + 붐 1200",      8.9,  141,  "no"),
        ("붐 외팔 · 기둥 φ200 + 붐 850",       17.3, 629,  "no"),
        ("붐 외팔 · 기둥 φ216 + 붐 850 (최선)", 19.4, 863,  "meta"),
        ("인덱싱 힌지 · 최선 조합",              17.0, 722,  "meta"),
        ("인덱싱 힌지 · 힌지를 강접해도",         20.7, 1069, "meta"),
        ("자유 힌지 · 구조만 보면",              27.9, 967,  "meta"),
        ("채택 · 문형 스팬 1800",              34.4, 2319, "ok")]
CLS = {"no":"fhot", "meta":"fn", "ok":"facc"}
rows, y = [], 126
for lab, v, k, kind in ROWS:
    bw = v*PXHZ
    sty = ' style="fill:url(#hx)"' if kind == "meta" else ""
    rows.append(f'<rect class="{CLS[kind]}" x="{X0}" y="{y}" width="{bw:.0f}" height="{BH}"{sty}/>')
    if kind == "meta":
        rows.append(f'<rect class="ln-t fn" x="{X0}" y="{y}" width="{bw:.0f}" height="{BH}"/>')
    cls = "ta" if kind == "ok" else ("t" if kind == "meta" else "th")
    lx = max(X0 + bw + 14, X0 + 27.9*PXHZ + 16)
    rows.append(f'<text class="{cls}" x="{lx:.0f}" y="{y+16}">{v} Hz</text>')
    rows.append(f'<text class="t" x="288" y="{y+16}" text-anchor="end">{lab}</text>')
    for fw, xx in ((3, XE3), (5, XE5)):
        e = _err(fw, k, v)
        c = "th" if e > 2 else "ta"
        rows.append(f'<text class="{c}" x="{xx}" y="{y+16}" text-anchor="end" '
                    f'style="font-family:var(--mono),monospace;font-variant-numeric:tabular-nums">{e:.2f}</text>')
    y += 34
ticks = "".join(f'<line class="ln-t" x1="{X0+h*PXHZ:.0f}" y1="112" x2="{X0+h*PXHZ:.0f}" y2="{y-4}"/>'
                f'<text class="tm" x="{X0+h*PXHZ:.0f}" y="{y+14}" text-anchor="middle">{h}</text>'
                for h in (0,10,40))
R = f'''
  <text class="tb" x="40" y="34">검토한 매크로 위상 — 1차 공진과 위빙 재현 오차</text>
  <text class="tm" x="40" y="56">실물 CO2 토치 이동질량 1.8 kg, Q = 15, 손 동작 컷오프 25 Hz. 판정은 수용 시험 4번 — weave_params.extract() 진폭·주파수 오차 ≤ 2 %.</text>
  <text class="tm" x="40" y="74">구동력도 허용치도 위빙 진폭에 비례하므로 <tspan style="font-weight:600">진폭은 소거된다</tspan> — 기준은 위빙 주파수만의 함수다.</text>
  <line class="ln-t" x1="{XE3-96}" y1="112" x2="{XE3-96}" y2="{y-4}"/>
  <text class="tm" x="{XE3}" y="102" text-anchor="end">위빙 3 Hz [%]</text>
  <text class="tm" x="{XE5}" y="102" text-anchor="end">5 Hz [%]</text>
  <text class="tm" x="{XE5}" y="{y+14}" text-anchor="end">허용 2.00</text>
  {ticks}
  <line class="hot" x1="{X0+20.9*PXHZ:.0f}" y1="106" x2="{X0+20.9*PXHZ:.0f}" y2="{y-4}" stroke-dasharray="7 5"/>
  <text class="th" x="{X0+20.9*PXHZ:.0f}" y="100" text-anchor="middle">20.9</text>
  <text class="tm" x="{X0+20.9*PXHZ:.0f}" y="{y+14}" text-anchor="middle">21</text>
  <line class="hot-t" x1="{X0+27.9*PXHZ:.0f}" y1="106" x2="{X0+27.9*PXHZ:.0f}" y2="{y-4}" stroke-dasharray="4 5"/>
  <text class="th" x="{X0+27.9*PXHZ:.0f}" y="100" text-anchor="middle">27.9</text>
  <text class="tm" x="{X0+27.9*PXHZ:.0f}" y="{y+14}" text-anchor="middle">28</text>
  <text class="tm" x="{X0+40*PXHZ+30:.0f}" y="{y+14}">Hz</text>
  {"".join(rows)}
  <line class="ln-b" x1="{X0}" y1="{y-4}" x2="{X0+40*PXHZ:.0f}" y2="{y-4}"/>
  <text class="th" x="{X0-12}" y="100" text-anchor="end">기준선 —</text>
  <text class="tm" x="40" y="{y+54}">기준선은 임의값이 아니라 2 % 에서 역산한 값이다 — 위빙 3 Hz 까지 지원하면 f_n ≥ 20.9 Hz, 5 Hz 까지면 27.9 Hz.</text>
  <text class="tm" x="40" y="{y+71}">회색 빗금 넷은 <tspan style="font-weight:600">위빙 기준만 보면 3 Hz 까지 통과한다.</tspan> 이들이 기각된 근거는 위빙 공진이 아니라 각각</text>
  <text class="tm" x="40" y="{y+88}">비틀림 사이징 비효율 · 각도 증폭 233 µm · 진자 복원력 23 N · 클램프 재현성 부활 · 정적 강성(케이블 드래그)이다.</text>

  <rect class="ln-t fp" x="800" y="{y+112}" width="278" height="20"/>
  <text class="tn" x="812" y="{y+127}">DWG R · 공진과 위빙 재현 오차</text>
'''
B["R_20Hz벽"] = {"vb": f"0 0 1100 {y+144}", "body": R.strip()}

json.dump(B, open(os.path.join(HERE, "_bodies2.json"), "w"), ensure_ascii=False)
print("P, T, Q, R 작도 완료 ->", os.path.join(HERE, "_bodies2.json"))


# ══════════ S — 상용 관절형 암 기반 구성 ══════════
def joint(x, y, r=13):
    return (f'<circle class="ln-b fp" cx="{x}" cy="{y}" r="{r}"/>'
            f'<circle class="acc fa" cx="{x}" cy="{y}" r="{r-7}"/>')


def balloon(bx, by, tx, ty, n):
    return (f'<line class="ln-t" x1="{bx+(13 if tx>bx else -13)}" y1="{by}" x2="{tx}" y2="{ty}"/>'
            f'<circle class="ln-t fp" cx="{bx}" cy="{by}" r="13"/>'
            f'<text class="tn" x="{bx}" y="{by+4}" text-anchor="middle">{n}</text>')


def spring(x1, y1, x2, y2, n=6, amp=7):
    dx, dy = x2-x1, y2-y1
    L = math.hypot(dx, dy) or 1
    ux, uy = dx/L, dy/L
    px, py = -uy, ux
    pts = [(x1, y1)]
    for i in range(1, 2*n):
        t = i/(2*n)
        s = amp if i % 2 else -amp
        pts.append((x1+dx*t+px*s, y1+dy*t+py*s))
    pts.append((x2, y2))
    return '<polyline class="acc-t" points="%s"/>' % " ".join(f"{a:.0f},{b:.0f}" for a, b in pts)


J1, J2, J4, J5, J7 = (150, 352), (150, 330), (330, 190), (560, 250), (620, 300)
S = f'''
  <text class="tb" x="40" y="34">상용 관절형 암 기반 구성 — 무엇을 사고 무엇을 만드는가</text>
  <text class="tm" x="40" y="56">청록 = 계측 · 우리가 만드는 것,  회색 = 상용품 그대로,  주황 = 용접 전류·위빙</text>

  {ground(60,880,470)}
  <rect class="ln-b fp" x="100" y="440" width="100" height="18"/>
  <rect class="ln-b fp" x="132" y="352" width="36" height="90"/>
  <line class="ln-c" x1="150" y1="300" x2="150" y2="466"/>
  <text class="tm" x="214" y="454">삼각대 · 마그넷 베이스</text>

  {bar(*J2,*J4)}{bar(*J4,*J5)}{bar(*J5,*J7)}
  {joint(*J1,12)}{joint(*J2,14)}{joint(*J4,14)}{joint(*J5,12)}{joint(*J7,11)}
  {spring(176,314,206,286,5,6)}
  {spring(356,206,386,226,5,6)}
  <line class="ln-t" x1="248" y1="392" x2="192" y2="304"/>
  <line class="ln-t" x1="330" y1="386" x2="368" y2="222"/>
  <text class="ta" x="246" y="410">무영장력 중력 보상</text>
  <text class="tm" x="246" y="427">J2 · J4 — 1.8 kg 토치용 재설계</text>

  <rect class="ln-b fp" x="596" y="306" width="80" height="22"/>
  <rect class="acc fa" x="606" y="328" width="60" height="20"/>
  <text class="ta" x="692" y="322">마이크로 2축</text>
  <text class="tm" x="692" y="339">위빙 AC 전담</text>
  <rect class="hot" x="618" y="348" width="36" height="20" style="fill:url(#hxh);stroke-width:2.4"/>
  <rect class="ln-b fp" x="626" y="368" width="20" height="54"/>
  <polygon class="ln-b fp" points="626,422 646,422 643,444 629,444"/>
  <circle class="fhot" cx="636" cy="450" r="5"/>
  <rect class="ln-b" x="560" y="458" width="200" height="12" style="fill:url(#hx)"/>
  <text class="tm" x="772" y="468">모재</text>

  <line class="ln-h" x1="838" y1="96" x2="838" y2="466"/>
  <line class="ln-h" x1="762" y1="96" x2="838" y2="96"/>
  <rect class="ln-b fp" x="736" y="86" width="30" height="30"/>
  <text class="tm" x="726" y="80" text-anchor="end">케이블 밸런서 (별도 지지)</text>
  <path class="hot-t" d="M 751 118 C 766 210 738 296 716 336 C 700 366 672 382 652 386"/>
  <text class="th" x="702" y="424">파워케이블</text>
  <text class="tm" x="702" y="441">암에 하중을 주지 않는다</text>

  {balloon(70,330,136,330,1)}
  {balloon(268,120,320,176,2)}
  {balloon(500,146,556,238,3)}
  {balloon(760,300,684,306,4)}
  {balloon(560,382,660,358,5)}
  {balloon(700,140,748,116,6)}

  <rect class="ln-t fp" x="640" y="500" width="262" height="20"/>
  <text class="tn" x="652" y="515">DWG S · 상용 암 기반 구성</text>
'''
B["S_상용암구성"] = {"vb": "0 0 940 536", "body": S.strip()}
json.dump(B, open(os.path.join(HERE, "_bodies2.json"), "w"), ensure_ascii=False)
print("도면 S 추가")
