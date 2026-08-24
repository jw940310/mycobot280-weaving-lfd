#!/usr/bin/env python3
"""docs/arm_design.html 조립.

capture_rig_design.html · macro_topology_rationale.html 의 자매 문서.
디자인 토큰(_css.txt)과 도면 시트 형식을 그대로 쓰고, 도면 본문만
_bodies3.json 에서 가져온다. 산문·표·계산서는 이 스크립트가 정본이다.
"""
import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
B = json.load(open(os.path.join(HERE, "_bodies3.json"), encoding="utf-8"))
CSS = open(os.path.join(HERE, "_css.txt"), encoding="utf-8").read()

EXTRA = """
.m-b{fill:var(--panel); stroke:var(--panel); stroke-width:.6}
.tb-o{fill:none; stroke:var(--ink); stroke-linecap:round; stroke-linejoin:round}
.tb-i{fill:none; stroke:var(--panel); stroke-linecap:round; stroke-linejoin:round}
code{font-family:var(--mono); font-size:.92em; color:var(--accent)}
.secno{font-family:var(--mono); font-size:.62em; font-weight:600; color:var(--accent);
  letter-spacing:.04em; margin-right:.55em; vertical-align:.12em}
section.blk{display:flex; flex-direction:column; gap:20px}
.stack{display:flex; flex-direction:column; gap:20px}
.rule{border:0; border-top:1px solid var(--rule); margin:0}
.chip{font-family:var(--mono); font-size:10.5px; font-weight:600; letter-spacing:.06em;
  padding:2px 7px; border:1px solid currentColor; white-space:nowrap; line-height:1.5}
.chip.no{color:var(--hot)} .chip.ok{color:var(--accent)} .chip.mid{color:var(--muted)}
.answers{display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr));
  gap:1px; background:var(--rule); border:1px solid var(--rule)}
.answers section{background:var(--panel); padding:22px 24px; display:flex;
  flex-direction:column; gap:10px}
.answers .q{font-family:var(--mono); font-size:11px; letter-spacing:.13em;
  text-transform:uppercase; color:var(--muted)}
.answers .a{font-size:19px; font-weight:600; line-height:1.4; letter-spacing:-.012em}
.answers .a em{font-style:normal; color:var(--accent)}
.answers p{margin:0; font-size:14px; color:var(--muted); line-height:1.62}
.steps{list-style:none; margin:0; padding:0; display:flex; flex-direction:column;
  gap:1px; background:var(--rule); border:1px solid var(--rule)}
.steps li{background:var(--panel); padding:15px 20px; display:flex; gap:16px; align-items:flex-start}
.steps .n{flex:0 0 auto; font-family:var(--mono); font-size:11px; font-weight:600; color:var(--accent);
  border:1px solid var(--rule); width:22px; height:22px; display:grid; place-items:center;
  line-height:1; transform:translateY(2px)}
.steps .b{display:flex; flex-direction:column; gap:3px}
.steps h3{margin:0; font-size:15px}
.steps p{margin:0; font-size:13.5px; color:var(--muted); line-height:1.6}
.steps .when{margin-left:auto; flex:0 0 auto; font-family:var(--mono); font-size:10.5px;
  letter-spacing:.08em; color:var(--muted); text-transform:uppercase; padding-top:3px}
"""

DEFS = '''<svg aria-hidden="true" focusable="false" style="position:absolute;width:0;height:0;overflow:hidden"><defs>
<marker id="ai" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0.5,1 L10,5 L0.5,9 Z" fill="var(--ink)"/></marker>
<marker id="am" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0.5,1 L10,5 L0.5,9 Z" fill="var(--muted)"/></marker>
<marker id="aa" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0.5,1 L10,5 L0.5,9 Z" fill="var(--accent)"/></marker>
<marker id="ah" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0.5,1 L10,5 L0.5,9 Z" fill="var(--hot)"/></marker>
<pattern id="hx" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="7" stroke="var(--hatch)" stroke-width="1.1"/></pattern>
<pattern id="hxh" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><line x1="0" y1="0" x2="0" y2="6" stroke="var(--hot)" stroke-width="1.1"/></pattern>
</defs></svg>'''


def fig(key, dwg, name, meta, aria, cap, legend=None):
    d = B[key]
    leg = ""
    if legend:
        items = "".join(f'<li><b>{k+1}</b><span>{t}</span></li>' for k, t in enumerate(legend))
        leg = f'\n  <ol class="legend">{items}</ol>'
    return f'''<figure class="sheet"><div class="sheet-inner">
  <div class="sheet-head"><span class="dwg-id">도면 {dwg}</span><span class="dwg-name">{name}</span><span class="dwg-meta">{meta}</span></div>
  <div class="dwg-wrap"><svg class="dwg" viewBox="{d['vb']}" role="img" aria-label="{aria}">
{d['body']}
  </svg></div>{leg}
  <figcaption>{cap}</figcaption>
</div></figure>'''


def table(head, rows, foot=None, cls=""):
    th = "".join(f"<th>{h}</th>" for h in head)
    tb = "".join("<tr>" + "".join(r) + "</tr>" for r in rows)
    tf = f'<tfoot><tr>{"".join(foot)}</tr></tfoot>' if foot else ""
    return (f'<div class="tbl-wrap"><table class="{cls}"><thead><tr>{th}</tr></thead>'
            f'<tbody>{tb}</tbody>{tf}</table></div>')


def n(v):
    return f'<td class="num">{v}</td>'


def L(v):
    return f'<td class="rowlab">{v}</td>'


def t(v):
    return f'<td>{v}</td>'


P = []
A = P.append

A(f'''<title>토치를 든 계측 암</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap">
<style>{CSS}{EXTRA}</style>
{DEFS}
<div class="wrap">''')

# ══════════ 헤더 ══════════
A('''<header>
  <p class="eyebrow">위빙 LfD 캡처 리그 · 자체 계측 관절 암 상세설계 REV 1</p>
  <h1>토치를 든 계측 암</h1>
  <p class="lede">FARO Quantum X 의 STL 에서 7축 위상과 링크 비율을 읽어내고, 표준 프로브 자리에 실물 용접 건 — Lincoln Magnum PRO 550 (K2655-2) — 을 앉힌 버전으로 치수를 다시 냈다. 링크 비율은 그대로 살아남았고 단면 비율은 버려졌다 — 프로브 0.2 kg 이 말단 3.7 kg 으로 바뀌는 순간, 설계를 지배하는 것이 정확도에서 위빙 대역 공진으로 넘어가기 때문이다.</p>
  <dl class="specs">
    <div><dt>사용 반경</dt><dd>1,246 <small>mm · 기계적 1,293</small></dd></div>
    <div><dt>절대 정확도</dt><dd>0.107 <small>mm · RSS</small></dd></div>
    <div><dt>1차 공진</dt><dd>21.0 <small>Hz · 사용 반경</small></dd></div>
    <div><dt>위빙 재현 오차</dt><dd>0.99 <small>% · 허용 2 %</small></dd></div>
    <div><dt>자유도</dt><dd>7 <small>+ 마이크로 2</small></dd></div>
    <div><dt>페이로드</dt><dd>K2655-2 <small>Magnum PRO 550</small></dd></div>
  </dl>
</header>''')

