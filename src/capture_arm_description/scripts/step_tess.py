#!/usr/bin/env python3
"""AP203 STEP B-rep 를 삼각형 메시로 테셀레이트한다.

이 리포에는 CAD 커널이 없다(OCC·FreeCAD·gmsh 전무). 그런데 페이로드인
docs/K2655-2.STEP 는 사용자가 준 실물 형상이고 "파일 그대로 쓰라"는
요구가 있다. 그래서 이 파일에 실제로 들어 있는 면 종류만 다루는 최소
테셀레이터를 직접 만들었다.

  면: PLANE · CYLINDRICAL · CONICAL · TOROIDAL · SPHERICAL · B_SPLINE
  선: LINE · CIRCLE · B_SPLINE_CURVE_WITH_KNOTS

절차는 면마다 ① 경계 EDGE_LOOP 를 3D 로 촘촘히 샘플 → ② 그 점들을 면의
매개변수 (u,v) 로 역사상 → ③ 2D 에서 구멍까지 포함해 귀자르기 삼각화 →
④ 3D 현(chord) 오차가 tol 을 넘는 삼각형을 uv 중점 분할로 재귀 세분 →
⑤ same_sense 로 법선 방향 결정. ④ 덕분에 구·토러스도 매끈하게 나온다.

주기 면(원통·원뿔·구·토러스)은 u 가 2π 에서 되감기므로 경계를 따라가며
언랩하고, 구멍 루프는 바깥 루프의 u 구간으로 2π 배수만큼 밀어 맞춘다.

  python3 step_tess.py IN.STEP OUT.stl [--tol 0.3] [--scale 0.001]
"""
import argparse
import math
import os
import re
import struct
import sys

import numpy as np

# ── 파서 ──────────────────────────────────────────────────────────
_NUM = re.compile(r'^[-+]?(\d+\.?\d*([eE][-+]?\d+)?|\.\d+([eE][-+]?\d+)?)$')


def split_top(s):
    """최상위 콤마로만 자른다 (괄호·따옴표 안은 건너뛴다)."""
    out, d, q, cur = [], 0, False, []
    for ch in s:
        if q:
            cur.append(ch)
            if ch == "'":
                q = False
            continue
        if ch == "'":
            q = True; cur.append(ch); continue
        if ch == '(':
            d += 1
        elif ch == ')':
            d -= 1
        if ch == ',' and d == 0:
            out.append(''.join(cur).strip()); cur = []
        else:
            cur.append(ch)
    if cur:
        out.append(''.join(cur).strip())
    return out


def parse_arg(a):
    a = a.strip()
    if not a:
        return None
    if a.startswith('#'):
        return ('#', int(a[1:]))
    if a.startswith("'"):
        return a[1:-1]
    if a.startswith('('):
        return [parse_arg(x) for x in split_top(a[1:-1])]
    if a.startswith('.') and a.endswith('.'):
        return a
    if a in ('*', '$'):
        return a
    if _NUM.match(a):
        return float(a)
    return a


def split_complex(rhs):
    """`( A ( ) B ( .. ) .. )` 복합 인스턴스를 {서브타입: [args]} 로."""
    body = rhs[1:rhs.rindex(')')]
    out, i = {}, 0
    while i < len(body):
        m = re.compile(r'\s*([A-Z_0-9]+)\s*\(').match(body, i)
        if not m:
            break
        d, j, q = 1, m.end(), False
        while j < len(body) and d:
            c = body[j]
            if q:
                q = c != "'"
            elif c == "'":
                q = True
            elif c == '(':
                d += 1
            elif c == ')':
                d -= 1
            j += 1
        out[m.group(1)] = [parse_arg(x) for x in split_top(body[m.end():j-1])]
        i = j
    return out


