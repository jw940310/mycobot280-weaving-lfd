#!/usr/bin/env python3
"""CSG → B-rep → STEP. 인벤터에서 진짜 솔리드로 열리게 한다.

  python3 build_step.py            # CSG 추출 → FreeCAD 변환 → 검증
  python3 build_step.py --stage1   # CSG + 배치표까지만
  python3 build_step.py --verify   # 이미 만든 STEP 의 보고서를 메시와 대조

왜 이게 되는가. STL 은 삼각형 목록이라 곡면도 치수도 없어서 어떤 CAD 도
메시로밖에 못 읽는다. 그런데 OpenSCAD 의 .csg 출력은 원시 형상과 불리언
트리를 그대로 보존한다 — 이 모델은 부품 84종 중 81종이 cube·cylinder·sphere
불리언뿐이고 polyhedron 이 하나도 없다. FreeCAD 의 OpenSCAD 워크벤치가 이
트리를 OCC 로 다시 세우므로, 원기둥이 64각기둥이 아니라 **진짜 원기둥면**으로
STEP 에 실린다.

부품 배치는 build_cad.py 의 ASM 표가 정본이다 (여기서 다시 적지 않는다).
페이로드(K*)는 원래 외부 STL 이라 CSG 가 없다 — STEP 에서 빠지고
exports/inventor/ 의 메시로 남는다.
"""
import argparse
import colorsys
import json
import math
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PKG))
CAD = os.path.join(PKG, "cad")
OUT = os.path.join(WS, "exports", "step")
sys.path.insert(0, HERE)
import build_cad as bc                                             # noqa: E402

FC_CANDIDATES = [
    os.environ.get("FREECAD", ""),
    os.path.expanduser("~/opt/freecad/squashfs-root/usr/bin/freecadcmd"),
    os.path.expanduser("~/opt/freecad/squashfs-root/usr/bin/FreeCADCmd"),
    os.path.expanduser("~/opt/freecad/squashfs-root/AppRun"),
    "FreeCADCmd", "freecadcmd",
]


# ── 이름과 색 ────────────────────────────────────────────────────
# 인벤터 트리에서 부품ID 만 보면 무엇인지 알 수 없다. 그래서 한글 명칭을
# 실어 보낸다. 색은 소분류가 색상(hue)을, 부품ID 가 그 안의 명도를 정한다 —
# 같은 계열로 묶이면서 부품끼리도 구분된다.
SEG = {"base": "베이스", "link1": "어깨", "link2": "상완", "link3": "팔꿈치",
       "link4": "전완", "link5": "손목", "link6": "손목출력", "link7": "말단",
       "torch_mount": "토치"}