A('''<div class="warn">
  <span class="k">전제 — 이 문서의 위치</span>
  <h2>이것은 결정 근거 문서 §6 의 C안이다. 그 문서가 지적한 함정은 이 설계로 사라지지 않는다.</h2>
  <p>§6 은 “완전 벤치마킹”의 세 해석 중 <b>A안(상용 암을 산다)</b> 을 연구 단계 최선, <b>B안(어댑터 키트 + SW)</b> 을 제품화 최단 경로로 판정했고, <b>C안(직접 만든다)</b> 에 대해서는 34 µm 가 기구 설계가 아니라 개체별 체적 캘리브레이션에서 나온다는 함정을 짚었다. 아래 오차 예산이 105 µm 에서 멈추는 것이 정확히 그 함정이고, 이 문서는 그것을 우회하지 않고 §7·§8 에서 정면으로 다룬다. 기구를 똑같이 만들어도 캘리브레이션 인프라 없이는 100~200 µm 에서 멈춘다 — 그 판정은 이 설계로 반증되지 않았다.</p>
</div>''')

# ══════════ §1 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§1</span>STL 에서 실제로 읽어낸 것</h2>
    <p>받은 <code>FARO-arm.stl</code> 은 바이너리 STL 14,852 삼각형, 헤더가 <code>STLB ASM 218.00.00.0000</code> 인 CAD 내보내기다. 색 속성이 8종으로 나뉘어 있고, 정점을 병합해 연결 성분을 세면 <b>독립 솔리드 9개</b>가 나온다. 이 9개가 베이스에서 프로브까지의 링크 체인이다.</p>
    <p>축을 뽑는 방법은 두 가지를 겹쳤다. 첫째로 인접한 두 솔리드의 최근접 정점 무리를 모아 그 중심을 <b>관절 중심</b>으로 잡았고, 둘째로 각 솔리드의 삼각형 법선을 면적 가중해 공분산 행렬을 만든 뒤 <b>최소 고유벡터</b>를 축 방향으로 삼았다. 원통면의 법선은 축에 수직인 평면을 채우므로 이 고유벡터가 곧 회전축이다.</p>
  </div>''')

A(table(
    ["솔리드", "삼각형", "관절", "접촉면 중심", "추정 축", "성격"],
    [[L("c6"), n("1,928"), L("J1"), n("(0, 18.15, 0)"), n("(0, 1, 0)"), t("베이스 요 · 연직")],
     [L("c8"), n("2,754"), L("J2"), n("(0, 40.04, 0)"), n("(0.96, 0.28, 0)"), t("어깨 피치")],
     [L("c5"), n("1,706"), L("J3"), n("(−0.41, 47.53, −0.09)"), n("(−0.14, 0.99, −0.03)"), t("상완 롤 · 링크와 평행")],
     [L("c7"), n("2,318"), L("J4"), n("(−7.82, 101.46, −1.61)"), n("(0.99, 0.02, 0.12)"), t("팔꿈치 피치")],
     [L("c3"), n("1,048"), L("J5"), n("(−11.54, 104.42, −2.34)"), n("(−0.46, −0.88, −0.09)"), t("전완 롤 · 링크와 평행")],
     [L("c4"), n("1,868"), L("J6"), n("(−38.82, 59.14, −7.63)"), n("(0.81, −0.58, 0.12)"), t("손목 피치")],
     [L("c1"), n("1,048"), L("J7"), n("(−38.38, 53.63, −7.88)"), n("(0.65, −0.11, 0.75)"), t("프로브 롤")],
     [L("c2 · c0"), n("1,304 · 878"), t("—"), t("—"), t("—"), t("핸들 · 프로브 팁")]],
    cls="k"))

A(fig("U_7축위상", "U", "7축 위상 — STL 벤치마크", "축척 0.45 px/mm · REV 1",
      "베이스에서 토치 TCP까지 7개 관절의 배치도. 요·피치, 롤·피치, 롤·피치·롤의 2-2-3 구성",
      "축 방향을 하나씩 세워 보면 <b>요·피치 │ 롤·피치 │ 롤·피치·롤</b> 의 2-2-3 배치가 그대로 나온다. 앞의 둘이 위치를, 가운데 둘이 팔꿈치를, 뒤의 셋이 자세를 만드는 구면 손목이다. 이 배치가 벤치마킹의 본체이고 — 상세설계 문서가 4축 관절 암으로 확보하려던 <b>여유 자유도</b>가 여기서는 위상 자체에 들어 있다. 좌상단 표가 링크 비율의 계승 여부이고, 튜브경 비율 한 줄만 붉게 표시한 것이 이 문서의 나머지 전부를 만든다."))

A('''<div class="prose">
    <p>비율은 세 개만 뽑으면 충분하다. 상완을 1로 놓았을 때 베이스 높이가 0.460, 전완이 1.059, 튜브 지름이 0.111이다. <b>전완이 상완보다 약간 길다</b>는 것은 관절형 암의 공통 규칙이고 — 팔꿈치를 접었을 때 손목이 어깨를 지나쳐 몸쪽으로 들어올 수 있어야 하향·상향 자세 전환이 된다.</p>
    <p>여기서 분명히 해 둘 것 하나. <b>STL 은 스케일을 정해 주지 않는다.</b> 이 모델은 단위가 없는 축소 모델이고, 링크 비율만 스케일 불변으로 살아 있다. 그래서 도달거리는 벤치마킹으로 정할 수 없고, 우리 작업 조건 — 심 길이, 작업 높이, 그리고 §2 가 밝히는 공진 — 이 정한다.</p>
  </div>
</section>''')

A('<hr class="rule">')

# ══════════ §2 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§2</span>프로브를 토치로 바꾸면 무엇이 무너지는가</h2>
    <p>FARO 의 말단은 볼 프로브 하나다. 우리 말단에는 실물 CO2 토치와, 위빙을 전담할 마이크로 스테이지 2축과, G10 절연 블록과 IMU 가 함께 달린다. 손목 중심 이후의 질량이 <b>0.2 kg 에서 3.7 kg 으로 18배</b>, TCP 레버가 <b>100 mm 에서 350 mm 로 3.5배</b>가 된다.</p>
  </div>''')

A(table(
    ["항목", "FARO 표준 프로브", "K2655-2 말단", "배수", "무엇을 무너뜨리나"],
    [[L("손목 이후 질량"), n("≈ 0.2 kg"), n("3.70 kg"), n("18×"),
      t("1차 공진이 √m 로 내려간다")],
     [L("TCP 레버"), n("≈ 100 mm"), n("408 mm"), n("4.1×"),
      t("손목 인코더 오차가 4.1배로 증폭된다")],
     [L("J2 중력 토크"), n("≈ 8 N·m"), n("51.0 N·m"), n("6.4×"),
      t("중력 보상 없이는 시연 자세가 바뀐다")],
     [L("J4 중력 토크"), n("≈ 2 N·m"), n("23.4 N·m"), n("12×"), t("같음")],
     [L("케이블"), t("신호선 1가닥"), t("15 ft 파워케이블"), t("—"),
      t("측력 5~20 N — 인코더가 못 읽는 링크 휨")],
     [L("위빙 가진"), t("없음"), n("0.5 ~ 3 Hz × ±3 mm"), t("—"),
      t("관성 반력이 공진에서 증폭된다")]]))

A('''<div class="prose">
    <p>이 중 <b>공진 하나가 나머지를 다 덮는다</b>. 중력 토크는 스프링으로 풀고, 레버 증폭은 인코더 등급으로 사고, 케이블은 외부 지지로 끊을 수 있다. 그런데 공진은 계측되지 않는 변형이라 후처리로도 지울 수 없다 — 상세설계 문서가 세운 판정 기준 “계측되지 않는 변형을 만들지 않는다”가 여기에 그대로 걸린다.</p>
    <p>기준선은 21 Hz 다. 결정 근거 문서 §1 이 확정 위빙 사양 0.5~3 Hz 에서 <code>weave_params.extract()</code> 의 진폭 오차 2 % 로 역산해 f<sub>n</sub> ≥ 20.9 Hz 를 얻었고, 수용 시험 3번이 그것을 그대로 쓴다.</p>
  </div>''')

