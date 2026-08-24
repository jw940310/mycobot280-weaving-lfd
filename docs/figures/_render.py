#!/usr/bin/env python3
"""_bodies.json 의 도면 본문을 독립 SVG + PNG 로 래스터화한다.

문서(capture_rig_design.html)는 페이지 CSS가 클래스를 주지만, 독립 파일은
스스로 스타일을 가져야 하므로 여기서 리터럴 색으로 <style>을 심는다.
"""
import json, os, sys, gi
gi.require_version("Rsvg", "2.0")
from gi.repository import Rsvg
import cairo
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else "_bodies.json"
B = json.load(open(os.path.join(HERE, SRC), encoding="utf-8"))

INK, MUT, RULE = "#141A1B", "#5C6A6C", "#C2CDCE"
ACC, ACCS, HOT, HOTS = "#0C6C84", "#DCECF0", "#BC4E16", "#F7E4D8"
HATCH, PANEL = "#B4C0C1", "#FFFFFF"
SANS = '"Noto Sans CJK KR","Noto Sans",sans-serif'
MONO = '"DejaVu Sans Mono","Noto Sans CJK KR",monospace'

STYLE = f"""
.ln{{fill:none;stroke:{INK};stroke-width:1.5}} .ln-b{{fill:none;stroke:{INK};stroke-width:2.4}}
.ln-t{{fill:none;stroke:{RULE};stroke-width:1}} .ln-c{{fill:none;stroke:{MUT};stroke-width:1;stroke-dasharray:15 4 3 4}}
.ln-h{{fill:none;stroke:{MUT};stroke-width:1.2;stroke-dasharray:8 5}} .ln-d{{fill:none;stroke:{MUT};stroke-width:1}}
.acc{{fill:none;stroke:{ACC};stroke-width:2.4}} .acc-t{{fill:none;stroke:{ACC};stroke-width:1.4}}
.hot{{fill:none;stroke:{HOT};stroke-width:2.4}} .hot-t{{fill:none;stroke:{HOT};stroke-width:1.4}}
.hot-x{{fill:none;stroke:{HOT};stroke-width:3.4;stroke-linecap:round}}
.bar-o{{fill:none;stroke:{INK};stroke-width:20;stroke-linecap:round}}
.bar-i{{fill:none;stroke:{PANEL};stroke-width:16;stroke-linecap:round}}
.m-b{{fill:{PANEL};stroke:{PANEL};stroke-width:.6}}
.tb-o{{fill:none;stroke:{INK};stroke-linecap:round;stroke-linejoin:round}}
.tb-i{{fill:none;stroke:{PANEL};stroke-linecap:round;stroke-linejoin:round}}
.fp{{fill:{PANEL}}} .fa{{fill:{ACCS}}} .fh{{fill:{HOTS}}} .fn{{fill:none}}
.fm{{fill:{MUT}}} .fi{{fill:{INK}}} .fhot{{fill:{HOT}}} .facc{{fill:{ACC}}}
text{{font-family:{SANS}}}
text.t{{fill:{INK};font-size:13px;font-weight:500}} text.tb{{fill:{INK};font-size:14.5px;font-weight:600}}
text.tm{{fill:{MUT};font-family:{MONO};font-size:11.5px}} text.tn{{fill:{INK};font-family:{MONO};font-size:12px;font-weight:500}}
text.ta{{fill:{ACC};font-size:13px;font-weight:600}} text.th{{fill:{HOT};font-size:13px;font-weight:600}}
"""

DEFS = f"""<defs>
<marker id="ai" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0.5,1 L10,5 L0.5,9 Z" fill="{INK}"/></marker>
<marker id="am" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0.5,1 L10,5 L0.5,9 Z" fill="{MUT}"/></marker>
<marker id="aa" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0.5,1 L10,5 L0.5,9 Z" fill="{ACC}"/></marker>
<marker id="ah" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0.5,1 L10,5 L0.5,9 Z" fill="{HOT}"/></marker>
<pattern id="hx" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="7" stroke="{HATCH}" stroke-width="1.1"/></pattern>
<pattern id="hxh" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><line x1="0" y1="0" x2="0" y2="6" stroke="{HOT}" stroke-width="1.1"/></pattern>
</defs>"""

PAD, TARGET_W = 18, 2000
for name, d in B.items():
    x0, y0, w, h = [float(v) for v in d["vb"].split()]
    W, H = w + 2 * PAD, h + 2 * PAD
    pw = TARGET_W
    ph = int(round(H * TARGET_W / W))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{pw}" height="{ph}" '
           f'viewBox="{x0-PAD} {y0-PAD} {W} {H}"><style>{STYLE}</style>{DEFS}'
           f'<rect x="{x0-PAD}" y="{y0-PAD}" width="{W}" height="{H}" fill="{PANEL}"/>'
           f'<rect x="{x0-PAD+4}" y="{y0-PAD+4}" width="{W-8}" height="{H-8}" fill="none" '
           f'stroke="{RULE}" stroke-width="1"/>{d["body"]}</svg>')
    open(os.path.join(HERE, name + ".svg"), "w", encoding="utf-8").write(svg)
    hnd = Rsvg.Handle.new_from_data(svg.encode())
    hnd.set_dpi(96)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, pw, ph)
    cr = cairo.Context(surf)
    cr.set_source_rgb(1, 1, 1)
    cr.paint()
    r = Rsvg.Rectangle()
    r.x = r.y = 0
    r.width, r.height = pw, ph
    hnd.render_document(cr, r)
    tmp = os.path.join(HERE, "_t.png")
    surf.write_to_png(tmp)
    Image.open(tmp).convert("RGB").save(os.path.join(HERE, name + ".png"), optimize=True)
    print(f"{name:18s} {pw}x{ph}")
os.remove(os.path.join(HERE, "_t.png"))