# 인벤터는 STEP 의 유니코드 이스케이프(\\X2\\...)를 못 읽는다 — 이름이 그걸로
# 시작하면 통째로 버리고 부품을 [o]:1, [o]:2 로 늘어놓는다. 그래서 실제로
# 실어 보내는 이름은 **ASCII** 다. 한글은 부품표.csv 와 아래 표에서 본다.
EN = {
    "C1": "cartridge housing (64)", "C2L": "cartridge shaft hollow (60) roll",
    "C2S": "cartridge shaft hollow (60) pitch",
    "C3": "angular contact ball bearing (duplex)",
    "C4": "inner preload sleeve (54)", "C5": "outer preload sleeve (56)",
    "C6": "inner nut (66)", "C7": "outer nut (68)", "C8": "seal (58)",
    "C9": "encoder grating disc (94)",
    "C10": "readhead PCB + 2 readheads (96-92)",
    "C11": "readhead mounting plate (100)", "C12": "slip ring (roll axis)",
    "C13": "wiring cover (88)",
    "S1": "shoulder dual socket (J1 yaw + J2 pitch)",
    "S2": "elbow dual socket (J3 roll + J4 pitch)",
    "S3": "wrist dual socket (J5 roll + J6 pitch)",
    "S4": "wrist output + J7 roll socket",
    "A1": "J2 pitch output yoke", "A2": "J4 pitch output yoke",
    "B1": "base mount plate (3pt kinematic)", "B2": "kinematic V seat",
    "B3": "J1 shaft adapter",
    "T1": "upper arm CFRP tube D85 t3", "T2": "upper arm lower taper sleeve",
    "T3": "upper arm upper taper sleeve", "T4": "forearm CFRP tube D75 t3",
    "T5": "forearm lower taper sleeve", "T6": "forearm upper taper sleeve",
    "G1": "J2 machined coil torsion spring",
    "G2": "J2 spring arbor (thru shaft to yoke)",
    "G3": "J2 windup adjust plate",
    "G4": "J4 machined coil torsion spring", "G5": "J4 spring arbor",
    "G6": "J4 windup adjust plate",
    "G7": "machined coil spring (J6, unmounted)",
    "G8": "J2 spring chamber cover", "G9": "J4 spring chamber cover",
    "E1": "J7 flange + pedestal", "E8": "G10 insulator block",
    "E9": "offset bracket (Z) + collar half", "E10": "clamp cap",
    "E12": "IMU housing",
}
SEG_EN = {"base": "base", "link1": "shoulder", "link2": "upper-arm",
          "link3": "elbow", "link4": "forearm", "link5": "wrist",
          "link6": "wrist-out", "link7": "end", "torch_mount": "torch"}
#            색상  채도   명도 아래  명도 위
HUE = {"1_base":           (210, 0.28, 0.45, 0.72),
       "2_socket":         (205, 0.10, 0.60, 0.88),
       "3_cartridge":      (186, 0.42, 0.40, 0.86),
       "4_yoke":           (38,  0.55, 0.62, 0.86),
       "5_tube":           (220, 0.16, 0.16, 0.42),
       "6_counterbalance": (28,  0.70, 0.45, 0.88),
       "7_end":            (315, 0.32, 0.45, 0.80),
       "8_payload":        (20,  0.45, 0.50, 0.80)}


def part_color(group, i, n):
    """소분류 색상 안에서 부품ID 순서대로 명도를 펼친다."""
    h, sa, v0, v1 = HUE.get(group, (0, 0.0, 0.4, 0.8))
    v = v0 if n < 2 else v0 + (v1 - v0) * i / (n - 1)
    return tuple(round(x, 4) for x in colorsys.hsv_to_rgb(h / 360.0, sa, v))


FC_GUI = [os.environ.get("FREECAD_GUI", ""),
          os.path.expanduser("~/opt/freecad/squashfs-root/usr/bin/freecad")]


def find_console():
    """형상을 만드는 콘솔 실행파일. importCSG 는 반드시 이쪽으로 돌린다."""
    for c in FC_CANDIDATES:
        if not c:
            continue
        if os.path.isabs(c) and os.access(c, os.X_OK):
            return c
        w = subprocess.run(["which", c], capture_output=True, text=True)
        if w.returncode == 0:
            return w.stdout.strip()
    return None


def find_gui():
    """(실행파일, 환경). 색은 ImportGui 로만 실리고 그건 GUI 가 떠 있어야
    붙는다 — 화면이 없으니 Qt 를 오프스크린으로 돌린다."""
    for c in FC_GUI:
        if c and os.access(c, os.X_OK):
            env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
            root = c.split("/usr/bin/")[0]
            if root != c and "APPDIR" not in env:
                env["APPDIR"] = root
            return c, env
    return None, None


def run_stage(cmd, env, script, cfgpath, timeout, tag):
    env = dict(env, CSG_CFG=cfgpath)
    try:
        r = subprocess.run([cmd, os.path.join(HERE, script)], env=env,
                           timeout=timeout)
    except subprocess.TimeoutExpired:
        print(f"{tag} 시간 초과 ({timeout} 초)")
        return 3
    if r.returncode:
        print(f"{tag} 실패 (rc={r.returncode})")
    return r.returncode