A('''<pre class="calc"><span class="c"># 완전신장 TCP 횡강성 → 1차 공진. 손목 이후 등가질량 3.70 kg</span>
필요 강성  k ≥ m·(2πf)²  =  3.70 × (2π × 21)²  =  <span class="ok">64.4 N/mm</span>

<span class="c"># 계단 캔틸레버 + 관절 회전 컴플라이언스 (E = 70 GPa 준등방 CFRP, K_joint = 22 kN·m/rad)</span>
Ø60 / Ø55 × t3   FARO 비율 그대로   k = 22.6 N/mm   f_n = <span class="no">12.4 Hz</span>   미달
Ø70 / Ø60 × t3                      k = 34.9 N/mm   f_n = <span class="no">15.4 Hz</span>   미달
Ø80 / Ø70 × t3                      k = 54.2 N/mm   f_n = <span class="no">19.3 Hz</span>   미달
Ø85 / Ø75 × t3   <span class="ok">채택</span>              k = 64.5 N/mm   f_n = <span class="ok">21.0 Hz</span>   사용 반경 1,246 에서
</pre>''')

A(fig("V_공진포락선", "V", "공진 포락선 — 단면과 작업 반경", "계산 곡선 · REV 1",
      "튜브 지름 4종에 대한 도달거리별 1차 공진 곡선과 21 Hz 수용 기준선",
      "곡선은 그림용 근사가 아니라 위 계산서와 <b>같은 식에서 뽑았다</b>. 읽는 법이 둘이다. 세로로 읽으면 단면 선정이고, 가로로 읽으면 <b>작업 반경</b>이다 — Ø70 이라면 1,006 mm 에서, Ø80 이라면 1,166 mm 에서 기준선을 만나고 그 너머는 쓸 수 없는 팔이 된다. 즉 이 리그에서 작업 반경을 정하는 것은 링크 길이가 아니라 위빙 대역이다. Ø85 를 골라야 목표 1,246 mm 가 겨우 살아남는다."))

A('''<div class="prose">
    <p>여기서 이 리그의 사양이 둘로 갈린다. <b>기계적 도달은 1,293 mm 지만 쓸 수 있는 반경은 1,246 mm</b> 다. 그 너머로 팔을 펴면 기구적으로 닿기는 하되 위빙 대역이 공진에 물려 <code>extract()</code> 가 진폭을 못 뽑는다. 팔을 조금만 접으면 강성이 1/L³ 로 회복돼 1,000 mm 에서 29 Hz, 900 mm 에서 34 Hz 가 되고 실제 용접 자세 대부분이 그 영역이다. 다만 여유가 얇다는 것은 <b>말단 질량이 예산을 넘으면 곧바로 반경이 깎인다</b>는 뜻이고, 그래서 §5 의 이동질량 예산이 장식이 아니다.</p>
  </div>
</section>''')

A('<hr class="rule">')

# ══════════ §3 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§3</span>확정 치수</h2>
    <p>L4 만 우리가 정한 값이 아니다 — 손목 중심에서 노즐 팁까지 408 mm 는 <b>K2655-2 의 실측 형상과 장착 방식이 정하는 값</b>이고, 여기서부터 거꾸로 L2·L3 가 나왔다. 목표 사용 반경 1,246 mm 에서 L4 를 빼면 838 mm 가 남고, 그것을 STL 의 1.059 비율로 가르면 430 과 455 다. 장착이 L4 를 어떻게 정하는지는 §5 에 있다.</p>
  </div>''')

A(table(
    ["구간", "치수", "부재", "STL 비율", "확정 비율", "비고"],
    [[L("L1 베이스→어깨"), n("200 mm"), t("알루미늄 하우징"), n("0.460"), n("0.465"),
      t("삼각대 헤드 위 J1 축까지")],
     [L("L2 상완"), n("430 mm"), t("CFRP Ø85 × t3"), n("1.000"), n("1.000"), t("기준")],
     [L("L3 전완"), n("455 mm"), t("CFRP Ø75 × t3"), n("1.059"), n("1.058"), t("STL 비율 계승")],
     [L("L4 손목→TCP"), n("408 mm"), t("스테이지 + G10 + K2655-2"), t("0.208 (프로브)"), n("0.949"),
      t("건 실측 형상이 정한다 — 계승하지 않음")],
     [L("튜브경 / L2"), n("Ø85"), t("—"), n("0.111"), n("0.198"),
      t("위빙 대역이 정한다 — 계승하지 않음")]],
    foot=[L("사용 반경"), n("1,246 mm"), t("기계적 도달 1,293"), t(""), t(""),
          t("21 Hz 를 만족하는 최대값")]))

A(table(
    ["관절", "축", "가동 범위", "인코더 등급", "TCP 레버", "오차 기여"],
    [[L("J1 베이스 요"), t("연직"), n("± 180°"), n("± 5″"), n("1,246 mm"), n("30.2 µm")],
     [L("J2 어깨 피치"), t("수평"), n("−30° ~ +150°"), n("± 5″"), n("1,246 mm"), n("30.2 µm")],
     [L("J3 상완 롤"), t("링크축"), n("± 170°"), n("± 10″"), n("863 mm"), n("41.9 µm")],
     [L("J4 팔꿈치 피치"), t("수평"), n("−10° ~ +160°"), n("± 5″"), n("863 mm"), n("20.9 µm")],
     [L("J5 전완 롤"), t("링크축"), n("± 170°"), n("± 10″"), n("289 mm"), n("14.0 µm")],
     [L("J6 손목 피치"), t("수평"), n("± 120°"), n("± 10″"), n("408 mm"), n("19.8 µm")],
     [L("J7 토치 롤"), t("토치축"), n("± 180°"), n("± 30″"), n("78 mm"), n("11.3 µm")]],
    foot=[L("RSS"), t(""), t(""), t("혼합 등급"), t(""), n("68.8 µm")]))

A('''<div class="prose">
    <p>등급을 섞은 것이 이 표의 요점이다. 오차 기여는 <b>레버에 정비례</b>하므로 균일 등급은 돈을 잘못 쓰는 방법이다. 전 관절을 상세설계 문서가 4축 암에 잡았던 ±30″ 로 하면 TCP 에서 310 µm 가 나와 절대 정확도 목표 0.20 mm 를 그 항 하나로 넘겨 버리고, 반대로 전 관절을 FARO 급 ±2″ 로 하면 21 µm 까지 내려가지만 인코더 값만 수천만 원이 된다. J1·J2·J4 세 축에만 ±5″ 를 쓰고 손목 셋을 ±10~30″ 로 내리면 69 µm 로 끝난다. 건이 커지며 J6 레버가 350 → 408 로 늘었지만 J7 레버는 100 → 78 로 <b>줄었다</b> — 배럴을 옆으로 밀면서 TCP 가 롤 축 쪽으로 당겨졌기 때문이다.</p>
  </div>
</section>''')

A('<hr class="rule">')

# ══════════ §4 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§4</span>중력 보상 — 무영장력이어야 하는 이유</h2>
    <p>7축 중 중력 토크가 걸리는 것은 <b>J2 와 J4 둘뿐</b>이다. 나머지 다섯은 롤 축이거나 레버가 짧다. 그래서 보상은 두 군데만 하면 되고, 그 둘의 크기가 51.0 N·m 와 23.4 N·m 다. 보상하지 않으면 팁 환산 42 N — 용접사가 4 kg 짜리 팔을 계속 들고 시연하는 셈이 되고, 그 피로가 궤적을 바꾼다. 시연을 왜곡하지 않는 것이 이 리그의 첫 번째 요구사항이므로 이것은 편의 기능이 아니다.</p>
  </div>''')

