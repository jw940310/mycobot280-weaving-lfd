#!/usr/bin/env python3
# SCARA 캡처 리그 설계도서 → 16:9 pptx (python-pptx 없이 OOXML 직접 조립)
import os, zipfile, html
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PNG  = os.path.join(HERE, "png")
OUT  = "/home/jwkim/ros2_ws/docs/scara_rig.pptx"

IN = 914400
def E(v): return int(round(v * IN))
SW, SH = 12192000, 6858000          # 13.333 × 7.5 in

INK, MUT, RULE, RSOFT = "141A1B", "5C6A6C", "C2CDCE", "DBE2E2"
ACC, ACCW, HOT, HOTW  = "0C6C84", "DCECF0", "BC4E16", "F7E4D8"
PAPER, SHEET, WHITE   = "F2F4F4", "FBFCFC", "FFFFFF"
DARK, DINK, DMUT, DACC = "141A1B", "EDF1F1", "93A2A4", "57BFD6"

SANS, EA, MONO = "IBM Plex Sans", "Malgun Gothic", "IBM Plex Mono"

NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
XD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'

def esc(t): return html.escape(str(t), quote=False)

# ── runs / paragraphs ────────────────────────────────────────────────
def run(text, sz=1200, b=0, color=INK, mono=False, spc=0, caps=False, i=0):
    face = MONO if mono else SANS
    rpr = f'<a:rPr lang="ko-KR" sz="{sz}" b="{b}" i="{i}" dirty="0"'
    if spc: rpr += f' spc="{spc}"'
    if caps: rpr += ' cap="all"'
    rpr += (f'><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'<a:latin typeface="{face}"/><a:ea typeface="{EA}"/><a:cs typeface="{EA}"/></a:rPr>')
    return f'<a:r>{rpr}<a:t>{esc(text)}</a:t></a:r>'

def para(runs, align="l", line=130, before=0, bullet=None, marL=0, indent=0):
    ppr = f'<a:pPr algn="{align}"'
    if marL or indent: ppr += f' marL="{marL}" indent="{indent}"'
    ppr += '>'
    ppr += f'<a:lnSpc><a:spcPct val="{line*1000}"/></a:lnSpc>'
    if before: ppr += f'<a:spcBef><a:spcPts val="{before}"/></a:spcBef>'
    if bullet:
        ppr += (f'<a:buClr><a:srgbClr val="{bullet[1]}"/></a:buClr>'
                f'<a:buFont typeface="{SANS}"/><a:buChar char="{bullet[0]}"/>')
    else:
        ppr += '<a:buNone/>'
    ppr += '</a:pPr>'
    body = "".join(runs) if isinstance(runs, (list, tuple)) else runs
    return f'<a:p>{ppr}{body}</a:p>'

def bullet_p(text, sz=1200, color=INK, bcolor=ACC, before=500, **kw):
    return para([run(text, sz=sz, color=color, **kw)], before=before,
                bullet=("–", bcolor), marL=E(0.22), indent=E(-0.22))

# ── shapes ───────────────────────────────────────────────────────────
class Slide:
    def __init__(self):
        self.body, self.rels, self.n = [], [], 1
        self.imgs = []
    def _id(self):
        self.n += 1
        return self.n + 1

    def rect(self, x, y, w, h, fill=None, line=None, lw=9525, prst="rect"):
        sp = (f'<p:sp><p:nvSpPr><p:cNvPr id="{self._id()}" name="r{self.n}"/>'
              f'<p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>'
              f'<a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'
              f'<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>')
        sp += (f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else '<a:noFill/>')
        sp += (f'<a:ln w="{lw}"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>'
               if line else '<a:ln><a:noFill/></a:ln>')
        sp += '</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p></a:p></p:txBody></p:sp>'
        self.body.append(sp)

    def text(self, x, y, w, h, paras, anchor="t"):
        sp = (f'<p:sp><p:nvSpPr><p:cNvPr id="{self._id()}" name="t{self.n}"/>'
              f'<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>'
              f'<a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'
              f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
              f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}"/>'
              f'<a:lstStyle/>{"".join(paras)}</p:txBody></p:sp>')
        self.body.append(sp)

    def pic(self, path, x, y, w, h, name="도면"):
        rid = f"rId{100+len(self.imgs)}"
        self.imgs.append((rid, path))
        sp = (f'<p:pic><p:nvPicPr><p:cNvPr id="{self._id()}" name="{esc(name)}"/>'
              f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
              f'<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
              f'<p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm>'
              f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
              f'<a:ln w="6350"><a:solidFill><a:srgbClr val="{RULE}"/></a:solidFill></a:ln>'
              f'</p:spPr></p:pic>')
        self.body.append(sp)

    def table(self, x, y, colw, rows, rowh=0.34, hdr_h=0.30, fs=1000):
        gw = "".join(f'<a:gridCol w="{E(c)}"/>' for c in colw)
        trs = []
        for ri, row in enumerate(rows):
            h = hdr_h if ri == 0 else rowh
            tcs = []
            for ci, cell in enumerate(row):
                txt   = cell.get("t", "")
                sz    = cell.get("sz", 900 if ri == 0 else fs)
                bold  = cell.get("b", 1 if ri == 0 else 0)
                col   = cell.get("c", MUT if ri == 0 else INK)
                fill  = cell.get("f", SHEET if ri else "E9EDED")
                align = cell.get("a", "l")
                mono  = cell.get("m", ri == 0)
                spc   = 100 if ri == 0 else 0
                p = para([run(txt, sz=sz, b=bold, color=col, mono=mono, spc=spc)],
                         align=align, line=110)
                bot = RULE if ri == 0 else RSOFT
                top = ('<a:lnT w="12700"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:lnT>' % INK
                       ) if cell.get("top") else ""
                tcs.append(f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>{p}</a:txBody>'
                           f'<a:tcPr marL="{E(0.11)}" marR="{E(0.08)}" marT="{E(0.05)}" marB="{E(0.05)}" anchor="ctr">'
                           f'{top}<a:lnB w="6350"><a:solidFill><a:srgbClr val="{bot}"/></a:solidFill></a:lnB>'
                           f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill></a:tcPr></a:tc>')
            trs.append(f'<a:tr h="{E(h)}">{"".join(tcs)}</a:tr>')
        total_h = hdr_h + rowh * (len(rows) - 1)
        gf = (f'<p:graphicFrame><p:nvGraphicFramePr>'
              f'<p:cNvPr id="{self._id()}" name="tbl{self.n}"/>'
              f'<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/>'
              f'</p:nvGraphicFramePr>'
              f'<p:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(sum(colw))}" cy="{E(total_h)}"/></p:xfrm>'
              f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
              f'<a:tbl><a:tblPr firstRow="1"/><a:tblGrid>{gw}</a:tblGrid>{"".join(trs)}</a:tbl>'
              f'</a:graphicData></a:graphic></p:graphicFrame>')
        self.body.append(gf)

    def xml(self):
        tree = ('<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
                '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
                '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
                + "".join(self.body) + '</p:spTree>')
        return (XD + f'<p:sld {NS}><p:cSld>{tree}</p:cSld>'
                '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')

# ── 슬라이드 공통 골격 ────────────────────────────────────────────────
M = 0.667                                    # 좌우 여백
CW = 13.333 - 2 * M                          # 콘텐츠 폭

def head(s, no, title, sub=None):
    s.rect(0, 0, 13.333, 7.5, fill=PAPER)
    if no:
        s.text(M, 0.46, 1.0, 0.3, [para([run(no, sz=1100, b=1, color=ACC, mono=True, spc=150)])])
    s.text(M + (0.62 if no else 0), 0.40, CW - 0.7, 0.5,
           [para([run(title, sz=2000, b=1, color=INK)])])
    if sub:
        s.text(M + (0.62 if no else 0), 0.86, CW - 0.7, 0.3,
               [para([run(sub, sz=1050, color=MUT)])])
    s.rect(M, 1.26 if sub else 1.10, CW, 0.022, fill=INK)

def foot(s, idx):
    s.text(M, 6.92, 6.0, 0.3, [para([run("SCARA 3-DoF 캡처 장비 · CO₂ 아크 용접", sz=800,
                                          color=MUT, mono=True, spc=80)])])
    s.text(13.333 - M - 2.0, 6.92, 2.0, 0.3,
           [para([run(f"{idx} / 12", sz=800, color=MUT, mono=True, spc=80)])], )

def notebox(s, x, y, w, h, kicker, lines, accent=ACC, fill=SHEET, sz=1050):
    s.rect(x, y, w, h, fill=fill)
    s.rect(x, y, 0.035, h, fill=accent)
    ps = [para([run(kicker, sz=800, b=1, color=accent, mono=True, spc=140, caps=True)])]
    for i, ln in enumerate(lines):
        ps.append(para([run(ln, sz=sz, color=INK)], before=400 if i == 0 else 250))
    s.text(x + 0.26, y + 0.18, w - 0.45, h - 0.3, ps)

def imgslide(s, key, aspect, right=None, cap=None, box=(7.0, 4.55)):
    """도면 슬라이드: 이미지 좌측, 범례 우측"""
    bw, bh = box
    w = bw; h = w / aspect
    if h > bh: h = bh; w = h * aspect
    y = 1.55 + max(0.0, (bh - h) / 2)
    s.pic(os.path.join(PNG, key), M, y, w, h, name=key)
    if right:
        s.text(M + bw + 0.45, 1.62, 13.333 - M - (M + bw + 0.45), 4.6, right)
    if cap:
        s.text(M, 6.30, CW, 0.5, [para([run(cap, sz=900, color=MUT, line=125)])])

slides = []

# ══ 1 표제 ═══════════════════════════════════════════════════════════
s = Slide()
s.rect(0, 0, 13.333, 7.5, fill=DARK)
s.rect(0, 0, 0.10, 7.5, fill=ACC)
s.text(1.05, 1.30, 10.5, 0.4,
       [para([run("CO₂ 아크 용접 · 위빙 LfD · 시연 캡처 계측", sz=1000, b=1,
                  color=DACC, mono=True, spc=200, caps=True)])])
s.text(1.05, 1.90, 11.0, 1.2, [para([run("SCARA 3-DoF 캡처 장비", sz=4400, b=1, color=DINK)])])
s.text(1.05, 3.15, 8.6, 0.9,
       [para([run("아크 환경에서 용접사의 위빙 동작을 왜곡 없이 뜨기 위한 패시브 계측 링키지. "
                  "위치 3축은 인코더가, 자세 3축은 IMU가 측정합니다.", sz=1250, color=DMUT)], line=145)])
s.rect(1.05, 4.55, 11.2, 0.012, fill="2E393B")
specs = [("도달 반경", "R550 mm"), ("계측 축", "3 + IMU 3축"), ("TCP 환산 마찰", "< 0.15 N"),
         ("위빙 재현 오차", "0.03 mm"), ("구성비", "₩215만")]
for i, (k, v) in enumerate(specs):
    x = 1.05 + i * 2.24
    s.text(x, 4.85, 2.1, 0.28, [para([run(k, sz=800, color=DMUT, mono=True, spc=130, caps=True)])])
    s.text(x, 5.18, 2.1, 0.36, [para([run(v, sz=1350, b=1, color=DINK, mono=True)])])
    if i:
        s.rect(x - 0.22, 4.82, 0.008, 0.72, fill="2E393B")
s.text(1.05, 6.60, 11.0, 0.3,
       [para([run("myCobot 280 위빙 LfD 파이프라인 · 형식 B · SCARA 3-DoF 패시브 · 도면 A~D",
                  sz=850, color=DMUT, mono=True, spc=90)])])
slides.append(s)

# ══ 2 구조 요약 ══════════════════════════════════════════════════════
s = Slide()
head(s, None, "구조를 한 문장으로", None)
rows = [("수평 위치 X · Y", "연직 회전축 2개 (J1 · J2) + 순기구학", ACC),
        ("높이 Z", "컬럼을 타고 오르내리는 직동축 1개 · 리니어 스케일 5 µm", ACC),
        ("자세 3축", "인코더가 없는 3-DoF 볼조인트 + 토치에 붙인 IMU", HOT)]
for i, (k, v, c) in enumerate(rows):
    y = 1.55 + i * 1.02
    s.rect(M, y, CW, 0.85, fill=SHEET)
    s.rect(M, y, 0.035, 0.85, fill=c)
    s.text(M + 0.3, y + 0.19, 3.1, 0.4, [para([run(k, sz=1250, b=1, color=INK)])])
    s.text(M + 3.5, y + 0.21, CW - 3.9, 0.4, [para([run(v, sz=1150, color=MUT)])])
notebox(s, M, 4.80, CW, 1.35, "CO₂ 특유의 제약",
        ["와이어 컨듀잇 · 가스 호스 · 전류 케이블이 한 다발로 토치를 따라옵니다.",
         "그 케이블을 링크에 어떻게 얹느냐가 마찰 예산의 독립 항목이 됩니다."], accent=HOT, fill=HOTW)
foot(s, 2)
slides.append(s)

# ══ 3 01 최대 위험 ═══════════════════════════════════════════════════
s = Slide()
head(s, "01", "최대 위험: 계측 장치가 시연을 방해", "정확도보다 먼저 풀어야 할 문제")
s.rect(M, 1.60, 6.05, 1.45, fill=SHEET)
s.rect(M, 1.60, 0.035, 1.45, fill=HOT)
s.text(M + 0.28, 1.80, 5.6, 1.1,
       [para([run("위빙 관성력 = m_eff · A · (2πf)²", sz=1150, b=1, color=INK, mono=True)]),
        para([run("CO₂ 토치 1.2 kg + 케이블 유효 0.8 kg", sz=1000, color=MUT, mono=True)], before=350),
        para([run("A = 3 mm, f = 1.5 Hz  →  0.5 N", sz=1150, b=1, color=HOT, mono=True)], before=250)])
s.text(M, 3.35, 6.05, 2.4,
       [bullet_p("사람 손의 힘 분해능 ≈ 0.1~0.5 N — 마찰이 0.2 N만 되어도 용접사가 느낍니다", sz=1050, before=0),
        bullet_p("관절형 6축은 중력 보상 없이 마찰이 수 N → 위빙 파형이 뭉개집니다", sz=1050),
        bullet_p("진폭 3 mm는 박판 단락이행의 가장 좁은 위빙 — 마찰 대비 최악 조건", sz=1050),
        bullet_p("케이블 다발의 굽힘 반력이 조인트 마찰보다 커질 수 있습니다", sz=1050)])
notebox(s, 7.05, 1.60, 5.61, 1.45, "설계 목표",
        ["TCP 환산 마찰 < 0.15 N", "반영 관성 < 0.5 kg — 이 제약이 기구 형식을 결정합니다"])
notebox(s, 7.05, 3.25, 5.61, 2.05, "대안 — 가장 싼 해법",
        ["무아크 드라이런 캡처(가스·와이어 송급을 끊고 동작만 시연).",
         "단 CO₂ 단락이행은 초당 100회 넘는 단락·재점화의 소리와 미세 반력으로 "
         "아크 길이를 판단하는 작업이라, 그 피드백이 빠지면 동작이 달라집니다."],
        accent=HOT, fill=HOTW, sz=1000)
foot(s, 3)
slides.append(s)

# ══ 4 02 형식 비교 ═══════════════════════════════════════════════════
s = Slide()
head(s, "02", "기구 형식 — SCARA형 3-DoF 권장", "회전축을 연직으로 세워 중력을 조인트 마찰에서 분리")
rows = [
    [{"t": "안"}, {"t": "구성"}, {"t": "마찰"}, {"t": "비용", "a": "r"}, {"t": "판정"}],
    [{"t": "A. 관절형 6축 (FARO 클론)"}, {"t": "6 인코더 + 카운터웨이트"},
     {"t": "수 N (중력이 조인트에 실림)"}, {"t": "₩500만~", "a": "r", "m": True},
     {"t": "✗ 시연 왜곡", "c": HOT, "b": 1}],
    [{"t": "B. SCARA형 3-DoF", "b": 1, "f": ACCW}, {"t": "수직축 회전 ×2 + 수직 직동 ×1", "f": ACCW},
     {"t": "0.1~0.2 N", "f": ACCW, "b": 1}, {"t": "₩70~200만", "a": "r", "m": True, "f": ACCW},
     {"t": "★ 채택", "c": ACC, "b": 1, "f": ACCW}],
    [{"t": "C. 드로우와이어 4개 다변측량"}, {"t": "와이어 인코더 ×4"},
     {"t": "와이어 장력 5~15 N ×4"}, {"t": "₩60~100만", "a": "r", "m": True},
     {"t": "✗ 손에 힘", "c": HOT, "b": 1}],
]
s.table(M, 1.60, [3.20, 3.00, 2.90, 1.50, 1.40], rows, rowh=0.46, hdr_h=0.32)
notebox(s, M, 4.15, CW, 1.5, "B를 고르는 결정적 이유",
        ["회전축이 수직이라 중력이 조인트 마찰에 전혀 실리지 않습니다.",
         "수직(Z) 축만 카운터웨이트로 잡아주면 되고, 위빙은 주로 수평면 운동이라 Z축 마찰의 영향이 작습니다."])
foot(s, 4)
slides.append(s)

# ══ 5 도면 C ═════════════════════════════════════════════════════════
s = Slide()
head(s, "도면 C", "비교 — 중력 하중 경로와 파형 손실", "관절형 6축  τ = m·g·L   vs   SCARA  τ_g = 0")
im = Image.open(os.path.join(PNG, "C_비교도.png"))
w = 9.30; h = w * im.size[1] / im.size[0]
s.pic(os.path.join(PNG, "C_비교도.png"), (13.333 - w) / 2, 1.52, w, h, name="도면 C 비교도")
s.text(M, 1.52 + h + 0.20, CW, 0.6,
       [para([run("형식을 가르는 것은 인코더 등급이 아니라 중력이 어디로 흐르느냐입니다. "
                  "점선은 용접사의 실제 손 동작, 실선은 리그가 기록한 파형 — 관절형에서는 중력 토크가 마찰로 나타나 "
                  "정작 측정하려던 0.5 N짜리 위빙 동작을 눌러버립니다.",
                  sz=950, color=MUT)], line=130)])
foot(s, 5)
slides.append(s)

# ══ 6 도면 A ═════════════════════════════════════════════════════════
s = Slide()
head(s, "도면 A", "평면도 · XY", "수평 2축 배치 · L1 300 / L2 250 · R550 · 심 길이 300 mm")
im = Image.open(os.path.join(PNG, "A_평면도.png"))
imgslide(s, "A_평면도.png", im.size[0] / im.size[1],
         right=[para([run("수평면 위치는 두 회전만으로 결정", sz=1250, b=1, color=INK)]),
                bullet_p("J1 · J2 축이 모두 지면에 수직(⊗) — 링크 자중이 회전 방향에 전혀 실리지 않습니다",
                         sz=1000, before=700),
                bullet_p("팔은 모재 위를 지나가고, TCP 뒤쪽 지그재그가 기록 대상인 위빙 궤적", sz=1000),
                bullet_p("실제 진폭 ±3 mm는 도면 축척에서 2 px — 확대해 그렸습니다", sz=1000),
                bullet_p("도달 반경 550 mm, 심 길이 300 mm 시연에 충분", sz=1000)],
         box=(6.9, 4.6))
foot(s, 6)
slides.append(s)

# ══ 7 도면 B ═════════════════════════════════════════════════════════
s = Slide()
head(s, "도면 B", "정면도 · XZ", "중력 하중 경로 — 중력 → 컬럼 → 베이스 · Z 이동 300 mm")
im = Image.open(os.path.join(PNG, "B_정면도.png"))
leg = [para([run("구성 요소", sz=1100, b=1, color=INK, mono=True, spc=120, caps=True)])]
for i, t in enumerate(["컬럼 — 모든 자중을 베이스로 흘려보내는 강성 기둥",
                       "Z 직동축 + 리니어 스케일 5 µm",
                       "가스 스프링 — Z축 중력 보상 (Z만 보상하면 끝)",
                       "J1 · J2 로터리 인코더 — 연직축, 위치 X · Y 담당",
                       "3-DoF 볼조인트 — 계측하지 않음, 마찰 ≈ 0",
                       "절연 블록 — 용접전류 차단 (도면 D 참조)",
                       "IMU  ICM-42688-P · 1 kHz SPI — 자세 3축 담당"]):
    leg.append(para([run(f"{i+1}   ", sz=950, b=1, color=ACC, mono=True), run(t, sz=950, color=MUT)],
                    before=420, line=120))
imgslide(s, "B_정면도.png", im.size[0] / im.size[1], right=leg, box=(6.5, 4.6))
s.text(M, 6.30, CW, 0.4,
       [para([run("두 회전축이 g와 나란하므로 J1 · J2에 걸리는 중력 토크는 0 — 보상이 필요한 축은 Z 하나뿐입니다. "
                  "아크와 최근접 링크 하단 사이는 ≥ 300 mm, 케이블 다발은 L1 · L2 상면에 클램핑.",
                  sz=900, color=MUT)], line=125)])
foot(s, 7)
slides.append(s)

# ══ 8 03 자유도 분담 ═════════════════════════════════════════════════
s = Slide()
head(s, "03", "자유도 6개를 누가 맡는가", "손목 3축을 계측에서 빼는 것이 이 설계의 경제성 전부")
rows = [
    [{"t": "자유도"}, {"t": "계측 수단"}, {"t": "절대 정확도", "a": "r"},
     {"t": "위빙 대역 정확도", "a": "r"}, {"t": "TCP 마찰 기여", "a": "r"}],
    [{"t": "기계식  X · Y", "b": 1}, {"t": "J1 · J2 로터리 인코더 + 순기구학"},
     {"t": "0.3 mm", "a": "r", "m": True}, {"t": "0.03 mm", "a": "r", "m": True},
     {"t": "0.06 N", "a": "r", "m": True}],
    [{"t": "기계식  Z", "b": 1}, {"t": "직동축 리니어 스케일"},
     {"t": "5 µm", "a": "r", "m": True}, {"t": "5 µm", "a": "r", "m": True},
     {"t": "0.5 ~ 2 N", "a": "r", "m": True}],
    [{"t": "IMU  Roll · Pitch", "b": 1, "c": HOT}, {"t": "가속도계 중력 기준 + 자이로"},
     {"t": "0.2 ~ 0.5°", "a": "r", "m": True}, {"t": "0.02°", "a": "r", "m": True},
     {"t": "0", "a": "r", "m": True}],
    [{"t": "IMU  Yaw", "b": 1, "c": HOT}, {"t": "자이로 적분 + 링크 기구학 구속"},
     {"t": "1 ~ 2°", "a": "r", "m": True}, {"t": "0.02°", "a": "r", "m": True},
     {"t": "0", "a": "r", "m": True}],
]
s.table(M, 1.60, [2.40, 4.20, 1.70, 2.00, 1.70], rows, rowh=0.42, hdr_h=0.32)
notebox(s, M, 4.35, CW, 1.5, "Z축 마찰만 큰 이유",
        ["리니어 가이드 특성 때문인데, 위빙은 심에 수직인 수평 진동이라 Z축을 거의 쓰지 않아 실제 영향은 작습니다.",
         "수직 상진·하진이나 상향 자세에서는 이 값이 지배적 — 그때는 카운터웨이트 + 저마찰 볼부시를 검토합니다."])
foot(s, 8)
slides.append(s)

# ══ 9 04 오차 예산 ═══════════════════════════════════════════════════
s = Slide()
head(s, "04", "오차 예산", "reach 550 mm 기준 · TCP 오차 ≈ Σ (관절 각오차 × 그 관절에서 TCP까지 거리)")
rows = [[{"t": "항목"}, {"t": "절대 정확도 기여", "a": "r"}, {"t": "위빙 대역(0.5~10 Hz) 기여", "a": "r"}]]
for a, b, c in [("J1 인코더 (광학 20000 CPR, ±30″)", "0.077 mm", "0.02 mm"),
                ("J2 인코더 (동일)", "0.035 mm", "0.01 mm"),
                ("Z 리니어 스케일 (5 µm)", "0.005 mm", "~0"),
                ("예압 베어링 유격 (<5 µm)", "0.01 mm", "0.01 mm"),
                ("탄소섬유 링크 동적 처짐 (0.5 N 하중)", "—", "0.006 mm"),
                ("기구학 캘리브레이션 잔차", "0.2~0.3 mm", "~0 (저주파 계통오차)"),
                ("열팽창 (CF 링크, ΔT 10°C)", "0.01 mm", "~0")]:
    rows.append([{"t": a}, {"t": b, "a": "r", "m": True}, {"t": c, "a": "r", "m": True}])
rows.append([{"t": "합계 (RSS)", "b": 1, "f": "E9EDED", "top": 1},
             {"t": "≈ 0.3 mm", "a": "r", "m": True, "b": 1, "f": "E9EDED", "top": 1},
             {"t": "≈ 0.03 mm", "a": "r", "m": True, "b": 1, "c": ACC, "f": "E9EDED", "top": 1}])
s.table(M, 1.60, [5.85, 3.05, 3.10], rows, rowh=0.365, hdr_h=0.30)
notebox(s, M, 5.20, CW, 1.32, "핵심",
        ["위빙 진폭 3 mm 대비 재현 오차 1% 수준. 절대 0.3 mm는 LfD에 과분합니다 —",
         "DMP는 궤적 형상을 학습하고, 절대 좌표계는 재생 시 모재 기준으로 재정합되니까요."])
foot(s, 9)
slides.append(s)

# ══ 10 05 환경 대응 ══════════════════════════════════════════════════
s = Slide()
head(s, "05", "용접 환경 대응 — 전기 절연이 1순위", "정확도가 아니라 안전·화재 항목")
notebox(s, M, 1.60, CW, 1.55, "⚠ 절연",
        ["토치 마운트에 세라믹/G10 절연 블록 필수. 용접 전류 80~350 A가 팔 베어링을 타고 흐르면 "
         "볼-레이스 간 아크로 베어링이 즉시 파괴되고 인코더가 죽습니다.",
         "CO₂ 단락이행은 초당 100회 이상 전류가 급변하므로 전기침식이 그만큼 빨라집니다. "
         "접지 클램프는 반드시 모재에, 아크 지점 가까이."],
        accent=HOT, fill=HOTW, sz=1000)
cards = [("스패터", HOT, ["CO₂의 지배적 환경 요인 — 막는 게 아니라 희생시키고 교체",
                          "조인트 부트 + 교체형 커버, 스케일 창에 스패터 시트",
                          "절연 블록 표면은 시연 전 점검 (브리지 위험)"]),
         ("흄", HOT, ["베어링·인코더 하우징 실링",
                      "국소 배기를 리그 반대편에 배치",
                      "흄이 계측부를 지나 빠지지 않게"]),
         ("토치 케이블", ACC, ["자유 구간 ≤ 200 mm, L1 · L2 상면 클램핑",
                               "스프링 밸런서로 케이블 하중 분리",
                               "클램핑 위치는 매 시연 동일하게"]),
         ("열", ACC, ["아크에서 ≥ 300 mm 이격",
                      "링크는 카본파이버 (≈ 0 ppm/°C)",
                      "캘리브레이션은 작업 온도에서"])]
cw = (CW - 3 * 0.22) / 4
for i, (t, c, lines) in enumerate(cards):
    x = M + i * (cw + 0.22)
    s.rect(x, 3.40, cw, 2.55, fill=SHEET)
    s.rect(x, 3.40, cw, 0.035, fill=c)
    ps = [para([run(t, sz=1150, b=1, color=INK)])]
    for j, ln in enumerate(lines):
        ps.append(para([run(ln, sz=900, color=MUT)], before=340, line=125))
    s.text(x + 0.22, 3.62, cw - 0.42, 2.2, ps)
foot(s, 10)
slides.append(s)

# ══ 11 도면 D ════════════════════════════════════════════════════════
s = Slide()
head(s, "도면 D", "말단 상세 · 볼조인트 ~ 토치", "L2 링크 ↔ 토치 전류 경로 차단 · 80~350 A")
im = Image.open(os.path.join(PNG, "D_말단상세.png"))
leg = [para([run("말단 구성", sz=1100, b=1, color=INK, mono=True, spc=120, caps=True)])]
for i, t in enumerate(["L2 링크 — 카본파이버 (열팽창 ≈ 0 ppm/°C)",
                       "3-DoF 볼조인트 — 인코더 0개, 토치 각도를 자유롭게",
                       "G10 / 세라믹 절연 블록 — 전류가 베어링을 타지 못하게",
                       "IMU — roll · pitch · yaw 담당, 볼조인트 3축을 대신함",
                       "토치 + 노즐 — 실물과 같은 질량·케이블로",
                       "접지 클램프 — 반드시 모재에, 아크 가까이"]):
    leg.append(para([run(f"{i+1}   ", sz=950, b=1, color=ACC, mono=True), run(t, sz=950, color=MUT)],
                    before=460, line=120))
imgslide(s, "D_말단상세.png", im.size[0] / im.size[1], right=leg, box=(6.7, 4.5))
s.text(M, 6.25, CW, 0.5,
       [para([run("이 도면의 핵심은 ✕ 표시 하나입니다. 절연 블록이 없으면 용접전류가 볼조인트·베어링·인코더를 타고 흘러 "
                  "베어링 레이스를 아크 침식으로 파괴합니다. CO₂에서는 도전성 스패터가 블록 표면에 브리지를 만들 수 있어 "
                  "매 시연 전 점검 대상입니다.", sz=900, color=MUT)], line=128)])
foot(s, 11)
slides.append(s)

# ══ 12 06 BOM ════════════════════════════════════════════════════════
s = Slide()
head(s, "06", "BOM", "구성 합계 ₩215만")
rows = [[{"t": "항목"}, {"t": "사양"}, {"t": "비용", "a": "r"}]]
for a, b, c in [("회전 인코더 ×2", "광학 인크리멘탈 20000 CPR", "₩40만"),
                ("Z축 스케일", "자성 리니어 스케일 (RLS LM10)", "₩20만"),
                ("예압 앵귤러컨택트 베어링 세트", "J1 · J2 각 1쌍, 배면조합", "₩25만"),
                ("CF 튜브 + 가공 어댑터", "L1 300 / L2 250", "₩40만"),
                ("볼조인트 손목 + 토치 클램프", "케이블 릴리프 포함", "₩20만"),
                ("IMU", "ICM-42688-P + Teensy 4.0", "₩10만"),
                ("베이스 컬럼 + 카운터웨이트", "가스 스프링 포함", "₩30만"),
                ("절연 + 스패터 보호·케이블", "G10 블록, 부트, 희생 커버", "₩30만")]:
    rows.append([{"t": a}, {"t": b}, {"t": c, "a": "r", "m": True}])
rows.append([{"t": "합계", "b": 1, "f": "E9EDED", "top": 1}, {"t": "", "f": "E9EDED", "top": 1},
             {"t": "₩215만", "a": "r", "m": True, "b": 1, "c": ACC, "f": "E9EDED", "top": 1}])
s.table(M, 1.60, [4.65, 5.35, 2.00], rows, rowh=0.40, hdr_h=0.30)
foot(s, 12)
slides.append(s)

# ── 패키징 ───────────────────────────────────────────────────────────
THEME_COLORS = [("dk1", INK), ("lt1", WHITE), ("dk2", MUT), ("lt2", PAPER),
                ("accent1", ACC), ("accent2", HOT), ("accent3", "57BFD6"),
                ("accent4", RULE), ("accent5", RSOFT), ("accent6", SHEET),
                ("hlink", ACC), ("folHlink", MUT)]
def theme():
    cs = ""
    for n, v in THEME_COLORS:
        if n in ("dk1", "lt1", "dk2", "lt2"):
            cs += f'<a:{n}><a:srgbClr val="{v}"/></a:{n}>'
        else:
            cs += f'<a:{n}><a:srgbClr val="{v}"/></a:{n}>'
    fill = ('<a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
            '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
            '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>')
    ln = ('<a:lnStyleLst>'
          '<a:ln w="6350" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/></a:ln>'
          '<a:ln w="12700" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/></a:ln>'
          '<a:ln w="19050" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/></a:ln>'
          '</a:lnStyleLst>')
    eff = ('<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle>'
           '<a:effectStyle><a:effectLst/></a:effectStyle>'
           '<a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>')
    bg = ('<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
          '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
          '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>')
    fontfam = lambda: (f'<a:latin typeface="{SANS}"/><a:ea typeface="{EA}"/><a:cs typeface="{EA}"/>')
    return (XD + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="SCARA">'
            f'<a:themeElements><a:clrScheme name="SCARA">{cs}</a:clrScheme>'
            f'<a:fontScheme name="SCARA"><a:majorFont>{fontfam()}</a:majorFont>'
            f'<a:minorFont>{fontfam()}</a:minorFont></a:fontScheme>'
            f'<a:fmtScheme name="SCARA">{fill}{ln}{eff}{bg}</a:fmtScheme></a:themeElements>'
            '</a:theme>')

EMPTY_TREE = ('<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
              '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
              '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree>')

master = (XD + f'<p:sldMaster {NS}><p:cSld><p:bg><p:bgPr>'
          f'<a:solidFill><a:srgbClr val="{PAPER}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
          f'{EMPTY_TREE}</p:cSld>'
          '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
          'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" '
          'folHlink="folHlink"/>'
          '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>')

layout = (XD + f'<p:sldLayout {NS} type="blank" preserve="1"><p:cSld name="빈 화면">{EMPTY_TREE}</p:cSld>'
          '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>')

n = len(slides)
pres = (XD + f'<p:presentation {NS} saveSubsetFonts="1">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        '<p:sldIdLst>' + "".join(f'<p:sldId id="{256+i}" r:id="rId{2+i}"/>' for i in range(n)) +
        '</p:sldIdLst>'
        f'<p:sldSz cx="{SW}" cy="{SH}"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>')

R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
pres_rels = [f'<Relationship Id="rId1" Type="{R}/slideMaster" Target="slideMasters/slideMaster1.xml"/>']
for i in range(n):
    pres_rels.append(f'<Relationship Id="rId{2+i}" Type="{R}/slide" Target="slides/slide{i+1}.xml"/>')
pres_rels.append(f'<Relationship Id="rId{2+n}" Type="{R}/theme" Target="theme/theme1.xml"/>')
pres_rels.append(f'<Relationship Id="rId{3+n}" Type="{R}/tableStyles" Target="tableStyles.xml"/>')

def rels(items):
    return (XD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(items) + '</Relationships>')

z = zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED)

