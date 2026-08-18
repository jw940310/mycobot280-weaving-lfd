#!/usr/bin/env python3
"""출력 파트 STL 을 읽어 부피·경계상자·수밀성·질량을 보고한다.

슬라이서를 열지 않고도 무게 예산(≤150 g)을 검증하려고 만든 스크립트.
셸 두께를 실제로 모델링해 두었으므로 STL 부피 ≈ 압출량으로 봐도 된다
(인필 0 %, 완전 채움 영역만 제외).

    python3 scripts/stl_report.py stl/*.stl
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np

DENSITY = {"PLA": 1.24, "PETG": 1.27, "ABS": 1.04}  # g/cm^3


def load_stl(path: Path) -> np.ndarray:
    """이진/ASCII STL 을 (n, 3, 3) 삼각형 배열로 읽는다."""
    raw = path.read_bytes()
    if raw[:5].lower() == b"solid" and b"facet" in raw[:512]:
        verts = [
            [float(x) for x in line.split()[1:4]]
            for line in raw.decode("ascii", "replace").splitlines()
            if line.strip().startswith("vertex")
        ]
        return np.asarray(verts, dtype=np.float64).reshape(-1, 3, 3)

    if len(raw) < 84:                     # OpenSCAD 는 빈 결과를 짧은 파일로 쓴다
        return np.empty((0, 3, 3), dtype=np.float64)
    (count,) = struct.unpack("<I", raw[80:84])
    data = np.frombuffer(raw, dtype=np.uint8, count=count * 50, offset=84)
    data = data.reshape(count, 50)[:, 12:48].copy()
    return data.view("<f4").reshape(count, 3, 3).astype(np.float64)


def volume_mm3(tris: np.ndarray) -> float:
    """부호 있는 사면체 부피 합 (닫힌 메시면 실제 부피)."""
    if len(tris) == 0:
        return 0.0
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    return float(np.abs(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0))


def is_watertight(tris: np.ndarray) -> tuple[bool, int]:
    """모든 에지가 정확히 두 번 쓰였는지 검사.

    STL 좌표가 float32 라 1 µm 로 양자화해 같은 꼭짓점을 묶는다.
    CGAL 출력은 원래 2-manifold 이므로 여기서 나오는 소수의 열린 에지는
    대개 float32 반올림 아티팩트다. 큰 값이 나오면 그때 형상을 의심할 것.
    """
    q = np.round(tris.reshape(-1, 3) * 1000).astype(np.int64)
    _, idx = np.unique(q, axis=0, return_inverse=True)
    idx = idx.reshape(-1, 3)
    edges = np.concatenate([idx[:, [0, 1]], idx[:, [1, 2]], idx[:, [2, 0]]])
    edges.sort(axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    bad = int((counts != 2).sum())
    return bad == 0, bad


def main(argv: list[str]) -> int:
    paths = [Path(p) for p in argv[1:]]
    if not paths:
        print(__doc__)
        return 2

    rho = DENSITY["PLA"]
    print(f"{'part':<16}{'부피 cm3':>10}{'질량 g':>9}  {'경계상자 mm':<24}{'수밀'}")
    print("-" * 72)
    total = 0.0
    for path in sorted(paths):
        tris = load_stl(path)
        vol = volume_mm3(tris) / 1000.0
        mass = vol * rho
        total += mass
        lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
        size = hi - lo
        ok, bad = is_watertight(tris)
        bbox = " x ".join(f"{v:6.1f}" for v in size)
        print(f"{path.stem:<16}{vol:10.2f}{mass:9.1f}  {bbox:<24}"
              f"{'OK' if ok else f'열린 에지 {bad}'}")
    print("-" * 72)
    print(f"{'인쇄물 합계':<16}{'':>10}{total:9.1f} g   (PLA {rho} g/cm3)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