A(fig("X_무영장력", "X", "무영장력 중력 보상", "축척 없음 · REV 1",
      "피벗 바로 위 고정점에서 링크로 이어진 자유장 0 스프링의 기하와, 보상 방식별 잔여 불균형 곡선",
      "중력 토크는 m·g·L·sinφ 인데 선형 토션 스프링은 φ 의 <b>1차</b>식이라 한 점에서만 맞는다. 고정점을 피벗 바로 위 거리 a 에 두고 링크의 거리 b 에 자유장 0 스프링을 걸면 스프링 토크가 정확히 k·a·b·sinφ 가 되어 <b>전 구간에서 상쇄</b>된다. 앵글포이즈 램프와 LaCoste 중력계가 같은 기하다. 오른쪽 곡선을 보면 정력 장치조차 작업 범위 양 끝과 중앙에서 12.6 N·m 를 남긴다."))

A('''<pre class="calc"><span class="c"># 자세별 중력 토크의 합. 링크 수평일 때가 최대</span>
J2 어깨    Σ m·g·d = 51.0 N·m      a = 150, b = 120 mm  →  k = 2,833 N/m,  최대 스프링력 544 N
J4 팔꿈치  Σ m·g·d = 23.4 N·m      a =  90, b =  80 mm  →  k = 3,250 N/m,  최대 스프링력 391 N

<span class="c"># 작업 범위 φ = 30°~150° 잔여 불균형</span>
보상 없음        51.0 N·m    팁 환산 <span class="no">42.5 N</span>
선형 토션 스프링  17.0 N·m    팁 환산 <span class="no">14.2 N</span>   <span class="c">← 정력 장치보다 못하다</span>
정력 장치        12.6 N·m    팁 환산 <span class="no">10.5 N</span>
무영장력 기하     <span class="ok">0.0 N·m</span>    팁 환산 <span class="ok">0.0 N</span>
</pre>''')

A('''<div class="prose">
    <h3>스프링이 푸는 문제와 못 푸는 문제</h3>
    <p>결정 근거 문서 §6 이 정리한 구분을 그대로 가져온다. 스프링은 <b>결정론적인 자중 토크 하나만</b> 푼다.</p>
  </div>''')

A(table(
    ["원인", "크기", "성질", "스프링", "비고"],
    [[L("용접사 지지 피로"), n("51.0 N·m"), t("결정론적"), t('<span class="chip ok">해결</span>'),
      t("이것이 스프링의 진짜 값이다")],
     [L("페이로드 자중 링크 휨"), n("12.8 N → 111 µm"), t("자세의 함수"),
      t('<span class="chip mid">못함</span>'),
      t("스프링은 <b>관절</b>에, 휨은 <b>링크</b>에 있다. 토치를 단 상태로 재캘리브레이션하면 모델에 흡수된다")],
     [L("케이블 드래그"), n("5~20 N → 76~303 µm"), t("비결정론적"),
      t('<span class="chip no">못함</span>'), t("캘리브레이션으로도 못 지운다 — §6")],
     [L("위빙 관성"), n("1.8 kg × ω²A"), t("동적"), t('<span class="chip no">못함</span>'),
      t("중력 보상은 무게를 없애지 질량을 없애지 못한다")],
     [L("관절 마찰 · 히스테리시스"), t("—"), t("—"), t('<span class="chip no">악화</span>'),
      t("스프링 앵커가 스틱슬립을 더한다")]]))

A('''<div class="prose">
    <p>마지막 줄이 이 절의 설계 제약을 만든다. FARO 의 24 µm 반복도는 관절 마찰이 낮고 <b>일정해서</b> 나오는 값인데, 어깨에 544 N 짜리 스프링을 걸면 그 하중이 계측 베어링을 그대로 지나가 예압이 바뀌고 스틱슬립이 생긴다. 그래서 <b>하중 경로를 분리한다</b> — 스프링 앵커와 반력은 관절 하우징 외측의 별도 슬리브 베어링이 받고, 인코더가 물려 있는 예압 앵귤러컨택트 쌍에는 링크 자중과 페이로드만 지나가게 한다. 스프링 양단은 볼조인트가 아니라 크로스 플렉셔로 물려 마찰 자체를 없앤다.</p>
    <p>실물 자유장 0 스프링은 존재하지 않으므로, 인장 스프링을 <b>케이블과 풀리로 되접어</b> 등가 무영장력을 만든다. 조립 시 a·b 를 미세 조정할 수 있게 앵커를 슬롯에 앉히고, 토치를 교체하면 여기를 다시 맞춘다.</p>
  </div>
</section>''')

A('<hr class="rule">')

# ══════════ §5 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§5</span>페이로드 확정 — Lincoln Magnum PRO 550 (K2655-2)</h2>
    <p>설계는 “실물 CO2 토치 0.85~1.10 kg” 이라는 가정으로 출발했다. 실물이 정해지면서 그 가정을 실측으로 대체했다. 받은 STEP(AP203, SolidWorks 2018, mm, 단일 솔리드 21,280점/1,584면)에서 원(CIRCLE) 중심 궤적을 추적하면 형상이 그대로 나온다.</p>
  </div>''')

A(table(
    ["항목", "실측", "가정이었던 값", "무엇이 달라지나"],
    [[L("배럴"), n("Ø36.2 × 243 mm"), t("—"), t("새들 클램프가 물 면. 후방 Ø36.2 구간이 유일한 평행면이다")],
     [L("건 튜브"), n("Ø19.05, R136.5 × 60°"), n("45° 직선 벤트"), t("카탈로그 건튜브 KP2869-60 과 일치")],
     [L("TCP"), n("(0, −303.9, +167.6)"), n("축 335 · 옆 100"), t("옆 오프셋이 1.7배 — J7 레버와 장착을 다시 잡게 만든다")],
     [L("후단 → TCP"), n("축 418 · 옆 168"), t("—"), t("건 전장이 450 mm. 손목에 동축으로 못 단다")],
     [L("헤드 질량"), n("≈ 1.006 kg"), n("0.85 ~ 1.10 kg"), t("가정 안에 들어온다 — 질량은 문제가 아니었다")],
     [L("정격"), n("550 A · CO2 100 %"), n("100 ~ 300 A"), t("G10 절연은 그대로 충분. 시연 전류는 그보다 낮다")]]))

A('''<div class="prose">
    <p>질량이 가정 안에 들어온 것은 우연이 아니다. 550 A 건인데도 헤드가 1 kg 인 이유는 <b>무게가 케이블에 있기</b> 때문이고, 그 케이블은 §6 대로 어차피 외부 지지한다. Lincoln 은 건 단품 무게를 공개하지 않아 형상과 재질로 역산했다 — 배럴 셸 91 g + 도체관 108 + 건튜브 262 + 노즐 105 + 나머지 440.</p>
    <h3>문제는 길이였고, 장착이 그것을 정한다</h3>
    <p>건 전장이 450 mm 라 손목 축에 동축으로 달면 손잡이와 후단이 마이크로 스테이지와 손목을 관통한다. 배럴을 옆으로 밀어 손잡이가 손목 곁을 지나가게 해야 하는데, <b>얼마나 밀어야 하는지는 계산이 아니라 검사로 정했다</b> — 3D 모델에서 J6·J7 을 전 범위로 훑으며 건과 전완·손목·스테이지의 최소 거리를 쟀다.</p>
  </div>''')

A('''<pre class="calc"><span class="c"># 오프셋별 최소 클리어런스 (J6 ±120° × J7 ±180° 스윕, 꼭짓점 표본)</span>
오프셋  60 mm →  <span class="no">1.9 mm</span>   전완과 스친다
오프셋  70 mm →  <span class="no">1.5 mm</span>
오프셋  80 mm →  <span class="no">5.1 mm</span>
오프셋  90 mm →  <span class="ok">14.6 mm</span>   <span class="c">채택 · L4 = 408.3 mm (축 400.9, 옆 77.6)</span>
오프셋 100 mm →  22.4 mm   <span class="c">브래킷만 길어지고 얻는 것이 없다</span>
</pre>''')

A(fig("Y_말단상세", "Y", "말단 상세 — 손목 · 절연 · K2655-2", "Scale 1:1.28 · 단위 mm · REV 2",
      "J6·J7 손목 아래로 마이크로 스테이지, G10, 90 mm 오프셋 브래킷과 Lincoln K2655-2 건이 달린 단면도",
      "쌓는 <b>순서</b>는 페이로드가 바뀌어도 그대로다. 마이크로 스테이지가 손목 <b>아래</b>라야 J5·J6·J7 이 돌 때 위빙 평면이 자동 정렬되고, G10 이 스테이지 <b>아래</b>라야 수백 A 가 크로스롤러의 구름 접촉을 타지 않는다. 새로 붙은 것은 <b>90 mm 오프셋 브래킷</b> 하나이고, 그것이 이 페이로드를 물리적으로 성립시킨다."))

A('''<div class="prose">
    <p>오프셋은 공짜가 아니다. 브래킷이 캔틸레버가 되어 마이크로 스테이지에 <b>1.59 N·m 편심 모멘트</b>를 준다(1.8 kg × 90 mm). 크로스롤러는 모멘트를 받지만, 이 리그에서 스테이지의 사양은 하중이 아니라 <b>마찰 0.10 N</b> 이다 — 편심 하중이 마찰을 얼마나 올리는지가 새로 생긴 확인 항목이고 §11 에 넣었다.</p>
    <p>이동질량 예산은 지켜졌다. K2655-2 헤드 1.006 + G10 0.10 + 오프셋 브래킷·클램프 0.25 + IMU 0.02 + 상부 테이블 0.25 = <b>1.63 kg</b> 으로 1.8 kg 안이다. 케이블은 클램프 뒤에서 잡고 서비스 루프를 남긴다.</p>
  </div>