# [Content_Types].xml 은 OPC 규약상 첫 파트로 둔다 (PowerPoint가 이 순서를 기대)
ct = [XD, '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
      '<Default Extension="xml" ContentType="application/xml"/>',
      '<Default Extension="png" ContentType="image/png"/>',
      '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
      '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
      '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
      '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
      '<Override PartName="/ppt/tableStyles.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml"/>']
for i in range(n):
    ct.append(f'<Override PartName="/ppt/slides/slide{i+1}.xml" '
              'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>')
ct.append('</Types>')
z.writestr("[Content_Types].xml", "".join(ct))

z.writestr("_rels/.rels", rels([
    f'<Relationship Id="rId1" Type="{R}/officeDocument" Target="ppt/presentation.xml"/>']))
z.writestr("ppt/presentation.xml", pres)
z.writestr("ppt/_rels/presentation.xml.rels", rels(pres_rels))
z.writestr("ppt/theme/theme1.xml", theme())
z.writestr("ppt/tableStyles.xml", XD +
           '<a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
           'def="{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"/>')
z.writestr("ppt/slideMasters/slideMaster1.xml", master)
z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", rels([
    f'<Relationship Id="rId1" Type="{R}/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>',
    f'<Relationship Id="rId2" Type="{R}/theme" Target="../theme/theme1.xml"/>']))
z.writestr("ppt/slideLayouts/slideLayout1.xml", layout)
z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", rels([
    f'<Relationship Id="rId1" Type="{R}/slideMaster" Target="../slideMasters/slideMaster1.xml"/>']))

# 미디어 파트명은 반드시 ASCII — 한글 파트명은 PowerPoint가 참조를 해석하지 못한다
media = {}
for i, s_ in enumerate(slides):
    idx = i + 1
    z.writestr(f"ppt/slides/slide{idx}.xml", s_.xml())
    rl = [f'<Relationship Id="rId1" Type="{R}/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>']
    for rid, path in s_.imgs:
        if path not in media:
            media[path] = f"image{len(media) + 1}.png"
            z.write(path, f"ppt/media/{media[path]}")
        rl.append(f'<Relationship Id="{rid}" Type="{R}/image" Target="../media/{media[path]}"/>')
    z.writestr(f"ppt/slides/_rels/slide{idx}.xml.rels", rels(rl))

z.close()
assert all(c.isascii() for c in "".join(zipfile.ZipFile(OUT).namelist())), "비ASCII 파트명 잔존"
print("wrote", OUT, os.path.getsize(OUT), "bytes,", n, "slides,", len(media), "images")