def load_step(path):
    """#id -> (TYPE, [args]). 복합 인스턴스는 ('#CX', {서브타입: args})."""
    txt = open(path, encoding='utf-8', errors='replace').read()
    txt = txt[txt.index('DATA;')+5:]
    ent, buf, q = {}, [], False
    stmts = []
    for ch in txt:
        if ch == "'":
            q = not q
        if ch == ';' and not q:
            stmts.append(''.join(buf)); buf = []
        else:
            buf.append(ch)
    for st in stmts:
        st = st.strip().replace('\n', ' ')
        if not st.startswith('#'):
            continue
        eq = st.index('=')
        eid = int(st[1:eq].strip())
        rhs = st[eq+1:].strip()
        if rhs.startswith('('):
            ent[eid] = ('#CX', split_complex(rhs))
            continue
        p = rhs.index('(')
        typ = rhs[:p].strip()
        ent[eid] = (typ, [parse_arg(x) for x in split_top(rhs[p+1:rhs.rindex(')')])])
    return ent


class Step:
    def __init__(self, path):
        self.e = load_step(path)
        self._cache = {}

    def t(self, ref):
        return self.e[ref[1]][0] if isinstance(ref, tuple) else None

    def a(self, ref):
        return self.e[ref[1]][1]

    def pt(self, ref):
        return np.array(self.a(ref)[1], float)

    def dr(self, ref):
        v = np.array(self.a(ref)[1], float)
        return v/np.linalg.norm(v)

    def nurbs_c(self, ref):
        """유리 B-스플라인 곡선 -> (차수, 동차좌표 제어점, 노트벡터)."""
        cx = self.a(ref)
        deg = int(cx['B_SPLINE_CURVE'][0])
        pts = [self.pt(r) for r in cx['B_SPLINE_CURVE'][1]]
        w = cx.get('RATIONAL_B_SPLINE_CURVE', [[1.0]*len(pts)])[0]
        kv = knot_vector(cx['B_SPLINE_CURVE_WITH_KNOTS'][0],
                         cx['B_SPLINE_CURVE_WITH_KNOTS'][1])
        h = [np.array([p[0]*ww, p[1]*ww, p[2]*ww, ww]) for p, ww in zip(pts, w)]
        return deg, h, kv

    def nurbs_s(self, ref):
        """유리 B-스플라인 면 -> (u차수, v차수, 동차 제어망, u노트, v노트)."""
        cx = self.a(ref)
        b = cx['B_SPLINE_SURFACE']
        du, dv = int(b[0]), int(b[1])
        grid = [[self.pt(r) for r in row] for row in b[2]]
        w = cx.get('RATIONAL_B_SPLINE_SURFACE',
                   [[[1.0]*len(grid[0]) for _ in grid]])[0]
        k = cx['B_SPLINE_SURFACE_WITH_KNOTS']
        h = [[np.array([p[0]*ww, p[1]*ww, p[2]*ww, ww]) for p, ww in zip(row, wr)]
             for row, wr in zip(grid, w)]
        return du, dv, h, knot_vector(k[0], k[2]), knot_vector(k[1], k[3])

    def frame(self, ref):
        """AXIS2_PLACEMENT_3D -> (원점, x, y, z)."""
        k = ('f', ref[1])
        if k in self._cache:
            return self._cache[k]
        args = self.a(ref)
        o = self.pt(args[1])
        z = self.dr(args[2]) if args[2] != '$' else np.array([0., 0., 1.])
        if args[3] != '$':
            x = self.dr(args[3])
            x = x - (x @ z)*z
            x /= np.linalg.norm(x)
        else:
            t = np.array([1., 0., 0.]) if abs(z[0]) < .9 else np.array([0., 1., 0.])
            x = np.cross(t, z); x /= np.linalg.norm(x)
        r = (o, x, np.cross(z, x), z)
        self._cache[k] = r
        return r


# ── B-스플라인 ────────────────────────────────────────────────────
def knot_vector(mults, knots):
    kv = []
    for m, k in zip(mults, knots):
        kv += [k]*int(m)
    return np.array(kv, float)


def find_span(n, p, kv, u):
    if u >= kv[n+1]:
        return n
    if u <= kv[p]:
        return p
    lo, hi = p, n+1
    m = (lo+hi)//2
    while u < kv[m] or u >= kv[m+1]:
        if u < kv[m]:
            hi = m
        else:
            lo = m
        m = (lo+hi)//2
    return m