_STR = re.compile(r"'((?:[^']|'')*)'")


def fix_strings(path, escape=False):
    """STEP 문자열을 손본다.

    · 줄바꿈 제거 — OCC 는 긴 줄을 72 자쯤에서 접는데 **문자열 안에서도**
      끊는다. 그러면 이름 한가운데 줄바꿈이 박힌다.
    · escape=True 면 비 ASCII 를 규격 이스케이프로 바꾼다. 규격상 맞는
      표기지만 **인벤터가 그걸 못 읽는다** — 이름을 통째로 버리고 부품을
      [o]:1, [o]:2 로 늘어놓는다. 그래서 기본은 끈다. 본 파일은 ASCII
      이름을 쓰고, 한글판은 UTF-8 바이트 그대로 내보내 본다.
    """
    cnt = [0]

    def sub(m):
        t = m.group(1)
        # OCC 는 긴 줄을 72 자쯤에서 접는데 **문자열 안에서도** 끊는다. 그러면
        # 이름 한가운데 줄바꿈이 박힌다 — 한글 이름은 길어서 거의 다 걸린다.
        # 걷어낸다 (STEP 문자열 안의 줄바꿈은 그대로 이름의 일부가 된다).
        t = t.replace("\r\n", "").replace("\n", "").replace("\r", "")
        if not escape or all(ord(c) < 128 for c in t):
            if t == m.group(1):
                return m.group(0)
            cnt[0] += 1
            return "'" + t + "'"
        cnt[0] += 1
        out, buf = [], []
        for c in t:
            if ord(c) < 128:
                if buf:
                    out.append("\\X2\\" + "".join(buf) + "\\X0\\")
                    buf = []
                out.append(c)
            else:
                buf.append(c.encode("utf-16-be").hex().upper())
        if buf:
            out.append("\\X2\\" + "".join(buf) + "\\X0\\")
        return "'" + "".join(out) + "'"

    src = open(path, encoding="utf-8").read()
    dst = _STR.sub(sub, src)
    if cnt[0]:
        open(path, "w", encoding="utf-8").write(dst)
    return cnt[0]


# OCC 는 부품 이름을 PRODUCT 에만 적고 PRODUCT_DEFINITION 과
# PRODUCT_DEFINITION_FORMATION 의 이름 칸은 비워 둔다. 인벤터는 그중 빈 칸을
# 보는지 부품을 전부 같은 빈 이름으로 읽어 [o]:1, [o]:2 로 늘어놓는다.
# 그래서 이름을 **모든 칸에** 채워 넣는다.
_PROD = re.compile(r"#(\d+)\s*=\s*PRODUCT\(\s*'((?:[^']|'')*)'\s*,"
                   r"\s*'((?:[^']|'')*)'", re.S)
_PDF = re.compile(r"#(\d+)\s*=\s*PRODUCT_DEFINITION_FORMATION\(\s*"
                  r"'(?:[^']|'')*'\s*,\s*'(?:[^']|'')*'\s*,\s*#(\d+)\s*\)", re.S)
_PD = re.compile(r"#(\d+)\s*=\s*PRODUCT_DEFINITION\(\s*'(?:[^']|'')*'\s*,"
                 r"\s*'(?:[^']|'')*'\s*,\s*#(\d+)\s*,\s*#(\d+)\s*\)", re.S)
_NAU = re.compile(r"NEXT_ASSEMBLY_USAGE_OCCURRENCE\(\s*'(?:[^']|'')*'\s*,"
                  r"\s*'((?:[^']|'')*)'", re.S)


