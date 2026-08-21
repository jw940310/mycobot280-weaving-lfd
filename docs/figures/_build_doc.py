#!/usr/bin/env python3
"""docs/capture_rig_design.html 재조립.

도면 7장은 docs/figures/*.svg 에서 본문만 뽑아 쓰고(클래스는 페이지 CSS가 준다),
산문·표·계산서는 이 스크립트가 정본이다. 도면을 고쳤으면 _bodies.json 을 다시
만든 뒤 이 스크립트를 돌린다.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
B = json.load(open(os.path.join(HERE, "_bodies.json"), encoding="utf-8"))
CSS = open(os.path.join(HERE, "_css.txt"), encoding="utf-8").read()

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
        items = "".join(f'<li><b>{i+1}</b><span>{t}</span></li>' for i, t in enumerate(legend))
        leg = f'\n  <ol class="legend">{items}</ol>'
    return f'''<figure class="sheet"><div class="sheet-inner">
  <div class="sheet-head"><span class="dwg-id">도면 {dwg}</span><span class="dwg-name">{name}</span><span class="dwg-meta">{meta}</span></div>
  <div class="dwg-wrap"><svg class="dwg" viewBox="{d['vb']}" role="img" aria-label="{aria}">
{d['body']}
  </svg></div>{leg}
  <figcaption>{cap}</figcaption>
</div></figure>'''


P = []
A = P.append

A(f'''<title>양단 지지 캡처 리그</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap">
<style>{CSS}</style>
{DEFS}
<div class="wrap">''')

# ── 헤더 ──
A('''<header>
  <p class="eyebrow">위빙 LfD 캡처 리그 · 최종 상세설계</p>
  <h1>양단 지지 캡처 리그</h1>
  <p class="lede">강관 기둥 둘 사이에 빔을 강접으로 걸고 에어 밸런서로 마스트를 무중력으로 매단다. 구조에 외팔보가 하나도 없고, 진행은 직선축이, 위빙은 마이크로 스테이지가 담당한다. 자세와 말단 오프셋은 4축 계측 관절 암이 맡고, IMU가 제2트랙으로 검증한다.</p>
  <dl class="specs">
    <div><dt>절대 정확도</dt><dd>±0.20 <small>mm</small></dd></div>
    <div><dt>위빙 재현 오차</dt><dd>0.65 <small>% · 허용 2 %</small></dd></div>
    <div><dt>자세 정확도</dt><dd>0.025 <small>° · 투트랙</small></dd></div>
    <div><dt>1차 공진</dt><dd>33.3 <small>Hz · 계통값</small></dd></div>
    <div><dt>설치 면적</dt><dd>2400×1600</dd></div>
    <div><dt>개략 비용</dt><dd>₩807 <small>만</small></dd></div>
  </dl>
</header>''')

# ── 세 원칙 ──
A('''<section class="prose">
  <h2>설계를 지배하는 세 원칙</h2>

  <h3>1. 밸런서와 마이크로 스테이지는 서로 다른 일을 한다</h3>
  <p>에어 밸런서는 <strong>중력(DC)만</strong> 상쇄한다. 매단 질량을 <em>무게 없게</em> 만들지만 <em>질량 없게</em> 만들지는 못하므로, 1.5&nbsp;Hz 위빙에는 여전히 관성력이 걸린다. 위빙은 마이크로 스테이지가 전담한다.</p>
  <p>마이크로는 위빙 관성을 <strong>매크로 25&nbsp;kg에서 이동질량 1.8&nbsp;kg으로, 즉 14배</strong> 줄인다. 이 리그는 <strong>실물 CO2 반자동 용접</strong>을 재므로 이동측에는 토치 헤드·클램프·G10 블록·IMU·상부 테이블이 모두 실린다 — 더미 토치가 아니다. <strong>파워케이블은 마이크로의 고정부에 클램프하고 토치까지 서비스 루프를 둔다</strong>: 이동질량이 2.6 → 1.8&nbsp;kg이 되고 케이블 드래그가 위빙축에서 빠진다.</p>
  <p>밸런서가 없앤 것은 <em>마찰</em>이 아니라 <strong>들어올릴 무게 자체</strong>다. 매크로는 전부 직선축이라 중력을 받는 회전 조인트가 없고, Z 방향 하중은 베어링을 누르는 대신 마스트를 그냥 미끄러져 내려가게 만든다.</p>
  <pre class="calc">밸런서 없으면 : 매단 하중 8~12 kg = <span class="no">80~120 N</span> 을 용접사가 직접 든다
밸런서 있으면 : 무게가 상쇄되고 남는 것은
                 밸런서 부동 오차   ±0.5~1 N
                 Z 가이드 드래그    0.4~1.2 N  <span class="c">(무씰 · 벨로즈 커버)</span>
                                    2~6 N      <span class="c">(씰형 프로파일 레일 — 쓰지 않는다)</span>
                 합계 목표          <span class="ok">≤ 2 N</span></pre>
  <p style="margin-top:14px">이 값이 진행 방향 조작감을 결정한다. 특히 <strong>3G 상진에서는 Z가 진행축</strong>이라 용접사가 심 300&nbsp;mm를 2분 내내 밀어올리는 힘이 곧 이 값이다 — Z축에 씰형 레일을 쓰면 3~7&nbsp;N이 되어 피로도가 급격히 올라간다.</p>

  <h3>2. 외팔보를 만들지 않는다</h3>
  <p>외팔 붐(3EI/L³)과 양단 강접 빔(192EI/L³)의 차이는 <strong>33배</strong>다. 같은 강관을 써도 지지 방식만 바꾸면 강성이 그만큼 달라진다. 이 리그에는 외팔보가 하나도 없다 — 빔은 양단 강접, 기둥은 양단 구속(바닥 앵커 + 빔 강접)이다.</p>
  <p>대가로 회전 자유도를 잃지만 <strong>맞대기 심은 직선</strong>이라 빔 방향 직선 주행만으로 충분하고, 오히려 각도 증폭이 원천적으로 사라진다.</p>
  <p class="note"><strong>조인트가 모멘트를 받아야 한다.</strong> 아래 44.9&nbsp;Hz는 기둥-빔이 강접(용접 또는 플랜지 + 고력볼트)이라는 전제다. 핀이나 클레비스로 이으면 12EI/L³ → 3EI/L³로 강성이 4배 떨어져 22.4&nbsp;Hz가 된다. 모듈로 분해·재조립하려면 반드시 플랜지 강접을 쓴다.</p>

  <h3 style="margin-top:22px">3. 자세 기구에는 여유 자유도를 준다</h3>
  <p>회전축 3개로 만든 자세 기구는 <strong>반드시 특이점을 갖는다</strong> — SO(3)를 세 개의 회전 파라미터로 전역 매개화할 수 없기 때문이다. 그리고 요-피치-롤 짐벌의 특이점은 피치 90°, 즉 <strong>토치 수평(2G·3G)</strong>이라는 가장 많이 쓰는 자세에 정확히 얹힌다.</p>
  <p>그래서 3축 짐벌 대신 <strong>4축 계측 관절 암(350&nbsp;mm)</strong>을 쓴다. 여유 1축으로 특이점을 회피하고, 같은 부품이 <strong>4G에서 모재 밑으로 파고드는 오프셋</strong>과 <strong>토치 하향↔상향 180° 범위</strong>를 함께 낸다.</p>
  <p>덤으로 <strong>위빙 평면 정렬 문제가 사라진다</strong>. 위빙은 언제나 모재 표면에 평행한 평면에서 일어나는데, 마이크로 스테이지를 관절 암 <em>아래</em>(토치 직결)에 두면 팔이 토치를 돌릴 때 마이크로 평면이 따라 돌아 자동으로 정렬된다. 절대 방향은 팔 인코더가 주고 IMU가 교차 검증한다 — 수동 인덱싱 마운트도 카운터스프링도 필요 없다.</p>
</section>''')

# ── 공진 계산 ──
A('''<section>
  <h2>공진 · 전도 계산</h2>
  <pre class="calc"><span class="c">── 1차 공진 ─────────────────────────────────────────────</span>

기둥 φ150×t6 강관 ×2, H2200  ·  빔 φ150×t6, 스팬 2400
상부 유효질량 40 kg,  I = π/64 (150⁴ − 138⁴) = 7.05 × 10⁶ mm⁴

  <span class="c">면내 (심 진행 방향) — 강접 모멘트 골조</span>
    기둥  k = 2 × 12EI/L³ =  3,177 N/mm    f =  44.9 Hz
    빔    k = 192EI/L³    = 19,577 N/mm    f = 181.8 Hz
    결합                                   f = <span class="ok">43.5 Hz</span>

  <span class="c">면외 (위빙 방향) — 무가새</span>
    k = 2 × 3EI/L³ = 794 N/mm              f = <span class="no">22.4 Hz</span>  ← 지배
  <span class="c">면외 + 대각 가새 φ60×t4 ×4 (조인트 손실 1/4 가정)</span>
    k = 12,539 N/mm                        f = <span class="ok">89.1 Hz</span>

<span class="c">── 기각한 두 안 ─────────────────────────────────────────</span>

  알루미늄 T슬롯 포털 (90×90 ×4, 볼트 조인트)    <span class="no">2.8 Hz</span>  ✕
  강관 지브 (외팔 기둥 + 외팔 붐 1200)          18.3 Hz  △
      빔 강성비   양단 강접 / 외팔 붐 = <span class="ok">33배</span>

  <span class="c">2.8 Hz는 토폴로지가 아니라 재질·볼트 조인트의 값이었다.
  같은 포털을 용접 강관으로 지으면 22~44 Hz가 나온다.</span>

<span class="c">── 프레임값이 아니라 계통값으로 판정한다 ─────────────────</span>

  위 89.1 Hz 는 <span class="c">프레임만</span>의 값이다. Z 마스트도 직렬 항이므로 넣어야 한다.
  마스트 φ150×t6, 가이드 블록 아래 돌출 1100 (Z 완전 신장 = 최악)
    k_마스트 = 3EI/1100³                    = 3,177 N/mm

  면외 (위빙)  가새 프레임 6,852 ∥ 마스트 3,177 = 2,171 N/mm   f = <span class="ok">33.3 Hz</span>
  면내 (진행)  기둥 프레임 3,177 ∥ 마스트 3,177 = 1,589 N/mm   f = <span class="ok">28.5 Hz</span>
                                              <span class="c">(면내에서 빔은 축력만 받아 참여하지 않는다)</span>

  위빙 대역 응답 = Q·F_h·roll/k    <span class="c">Q≈15, F_h=0.389 N, 컷오프 25 Hz</span>
    면외  15 × 0.389 × 0.564 / 2,171 = <span class="ok">1.5 µm</span>
    면내  15 × 0.389 × 0.769 / 1,589 = <span class="ok">2.8 µm</span>       <span class="c">예산 ±5 µm</span>

<span class="c">── 전도 모멘트 ──────────────────────────────────────────</span>

  양단 지지  →  전도 모멘트 <span class="ok">0</span>  (카운터웨이트 불필요)
  앵커는 전도 방지가 아니라 <span class="c">기둥 고정단 확보</span>를 위해 넣는다.
  핀 접합이면 3,177 → 794 N/mm 로 4배 떨어진다.</pre>
  <p class="note" style="margin-top:18px">면외(위빙 방향)가 약축이라는 점이 이 구조의 유일한 주의 사항이다. 마이크로 스테이지가 위빙을 흡수하지만 <strong>반력이 0이 되지는 않는다</strong> — 스테이지 마찰 0.05&nbsp;N에 이동질량 1.8&nbsp;kg의 <strong>관성 반력 0.58&nbsp;N</strong>(1.5&nbsp;Hz·±3&nbsp;mm)이 더해지고, 삼각 위빙은 가속도 스펙트럼이 고조파에 걸쳐 평평해 <strong>f_n에 얹히는 고조파가 Q≈15배로 증폭</strong>된다. 무가새 22.4&nbsp;Hz는 확정 사양 기준(21&nbsp;Hz)을 겨우 넘을 뿐이고 마스트를 직렬로 넣으면 미달한다. <strong>면외 대각 가새는 선택이 아니라 필수</strong>이며, 수용 시험 3번에서 실측으로 확인한다.</p>
</section>''')

# ── 도면 H ──
A(fig("H_전체조립", "H", "전체 조립 정면도", "Scale 1:5 · 단위 mm · REV 2",
      "양단 지지 캡처 리그 전체 조립 정면도. 바닥 앵커로 고정된 강관 기둥 두 개 사이에 상부 빔이 헌치 강접으로 걸려 있다. 빔 위 리니어 레일을 트롤리가 주행하고 에어 밸런서가 Z 마스트를 매단다. 마스트 하단에 4축 계측 관절 암과 마이크로 스테이지, 토치가 달려 작업대 위 모재를 향하며, 하중은 빔에서 양쪽 기둥으로 갈라져 내려간다.",
      "<b>하중이 빔에서 양쪽 기둥으로 갈라져 내려간다.</b> 청록 화살표가 그 경로이고, 구조에 외팔보가 없다는 것이 이 도면의 요점이다. 빔-기둥 접합부의 헌치는 강접(모멘트 접합)을 뜻한다. 마스트는 트롤리·빔·밸런서 뒤를 지나 상하로 슬라이드하며 1G 자세에서 상단이 빔 위로 약 545&nbsp;mm 튀어나온다. 레이아웃 도면이므로 브래킷·체결 상세는 생략했다.",
      ["<strong>강관 기둥 ×2</strong> φ150 × t6, H2200 (용접 일체)",
       "<strong>베이스 플레이트 + 바닥 앵커</strong> M16, 기둥당 2 — 전도가 아니라 <em>고정단 확보</em>용",
       "<strong>헌치 강접 접합</strong> — 용접 또는 플랜지 + 고력볼트. 핀 접합 금지",
       "<strong>상부 빔</strong> φ150 × t6, 스팬 2400, 양단 강접",
       "<strong>r 리니어 가이드 + 자성 스케일</strong> 스트로크 2000",
       "<strong>트롤리 + 리니어 스케일</strong> — 심 진행 방향(r) 담당",
       "<strong>에어 밸런서</strong> 롤링 다이어프램 + 정밀 레귤레이터",
       "<strong>Z 마스트</strong> 1500 + 스케일, 스트로크 1100 (텔레스코픽 아님)",
       "<strong>4축 계측 관절 암</strong> — 자세 + 오프셋 (도면 J)",
       "<strong>마이크로 스테이지 · 절연 블록 · 토치 · IMU</strong>"]))

# ── 도면 I ──
A(fig("I_평면도", "I", "평면도 · 스팬과 면외 가새", "Scale 1:5 · 단위 mm · REV 2",
      "양단 지지 리그 평면도. 스팬 2400 양 끝에 기둥이 서고 각 기둥에서 면외 방향으로 대각 가새 두 개씩이 뻗어 바닥에 고정된다. 빔은 파선으로 그려져 있고 그 아래 모재의 용접선을 따라 트롤리가 2000밀리미터를 주행한다. 위빙 방향이 포털의 면외 약축과 일치한다.",
      "<b>빔 방향이 곧 용접선 진행 방향이고, 위빙 방향은 포털의 약축과 일치한다.</b> 그래서 면외 대각 가새 4개가 필수다. 빔은 이 평면에서 기둥보다 위에 있으므로 파선으로 그렸다. 심에 수직한 위빙은 마이크로 스테이지가 ±30&nbsp;mm 범위에서 전담하므로 진폭 ±3&nbsp;mm에 열 배의 여유가 있고, 곡선 심이 그 범위를 넘으면 모재를 다시 세워야 한다."))

# ── 도면 J ──
A(fig("J_말단상세", "J", "말단 상세 · 관절 암과 절연", "Scale 1:1 · 단위 mm · REV 3",
      "말단 상세도. 마스트 하단에서 4축 계측 관절 암이 뻗고, 각 조인트에 로터리 인코더가 있다. 팔 끝에 진행축과 위빙축 두 개의 크로스롤러 스테이지가 토치에 직결되어 붙고, 절연 블록을 거쳐 토치와 IMU가 이어지며 용접전류 경로가 절연 블록에서 차단된다.",
      "<b>관절 암이 오프셋·자세 범위·특이점 회피를 한 부품으로 낸다.</b> 조인트 4개(청록 = 인코더)로 여유 1축을 확보해 토치 수평 자세의 특이점을 피하고, 하향에서 상향까지 180° 범위를 낸다. <b>마이크로 스테이지는 팔 아래·토치 직결이라 위빙 평면에 자동 정렬된다</b> — 인덱싱 마운트가 필요 없다. 실물 CO2 토치를 직결하므로 <b>이동질량 ≤1.8&nbsp;kg</b>(토치 헤드 0.85~1.10 + 클램프·G10 0.30~0.45 + IMU + 상부 테이블, <b>케이블은 고정부 클램프</b>), 마찰 ≤0.10&nbsp;N이다. 씰 없는 크로스롤러를 쓰는 이유는 프로파일 레일의 씰 드래그가 1&nbsp;N 급이라 위빙 관성력 0.58&nbsp;N을 압도하기 때문이다. 양쪽 코일은 센터링 스프링(k ≤ 16&nbsp;N/m)인데 <b>수평 자세에서 무부하 시 중앙 복귀용</b>이다 — 2G·3G에서는 한 축이 수직이 되어 토치 자중 17.7&nbsp;N이 걸리고, 그것은 스프링이 아니라 <b>용접사의 손이 받는다(실제 용접과 동일)</b>.",
      ["<strong>Z 마스트 하단</strong> — 여기까지가 매크로",
       "<strong>4축 계측 관절 암</strong> 350&nbsp;mm — 인코더 4 (청록), 여유 1축",
       "<strong>마이크로 2축</strong> 크로스롤러 + 스케일, 토치 직결 — 위빙 충실도를 단독 결정",
       "<strong>G10 절연 블록</strong> — 용접전류가 베어링을 타지 못하게",
       "<strong>토치 + IMU</strong> ICM-42688-P · SPI 1 kHz — 자세 제2트랙",
       "<strong>접지 클램프</strong> — 반드시 모재에, 아크 가까이"]))

# ── 도면 K ──
A(fig("K_위빙평면정렬", "K", "4G 구성 · 관절 암과 스패터 실드", "개념도 · 축척 없음",
      "4G 구성 상세. 마스트가 모재 옆으로 내려오고 4축 관절 암이 아래로 늘어졌다가 다시 위로 꺾여 모재 밑으로 파고든다. 토치가 위를 향하고, 아크에서 떨어지는 스패터는 고정부에 붙인 실드 두 장이 받는다. 실드 가운데는 토치가 지나가는 관통부다.",
      "<b>4G는 이 리그에서 가장 까다로운 자세이고, 두 가지 대비가 있어야 성립한다.</b> 첫째는 <b>여유 자유도</b> — 팔이 아래로 늘어졌다가 다시 위로 꺾여야 하고, 그 경로에 3축 짐벌이라면 특이점이 놓인다. 둘째는 <b>스패터</b> — 4G에서만 마이크로 스테이지가 아크 아래(41° 원뿔 안)에 오는데, 이 스테이지는 마찰 0.10&nbsp;N을 위해 일부러 씰을 없앤 크로스롤러다. 실드는 <b>고정부에 붙여</b> 마이크로 이동질량 1.8&nbsp;kg에 아무것도 더하지 않고, 밸런서용 압축공기의 양압 퍼지가 남은 미세 분진을 막는다."))

# ── 투트랙 ──
A('''<section>
  <h2>자세 계측 — 기계식 · IMU 투트랙</h2>
  <p class="prose">말단 자세를 4축 관절 암의 인코더로 직접 재고, 토치에 붙인 IMU를 제2트랙으로 병행한다.</p>

  <h3 style="margin-top:22px">왜 기계식으로 재야 하는가</h3>
  <p class="prose">토치 팁은 손목 중심에서 <strong>350&nbsp;mm 떨어져 있다</strong>. 그래서 자세 오차가 그대로 위치 오차로 증폭된다.</p>
  <pre class="calc">TCP = 손목위치 + R(자세) × 오프셋(350 mm)
                              → δTCP = δR × 350

  IMU 단독 자세 0.30°   →  <span class="no">1.83 mm</span>
  4축 관절 암          →  <span class="ok">0.118 mm</span>     개선 16배

  <span class="c">짐벌은 세 축이 모두 팁에서 350 mm 떨어져 있지만, 관절 암은
  레버가 팁 쪽으로 갈수록 짧아져 총합이 오히려 작다.</span></pre>
  <p class="note" style="margin-top:16px"><strong>이전 개정판의 ±0.10&nbsp;mm는 이 항을 누락한 값이었다.</strong> 무계측 볼조인트 + IMU 구성이었다면 매크로를 0.10&nbsp;mm로 만들어 놓고 토치 오프셋에서 1.84&nbsp;mm를 잃고 있었을 것이다. 자세는 각도 자체가 출력이라 레버 증폭이 없지만, <em>그 자세를 TCP 위치로 옮기는 순간</em> 오프셋만큼 증폭된다.</p>

  <h3 style="margin-top:26px">두 트랙의 역할</h3>
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>트랙</th><th>강점</th><th>약점</th><th>담당</th></tr></thead>
      <tbody>
        <tr><td class="rowlab">4축 관절 암</td><td>드리프트 0, 특이점 없음, 오프셋 겸용</td><td>대역폭이 인코더 샘플링에 묶임, 유격</td><td>자세 기준값</td></tr>
        <tr><td class="rowlab">IMU</td><td>1 kHz 고대역, 각속도 직접 측정</td><td>yaw 드리프트, roll·pitch 0.2~0.5°</td><td>고주파 보강 · 각속도</td></tr>
      </tbody>
    </table>
  </div>
  <p class="prose" style="margin-top:16px"><strong>융합</strong>은 상보 필터로 한다 — 기계식이 저주파 절대 기준, IMU가 고주파. 토치를 관절 회전으로 위빙하는 습관이 있는 용접사에게는 이 고주파 보강이 특히 필요하다.</p>
  <p class="prose"><strong>교차 검증</strong>이 실은 더 값어치가 크다. 두 트랙의 차이가 임계를 넘으면 <strong>관절 유격·슬립·충격</strong>이 생겼다는 뜻이다. 단일 트랙이면 조용히 틀린 데이터를 쌓지만, 투트랙이면 그 순간을 로그로 잡아낸다. 수용 시험 이후 상시 운용 지표로 쓴다.</p>
</section>''')

# ── 축별 계측 ──
A('''<section>
  <h2>축별 계측 사양</h2>
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>축</th><th>방식</th><th>스트로크</th><th>분해능</th><th>정확도</th><th>역할</th></tr></thead>
      <tbody>
        <tr><td class="rowlab">r (진행)</td><td>자성 리니어 스케일 (RLS LM10 급)</td><td class="num">2000</td><td class="num">1 µm</td><td class="num">±45 µm</td><td>심 진행</td></tr>
        <tr><td class="rowlab">Z</td><td>자성 리니어 스케일</td><td class="num">1100</td><td class="num">1 µm</td><td class="num">±32 µm</td><td>높이 · 3G 진행</td></tr>
        <tr><td class="rowlab">마이크로 X</td><td>소형 스케일</td><td class="num">±30</td><td class="num">1 µm</td><td class="num">±5 µm</td><td>진행 미세</td></tr>
        <tr><td class="rowlab">마이크로 Y</td><td>소형 스케일</td><td class="num">±30</td><td class="num">1 µm</td><td class="num">±5 µm</td><td><strong>위빙 전담</strong></td></tr>
        <tr><td class="rowlab">관절 암 4축</td><td>로터리 인코더 ×4 (±30″), 예압 베어링</td><td class="num">각 ±180°<br>합성 피치 −20°~+200°</td><td class="num">0.001°</td><td class="num">TCP 기여 0.118 mm</td><td><strong>자세 + 오프셋<br>제1트랙</strong></td></tr>
        <tr><td class="rowlab">자세 3축</td><td>IMU ICM-42688-P, SPI 1 kHz</td><td class="num">—</td><td class="num">—</td><td class="num">0.2~0.5°</td><td>자세 제2트랙 · 교차검증</td></tr>
      </tbody>
    </table>
  </div>
</section>''')

# ── 오차 예산 ──
A('''<section>
  <h2>오차 예산 <small style="font-weight:400;color:var(--muted);font-size:15px">— r=1000, 1G 기준</small></h2>
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>오차원</th><th>기여</th><th>성질</th></tr></thead>
      <tbody>
        <tr><td><strong>관절 암 4축 → TCP</strong> (인코더 70 + 유격 96)</td><td class="num">118 µm</td><td>저주파 계통 · 지배항</td></tr>
        <tr><td>r 스케일 정확도 (스팬 2000)</td><td class="num">45 µm</td><td>계통 · 보정 가능</td></tr>
        <tr><td>Z 스케일 정확도</td><td class="num">32 µm</td><td>계통 · 보정 가능</td></tr>
        <tr><td>r 레일 진직도</td><td class="num">40 µm</td><td>위치 함수 · LUT</td></tr>
        <tr><td>마스트 진직도 + 가이드 유격</td><td class="num">40 µm</td><td>위치 함수 · LUT</td></tr>
        <tr><td>마스트 틸트 (IMU 보정 후 잔차)</td><td class="num">40 µm</td><td>저주파 계통</td></tr>
        <tr><td>축 직각도 잔차</td><td class="num">35 µm</td><td>계통</td></tr>
        <tr><td>열팽창 (보정 후 잔차, 강재 12 ppm/°C)</td><td class="num">25 µm</td><td>완속 변동</td></tr>
        <tr><td>마이크로 스케일 (2축 RSS)</td><td class="num">7 µm</td><td>계통</td></tr>
        <tr><td>빔 처짐 (양단 강접, LUT 보정 후)</td><td class="num">5 µm</td><td>저주파 계통</td></tr>
      </tbody>
      <tfoot><tr><td>RSS 합계</td><td class="num">≈ 0.15 mm</td><td>공표값 ±0.20 mm</td></tr></tfoot>
    </table>
  </div>
  <p class="note" style="margin-top:18px"><strong>관절 암 항이 예산의 지배항</strong>이고, 그 안에서도 조인트 유격(96&nbsp;µm)이 인코더(70&nbsp;µm)보다 크다 — <strong>유격은 캘리브레이션으로 지울 수 없으므로 예압 베어링이 필수</strong>다. 인덱싱 마운트가 사라지면서 재현성 20&nbsp;µm 항도 함께 없어졌다. 매크로 축은 모두 직선이라 각도 증폭이 없다. 빔 처짐과 마스트 틸트는 r·Z 위치의 함수인 저주파 계통오차라 위빙 대역을 오염시키지 않고 LUT로 보정한다. 위빙 대역(사양 0.5~3&nbsp;Hz) 오차는 마이크로 스케일 ±3&nbsp;µm에 스테이지 변형 2&nbsp;µm를 더한 <strong>±5&nbsp;µm</strong>인데, <strong>매크로와 완전히 무관하지는 않다</strong> — 마이크로가 걸러 낸 뒤에도 남는 관성 반력 0.58&nbsp;N이 구조 공진에서 Q배 증폭되므로, 이 예산은 <strong>수용 시험 3번이 지켜 주는 전제</strong> 위에 성립한다. 다만 <strong>±5&nbsp;µm은 요구사항이 아니라 마이크로 스테이지가 낸 값</strong>이다 — 실제 요구는 수용 시험 4번의 진폭 오차 ≤ 2&nbsp;%이고, 그것으로 역산한 기준은 <strong>확정 사양 0.5~3&nbsp;Hz에서 f_n ≥ 21&nbsp;Hz</strong>다. 계산상 면외 33.3&nbsp;Hz(+59&nbsp;%) · 면내 28.5&nbsp;Hz(+36&nbsp;%)로 통과하고, 사양을 넘긴 5&nbsp;Hz 운봉이 나와도 여유가 있다.</p>
</section>''')

# ── 도면 L, M ──
A(fig("L_공압계통", "L", "공압 계통도", "계통도 · 축척 없음 · REV 2",
      "공압 계통도. 0.4에서 0.6 메가파스칼 공급이 필터와 드라이어를 거쳐 분기되며, 한쪽은 정밀 레귤레이터를 통해 에어 밸런서 실린더로, 다른 한쪽은 감압 레귤레이터를 거쳐 인코더 인클로저 세 곳의 양압 퍼지로 간다.",
      "<b>밸런서를 위해 어차피 끌어온 압축공기를 인코더 보호에 재활용한다.</b> 오버헤드 접근의 유일한 약점이 흄이 올라오는 길목에 스케일이 놓인다는 것인데, 감압 레귤레이터 하나를 분기해 인클로저를 0.02&nbsp;MPa로 가압하면 흄이 안으로 들어오지 못한다. 별도 설비가 필요 없다."))

A(fig("M_자세별구성", "M", "자세별 구성 · 1G ~ 4G", "개념도 · 축척 없음",
      "1G부터 4G까지 네 가지 자세의 리그 구성. 문형 구조는 네 경우 모두 동일하며 마스트 하강량과 모재 배치만 바뀐다. 4G는 오프셋 암 어댑터로 모재 밑을 우회하거나, 리그를 그대로 둔 채 모재 프레임만 1800에서 1200으로 낮춘다.",
      "<b>위에서 내려오는 방식은 4G에서 모재가 마스트를 가로막아 원리적으로 불가하다.</b> 양단 지지는 기둥을 옮길 수 없으므로 해법은 둘이다 — 오프셋 암 어댑터로 모재 밑을 우회하거나, 리그는 그대로 두고 <strong>모재 프레임만 1800에서 1200으로 낮춰</strong> 용접사가 앉거나 무릎 자세로 아래에서 접근한다. 후자가 토치 상향이라는 4G의 본질을 유지하면서 재캘리브레이션도 필요 없다. 모재 픽스처는 회전 클램프로 수평·수직 2자세 + 높이 3단(600 / 1000 / 1400)을 지원한다."))

# ── BOM ──
BOM = [("기둥 ×2 · 빔 · 베이스 · 앵커 · 가새", "φ150×t6 강관 H2200 ×2, 빔 φ150×t6 스팬 2400, 헌치 강접, 베이스 t20 + 앵커 M16 ×8, 면외 대각 가새 φ60×t4 ×4", 110),
       ("트롤리 + r 가이드", "프로파일 레일 2400 ×2 + 블록 4", 45),
       ("Z 마스트 가이드", "무씰 프로파일 레일 1500 ×2 + 블록 4 + 벨로즈 커버 (드래그 ≤1.2 N)", 40),
       ("리니어 스케일 2ch", "자성 스케일 r 2000 / Z 1100, 분해능 1 µm", 50),
       ("에어 밸런서 + 공압", "롤링 다이어프램 실린더, 정밀 레귤레이터, 필터·드라이어·배관", 115),
       ("마이크로 스테이지", "크로스롤러 XY ±30, 이동질량 ≤1.8 kg (실물 CO2 토치 직결) + 소형 스케일 2ch + 케이블 고정부 클램프", 95),
       ("4축 계측 관절 암", "링크 4 + 정밀 로터리 인코더 ×4 (±30″), 예압 앵귤러컨택트 조인트", 140),
       ("4G 스패터 실드", "고정부 부착 2분할 판 + 토치 관통부, 양압 퍼지 연결", 15),
       ("말단 · IMU · 전자", "G10 절연 블록, 토치 클램프, ICM-42688-P, Teensy 4.1, 카운터 보드 8ch", 57),
       ("모재 픽스처", "회전 클램프, 수평·수직 2자세 + 높이 3단", 45),
       ("인클로저 · 퍼지", "스케일 커버, 양압 배관, 부트, 컨포멀 코팅", 25),
       ("가공 · 용접 · 도장 · 예비", "—", 70)]
rows = "".join(f'<tr><td class="rowlab">{a}</td><td>{b}</td><td class="num">₩{c}만</td></tr>' for a, b, c in BOM)
A(f'''<section>
  <h2>BOM</h2>
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>항목</th><th>사양</th><th>개략가</th></tr></thead>
      <tbody>{rows}</tbody>
      <tfoot><tr><td>합계</td><td>3축 짐벌 + 인덱싱 마운트(105만)를 4축 관절 암 + 실드(155만)로 교체 · 무계측 볼조인트였다면 위치 오차가 1.84 mm였다</td><td class="num">₩{sum(c for _,_,c in BOM)}만</td></tr></tfoot>
    </table>
  </div>
</section>''')

# ── 캘리브레이션 ──
CAL = [("빔 · 심 정렬", "빔의 r축과 모재 심이 평행하도록 픽스처를 정렬한다. r 양단에서 심까지의 거리를 다이얼 게이지로 재어 차이가 0.1&nbsp;mm 이내가 되게 맞춘다.", "세팅마다"),
       ("축 직각도", "r⊥Z, r⊥마이크로 Y. 그리드 5×3점 다점 측정 후 최소자승으로 직각도 오차를 뽑아 보정 행렬에 넣는다.", "제작 시 1회"),
       ("스케일 계수", "게이지 블록 또는 기준 스케일 바로 r·Z 각각의 계수를 검정한다. 레이저 간섭계를 대여할 수 있으면 그쪽이 확실하다.", "제작 시 1회"),
       ("빔 처짐 LUT", "r을 5점 이동시키며 다이얼 게이지로 말단 Z 처짐을 측정해 r의 함수로 표를 만든다. 양단 강접이라 값 자체가 작지만(≈5&nbsp;µm) 확인은 해 둔다.", "제작 시 1회"),
       ("마스트 틸트 LUT", "토치 IMU로 r·Z 격자에서 틸트를 읽어 표를 만든다. IMU가 절대 틸트를 직접 재므로 별도 계측기가 필요 없다.", "제작 시 1회"),
       ("온도 보정 계수", "기둥·빔 2점 온도를 로깅하며 기준 길이를 재측정해 스케일 계수의 온도 의존성을 구한다. 시연 전 30분 웜업을 절차에 넣는다.", "계절별 재확인"),
       ("마이크로 영점 · 스케일", "게이지 블록으로 두 축의 영점과 계수를 검정한다. 관절 암이 평면을 자동 정렬하므로 인덱싱 절차는 없다. <strong>위빙 진폭 정확도를 직접 결정하므로 가장 정성 들일 항목이다.</strong>", "월 1회"),
       ("TCP 피벗 + 관절 암 DH + IMU 오프셋", "팁 위치를 고정한 채 토치를 여러 자세로 돌려 피벗 캘리브레이션으로 TCP 오프셋을 구하고, 같은 데이터로 관절 암 4축의 DH 파라미터(링크 길이·영점·축 비틀림)와 IMU↔토치 회전 오프셋을 함께 동정한다. <strong>관절 암이 오차 예산의 지배항이므로 이 동정의 품질이 곧 전체 정확도다.</strong>", "토치 교체 시")]
steps = "".join(f'<li><span class="n">{i+1}</span><div class="b"><h3>{t}</h3><p>{d}</p></div><span class="crit">{w}</span></li>' for i, (t, d, w) in enumerate(CAL))
A(f'<section><h2>캘리브레이션 절차</h2><ol class="steps">{steps}</ol></section>')

# ── 수용 시험 ──
TEST = [("1", "반복도", "고정 기준점 20회 터치", "σ ≤ 0.05 mm"),
        ("2", "절대 정확도", "기준 스케일 바 2점 거리", "오차 ≤ 0.20 mm"),
        ("3", "1차 공진 · 정적 강성", "임팩트 해머 가진 + 토치 IMU 가속도 FFT로 f_n과 Q를, 푸시풀 게이지 + 다이얼로 k를 잰다. <strong>면내·면외 두 방향 모두, Z를 완전히 신장한 상태에서</strong>. 기준 f_n은 확정한 위빙 사양(0.5~3 Hz)에서 역산했다 — <code>weave_params.extract()</code> 기준", "f_n ≥ 21 Hz<br>k ≥ 250 N/mm (케이블 10 N)<br>(계산 33.3 / 28.5 Hz)"),
        ("4", "위빙 재현", "리니어 스테이지로 1·2·3 Hz × 진폭 2·3·5 mm 주입 후 <code>weave_params.extract()</code>로 되뽑기", "진폭 오차 ≤ 2 %"),
        ("4b", "위빙 평면 자동 정렬", "2G·3G 세팅에서 <strong>수직 성분을 포함한 삼각 위빙</strong>을 주입해 되뽑기. 관절 암이 평면을 따라 도는지 확인", "수직 성분 누락 0"),
        ("4d", "특이점 회피", "1G(하향) → 2G·3G(수평) → 4G(상향)로 자세를 연속 전환하며 관절 암 야코비안 조건수 기록", "조건수 ≤ 20<br>전 구간 연속"),
        ("4c", "투트랙 일치도", "관절 암 인코더 자세와 IMU 자세를 동시 기록해 차이 추이 확인", "RMS ≤ 0.3°<br>드리프트 없음"),
        ("5", "TCP 마찰", "푸시풀 게이지. 진행은 <strong>Z 방향(3G 조건)</strong>으로 잰다", "위빙 ≤ 0.15 N<br>Z 진행 ≤ 2 N"),
        ("6", "간섭 검증", "동일 시연을 리그 부착/미부착으로 수행. IMU 가속도 스펙트럼 + <strong>심 위치별 진행속도 프로파일</strong> 비교", "고조파 분포 유지<br>속도 드리프트 ≤ 5 %")]
trows = "".join(f'<tr><td class="num">{n}</td><td class="rowlab">{t}</td><td>{m}</td><td class="num">{p}</td></tr>' for n, t, m, p in TEST)
A(f'''<section>
  <h2>수용 시험</h2>
  <div class="tbl-wrap"><table>
    <thead><tr><th>#</th><th>항목</th><th>방법</th><th>합격 기준</th></tr></thead>
    <tbody>{trows}</tbody>
  </table></div>
</section>

<section class="warn">
  <span class="k">3번이 미달하면</span>
  <h2>공진은 마이크로 스테이지로 우회할 수 없다</h2>
  <p>구조가 흔들리면 레일도 함께 흔들리는데 매크로 스케일은 그 변위를 읽지 못한다. 계측되지 않는 오차로 남으므로 후처리로도 지울 수 없다. <strong>마이크로 스테이지가 위빙 하중을 14배 줄이지만 0으로 만들지는 못하고</strong>, 남은 관성 반력이 f_n에서 Q배 증폭되기 때문이다. 미달이면 <strong>먼저 이동질량부터 줄인다</strong> — 응답이 이동질량에 정비례하므로 케이블을 고정부로 옮기는 것만으로 30&nbsp;% 가 빠진다. 구조 쪽 미달은 거의 항상 <strong>면외 방향</strong>이며, 순서는 <strong>① 가새 체결 재조임 → ② 가새 단면 φ60→φ76 확대 → ③ 앵커 추가 → ④ 빔-기둥 접합을 핀에서 강접으로 교정</strong>이다. 각 단계 후 3번을 재시험한다. 4번(위빙 재현)은 3번을 통과한 뒤에 의미가 있으므로 순서를 바꾸지 않는다.</p>
</section>''')

# ── SW 인터페이스 ──
A('''<section class="prose">
  <h2>후속 소프트웨어 인터페이스</h2>
  <p>이번 범위는 기구 설계까지지만, 나중 캡처 패키지가 막히지 않도록 계약만 고정해 둔다.</p>
  <ul style="font-size:14.5px; line-height:1.7; padding-left:20px">
    <li>인코더 <strong>8채널</strong>(r · Z · 마이크로 2 · 관절 암 4) → RS-422 차동 → 카운터 보드 → USB</li>
    <li>IMU → Teensy 4.1, SPI 1 kHz, 하드웨어 타임스탬프 첨부</li>
    <li>전 채널 공통 타임스탬프, 지터 &lt; 100 µs</li>
    <li>EMI: 차동 전송 + 페라이트 + 옵토 아이솔레이션 (TIG HF 아크 스타트 대비)</li>
    <li>출력 계약: TCP pose = r + Z + 마이크로 2축 + <strong>관절 암 4축(IMU 융합)</strong> → <strong>스키마 v1 CSV</strong> (<code>frames.reference: workpiece</code>, <code>source: human_demo</code>)</li>
  </ul>
  <p style="margin-top:14px">스키마 v1이 캡처↔학습↔재생의 유일한 계약이므로, 리그를 이렇게 바꿔도 DMP 학습·재생·평가 코드는 한 줄도 바뀌지 않는다.</p>
</section>''')

# ── 부록 ──
A('''<section class="prose">
  <h2>부록 — 검토했으나 기각한 안</h2>
  <p>이 리그가 지금 형태가 된 경위를 남긴다. 같은 질문이 다시 나올 때 계산을 반복하지 않기 위한 기록이며, 채택된 안보다 기각된 안이 더 많다.</p>
</section>''')

A(fig("N_체인비교", "N", "매달린 핀 링크 체인 vs 강성 마스트", "개념도 + 복원력 선도",
      "매달린 핀 링크 체인과 강성 마스트의 비교. 체인은 매단 점에서 수평으로 벗어날수록 진자 복원력이 비례해 커지지만, 강성 마스트는 트롤리가 따라 움직이므로 횡방향 복원력이 항상 0이다. 아래 선도는 수평 이탈에 따른 횡방향 힘을 보여준다.",
      "<b>체인이 무엇을 주고 무엇을 가져가는지 한 장에 담았다.</b> 매크로 마찰이 1&nbsp;N에서 0.001&nbsp;N으로 떨어지는 대신, 매단 점에서 벗어난 만큼 진자 복원력 W·x/L을 용접사가 버텨야 한다. 아래 선도의 기울기가 곧 체인 길이의 역수이고, <b>그 선이 허용 횡력과 만나는 지점이 한 테이크에 쓸 수 있는 심 길이의 절반</b>이다."))

A('''<section>
  <h3 style="margin-bottom:12px">A. 계측 방식</h3>
  <div class="tbl-wrap"><table>
    <thead><tr><th>검토안</th><th>핵심 수치</th><th>판정</th></tr></thead>
    <tbody>
      <tr><td class="rowlab">카메라 + ArUco 마커</td><td class="num">아크광 10⁶ cd/m²</td>
          <td>기각 — 흄·스패터까지 겹쳐 용접 환경에서 원리적으로 불가. 이 판단이 기계식 리그 전체의 출발점이다.</td></tr>
      <tr><td class="rowlab">드로우와이어 다변측량</td><td class="num">장력 5~15 N ×4</td>
          <td>기각 — 와이어 장력이 용접사 손에 직접 걸린다.</td></tr>
    </tbody>
  </table></div>

  <h3 style="margin:26px 0 12px">B. 매크로 구조</h3>
  <div class="tbl-wrap"><table>
    <thead><tr><th>검토안</th><th>핵심 수치</th><th>판정</th></tr></thead>
    <tbody>
      <tr><td class="rowlab">SCARA 3-DoF</td><td class="num">1G ◎ / 2G·3G △<br>4G ✕</td>
          <td>기각 — 수직 모재가 팔의 작업 평면을 자르고, 3G 위빙의 수직 성분이 Z축 마찰 0.5~2 N에 직접 걸린다.</td></tr>
      <tr><td class="rowlab">하단 기립 다관절<br><small style="color:var(--muted);font-weight:400">“바닥에서 뱀처럼 올라오는 형태”</small></td><td class="num">f_n 8~12 Hz</td>
          <td>기각 — 위빙 고조파와 간섭. 조인트 인코더는 <em>관절 각도</em>를 읽지 <em>링크 휨</em>을 못 읽으므로 마이크로 스테이지로 우회할 수 없다. 이 검토가 <strong>“계측되지 않는 변형을 만들지 않는다”</strong>는 판단 기준을 세웠고, 이후 공진·유격 항목이 모두 같은 기준으로 걸러졌다.</td></tr>
      <tr><td class="rowlab">알루미늄 T슬롯 포털</td><td class="num">f_n 2.8 Hz</td>
          <td>기각 — 볼트 조인트 컴플라이언스. <strong>토폴로지가 아니라 재질 문제였는데 토폴로지를 버리는 오판을 했고, 그 탓에 한동안 지브로 우회했다.</strong></td></tr>
      <tr><td class="rowlab">자립 지브<br><small style="color:var(--muted);font-weight:400">외팔 기둥 + 외팔 붐</small></td><td class="num">f_n 18.3 Hz<br>전도 224 N·m</td>
          <td>기각 — 외팔보 둘. 빔 강성이 양단 강접 대비 1/33이고 카운터웨이트 76 kg이 필요했다.</td></tr>
      <tr><td class="rowlab">매달린 핀 링크 체인</td><td class="num">0.23 mm<br>3G 불가</td>
          <td>기각 — 아래 상세.</td></tr>
      <tr style="background:var(--accent-soft)"><td class="rowlab">양단 지지 문형</td><td class="num">f_n 89 Hz<br>0.15 mm</td>
          <td><strong>채택</strong> — 외팔보가 없고 매크로 축이 모두 직선이라 각도 증폭이 0이다.</td></tr>
      <tr><td class="rowlab">XY 크로스 레일 추가</td><td class="num">+₩80만</td>
          <td><strong>기각 아님</strong> — 곡선 심이나 ±30 mm를 넘는 횡이동이 필요해지면 채택할 확장안.</td></tr>
    </tbody>
  </table></div>

  <h3 style="margin:26px 0 12px">C. 자세 대응</h3>
  <div class="tbl-wrap"><table>
    <thead><tr><th>검토안</th><th>판정</th></tr></thead>
    <tbody>
      <tr><td class="rowlab">픽스처를 돌려 3G를 2G처럼</td><td>기각 — 중력 방향이 바뀌어 3G가 아니게 된다. <strong>흘러내리는 용융지와 싸우는 것이 3G 위빙의 본질</strong>인데 눕히면 다른 동작이 된다.</td></tr>
      <tr><td class="rowlab">4G 기둥 이설</td><td>기각 — 양단 지지는 기둥을 옮길 수 없다.</td></tr>
      <tr style="background:var(--accent-soft)"><td class="rowlab">4G 모재 프레임 하강</td><td><strong>채택</strong> — 1800 → 1200. 리그 불변이라 재캘리브레이션이 필요 없다.</td></tr>
    </tbody>
  </table></div>
</section>

<section class="prose">
  <h3>핀 링크 체인을 기각한 네 가지 이유</h3>
  <p><strong>1. 마찰 이점의 근거가 약하다.</strong> 인장 핀조인트의 마찰이 0.001&nbsp;N으로 마스트(1&nbsp;N)의 1000분의 1인 것은 맞다. 그러나 그 1&nbsp;N은 진행 방향의 DC 성분이라 위빙 파형을 오염시키지 않고, 실제 MIG 토치 케이블 드래그(수&nbsp;N)보다도 작다. 용접사가 이미 그보다 큰 저항에 익숙하다.</p>
  <p><strong>2. 더 나쁜 힘을 들여온다.</strong> 진자 복원력 F&nbsp;=&nbsp;W·x/L은 심 위치에 비례해 <strong>변한다</strong>. 전반부는 진행을 밀어주고 후반부는 거스르므로 진행 속도에 체계적 드리프트가 남고, DMP가 그것을 시연의 일부로 학습한다. LfD에서는 일정한 1&nbsp;N보다 변하는 0~2&nbsp;N이 나쁘다 — 위치와 상관된 힘은 데이터에 각인되기 때문이다. <strong>밸런서로도 줄일 수 없다</strong>: 인장 전용 부재는 총 지지력이 하중과 같아야 하므로 분담 방식과 무관하고, 밸런서 케이블도 연직에서 기울면 같은 수평 성분을 낸다.</p>
  <p><strong>3. 3G가 구조적으로 안 된다.</strong> 체인은 길이가 고정이라 팽팽한 상태에서 토치가 구면에 갇힌다.</p>
  <pre class="calc">체인 L=1000 을 연직으로 늘어뜨린 상태에서

  100 mm 상승 → 옆으로 <span class="no">436 mm</span> 이탈
  200 mm       → <span class="no">600 mm</span>
  300 mm       → <span class="no">714 mm</span>

제자리에서 올리려면 체인을 접어야 하는데, 접힌 링크는 펴지려 한다.

<span class="c">마스트는 모멘트를 전달하므로 길이 방향(Z)으로 미끄러지기만 하면 된다.
체인은 인장 전용이라 길이가 고정이고 방향만 바뀐다 — 구 위에 갇힌다.</span></pre>
  <p>그런데 <strong>3G는 위빙이 가장 중요한 자세다</strong>. 수직 상진은 삼각·휘핑 위빙 없이 성립하지 않으므로, 이 프로젝트의 deliverable이 위빙 재현인 이상 3G를 잃는 것은 본말전도다.</p>
  <p><strong>4. 정확도 · 복잡도 · 비용.</strong> 회전 조인트가 오차를 레버만큼 증폭한다(체인 인코더 180&nbsp;µm + 조인트 유격 130&nbsp;µm이고, <strong>유격은 캘리브레이션으로 지울 수 없다</strong>). 직선 2축의 합이던 계측이 3축 FK + DH 동정이 되고, 비용이 +₩55만 든다. 계측 업계가 같은 결론을 내렸다 — 직교 갠트리 CMM 1~3&nbsp;µm 대 같은 가격대 관절형 암 20~60&nbsp;µm이며, 관절형이 존재하는 이유는 정확도가 아니라 접근성이다.</p>

  <h3 style="margin-top:30px">검토 과정에서 채택된 것</h3>
  <p>기각 목록만 남기면 오해가 생기므로 함께 적는다. 다음 세 가지는 논의 중에 나와 설계를 실제로 개선했다.</p>
  <ul style="font-size:14.5px; line-height:1.7; padding-left:20px">
    <li><strong>양단 지지</strong> — 자립 지브(18.3&nbsp;Hz)보다 낫다(89&nbsp;Hz). 알루미늄 2.8&nbsp;Hz를 근거로 포털 토폴로지를 버렸던 오판을 바로잡았다.</li>
    <li><strong>매단 점을 시연마다 옮긴다</strong> — 트롤리로 일반화되어 남아 있다. r축이 그것이다.</li>
    <li><strong>손목 계측과 4축 관절 암</strong> — “체인 버전에서 3G는 왜 괜찮은가”, “손목도 기계식으로 재겠다”, “4G가 부적절해 보인다”, “핀-링크 체인이 해결책 아닌가”라는 네 질문을 검증하다 나왔다. 위빙 평면 정렬 결함, 토치 오프셋 350&nbsp;mm 누락, 짐벌 범위 ±60° 미달과 특이점 위치 — 셋 다 안 짚었으면 데이터를 망칠 항목이었다. 마지막 질문의 “여러 개의 핀 조인트”라는 발상을 <em>매크로가 아니라 말단에</em> 적용한 것이 4축 관절 암이다.</li>
  </ul>

  <h3 style="margin-top:30px">재검토 트리거</h3>
  <ul style="font-size:14.5px; line-height:1.7; padding-left:20px">
    <li>심이 곡선이거나 ±30&nbsp;mm를 넘는 횡이동이 필요 → <strong>XY 크로스 레일</strong> (+₩80만)</li>
    <li>공진 실측이 기준 미달 → 수용 시험 3번의 대응 순서 (이동질량 → 가새 → 앵커 → 접합). 또는 <strong>지원할 위빙 상한을 낮춰</strong> 기준 자체를 내린다 — 사양 3&nbsp;Hz에서 21&nbsp;Hz, 2&nbsp;Hz로 낮추면 14&nbsp;Hz다</li>
    <li>수용 시험 6번에서 <strong>마찰 1&nbsp;N이 실제로 시연을 왜곡한다는 결과</strong>가 나오면 → 체인을 1G·2G·4G 한정으로 재검토 (3G는 여전히 마스트)</li>
    <li>오차 예산의 지배항을 더 줄이려면 → 관절 암 조인트 유격 축소(예압 강화) 또는 인코더 등급 상향</li>
  </ul>
</section>''')

A('''<div class="foot">
  <span>myCobot 280 위빙 LfD 파이프라인</span>
  <span>양단 지지 · 기구 상세설계</span>
  <span>REV 2</span>
</div>
</div>''')

out = os.path.join(DOCS, "capture_rig_design.html")
open(out, "w", encoding="utf-8").write("\n\n".join(P))
print(f"작성 완료: {out}  ({os.path.getsize(out):,} bytes)")