</section>''')

A('<hr class="rule">')

# ══════════ §6 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§6</span>케이블 — 인코더가 못 보는 오차</h2>
    <p>인코더는 <b>관절 각도</b>를 읽지 링크가 휘는 것을 못 읽는다. 그래서 팁에 걸리는 측력은 통째로 미계측 오차가 된다. 결정 근거 문서 §6 이 상용 암을 평가하며 이것을 실격 요인 1번으로 짚었고, 자체 설계에서도 사정이 같다.</p>
  </div>''')

A(table(
    ["팁 측력", "TCP 변위", "절대 정확도 목표 대비", "판정"],
    [[n("5 N"), n("76 µm"), n("38 %"), t('<span class="chip mid">예산 잠식</span>')],
     [n("10 N"), n("151 µm"), n("76 %"), t('<span class="chip no">사실상 전부</span>')],
     [n("20 N"), n("303 µm"), n("152 %"), t('<span class="chip no">초과</span>')]]))

A('''<div class="prose">
    <p>CO2 파워케이블을 암에 매다는 순간 정확도 사양이 무의미해진다. <b>별도 스탠드 + 케이블 밸런서로 외부 지지하는 것이 필수 조건</b>이고 선택 사항이 아니다. 도면 W 의 ⑨ 가 그것이며, 케이블이 암에 닿는 유일한 지점은 J6 고정부의 클램프 하나다. 밸런서에서 그 클램프까지는 서비스 루프로 느슨하게 남겨 장력이 걸리지 않게 한다.</p>
  </div>''')

A(fig("W_전체조립", "W", "전체 조립 — 측면", "축척 0.30 px/mm · REV 1",
      "삼각대에 올린 7축 암이 모재 위 토치를 잡고 있고, 파워케이블은 별도 스탠드의 밸런서가 받는 측면도",
      "바닥 앵커가 없다. 삼각대 또는 마그넷 베이스에 올리고 φ700 면적만 쓰며, 이동은 케이스 하나로 끝난다 — 300 kg 문형 리그를 버리고 얻은 것이 이것이다. 계측 경로(청록)와 전류 경로(주황)가 도면 안에서 한 번도 만나지 않는 것을 확인할 것.",
      legend=[
          "삼각대 · 마그넷 베이스 — 무앵커, φ700",
          "J1 베이스 요 하우징 — 인코더 ±5″, 예압 앵귤러컨택트 쌍",
          "J2 어깨 + 무영장력 스프링 (k 2,833 N/m) — 하중 경로 분리 슬리브",
          "상완 CFRP Ø85 × t3, L430 — J3 롤 내장",
          "J4 팔꿈치 + 무영장력 스프링 (k 3,250 N/m)",
          "전완 CFRP Ø75 × t3, L455 — J5 롤 내장",
          "J6 · J7 구면 손목 — 세 축이 한 점에서 만난다",
          "마이크로 스테이지 2축 + G10 + 토치 + IMU (도면 Y)",
          "케이블 밸런서 스탠드 — 암과 완전 분리, §6 의 필수 조건",
          "접지 클램프 — 반드시 모재에, 아크 가까이"]))

A('</section>')

A('<hr class="rule">')

# ══════════ §7 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§7</span>오차 예산 — 그리고 그것이 멈추는 지점</h2>
    <p>완전신장 · 케이블 외부 지지 · 온도 ±2 ℃ 조건이다. 인코더 항이 지배하지만 압도하지는 않는다는 점이 중요하다 — 나머지 넷이 비슷한 크기로 남아 있어서, 인코더만 더 좋은 것으로 바꿔도 총합은 크게 안 내려간다.</p>
  </div>''')

A(table(
    ["항", "값", "성격", "줄이는 방법"],
    [[L("인코더 7축 RSS"), n("68.8 µm"), t("랜덤"), t("등급 상향 — 비용이 급격히 는다")],
     [L("DH 동정 잔차"), n("45.0 µm"), t("계통"), t("다자세 캘리브레이션 — §8")],
     [L("관절 유격 · 베어링 런아웃"), n("40.0 µm"), t("랜덤"), t("예압 상향 — 마찰과 상충")],
     [L("링크 휨 잔차 (자중 LUT 후)"), n("35.0 µm"), t("계통"), t("자세별 LUT 정밀화")],
     [L("열 ±2 ℃"), n("30.0 µm"), t("계통"), t("링크별 온도 센서 + 모델")],
     [L("TCP 피벗 캘리브레이션"), n("30.0 µm"), t("계통"), t("측정 자세 수 증가")],
     [L("마이크로 스테이지 2축"), n("7.0 µm"), t("랜덤"), t("이미 충분")]],
    foot=[L("RSS"), n("107.0 µm"), t("목표 ≤ 200 µm"), t('<span class="chip ok">통과</span>')]))

A('''<div class="answers">
  <section>
    <p class="q">우리 값</p>
    <p class="a"><em>107 µm</em> · 반복도 목표 50 µm</p>
    <p>혼합 등급 인코더, 자체 캘리브레이션. 절대 정확도 목표 0.20 mm 를 통과하고, 재생 대상 myCobot 280 의 반복도 ±500 µm 에 비하면 5배 여유가 있다.</p>
  </section>
  <section>
    <p class="q">FARO Quantum X 2.5 m</p>
    <p class="a"><em>34 µm</em> · 반복도 24 µm</p>
    <p>3.1배 더 정확하다. 아크초급 광학 인코더, 링크별 온도 보상, 그리고 B89.4.22 인증 체적 캘리브레이션의 결과다.</p>
  </section>
  <section>
    <p class="q">문형 리그 (폐기)</p>
    <p class="a"><em>146 µm</em> · ~300 kg</p>
    <p>이 암은 그보다 1.4배 정확하고 28배 가볍다. 다만 그 비교는 우리끼리의 비교이고, 아래 한 문단이 더 중요하다.</p>
  </section>