def enrich_names(path):
    """부품 이름을 PRODUCT_DEFINITION · FORMATION · 배치 id 에도 복사한다."""
    src = open(path, encoding="utf-8").read()
    prod = {m.group(1): (m.group(3) or m.group(2)) for m in _PROD.finditer(src)}
    form = {m.group(1): prod.get(m.group(2), "") for m in _PDF.finditer(src)}
    n = [0]

    def pdf(m):
        nm = prod.get(m.group(2), "")
        if not nm:
            return m.group(0)
        n[0] += 1
        return f"#{m.group(1)} = PRODUCT_DEFINITION_FORMATION('1','{nm}',#{m.group(2)})"

    def pd(m):
        nm = form.get(m.group(2), "")
        if not nm:
            return m.group(0)
        n[0] += 1
        return (f"#{m.group(1)} = PRODUCT_DEFINITION('{nm}','{nm}',"
                f"#{m.group(2)},#{m.group(3)})")

    def nau(m):
        nm = m.group(1)
        if not nm:
            return m.group(0)
        n[0] += 1
        return f"NEXT_ASSEMBLY_USAGE_OCCURRENCE('{nm}','{nm}'"

    src = _PDF.sub(pdf, src)
    src = _PD.sub(pd, src)
    src = _NAU.sub(nau, src)
    open(path, "w", encoding="utf-8").write(src)
    return n[0]


def stage1(outdir):
    """부품 종류마다 .csg 를 뽑고, 인스턴스 배치표를 쓴다."""
    csgdir = os.path.join(outdir, "csg")
    os.makedirs(csgdir, exist_ok=True)
    for k in range(len(bc.TORCH_SOLIDS)):               # 페이로드는 main 밖이라
        bc.put(f"K{k+1}", None, "torch_mount",
               [("t", [-bc.GUN_OFF, 0, 0]), ("m", bc.GUN_R)],
               bc.TORCH_SOLIDS[k][0])
    mats = dict((p, m) for p, m, _ in bc.CART_PARTS)
    mats.update({p: m for p, _, m, _ in bc.BODY_PARTS})
    names = dict((p, n) for p, _, n in bc.CART_PARTS)
    names.update({p: n for p, _, _, n in bc.BODY_PARTS})
    gdir = {g: d for g, d, _ in bc.INV_GROUPS}
    src = [os.path.join(CAD, f) for f in os.listdir(CAD) if f.endswith(".scad")]
    newest = max(os.path.getmtime(f) for f in src)

    F = bc.fk([0.0] * 9)
    types, inst, seen, skipped = {}, [], {}, []
    for it in bc.ASM:
        pid, size = it["part"], it["size"]
        key = pid + (size or "")
        if pid.startswith("K"):                         # 외부 STL — CSG 가 없다
            if key not in skipped:
                skipped.append(key)
            continue
        if key not in types:
            dst = os.path.join(csgdir, key + ".csg")
            if not (os.path.exists(dst) and os.path.getmtime(dst) > newest):
                cmd = ["openscad", "-o", dst, "-D", f'PART="{pid}"']
                if size:
                    cmd += ["-D", f'SZ="{size}"']
                r = subprocess.run(cmd + [os.path.join(CAD, "parts.scad")],
                                   capture_output=True, text=True)
                if r.returncode or not os.path.exists(dst):
                    raise RuntimeError(f"{key} CSG 실패\n{r.stderr[-800:]}")
            types[key] = os.path.relpath(dst, outdir)
        Rl, tl = F[it["link"]]
        Rp, tp = bc.compose(it["ops"])
        R, t = Rl @ Rp, tl + Rl @ tp
        seen[key] = seen.get(key, 0) + 1
        nm = f"{key}__{it['link']}" + (f"_{seen[key]}" if seen[key] > 1 else "")
        inst.append(dict(name=nm, key=key, pid=pid, group=gdir[pid[0]],
                         mat=mats.get(pid, "steel"), name_ko=names.get(pid, key),
                         seg=SEG.get(it["link"], it["link"]), n=seen[key],
                         seg_en=SEG_EN.get(it["link"], it["link"]),
                         R=[list(map(float, r)) for r in R],
                         t=[float(x) for x in t]))

    # 색은 소분류 안에서 부품ID 순서로 펼친다 (사이즈 A~D 는 같은 색이다 —
    # 같은 부품의 크기 차이일 뿐이라 색까지 다르면 오히려 헷갈린다).
    bypid = {}
    for i in inst:
        bypid.setdefault(i["group"], set()).add(i["pid"])
    order = {g: sorted(v) for g, v in bypid.items()}
    cnt = {}
    for i in inst:
        cnt[i["key"]] = cnt.get(i["key"], 0) + 1
    for i in inst:
        o = order[i["group"]]
        i["rgb"] = part_color(i["group"], o.index(i["pid"]), len(o))
        rep = f" {i['n']}" if cnt[i["key"]] > 1 else ""
        # 실어 보내는 이름은 ASCII 다 (인벤터가 유니코드 이스케이프를 버린다).
        # 한글판은 따로 nar_scribe_arm_ko.step 으로 나간다.
        i["label"] = f"{i['key']} {EN.get(i['pid'], i['pid'])} [{i['seg_en']}]{rep}"
        i["label_ko"] = f"{i['name_ko']} · {i['key']} · {i['seg']}{rep}"
    types_lbl = {}
    for i in inst:
        types_lbl.setdefault(i["key"],
                             (f"{i['key']} {EN.get(i['pid'], i['pid'])}", i["rgb"]))

    cfg = dict(outdir=outdir, types=types, inst=inst,
               types_lbl=types_lbl,
               groups=[list(g) for g in bc.INV_GROUPS])
    open(os.path.join(outdir, "placement.json"), "w").write(json.dumps(cfg))
    print(f"1단계 · CSG {len(types)} 종 · 인스턴스 {len(inst)} 점 → {csgdir}")
    if skipped:
        print(f"  제외 {len(skipped)} 종 (외부 STL 이라 CSG 없음): {', '.join(skipped)}")
    return cfg


