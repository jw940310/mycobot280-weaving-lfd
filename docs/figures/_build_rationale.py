#!/usr/bin/env python3
"""docs/macro_topology_rationale.html 조립.

capture_rig_design.html 의 자매 문서. 디자인 토큰(_css.txt)과 도면 시트 형식을
그대로 쓰고, 도면 본문만 _bodies2.json 에서 가져온다.
"""
import os, re, json

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
B = json.load(open(os.path.join(HERE, "_bodies2.json"), encoding="utf-8"))
CSS = open(os.path.join(HERE, "_css.txt"), encoding="utf-8").read()

EXTRA = """
.answers{display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr));
  gap:1px; background:var(--rule); border:1px solid var(--rule)}
.answers section{background:var(--panel); padding:22px 24px; display:flex;
  flex-direction:column; gap:10px}
.answers .q{font-family:var(--mono); font-size:11px; letter-spacing:.13em;
  text-transform:uppercase; color:var(--muted)}
.answers .a{font-size:19px; font-weight:600; line-height:1.4; letter-spacing:-.012em}
.answers .a em{font-style:normal; color:var(--accent)}
.answers p{margin:0; font-size:14px; color:var(--muted); line-height:1.62}
.chip{font-family:var(--mono); font-size:10.5px; font-weight:600; letter-spacing:.06em;
  padding:2px 7px; border:1px solid currentColor; white-space:nowrap; line-height:1.5}
.chip.no{color:var(--hot)} .chip.ok{color:var(--accent)} .chip.mid{color:var(--muted)}
.stack{display:flex; flex-direction:column; gap:20px}
.secno{font-family:var(--mono); font-size:.62em; font-weight:600; color:var(--accent);
  letter-spacing:.04em; margin-right:.55em; vertical-align:.12em}
section.blk{display:flex; flex-direction:column; gap:20px}
.rule{border:0; border-top:1px solid var(--rule); margin:0}
.corr{list-style:none; margin:0; padding:0; display:flex; flex-direction:column;
  gap:1px; background:var(--rule); border:1px solid var(--rule)}
.corr li{background:var(--panel); padding:16px 20px}
.corr h3{margin:0 0 5px; font-size:15px}
.corr p{margin:0; font-size:13.5px; color:var(--muted)}
.corr .was{color:var(--hot)}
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


def table(head, rows, foot=None, minw=640):
    th = "".join(f"<th>{h}</th>" for h in head)
    tb = "".join("<tr>" + "".join(c for c in r) + "</tr>" for r in rows)
    tf = f'<tfoot><tr>{"".join(foot)}</tr></tfoot>' if foot else ""
    return (f'<div class="tbl-wrap"><table style="min-width:{minw}px">'
            f'<thead><tr>{th}</tr></thead><tbody>{tb}</tbody>{tf}</table></div>')


def n(v):  return f'<td class="num">{v}</td>'
def l(v):  return f'<td class="rowlab">{v}</td>'
def d(v):  return f'<td>{v}</td>'


P = []
A = P.append

A(f'''<title>두 번째 기둥과 진행축</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap">
<style>{CSS}{EXTRA}</style>
{DEFS}
<div class="wrap">''')

# ══ 헤더 ══
A('''<header>
  <p class="eyebrow">위빙 LfD 캡처 리그 · 설계 결정 근거</p>
  <h1>두 번째 기둥과 진행축</h1>
  <p class="lede">캡처 리그에서 구조를 더 줄일 수 있는지 다섯 번 검토하고 다섯 번 기각한 기록이다. 기둥을 하나로 줄이려는 시도와, Z 마스트를 고정해 진행축 리니어를 없애려는 시도가 각각 어디서 무너지는지 계산으로 남긴다. 마지막 §6에서는 목표에 제품화가 들어왔을 때 <strong>자체 강구조 자체를 상용 관절형 암으로 대체하는 안</strong>을 검토하고, 그 과정에서 앞의 판정들을 정정한다. 수용 기준을 <code>weave_params.extract()</code>에서 다시 도출한 결과 기각 근거가 하나의 기준에서 여러 기준으로 흩어진다는 점도 §4에 명시했다.</p>
  <dl class="specs">
    <div><dt>검토한 매크로 위상</dt><dd>6 <small>개</small></dd></div>
    <div><dt>수용 기준</dt><dd>21 <small>Hz · 위빙 3 Hz 확정</small></dd></div>
    <div><dt>자체 문형</dt><dd>146 <small>µm · 300 kg</small></dd></div>
    <div><dt>상용 관절암</dt><dd>34 <small>µm · 8.6 kg</small></dd></div>
  </dl>
</header>''')

# ══ 결론 먼저 ══
A('''<section class="blk">
  <div class="answers">
    <section>
      <span class="q">Q1 — 왜 외팔보를 하면 안 되는가</span>
      <p class="a">외팔은 위빙 하중을 <em>기둥 축 밖</em>에 놓는다. 그 순간 <em>T = F·L</em> 이라는 비틀림 항이 생기고, 이건 부재를 키워 없앨 수 없다.</p>
      <p>φ318 강관(기둥만 167 kg)까지 키워도 28 Hz다. 두 번째 기둥은 하중선을 두 기둥을 잇는 선 위로 올려 레버암을 0으로 만든다. 위상의 문제이지 사이징의 문제가 아니다.</p>
    </section>
    <section>
      <span class="q">Q2 — 왜 진행축 리니어가 필요한가</span>
      <p class="a">Z 마스트를 고정하는 세 방법이 각각 <em>도달·증폭·굽힘</em>에서 무너진다.</p>
      <p>4축 암이 진행을 겸하면 4G에서 여유가 15 mm다. 자유 힌지는 같은 인코더의 오차를 4.6배로 증폭하고 심 끝에서 23 N을 되민다. 인덱싱 힌지는 마스트를 인장재에서 굽힘재로 바꿔 17 Hz로 떨어뜨린다.</p>
    </section>
  </div>
  <p class="note">이 문서는 <strong>기구 상세설계 문서의 부속</strong>이다. 채택안의 사양·BOM·캘리브레이션은 상세설계 문서에 있고, 여기에는 그 형태가 왜 그 형태인지만 담는다.</p>
</section>''')

# ══ §1 판정 기준 ══
A('''<section class="blk">
  <h2>판정 기준 — 마이크로 스테이지가 막는 것과 못 막는 것</h2>
  <div class="prose">
    <p>이 리그의 계측은 <strong>구조가 움직이지 않는다는 가정</strong> 위에 서 있다. 리니어 스케일은 트롤리가 레일의 어디에 있는지를 읽지 <strong>레일 자체가 휘었는지는 읽지 못한다</strong>. 4축 관절 암의 인코더도 관절 각도를 읽지 링크의 휨은 읽지 못한다. 그래서 구조 변형은 <strong>계측되지 않는 오차</strong>로 남고 후처리로 지울 수 없다.</p>
    <p>그런데 위빙은 마이크로 스테이지가 전담한다. 그러면 위빙 하중이 애초에 기둥까지 올라오지 않으니 구조 강성은 무관한 것 아닌가 — <strong>절반은 맞다.</strong> 어디까지 맞는지를 숫자로 끊어야 기준값이 임의값이 아니게 된다.</p>
  </div>

  <h3>먼저, 이동질량이 얼마인가</h3>
  <p class="prose">이 리그는 <strong>실물 CO2 반자동 용접</strong>의 위빙을 잰다. 더미 토치가 아니므로 마이크로 이동측에는 토치 전체가 실린다.</p>''')
A(table(["마이크로 이동측 구성품", "질량"],
        [[l("CO2 반자동 토치 헤드 (공랭 350 A 급 · 구스넥 · 노즐 · 핸들)"), n("0.85 ~ 1.10 kg")],
         [l("토치 클램프 + G10 절연 블록"), n("0.30 ~ 0.45 kg")],
         [l("IMU + 배선"), n("0.04 ~ 0.06 kg")],
         [l("마이크로 상부 테이블 (크로스롤러 이동측)"), n("0.35 ~ 0.55 kg")],
         [l("<em>파워케이블 유효 참여분 — 이동측에 클램프할 경우</em>"), n("<em>0.60 ~ 0.85 kg</em>")]],
        foot=[d("<strong>케이블을 고정부에 클램프 (설계값)</strong>"), n("<strong>1.8 kg</strong>")],
        minw=520))
A('''  <p class="note"><strong>케이블을 마이크로의 고정부에 클램프하고 토치까지 서비스 루프를 두는 것</strong>이 이 설계에서 가장 값싼 개선이다. 이동질량이 2.6 → 1.8 kg으로 줄고, 케이블 드래그가 위빙축에서 통째로 빠진다. 비용은 클램프 하나다.</p>

  <h3>차단되는 것 — 질량비만큼</h3>
  <p class="prose">마이크로가 위빙을 흡수하면 구조에 걸리는 반력은 <code>m<sub>이동</sub>·ω²A + 마찰 + 스프링</code> 으로 줄어든다. 진폭 ±3 mm 기준이다.</p>''')
A(table(["이동질량", "1.5 Hz", "3 Hz", "5 Hz"],
        [[l("마이크로 없음 — 매크로가 위빙 (25 kg)"), n("6.66 N"), n("26.65 N"), n("74.02 N")],
         [l("케이블 미분리 (2.6 kg)"), n("0.79 N"), n("2.87 N"), n("7.80 N")],
         [l("<strong>케이블 분리 (1.8 kg)</strong>"), n("<strong>0.58 N</strong>"), n("2.02 N"), n("5.43 N")]],
        minw=520))
A('''  <p class="note">차단비는 곧 질량비다 — <strong>25 kg ÷ 1.8 kg = 14배.</strong> 정적 변형으로 보면 채택안(k = 2,319 N/mm)에서 0.58 N은 0.25 µm에 불과하다. 여기까지는 “위빙 하중은 기둥에 도달하지 않는다”가 맞다.</p>

  <h3>남는 것 — 진폭이 아니라 공진 증폭이 문제다</h3>
  <div class="prose">
    <p>남은 0.58 N을 무시할 수 없는 이유는 <strong>삼각 위빙의 힘 스펙트럼이 고조파에 걸쳐 평평</strong>하기 때문이다. 흔히 “3고조파는 진폭의 11 %뿐”이라고 안심하지만, 구조에 걸리는 것은 변위가 아니라 <strong>가속도</strong>다.</p>
  </div>
  <pre class="calc"><span class="c">삼각파</span>
  n 차 고조파 진폭        A_n = A₁/n²
  n 차 고조파 가속도      (nω)²·A₁/n² = ω²·A₁        <span class="no">← n 과 무관, 평평</span>

  <span class="c">즉 6차 고조파(9 Hz)가 1차(1.5 Hz)와 똑같은 크기의 힘을 낸다.</span>
  이동질량 1.8 kg, 1.5 Hz, ±3 mm  →  <span class="no">고조파당 0.389 N</span>

<span class="c">그리고 f_n 에 얹히는 고조파는 Q 배로 증폭된다 (ζ ≈ 0.033 → Q ≈ 15)</span>
  응답 = Q · F_h · roll(f_n) / k
  roll  = 손 동작의 모서리 둥글기가 만드는 2차 롤오프, 컷오프 ≈ 25 Hz</pre>

  <h3>마이크로가 전혀 막지 못하는 하중</h3>
  <p class="prose">마이크로는 <strong>위빙 평면 2축만</strong> 자유롭다. 그 평면 밖이거나 마이크로를 통과하는 하중은 그대로 기둥에 도달하고, 이쪽은 공진이 아니라 <strong>정적 강성 k</strong>가 정한다.</p>''')
A(table(["하중", "크기", "k = 141", "k = 722", "k = 1069", "<strong>k = 2319</strong>"],
        [[l("용접 케이블 드래그"), n("10 N"), n("70.9 µm"), n("13.9"), n("9.4"), n("<strong>4.3 µm</strong>")],
         [l("진행 견인 (매크로 20~25 kg)"), n("2 N"), n("14.2 µm"), n("2.8"), n("1.9"), n("<strong>0.9 µm</strong>")],
         [l("기댐 · 부딪힘"), n("20 N"), n("141.8 µm"), n("27.7"), n("18.7"), n("<strong>8.6 µm</strong>")]],
        minw=680))
A('''  <p class="note">케이블 드래그 하나만으로 외팔안은 71 µm — 절대 정확도 예산 146 µm의 절반이다. 이 항은 수용 시험 5번(TCP 마찰, 푸시풀 게이지)이 실측한다.</p>

  <h3>그래서 기준은 몇 Hz인가 — extract() 로부터 역산한다</h3>
  <p class="prose">기준값은 가정할 것이 아니라 <strong>수용 시험 4번이 실제로 쓰는 알고리즘</strong>에서 나와야 한다. <code>weave_params.extract()</code>에는 <strong>저역 필터가 없고</strong>, 피크 검출 문턱(prominence)이 신호 범위의 25&nbsp;%다. 구조 링이 이 알고리즘에 영향을 주는 경로는 셋이다.</p>
  <pre class="calc"><span class="c">(a) 가짜 극값</span>
  find_peaks prominence = 0.25 × (p97.5 − p2.5)
  진폭 ±3 mm → 문턱 <span class="ok">1,500 µm</span>.  구조 링 수십 µm 로는 절대 못 넘는다.   <span class="ok">→ 무해</span>

<span class="c">(b) 진폭 편향</span>  <span class="c">amplitude = mean(|diff(극값)|) / 2</span>
  링은 위빙 <span class="no">고조파에 구동되므로 위상이 고정</span>돼 있다 — 평균으로 안 없어진다.
  홀수 고조파면 인접 극값에서 부호가 뒤집혀 편향이 그대로 남는다.        <span class="no">→ 지배</span>

<span class="c">(c) 주파수 편향</span>  <span class="c">frequency = 1 / (2 · median(diff(극값 시각)))</span>
  링이 극값 시각을 Δt = a_ring·n / (A·ω) 만큼 민다.  n = f_n/f_w 이므로
  <span class="no">f_n 이 높을수록 이 항은 커진다</span> — (b)와 반대 방향이다.              <span class="no">→ 지배</span></pre>

  <p class="prose">여기서 계산을 크게 단순화하는 사실이 하나 나온다.</p>
  <pre class="calc"><span class="c">구동력도 허용치도 위빙 진폭에 비례한다</span>
  응답  = Q · m·ω²·(0.81 A) · roll / k     ∝ A
  허용  = 2 % × A                          ∝ A
                                          <span class="ok">→ 진폭이 소거된다</span>

  <span class="c">±2 mm 든 ±5 mm 든 같은 기준이다. 기준은 위빙 '주파수' 만의 함수다.</span></pre>''')
A(table(["위빙 f<sub>w</sub>", "진폭 경로 (b)", "주파수 경로 (c)", "<strong>지배 기준</strong>"],
        [[l("1 Hz"), n("f_n ≥ 4.7 Hz"),  n("f_n ≥ 7.0 Hz"),  n("<strong>7.0 Hz</strong>")],
         [l("2 Hz"), n("f_n ≥ 9.4 Hz"),  n("f_n ≥ 13.9 Hz"), n("<strong>13.9 Hz</strong>")],
         [l("<strong>3 Hz</strong> — 수용 시험 4번의 시험 범위"), n("f_n ≥ 14.0 Hz"), n("f_n ≥ 20.9 Hz"), n("<strong>20.9 Hz</strong>")],
         [l("4 Hz"), n("f_n ≥ 18.7 Hz"), n("f_n ≥ 25.9 Hz"), n("<strong>25.9 Hz</strong>")],
         [l("<strong>5 Hz</strong> — 이 문서가 주장해 온 상한"), n("f_n ≥ 23.4 Hz"), n("f_n ≥ 27.9 Hz"), n("<strong>27.9 Hz</strong>")]],
        minw=640))
A('''  <p class="note"><strong>기준이 “위빙을 몇 Hz까지 지원할 것인가”의 함수가 되므로, 그 사양을 먼저 확정해야 한다.</strong></p>

  <h3>위빙 사양 확정 — 0.5 ~ 3 Hz</h3>
  <p class="prose">문헌을 서로 독립인 두 경로로 교차 검증했고, 둘 다 같은 범위로 수렴한다.</p>
  <pre class="calc"><span class="c">[A] 운봉 피치 × 용접속도 로부터  —  f = 용접속도 / 위빙 피치</span>
                             피치 4mm   5mm    6mm    7mm
  용접속도 30 cm/min (5.0 mm/s)   1.25   1.00   0.83   0.71 Hz
  용접속도 40 cm/min (6.7 mm/s)   1.67   1.33   1.11   0.95 Hz
  용접속도 50 cm/min (8.3 mm/s)   2.08   1.67   1.39   1.19 Hz
  용접속도 60 cm/min (10  mm/s)   2.50   2.00   1.67   1.43 Hz

  반달형 운봉 피치 <span class="ok">5~6 mm</span>, CO2 반자동 30~50 cm/min  →  <span class="ok">0.83 ~ 1.67 Hz</span>
  60 cm/min 극단에서도 2.0 Hz

<span class="c">[B] 로봇 용접 실무 파라미터 (수동 관행을 모사한 값)</span>
  f = 2.0 Hz · 진폭 6.5 mm (±3.25)     f = 3.0 Hz · 진폭 6.0 mm (±3.0)
  dual-weave 1차 경로 0.9 ~ 2.0 Hz     →  <span class="ok">0.9 ~ 3.0 Hz,  진폭 ±2.5 ~ ±3.5 mm</span>

<span class="c">[C] 문헌의 4~20 Hz 는 수동 운봉이 아니다</span>
  dual-weave 의 <span class="no">2차 경로(고주파 디더)</span> 이거나 자동 오실레이터다.
  5 Hz 위빙 = 용접속도 10 mm/s 에 피치 2 mm  →  <span class="no">비드가 겹치지 않아 실제로 쓰지 않는다</span>.

<span class="c">확정</span>
  위빙 주파수  <span class="ok">0.5 ~ 3 Hz</span>        진폭  <span class="ok">±2 ~ ±5 mm</span>
  → 수용 기준  <span class="ok">f_n ≥ 21 Hz</span>        정적 강성  <span class="ok">k ≥ 250 N/mm</span>  <span class="c">(케이블 10 N 에서 40 µm)</span>
  <span class="c">수용 시험 4번이 이미 1·2·3 Hz 를 시험한다 — 사양과 시험이 일치한다.</span></pre>''')
A(table(["채택안", "f<sub>n</sub>", "기준 21 Hz 대비", "위빙 3 Hz", "4 Hz", "5 Hz"],
        [[l("면외 — 위빙이 실리는 방향"), n("34.4 Hz"), n("<strong>+65 %</strong>"), n("<strong>0.65 %</strong>"), n("0.86 %"), n("1.08 %")],
         [l("면내 — 진행 방향"), n("28.5 Hz"), n("<strong>+36 %</strong>"), n("<strong>1.14 %</strong>"), n("1.52 %"), n("1.90 %")]],
        minw=640))
A('''  <p class="note"><strong>사양은 3&nbsp;Hz로 확정하되 채택안은 실제로 5&nbsp;Hz까지 여유가 있다</strong> — 시연 중 예상보다 빠른 운봉이 나와도 데이터가 무효가 되지 않는다. 진자 모드 0.39&nbsp;Hz는 인코더가 정확히 읽는 <em>강체 운동</em>이라 이 판정과 무관하다 — 그래서 자유 힌지 안은 구조가 아니라 계측에서 기각됐다.</p>
  <p class="note"><strong>앞서 이 문서가 쓴 30&nbsp;Hz는 두 오류가 서로를 상쇄한 값이었다.</strong> 허용치를 ±5&nbsp;µm으로 지나치게 좁게 잡았고(실제 요구는 2&nbsp;% = ±3&nbsp;mm에서 60&nbsp;µm), 반대로 구동 주파수를 1.5&nbsp;Hz로 낮게 잡았다(F<sub>h</sub>는 ω²에 비례하므로 5&nbsp;Hz에서 11배가 된다). 결과값 30은 21~28의 바깥이지만 크게 빗나가지는 않았고, <strong>도출 근거는 전부 교체됐다.</strong> §7의 정정 이력을 함께 볼 것.</p>
</section>''')

# ══ §2 외팔보 ══
A('<hr class="rule">')
A('''<section class="blk">
  <h2>Q1 · 외팔보를 하면 안 되는 이유</h2>
  <p class="prose">외팔 지브는 기둥 하나에 수평 붐을 물려 그 끝에 마스트를 매다는 형태다. 기둥 하나, 가새 없음, 설치 면적 최소 — 매력적으로 보이는 이유는 분명하다. 무너지는 지점은 강도가 아니라 <strong>위빙 방향의 강성</strong>이다.</p>''')

A(fig("P_하중선", "P", "하중선과 레버암", "평면도 · 위빙 하중 경로",
      "왼쪽 외팔은 기둥에서 L 만큼 떨어진 붐 끝에 위빙 하중이 걸려 기둥에 T = F·L 의 토크를 준다. 오른쪽 문형은 하중이 두 기둥을 잇는 빔 위에 있어 레버암이 0이다.",
      "<b>이 한 장이 결론이다.</b> 위빙 하중은 붐에 직각으로 걸리고, 붐이 그대로 레버암이 된다. 기둥은 그 토크를 단면의 비틀림 강성 GJ 만으로 받아야 한다. 문형은 하중선이 두 기둥을 잇는 선 위에 있어 비틀림 항 자체가 생기지 않는다. <b>마이크로 스테이지는 이 힘의 크기를 14배 줄이지만 경로를 없애지는 못한다</b> — §1 참조."))

A('''  <h3>부재를 키워서는 못 이긴다</h3>
  <p class="prose">비틀림 강성 GJ 는 단면의 D³·t 로만 커진다. 붐 φ139.8×t6, L 850, 기둥 높이 2200에서 기둥만 키워 봤다.</p>''')
A(table(["기둥", "기둥 자중", "k 굽힘", "k 비틀림", "k 면외", "면외 f"],
        [[l("φ200×t8"),   n("83 kg"),  n("1255"), n("2214"),  n("700"),  n("17.7 Hz")],
         [l("φ216.3×t8"), n("90 kg"),  n("1602"), n("2827"),  n("863"),  n("19.4 Hz")],
         [l("φ244.5×t9"), n("115 kg"), n("2605"), n("4595"),  n("1278"), n("22.5 Hz")],
         [l("φ267.4×t9.3"), n("130 kg"), n("3543"), n("6250"), n("1604"), n("24.5 Hz")],
         [l("φ318.5×t10"), n("167 kg"), n("6504"), n("11473"), n("2370"), n("28.1 Hz")]],
        minw=680))
A('''  <p class="note">기둥 하나가 167 kg이 되도록 키워도 30 Hz를 못 넘는다. 여기서 멈추고 위상을 바꾸는 것이 맞다.</p>''')

A('''  <h3>하필 면외가 위빙 방향이다</h3>
  <p class="prose">붐이 심과 나란하므로 진행은 면내, <strong>위빙은 면외</strong>다. 그리고 면외가 비틀림을 타는 방향이다. 두 방향의 차이가 그대로 위빙 충실도의 차이가 된다.</p>''')
A(table(["기둥", "붐", "L", "면내 f (진행)", "면외 f (위빙)", "판정"],
        [[l("φ150×t6"), d("φ100×t5"),   n("1200"), n("12.9 Hz"), n("<strong>8.9 Hz</strong>"),  d('<span class="chip no">미달</span>')],
         [l("φ165×t7"), d("φ114.3×t6"), n("850"),  n("17.2 Hz"), n("<strong>13.5 Hz</strong>"), d('<span class="chip no">미달</span>')],
         [l("φ200×t8"), d("φ114.3×t6"), n("1000"), n("21.0 Hz"), n("<strong>15.2 Hz</strong>"), d('<span class="chip no">미달</span>')],
         [l("φ200×t8"), d("φ114.3×t6"), n("850"),  n("22.4 Hz"), n("<strong>17.3 Hz</strong>"), d('<span class="chip no">미달</span>')],
         [l("φ200×t8"), d("φ114.3×t6"), n("700"),  n("23.8 Hz"), n("<strong>19.6 Hz</strong>"), d('<span class="chip no">미달</span>')],
         [l("φ216.3×t8"), d("φ139.8×t6"), n("850"), n("25.0 Hz"), n("<strong>19.4 Hz</strong>"), d('<span class="chip no">미달</span>')]],
        minw=700))

A('''  <h3>두 번째 급소 — 베이스 회전 강성</h3>
  <p class="prose">문형은 빔이 두 기둥을 묶어 주므로 베이스가 조금 돌아도 견딘다. 외팔은 베이스 회전이 그대로 팁에서 <code>θ·H</code> 로 증폭된다. φ200×t8 + 붐 850 기준이다.</p>''')
A(table(["베이스 형식", "k<sub>θ</sub> [N·mm/rad]", "등가 k", "합성 k", "f"],
        [[l("이상 강접 (참고)"),  n("∞"),       n("—"),    n("629"), n("17.3 Hz")],
         [l("700×700 t30 + 거싯 4 + 앵커 + 그라우트"), n("4.5e10"), n("9298"), n("589"), n("16.7 Hz")],
         [l("600×600 t25 + 케미컬 앵커 M20×4"), n("1.9e10"), n("3926"), n("542"), n("16.1 Hz")],
         [l("앵커 없이 카운터웨이트 자립"), n("4.0e9"), n("826"), n("357"), n("<strong>13.0 Hz</strong>")],
         [l("앵커 헐거움 / 그라우트 없음"), n("1.2e9"), n("248"), n("178"), n("<strong>9.2 Hz</strong>")]],
        minw=680))

A('''  <h3>전도와 비용은 문제가 아니다</h3>
  <p class="prose">외팔보를 기각하는 흔한 이유 두 가지는 이 리그에서는 해당하지 않는다. 정확히 짚어 두어야 진짜 이유가 흐려지지 않는다.</p>
  <pre class="calc"><span class="c">전도 — 여유가 지나치게 크다</span>
  붐 850 에서 전도 모멘트                    224 N·m
  베이스 700×700, 볼트 간격 550, 2본 인장     볼트당 203 N
  M20 케미컬 앵커 (C25) 허용 인장            12,000 N
                                          <span class="ok">여유 59 배</span>
  <span class="c">→ 앵커의 '강도'는 무관하다. 문제는 위의 '회전 강성'이다.</span>

<span class="c">비용 — 절감액이 사실상 0 이다</span>
  문형 스팬 1800   기둥 φ150 ×2 (94 kg) + 빔 (38 kg) + 베이스 t20 ×2
  외팔            기둥 φ200   (83 kg) + 붐 (17 kg) + 베이스 700×700 t30 (115 kg) + 거싯
                                          <span class="no">강재 물량이 오히려 늘어난다</span>
  <span class="c">→ 두 번째 기둥을 없앤 값을 굵은 기둥과 두꺼운 베이스가 그대로 먹는다.</span></pre>''')

A('''  <h3>외팔보의 진짜 이점은 접근성이고, 그건 문형 안에서 회수했다</h3>
  <div class="prose">
    <p>외팔을 검토한 실제 동기는 강성도 비용도 아니라 <strong>작업자 접근성</strong>이었다. 기존 도면은 대각 가새 4본이 양쪽으로 splay 해서, 용접사가 2G·3G·4G에서 서거나 무릎 꿇는 자리에 가새 발이 정확히 놓였다.</p>
    <p>그런데 가새는 강관이라 <strong>인장과 압축을 모두 받는다</strong>. 케이블이 아니므로 전부 후방으로만 배치해도 강성이 동일하다. 좌굴만 확인하면 된다.</p>
  </div>
  <pre class="calc"><span class="c">후방 전용 가새 — 압축측 좌굴 검토</span>
  φ60×t4, L 1565, 핀-핀
    P_cr = π²EI/L²                        = 184 kN
    위빙 하중이 만드는 가새 축력 (1.5 Hz, ±3 mm, 20 kg)  ≈ 5 N
                                          <span class="ok">여유 수만 배 — 압축측도 무해</span>

<span class="c">결과</span>
  면외 강성  변화 없음 (79.6 Hz)
  전면       완전 개방
  설치 깊이  1400 → 900 mm</pre>
  <p class="note"><strong>접근성이 목적이었다면 목적은 이미 달성됐다.</strong> 외팔보는 그 목적을 위해 20 Hz를 지불하는 방법이었고, 가새 재배치는 같은 목적을 0 Hz에 얻는 방법이다.</p>
</section>''')

# ══ §3 진행축 ══
A('<hr class="rule">')
A('''<section class="blk">
  <h2>Q2 · Z 마스트를 고정하면 안 되는 이유</h2>
  <p class="prose">심이 300 mm밖에 안 되니 진행축 리니어를 빼고 마스트를 고정하면 되지 않느냐 — 타당한 질문이고, <strong>“고정”에는 서로 다른 세 가지 방법</strong>이 있다. 셋을 각각 계산했고 셋 다 다른 지점에서 무너진다.</p>''')

A('''  <h3>고정 ① — r 리니어를 없애고 4축 암이 진행을 겸한다</h3>
  <p class="prose">계측만 놓고 보면 <strong>이 안이 제일 좋다</strong>. 오차 예산에서 r 스케일과 r 레일 진직도 두 항이 통째로 사라진다.</p>''')
A(table(["구성", "r 스케일", "r 레일 진직도", "오차 RSS", "4G 팔 여유", "세팅 재배치"],
        [[l("현행 r 2000"), n("±45 µm"), n("40 µm"), n("154 µm"), d("충분"), d("자유")],
         [l("r 600 (채택)"), n("±25 µm"), n("25 µm"), n("<strong>146 µm</strong>"), d("충분"), d("자유")],
         [l("r 제거"), n("—"), n("—"), n("142 µm"), d('<span class="chip no">15 mm</span>'), d('<span class="chip no">불가</span>')]],
        minw=700))
A('''  <pre class="calc"><span class="c">r 을 없애면 4축 암 350 mm 가 자세 + 4G 오프셋 + 진행을 전부 겸해야 한다</span>
  4G 모재 밑 오프셋               300 mm
  진행                          ±150 mm
  모서리 도달  √(300² + 150²)   =  335 mm
  팔 한계                          350 mm
                                <span class="no">여유 15 mm — 팔이 거의 완전 신전 상태로 작동</span>

  <span class="c">계측 정확도는 오히려 무해하다 (∂p/∂θ → 0 이라 그 방향 오차도 0).</span>
  <span class="c">문제는 가동 특이점이다 — 용접사가 하드 스톱을 느끼고 시연이 부자연스러워진다.</span>

<span class="c">그리고 세팅 재배치 자유를 잃는다</span>
  r 이 있으면 모재를 둔 채 트롤리만 옮겨 여러 테이크를 뜬다.
  고정하면 매번 모재를 옮기고 <span class="no">빔·심 정렬(캘리브레이션 1단계)을 다시</span> 해야 한다.</pre>
  <p class="note">1G·2G·3G만 보면 ±150 mm 스윙이 팔 길이의 43 %라 여유롭다. <strong>4G에서만 빠듯해진다.</strong> 그래서 결론은 “없앤다”가 아니라 <strong>“2000에서 600으로 줄인다”</strong>가 됐다 — 정확도는 제거한 것과 4 µm 차이인데 4G 여유와 재배치 자유를 다 지킨다.</p>''')

A('''  <h3>고정 ② — 자유 힌지로 마스트를 매단다</h3>
  <p class="prose">기둥 위 짐벌에 마스트를 매달아 진자처럼 흔들고, 힌지 각도를 인코더로 읽는 방법이다. 구조로는 <strong>검토한 대안 중 가장 좋다</strong> — 하중이 기둥 축 위에 있어 비틀림이 없고, 진자가 기둥 진동을 격리해 팁 질량이 짐벌 10 kg로 줄어 φ200×t8 한 본으로 27.9 Hz가 나온다. 무너지는 곳은 계측이다.</p>''')

A(fig("Q_각도증폭", "Q", "각도 증폭", "±30″ 인코더 · 레버암 비교",
      "같은 ±30초 등급 인코더가 레버 1600 mm 에서는 233 마이크로미터, 레버 350 mm 에서는 51 마이크로미터의 위치 오차를 만든다. 스트로크 600 리니어 스케일은 25 마이크로미터로 레버암과 무관하다.",
      "회전 계측의 오차는 레버암에 비례한다. 힌지 매크로는 현행 4축 암과 <b>같은 부품을 4.6배 긴 레버에</b> 놓는 일이다. 직선 계측에는 레버암이라는 개념 자체가 없어 스트로크가 늘어도 정확도가 거의 변하지 않는다."))

A(table(["인코더 등급", "R=1200", "R=1400", "R=1600", "R=1800", "단가"],
        [[l("범용 23bit ±30″"), n("175"), n("204"), n("<strong>233 µm</strong>"), n("262"), n("₩35만")],
         [l("정밀 ±10″"), n("58"), n("68"), n("<strong>78 µm</strong>"), n("87"), n("₩120만")],
         [l("고정밀 ±5″"), n("29"), n("34"), n("<strong>39 µm</strong>"), n("44"), n("₩320만")],
         [l("±2″"), n("12"), n("14"), n("<strong>16 µm</strong>"), n("17"), n("₩700만")],
         [l("<em>리니어 스케일 600</em>"), n("<em>±25</em>"), n("<em>±25</em>"), n("<strong>±25 µm</strong>"), n("<em>±25</em>"), n("<em>₩10만</em>")]],
        minw=700))

A('''  <pre class="calc"><span class="c">피벗 베어링 틸트 — 유격은 캘리브레이션으로 못 지운다</span>
  예압 크로스롤러 φ200 (정밀)   런아웃  5 µm →  5.2″ →   40 µm  <span class="ok">유일한 선택지</span>
  예압 앵귤러컨택트 쌍 span150         8 µm → 11.0″ →   85 µm
  일반 테이퍼롤러                     25 µm → 34.4″ →  267 µm  <span class="no">불가</span>
  깊은홈 볼베어링 쌍                  40 µm → 55.0″ →  427 µm  <span class="no">불가</span>

<span class="c">진자 복원력  F = W·x/L  —  핀-링크 체인 안을 죽였던 바로 그 항</span>
  매단 질량 25 kg, 진행 ±150 mm
    L 1200    f 0.46 Hz    F@150mm = <span class="no">30.7 N</span>
    L 1600    f 0.39 Hz    F@150mm = <span class="no">23.0 N</span>
    L 2200    f 0.34 Hz    F@150mm = <span class="no">16.7 N</span>
  현행 r 레일                        <span class="ok">≤ 1 N</span>

<span class="c">체인과 달리 상쇄는 가능하다 — 피벗 위에 정력 실린더를 걸면 토크가 sinθ 꼴이 된다</span>
  잔차는 Z 이동이 모멘트 계수를 바꾸는 데서 온다
    Z 중앙        22.50 kg·m           잔여 F@150mm = 0.0 N
    Z ±250 mm     26.25  (+16.7 %)                   3.8 N
    Z ±550 mm     30.75  (+36.7 %)                   8.4 N
  <span class="c">자세별로 Z 가 런 중에 거의 안 변하므로 (3G 는 진행이 곧 Z 라 진자 각도가 0)</span>
  <span class="c">런마다 레귤레이터를 트림하면 잔여 1~2 N 으로 현행과 대등해진다.</span></pre>''')

A(table(["구성", "오차 RSS", "지배항", "비용"],
        [[l("현행 문형 + r 리니어 600"), n("<strong>146 µm</strong>"), d("4축 암 118"), n("<strong>₩764만</strong>")],
         [l("자유 힌지 ±30″"), n("275 µm"), d("힌지 인코더 233"), n("₩802만")],
         [l("자유 힌지 ±10″"), n("165 µm"), d("4축 암 118"), n("₩887만")],
         [l("자유 힌지 ±5″"), n("151 µm"), d("4축 암 118"), n("₩1,087만")]],
        minw=620))
A('''  <p class="note">±10″ 안이 현실적 최선인데, <strong>₩123만을 더 내고 정확도가 19 µm 나빠진다.</strong> 대가로 얻는 건 설치면적 하나이고 그건 후방 가새가 이미 해결했다. 게다가 진자 보상 트림·피벗 중심 3파라미터 동정·예압과 마찰의 상충이라는 새 실패 모드가 셋 생긴다.</p>''')

A('''  <h3>고정 ③ — 인덱싱 힌지로 자세마다 각도를 잡고 클램프한다</h3>
  <p class="prose">힌지를 자세별로 유리한 각도에 놓고 <strong>잠근 뒤</strong> 작업하는 방법이다. 이러면 진자 복원력도 라이브 인코더도 필요 없다 — 인덱스마다 재영점하면 힌지 각도는 계측값이 아니라 캘리브레이션 상수가 된다. <strong>②의 계측 반론이 통째로 무효화된다.</strong> 대신 다른 것이 바뀐다.</p>''')

A(fig("T_마스트두상태", "T", "마스트의 두 상태", "현행 · 인덱싱 힌지",
      "왼쪽 현행안은 마스트가 트롤리 가이드 블록에 매달려 블록 아래로 1100 mm 만 돌출한 짧은 캔틸레버다. 오른쪽 인덱싱 힌지는 피벗 한 점에서 1500 mm 전체가 경사진 외팔이 되고 기둥에 비틀림을 준다.",
      "<b>클램프하는 순간 마스트가 인장재에서 굽힘재로 바뀐다.</b> 현행안의 마스트는 가이드 블록 바로 아래 1100 mm 만 돌출하고 수직이라 기둥·빔에 비틀림을 주지 않는다. 힌지를 넣으면 자유 길이가 1500으로 늘고(k ∝ 1/L³), 경사각만큼 비틀림 레버가 생기고, 풀었다 잠그는 관절이 주하중 경로 한가운데 들어온다."))

A(table(["기둥", "마스트", "θ", "k 마스트", "k 기둥", "k 비틀림", "k 힌지", "k 합성", "f"],
        [[l("φ200×t8"), d("φ150×t6"), n("30°"), n("1253"), n("967"), n("2607"), n("2222"), n("375"), n("<strong>13.9 Hz</strong>")],
         [l("φ200×t8"), d("φ200×t8"), n("30°"), n("3960"), n("967"), n("2607"), n("2222"), n("472"), n("<strong>14.8 Hz</strong>")],
         [l("φ244.5×t9"), d("φ200×t8"), n("20°"), n("3960"), n("2006"), n("11563"), n("2222"), n("777"), n("<strong>17.7 Hz</strong>")],
         [l("φ244.5×t9"), d("φ200×t8"), n("45°"), n("3960"), n("2006"), n("2705"), n("2222"), n("637"), n("<strong>16.0 Hz</strong>")]],
        minw=760))

A('''  <p class="prose">클램프 강성을 낮게 잡은 탓이 아닌지 확인했다. 최선 조합에서 힌지만 바꿔 본 결과다.</p>
  <pre class="calc"><span class="c">클램프 힌지 강성 민감도 — φ244.5 기둥 + φ200 마스트 + 30°</span>
  k_θ = 2e9      → TCP 환산    889   합성  485   f = 14.0 Hz
  k_θ = 5e9      → TCP 환산   2222   합성  722   f = 17.0 Hz
  k_θ = 2e10     → TCP 환산   8889   합성  954   f = 19.6 Hz
  k_θ = 1e11     → TCP 환산  44444   합성 1044   f = 20.5 Hz
  k_θ = <span class="no">무한 (용접해 붙임)</span>                  합성 1069   f = <span class="no">20.7 Hz</span>

<span class="c">항별 컴플라이언스 분해 — 원인은 관절이 아니라 형상이다</span>
  기둥 굽힘 (H2400, 단일)              36.0 %
  클램프 힌지                          32.5 %
  경사 마스트 굽힘 (L1500)              18.2 %
  기둥 비틀림 (lever = L·sin30)         13.3 %
  <span class="c">→ 기둥 하나가 2400 mm 외팔로 서 있는 것 자체가 최대 항이다.</span>
  <span class="c">  문형은 이걸 두 기둥 + 강접 빔으로 2×12EI/H³ 로 만든다 (3177 대 2006).</span></pre>''')

A('''  <p class="prose"><strong>자세 대응은 이미 4축 암이 하고 있다.</strong> 4축 암은 3자유도 자세 과제에 4자유도를 쓰는 여유 기구라 짐벌락이 없고, 레버가 1/4.3이고, 잠그고 푸는 동작이 없다.</p>''')
A(table(["자세 자유도 제공자", "레버", "±30″ 시 오차", "성격"],
        [[l("4축 관절 암 (현행)"), n("<strong>350 mm</strong>"), n("<strong>51 µm</strong>"), d("라이브 계측 · 4자유도 여유")],
         [l("인덱싱 힌지"), n("1500 mm"), n("218 µm"), d("클램프 → 인덱스마다 재영점")]],
        minw=600))
A('''  <p class="note">그리고 상세설계에서 인덱싱 마운트를 없앨 때 <strong>클램프 재현성 20 µm 항</strong>도 함께 지웠는데, 힌지를 넣으면 그것이 부활한다. <strong>4G에도 도움이 안 된다</strong> — 모재가 머리 위에 있어 마스트가 판 가장자리를 지나 내려가야 하는데, 안쪽으로 눕히면 판과 간섭하고 바깥으로 눕히면 암의 도달이 더 나빠진다. 기존 해법(모재 프레임 하강)이 여전히 낫다.</p>
</section>''')

# ══ §4 판정 종합 ══
A('<hr class="rule">')
A('''<section class="blk">
  <h2>판정 종합 — 위빙 공진은 생각보다 약한 기준이었다</h2>
  <p class="prose">붐 외팔, 자유 힌지, 인덱싱 힌지는 서로 다른 형태처럼 보이지만 <strong>“기둥을 하나로 줄인다”는 같은 뿌리</strong>에서 갈라져 나왔다. 그런데 §1의 기준을 <code>extract()</code>로부터 다시 도출하고 나니, <strong>위빙 공진만으로는 이들 중 둘밖에 걸러내지 못한다.</strong> 나머지는 각각 다른 항에서 걸린다.</p>''')
A(fig("R_20Hz벽", "R", "공진과 위빙 재현 오차", "수용 시험 4번 기준 · 최악 자세",
      "검토한 대안들의 1차 공진과 위빙 3 Hz·5 Hz 에서의 재현 오차. 붐 외팔 8.9 Hz 는 3 Hz 에서 5.51 퍼센트, 채택안 34.4 Hz 는 0.65 퍼센트. 기준선은 위빙 3 Hz 지원 시 20.9 Hz, 5 Hz 지원 시 27.9 Hz.",
      "<b>회색 빗금 넷은 위빙 3 Hz 까지는 통과한다.</b> 이 도면의 가치는 기각 목록이 아니라 그 반대다 — 위빙 공진 기준 하나로는 대안을 못 거른다는 것을 보여 준다. 5 Hz 열로 가면 채택안만 남고, 3 Hz 열에서 이들을 기각한 근거는 아래 표의 <b>다른 항</b>들이다."))

A(table(["안", "실제로 무너지는 항", "f<sub>n</sub>",
         "위빙 3 Hz", "위빙 5 Hz", "케이블 10 N", "왜 대체가 안 되는가"],
        [[l("붐 외팔 φ150 + 붐1200"), d("정적 강성 · 비틀림"), n("8.9 Hz"),
          n('<span class="chip no">5.51 %</span>'), n('<span class="chip no">15.31 %</span>'), n('<span class="chip no">70.9 µm</span>'),
          d("유일하게 <strong>세 기준 모두 미달</strong>. 케이블 드래그만으로 절대 예산 146 µm 의 절반을 먹는다.")],
         [l("붐 외팔 φ216 + 붐850 (최선)"), d("비틀림 사이징 비효율 · 비용"), n("19.4 Hz"),
          n('<span class="chip ok">1.85 %</span>'), n('<span class="chip no">3.09 %</span>'), n("11.6 µm"),
          d("<strong>3 Hz 까지는 통과한다.</strong> 기각 근거는 위빙이 아니라 — GJ 가 D³t 로만 커져 φ318(167 kg)로도 28 Hz, 베이스 회전 강성이 지배항, 강재 물량이 오히려 늘어 비용 절감 0.")],
         [l("자유 힌지"), d("각도 증폭 · 진자 복원력"), n("27.9 Hz"),
          n('<span class="chip ok">1.91 %</span>'), n('<span class="chip no">3.18 %</span>'), n("10.3 µm"),
          d("<strong>구조로는 원래 기각하지 않았다.</strong> 레버 1600 mm 의 각도 증폭 233 µm 는 인코더 등급으로만 살 수 있고(±10″ = +₩123만에 정확도는 19 µm 악화), 진자 복원력 23 N 이 남는다.")],
         [l("인덱싱 힌지 (최선 ~ 강접)"), d("클램프 재현성 · 4G 무익"), n("17.0 ~ 20.7 Hz"),
          n('<span class="chip ok">1.94 ~ 1.60 %</span>'), n('<span class="chip no">3.24 ~ 2.66 %</span>'), n("13.9 ~ 9.4 µm"),
          d("<strong>구조 기각 근거가 가장 크게 약해진 안이다.</strong> 남는 사유는 인덱싱 마운트를 없애며 지웠던 클램프 재현성 20 µm 의 부활, 자세마다 재영점, 4G 도달에 도움이 안 됨.")],
         [l("r 리니어 제거"), d("4G 도달 · 세팅 재배치"), n("—"), n("—"), n("—"), n("—"),
          d("위빙과 무관. 4축 암 350 mm 가 자세 + 오프셋 300 + 진행 ±150 을 겸할 수 없다 — 모서리 도달 335 mm, 여유 15 mm.")],
         [l("<strong>채택 · 문형 + r 리니어</strong>"), d("<strong>—</strong>"), n("<strong>34.4 Hz</strong>"),
          n('<span class="chip ok">0.65 %</span>'), n('<span class="chip ok">1.08 %</span>'), n("<strong>4.3 µm</strong>"),
          d("<strong>유일하게 세 기준을 모두, 여유를 두고 통과한다.</strong> 하중선이 기둥선 위에 있고 매크로 전 축이 직선이다.")]],
        minw=1040))
A('''  <p class="note"><strong>이 재도출로 문서의 논지가 바뀐다.</strong> 원래는 “다섯 안이 전부 20&nbsp;Hz 벽에 걸렸다”였는데, 실제로는 <strong>위빙 공진에 걸리는 것은 붐 외팔 φ150 한 안뿐</strong>이고 나머지는 각도 증폭·진자 복원력·클램프 재현성·비용·4G 도달 같은 <em>서로 다른 항</em>에서 걸린다. 결론(채택안)은 유지되지만 <strong>근거가 하나의 기준에서 여러 기준으로 흩어졌다</strong>는 점을 명시해 둔다 — §1에서 위빙 사양이 0.5~3&nbsp;Hz로 확정됐으므로 이 표의 3&nbsp;Hz 열이 판정이고, 5&nbsp;Hz 열은 사양을 넘긴 운봉이 나왔을 때의 여유를 보는 값이다.</p>
  <p class="note">두 번째 기둥이 사는 것은 <strong>비틀림 레버암의 제거</strong>이고, 진행축 리니어가 사는 것은 <strong>각도 증폭의 제거</strong>다. 이 둘은 여전히 다른 부품으로 대체되지 않는다 — 강성이나 정확도를 <em>더 비싸게 사는</em> 문제가 아니라 그 항이 <em>존재하느냐 마느냐</em>의 문제이기 때문이다.</p>
</section>''')

# ══ §5 바뀐 것 ══
A('<hr class="rule">')
A('''<section class="blk">
  <h2>이 검토가 실제로 바꾼 것</h2>
  <p class="prose">다섯 안을 전부 기각했지만 검토가 헛되지는 않았다. 구조 쪽 네 가지와 마이크로 스테이지 쪽 네 가지가 상세설계에 반영된다.</p>
  <ol class="steps">
    <li><span class="n">1</span><div class="b"><h3>r 스트로크 2000 → 600</h3><p>심이 300 mm이므로 양쪽 150 여유면 충분하다. 스케일 정확도가 ±45 → ±25 µm로 좋아지고 오차 RSS가 154 → 146 µm가 된다.</p></div><span class="crit">−₩33만</span></li>
    <li><span class="n">2</span><div class="b"><h3>빔 스팬 2400 → 1800</h3><p>r 축소와 함께 1200까지 줄이려다, 1G에서 심 중심~기둥면이 525 mm밖에 안 남는다는 것을 확인하고 되돌렸다. 스팬은 강성과 거의 무관하므로(1200↔1800이 0.6 Hz) 작업 공간 쪽으로 정한다.</p></div><span class="crit">825 mm 확보</span></li>
    <li><span class="n">3</span><div class="b"><h3>가새를 후방 전용으로</h3><p>강관 가새는 인장·압축을 모두 받으므로 한쪽으로만 몰아도 강성이 같다. 좌굴 여유 수만 배. 전면이 완전히 열리고 설치 깊이가 1400 → 900 mm가 된다.</p></div><span class="crit">0 Hz 손실</span></li>
    <li><span class="n">4</span><div class="b"><h3>공진 공표값과 수용 기준을 함께 정정</h3><p>기존 79.6 Hz는 프레임만의 값이었다. 마스트를 직렬 항으로 넣으면 Z 완전 신장 시 34.4 Hz다. 수용 기준은 <code>extract()</code>에서 역산해 <strong>위빙 3 Hz 지원 시 21 Hz, 5 Hz 지원 시 28 Hz</strong>로 바뀐다(단일 숫자가 아니다). 수용 시험 3번에 <strong>“Z 완전 신장 상태에서 측정”</strong> 조건을 붙이고, 위빙과 무관한 <strong>정적 강성 k ≥ 250 N/mm</strong>(케이블 드래그 10 N에서 40 µm)를 별도 항목으로 추가한다.</p></div><span class="crit">34.4 Hz / 21~28 Hz</span></li>
  </ol>''')

A('''  <h3>1G 작업 공간 — 스팬이 정하는 유일한 것</h3>
  <pre class="calc"><span class="c">1G 는 심 300 mm 를 몸으로 훑는 자세다. 필요한 심 방향 여유:</span>
  어깨 반폭                          ~250 mm
  토치를 끌 때 후행 팔꿈치 벌어짐        ~200        (누적 450)
  심 300 을 훑는 몸 중심 이동          ±100        (누적 550)
  헬멧 · 케이블 · 여유                 ~150        (누적 <span class="ok">700</span>)</pre>''')
A(table(["스팬", "빔 자중", "심 중심 → 기둥면", "f", "비용 증분", "판정"],
        [[l("1200"), n("25.6 kg"), n("<strong>525 mm</strong>"), n("35.0 Hz"), n("기준"), d('<span class="chip no">빠듯</span>')],
         [l("1600"), n("34.1 kg"), n("725 mm"), n("34.7 Hz"), n("+₩2만"), d('<span class="chip ok">충분</span>')],
         [l("<strong>1800 (채택)</strong>"), n("38.4 kg"), n("<strong>825 mm</strong>"), n("34.4 Hz"), n("+₩3만"), d('<span class="chip ok">충분</span>')],
         [l("2400 (기존)"), n("51.1 kg"), n("1125 mm"), n("33.3 Hz"), n("+₩6만"), d('<span class="chip mid">과잉</span>')]],
        minw=720))
A('''  <p class="note">2G도 같은 조건이다(수직판 수평 용접 = 진행이 스팬 방향). 3G는 진행이 Z라 스팬을 거의 안 쓰고, 4G는 웅크린 자세라 폭이 덜 필요하다. <strong>1G·2G가 스팬을 지배하고 그중 1G가 가장 넓게 선다.</strong> 발 간섭은 스팬과 무관하다 — 용접사는 포털 평면 바깥(면외 +600~900)에 서고 베이스 플레이트는 ±225만 점유한다.</p>''')

A('''  <h3>마이크로 스테이지 사양 — 실물 CO2 토치 반영</h3>
  <p class="prose">이동질량이 10배 이상 바뀌면 스테이지 사양 세 항목이 함께 움직인다.</p>''')
A(table(["항목", "기존 (더미 토치 가정)", "수정 (실물 CO2 토치)", "근거"],
        [[l("이동질량"), n("≤ 150 g"), n("<strong>≤ 1.8 kg</strong>"), d("토치 헤드 0.85~1.10 + 클램프·G10 0.30~0.45 + IMU + 상부 테이블. 케이블은 고정부 클램프.")],
         [l("스테이지 마찰"), n("≤ 0.05 N"), n("<strong>≤ 0.10 N</strong>"), d("크로스롤러 구름저항 μ 0.002~0.005 × 1.8 kg = 0.035~0.088 N. 씰 없는 크로스롤러는 그대로 유지.")],
         [l("센터링 스프링"), d("k ≤ 16 N/m · 중앙 복귀"), d("<strong>수평 자세 무부하 한정</strong>"), d("2G·3G 에서는 한 축이 수직이 되어 토치 자중 17.7 N 이 걸린다. 스프링으로 지탱하려면 1,100 mm 처짐이거나, 지탱할 만큼 세우면 ±3 mm 위빙에 5.3 N 복원력이 생겨 위빙을 방해한다. <strong>자중은 용접사의 손이 받는다 — 실제 용접과 동일하다.</strong>")],
         [l("케이블 클램프"), d("규정 없음"), d("<strong>마이크로 고정부에 클램프 + 서비스 루프</strong>"), d("이동질량 2.6 → 1.8 kg, 케이블 드래그가 위빙축에서 제거. 비용은 클램프 하나.")]],
        minw=820))
A(table(["항목", "기존", "수정"],
        [[l("빔 스팬"), n("2400"), n("<strong>1800</strong>")],
         [l("r 스트로크"), n("2000"), n("<strong>600</strong>")],
         [l("가새 배치"), d("양측 splay 4본"), d("<strong>후방 전용 4본</strong>")],
         [l("베이스 플레이트"), n("600 각"), n("<strong>450 각</strong>")],
         [l("r 스케일 정확도"), n("±45 µm"), n("<strong>±25 µm</strong>")],
         [l("오차 RSS"), n("154 µm"), n("<strong>146 µm</strong>")],
         [l("1차 공진 (Z 완전 신장)"), n("33.3 Hz"), n("<strong>34.4 Hz</strong>")],
         [l("설치 면적"), n("2400 × 1400"), n("<strong>1900 × 900</strong>")],
         [l("BOM"), n("₩807만"), n("<strong>₩771만</strong>")]],
        minw=560))
A('</section>')


# ══ §7 제품화 재검토 ══
A('<hr class="rule">')
A("""<section class="blk">
  <h2>전제가 바뀌면 — 제품화 관점의 재검토</h2>
  <div class="prose">
    <p>여기까지는 <strong>“연구용 한 대를 어떻게 정확하게 만드는가”</strong>의 답이다. 목표에 <strong>제품화</strong>가 들어오면 판정 기준에 질량·부피·설치가 추가되고, 그러면 결론이 바뀐다. 용접 부스는 현장마다 다르고, 데모하러 갈 때마다 300&nbsp;kg짜리 강구조를 바닥에 앵커할 수는 없다.</p>
    <p>그리고 그 관점에서 다시 보니 <strong>앞에서 내가 쓴 판정 하나가 틀렸다.</strong></p>
  </div>

  <h3>정정 — “관절형은 정확도가 아니라 접근성” 은 비교 대상을 잘못 잡은 말이었다</h3>""")
A(table(["", "볼류메트릭", "반복도", "질량"],
        [[l("FARO Quantum X 1.5 m"), n("20 µm"), n("14 µm"), n("8.2 kg")],
         [l("<strong>FARO Quantum X 2.5 m</strong>"), n("<strong>34 µm</strong>"), n("24 µm"), n("<strong>8.6 kg</strong>")],
         [l("FARO Quantum X 3.5 m"), n("64 µm"), n("45 µm"), n("9.4 kg")],
         [l("<strong>이 문서가 설계한 문형 리그</strong>"), n("<strong>146 µm</strong>"), n("50 µm"), n("<strong>~300 kg</strong>")]],
        minw=560))
A("""  <p class="note"><strong>4.3배 더 정확하고 35배 가볍다.</strong> 각도 증폭 논리(§3, 도면 Q) 자체는 맞지만, 그것으로 관절형 매크로를 통째로 기각한 것이 틀렸다. 내가 갠트리 CMM(1~3&nbsp;µm)과 비교해 “관절형은 정확도용이 아니다”라고 썼는데, <strong>비교했어야 할 대상은 내가 설계한 146&nbsp;µm였다.</strong> 위상이 아니라 실행 품질이 지배한다 — 잘 만든 관절형이 어설픈 직교형을 이긴다. (수치는 데이터시트로 확인 필요.)</p>
  <pre class="calc"><span class="c">FARO 가 34 µm 를 내려면 관절 하나가 얼마나 정확해야 하나</span>
  작업 반경 1250 mm, 7 관절이 RSS 로 기여
    관절당 허용 기여        34/√7        = <span class="ok">12.9 µm</span>
    최외곽 관절 환산 각도    12.9/1250    = <span class="ok">2.1″</span>

  이 문서의 4축 암 사양 ±30″ 는 레버 350 mm 에서도  <span class="no">51 µm</span>
  <span class="c">→ 같은 '관절형' 위상이지만 부품 등급이 다른 물건이다.</span>
  <span class="c">  아크초급 광학 인코더 + 예압 정밀 베어링 + 카본 링크 + 링크별 온도 보상</span>
  <span class="c">  + B89.4.22 인증 체적 캘리브레이션(수천 파라미터).</span></pre>

  <h3>제품화 관점에서는 논쟁의 여지가 없다</h3>""")
A(table(["", "질량", "점유면적", "설치", "이동"],
        [[l("자체 문형 리그"), n("~300 kg"), n("1900 × 900"), d("바닥 앵커"), d("불가")],
         [l("<strong>상용 암 2.5 m + 삼각대</strong>"), n("<strong>~25 kg</strong>"), n("<strong>φ700</strong>"), d("<strong>무앵커</strong>"), d("<strong>케이스 1개</strong>")]],
        minw=540))
A(fig("S_상용암구성", "S", "상용 암 기반 구성", "무엇을 사고 무엇을 만드는가",
      "상용 7축 관절형 계측 암을 삼각대에 세우고 팁에 마이크로 스테이지와 절연 블록을 거쳐 CO2 토치를 단다. 파워케이블은 암이 아니라 별도 밸런서가 지지한다. 어깨와 팔꿈치 관절에 1.8 kg 토치용 중력 보상을 넣는다.",
      "<b>계측은 사고 인터페이스는 만든다.</b> 회색은 상용품 그대로, 청록은 우리가 만드는 것이다. 앞의 여섯 위상 검토에서 세운 판정 기준 — <b>“계측되지 않는 변형을 만들지 않는다”</b> — 이 그대로 적용되어 ④ 마이크로 스테이지와 ⑥ 케이블 외부 지지가 필수 조건으로 나온다.",
      ["<strong>7축 계측 암</strong> — 상용품. 진행·자세의 DC 담당",
       "<strong>J2 중력 보상</strong> — 1.8 kg 토치용 재설계 (기하는 상세설계 §4)",
       "<strong>J4 중력 보상</strong> — 동일",
       "<strong>마이크로 스테이지 2축</strong> — 위빙 AC 전담. 위상과 무관하게 필요",
       "<strong>G10 절연 블록</strong> — 용접 전류 차단. 기존 설계 그대로",
       "<strong>케이블 밸런서</strong> — 파워케이블을 암에서 분리. 필수 조건"]))

A("""  <h3>그래도 검증되지 않은 것 셋</h3>
  <div class="prose">
    <p><strong>FARO의 34&nbsp;µm는 정적 점 측정 스펙이다.</strong> B89.4.22는 인증 아티팩트를 천천히 터치하는 시험이고, <strong>1.5~10&nbsp;Hz 추종에 대한 스펙은 없다.</strong> 다음 셋은 가정할 것이 아니라 실측해야 한다.</p>
  </div>
  <pre class="calc"><span class="c">(1) 케이블 드래그 — 인코더는 관절 각도를 읽지 '링크 휨' 을 못 읽는다</span>
  카본 링크 φ60×t2.5, 자유장 700 mm  →  k ≈ 114 N/mm
    측력  5 N  →  링크 한 단만으로   <span class="no"> 44 µm</span>
    측력 10 N  →                 <span class="no"> 87 µm</span>
    측력 20 N  →                 <span class="no">175 µm</span>   <span class="c">(관절 연쇄라 실제는 더 크다)</span>
  <span class="c">→ CO2 파워케이블을 암에 매다는 순간 34 µm 스펙이 무의미해진다. 별도 지지가 필수 조건.</span>