</div>''')

A('''<div class="prose">
    <p><b>107 과 34 사이의 3배는 기구로 메울 수 없다.</b> 위 표에서 인코더를 FARO 급 ±2″ 로 전부 바꿔 보면 인코더 항이 21 µm 로 내려가지만 총합은 86 µm 에 그친다 — 나머지 계통 항 넷(DH·링크 휨·열·피벗)이 그대로 남기 때문이다. 그 넷은 부품을 사서 줄이는 항이 아니라 <b>캘리브레이션으로 줄이는 항</b>이고, 결정 근거 문서 §6 이 “해자가 기구가 아니라 캘리브레이션에 있다”고 쓴 것이 정확히 이 구조다. 이 설계가 그 판정을 확인해 준 셈이다.</p>
    <p>실무적으로는 이렇게 읽는 것이 맞다. 자체 암으로 <b>100 µm 급은 설계로 도달할 수 있고</b>, 그 아래로 내려가려면 인증 아티팩트와 다자세 동정 체계에 별도로 투자해야 한다. 그리고 100 µm 급이면 이 파이프라인의 요구 — 절대 정확도 0.20 mm, 위빙 진폭 오차 2 % — 는 이미 충족된다.</p>
  </div>
</section>''')

A('<hr class="rule">')

# ══════════ §8 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§8</span>캘리브레이션 — 여기가 실제 개발 항목이다</h2>
    <p>§7 이 보여준 대로 계통 항 넷이 총합의 절반을 차지하고, 그것은 전부 이 절에서 줄인다. 기구 도면보다 이쪽이 일정과 비용의 실체다.</p>
  </div>''')

A('''<ol class="steps">
  <li><span class="n">1</span><span class="b"><h3>관절 영점 · 인코더 편심 보정</h3>
    <p>각 관절을 전 범위로 돌리며 인코더 1회전당 오차의 1차·2차 하모닉을 뽑아 편심을 보정한다. 링 인코더 오차의 지배 성분이 편심이라 이것만으로 등급 한 단계 값을 번다.</p></span><span class="when">제작 시 1회</span></li>
  <li><span class="n">2</span><span class="b"><h3>DH 파라미터 다자세 동정</h3>
    <p>기준구 또는 기준 원뿔 소켓에 TCP 를 고정한 채 팔의 자세를 30~50가지로 바꿔 가며 인코더를 기록하고, 링크 길이·영점·축 비틀림·직각도를 최소자승으로 동정한다. <b>오차 예산의 45 µm 항이 이 동정의 품질이다.</b></p></span><span class="when">제작 시 1회</span></li>
  <li><span class="n">3</span><span class="b"><h3>자중 휨 LUT</h3>
    <p>토치를 단 상태에서 J2·J4 각도 격자마다 기준구 위치를 재측정해 자세의 함수로 휨 표를 만든다. 자중 휨은 결정론적이라 표로 지워진다 — 지워지지 않는 것은 케이블 드래그뿐이다.</p></span><span class="when">토치 교체 시</span></li>
  <li><span class="n">4</span><span class="b"><h3>온도 모델</h3>
    <p>상완·전완·베이스 3점에 온도 센서를 심고, 링크 길이의 온도 의존성을 실측해 보정 계수를 얻는다. CFRP 와 알루미늄 하우징의 팽창계수가 달라 혼합 항이 남는다. 시연 전 30분 웜업을 절차에 넣는다.</p></span><span class="when">계절별 재확인</span></li>
  <li><span class="n">5</span><span class="b"><h3>TCP 피벗 + IMU 회전 오프셋</h3>
    <p>팁을 한 점에 고정한 채 토치를 여러 자세로 돌려 TCP 오프셋을 구하고, 같은 데이터로 IMU↔토치 회전 오프셋을 함께 동정한다. 상세설계 문서의 절차 8번을 그대로 쓴다.</p></span><span class="when">토치 교체 시</span></li>
  <li><span class="n">6</span><span class="b"><h3>마이크로 스테이지 영점 · 스케일</h3>
    <p>게이지 블록으로 두 축의 영점과 계수를 검정한다. 위빙 진폭 정확도를 직접 결정하므로 가장 정성 들일 항목이다.</p></span><span class="when">월 1회</span></li>
  <li><span class="n">7</span><span class="b"><h3>체적 검증</h3>
    <p>기준 스케일 바를 작업 체적 안 여러 위치·자세에 놓고 2점 거리를 재측정한다. B89.4.22 의 축소판이며, 여기서 나오는 잔차가 이 암의 공표 가능한 정확도다. <b>이 시험을 통과하기 전의 105 µm 는 계산값이지 실측값이 아니다.</b></p></span><span class="when">제작 시 · 연 1회</span></li>
</ol>''')

A('</section>')

A('<hr class="rule">')

# ══════════ §9 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§9</span>BOM</h2>
    <p>문형 리그의 ₩771 만이 기둥·빔·가새·에어 밸런서에 쓰였다면, 여기서는 그 돈이 통째로 <b>인코더와 베어링</b>으로 옮겨간다. 구조가 싸지고 계측이 비싸지는 것이 관절형으로 옮기며 생기는 변화다.</p>
  </div>''')

A(table(
    ["항목", "사양", "개략가"],
    [[L("로터리 인코더 ±5″ ×3"), t("J1·J2·J4 — 중공 링 인코더, 차동 출력"), n("₩450만")],
     [L("로터리 인코더 ±10″ ×3"), t("J3·J5·J6 — 소형 중공 링"), n("₩180만")],
     [L("로터리 인코더 ±30″ ×1"), t("J7 토치 롤"), n("₩30만")],
     [L("예압 앵귤러컨택트 베어링 ×7조"), t("정밀 등급, 정위치 예압, 씰 없음"), n("₩140만")],
     [L("CFRP 링크 2본"), t("Ø85 × t3 L430 · Ø75 × t3 L455, 인서트 접착"), n("₩60만")],
     [L("관절 하우징 가공 ×7"), t("알루미늄 7075, 5축 가공, 베어링 시트 정밀 보링"), n("₩220만")],
     [L("무영장력 중력 보상 ×2"), t("인장 스프링 + 케이블·풀리, 크로스 플렉셔 앵커, 하중 경로 분리 슬리브"), n("₩85만")],
     [L("마이크로 스테이지"), t("크로스롤러 XY ±30, 무씰, 소형 스케일 2ch, 케이블 클램프"), n("₩95만")],
     [L("말단 · IMU · 전자"), t("G10 절연 블록, 토치 클램프, ICM-42688-P, Teensy 4.1, 카운터 보드 9ch"), n("₩62만")],
     [L("삼각대 · 마그넷 베이스"), t("측량용 중하중 삼각대 + 3점 키네마틱 마운트"), n("₩45만")],
     [L("케이블 밸런서 스탠드"), t("독립 스탠드 + 스프링 밸런서 — §6 의 필수 조건"), n("₩35만")],
     [L("캘리브레이션 아티팩트"), t("기준구 세트 + 원뿔 소켓 + 기준 스케일 바 (§8)"), n("₩120만")],
     [L("배선 · 인클로저 · 퍼지"), t("차동 전송, 페라이트, 옵토 아이솔레이션, 양압 배관, 컨포멀 코팅"), n("₩40만")],
     [L("조립 · 도장 · 예비"), t("—"), n("₩60만")]],
    foot=[L("합계"), t("계측(인코더+베어링+아티팩트)이 ₩920만으로 전체의 60 % — 구조가 아니라 계측에 돈이 간다"),
          n("₩1,622만")]))

A('''<div class="prose">
    <p>결정 근거 문서 §6 의 세 안과 나란히 두면 위치가 분명해진다. A안(상용 암 구매)이 ₩7,000만~1.2억, B안(어댑터 키트 + SW)이 개발비만, 이 C안이 기구 ₩1,622만 + 캘리브레이션 개발 공수다. <b>기구 비용이 A안의 1/5 이라는 것이 C안의 유일한 장점이고, 나머지는 전부 리스크다</b> — 특히 §8 의 7단계가 일정에 얼마나 붙을지가 데이터시트에 없는 값이다.</p>
  </div>