def verify(outdir):
    """FreeCAD 가 쓴 보고서를 메시와 대조한다.

    STEP 은 진짜 원기둥이고 STL 은 64각기둥이라 STEP 부피가 조금 **크게**
    나오는 게 정상이다. 64각형/원 면적비가 0.9984 이므로 원통 살이 많은
    부품일수록 +0.2 % 쯤 뜬다. 부호가 반대거나 % 가 크면 불리언이 틀린 것이다.
    """
    rp = os.path.join(outdir, "report.json")
    if not os.path.exists(rp):
        print("보고서가 없다 — FreeCAD 단계가 돌지 않았다."); return 1
    rep = json.load(open(rp))
    rows, bad = [], 0
    for key, r in sorted(rep["types"].items()):
        mesh = os.path.join(PKG, f"meshes/parts/{key}.stl")
        if not os.path.exists(mesh):
            continue
        vm, _, _ = bc.mass_props(bc.read_stl(mesh))
        vs = r["volume"]
        d = (vs - vm) / vm * 100 if vm else 0.0
        # hull() 로 만든 부품(소켓·요크)은 OCC 가 다면체로 근사할 수 있어
        # 부피가 아래로도 뜬다. 그래서 창을 양쪽으로 열어 두고 큰 것만 잡는다.
        ok = r["solid"] and -2.0 < d < 2.0
        bad += not ok
        rows.append((key, vm, vs, d, r["faces"], r["solid"], ok))
    print(f"── 검증 · 부품 {len(rows)} 종 ──")
    print(f"{'부품':8s}{'메시 mm³':>13s}{'STEP mm³':>13s}{'차이':>8s}"
          f"{'면':>7s}  솔리드")
    for key, vm, vs, d, nf, sol, ok in rows:
        if not ok or abs(d) > 0.5:
            print(f"{key:8s}{vm:13.1f}{vs:13.1f}{d:7.2f}%{nf:7d}  "
                  f"{'예' if sol else '아니오':4s}{'' if ok else '   ← 확인'}")
    ds = [r[3] for r in rows]
    print(f"부피 차이 중앙값 {np.median(ds):+.3f} % · 최대 {max(ds):+.3f} % · "
          f"최소 {min(ds):+.3f} %")
    print(f"솔리드 {sum(r[5] for r in rows)}/{len(rows)} · 면 합계 "
          f"{sum(r[4] for r in rows):,}")
    print("전부 통과" if not bad else f"확인 필요 {bad}종")
    return bad