def basis_funs(span, u, p, kv):
    """Cox-de Boor 기저 N[0..p]. 면 평가를 벡터화하려고 따로 뽑았다."""
    N = np.zeros(p+1); N[0] = 1.0
    left = np.zeros(p+1); right = np.zeros(p+1)
    for j in range(1, p+1):
        left[j] = u - kv[span+1-j]
        right[j] = kv[span+j] - u
        saved = 0.0
        for r in range(j):
            den = right[r+1] + left[j-r]
            tmp = 0.0 if den == 0 else N[r]/den
            N[r] = saved + right[r+1]*tmp
            saved = left[j-r]*tmp
        N[j] = saved
    return N


def de_boor(p, kv, ctrl, u):
    n = len(ctrl)-1
    u = min(max(u, kv[p]), kv[n+1])
    k = p
    while k < n and u >= kv[k+1]:
        k += 1
    d = [np.array(ctrl[j+k-p], float) for j in range(p+1)]
    for r in range(1, p+1):
        for j in range(p, r-1, -1):
            den = kv[j+1+k-r] - kv[j+k-p]
            a = 0.0 if den == 0 else (u - kv[j+k-p])/den
            d[j] = (1-a)*d[j-1] + a*d[j]
    return d[p]


# ── 곡선 샘플 ─────────────────────────────────────────────────────
def sample_curve(S, cref, p0, p1, tol):
    """cref 를 p0 → p1 구간에서 3D 점열로. 양 끝은 p0, p1 을 그대로 쓴다."""
    typ = S.t(cref)
    args = S.a(cref)
    if typ == 'LINE':
        return [p0, p1]
    if typ == 'CIRCLE':
        o, x, y, z = S.frame(args[1])
        R = float(args[2])
        a0 = math.atan2((p0-o) @ y, (p0-o) @ x)
        a1 = math.atan2((p1-o) @ y, (p1-o) @ x)
        d = a1 - a0
        while d <= 1e-9:
            d += 2*math.pi                       # 반시계(면 방향은 호출부가 뒤집는다)
        step = 2*math.acos(max(-1., min(1., 1-0.5*tol/R))) if R > tol else 1.0
        n = max(int(math.ceil(d/max(1e-6, step))),      # 현 오차 기준
                int(math.ceil(d/(2*math.pi)*32)), 3)    # 한 바퀴 최소 32
        n = min(n, 220)
        return [o + R*(math.cos(a0+d*i/n)*x + math.sin(a0+d*i/n)*y) for i in range(n+1)]
    if typ in ('B_SPLINE_CURVE_WITH_KNOTS', '#CX'):
        if typ == '#CX':
            p, ctrl, kv = S.nurbs_c(cref)
        else:
            p = int(args[1])
            ctrl = [np.append(S.pt(r), 1.0) for r in args[2]]
            kv = knot_vector(args[6], args[7])
        L = sum(float(np.linalg.norm(ctrl[i+1][:3]/ctrl[i+1][3] - ctrl[i][:3]/ctrl[i][3]))
                for i in range(len(ctrl)-1))
        n = min(96, max(6, int(math.ceil(L/max(tol, 0.05)))))
        us = np.linspace(kv[p], kv[len(ctrl)], n+1)
        pts = [(lambda h: h[:3]/h[3])(de_boor(p, kv, ctrl, u)) for u in us]
        if np.linalg.norm(pts[0]-p0) > np.linalg.norm(pts[-1]-p0):
            pts.reverse()
        pts[0], pts[-1] = p0, p1
        return pts
    raise KeyError(typ)


