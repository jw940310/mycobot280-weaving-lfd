#!/usr/bin/env python3
"""도면 J(말단 상세)·K(4G 구성)를 4축 관절 암 + 스패터 실드 기준으로 재작도해
_bodies.json 에 반영한다."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
B = json.load(open(os.path.join(HERE, "_bodies.json"), encoding="utf-8"))


def joint(x, y, r=13):
    return (f'<circle class="ln-b fp" cx="{x}" cy="{y}" r="{r}"/>'
            f'<circle class="acc fa" cx="{x}" cy="{y}" r="{r-7}"/>')


def bar(x1, y1, x2, y2):
    return (f'<line class="bar-o" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>'
            f'<line class="bar-i" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')


def balloon(bx, by, tx, ty, n):
    return (f'<line class="ln-t" x1="{bx+(13 if tx>bx else -13)}" y1="{by}" x2="{tx}" y2="{ty}"/>'
            f'<circle class="ln-t fp" cx="{bx}" cy="{by}" r="13"/>'
            f'<text class="tn" x="{bx}" y="{by+4}" text-anchor="middle">{n}</text>')


# ══════════ 도면 J — 말단 상세 (Scale 1:1) ══════════
J = f'''
    <rect class="ln-b fp" x="150" y="30" width="50" height="60"/>
    <text class="tm" x="210" y="52">마스트 하단</text>

    {bar(175,100,175,188)}{bar(175,188,232,244)}{bar(232,244,300,268)}{bar(300,268,356,300)}
    {joint(175,100,14)}{joint(175,188)}{joint(232,244)}{joint(300,268,12)}

    <g transform="translate(356,300) rotate(-26)">
      <rect class="ln-b fp" x="-40" y="0" width="80" height="28"/>
      <rect class="acc-t fn" x="-32" y="20" width="64" height="6"/>
      <rect class="ln-b fp" x="-34" y="28" width="68" height="26"/>
      <rect class="acc-t fn" x="-27" y="46" width="54" height="6"/>
      <rect class="hot" x="-20" y="58" width="40" height="30" style="fill:url(#hxh);stroke-width:2.6"/>
      <rect class="ln-b fp" x="-14" y="92" width="28" height="170"/>
      <rect class="acc fa" x="14" y="130" width="44" height="22"/>
      <polygon class="ln-b fp" points="-14,262 14,262 10,286 -10,286"/>
      <polyline class="ln" points="-40,14 -50,4 -60,24 -70,4 -80,24 -90,14"/>
      <polyline class="ln" points="40,14 50,4 60,24 70,4 80,24 90,14"/>
      <polyline class="ln" points="-34,41 -44,31 -54,51 -64,31 -74,51 -84,41"/>
      <polyline class="ln" points="34,41 44,31 54,51 64,31 74,51 84,41"/>
    </g>

    <path class="hot-t" stroke-dasharray="8 6" d="M 481 553 L 400 397" marker-end="url(#ah)"/>
    <line class="hot-x" x1="374" y1="368" x2="406" y2="400"/>
    <line class="hot-x" x1="406" y1="368" x2="374" y2="400"/>
    <text class="th" x="428" y="366">전류 차단</text>
    <text class="tm" x="428" y="385">100 ~ 300 A</text>

    <rect class="ln-b" x="380" y="560" width="280" height="18" style="fill:url(#hx)"/>
    <circle class="fhot" cx="481" cy="558" r="7"/>
    <rect class="ln-b fp" x="600" y="550" width="28" height="28"/>
    <line class="ln-b" x1="628" y1="564" x2="700" y2="564"/>
    <line class="ln-b" x1="700" y1="564" x2="700" y2="572"/>
    <g class="ln-b"><line x1="686" y1="572" x2="714" y2="572"/><line x1="691" y1="580" x2="709" y2="580"/><line x1="696" y1="588" x2="704" y2="588"/></g>

    <text class="ta" x="60" y="150">4축</text>
    <text class="ta" x="60" y="168">관절 암</text>
    <text class="tm" x="60" y="188">인코더 4 (청록)</text>
    <text class="ta" x="560" y="330">마이크로 2축</text>
    <text class="tm" x="560" y="349">토치에 직결 →</text>
    <text class="tm" x="560" y="366">위빙 평면 자동 정렬</text>

    {balloon(96,100,160,100,1)}{balloon(96,244,218,244,2)}
    {balloon(600,412,404,340,3)}{balloon(214,404,372,384,4)}
    {balloon(690,470,470,468,5)}{balloon(760,520,630,560,6)}

    <rect class="ln-t fp" x="660" y="40" width="200" height="56"/>
    <line class="ln-t" x1="660" y1="66" x2="860" y2="66"/>
    <text class="tn" x="672" y="60">말단 — 관절 암 · 절연</text>
    <text class="tm" x="672" y="86">DWG J · REV 3 · 최종</text>
'''

# ══════════ 도면 K — 4G 구성 · 관절 암과 스패터 실드 ══════════
K = f'''
    <rect class="ln-b" x="140" y="24" width="520" height="16" style="fill:url(#hx)"/>
    <text class="tm" x="150" y="18">상부 빔</text>
    <rect class="ln-b fp" x="360" y="40" width="18" height="180"/>

    {bar(369,234,398,282)}{bar(398,282,452,306)}{bar(452,306,508,292)}{bar(508,292,540,268)}
    {joint(369,234)}{joint(398,282)}{joint(452,306)}{joint(508,292,12)}

    <g transform="translate(540,268) rotate(-160)">
      <rect class="ln-b fp" x="-34" y="0" width="68" height="24"/>
      <rect class="ln-b fp" x="-28" y="24" width="56" height="22"/>
      <rect class="hot" x="-17" y="46" width="34" height="24" style="fill:url(#hxh);stroke-width:2.4"/>
      <rect class="ln-b fp" x="-12" y="70" width="24" height="76"/>
      <polygon class="ln-b fp" points="-12,146 12,146 8,166 -8,166"/>
    </g>

    <rect class="ln-b" x="520" y="92" width="220" height="18" style="fill:url(#hx)"/>
    <circle class="fhot" cx="597" cy="110" r="6"/>
    <text class="tm" x="748" y="106">모재 1200</text>

    <g class="hot-t" stroke-dasharray="7 5">
      <line x1="597" y1="118" x2="522" y2="182"/><line x1="597" y1="118" x2="544" y2="182"/>
      <line x1="597" y1="118" x2="606" y2="182"/><line x1="597" y1="118" x2="632" y2="182"/>
    </g>
    <text class="th" x="668" y="156">스패터 낙하</text>

    <rect class="ln-b" x="498" y="186" width="56" height="10" style="fill:url(#hx)"/>
    <rect class="ln-b" x="588" y="186" width="56" height="10" style="fill:url(#hx)"/>
    <line class="ln-b" x1="512" y1="196" x2="512" y2="280"/>
    <line class="ln-b" x1="628" y1="196" x2="628" y2="280"/>
    <line class="ln-b" x1="512" y1="280" x2="628" y2="280"/>
    <line class="ln-b" x1="560" y1="280" x2="544" y2="272"/>
    <text class="ta" x="238" y="190">스패터 실드</text>
    <text class="tm" x="238" y="208">고정부 부착 —</text>
    <text class="tm" x="238" y="224">마이크로 이동질량 불변</text>
    <line class="ln-t" x1="360" y1="186" x2="494" y2="190"/>
    <line class="ln-t" x1="690" y1="212" x2="582" y2="192"/>
    <text class="tm" x="696" y="216">토치 관통부</text>

    <text class="ta" x="150" y="300">4축 관절 암이</text>
    <text class="ta" x="150" y="320">모재 밑으로 파고든다</text>
    <text class="tm" x="150" y="340">토치 상향 · 특이점 회피</text>
    <line class="ln-t" x1="300" y1="308" x2="392" y2="288"/>

    <circle class="ln-b fp" cx="754" cy="300" r="17"/>
    <path class="ln-b" d="M 730 342 Q 754 320 778 342"/>
    <line class="ln-b" x1="734" y1="342" x2="738" y2="410"/>
    <line class="ln-b" x1="774" y1="342" x2="770" y2="410"/>
    <line class="ln-b" x1="738" y1="410" x2="800" y2="418"/>
    <text class="tm" x="754" y="440" text-anchor="middle">용접사 (무릎 자세)</text>

    <line class="ln-b" x1="120" y1="452" x2="820" y2="452"/>
    <g class="ln-t">
      <line x1="150" y1="452" x2="139" y2="464"/><line x1="230" y1="452" x2="219" y2="464"/>
      <line x1="310" y1="452" x2="299" y2="464"/><line x1="390" y1="452" x2="379" y2="464"/>
      <line x1="470" y1="452" x2="459" y2="464"/><line x1="550" y1="452" x2="539" y2="464"/>
      <line x1="630" y1="452" x2="619" y2="464"/><line x1="710" y1="452" x2="699" y2="464"/>
      <line x1="790" y1="452" x2="779" y2="464"/>
    </g>
'''

B["J_말단상세"] = {"vb": "0 0 900 620", "body": J.strip()}
B["K_위빙평면정렬"] = {"vb": "0 0 900 480", "body": K.strip()}
json.dump(B, open(os.path.join(HERE, "_bodies.json"), "w"), ensure_ascii=False)
print("도면 J · K 재작도 완료")
