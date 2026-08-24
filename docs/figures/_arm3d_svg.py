#!/usr/bin/env python3
"""조립품을 문서용 벡터 도면(Z)으로 투영해 _bodies3.json 에 넣는다.

이제 형상은 파라메트릭 근사가 아니라 실제 부품 조립 결과다.
capture_arm_description/meshes/collision/*.stl 은 build_cad.py 가 부품 STL
145점을 링크별로 합친 뒤 정점 클러스터링으로 줄인 간이 메시이고, URDF 의
충돌체와 같은 파일이다. 래스터를 붙이지 않는 이유는 문서 전체가 테마 토큰을
따라야 하기 때문 — 면은 --panel 불투명으로 깔고 그 위에 --ink 를 램버트
계수만큼 덮으므로 다크 모드에서도 읽힌다.

면마다 불투명 바탕을 먼저 깔아야 뒤 면이 비치지 않는다. 투명 폴리곤만
쌓으면 X-레이가 된다.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(WS, "src", "capture_arm_description", "scripts"))
import build_cad as BC                                            # noqa: E402

B = json.load(open(os.path.join(HERE, "_bodies3.json"), encoding="utf-8"))

# 링크 재질 — ink 를 얼마나 더 덮을지, accent 를 쓸지
MAT = {"base": (0.06, False), "link1": (0.10, False), "link2": (0.28, False),
       "link3": (0.10, False), "link4": (0.28, False), "link5": (0.10, False),
       "link6": (0.10, False), "link7": (0.00, True), "micro_x": (0.00, True),
       "micro_y": (0.20, False)}
MESHES = {lk: BC.read_stl(os.path.join(BC.MESH, "collision", lk + ".stl")) * 1000.0
          for lk in BC.LINKS}


def assemble(q):
    F = BC.fk(q)
    return [(lk, MESHES[lk] @ F[lk][0].T + F[lk][1]) for lk in BC.LINKS]


class View:
    def __init__(self, elev, azim):
        e, a = math.radians(elev), math.radians(azim)
        self.f = np.array([math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e)])
        r = np.cross(self.f, np.array([0, 0, 1.0]))
        r /= np.linalg.norm(r)
        self.r, self.u = r, np.cross(r, self.f)
        self.cx = self.cy = 0.0
        self.s = 1.0
        self.light = self.f*0.5 + self.u*0.72 + self.r*0.48
        self.light /= np.linalg.norm(self.light)

    def fit(self, parts, x0, y0, x1, y1):
        p = np.vstack([t.reshape(-1, 3) for _, t in parts])
        uu, vv = p @ self.r, -(p @ self.u)
        self.s = min((x1-x0)/(uu.max()-uu.min()), (y1-y0)/(vv.max()-vv.min()))
        self.cx = (x0+x1)/2 - (uu.min()+uu.max())/2*self.s
        self.cy = (y0+y1)/2 - (vv.min()+vv.max())/2*self.s
        return self

    def to2d(self, p):
        return (float(p @ self.r)*self.s + self.cx, self.cy + float(-(p @ self.u))*self.s)


def draw(parts, V, levels=7):
    """링크는 깊이 순, 링크 안에서는 뒷면 제거로 앞 껍질만 남는다.

    삼각형마다 <polygon> 을 두 번(바탕 + 음영) 찍으면 도면 하나가 870 KB 가
    된다. 그래서 바탕은 path 하나로 합치고, 음영은 램버트 값을 levels 단계로
    양자화해 단계마다 path 하나로 합친다 — 눈에 보이는 차이 없이 1/3 이 된다.
    """
    order = sorted(parts, key=lambda kv: -float(kv[1].reshape(-1, 3).mean(0) @ V.f))
    out = []
    for name, tri in order:
        ink, is_acc = MAT.get(name, (0.15, False))
        nrm = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
        ln = np.linalg.norm(nrm, axis=1)
        keep = ln > 1e-12
        nrm[keep] /= ln[keep, None]
        front = keep & (nrm @ V.f < 0)
        t, n = tri[front], nrm[front]
        if not len(t):
            continue
        depth = t.mean(1) @ V.f
        idx = np.argsort(-depth)
        t, n = t[idx], n[idx]
        u = (t @ V.r)*V.s + V.cx
        v = V.cy - (t @ V.u)*V.s
        lam = np.clip(-(n @ V.light), 0, 1)

        def d_of(sel):
            uu, vv = np.round(u[sel]).astype(int), np.round(v[sel]).astype(int)
            return "".join(f"M{a},{b}L{c},{e}L{f},{g}Z" for (a, c, f), (b, e, g)
                           in zip(uu, vv))

        out.append(f'<path class="m-b" d="{d_of(slice(None))}"/>')
        q = np.clip((lam*levels).astype(int), 0, levels-1)
        cls = "facc" if is_acc else "fi"
        seg = []
        for k in range(levels):
            sel = q == k
            if not sel.any():
                continue
            l0 = (k+0.5)/levels
            o = (0.16 + 0.44*(1-l0)) if is_acc else min(0.72, ink + 0.34*(1-l0))
            seg.append(f'<path d="{d_of(sel)}" fill-opacity="{o:.2f}"/>')
        out.append(f'<g class="{cls}">' + "".join(seg) + '</g>')
    return "".join(out)


def leader(tx, ty, px, py, text):
    return (f'<line class="ln-t" x1="{tx+6}" y1="{ty-4}" x2="{px}" y2="{py}"/>'
            f'<circle class="fhot" cx="{px}" cy="{py}" r="3.5"/>'
            f'<text class="ta" x="{tx}" y="{ty}" text-anchor="end">{text}</text>')


WORK = [math.radians(v) for v in (0, 56, 0, 67, 0, -28, 0)] + [0.0, 0.0]
ZERO = [0.0]*9
W_PARTS, Z_PARTS = assemble(WORK), assemble(ZERO)
VW = View(15, -60).fit(W_PARTS, 52, 150, 660, 452)
VZ = View(6, -60).fit(Z_PARTS, 790, 150, 872, 470)

ntri = sum(len(t) for _, t in Z_PARTS)
body = f'''
  <text class="tb" x="40" y="34">조립품 — 부품 145점 · 링크 10개 · 관절 9축</text>
  <text class="tm" x="40" y="56">파라메트릭 근사가 아니라 부품 STL 을 조립한 결과다. 카트리지 4사이즈 · 듀얼 소켓 3개 · CFRP 튜브 2본 · 캠 2개 · 마이크로 스테이지 2축,</text>
  <text class="tm" x="40" y="74">그리고 사용자 STEP 을 직접 테셀레이트한 K2655-2. 도면은 URDF 충돌체와 같은 간이 메시({ntri:,} 삼각형)를 쓴다.</text>

  <text class="ta" x="40" y="112">작업 자세 — J2 56° · J4 67° · J6 −28°</text>
  <text class="tm" x="40" y="132">노즐이 수평에서 65° 아래. 어깨→TCP 1,105 mm 로 사용 반경 1,246 안쪽이다.</text>
  {draw(W_PARTS, VW)}

  <line class="ln-t" x1="712" y1="86" x2="712" y2="500"/>

  <text class="ta" x="752" y="112">관절 영점</text>
  <text class="ta" x="752" y="96"> — 완전 신장</text>
  <text class="tm" x="752" y="132">URDF 의 모든 관절값이 0. 전고 1,486 mm.</text>
  {draw(Z_PARTS, VZ)}
'''

F0 = BC.fk(ZERO)
for key, z, txt in [("J1", 0.0, "J1 베이스 요 — 카트리지 A"),
                    ("J2", BC.L1, "J2 어깨 피치 — 소켓 S1 (카트리지 A ×2)"),
                    ("J34", BC.L1 + BC.L2 - BC.J3_Z / 2,
                     "J3 상완 롤 + J4 팔꿈치 피치 — 소켓 S2"),
                    ("J56", BC.L1 + BC.L2 + BC.L3 - BC.J5_Z / 2,
                     "J5 전완 롤 + J6 손목 피치 — 소켓 S3"),
                    ("TCP", BC.L1 + BC.L2 + BC.L3 + 400.9, "토치 TCP · K2655-2")]:
    px, py = VZ.to2d(np.array([77.6 if key == "TCP" else 0.0, 0.0, z]))
    body += leader(1040, py + 4, px + 8, py, txt)

B["Z_3D모델"] = {"vb": "0 0 1080 512", "body": body}
json.dump(B, open(os.path.join(HERE, "_bodies3.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f'Z_3D모델: {len(body):,} chars · {ntri:,} tri')