# ── 면 ────────────────────────────────────────────────────────────
class Surf:
    """(u,v) ↔ 3D. inv 는 역사상, ev 는 평가, per 는 u 주기 여부."""

    def __init__(self, S, ref):
        sref = ref
        self.typ = S.t(ref)
        args = S.a(ref) if self.typ != '#CX' else []
        self.per = self.typ in ('CYLINDRICAL_SURFACE', 'CONICAL_SURFACE',
                                'TOROIDAL_SURFACE', 'SPHERICAL_SURFACE')
        self.spl = self.typ in ('B_SPLINE_SURFACE_WITH_KNOTS', '#CX')
        if not self.spl:
            self.o, self.x, self.y, self.z = S.frame(args[1])
        if self.typ == 'CYLINDRICAL_SURFACE':
            self.R = float(args[2])
        elif self.typ == 'CONICAL_SURFACE':
            self.R, self.ang = float(args[2]), float(args[3])
        elif self.typ == 'TOROIDAL_SURFACE':
            self.R1, self.R2 = float(args[2]), float(args[3])
        elif self.typ == 'SPHERICAL_SURFACE':
            self.R = float(args[2])
        elif self.spl:
            if self.typ == '#CX':
                self.du, self.dv, self.ctrl, self.ku, self.kv = S.nurbs_s(sref)
            else:
                self.du, self.dv = int(args[1]), int(args[2])
                self.ctrl = [[np.append(S.pt(r), 1.0) for r in row] for row in args[3]]
                self.ku = knot_vector(args[8], args[10])
                self.kv = knot_vector(args[9], args[11])
            self.P = np.array(self.ctrl, float)        # (nu, nv, 4) 동차
            self._grid()

    # -- B-스플라인 면은 역사상이 닫힌 식이 없어 격자 최근접 + 국소 정련
    def _grid(self):
        nu, nv = 56, 56
        self._us = np.linspace(self.ku[self.du], self.ku[self.P.shape[0]], nu)
        self._vs = np.linspace(self.kv[self.dv], self.kv[self.P.shape[1]], nv)
        self._P3 = np.array([[self.ev(u, v) for v in self._vs] for u in self._us])

    def ev(self, u, v):
        if self.typ == 'PLANE':
            return self.o + u*self.x + v*self.y
        if self.typ == 'CYLINDRICAL_SURFACE':
            return self.o + self.R*(math.cos(u)*self.x + math.sin(u)*self.y) + v*self.z
        if self.typ == 'CONICAL_SURFACE':
            r = self.R + v*math.tan(self.ang)
            return self.o + r*(math.cos(u)*self.x + math.sin(u)*self.y) + v*self.z
        if self.typ == 'SPHERICAL_SURFACE':
            return self.o + self.R*math.cos(v)*(math.cos(u)*self.x + math.sin(u)*self.y) \
                + self.R*math.sin(v)*self.z
        if self.typ == 'TOROIDAL_SURFACE':
            r = self.R1 + self.R2*math.cos(v)
            return self.o + r*(math.cos(u)*self.x + math.sin(u)*self.y) \
                + self.R2*math.sin(v)*self.z
        su = find_span(self.P.shape[0]-1, self.du, self.ku, u)
        sv = find_span(self.P.shape[1]-1, self.dv, self.kv, v)
        Nu = basis_funs(su, u, self.du, self.ku)
        Nv = basis_funs(sv, v, self.dv, self.kv)
        blk = self.P[su-self.du:su+1, sv-self.dv:sv+1]
        h = np.einsum('i,ijk,j->k', Nu, blk, Nv)
        return h[:3]/h[3]

    def inv(self, p):
        if self.spl:
            return self._inv_spl(p)
        d = p - self.o
        px, py, pz = d @ self.x, d @ self.y, d @ self.z
        if self.typ == 'PLANE':
            return px, py
        if self.typ in ('CYLINDRICAL_SURFACE', 'CONICAL_SURFACE'):
            return math.atan2(py, px), pz
        if self.typ == 'SPHERICAL_SURFACE':
            return math.atan2(py, px), math.asin(max(-1, min(1, pz/self.R)))
        if self.typ == 'TOROIDAL_SURFACE':
            return math.atan2(py, px), math.atan2(pz, math.hypot(px, py)-self.R1)
        raise KeyError(self.typ)

    def _inv_spl(self, p):
        q = self._P3.reshape(-1, 3)
        i = int(np.argmin(((q-p)**2).sum(1)))
        iu, iv = divmod(i, len(self._vs))
        u, v = self._us[iu], self._vs[iv]
        hu = (self._us[1]-self._us[0])*.8
        hv = (self._vs[1]-self._vs[0])*.8
        for _ in range(14):                        # 좌표하강 국소 정련
            best = (np.linalg.norm(self.ev(u, v)-p), u, v)
            for du_ in (-hu, 0, hu):
                for dv_ in (-hv, 0, hv):
                    c = np.linalg.norm(self.ev(u+du_, v+dv_)-p)
                    if c < best[0]:
                        best = (c, u+du_, v+dv_)
            _, u, v = best
            hu, hv = hu*.62, hv*.62
        return u, v

    def normal_sign_uv(self, u, v):
        """(∂u × ∂v) 방향이 3D 에서 어느 쪽인지 — 삼각형 뒤집기 판정용."""
        h = 1e-5
        su = (self.ev(u+h, v) - self.ev(u-h, v))
        sv = (self.ev(u, v+h) - self.ev(u, v-h))
        n = np.cross(su, sv)
        ln = np.linalg.norm(n)
        return n/ln if ln > 1e-12 else np.array([0., 0., 1.])


