#!/usr/bin/env python
"""FreeCAD 안에서 도는 2단계. CSG 트리 → OCC 솔리드 → .brep.

**콘솔 모드로 돌린다.** 오프스크린 GUI 로 importCSG 를 돌리면 G3 에서 멎는다
(콘솔로는 83 종이 58 초다). 그래서 여기서는 형상만 만들어 brep/ 에 굽고,
이름·색을 붙여 STEP 으로 내보내는 일은 _brep_to_step.py 가 GUI 로 맡는다.
호출은 build_step.py 가 한다 — 직접 부를 일은 없다.
"""
import json
import os
import sys
import time

import FreeCAD
import Part

# FreeCADCmd 는 남는 인자를 "열 파일"로 보고 FEM 임포터까지 들이댄다.
# 그래서 설정은 환경변수로 넘긴다.
CFG = os.environ.get("CSG_CFG") or sys.argv[-1]
cfg = json.load(open(CFG))
OUT = cfg["outdir"]
GNAME = {g[0]: g[1] for g in cfg["groups"]}

# OpenSCAD 워크벤치는 Mod 아래에 있다. 콘솔 모드에선 경로가 안 잡힐 때가 있다.
try:
    import importCSG
except ImportError:
    sys.path.append(os.path.join(FreeCAD.getHomePath(), "Mod", "OpenSCAD"))
    import importCSG

# hull() 은 OCC 에 없는 연산이라 이 워크벤치가 OpenSCAD 실행파일에 위임한다
# (CGALFeature). GUI 라면 InitGui 가 경로를 찾아 주지만 콘솔에선 아무도 안
# 채워서 hull 이 NULL 형상으로 죽는다 — 여기서 직접 일러 준다.
pg = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Mod/OpenSCAD")
if not pg.GetString("openscadexecutable"):
    for c in ("/usr/bin/openscad", "/usr/local/bin/openscad"):
        if os.access(c, os.X_OK):
            pg.SetString("openscadexecutable", c)
            break
print("openscad:", pg.GetString("openscadexecutable") or "**없음 — hull 이 죽는다**")


def load_shape(key, rel):
    """CSG 하나를 열어 최상위 형상을 꺼낸다. 문서는 바로 닫는다 (메모리)."""
    path = os.path.join(OUT, rel)
    doc = importCSG.open(path)
    if doc is None:
        doc = FreeCAD.ActiveDocument
    doc.recompute()
    # 임포트 중 찍히는 "Recompute failed : hull00N" 은 파싱 도중의 초기 시도라
    # 무시해도 된다 — 문서가 다 서면 hull 형상은 채워져 있다. 여기서 touch 해서
    # 한 번 더 돌리면 importCSG 가 구워 둔 변환이 어긋나 부피가 틀어진다.
    # (S1 에서 754,973 → 795,503 으로 5 % 부풀었다.) 그래서 다시 안 돌린다.
    # 최상위(아무도 안 쓰는) 중 **솔리드를 가진 것만** 고른다. circle·polygon
    # 같은 2D 헬퍼가 최상위로 남아 있어서, 그냥 담으면 형상이 망가진다.
    tops = [o for o in doc.Objects
            if getattr(o, "Shape", None) is not None and not o.InList
            and not o.Shape.isNull()]
    roots = [o for o in tops if o.Shape.Solids] or tops
    if not roots:
        raise RuntimeError("최상위 형상이 없다")
    shp = roots[0].Shape.copy()
    for o in roots[1:]:                   # OpenSCAD 최상위는 암묵적 union 이다
        shp = shp.fuse(o.Shape)
    name = doc.Name
    if len(shp.Solids) > 1:
        # 소켓(S1·S2·S3)은 덩어리가 2~3 개로 나온다. 떨어져서가 아니라 면끼리
        # **정확히 맞닿은** 채로 union 이 안 합쳐진 것이다 (S3 는 z=6, S1 은
        # z=74 에서 만난다). 겹치질 않으니 CGAL 도 OCC 도 안 합친다 — 아래
        # 시도는 대개 그냥 튕겨 나오고, 그때는 멀티바디로 내보낸다.
        # 인벤터에서 바디 하나로 만들려면 Combine 한 번이면 된다.
        try:
            f = shp.Solids[0]
            for s in shp.Solids[1:]:
                f = f.fuse(s)
            f = f.removeSplitter()
            if f.isValid() and len(f.Solids) < len(shp.Solids) and \
                    abs(f.Volume - shp.Volume) < abs(shp.Volume) * 1e-6:
                shp = f
        except Exception:
            pass
    try:                       # 동일 평면 면을 합쳐 면 수를 줄인다
        r = shp.removeSplitter()
        if r.isValid() and abs(r.Volume - shp.Volume) < max(1e-6, shp.Volume * 1e-9):
            shp = r
    except Exception:
        pass
    FreeCAD.closeDocument(name)
    return shp


t0 = time.time()
shapes, rep = {}, {}
fail = []
for i, (key, rel) in enumerate(sorted(cfg["types"].items()), 1):
    try:
        s = load_shape(key, rel)
    except Exception as e:
        fail.append((key, f"{type(e).__name__}: {e}"))
        FreeCAD.Console.PrintError(f"  ! {key}: {e}\n")
        continue
    shapes[key] = s
    rep[key] = dict(volume=float(s.Volume), faces=len(s.Faces),
                    solids=len(s.Solids), solid=bool(s.Solids) and s.isValid(),
                    valid=bool(s.isValid()))
    print(f"  [{i:2d}/{len(cfg['types'])}] {key:6s} 면 {len(s.Faces):5d} "
          f"부피 {s.Volume:12.1f} mm³ "
          f"{'솔리드' if s.Solids else '**비솔리드**'}")

# ── 형상을 구워 둔다 (3단계가 읽는다) ───────────────────────────
bdir = os.path.join(OUT, "brep")
if not os.path.isdir(bdir):
    os.makedirs(bdir)
for key, s in shapes.items():
    s.exportBrep(os.path.join(bdir, key + ".brep"))

rept = dict(types=rep, failed=fail, seconds=round(time.time() - t0, 1))
open(os.path.join(OUT, "report.json"), "w").write(json.dumps(rept, indent=1))
print(f"2단계 · 솔리드 {len(shapes)} 종 · {time.time() - t0:.0f} 초 → {bdir}")
if fail:
    print(f"  실패 {len(fail)} 종: " + ", ".join(k for k, _ in fail))