</section>''')

A('<hr class="rule">')

# ══════════ §10 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§10</span>수용 시험</h2>
    <p>상세설계 문서의 6항목을 그대로 상속하고, 관절형으로 바뀌며 새로 생긴 두 항목(7·8)을 더한다. 번호와 합격 기준을 바꾸지 않은 것은 두 리그의 결과를 직접 비교할 수 있게 하기 위해서다.</p>
  </div>''')

A(table(
    ["#", "항목", "방법", "합격 기준"],
    [[n("1"), L("반복도"), t("고정 원뿔 소켓 20회 터치, 자세를 바꿔가며"), n("σ ≤ 0.05 mm")],
     [n("2"), L("절대 정확도"), t("기준 스케일 바 2점 거리를 체적 내 9위치에서"), n("오차 ≤ 0.20 mm")],
     [n("3"), L("1차 공진 · 정적 강성"),
      t("완전신장 자세에서 임팩트 해머 + 토치 IMU 가속도 FFT, 푸시풀 게이지로 k"),
      n("f_n ≥ 21 Hz<br>k ≥ 64 N/mm<br>(계산 21.3 / 66.0)")],
     [n("4"), L("위빙 재현"),
      t("1·2·3 Hz × 진폭 2·3·5 mm 주입 후 <code>weave_params.extract()</code> 로 되뽑기"),
      n("진폭 오차 ≤ 2 %<br>(계산 0.99 %)")],
     [n("4b"), L("위빙 평면 자동 정렬"), t("2G·3G 세팅에서 수직 성분 포함 삼각 위빙 주입"), n("수직 성분 누락 0")],
     [n("4d"), L("특이점 회피"), t("1G → 2G·3G → 4G 연속 전환하며 7축 야코비안 조건수 기록"),
      n("조건수 ≤ 20<br>전 구간 연속")],
     [n("4c"), L("투트랙 일치도"), t("인코더 자세와 IMU 자세 동시 기록"), n("RMS ≤ 0.3°")],
     [n("5"), L("TCP 마찰"), t("푸시풀 게이지. 위빙축과 진행축 각각"), n("위빙 ≤ 0.15 N<br>진행 ≤ 2 N")],
     [n("6"), L("간섭 검증"), t("동일 시연을 암 부착/미부착으로 수행, IMU 스펙트럼 비교"),
      n("고조파 분포 유지<br>속도 드리프트 ≤ 5 %")],
     [n("7"), L("중력 보상 잔여력"),
      t("<b>신규.</b> J2·J4 를 30°~150° 로 훑으며 팁에 걸리는 힘을 푸시풀 게이지로 연속 측정"),
      n("잔여력 ≤ 2 N<br>전 구간")],
     [n("8"), L("케이블 외부 지지 검증"),
      t("<b>신규.</b> 케이블 부착/미부착으로 동일 기준점 반복 측정, 밸런서 스트로크 전 구간에서"),
      n("차이 ≤ 30 µm")]]))

A('''<div class="prose">
    <p>순서를 바꾸지 않는다. 3번이 미달이면 4번(위빙 재현)은 의미가 없다. 3번 미달 시의 처방도 문형 리그와 달라진다 — 거기서는 가새와 앵커였지만 여기서는 ① <b>작업 반경 축소</b>(도면 V 를 다시 읽어 21 Hz 를 만족하는 반경으로 운용 범위를 자른다) → ② 말단 이동질량 재검토 → ③ 튜브 Ø85 → Ø90 확대 순이다. ①이 먼저인 이유는 돈이 들지 않고, 도면 V 가 이미 그 답을 갖고 있기 때문이다.</p>
  </div>
</section>''')

A('<hr class="rule">')

# ══════════ §11 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§11</span>가정하지 않고 재야 할 것</h2>
    <p>결정 근거 문서 §6 이 상용 암에 대해 남긴 미검증 항목 셋은 자체 설계에서도 그대로 살아 있고, 여기에 자체 개발이라서 새로 생긴 것 둘이 붙는다.</p>
  </div>''')

A(table(
    ["#", "무엇을", "왜 계산으로 못 끝내나", "판정선"],
    [[n("1"), L("동적 추종"),
      t("공진 계산은 관절 강성 K = 22 kN·m/rad 을 가정한 값이다. 실물 예압 베어링 + 하우징의 합성 강성은 조립 품질이 정한다"),
      n("진폭 오차 ≤ 2 %")],
     [n("2"), L("링크 휨"),
      t("CFRP 튜브의 E 는 권선 각도에 따라 60~130 GPa 로 흩어진다. 70 GPa 로 잡은 것은 보수적 가정이지 실측이 아니다"),
      n("k ≥ 64 N/mm")],
     [n("3"), L("아크 EMI"),
      t("300 A 아크 옆의 링 인코더 카운트 드롭은 차폐·접지 실장이 정한다. TIG HF 아크 스타트가 최악"),
      n("카운트 드롭 0")],
     [n("4"), L("스프링 마찰 침투"),
      t("<b>신규.</b> 하중 경로 분리가 설계 의도대로 되는지는 조립 후에만 안다. 반복도가 이것으로 무너질 수 있다"),
      n("수용 시험 1·7")],
     [n("4b"), L("편심 하중이 마이크로 마찰에 미치는 영향"),
      t("<b>신규.</b> 90 mm 오프셋 브래킷이 스테이지에 1.59 N·m 를 준다. 크로스롤러가 모멘트를 견디는 것과 마찰 0.10 N 을 유지하는 것은 다른 문제다"),
      n("수용 시험 5")],
     [n("5"), L("캘리브레이션 수렴"),
      t("<b>신규.</b> DH 동정이 45 µm 잔차로 수렴한다는 것은 가정이다. 자세 조건수가 나쁘면 그 두 배로 남는다"),
      n("수용 시험 2")]]))

A('''<div class="prose">
    <p>이 중 4·4b·5 번이 C안 고유의 위험이고, 둘 다 <b>기구를 만들기 전에는 답이 안 나온다</b>. 그래서 순서를 이렇게 제안한다 — 전체 암을 만들기 전에 <b>J2 단일 관절 시제품</b> 하나를 먼저 만들어 인코더·예압 베어링·무영장력 스프링·하중 경로 분리를 한 관절에서 검증한다. 재는 것은 셋이다. 관절 강성 K, 스프링을 걸었을 때와 안 걸었을 때의 반복도 차이, 그리고 아크 옆에서의 카운트 드롭. 이 셋이 나오면 §7 의 예산이 계산값에서 실측 기반으로 바뀌고, 그때 나머지 여섯 관절의 도면을 확정하면 된다.</p>
  </div>
