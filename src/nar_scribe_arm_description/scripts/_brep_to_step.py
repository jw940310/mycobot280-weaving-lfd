#!/usr/bin/env python
"""FreeCAD 안에서 도는 3단계. 구워 둔 .brep → 이름·색 → STEP.

**오프스크린 GUI 로 돌린다.** 색은 ImportGui 로만 실리고 그건 GUI 가 떠 있어야
붙기 때문이다 (콘솔에선 ViewObject 자체가 없다). 여기서는 CSG 를 건드리지
않으므로 GUI 라도 빠르다 — 2단계를 GUI 로 돌렸다가 G3 에서 멎었던 게 그 이유다.
GUI 가 없으면 색 없이 그냥 내보낸다. 호출은 build_step.py 가 한다.
"""
import json
import os
import sys
import time

import FreeCAD
import Part

GUI = bool(FreeCAD.GuiUp)
if GUI:
    import ImportGui as EXP
else:
    import Import as EXP

CFG = os.environ.get("CSG_CFG") or sys.argv[-1]
cfg = json.load(open(CFG))
OUT = cfg["outdir"]
BREP = os.path.join(OUT, "brep")
LBL = cfg.get("types_lbl", {})


def paint(o, rgb):
    if rgb and getattr(o, "ViewObject", None):
        o.ViewObject.ShapeColor = (float(rgb[0]), float(rgb[1]), float(rgb[2]))


t0 = time.time()
shapes = {}
for key in cfg["types"]:
    p = os.path.join(BREP, key + ".brep")
    if not os.path.exists(p):
        continue
    s = Part.Shape()
    s.importBrep(p)
    shapes[key] = s
print(f"형상 {len(shapes)} 종 읽음 · 색 {'실린다' if GUI else '없다 (콘솔)'}")

# ── 부품 종류별 STEP (부품 원점) ─────────────────────────────────
pdir = os.path.join(OUT, "parts")
for key, s in shapes.items():
    d = os.path.join(pdir, key[0])
    if not os.path.isdir(d):
        os.makedirs(d)
    doc = FreeCAD.newDocument("p")
    o = doc.addObject("Part::Feature", "part")
    lab, rgb = LBL.get(key, (key, None))
    o.Shape, o.Label = s, lab
    paint(o, rgb)
    doc.recompute()
    EXP.export([o], os.path.join(d, key + ".step"))
    FreeCAD.closeDocument("p")

# ── 조립 STEP (배치 하나 = 이름 붙은 제품) ───────────────────────
doc = FreeCAD.newDocument("asm")
objs, placed = [], 0
for it in cfg["inst"]:
    s = shapes.get(it["key"])
    if s is None:
        continue
    R, t = it["R"], it["t"]
    m = FreeCAD.Matrix(R[0][0], R[0][1], R[0][2], t[0],
                       R[1][0], R[1][1], R[1][2], t[1],
                       R[2][0], R[2][1], R[2][2], t[2],
                       0.0, 0.0, 0.0, 1.0)
    o = doc.addObject("Part::Feature", "i%03d" % placed)
    o.Shape = s
    o.Placement = FreeCAD.Placement(m)
    o.Label = it.get("label") or it["name"]
    paint(o, it.get("rgb"))
    objs.append(o)
    placed += 1
doc.recompute()
asm = os.path.join(OUT, "nar_scribe_arm.step")
EXP.export(objs, asm)
bb = objs[0].Shape.BoundBox
for o in objs[1:]:
    bb.add(o.Shape.BoundBox)

# 한글 이름판. 본 파일이 ASCII 인 것은 인벤터가 STEP 의 유니코드 이스케이프를
# 버리기 때문이다 (부품이 [o]:1, [o]:2 로 떨어진다). 이 파일은 UTF-8 바이트를
# 그대로 흘려 쓴 것이라, 그렇게 읽는 CAD 라면 한글이 그대로 보인다.
ko = [it for it in cfg["inst"] if it["key"] in shapes]
if any(it.get("label_ko") for it in ko):
    for o, it in zip(objs, ko):
        o.Label = it.get("label_ko") or o.Label
    doc.recompute()
    EXP.export(objs, os.path.join(OUT, "nar_scribe_arm_ko.step"))
    print("  한글 이름판도 씀 → nar_scribe_arm_ko.step")
FreeCAD.closeDocument("asm")

rp = os.path.join(OUT, "report.json")
rept = json.load(open(rp))
rept.update(placed=placed, colors=GUI,
            bbox=[bb.XLength, bb.YLength, bb.ZLength],
            export_seconds=round(time.time() - t0, 1))
open(rp, "w").write(json.dumps(rept, indent=1))
print(f"3단계 · 배치 {placed} 점 · {time.time() - t0:.0f} 초 → {asm}")
print(f"  경계상자 {bb.XLength:.0f} × {bb.YLength:.0f} × {bb.ZLength:.0f} mm")
sys.stdout.flush()
if GUI:                # GUI 는 스크립트가 끝나도 이벤트 루프로 들어가 안 죽는다
    os._exit(0)