# ── 2D 귀자르기 (구멍은 다리 놓아 합친다) ─────────────────────────
def area2(poly):
    a = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i+1) % len(poly)]
        a += x0*y1 - x1*y0
    return a/2


def merge_hole(outer, hole):
    """구멍의 최우측 점에서 바깥 루프로 다리를 놓아 하나의 단순 다각형으로."""
    hi = max(range(len(hole)), key=lambda i: hole[i][0])
    hx, hy = hole[hi]
    best, bi = None, -1
    for i, (ox, oy) in enumerate(outer):
        if ox < hx:
            continue
        d = (ox-hx)**2 + (oy-hy)**2
        if best is None or d < best:
            best, bi = d, i
    if bi < 0:
        bi = max(range(len(outer)), key=lambda i: outer[i][0])
    return (outer[:bi+1] + hole[hi:] + hole[:hi+1] + outer[bi:])


def ear_clip(poly, lim=6000):
    n = len(poly)
    if n < 3:
        return []
    idx = list(range(n))
    if area2(poly) < 0:
        idx.reverse()
    tris, guard = [], 0
    while len(idx) > 3 and guard < lim:
        guard += 1
        done = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[k-1], idx[k], idx[(k+1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            cr = (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
            if cr <= 0:
                continue
            bad = False
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                p = poly[j]
                d1 = (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])
                d2 = (c[0]-b[0])*(p[1]-b[1]) - (c[1]-b[1])*(p[0]-b[0])
                d3 = (a[0]-c[0])*(p[1]-c[1]) - (a[1]-c[1])*(p[0]-c[0])
                if d1 >= 0 and d2 >= 0 and d3 >= 0:
                    bad = True
                    break
            if bad:
                continue
            tris.append((i0, i1, i2))
            idx.pop(k)
            done = True
            break
        if not done:                              # 막히면 남은 것을 부채꼴로
            break
    if len(idx) >= 3:
        for k in range(1, len(idx)-1):
            tris.append((idx[0], idx[k], idx[k+1]))
    return tris


SURF_CACHE = {}


def _k(uv):
    return (round(float(uv[0]), 9), round(float(uv[1]), 9))


# ── 면 하나 테셀레이트 ────────────────────────────────────────────
def tess_face(S, fref, tol):
    typ_args = S.a(fref)
    bounds, sref, same = typ_args[1], typ_args[2], typ_args[3] == '.T.'
    surf = SURF_CACHE.get(sref[1])
    if surf is None:
        surf = SURF_CACHE[sref[1]] = Surf(S, sref)

    loops = []
    for b in bounds:
        bt, ba = S.e[b[1]]
        loop_ref, b_or = ba[1], ba[2] == '.T.'
        edges = S.a(loop_ref)[1]
        pts = []
        for oe in edges:
            oa = S.a(oe)
            ec, o_or = oa[3], oa[4] == '.T.'
            ea = S.a(ec)
            v0 = S.pt(S.a(ea[1])[1])
            v1 = S.pt(S.a(ea[2])[1])
            e_or = ea[4] == '.T.'
            fwd = (o_or == e_or)
            a, bb = (v0, v1) if e_or else (v1, v0)
            seg = sample_curve(S, ea[3], a, bb, tol)
            if not fwd:
                seg = seg[::-1]
            if pts and np.linalg.norm(seg[0]-pts[-1]) < 1e-7:
                seg = seg[1:]
            pts += seg
        if len(pts) > 1 and np.linalg.norm(pts[0]-pts[-1]) < 1e-7:
            pts = pts[:-1]
        if len(pts) >= 3:
            loops.append((pts, bt == 'FACE_OUTER_BOUND' or len(loops) == 0, b_or))

    if not loops:
        return []
    loops.sort(key=lambda L: not L[1])

    # 3D → uv, 주기면 언랩
    uvs, orig = [], {}
    for pts, _, _ in loops:
        uv = [list(surf.inv(p)) for p in pts]
        if surf.per:
            for i in range(1, len(uv)):
                while uv[i][0] - uv[i-1][0] > math.pi:
                    uv[i][0] -= 2*math.pi
                while uv[i][0] - uv[i-1][0] < -math.pi:
                    uv[i][0] += 2*math.pi
        uvs.append(uv)
        for q, p3 in zip(uv, pts):
            orig[_k(q)] = p3
    if surf.per and len(uvs) > 1:
        lo = min(p[0] for p in uvs[0]); hi = max(p[0] for p in uvs[0])
        mid = (lo+hi)/2
        for uv in uvs[1:]:
            c = sum(p[0] for p in uv)/len(uv)
            k = round((mid-c)/(2*math.pi))
            if k:
                for q in uv:
                    p3 = orig.get(_k(q))
                    q[0] += 2*math.pi*k
                    if p3 is not None:
                        orig[_k(q)] = p3

    poly = [tuple(p) for p in uvs[0]]
    if area2(poly) < 0:
        poly = poly[::-1]
    for uv in uvs[1:]:
        h = [tuple(p) for p in uv]
        if area2(h) > 0:
            h = h[::-1]
        poly = merge_hole(poly, h)

    tris_i = ear_clip(poly)
    tri_uv = [(np.array(poly[a]), np.array(poly[b]), np.array(poly[c]))
              for a, b, c in tris_i]
    # 다각형 변(트리밍 곡선 + 구멍 다리)은 얼린다. 여기를 쪼개면 이웃 면은
    # 여전히 현이라 틈이 생기고 솔리드가 물이 샌다.
    frozen = set()
    for i in range(len(poly)):
        a, b = poly[i], poly[(i+1) % len(poly)]
        frozen.add(frozenset((_k(a), _k(b))))

    # 현 오차가 크면 uv 중점 분할 (구·토러스·스플라인용)
    if surf.typ != 'PLANE':
        # 현 오차가 큰 변만 이등분한다. 4분할은 원통처럼 한 방향으로만
        # 휜 면에서 필요 없는 삼각형을 4배씩 찍어낸다.
        cache = {}

        def P(uv):
            k = (round(uv[0], 9), round(uv[1], 9))
            if k not in cache:
                cache[k] = surf.ev(*uv)
            return cache[k]

        work, out, budget = list(tri_uv), [], 400
        while work:
            t = work.pop()
            if len(out) + len(work) >= budget:
                out.append(t)
                continue
            worst, wi = 0.0, -1
            for i in range(3):
                a, b = t[(i+1) % 3], t[(i+2) % 3]
                if frozenset((_k(a), _k(b))) in frozen:
                    continue
                sag = np.linalg.norm(P((a+b)/2) - (P(a)+P(b))/2)
                if sag > worst:
                    worst, wi = sag, i
            if worst > tol:
                a, b = t[(wi+1) % 3], t[(wi+2) % 3]
                m = (a+b)/2
                work += [(t[wi], a, m), (t[wi], m, b)]
            else:
                out.append(t)
        tri_uv = out

    # same_sense 는 셸마다 일관되지 않게 쓰인 흔적이 있다(솔리드별로 부호가
    # 갈린다). 그래서 면 단위 방향은 여기서 잠정으로 두고, 최종 방향은
    # tess_solids() 가 셸의 부호 있는 부피로 확정한다 — 위상이 이미 안다.
    flip = not same
    tris = []
    for t in tri_uv:
        p = [orig.get(_k(uv)) if _k(uv) in orig else surf.ev(*uv) for uv in t]
        if flip:
            p = [p[0], p[2], p[1]]
        tris.append(p)
    return tris


def write_stl(path, tris, header=b'step_tess'):
    v = np.asarray(tris, dtype='<f4')
    n = np.cross(v[:, 1]-v[:, 0], v[:, 2]-v[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.divide(n, ln, out=np.zeros_like(n), where=ln > 0).astype('<f4')
    with open(path, 'wb') as f:
        f.write(header.ljust(80, b' ')[:80])
        f.write(struct.pack('<I', len(v)))
        for k in range(len(v)):
            f.write(n[k].tobytes() + v[k].tobytes() + b'\x00\x00')


def tess_solids(S, tol):
    """솔리드/셸 단위로 테셀레이트하고 방향을 부피 부호로 확정한다.

    돌려주는 값은 [(라벨, 삼각형, 부피 mm^3)]. 바깥 셸은 부피가 양수,
    보이드(속빈 구멍)는 음수가 되도록 뒤집는다.
    """
    def shell_faces(ref):
        t = S.t(ref)
        if t == 'ORIENTED_CLOSED_SHELL':
            return shell_faces(S.a(ref)[2])
        return [r for r in S.a(ref)[1]]

    def tess_shell(ref):
        tris = []
        for f in shell_faces(ref):
            tris += tess_face(S, f, tol)
        a = np.array(tris, float)
        v = float(np.einsum('ij,ij->i', a[:, 0], np.cross(a[:, 1], a[:, 2])).sum()/6)
        return a, v

    out = []
    for eid, (typ, args) in sorted(S.e.items()):
        if typ not in ('MANIFOLD_SOLID_BREP', 'BREP_WITH_VOIDS'):
            continue
        a, v = tess_shell(args[1])
        if v < 0:                                  # 바깥 껍질은 양수여야 한다
            a, v = a[:, [0, 2, 1], :], -v
        tot = v
        parts = [a]
        if typ == 'BREP_WITH_VOIDS':
            for vd in args[2]:
                b, w = tess_shell(vd)
                if w > 0:                          # 보이드는 안쪽을 향한다
                    b, w = b[:, [0, 2, 1], :], -w
                parts.append(b)
                tot += w
        out.append((f'#{eid} {typ}', np.vstack(parts), tot))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--tol', type=float, default=0.30, help='현 오차 [파일 단위]')
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--split', metavar='DIR', help='솔리드별 STL 도 따로 쓴다')
    args = ap.parse_args()

    S = Step(args.src)
    nf = sum(1 for e in S.e.values() if e[0] == 'ADVANCED_FACE')
    print(f'  ADVANCED_FACE {nf}개')
    solids = tess_solids(S, args.tol)
    tot = 0.0
    for k, (label, a, v) in enumerate(solids):
        lo, hi = a.reshape(-1, 3).min(0), a.reshape(-1, 3).max(0)
        print(f'    {label:32s} {len(a):7d} tri  {v/1000:8.2f} cm3  '
              f'크기 {np.round(hi-lo, 1)}  중심 {np.round((lo+hi)/2, 1)}')
        tot += v
        if args.split:
            os.makedirs(args.split, exist_ok=True)
            write_stl(os.path.join(args.split, f'solid{k+1}.stl'), a*args.scale)
    a = np.vstack([x for _, x, _ in solids])*args.scale
    write_stl(args.dst, a)
    lo, hi = a.reshape(-1, 3).min(0), a.reshape(-1, 3).max(0)
    print(f'  {args.dst}  {len(a)} tri  체적 {tot/1000:.2f} cm3  '
          f'bbox {np.round(lo,3)} .. {np.round(hi,3)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
