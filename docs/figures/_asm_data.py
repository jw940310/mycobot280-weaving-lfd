#!/usr/bin/env python3
"""조립 뷰어용 형상 데이터 — 부품 STL 을 간이화·양자화해 하나의 버퍼로 묶는다.

배치는 build_cad.py 의 ASM 표가 정본이라 여기서 다시 적지 않는다. 부품 종류는
한 번만 싣고 인스턴스마다 변환만 준다 (같은 카트리지가 7벌 들어가므로).
"""
import base64, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(os.path.dirname(os.path.dirname(HERE)),
                   "src", "nar_scribe_arm_description")
sys.path.insert(0, os.path.join(PKG, "scripts"))
import build_cad as bc                                            # noqa: E402

CAP = int(sys.argv[1]) if len(sys.argv) > 1 else 1400

# 페이로드는 build_cad.main() 안에서 ASM 에 들어가므로 여기서 따로 넣는다.
for k in range(len(bc.TORCH_SOLIDS)):
    bc.put(f"K{k+1}", None, "torch_mount",
           [("t", [-bc.GUN_OFF, 0, 0]), ("m", bc.GUN_R)], bc.TORCH_SOLIDS[k][0])

MAT = dict((p, m) for p, m, _ in bc.CART_PARTS)
MAT.update({p: m for p, _, m, _ in bc.BODY_PARTS})
NAME = dict((p, n) for p, _, n in bc.CART_PARTS)
NAME.update({p: n for p, _, _, n in bc.BODY_PARTS})
for k, (nm, _, _) in enumerate(bc.TORCH_SOLIDS):
    MAT[f"K{k+1}"], NAME[f"K{k+1}"] = "torch", nm

GROUP = [("S", "듀얼 소켓 골격"), ("A", "피치 출력 요크"), ("C", "베어링·인코더 카트리지"),
         ("T", "CFRP 튜브·슬리브"), ("G", "카운터밸런스"), ("B", "베이스·키네마틱"),
         ("E", "말단·절연·토치 클램프"), ("K", "페이로드 (K2655-2)")]
GIDX = {g: i for i, (g, _) in enumerate(GROUP)}

F = bc.fk([0.0] * 9)
types, order, raw = {}, [], []
for it in bc.ASM:
    pid, size = it["part"], it["size"]
    key = pid + (size or "")
    mesh = os.path.join(PKG, bc.part_mesh_path(pid, size))
    if not os.path.exists(mesh):
        continue
    if key not in types:
        tri = bc.read_stl(mesh)
        n0 = len(tri)
        if n0 > CAP:
            tri = bc.decimate_to(tri, CAP)
        types[key] = dict(tri=tri, n0=n0, pid=pid)
        order.append(key)
    raw.append(it)

# ── 형상 버퍼: 정점당 pos int16 ×3 + pad + nrm int8 ×3 + pad = 12 B ──
buf, meta, off = bytearray(), {}, 0
for key in order:
    t = types[key]["tri"]
    lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
    size = np.maximum(hi - lo, 1e-6)
    e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    nr = np.cross(e1, e2)
    ln = np.linalg.norm(nr, axis=1, keepdims=True)
    nr = np.where(ln > 1e-12, nr / np.maximum(ln, 1e-12), 0.0)
    q = np.rint((t - lo) / size * 65535.0 - 32768.0).astype("<i2")
    nb = np.clip(np.rint(nr * 127.0), -127, 127).astype("i1")
    v = np.zeros((len(t) * 3, 12), dtype=np.uint8)
    v[:, 0:6] = q.reshape(-1, 3).view(np.uint8).reshape(-1, 6)
    v[:, 8:11] = np.repeat(nb, 3, axis=0).view(np.uint8).reshape(-1, 3)
    buf += v.tobytes()
    meta[key] = dict(first=off, count=len(t) * 3,
                     lo=[round(float(x) / 1000, 6) for x in lo],
                     sz=[round(float(x) / 1000, 6) for x in size],
                     tri=len(t), n0=types[key]["n0"])
    off += len(t) * 3

parts, inst, seen = [], [], {}
pidx = {k: i for i, k in enumerate(order)}
for it in raw:
    pid, size = it["part"], it["size"]
    key = pid + (size or "")
    Rl, tl = F[it["link"]]
    Rp, tp = bc.compose(it["ops"])
    R = Rl @ Rp
    t = (tl + Rl @ tp) / 1000.0
    ev = (Rl @ tp) / 1000.0                      # 분해 방향 (링크 원점에서 바깥)
    seen[key] = seen.get(key, 0) + 1
    inst.append(dict(p=pidx[key], l=it["link"],
                     m=[round(float(x), 6) for x in R.T.reshape(-1)],
                     t=[round(float(x), 6) for x in t],
                     e=[round(float(x), 6) for x in ev]))
for key in order:
    pid = types[key]["pid"]
    parts.append(dict(id=key, name=NAME.get(pid, key), mat=MAT.get(pid, "steel"),
                      g=GIDX.get(pid[0], 0), qty=seen[key], **meta[key]))

# 카메라 초기값을 위해 조립 전체 AABB 를 낸다 (부품 로컬 박스 8모서리를 옮겨서).
lo_w = np.full(3, 1e9); hi_w = np.full(3, -1e9)
for it, ins in zip(raw, inst):
    m = meta[it["part"] + (it["size"] or "")]
    a, b_ = np.array(m["lo"]), np.array(m["lo"]) + np.array(m["sz"])
    R = np.array(ins["m"]).reshape(3, 3).T
    t = np.array(ins["t"])
    for i in range(8):
        c = np.array([a[j] if (i >> j) & 1 else b_[j] for j in range(3)])
        w = R @ c + t
        lo_w = np.minimum(lo_w, w); hi_w = np.maximum(hi_w, w)

data = dict(groups=[dict(k=g, n=n) for g, n in GROUP], parts=parts, inst=inst,
            bbox=[[round(float(x), 4) for x in lo_w], [round(float(x), 4) for x in hi_w]],
            tri=sum(p["tri"] for p in parts), tri0=sum(p["n0"] for p in parts))
b64 = base64.b64encode(bytes(buf)).decode()
json.dump(dict(data, geom=b64), open(os.path.join(HERE, "_asm_view.json"), "w"))
print(f"부품 {len(parts)}종 · 인스턴스 {len(inst)}점")
print(f"삼각형 {data['tri0']:,} → {data['tri']:,} (cap {CAP})")
print(f"버퍼 {len(buf)/1e6:.2f} MB → base64 {len(b64)/1e6:.2f} MB")