def write_readme(outdir):
    rep = json.load(open(os.path.join(outdir, "report.json")))
    multi = sorted((k, v["solids"]) for k, v in rep["types"].items()
                   if v["solids"] > 1)
    bb = rep["bbox"]
    txt = README.format(
        n=len(rep["types"]), placed=rep["placed"],
        faces=sum(v["faces"] for v in rep["types"].values()),
        bx=bb[0], by=bb[1], bz=bb[2],
        multi=", ".join(f"{k}({n}바디)" for k, n in multi) or "없음")
    open(os.path.join(outdir, "읽어보기.txt"), "w",
         encoding="utf-8-sig").write(txt)


README = """NAR Scribe Arm — STEP (부품 {n} 종 · 배치 {placed} 점 · 면 {faces:,})

메시가 아니라 **진짜 솔리드**다. 원기둥은 원기둥면으로, 평면은 평면으로 들어
있다. 상완 튜브 T1 은 삼각형 512 개가 아니라 면 4 개다 (바깥 원기둥 · 안쪽
원기둥 · 위아래 고리). 측정도 구속도 제대로 걸린다.

단위는 밀리미터. 맞게 들어왔으면 경계상자가 {bx:.0f} × {by:.0f} × {bz:.0f} mm 다.

── 여는 법
  nar_scribe_arm.step  파일 > 열기 (또는 어셈블리에서 배치).
    조립 구조가 그대로 들어 있다 — 배치 {placed} 점이 각자 이름을 달고 있고,
    같은 부품은 하나만 싣고 재사용한다. 검색기 트리에서 부품마다 켜고 끄면
    된다. 구속은 걸 필요 없다 (이미 제자리다).
  parts/<그룹문자>/<부품ID>.step  낱개. 부품 원점에 놓여 있다.

── 이름
  「부품ID 영문명 [세그먼트] 번호」 로 붙였다. 보기:
    C1C cartridge housing (64) [elbow] 2
    T1 upper arm CFRP tube D85 t3 [upper-arm]
  세그먼트는 base · shoulder · upper-arm · elbow · forearm · wrist ·
  wrist-out · end · torch 다. 같은 카트리지가 7 벌 들어가므로, 어느 관절의
  것인지는 여기서 본다. 한글 명칭은 exports/inventor/부품표.csv 에 있다.

  왜 영문인가. 인벤터는 STEP 의 유니코드 이스케이프(\X2\...\X0\)를 못 읽는다.
  규격상 맞는 표기인데도 이름을 통째로 버리고 부품을 [o]:1, [o]:2 로 늘어놓는다.
  그래서 본 파일은 ASCII 만 쓴다.

  nar_scribe_arm_ko.step  한글 이름판. 이스케이프 없이 UTF-8 바이트를 그대로
    흘려 쓴 것이라, 그렇게 읽는 CAD 라면 한글이 그대로 보인다. 열어서 깨져
    보이면 그냥 본 파일(nar_scribe_arm.step)을 쓰면 된다. 형상·색은 같다.

── 색
  소분류가 색상을, 부품ID 가 그 안의 명도를 정한다. 계열로 묶이면서 부품끼리도
  갈린다 (고유 43 색).
    베이스·키네마틱 청회색 · 듀얼 소켓 골격 알루미늄 회색 · 카트리지 청록 ·
    피치 요크 앰버 · CFRP 튜브 흑연 · 카운터밸런스 구리 · 말단 자주
  사이즈 A~D 는 같은 색이다 — 같은 부품의 크기 차이일 뿐이다.

── 알아둘 것
  · 멀티바디 부품: {multi}
    떨어진 게 아니라 면끼리 정확히 맞닿아 있다. 겹치지 않아서 CGAL 도 OCC 도
    합치지 않는다. 바디 하나로 만들려면 인벤터에서 Combine 한 번이면 된다.
  · 토치(페이로드 K1~K6)는 빠져 있다. 애초에 외부 STL 이라 솔리드가 없다 —
    exports/inventor/ 의 메시를 쓸 것.
  · 재료는 색이 아니라 exports/inventor/부품표.csv 에서 본다 (색은 소분류다).
  · 나사산·라운드는 애초에 CAD 에 없다 (형상 검토용 모델이다).
  · 스프링 G1·G4 는 진짜 나선 스윕이다. STL 보다 부피가 1.4 % 큰데, 이건
    STL 쪽이 나선을 305 조각 평면으로 근사해 깎여 나간 몫이다.

── 다시 뽑기
  python3 scripts/build_step.py            # CSG → FreeCAD → STEP → 검증
  python3 scripts/build_step.py --verify   # 검증만
  FreeCAD 1.1 AppImage 가 ~/opt/freecad/squashfs-root 에 있어야 한다.
  (다른 곳이면 FREECAD=<freecadcmd 경로>)
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--stage1", action="store_true", help="CSG + 배치표까지만")
    ap.add_argument("--verify", action="store_true", help="보고서 대조만")
    ap.add_argument("--recolor", action="store_true",
                    help="형상은 그대로 두고 이름·색만 다시 입혀 내보낸다")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.verify:
        rc = verify(a.out)
        write_readme(a.out)
        return rc
    stage1(a.out)
    if a.stage1:
        return 0
    cfgp = os.path.join(a.out, "placement.json")
    con = find_console()
    if not con:
        print("FreeCAD 를 못 찾았다. FREECAD=<freecadcmd 경로> 로 지정하거나\n"
              "  ~/opt/freecad/squashfs-root 에 AppImage 를 풀어 두어라.")
        return 2
    if not a.recolor:
        print(f"2단계 · 형상 (콘솔) {con}")
        rc = run_stage(con, os.environ, "_csg_to_step.py", cfgp, 3600, "2단계")
        if rc:
            return rc
    elif not os.path.isdir(os.path.join(a.out, "brep")):
        print("--recolor 인데 brep/ 이 없다. 먼저 그냥 한 번 돌려라.")
        return 2

    gui, genv = find_gui()
    rc = 1
    if gui:
        print(f"3단계 · 이름·색 (오프스크린 GUI) {gui}")
        rc = run_stage(gui, genv, "_brep_to_step.py", cfgp, 1800, "3단계")
    if rc:                        # GUI 가 없거나 죽으면 색 없이라도 내보낸다
        print("3단계 · 색 없이 콘솔로 내보낸다")
        rc = run_stage(con, os.environ, "_brep_to_step.py", cfgp, 1800, "3단계")
        if rc:
            return rc
    n = sum(fix_strings(os.path.join(rt, f))
            for rt, _, fs in os.walk(a.out)
            for f in fs if f.endswith(".step"))
    print(f"4단계 · 이름 {n} 곳에서 OCC 가 접어 넣은 줄바꿈을 걷어냄")
    e = sum(enrich_names(os.path.join(rt, f))
            for rt, _, fs in os.walk(a.out)
            for f in fs if f.endswith(".step"))
    print(f"5단계 · 이름을 {e} 곳의 빈 칸에 복사 (인벤터가 PRODUCT 만으론 못 읽는다)")
    rc = verify(a.out)
    write_readme(a.out)
    return rc


if __name__ == "__main__":
    sys.exit(main())