<span class="c">(2) 위빙 관성 — 마이크로 스테이지를 빼면 암 팁 등가질량이 그대로 실린다 (±3 mm)</span>
                                    1.5 Hz    3 Hz    5 Hz
  마이크로 없음 (팁 등가질량 3 kg)        0.80 N  3.20 N  <span class="no">8.88 N</span>
  마이크로 스테이지 (1.8 kg)            0.48 N  1.92 N  5.33 N
  마이크로 + 경량 토치넥 (0.35 kg)       0.09 N  0.37 N  <span class="ok">1.04 N</span>
  <span class="c">→ 8.9 N 이 카본 링크에 78 µm 를 만든다. 마이크로 스테이지 없이는 34 µm 가 살아남지 못한다.</span>

<span class="c">(3) 용접 환경</span>
  스패터 · 복사열 · 300 A 아크의 EMI · 용접전류 접지.
  <span class="c">정밀 계측기를 용접 부스에 넣는 문제다. G10 절연은 이 문서의 설계를 그대로 가져간다.</span></pre>

  <h3>중력 보상으로 해결되는가 — 절반만</h3>
  <p class="prose">토치가 1.8&nbsp;kg뿐이니 어깨·팔꿈치에 커스텀 스프링을 넣으면 되지 않느냐는 접근은 <strong>관절 선정이 정확하다</strong>. 7축 중 중력 토크가 걸리는 것은 J2·J4뿐이고(나머지는 롤 축), 토크 증가폭도 감당 못 할 크기가 아니다.</p>""")
A(table(["", "표준 프로브", "CO2 토치 1.8 kg", "증가"],
        [[l("J2 어깨 (링크 수평)"), n("36.5 N·m"), n("<strong>52.5 N·m</strong>"), n("+44 %")],
         [l("J4 팔꿈치 (링크 수평)"), n("11.5 N·m"), n("<strong>19.2 N·m</strong>"), n("+66 %")]],
        minw=520))
A("""  <p class="prose">다만 <strong>스프링의 형태</strong>가 문제다. 중력 토크는 <code>m·g·L·sin&nbsp;φ</code>인데 선형 토션 스프링은 직선이라 한 점에서만 맞는다. 어깨 52.5&nbsp;N·m, 작업 범위 φ = 30°~150°에서의 잔여 불균형이다.</p>""")
A(table(["보상 방식", "최대 잔여", "팁 환산력"],
        [[l("보상 없음"), n("52.5 N·m"), n("42.0 N")],
         [l("선형 토션 스프링"), n("17.7 N·m"), n("14.2 N")],
         [l("정력 (constant torque)"), n("13.1 N·m"), n("10.5 N")],
         [l("<strong>무영장력 스프링</strong>"), n("<strong>0.0 N·m</strong>"), n("<strong>0.0 N</strong>")]],
        minw=460))
A("""  <p class="note">넓은 범위에서는 <strong>선형 토션 스프링이 정력 장치보다도 못하다</strong>. 피벗 바로 위에 고정점을 두는 <strong>무영장력 스프링 기하</strong>는 sin을 정확히 낸다 — 앵글포이즈 램프, LaCoste 중력계, 정밀 관절암이 모두 이 방식이고 §3에서 진자 힌지를 검토할 때 쓴 것과 같은 원리다.</p>
  <p class="note"><strong>이 표는 실제 설계에서 채택되지 않았다.</strong> 상세설계 문서(<code>arm_design.html</code>) §4 가 무영장력을 <strong>배치</strong> 때문에 버렸다 — 시브 암·튜브 옆 스프링 팩·케이블 앵커가 모두 몸체 밖으로 나와 팔 단면이 Ø85 에서 165 mm 가 됐기 때문이다. 채택된 것은 이 표의 <strong>선형 토션 스프링</strong>, 즉 FARO 특허가 힌지 안에 넣는 머신드 코일이고, 잔여는 용접사가 든다. 근거는 이 표가 세지 않은 항 하나다 — 용접사는 원래 토치 자중을 들고 용접한다.</p>
  <p class="prose">더 중요한 것은 <strong>스프링이 푸는 문제가 무엇인가</strong>이다.</p>""")
A(table(["원인", "크기", "성질", "스프링", "비고"],
        [[l("<strong>용접사 지지 피로</strong>"), n("52 N·m"), d("결정론적"), d('<span class="chip ok">해결</span>'), d("<strong>이것이 스프링의 진짜 값이다</strong>")],
         [l("페이로드 자중 링크 휨"), n("12.8 N → 111 µm"), d("자세의 함수"), d('<span class="chip no">못함</span>'), d("스프링은 <em>관절</em>에, 휨은 <em>링크</em>에 있다. <strong>토치를 단 상태로 재캘리브레이션</strong>하면 모델에 흡수된다")],
         [l("케이블 드래그"), n("5~20 N → 44~175 µm"), d("비결정론적"), d('<span class="chip no">못함</span>'), d("캘리브레이션으로도 못 지운다. 외부 지지 필수")],
         [l("위빙 관성"), n("1.8 kg × ω²A"), d("동적"), d('<span class="chip no">못함</span>'), d("<strong>중력 보상은 무게를 없애지 질량을 없애지 못한다</strong> — 상세설계 문서 원칙 1과 같은 얘기")],
         [l("관절 마찰 · 히스테리시스"), n("—"), d("—"), d('<span class="chip no">악화</span>'), d("스프링 앵커가 스틱슬립을 더한다. FARO의 24 µm 반복도는 관절 마찰이 낮고 일정해서 나오는 값이다")]],
        minw=860))
A("""  <p class="note">그리고 실무 제약 하나 — <strong>FARO를 사서 어깨를 열면 B89.4.22 인증과 보증이 날아간다.</strong> 그러니 이 아이디어는 사실상 아래 <strong>C안(자체 암 개발)</strong>에 속한다. 거기서는 완전히 표준적인 설계 요소이고 오히려 필수다.</p>

  <h3>정정 — 위빙 대역 ±5 µm 는 요구사항이 아니었다</h3>
  <pre class="calc"><span class="c">이 문서와 상세설계 문서가 써 온 ±5 µm 는 마이크로 스테이지가 '우연히 낸 값' 이다.</span>