</section>''')

A('<hr class="rule">')

# ══════════ §12 ══════════
A('''<section class="blk">
  <div class="prose">
    <h2><span class="secno">§12</span>3D 모델 — 치수표를 실행 가능하게 만든다</h2>
    <p>§3 의 치수표를 파라메트릭 메시로 옮기고 URDF 로 묶었다. 목적이 렌더링이 아니라 <b>검산</b>이다. 표에 적힌 숫자는 서로 모순되어도 표 안에서는 티가 나지 않지만, 순기구학으로 돌려 보면 즉시 드러난다. 실제로 이 모델이 세 가지를 잡았다 — TCP 원점을 손목 기준으로 잘못 잡아 마이크로 스택 97 mm 를 두 번 더한 것, K2655-2 의 벤트를 반대쪽(−X)으로 꺾어 TCP 가 402 로 나온 것, 그리고 <b>오프셋 60 mm 로는 건 후단이 전완을 1.9 mm 까지 스친다</b>는 것이다. 마지막 것은 계산으로는 나오지 않고 모델을 훑어야만 나온다.</p>
    <p>토치는 더 이상 근사가 아니다. <code>gen_meshes.py</code> 가 만드는 건 형상은 STEP 실측치(배럴 Ø36.2, 건튜브 Ø19.05, R136.5 × 60°)에서 직접 뽑았고, 재현된 TCP 가 실측 대비 <b>0.04 mm</b> 안에 든다. 5.4 MB STEP 을 그대로 URDF 에 넣지 않은 이유는 저폴리로 다시 만들면 재생성 가능하고 관절 프레임에 정렬돼 있기 때문이다.</p>
  </div>''')

A(fig("Z_3D모델", "Z", "3D 모델 — 작업 자세와 관절 영점", "직교 투영 · 저폴리 · REV 1",
      "파라메트릭 메시로 만든 7축 암의 작업 자세 아이소메트릭과 관절 영점 자세의 관절 위치 표시",
      "래스터가 아니라 메시를 그대로 직교 투영한 벡터 도면이다. 면은 패널색으로 불투명하게 깔고 그 위에 램버트 계수만큼 잉크를 덮으므로 다크 모드에서도 같은 형상으로 읽힌다. 어두운 두 통이 CFRP 링크, 청록이 마이크로 스테이지다. 오른쪽 영점 자세는 URDF 의 모든 관절이 0 인 상태이고, 실제 시연은 왼쪽 같은 자세에서 이뤄진다."))

A('''<div class="prose">
    <p>모델이 확인해 주는 불변식은 셋이다. 이 셋이 깨지면 치수표가 틀린 것이다.</p>
  </div>''')

A('''<pre class="calc"><span class="c"># scripts/gen_meshes.py 와 URDF 를 각각 독립적으로 순기구학 검산</span>
손목 → TCP              0.4083 m   설계 L4 0.408        <span class="ok">OK</span>
파라메트릭 TCP ↔ STEP    0.04 mm    (167.6, 0, 303.9) 재현  <span class="ok">OK</span>
기계적 도달 어깨 → TCP    1.293 m    사용 반경 1.246 m      <span class="ok">OK</span>
건 ↔ 전완·손목·스테이지   14.6 mm    J6 ±120° × J7 ±180° 최악값  <span class="ok">OK</span>
마이크로 Y +30 mm       TCP 30.000 mm 이동, X 축과 직교 (dot = 0)  <span class="ok">OK</span>
링크 질량 합            10.70 kg   §9 BOM 과 일치        <span class="ok">OK</span>

<span class="c"># robot_state_publisher 런타임 확인 — base → torch_tcp (관절 영점)</span>
Translation  [0.078, 0.000, 1.486]   <span class="c">= L1+L2+L3 + 건튜브 축방향 400.9, 옆으로 77.6</span>
Rotation     RPY (degree) [0, 60, 0] <span class="c">= 노즐이 KP2869-60 벤트 각만큼 기울어 있다</span>
</pre>''')

A(table(
    ["관절", "URDF 이름", "형식", "하한", "상한", "역할"],
    [[L("J1"), t("<code>J1_base_yaw</code>"), t("revolute Z"), n("−180°"), n("+180°"), t("베이스 요")],
     [L("J2"), t("<code>J2_shoulder_pitch</code>"), t("revolute Y"), n("−30°"), n("+150°"), t("어깨 피치")],
     [L("J3"), t("<code>J3_upperarm_roll</code>"), t("revolute Z"), n("−170°"), n("+170°"), t("상완 롤")],
     [L("J4"), t("<code>J4_elbow_pitch</code>"), t("revolute Y"), n("−10°"), n("+160°"), t("팔꿈치 피치")],
     [L("J5"), t("<code>J5_forearm_roll</code>"), t("revolute Z"), n("−170°"), n("+170°"), t("전완 롤")],
     [L("J6"), t("<code>J6_wrist_pitch</code>"), t("revolute Y"), n("−120°"), n("+120°"), t("손목 피치")],
     [L("J7"), t("<code>J7_torch_roll</code>"), t("revolute Z"), n("−180°"), n("+180°"), t("토치 롤")],
     [L("—"), t("<code>micro_x</code>"), t("prismatic X"), n("−30 mm"), n("+30 mm"), t("진행 미세")],
     [L("—"), t("<code>micro_y</code>"), t("prismatic Y"), n("−30 mm"), n("+30 mm"), t("위빙 전담")]],
    foot=[L("프레임"), t("<code>torch_tcp</code> · <code>imu_link</code> · <code>wrist_center</code> 셋이 fixed 로 붙는다"),
          t(""), t(""), t(""), t("스키마 v1 의 pose 원점은 <code>torch_tcp</code>")]))

A('''<div class="prose">
    <p>관절 영점은 <b>팔이 연직으로 완전히 신장한 자세</b>다. §3 의 가동 범위를 그대로 URDF 한계로 옮겼고, 스윕해 보면 한계 안에서 기계적 도달 1,293 mm 가 그대로 나온다 — 즉 관절 범위가 작업 반경을 자르지 않는다. 자르는 것은 §2 의 공진(1,246 mm)뿐이다.</p>
    <p>이 암은 <b>수동</b>이다. 구동기가 없고 용접사가 손으로 움직인다. URDF 의 <code>effort</code> · <code>velocity</code> 는 스키마를 만족시키기 위한 값이지 물리적 의미가 없고, 그래서 <code>ros2_control</code> 블록도 넣지 않았다. 이 모델의 용도는 셋이다 — 자세별 간섭 확인, 야코비안 조건수 계산(수용 시험 4d), 그리고 캘리브레이션 동정에 쓸 명목 DH 의 출처.</p>
  </div>''')

A('''<pre class="calc"><span class="c"># 빌드하고 RViz2 에서 관절 슬라이더로 확인</span>
colcon build --symlink-install --packages-select capture_arm_description
source install/setup.bash
ros2 launch capture_arm_description display.launch.py

<span class="c"># 치수를 고쳤을 때 — 메시를 다시 만들고 조립 미리보기까지</span>
python3 src/capture_arm_description/scripts/gen_meshes.py --preview
</pre>''')

A('''<div class="prose">
    <p>재생 대상 로봇 모델(<code>mycobot_280_lfd_description</code>)과는 완전히 분리돼 있다. 캡처측과 재생측을 잇는 것은 이 URDF 가 아니라 <b>궤적 스키마 v1</b> 하나이고, 그것이 매크로 위상을 문형에서 관절형으로 바꿔도 학습·재생 코드가 한 줄도 안 바뀌는 이유다.</p>
  </div>
</section>''')

A('''<footer class="prose">
  <p class="note">자매 문서 — <b>양단 지지 캡처 리그</b>(기구 상세설계, 문형 매크로) · <b>두 번째 기둥과 진행축</b>(매크로 위상 결정 근거). 이 문서는 그 둘의 판정 기준과 수용 시험을 상속하고, 매크로 위상만 관절형으로 교체한 것이다. 궤적 스키마 v1 은 바뀌지 않으므로 DMP 학습·재생·평가 코드는 한 줄도 손대지 않는다.</p>
</footer>''')

A('</div>')

out = os.path.join(DOCS, "arm_design.html")
open(out, "w", encoding="utf-8").write("\n\n".join(P))
print(f"{out}  {os.path.getsize(out):,} bytes")
