#!/usr/bin/env python3
"""3D 모델을 문서용 벡터 도면(Z)으로 투영해 _bodies3.json 에 넣는다.

capture_arm_description/scripts/gen_meshes.py 의 형상을 그대로 읽어 직교
투영하고, 링크를 깊이 순으로 칠한다. 래스터 이미지를 붙이지 않는 이유는
문서 전체가 테마 토큰을 따라야 하기 때문이다 — 면은 --panel 불투명으로
깔고 그 위에 --ink 를 램버트 계수만큼 덮으므로 다크 모드에서도 읽힌다.

면마다 불투명 바탕을 먼저 깔아야 뒤 면이 비치지 않는다. 투명 폴리곤만
쌓으면 X-레이가 된다.
"""
import json, math, os, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(WS, "src", "capture_arm_description", "scripts"))
import gen_meshes as G                                            # noqa: E402

G.set_segments(16)                       # 도면용 저폴리
B = json.load(open(os.path.join(HERE, "_bodies3.json"), encoding="utf-8"))

# 링크 재질 — ink 를 얼마나 더 덮을지, accent 를 쓸지
MAT = {"base": (0.06, False), "link1": (0.06, False), "link2": (0.10, False),
       "link3": (0.30, False), "link4": (0.10, False), "link5": (0.30, False),
       "link6": (0.10, False), "link7": (0.00, True), "micro_x": (0.00, True),
       "micro_y": (0.20, False)}


class View:
    def __init__(self, elev, azim):
        e, a = math.radians(elev), math.radians(azim)
        self.f = np.array([math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e)])
        r = np.cross(self.f, np.array([0, 0, 1.0])); r /= np.linalg.norm(r)
        self.r, self.u = r, np.cross(r, self.f)
        self.cx = self.cy = 0.0
        self.s = 1.0
        self.light = self.f*0.5 + self.u*0.72 + self.r*0.48
        self.light /= np.linalg.norm(self.light)

    def fit(self, parts, x0, y0, x1, y1):
        """투영 결과가 주어진 상자에 꽉 차도록 축척·중심을 잡는다."""
        p = np.vstack([t.reshape(-1, 3) for _, t in parts])
        uu, vv = p @ self.r, -(p @ self.u)
        self.s = min((x1-x0)/(uu.max()-uu.min()), (y1-y0)/(vv.max()-vv.min()))
        self.cx = (x0+x1)/2 - (uu.min()+uu.max())/2*self.s
        self.cy = (y0+y1)/2 - (vv.min()+vv.max())/2*self.s
        return self

    def to2d(self, p):
        return (float(p @ self.r)*self.s + self.cx, self.cy + float(-(p @ self.u))*self.s)


def draw(parts, V):
    """링크는 깊이 순, 링크 안에서는 뒷면 제거로 앞 껍질만 남는다."""
    order = sorted(parts, key=lambda kv: -float(kv[1].reshape(-1, 3).mean(0) @ V.f))
    out = []
    for name, tri in order:
        ink, is_acc = MAT.get(name, (0.15, False))
        nrm = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
        ln = np.linalg.norm(nrm, axis=1)
        keep = ln > 1e-12
        nrm[keep] /= ln[keep, None]
        front = keep & (nrm @ V.f < 0)
        faces = []
        for t, n in zip(tri[front], nrm[front]):
            u = (t @ V.r)*V.s + V.cx
            v = V.cy - (t @ V.u)*V.s
            faces.append((float(t.mean(0) @ V.f), np.column_stack([u, v]),
                          max(0.0, float(-n @ V.light))))
        faces.sort(key=lambda f: -f[0])
        pts = [" ".join(f"{x:.0f},{y:.0f}" for x, y in poly) for _, poly, _ in faces]
        # ① 불투명 바탕 — 뒤가 비치지 않게
        out.append('<g class="m-b">'
                   + "".join(f'<polygon points="{p}"/>' for p in pts) + '</g>')
        # ② 램버트 음영. fi·facc 는 _css.txt 와 _render.py 양쪽에 있는 클래스다.
        sh = []
        for (_, _, lam), p in zip(faces, pts):
            o = (0.16 + 0.44*(1-lam)) if is_acc else min(0.72, ink + 0.34*(1-lam))
            sh.append(f'<polygon points="{p}" fill-opacity="{o:.2f}"/>')
        out.append(f'<g class="{"facc" if is_acc else "fi"}">' + "".join(sh) + '</g>')
    return "".join(out)


def leader(tx, ty, px, py, text):
    return (f'<line class="ln-t" x1="{tx+6}" y1="{ty-4}" x2="{px}" y2="{py}"/>'
            f'<circle class="fhot" cx="{px}" cy="{py}" r="3.5"/>'
            f'<text class="ta" x="{tx}" y="{ty}" text-anchor="end">{text}</text>')


WORK = [math.radians(v) for v in (0, 56, 0, 67, 0, -28, 0)] + [0.0, 0.0]
ZERO = [0.0]*9
W_PARTS, Z_PARTS = G.assemble(WORK), G.assemble(ZERO)
VW = View(15, -60).fit(W_PARTS, 52, 150, 660, 452)
VZ = View(6, -60).fit(Z_PARTS, 790, 150, 872, 470)

body = f'''
  <text class="tb" x="40" y="34">3D 모델 — 링크 10개 · 관절 9축</text>
  <text class="tm" x="40" y="56">scripts/gen_meshes.py 가 §3 확정 치수와 K2655-2 실측 형상에서 파라메트릭으로 만든 메시를 그대로 직교 투영했다. 도면용이라 원통 분할 수만 48 → 16 으로 낮췄다.</text>

  <text class="ta" x="40" y="96">작업 자세 — J2 56° · J4 67° · J6 −28°</text>
  <text class="tm" x="40" y="116">노즐이 수평에서 65° 아래. 어깨→TCP 1,105 mm 로 사용 반경 1,246 안쪽이다.</text>
  {draw(W_PARTS, VW)}

  <line class="ln-t" x1="712" y1="86" x2="712" y2="500"/>

  <text class="ta" x="752" y="96">관절 영점 — 완전 신장</text>
  <text class="tm" x="752" y="116">URDF 의 모든 관절값이 0. 전고 1,486 mm.</text>
  {draw(Z_PARTS, VZ)}
'''

for key, z, txt in [("J1", 0.0, "J1 베이스 요"), ("J2", G.L1, "J2 어깨 피치"),
                    ("J4", G.L1+G.L2, "J4 팔꿈치 피치"),
                    ("J6", G.L1+G.L2+G.L3, "J6 손목 · 구면 3축"),
                    ("TCP", G.L1+G.L2+G.L3+0.4009, "토치 TCP")]:
    px, py = VZ.to2d(np.array([0.0776 if key == "TCP" else 0.0, 0.0, z]))
    body += leader(1040, py+4, px+8, py, txt)

B["Z_3D모델"] = {"vb": "0 0 1080 512", "body": body}
json.dump(B, open(os.path.join(HERE, "_bodies3.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f'Z_3D모델: {len(body):,} chars')