<span class="c">실제 요구는 수용 시험 4번 :  weave_params.extract() 진폭 오차 ≤ 2 %</span>

  진폭 ±2 mm 의 2 %  =  <span class="ok"> 40 µm</span>
  진폭 ±3 mm 의 2 %  =  <span class="ok"> 60 µm</span>
  진폭 ±5 mm 의 2 %  =  <span class="ok">100 µm</span>
  재생 대상 myCobot 280 의 반복도  =  ±500 µm

  <span class="c">→ 위빙 대역 허용치는 5 µm 이 아니라 40~100 µm 로 보는 것이 맞다.</span>

<span class="c">§1 의 기준은 이 값을 넣어 재도출을 마쳤다 — extract() 의 실제 알고리즘에서 역산했다.</span>
  위빙 3 Hz 까지 지원  →  f_n ≥ <span class="ok">20.9 Hz</span>   <span class="c">(수용 시험 4번이 시험하는 범위)</span>
  위빙 5 Hz 까지 지원  →  f_n ≥ <span class="ok">27.9 Hz</span>
  <span class="c">그리고 이 재도출로 기각 판정 셋이 위빙 기준만으로는 통과하게 됐다 — §4 참조.</span></pre>

  <h3>“완전 벤치마킹” 의 세 가지 해석</h3>""")
A(table(["", "내용", "비용", "기간", "평가"],
        [[l("A. 사서 쓴다"), d("상용 암 + 토치 어댑터 + 마이크로 + SW"), n("₩7,000만~1.2억"), n("즉시"), d("연구 단계 최선")],
         [l("<strong>B. SW 제품</strong>"), d("고객이 암을 보유, 우리는 어댑터 키트 + SW"), n("<strong>개발비만</strong>"), n("6~12개월"), d("<strong>제품화 최단 경로</strong>")],
         [l("C. 암을 직접 만든다"), d("설계를 벤치마킹해 자체 개발"), n("₩5,000만+"), n("1~2년+"), d("해자가 기구가 아니라 캘리브레이션에 있다")]],
        minw=740))
A("""  <p class="note"><strong>C안의 함정을 짚어야 한다.</strong> 34&nbsp;µm는 기구 설계에서 나오는 것이 아니라 <strong>개체별 체적 캘리브레이션</strong>에서 나온다. 기구를 똑같이 만들어도 캘리브레이션 체계가 없으면 100~200&nbsp;µm에서 멈춘다. 자체 암을 하려면 <em>암 설계</em>가 아니라 <strong>캘리브레이션 인프라</strong>(인증 아티팩트, 다자세 동정, 온도 모델)에 투자해야 한다. B안이 제품화 관점에서 가장 현실적이다 — 차별화가 기구가 아니라 “용접 위빙을 LfD로 학습·재생한다”는 소프트웨어에 있고, 계측은 검증된 상용품에 얹는 구조다.</p>

  <h3>이 문서의 작업 중 살아남는 것</h3>""")
A(table(["살아남음", "버려짐"],
        [[d("궤적 스키마 v1 — 캡처↔학습↔재생의 유일한 계약"), d("문형 · 기둥 · 빔 · 가새")],
         [d("<strong>마이크로 스테이지 2축</strong> — 매크로 위상과 무관하게 필요"), d("트롤리 · r 리니어 · Z 마스트 · 에어 밸런서")],
         [d("케이블을 고정부에 클램프 · 외부 지지"), d("자체 4축 계측 관절 암")],
         [d("G10 절연 · EMI 대책 · 양압 퍼지"), d("바닥 앵커 · 설치 캘리브레이션")],
         [d("오차 예산 방법론 · 수용 시험 6항목"), d("BOM 대부분 (₩771만 → ~₩150만 어댑터)")],
         [d("IMU 투트랙 검증"), d("—")],
         [d("<strong>“계측되지 않는 변형을 만들지 않는다”는 판정 기준</strong>"), d("—")]],
        minw=620))
A("""  <p class="note">여섯 위상을 계산으로 걸러 온 판정 기준이 그대로 상용 암 평가에 적용됐고, <strong>케이블 드래그와 위빙 관성이라는 두 실격 요인을 바로 짚어낸 것이 그 기준</strong>이다. 구조 검토가 폐기되는 것이 아니라 판정 도구로 남는다.</p>

  <h3>다음 단계 — 가정하지 말고 잰다</h3>
  <p class="prose">이 결정을 가르는 데이터는 하나다. <strong>상용 암에 토치 질량을 달고 위빙 대역에서 흔들었을 때 실제로 몇 µm가 나오는가.</strong> 데이터시트에 없는 숫자다. 데모나 렌탈로 아래 셋을 재면 판정이 끝난다.</p>
  <ol class="steps">
    <li><span class="n">1</span><div class="b"><h3>동적 추종</h3><p>토치 더미 1.8 kg 부착 후 1·3·5 Hz × ±3 mm 가진, <code>weave_params.extract()</code>로 진폭 재현율을 되뽑는다. 상세설계 문서의 수용 시험 4번을 그대로 쓴다.</p></div><span class="crit">진폭 오차 ≤ 2 %</span></li>
    <li><span class="n">2</span><div class="b"><h3>링크 휨</h3><p>팁에 5·10·20 N 측력을 걸고 다이얼 게이지로 실측한다. 케이블 외부 지지의 필요성이 여기서 정량화된다.</p></div><span class="crit">k ≥ ? N/mm</span></li>
    <li><span class="n">3</span><div class="b"><h3>아크 EMI</h3><p>아크를 켠 상태에서 인코더 카운트 드롭·노이즈를 본다. 절연과 차동 전송으로 충분한지, 추가 차폐가 필요한지가 갈린다.</p></div><span class="crit">카운트 드롭 0</span></li>
  </ol>
</section>""")

# ══ §6 정정 ══
A('<hr class="rule">')
A('''<section class="blk">
  <h2>정정 이력</h2>
  <p class="prose">이 검토 과정에서 내가 틀렸던 것들이다. 남겨 두지 않으면 같은 오류가 다음 검토에서 반복된다.</p>
  <ol class="corr">
    <li><h3>원칙 2 “외팔보를 만들지 않는다”의 근거가 틀렸다</h3>
      <p><span class="was">기존 근거</span> — 외팔 붐(3EI/L³)과 양단 강접 빔(192EI/L³)의 33배 차이. 이건 <strong>빔</strong> 얘기이고 위상의 결정타가 아니다. 실제 결정타는 <strong>하중선이 기둥선 위에 있어 비틀림 항이 0</strong>이라는 것이다. 원칙의 문장은 유지하되 근거를 교체해야 한다.</p></li>
    <li><h3>외팔보 첫 계산에서 기둥 비틀림을 빠뜨렸다</h3>
      <p><span class="was">26~28 Hz</span>로 “외팔도 충분하다”고 먼저 답했으나, 붐이 레버암이라 면외 하중이 기둥을 비튼다는 항이 빠져 있었다. 넣으면 <strong>17~19 Hz</strong>로 결론이 뒤집힌다. 팁 질량도 BOM 재합산으로 15 → 20 kg로 올렸다.</p></li>
    <li><h3>공진 공표값 79.6 Hz는 프레임만의 값이었다</h3>
      <p>마스트도 직렬 항인데 빠져 있었다. Z 완전 신장 시 <strong>34.4 Hz</strong>다. 기준은 통과하지만 공표값을 고치고, 수용 시험 3번에 <strong>“Z 완전 신장 상태에서 측정”</strong>이라는 조건을 붙여야 한다.</p></li>
    <li><h3>가새 강성 식에서 부착 높이비를 빠뜨렸다</h3>
      <p><code>4·EA/L·(a/L)²</code> 로 계산해 89.1 Hz가 나왔으나 <code>(h/H)²</code> 항이 없었다. 정정하면 <strong>79.6 Hz</strong>다. 여전히 외팔의 4.6배라 결론은 안 바뀐다.</p></li>
    <li><h3>“관절형은 정확도가 아니라 접근성” 은 비교 대상을 잘못 잡았다</h3>
      <p>갠트리 CMM(1~3&nbsp;µm)과의 비교로는 맞지만, <strong>비교했어야 할 대상은 내가 설계한 146&nbsp;µm였다.</strong> FARO급 2.5&nbsp;m 암은 34&nbsp;µm로 <span class="was">4.3배 더 정확하고 35배 가볍다</span>. 각도 증폭 논리 자체는 맞으나 그것으로 관절형 매크로를 통째로 기각한 것이 틀렸다 — <strong>위상이 아니라 실행 품질이 지배한다.</strong> §6 참조.</p></li>
    <li><h3>30&nbsp;Hz 기준은 두 오류가 서로를 상쇄한 값이었다</h3>
      <p>허용치를 <span class="was">±5&nbsp;µm</span>로 지나치게 좁게 잡고(실제 요구는 2&nbsp;% = 60&nbsp;µm), 반대로 구동 주파수를 <span class="was">1.5&nbsp;Hz</span>로 낮게 잡았다(F<sub>h</sub> ∝ ω² 이라 5&nbsp;Hz에서 11배). <code>extract()</code>의 실제 알고리즘에서 다시 도출하면 <strong>위빙 3&nbsp;Hz 지원 시 21&nbsp;Hz, 5&nbsp;Hz 지원 시 28&nbsp;Hz</strong>다. 그리고 이 재도출로 <strong>기각 판정 셋이 위빙 기준만으로는 통과</strong>하게 되어 §4의 근거가 여러 항으로 흩어졌다.</p></li>
    <li><h3>위빙 대역 ±5&nbsp;µm 를 요구사항인 것처럼 써 왔다</h3>
      <p>그 값은 마이크로 스테이지가 <em>우연히 낸 값</em>이지 요구사항이 아니다. 실제 요구는 수용 시험 4번의 “진폭 오차 ≤ 2 %”이고, 진폭 ±3&nbsp;mm에서 <strong>60&nbsp;µm</strong>다. 재생 대상 myCobot 280의 반복도는 ±500&nbsp;µm다. §1의 기준은 이 값을 넣어 <strong>재도출을 마쳤다</strong> — 결과는 아래 항목에 있다.</p></li>
    <li><h3>“위빙 고조파는 진폭이 작다”는 논거가 틀렸다</h3>
      <p><span class="was">기존 논거</span> — “삼각 위빙 3고조파는 진폭의 11 %, 5고조파는 4 %”. 구조에 걸리는 것은 변위가 아니라 <strong>가속도</strong>이고, 삼각파의 가속도 스펙트럼은 <strong>고조파에 걸쳐 평평</strong>하다. 6차(9 Hz)가 1차와 똑같은 힘을 낸다. 실제 결정타는 진폭이 아니라 <strong>f<sub>n</sub> 에 얹히는 고조파의 Q 배 증폭</strong>이다.</p></li>
    <li><h3>이동질량 150 g 은 더미 토치를 가정한 값이었다</h3>
      <p>이 리그는 <strong>실물 CO2 반자동 용접</strong>의 위빙을 잰다. 토치 전체가 마이크로 이동측에 실리므로 <span class="was">0.15 kg</span> 이 아니라 <strong>1.8 kg</strong>(케이블 분리 시)이다. 반력이 질량에 정비례하므로 <strong>수용 기준이 20 → 21~28&nbsp;Hz(위빙 3~5&nbsp;Hz)로 올라간다.</strong> 채택안 34.4 Hz 는 여전히 통과하고 기각한 다섯 안은 더 크게 미달하므로 결론은 바뀌지 않는다.</p></li>
    <li><h3>스팬과 r 스트로크를 한 덩어리로 줄였다</h3>
      <p>r을 600으로 줄일 근거(정확도·비용·4G 도달)를 스팬에도 적용해 1200으로 함께 줄였는데, <strong>둘은 독립 결정</strong>이다. 스팬은 강성과 거의 무관하고 1G 작업 공간만 정한다. 1200은 심 중심~기둥면이 525 mm로 필요치 700에 못 미친다.</p></li>
  </ol>
</section>''')

A('''<div class="foot">
  <span>myCobot 280 위빙 LfD 파이프라인</span>
  <span>매크로 위상 결정 근거</span>
  <span>기구 상세설계 부속 문서</span>
  <span>REV 1</span>
</div>
</div>''')

html = "\n\n".join(P)

# h2 에 절 번호를 자동으로 붙인다 (본문 §N 참조와 대조 가능하게)
import itertools
_c = itertools.count(1)
html = re.sub(r'<h2>', lambda m: f'<h2><span class="secno">§{next(_c)}</span>', html)

out = os.path.join(DOCS, "macro_topology_rationale.html")
open(out, "w", encoding="utf-8").write(html)
print(f"작성 완료: {out}  ({os.path.getsize(out):,} bytes)")
